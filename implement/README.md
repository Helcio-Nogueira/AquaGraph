# AquaGraph — `implement/`

`implement/` é a raiz do código Python (DEC-024): os imports usam `from src.<pacote> import …`, não
há `__init__.py` (pacote de namespace) e **todo comando roda a partir desta pasta**. Plano completo
em `../PLANO_MESTRE.md`; processo em `../docs/development.md`; testes em `../docs/testing.md`.

> Comandos marcados com uma tarefa (ex.: "[TOP-05]") ainda **não existem** no repositório: passam a
> existir quando a tarefa indicada for concluída (`../PROJECT_STATE.md` mostra o estado atual).

## 1. Instalação

Requisitos: Windows 11, **Python 3.12.x** num venv **fora do OneDrive** (DEC-025) e, a partir do M1,
o PostgreSQL 17.11 local (DEC-026; `tools/POSTGRES-DEV.md`). Nunca use o `python` do PATH (3.13).

PowerShell 5.1:

```powershell
$repo = 'C:\Users\lucas\OneDrive\Área de Trabalho\aquagraphvideo\AquaGraph'
$py   = 'C:\Users\lucas\.venvs\aquagraph\Scripts\python.exe'
Set-Location "$repo\implement"
& $py -m pip install -r requirements-lock.txt     # pins exatos (DEC-027); requirements.txt só tem as diretas
& $py -m pip check
& $py -B tools\verificar_ambiente.py --lock       # "ok": true e saída 0 (DEC-025, item 3)
Copy-Item .env.example .env                       # opcional; o .env é ignorado pelo Git
```

Git Bash:

```bash
cd "/c/Users/lucas/OneDrive/Área de Trabalho/aquagraphvideo/AquaGraph/implement"
PY=/c/Users/lucas/.venvs/aquagraph/Scripts/python.exe
$PY -m pip install -r requirements-lock.txt
PYTHONIOENCODING=utf-8 $PY -B tools/verificar_ambiente.py --lock
```

O lock é regenerado só por `tools/gerar_lock.py` (UTF-8 sem BOM, LF), nunca pelo `>` do PowerShell.

## 2. Execução (cap. 2 §2.7.1)

```powershell
$env:PYTHONUTF8 = '1'
$env:PGPASSFILE = "$env:LOCALAPPDATA\AquaGraph\PostgreSQL-17.11-5\pgpass-processos.conf"   # sem a senha do superusuário

.\tools\postgres_dev.ps1 -Action Status                     # não inicia com o Windows
.\tools\postgres_dev.ps1 -Action Start                      # se estiver parado
& $py -B tools\verificar_ambiente.py                        # versões e import wntr (PG e migrações a partir do M1)
& $py -B tools\db_bootstrap.py                              # [TOP-05] 1x por cluster; só aqui usa o pgpass.conf do setup
.\tools\postgres_dev.ps1 -Action PrepararAcessos            # [TOP-05] 1x: aquagraph_app_login + pgpass-processos.conf
& $py -B -m alembic -c alembic.ini upgrade head             # [TOP-05] schema aquagraph em aquagraph_dev
& $py -B tools\importar_preparacao.py --preparacao data\prepared\net3\reference-v1   # [TNET3-08]
& $py -B tools\importar_mocks.py --mocks ..\mocks           # [T01-12]
& $py -B tools\replay_ctl.py iniciar --cenario net3-reference-v1   # [TOP-07]

# Um terminal para cada processo (ou: .\tools\aquagraph_dev.ps1 -Componente app|worker|agendador|todos  [TOP-06.d])
& $py -B -m src.tasks.worker                                # [TOP-06.d] usuário aquagraph_dev + AQUAGRAPH_DB_PAPEL=aquagraph_worker
& $py -B -m src.tasks.scheduler                             # [TOP-06.d] idem; um segundo agendador do schema sai com 2
& $py -B -m streamlit run src\ui\app.py --server.address 127.0.0.1 --server.port 8501   # [TUI-02] sempre aquagraph_app_login, sem papel
```

Lançador (TOP-06.d): `.\tools\aquagraph_dev.ps1 -Componente app|worker|agendador|todos [-Acao Iniciar|Parar|Status]
[-PrimeiroPlano]` define, por processo, `PYTHONUTF8=1`, `PGPASSFILE` (o `pgpass-processos.conf`; o `pgpass.conf` do
setup é recusado), o usuário e o papel (worker e agendador: `aquagraph_dev` + `AQUAGRAPH_DB_PAPEL=aquagraph_worker`;
Web App: `aquagraph_app_login`, sem papel) e `--server.address 127.0.0.1` no app. Em segundo plano, a saída vai para
`%LOCALAPPDATA%\AquaGraph\dados\logs\lancador-<componente>.log` e o PID para `...\dados\run\<componente>.json`;
`-Acao Parar` encerra a árvore do processo. `-PrimeiroPlano` roda um componente neste terminal (Ctrl+C para). O app
só sobe quando `src\ui\app.py` existir (TUI-02). Antes de subir os processos, o schema do `aquagraph_dev` precisa
estar em head (`alembic upgrade head`; desde a TOP-15, `0002a`, com a view `v_status_sistema`; desde a REV-M2.a,
`0002b`: o evento de registro das tarefas vem de um gatilho, `analytical_tasks` tem CHECKs iguais às invariantes de
`AnalyticalTask` e, pela RLS, o login do Web App só registra o pedido `controle_replay` da UI). O agendador confere o
lock consultivo a cada 5 s: se a conexão do lock cair, ele registra `agendador.trava_perdida`, para e sai com 3.

Controle do replay (TOP-07; DEC-042; `tools/replay_ctl.py`): só o operador da demonstração controla, e os comandos
apenas registram tarefas `controle_replay` — quem aplica é o worker. `iniciar [--cenario net3-reference-v1 |
--preparacao DIR]` cria uma execução nova (novo ID) sobre a preparação importada, depois de conferi-la com o artefato
versionado (status `passed`, SHA-256 dos arquivos, hash da rede e do manifesto, linhas): se não conferir, a execução
nasce em `falhou`, com o motivo, e nada é pedido (DEC-041, item 4a); se a gravação de `falhou` falhar, a ferramenta
encerra a execução recém-criada (para não deixá-la ativa) e sai com 2. `pausar`, `retomar` e `encerrar [--replay-id R]`
valem para a execução ativa; comando incompatível com o estado é recusado sem registrar. `--aguardar S` espera a
aplicação pelo worker e, se ele recusar, mostra o erro da tarefa e o estado atual. `status [--replay-id R]` mostra
estado, cursor, instante simulado, liberações, processamento (heartbeat do worker) e o último pedido; `listar`, as
execuções. Usuário `aquagraph_dev` com o papel `aquagraph_worker`; o superusuário e o login do Web App (que só lê) são
recusados. Saída 0 = feito, 1 = recusado, 2 = erro de uso, configuração ou banco; a última linha é um JSON.

Logs e sinais de vida (TOP-15; cap. 2 §2.7.3; `src/observabilidade.py`): worker e agendador gravam uma linha JSON por
registro (`ts` UTC, `nivel`, `componente`, `pid`, `evento`, `tarefa_id`, `replay_id`, `cenario_id`, `duracao_ms`,
`mensagem` e os demais campos do evento) no stdout — que o lançador anexa ao `lancador-<componente>.log` — e no
arquivo do próprio processo, `%LOCALAPPDATA%\AquaGraph\dados\logs\<componente>-<pid>.log` (5 MB × 3; ao iniciar,
cada processo apaga os arquivos do seu componente com mais de 7 dias); o filho do executor grava em
`worker-filho-<pid>.log`. Nenhum arquivo é compartilhado entre processos. Senhas de DSN, `password=`,
`PGPASSWORD`, linhas do pgpass e chaves sensíveis em `parametros` saem como `***`. `AQUAGRAPH_LOG_NIVEL` e
`AQUAGRAPH_LOG_FORMATO` (`json` | `texto`) valem para os dois processos. Worker e agendador registram um sinal de
vida a cada 5 s em `process_heartbeats`; `ReplayService.estado_operacional()` diz `processamento = "indisponivel"`
quando o worker está há mais de `[operacao] worker_sem_sinal_s` (10 s) sem sinal (CA-042).

Web App (TUI-02; cap. 4 §4.6.1 e §4.6.7; `src/ui/`): `python -B -m streamlit run src/ui/app.py --server.address
127.0.0.1` a partir de `implement/` (o Streamlit só lê o tema de `<cwd>/.streamlit/config.toml`; fora de `implement/`,
ou no perfil `dev` fora do loopback, a página para com a mensagem do motivo), ou `.\tools\aquagraph_dev.ps1 -Componente
app`. Nos dois casos, no perfil `postgres`, o Web App conecta **sempre** como `aquagraph_app_login`, sem papel (só lê
as views; cap. 2 §2.6.4): o `AQUAGRAPH_DB_USUARIO`/`AQUAGRAPH_DB_PAPEL` do ambiente ou do `.env` (o `.env.example` traz
o dono, `aquagraph_dev`) não vale para ele, e a senha vem do `pgpass-processos.conf`. Ao abrir a página, ele confere a
sessão (`session_user` = o login, papel `none`, sem ser membro de `aquagraph_dev`); se não for essa, para com a
mensagem do motivo (REV-M2.a). Duas telas: "Monitoramento Operacional" (`/`) e "Simulação e
Testes" (`/simulacao`, ainda placeholder). A faixa ocupa uma linha (DF-02): o rótulo "Modo demonstração — telemetria
simulada" na borda superior, o estado da reprodução, `Amostra k de N`, `Dia N · HH:MM UTC` e o processamento na linha,
o popover "Proveniência" (selo, velocidade e IDs) à direita e a trilha fina, liberada só até o cursor, na borda
inferior; tudo lido de `ReplayService.estado_operacional()` num fragmento de 1 s. A interface monta o serviço só com a
leitura restrita ao cursor e os sinais de vida, não tem controle algum para avaliadores (DEC-042) e recarregar a página
(F5) não altera o cursor. Sem banco ou com o worker parado, a faixa mostra "Falha ao obter os dados da reprodução." ou
"Processamento indisponível" como falha (CA-042), nunca um zero. O documento é marcado `lang="pt-BR"` (DF-02).
Biblioteca de componentes (DF-02; cap. 4 §4.4): `src/ui/components/` — `textos.py` (textos canônicos, DEC-051),
`formatting.py` (pt-BR), `vm.py` (view-models), `badges.py` (selos, chips, quádrupla, ausências), `states.py`,
`cards.py` (KPIs, banner, texto dos alertas), `tabela.py` e `theme.py` (tokens e contraste AA); os componentes só
formatam view-models (AGENTS §3.1). Teste: `tests/test_ui_components.py`.

Capturas de tela (TUI-08; cap. 4 §4.10.4; `tools/capturar_telas.py` + `tools/roteiro_capturas.json`): ferramenta de
evidência, com Chrome ou Edge headless por CDP (`websockets==17.4`, DEC-027; nenhum módulo de `src/` a usa), sobre a
pilha local real num schema próprio, `aquagraph_capturas` do `aquagraph_dev`. `& $py -B tools\capturar_telas.py
--preparar --saida reports\evidencias\M2\ui` recria esse schema (migrações, preparação `reference-v1`), sobe worker,
agendador e Web App com `AQUAGRAPH_DB_SCHEMA=aquagraph_capturas` (mesmos usuários e papéis do lançador; app numa porta
livre), executa `replay_ctl iniciar` e, para cada cursor-alvo do roteiro, espera o cursor, pausa, captura e retoma;
grava `<id>.png` e `capturas.json` (URL, commit, versões, resolução, cursor e verificações da faixa contra o banco;
também numa falha, com `"resultado": "erro"`) e encerra os processos, deixando a reprodução de capturas pausada.
Antes, confere que app, worker e agendador do schema `aquagraph` estão parados (orçamento de conexões, DEC-026, item
6). Sem navegador, ou com a outra pilha ativa, termina com aviso (saída 3) sem alterar nada; `--validar-roteiro` só
confere o roteiro. Teste sem navegador nem banco: `tests/test_capturar_telas.py`.

Regras: sempre `python -m …` a partir de `implement/`; `-B` em todo comando (sem `__pycache__` no
OneDrive); a interface escuta só em `127.0.0.1`; no PowerShell 5.1, nada de `python -c` com aspas nem
de arquivos gerados com `>`.

### Perfil demo (DF-01; DEC-054; `../docs/plano/06-demo-frontend.md`)

Front-end em modo demonstração, **sem PostgreSQL, worker nem Ollama**, num único processo:

```powershell
$env:AQUAGRAPH_PERSISTENCIA = 'demo'
& $py -B -m streamlit run src/ui/app.py --server.address 127.0.0.1
```

- As telas consomem as interfaces de serviço de `src/services/` (`network_query.py`, `alert_service.py`,
  `hydraulic_data.py`, `simulated_telemetry.py` e, para a faixa, `LeituraReproducao`/`ControleDemonstracao` em
  `replay_service.py`); no perfil `demo`, `src/demo/` as implementa e só `src/bootstrap.py` o importa. Os marcos de
  back-end trocam a demo pela implementação real sem reescrever telas.
- Hidráulica: a `reference-v1` real (Net3/WNTR), em memória, selo `Simulado — Net3/WNTR`. Topologia: o `Net3.inp`
  (coordenadas de desenho, sem georreferência), lido sem WNTR e conferido contra a preparação. Cadastro complementar,
  sensores `S-001`…`S-006`, leitura de borda do S-002 e `OCO-2026-001`: catálogo **sintético** determinístico (semente
  20261101, `demo-net3@1.0.0+s20261101`), selo `Sintético — dado demonstrativo`.
- Relógio de demonstração no processo, compartilhado entre as sessões: começa na amostra 0 quando a primeira página é aberta
  (é quando o processo cria o contexto) e libera **1 amostra por minuto** (`AQUAGRAPH_DEMO_S_POR_AMOSTRA`, divisor de 3600, ex.: `5` para ensaiar). Recarregar a página
  (F5) não avança; o cursor só depende do tempo decorrido. Nada além do cursor é consultado (RNF-014).
- Operador da demo (DF-02; DEC-042): com `$env:AQUAGRAPH_MODO_OPERADOR = '1'` na partida, a barra lateral mostra o
  painel **"Controle da demonstração"**, que pausa, retoma, reinicia (nova reprodução, amostra 1) e muda a velocidade
  (60, 30, 10, 5 ou 1 s por hora simulada, sem salto no tempo) **pelo serviço** `ControleDemonstracao`; vale para todas
  as sessões. Sem a variável (padrão), avaliadores não veem controle algum. `AQUAGRAPH_DEMO_S_POR_AMOSTRA` só é lida
  no perfil `demo`.

## 3. Configuração (cap. 2 §2.7.2; `src/config.py`)

- **Variáveis de processo:** `.env.example` lista todas, sem segredos. Copie para `.env` (ignorado
  pelo Git) e ajuste. `carregar_configuracao(ambiente=None, arquivo_env=None)` lê, nesta ordem de
  precedência: **variáveis de ambiente > `.env` > padrões** (os padrões são os valores do
  `.env.example`). Uma variável definida com valor vazio conta como não definida.
- **`%VAR%`** é expandido (ex.: `%LOCALAPPDATA%`); variável inexistente é erro com mensagem clara.
  Caminhos relativos são relativos a `implement/`.
- **Perfis de persistência:** `postgres` (processos reais), `memoria` (testes e AppTest) e `demo` (front-end em modo
  demonstração, sem banco; acima, em §2).
- **Banco:** com `AQUAGRAPH_PERSISTENCIA=postgres`, faltar `AQUAGRAPH_DB_HOST`, `_NOME` ou `_USUARIO`
  é erro com mensagem clara (use `memoria` em testes). No perfil `dev`, sem `PGPASSFILE`, usa-se o
  `pgpass-processos.conf` ao lado do `runtime.json` (`%LOCALAPPDATA%\AquaGraph\PostgreSQL-17.11-5`),
  nunca o `pgpass.conf` do superusuário. O código não guarda senha.
- **Regras versionadas:** `config/regras-vN.toml`, escolhida por `AQUAGRAPH_REGRAS` (padrão
  `regras-v1`) e lida por `carregar_regras(versao, diretorio)`. Semântica e versionamento em
  `config/README.md`.
- **Assistente (DEC-050):** `[f09] habilitado = false` nas regras é o padrão;
  `AQUAGRAPH_ASSISTENTE_HABILITADO` (0/1), quando definida no ambiente ou no `.env`, o sobrepõe
  (interruptor único), e `AQUAGRAPH_OLLAMA_*` sobrepõem os demais campos de `[f09]`.
  `AQUAGRAPH_OLLAMA_TOKEN` só é lido do ambiente do processo (nunca do `.env`) e não aparece no `repr`.

## 4. Testes (cap. 2 §2.8.4)

```bash
cd "/c/Users/lucas/OneDrive/Área de Trabalho/aquagraphvideo/AquaGraph/implement"
# suíte completa
/c/Users/lucas/.venvs/aquagraph/Scripts/python.exe -B -m unittest discover -s tests -v
# um arquivo
/c/Users/lucas/.venvs/aquagraph/Scripts/python.exe -B -m unittest discover -s tests -p "test_config.py" -v
# fechamento de marco: integração PostgreSQL obrigatória (pulado ≠ aprovado) — a partir do M1
AQUAGRAPH_EXIGIR_PG=1 /c/Users/lucas/.venvs/aquagraph/Scripts/python.exe -B -m unittest discover -s tests -v
# relatório de aceite: reports/aceite/<marco>.md (ou --saida); sem --marco, matriz informativa em reports/matriz-ca.md
PYTHONIOENCODING=utf-8 /c/Users/lucas/.venvs/aquagraph/Scripts/python.exe -B tools/matriz_ca.py --marco M0   # sai com 1 se um CA de saída do marco não passou
```

O executor é o `unittest` da biblioteca padrão; o pytest é opcional e fica fora de
`requirements.txt` (DEC-027, item 4). Teste pulado nunca é relatado como aprovado.

## 5. Estrutura

| Pasta | Conteúdo |
|---|---|
| `config/` | Regras versionadas (`regras-v1.toml`), CAs de saída por marco (`marcos.toml`) e, depois, `gerador_mocks.toml` [TMOCK-02] |
| `src/` | Código do produto (`config.py`, `domain/`, `persistence/`, `replay/`, `simulation/`, `services/`, `tasks/`, `ui/` e `demo/`, o perfil de demonstração; demais pacotes nas tarefas do plano) |
| `tests/` | Suíte `unittest` |
| `tools/` | Ferramentas de linha de comando (ambiente, lock, matriz CA → teste, Net3, PostgreSQL local) |
| `data/` | Referência Net3 imutável, preparações e evidências de ambiente |
| `reports/` | Relatórios de evidência |

Árvore alvo completa: `../docs/plano/02-arquitetura.md` §2.2.
