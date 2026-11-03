# AquaGraph — Estado do Projeto

> **Leia este arquivo primeiro.** Ele mostra onde o trabalho parou e qual é o próximo
> passo. É atualizado a cada passo concluído (1 passo = 1 commit), no formato de
> [docs/plano/05-marcos.md](docs/plano/05-marcos.md) §5.11. Plano completo:
> [PLANO_MESTRE.md](PLANO_MESTRE.md). Regras obrigatórias: [AGENTS.md](AGENTS.md).

---

## 1. Onde estamos agora

| Campo | Valor |
|---|---|
| **Última atualização** | 2026-11-02 |
| **Branch de trabalho** | `feature/mvp-aquagraph` (base `main` @ `0e6d380`; remoto `origin/feature/mvp-aquagraph` @ `7d238b1`, push do M0) |
| **Marco atual** | M1 — PostgreSQL local e base fixa Net3 persistida · passo 2/9 concluído (M0 integrado: push `7d238b1`) |
| **Passo deste commit** | TNET3-06 — padrões seguros do `validate_net3.py` (`docs/plano/05-marcos.md` §5.4.2, linha TNET3-06; §5.6, M1, passo 2; C-26; DEC-025, artefato "correção de `validate_net3.py`"): `--output` obrigatório (sem padrão) e sempre um diretório novo — diretório ou arquivo existente é recusado com saída 2 **antes de qualquer ação**, sem escrever nada e sem executar `--acquire`; se o diretório surgir entre a checagem e o `mkdir(exist_ok=False)`, `validate()` também recusa sem traceback; o manifesto de falha continua gravado no diretório novo; entrada em `main(argv)`. Teste manual registrado na §8 com saída em `%TEMP%\aquagraph-tnet3-06` (fora do repositório); `data/reference/net3/` intacto (11 arquivos com mtime e SHA-256 iguais antes e depois). Estado da TNET3-06 atualizado na spec F11 (`spec.md`, `plan.md`, `tasks.md`); `README.md` de `data/reference/net3/` sem mudança (o comando documentado continua válido) (`git log --grep TNET3-06`) |
| **Hash do passo anterior** | `4507a1b` |
| **Próximo passo exato** | **M1 · passo 3/9 · TOP-03** — `chore(infra)`: verificação da instância PostgreSQL 17.11 dev já instalada (`docs/plano/05-marcos.md` §5.4.3, linha TOP-03; §5.6, M1, passo 3; DEC-026; C-26; `docs/plano/02-arquitetura.md` §2.2.4). Arquivos: `implement/tools/verify_postgres_dev.ps1` (sem saída padrão sobre arquivo versionado — hoje grava por padrão em `data/environment/postgres-dev-validation.json`, a evidência do PO), `implement/tools/postgres_dev.ps1` (`-Action Sql -AsAdmin`: superusuário só com o interruptor explícito), `implement/tools/POSTGRES-DEV.md` (seção "segunda máquina") e a evidência nova `implement/data/environment/postgres-dev-validation-lucas.json` (gerada com `verify_postgres_dev.ps1 -Output …`). Pronto quando: `powershell -File tools/postgres_dev.ps1 -Action Check` mostra 17.11 em 127.0.0.1:55432 sem superusuário (CA-048 local); `git diff` vazio em `implement/data/environment/postgres-dev-validation.json`; nenhuma senha nem conteúdo de pgpass no repositório, na evidência ou no relatório (`git diff --cached`). Antes: PostgreSQL no ar (§2, item 3; em execução em 2026-11-02) |

---

## 2. Como retomar uma sessão

1. Abrir o repositório e conferir a branch (Git Bash):
   ```bash
   cd "/c/Users/lucas/OneDrive/Área de Trabalho/aquagraphvideo/AquaGraph"
   git checkout feature/mvp-aquagraph
   git status
   git log --oneline -5
   ```
2. Ler, nesta ordem: este arquivo → o marco atual em `docs/plano/05-marcos.md` §5.6 →
   o capítulo do tema da tarefa em `docs/plano/` → `AGENTS.md`.
3. Subir o PostgreSQL local, que não inicia sozinho após reiniciar o Windows. Depois,
   conferir o ambiente e rodar a suíte (resultado esperado: todos os testes OK):
   ```bash
   cd implement
   powershell.exe -NoProfile -ExecutionPolicy Bypass -File tools/postgres_dev.ps1 -Action Status
   powershell.exe -NoProfile -ExecutionPolicy Bypass -File tools/postgres_dev.ps1 -Action Start   # se estiver parado
   PYTHONIOENCODING=utf-8 /c/Users/lucas/.venvs/aquagraph/Scripts/python.exe -B tools/verificar_ambiente.py --lock   # "ok": true e saída 0 (DEC-025, item 3)
   /c/Users/lucas/.venvs/aquagraph/Scripts/python.exe -B -m unittest discover -s tests -v
   ```
4. Executar o **próximo passo exato** da §1 seguindo o procedimento comum
   (`docs/plano/05-marcos.md` §5.5.3): stage seletivo, `git diff --cached` sem segredos e
   commit no formato de §5.11.3. Ao terminar cada passo, atualizar as §§1, 4, 6, 7, 8 e 9
   deste arquivo **no mesmo commit**.

---

## 3. Ambiente de desenvolvimento verificado

| Item | Valor |
|---|---|
| Sistema | Windows 11, PowerShell 5.1 + Git Bash, 15,8 GB RAM, sem GPU dedicada |
| Python | 3.12.0 no venv **fora do OneDrive**: `C:\Users\lucas\.venvs\aquagraph` (o `python` do PATH é 3.13 e não deve ser usado) |
| Pacotes | wntr 1.5.0, networkx 3.7, numpy 2.5.4, pandas 3.1.0, scipy 1.18.1, matplotlib 3.11.2, six 1.17.0 (exigido pelo WNTR, que não o declara), streamlit 1.66.1 (com pydeck 0.9.3 e altair 6.3.0), pytest 9.2.0 (opcional). Pins das diretas em `implement/requirements.txt` e lock completo em `implement/requirements-lock.txt` (T00-11): o venv de trabalho é o lock mais o pytest e as dependências dele (`iniconfig`, `pluggy`, `Pygments`, `colorama`); `tools/verificar_ambiente.py --lock` → `"ok": true` |
| Testes | unittest, a partir de `implement/`: `-B -m unittest discover -s tests -v` → `Ran 194 tests ... OK` (~20–31 s) |
| PostgreSQL | **17.11, instalado em 2026-11-02** via `implement/tools/setup_postgres_dev.ps1`: `127.0.0.1:55432`, banco `aquagraph_dev`, usuário `aquagraph_dev`, só loopback, sem serviço Windows. Binários, dados e credenciais ficam em `%LOCALAPPDATA%\AquaGraph\PostgreSQL-17.11-5`, fora do repositório. SHA-256 do ZIP `80379b2c…f82f`, igual ao de `implement/tools/POSTGRES-DEV.md`. Smoke test aprovado. Não sobrescrever `implement/data/environment/postgres-dev-validation.json` (evidência do PO): a evidência desta máquina vai em arquivo separado (TOP-03, M1) |
| Ollama / LLM | Ausente. F09 fica para o M16, e a instalação depende de nova confirmação do usuário |
| Docker | Ausente (não é necessário no escopo local) |
| Material de planejamento | Cópia local, **não versionada**, dos relatórios de leitura e dos experimentos de planejamento: `C:\Users\lucas\.aquagraph\planejamento-2026-11-02\` (ex.: spike do mapa e capturas via CDP). Não é evidência: cada experimento é refeito no repositório pela tarefa correspondente |

Cuidados conhecidos:
- `core.autocrlf=true`: artefatos com SHA-256 em manifesto precisam de regra `-text` no `.gitattributes` (DEC-041: hash LF calculado em memória).
- No PowerShell 5.1, `python -c "..."` perde as aspas. Prefira scripts `.py` ou o Git Bash. Não gere arquivos com `>` no PowerShell 5.1 (sai em UTF-16).
- `validate_net3.py` e `prepare_net3.py` só escrevem num `--output` novo (no `validate_net3.py`, desde a TNET3-06, `--output` é obrigatório e um caminho existente é recusado com saída 2 antes de qualquer ação, inclusive `--acquire`). Em verificações, use um diretório fora do repositório e nunca rode `--acquire` sem necessidade.

---

## 4. Progresso por marco

| Marco | Objetivo | Estado | Passos (feitos/total) | Último commit conhecido | Push (hash) |
|---|---|---|---|---|---|
| M0 | Fundação e governança | ✅ concluído, verificado e integrado (tarefas `Integrada`) | 15/15 | `7d238b1` (FECHA-M0) | `7d238b1` em `origin/feature/mvp-aquagraph` (coordenador, 2026-11-02; `origin/main` = `0e6d380`, sem commits à frente) |
| M1 | PostgreSQL local e base fixa Net3 persistida | 🟡 em andamento | 2/9 | este (TNET3-06); anterior `4507a1b` (TNET3-05) | — |
| M2 | Reprodução persistente + primeira fatia de UI | ⚪ | 0/14 | — | — |
| M3 | Contrato v2, topologia e dados demonstrativos | ⚪ | 0/15 | — | — |
| M4 | F01 — modelo digital integrado | ⚪ | 0/14 | — | — |
| M5 | Tela 1 v1 (mapa, F02, faixa completa) | ⚪ | 0/14 | — | — |
| M6 | F03 — inspeção de trecho | ⚪ | 0/9 | — | — |
| M7 | F07 — priorização preventiva | ⚪ | 0/12 | — | — |
| M8 | Motor de simulação Net3/WNTR | ⚪ | 0/11 | — | — |
| M9 | F04 — investigação de ocorrência | ⚪ | 0/8 | — | — |
| M10 | F05 — Tela 2 (cenários) | ⚪ | 0/10 | — | — |
| M11 | F06 — planejamento de sensores | ⚪ | 0/11 | — | — |
| M12 | F08 — registro de campo | ⚪ | 0/10 | — | — |
| M13 | F10 — detecção experimental | ⚪ | 0/11 | — | — |
| M14 | Verificação integrada e roteiro | ⚪ | 0/8 | — | — |
| M15 | Implantação preparada | ⚪ | 0/6 | — | — |
| M16 | F09 opcional e sincronização final | ⚪ | 0/12 | — | — |
| **Total** | | | **17/189** | | |

Legenda: ⚪ não iniciado · 🟡 em andamento · ✅ concluído e verificado · ⛔ bloqueado

### Tarefas do marco atual (M1 — PostgreSQL local e base fixa Net3 persistida)

Estados conforme a DEC-020: `Planejada`, `Pronta`, `Em execução`, `Bloqueada`, `Em revisão`, `Concluída`, `Verificada`, `Integrada`. Passos de `docs/plano/05-marcos.md` §5.6, M1.

| Passo | ID | Descrição | Estado | Commit |
|---|---|---|---|---|
| 1 | TNET3-05 | Spec, plan e tasks da reprodução temporal (`docs/specs/F11-reproducao-temporal/`), com registro retroativo da TNET3-01; registro do push do M0 | Concluída | `4507a1b` |
| 2 | TNET3-06 | Padrões seguros do `validate_net3.py` (`--output` obrigatório e novo) | Concluída | este — `git log --grep TNET3-06` |
| 3 | TOP-03 | Verificação da instância já instalada, ajustes de `verify_postgres_dev.ps1` e `postgres_dev.ps1 -AsAdmin`, evidência `postgres-dev-validation-lucas.json` | Pronta | — |
| 4 | T00-18 | Portas, repositórios em memória, motores e `bootstrap.py` | Planejada | — |
| 5 | TOP-04 | Driver, SQLAlchemy Core e `postgres/engine.py` | Planejada | — |
| 6 | TOP-05 | Alembic, bootstrap em fases, `aquagraph_test`, `PrepararAcessos` e `CasoPostgres` | Planejada | — |
| 7 | TNET3-07 | Revisão `0001_replay_temporal` e grants | Planejada | — |
| 8 | TNET3-08 | Importação transacional e append-only da preparação | Planejada | — |
| 9 | FECHA-M1 | Fechamento do M1 (suíte com `AQUAGRAPH_EXIGIR_PG=1`, aceite, demonstração, relatório do marco), com revisão independente; push pelo coordenador | Planejada | — |

M0 encerrado: as 16 linhas da tabela do M0 (T00-01, feita antes do plano, e os 15 passos: T00-02…T00-07, T00-09…T00-14, T00-17, T01-11 e FECHA-M0) passaram de `Verificada` a `Integrada` com o push `7d238b1` (`origin/feature/mvp-aquagraph`, conferido com `git ls-remote`); o commit de FECHA-M0 é o próprio `7d238b1`. Lista com os commits em `implement/reports/marcos/M0.md` §1 (lá, FECHA-M0 aparece como "este": o relatório é desse commit).

Próxima tarefa: **TOP-03** (M1, passo 3/9) — `Pronta` (depende de T00-11 e DEC-026, já concluídas; §5.4.3).

---

## 5. Decisões do usuário (2026-11-02)

1. As decisões reservadas ao PO (Helcio Nogueira) são adotadas como **provisórias**, com
   status "Provisória — aguarda ratificação do PO", e implementadas de forma fácil de
   reverter (DEC-019).
2. PostgreSQL 17 dev autorizado nesta máquina (DEC-026), já instalado.
3. F09 (assistente com Ollama + Nemotron 3 Nano 4B) fica para o fim; o núcleo funciona sem
   ele. A instalação do Ollama depende de nova confirmação (DEC-050).
4. Commits atômicos na branch `feature/mvp-aquagraph`; push ao fim de cada marco
   verificado; nada na `main`. Deploy em VPS **não** autorizado: só preparar artefatos (DEC-020, DEC-053).
5. Visual agradável, limpo, sem informação desnecessária e funcional. A imagem
   `docs/design/frontend-reference.png` é só inspiração (DEC-052).

---

## 6. Bloqueios e pendências abertas

| ID | Bloqueio ou pendência | Impacto | Ação | Condição de retomada |
|---|---|---|---|---|
| PND-020 | DEC-019..DEC-053 aguardam ratificação do PO (pendência aberta em `docs/pendencias.md` na T00-04, com a lista à parte de desvios) | Uma decisão rejeitada exige um commit de correção guiado pela §9 | Seguir com as provisórias; registrar commits na §9 | Ratificação ou rejeição do PO |
| Desvio C-08 (DEC-031) | Entidades `Bomba`/`Valvula` em vez de `Trecho.tipo_ligacao` (resolução recomendada) e nenhuma válvula experimental | Reversão **cara** depois da TCV-02.b (M3) | Pedir ao PO a confirmação desse ponto antes da TCV-02.b | Confirmação do PO ou volta para `tipo_ligacao` antes do M3 |
| Desvios C-22 (DEC-045) e C-07 (DEC-030) | "Pendente de execução" derivado; vínculo narrativo no catálogo de fixtures | Reversão barata | Informar o PO | Ratificação |
| Doc F11 | `docs/requirements.md` (RF-016) e `docs/validacao.md` (matriz: CA-019, CA-021, CA-051, CA-052) ainda dizem "Spec F11 (a criar na TNET3-05)"; a spec existe desde a TNET3-05 | Só texto defasado; rastreabilidade correta pela spec e por `docs/specs/README.md` | Fora dos arquivos da TNET3-05 (§5.4.2): corrigir num passo documental autorizado — o primeiro que tocar esses arquivos ou a T00-15 (M14) | Referências trocadas por `docs/specs/F11-reproducao-temporal/` |
| PND-012/013/014 | VPS, domínio, backups externos e Tailscale | M15 só prepara artefatos | Nada a executar sem autorização | Autorização do PO/usuário |
| DEC-050 | Instalação do Ollama/Nemotron (F09) | M16 | Perguntar ao usuário ao chegar no M16 | Confirmação do usuário |

---

## 7. Histórico de sessões

| Data | Sessão | O que foi feito | Commits |
|---|---|---|---|
| 2026-11-02 | 1 | Clone; branch `feature/mvp-aquagraph`; leitura integral do repositório (10 agentes); venv Python 3.12 e 22 testes verificados; decisões do usuário registradas; PostgreSQL 17.11 dev instalado; plano mestre elaborado (linha de base em 5 capítulos, revisão adversarial) e versionado; DECs de governança e fundação registradas; DECs de dados, domínio e replay registradas e PNDs atualizadas (PND-020/021/022 abertas); DECs de features, UI e escopo registradas e cap. 1 reduzido às tabelas; renumeração de CA e RF da DEC-023 aplicada (validação, requisitos, implantação §9 e índice de specs); auditoria, pendências e coordenação sincronizadas com o estado real; raiz do código `implement/` e propriedade de pastas aplicadas (AGENTS.md §4-A, agents/README, specs/README e tasks.md); estratégia real de testes e desenvolvimento documentada (`docs/testing.md`, `docs/development.md`) e pasta de ADR marcada "não usado"; dependências fixadas (`requirements.txt` + lock gerado por `gerar_lock.py`), `.gitattributes` e `verificar_ambiente.py`, com instalação comprovada num venv descartável em `%TEMP%` só a partir do lock; configuração e regras versionadas (`regras-v1.toml` do cap. 1 §1.5, `src/config.py`, `.env.example`, `implement/README.md` e `config/README.md`); teste de arquitetura por `ast` (`test_arquitetura.py`, verde no `src` real e falhando numa amostra negativa) e decorador `rastreia` (`tests/apoio.py`); conformidade contrato v1 ↔ `models.py` (`test_contrato_modelos.py`, verde no contrato real e acusando cada divergência plantada); invariantes do modelo testadas (`test_domain_invariants.py`, 61 testes, 25 mutantes de `models.py` detectados numa cópia fora do repositório); relatório de aceite rastreável (`tools/matriz_ca.py`, `config/marcos.toml` espelhando a tabela 5.5.1, `test_matriz_ca.py`; linha de base do M0 com saída 0); **fechamento do M0**: relatório de aceite `reports/aceite/M0.md` (saída 0), demonstração executada (venv descartável em `%TEMP%` só do lock, `import wntr`, suíte 194 OK) com evidência em `reports/evidencias/M0/`, relatório do marco `reports/marcos/M0.md` e tarefas `Verificada`; **push do M0** pelo coordenador (`7d238b1` em `origin/feature/mvp-aquagraph`, conferido com `git ls-remote`; `origin/main` = `0e6d380`, sem commits à frente; tarefas do M0 `Integrada`, R12 encerrado); **M1 iniciado**: spec, plan e tasks da reprodução temporal (`docs/specs/F11-reproducao-temporal/`, TNET3-01…12 formalizadas, registro retroativo da TNET3-01) e linha F11 no índice de specs; padrões seguros do `validate_net3.py` (TNET3-06: `--output` obrigatório e novo, recusa antes do `--acquire`, teste manual em `%TEMP%`) | `078a34e`, `02377f8`, `760bd39`, `cf6a56d`, `1f7101a`, `54d89ad`, `db83ecb`, `6a958f1`, `0c04895`, `d52f581`, `7a694d0`, `9a2f711`, `331c752`, `25aebb1`, `936813f`, `e606518`, `7d238b1` (FECHA-M0; push do M0), `4507a1b` (TNET3-05), TNET3-06 |

---

## 8. Último relatório de entrega

Passo: M1 · 2/9 · tarefa TNET3-06 · commit: este (`git log --grep TNET3-06`) · passo anterior: `4507a1b` · 2026-11-02
Tarefa(s): TNET3-06 · Papel exercido: Simulação e Análise · Branch: `feature/mvp-aquagraph`

1. **Tarefas concluídas:** TNET3-06 — padrões seguros de `implement/tools/validate_net3.py` (C-26; artefato "correção de `validate_net3.py`" da DEC-025): `--output` passa a ser obrigatório, sem padrão (antes, `data/reference/net3/validation`, diretório já existente que levava a `FileExistsError` fora do `try`); um caminho existente (diretório ou arquivo) é recusado com saída 2 **antes de qualquer ação**, sem escrever nada e sem executar `--acquire`; o `mkdir(exist_ok=False)` de `validate()` continua como guarda e, se o diretório surgir entre a checagem e a criação, vira a mesma recusa (saída 2, sem traceback); falhas depois da criação continuam gravando o manifesto com `status = "failed"` no diretório novo. A entrada virou `main(argv)`, e a docstring e o `--help` explicam a regra e recomendam saída fora do repositório. Estado da TNET3-06 atualizado na spec F11.
2. **Arquivos alterados:** `implement/tools/validate_net3.py` (modificado), `docs/specs/F11-reproducao-temporal/spec.md` (modificado: status, §6.1 item 1 e estado de erro "diretório de saída já existente"), `docs/specs/F11-reproducao-temporal/plan.md` (modificado: "padrões seguros aplicados na TNET3-06"), `docs/specs/F11-reproducao-temporal/tasks.md` (modificado: TNET3-06 `Concluída`; "Limites" do registro da TNET3-01), `PROJECT_STATE.md` (modificado: §§1, 3, 4, 6, 7, 8 e 9).
3. **Critérios verificados e evidências** (teste manual, Git Bash, a partir de `implement/`, venv de trabalho; saídas em `%TEMP%\aquagraph-tnet3-06`, fora do repositório):

   | Critério ("Pronto quando" da TNET3-06, §5.4.2) | Resultado observado | Evidência |
   |---|---|---|
   | `--output` obrigatório | Sem `--output`, o argparse recusa | `PY -B tools/validate_net3.py` → `error: the following arguments are required: --output`, saída 2 |
   | Sempre diretório novo: existente é recusado sem escrever nada | Diretório existente com `marcador.txt` → recusa; conteúdo igual (só `marcador.txt`); arquivo existente como `--output` → recusa, arquivo intacto; repetir no diretório de uma validação já feita → recusa | `--output %TEMP%\aquagraph-tnet3-06\existente` → `Recusado: --output já existe: …`, saída 2; idem para `…\existente\marcador.txt` e `…\nova\validacao` |
   | Evidência versionada protegida | `--output data/reference/net3/validation` → recusa antes de qualquer ação | saída 2; nada escrito |
   | `--acquire` não dispara validação num diretório existente | `--acquire --output <existente>` → recusa antes do `--acquire` (a linha `Referencia obtida/verificada` não aparece) | saída 2; `data/reference/net3/`: 11 arquivos com mtime e SHA-256 iguais antes e depois (`stat -c %Y` e `sha256sum`, `diff` vazio) |
   | Guarda interna de `validate()` | `validate(<existente>)` chamado direto → recusa, saída 2, conteúdo intacto | script em `%TEMP%` importando o módulo |
   | Validação num diretório novo fora do repositório (sem `--acquire`) | `passed`, saída 0; 97 nós / 119 ligações / 216 elementos; 169 amostras; 0 avisos e 0 falhas; INP `ea3e825c…` igual antes e depois | `--output %TEMP%\aquagraph-tnet3-06\nova\validacao`; `timeseries_summary_si.csv` = `179d8f65…0455`, igual ao de `validation-detailed/` |
   | Manifesto de falha gravado (DEC-025, artefatos) | Cópia da referência em `%TEMP%` com `provenance.json` adulterado → `status = "failed"`, saída 1, 1 falha (`Referência difere da proveniência registrada.`), manifesto gravado no diretório novo | script em `%TEMP%` com `REFERENCE` apontando para a cópia; a referência versionada não foi usada |
   | `git status` limpo em `data/reference/net3/` | Nenhuma alteração fora dos 5 arquivos do passo | `git status --short` → só os arquivos listados no item 2 |

4. **Testes executados e resultado:**

   | Teste ou comando | Resultado | Saída relevante |
   |---|---|---|
   | `-B -m unittest discover -s tests -v` (a partir de `implement/`, venv de trabalho) | passou | `Ran 194 tests in 18.838s` / `OK` (0 pulados) |
   | `test_arquitetura` e `test_contrato_modelos` (`discover -p`) | passou | `OK` |
   | `PYTHONIOENCODING=utf-8 PY -B tools/verificar_ambiente.py --lock` | passou | saída 0 |
   | `powershell -File tools/postgres_dev.ps1 -Action Status` | servidor em execução | `pg_ctl: server is running` |
   | Teste manual do `validate_net3.py` (tabela do item 3) | passou | recusas com saída 2; validação nova `passed`; manifesto de falha `failed` |

   Verificações não executadas: suíte com `AQUAGRAPH_EXIGIR_PG=1` — a tarefa não toca o banco e ainda não existe teste de banco (entram na TOP-04/TOP-05); `--acquire` com um `--output` novo — executaria a cópia da referência para `data/reference/net3/` sem necessidade (PROJECT_STATE §3), e a função `acquire()` não mudou; teste automatizado do utilitário — a linha da TNET3-06 em §5.4.2 só prevê `validate_net3.py` e pede teste manual registrado; `prepare_net3.py` — fora da tarefa (já exige `--output`); revisão independente — só no fechamento do M1 (§5.5.3, item 5).
5. **Limitações e pendências:**
   - A saída fora do repositório é **recomendada** (docstring, `--help` e mensagem de recusa), não imposta: a §5.4.2 exige `--output` obrigatório e novo, e o `README.md` de `data/reference/net3/` documenta `--output data/reference/net3/validation-nova`, que continua válido (por isso o README não mudou).
   - Os comandos históricos do README e de `docs/auditoria.md` (`--output data/reference/net3/validation-detailed`, `..\.venv\…`) registram a execução original do PO e hoje seriam recusados por apontarem para um diretório existente — comportamento desejado; não foram reescritos (DEC-025, item 5).
   - Pendências herdadas: "Doc F11" (§6); PND-017 aberta até a TNET3-10; PND-020 e confirmação do desvio C-08 antes da TCV-02.b (M3).
6. **Mudanças de contrato ou decisões necessárias:** nenhuma (contrato, `src/` e testes intocados; nenhuma DEC nova). O passo implementa o artefato "correção de `validate_net3.py`" da DEC-025 (§9).
   Impacto em migrações: nenhum.

---

## 9. Decisões provisórias e mapa de reversão

O texto integral de cada DEC está só em `docs/decisoes.md` §2 (copiado do cap. 1 nas
tarefas T00-03, T00-04 e T00-05); `docs/plano/01-decisoes.md` guarda só as tabelas §1.4–§1.12. Esta tabela é o **mapa de reversão** (DEC-019): sempre que
um passo implementar uma decisão, registre aqui o ID da tarefa, o commit e os arquivos.

| DEC | Chave | Status | Desvio da resolução recomendada? | Commits (tarefa → hash) | Arquivos e módulos que a implementam |
|---|---|---|---|---|---|
| DEC-019 | politica-provisorias | Decisão do usuário/colaborador (decisão 1) | Não | T00-03 → `cf6a56d`; T00-04 → `1f7101a`; T00-10 → `d52f581` (descrição); T00-17 → `9a2f711` (item 3a) | `docs/decisoes.md` (§1: dois status novos; DEC-019); `docs/pendencias.md` (PND-020 aberta, com a lista à parte de desvios C-08, C-22 e C-07); `docs/development.md` §6 (decisões provisórias e mapa de reversão no `PROJECT_STATE.md` §9) (T00-10); item 3a: `implement/config/regras-v1.toml` (parâmetros provisórios do cap. 1 §1.5, cada seção comentada com a sua DEC; `[meta] versao_regras`), `implement/config/README.md` (semântica e versionamento: versão usada não se edita, `regras-vN.toml` novo), `implement/src/config.py` (`carregar_regras` com `tomllib`, `ESQUEMA_REGRAS`, `versao_regras` igual ao nome do arquivo) e `implement/tests/test_config.py` (T00-17) |
| DEC-020 | papeis-branch-push | Misto, por item: itens 3 e 4, Decisão do usuário/colaborador (decisões 4 e 7); itens 1, 2 e 5–7, Provisória — aguarda ratificação do PO (PO nº 1), adotados pelas decisões 4 e 7 do usuário | Não | T00-01 → `078a34e`; T00-03 → `cf6a56d`; T00-07 → `6a958f1`; T00-09 → `0c04895`; T00-10 → `d52f581` (descrição do processo); FECHA-M0 → `7d238b1` (item 4: marco verificado antes do push; estados `Verificada`); push do M0 `7d238b1` pelo coordenador e TNET3-05 → `4507a1b` (item 4: hash do push e estado `Integrada` registrados no 1º passo do marco seguinte) | `CLAUDE.md`, `docs/decisoes.md`; `docs/coordenacao-agentes.md` (cabeçalho; §4 e §11: nota "suspenso nesta execução — DEC-020", branch única `feature/mvp-aquagraph`; §6 sem estado próprio; §8: estados `Concluída` e `Verificada`; §12: commits pelo executor único) (T00-07); `AGENTS.md` §4 (nota: IDs `TASK-012`/`US-003`/`REQ-001` ilustrativos, item 6) e `agents/README.md` (nota de IDs no Papel 1, item 6; caminhos `implement/src/**` e `implement/tests/**`, nota de caminhos e tabela "Complemento da propriedade" copiada do item 7, com nota do executor único, item 1) (T00-09); `docs/development.md` §5 (um passo = uma tarefa = um commit) e §7 (branch `feature/mvp-aquagraph`, commit atômico com o ID, push só no fim do marco, formato da mensagem da §5.11.3) (T00-10); item 4 ("só ao fim de um marco verificado"): `implement/reports/marcos/M0.md` (marco verificado: suíte verde, relatório de aceite e demonstração; seção 7 com o push pendente) e §4 deste arquivo (tarefas do M0 `Verificada`; `Integrada` só depois do push, no passo 1 do M1) (FECHA-M0); push `git push -u origin feature/mvp-aquagraph` → `7d238b1` (coordenador; nada na `main`) e §4 deste arquivo (M0 com push `7d238b1`, tarefas `Integrada`, só a linha-resumo; tabela do M1 aberta) (TNET3-05) |
| DEC-021 | registro-decisoes-canonico | Provisória — aguarda ratificação do PO, adotada pela decisão 1 do usuário (DEC-019) | Não | T00-03 → `cf6a56d`; T00-05 → `54d89ad`; T00-10 → `d52f581` (itens 2 e 3) | `docs/decisoes.md` (registro único; notas "Atualização (2026-11-02)" nas DECs antigas; série DEC-019..DEC-053 completa na T00-05); item 2: `docs/architecture/decisions/README.md` (aviso "Não usado — registro canônico em `docs/decisoes.md` (DEC-021)"; texto anterior mantido como histórico; `0000-template.md` intacto); item 3: `docs/testing.md` e `docs/development.md` reescritos em pt-BR com o processo real; `docs/development.md` §6 (registro único e formato do item 4) (T00-10) |
| DEC-022 | arquivo-estado | Misto, por item: cadência (item 2), Decisão do usuário/colaborador (decisão 7); itens 1–6, Provisória — aguarda ratificação do PO (PO nº 28), adotados pela decisão 7 do usuário | Não | T00-01 → `078a34e`; T00-02 → `760bd39`; T00-03 → `cf6a56d`; T00-04 → `1f7101a`; T00-05 → `54d89ad`; T00-06 → `db83ecb`; T00-07 → `6a958f1`; T00-09 → `0c04895`; FECHA-M0 → `7d238b1` (item 2: relatório no nível de marco, cap. 5 §5.11) | `PROJECT_STATE.md`, `CLAUDE.md`, `PLANO_MESTRE.md`, `docs/plano/`, `docs/decisoes.md`; `docs/pendencias.md` (PND-010/PND-016: artefatos versionados); `docs/plano/01-decisoes.md` reduzido às §1.4–§1.12 (texto das DECs só em `docs/decisoes.md`) e descrição do cap. 1 no `PLANO_MESTRE.md` (T00-05); `docs/plano/05-marcos.md` l. 503 (critério de saída do M0 reescrito para não encontrar a si mesmo, T00-06); itens 5 e 6, sincronização documental (T00-07): `docs/auditoria.md` (§7 "Sincronização do estado em 2026-11-02" e notas "Atualizado em 2026-11-02" nas §§1–6, só com acréscimos), `docs/pendencias.md` (notas nas PND-010/016 e PND-017, citação do antigo cap. 1 §1.3 → `docs/decisoes.md` §2, seção "sincronização do estado (T00-07)"), `docs/coordenacao-agentes.md` (§1 notas e classificação, §3 Papel 4, §6 apontando para o `PROJECT_STATE.md`, §9 e §10 notas); item 5, `AGENTS.md` (T00-09): segundo "## 4." renomeado "## 4-A. Stack Verificada" sem renumerar §5 e §6, com nota de numeração; item 2 (relatório em três níveis do cap. 5 §5.11, nível de marco): `implement/reports/marcos/M0.md` (7 seções de §5.11.4, com a cópia do relatório de aceite `implement/reports/aceite/M0.md` e a evidência `implement/reports/evidencias/M0/demonstracao.md`) (FECHA-M0) |
| DEC-023 | numeracao-ca-rf | Provisória — aguarda ratificação do PO (PO nº 2), adotada pela decisão 1 do usuário (DEC-019) | Não | T00-03 → `cf6a56d` (registro); T00-06 → `db83ecb` (aplicação); T00-07 → `6a958f1` (conferência em `docs/auditoria.md` e `docs/pendencias.md`, sem renumeração); T00-10 → `d52f581` (descrição); T00-14 → `e606518` (guarda executável da numeração) | `docs/decisoes.md` (DEC-023); `docs/validacao.md` (§1: numeração e vocabulário único de status; §2 "CA-001 a CA-022", rastreio de CA-019/CA-020 a RF-016/RF-017; matriz com CA-001…CA-022 e CA-037…CA-054; §5 "CA-037 a CA-054"); `docs/requirements.md` (§3.1 e §3.2: RF-016/RF-017; RF-014 → CA-037, RF-015 → CA-038; status no vocabulário único; seções 1–4 na ordem do item 5); `docs/implantacao.md` §9 ("CA-037–054"); `docs/specs/README.md` (índice com os IDs novos e trilhas transversais); `docs/architecture/SDD.md` (l. 43, faixa de CAs); `docs/plano/05-marcos.md` (critério de saída do M0: busca que não encontra a si mesma); `docs/testing.md` §1 (rótulo "Verificado em demonstração … não é validação operacional") e §7 (numeração dos alvos de `@rastreia` e matriz prevista CA-001…CA-022, CA-037…CA-054) (T00-10); guarda executável (T00-14): `implement/tools/matriz_ca.py` (`ler_catalogo`: CAs existentes lidos de `docs/validacao.md` na numeração da DEC-023 — CA-001…CA-022 e CA-037…CA-054; alvo de `@rastreia` fora dela, ex.: `CA-023` ou `CA-999`, é "alvo inválido" e reprova o marco) e `implement/tests/test_matriz_ca.py` (`test_catalogo_real_cas_rnfs_e_regras_agents_completos`) |
| DEC-024 | raiz-codigo | Provisória — aguarda ratificação do PO (PO nº 3), adotada pela decisão 1 do usuário (DEC-019) | Não | T00-03 → `cf6a56d` (registro); T00-09 → `0c04895` (aplicação); T00-10 → `d52f581` (descrição); T00-12 → `331c752` (item 2: guarda executável) | `docs/decisoes.md` (DEC-024; nota na DEC-005); `AGENTS.md` §4-A (nota "Raiz do código"; Frontend "Web App Python em `implement/src/ui/`") e §5 (`implement/requirements.txt`); `agents/README.md` (caminhos `implement/src/**`/`implement/tests/**`; `src/domain/models/**` → `implement/src/domain/**`; `src/components/**` → `implement/src/ui/components/**`); `docs/specs/README.md` §1 e §3 (caminhos relativos a `implement/`); nota de topo "Caminhos relativos a `implement/` (DEC-024)" nos 10 `docs/specs/*/tasks.md` (T00-09); `docs/development.md` §3 (raiz `implement/`, imports `from src.`, sem `__init__.py`, comandos a partir de `implement/`) e `docs/testing.md` §2 (T00-10); item 2: `implement/tests/test_arquitetura.py` (`violacoes_init_py`: nenhum `__init__.py` em `src/`; `violacoes_imports_relativos`; imports internos só como `src.<camada>`, e módulo fora das camadas acusado) (T00-12) |
| DEC-025 | venv-externo | Misto, por item: caminho do venv nesta máquina, Decisão do usuário/colaborador (local); regra geral do item 1 e itens 2–5, Provisória — aguarda ratificação do PO (PO nº 19), adotados pela decisão 1 do usuário | Não | T00-03 → `cf6a56d` (registro); T00-10 → `d52f581` (documentação do setup); T00-11 → `7a694d0` (item 3: `verificar_ambiente.py`); TNET3-06 → este (artefato "correção de `validate_net3.py`") | (ambiente local; §3); `docs/decisoes.md` (DEC-025; nota na DEC-002); `docs/development.md` §2.1 (venv fora do OneDrive, Python 3.12.x, nunca o `python` do PATH, `-B`, cuidados do Git Bash e do PowerShell 5.1, `verificar_ambiente.py` [T00-11]) e `docs/testing.md` §2 (T00-10); item 3: `implement/tools/verificar_ambiente.py` (Python 3.12, pins de `requirements.txt` e, com `--lock`, do lock × `importlib.metadata.version`, `import wntr`/`streamlit` e dos pacotes de banco/agendador/sklearn quando fixados, `src`/`tests` concorrentes no site-packages, JSON e saída 1 se divergir; PostgreSQL e migrações declarados "não verificados" até o M1) e `implement/tests/test_verificar_ambiente.py`; §2 deste arquivo (comando no início da sessão) (T00-11); artefato "correção de `implement/tools/validate_net3.py`": `--output` obrigatório, sem padrão; caminho existente recusado com saída 2 antes de qualquer ação, inclusive `--acquire`; `mkdir(exist_ok=False)` mantido como guarda e convertido em recusa; manifesto de falha gravado no diretório novo; `docs/specs/F11-reproducao-temporal/{spec,plan,tasks}.md` (estado da TNET3-06) (TNET3-06) |
| DEC-026 | postgres-local | Misto, por item: item 1, Decisão do usuário/colaborador (decisão 2); itens 2–6, Provisória — aguarda ratificação do PO (PO nº 19), adotados pela decisão 2 do usuário | Não | instância instalada fora do repositório (registrada em `02377f8`); T00-03 → `cf6a56d` (registro); T00-10 → `d52f581` (item 3 e regras de teste do item 4, documentados); T00-17 → `9a2f711` (itens 4 e 6: configuração); T00-14 → `e606518` (item 3, parte executável no relatório de aceite) | (ambiente local; §3); `docs/decisoes.md` (DEC-026; nota na DEC-018); `docs/testing.md` §6 (banco `aquagraph_test`, `CasoPostgres`, pulo com motivo explícito, falha com `AQUAGRAPH_EXIGIR_PG=1`, testes nunca ligam o servidor, `pgpass-processos.conf`, `NullPool`) e `docs/development.md` §2.3 (controle explícito, segredos fora do Git, evidência separada) (T00-10); `implement/.env.example` (`AQUAGRAPH_DB_*`, `PGPASSFILE` → `pgpass-processos.conf`, pools 2/2) e `implement/src/config.py` (`ConfiguracaoBanco`; sem senha no código; no perfil `dev`, `pgpass-processos.conf` padrão ao lado do `runtime.json`, nunca o `pgpass.conf` do superusuário; `sem_pool` no perfil `teste`) (T00-17); item 3 ("o fechamento de um marco … exige que esses testes rodem, não que sejam pulados"), parte executável: `implement/tools/matriz_ca.py` (teste pulado — inclusive por `SkipTest` no `setUpClass`, como o `CasoPostgres` fará — nunca conta como aprovado; com `--marco Mx`, CA de saída com teste pulado faz sair com 1) e `implement/tests/test_matriz_ca.py` (`test_marco_ca_de_saida_com_teste_pulado_reprovado`) (T00-14) |
| DEC-027 | dependencias | Provisória — aguarda ratificação do PO (PO nº 20), adotada pela decisão 1 do usuário (DEC-019) | Não | T00-03 → `cf6a56d` (registro); T00-04 → `1f7101a` (PND-011); T00-09 → `0c04895` (AGENTS.md); T00-10 → `d52f581` (item 4 e política, documentados); T00-11 → `7a694d0` (item 7 e 1º commit de ambiente da tabela de pacotes; AGENTS.md §4-A); T00-12 → `331c752` (itens 2–4: guarda executável) | `docs/decisoes.md` (DEC-027; notas nas DEC-002, DEC-005 e DEC-013); `docs/pendencias.md` (PND-011: dependência scikit-learn decidida provisoriamente); `AGENTS.md` §4-A (subtabela "Planejadas (DEC-027, provisória)": cada pacote só passa a "Verificada" no commit que o instala e testa) e §5 (pins em `implement/requirements.txt`) (T00-09); `docs/testing.md` §2 (`unittest` como executor; pytest opcional, fora de `requirements.txt`, nenhum teste importa `pytest`; `AppTest` sem dependência nova) e `docs/development.md` §2.2 (critério do mínimo necessário, pins, lock por `gerar_lock.py`) (T00-10); `implement/requirements.txt` (9 diretas do 1º commit de ambiente: `wntr`, `numpy`, `pandas`, `scipy`, `networkx`, `matplotlib`, `six`, `python-dateutil`, `streamlit`; sem pytest), `implement/requirements-lock.txt` (44 pins), `implement/tools/gerar_lock.py`, `implement/.gitattributes` (`requirements*.txt text eol=lf`), `implement/tests/test_verificar_ambiente.py` (BOM, NUL e CR rejeitados; pins × lock) e `AGENTS.md` §4-A (`six`, `python-dateutil` e `streamlit` passam de "Planejadas" para "Verificada") (T00-11); itens 2–4: `implement/tests/test_arquitetura.py` (`TERCEIROS_PERMITIDOS`: `sqlalchemy`/`psycopg` só nas implementações de persistência, `apscheduler` só em `tasks/scheduler.py`, `sklearn` só em `analysis/`; o próprio teste e `implement/tests/apoio.py` só com a biblioteca padrão e `unittest`) (T00-12) |
| DEC-028 | setor-unico | Provisória — aguarda ratificação do PO (PO nº 5), adotada pela decisão 1 do usuário (DEC-019) | Não | T00-04 → `1f7101a` (registro); T00-06 → `db83ecb` (CA-001 sem Alpha/Beta) | `docs/decisoes.md` (DEC-028); `docs/validacao.md` (matriz do CA-001: "Teste E2E do contexto único `net3`"; §1: "isolamento entre referência e cenários"; CA-001 item 3 sem Alpha/Beta) |
| DEC-029 | mapa-esquematico | Provisória — aguarda ratificação do PO (PO nº 4), adotada pela decisão 1 do usuário (DEC-019) | Não | T00-04 → `1f7101a` (registro) | `docs/decisoes.md` (DEC-029); `docs/pendencias.md` (PND-021) |
| DEC-030 | ids-net3 | Provisória — aguarda ratificação do PO (PO nº 5, parte IDs), adotada pela decisão 1 do usuário (DEC-019) | **Sim** (C-07: vínculo narrativo no catálogo de fixtures) | T00-04 → `1f7101a` (registro) | `docs/decisoes.md` (DEC-030, item 7: desvio C-07); `docs/pendencias.md` (PND-020, lista de desvios) |
| DEC-031 | bombas-valvulas | Provisória — aguarda ratificação do PO (PO nº 6), adotada pela decisão 1 do usuário (DEC-019) | **Sim** (C-08: entidades `Bomba`/`Valvula`; sem válvula experimental) | T00-04 → `1f7101a` (registro) | `docs/decisoes.md` (DEC-031, item 5: desvio C-08); `docs/pendencias.md` (PND-020, lista de desvios) |
| DEC-032 | contrato-v2 | Provisória — aguarda ratificação do PO (PO nº 7), adotada pela decisão 1 do usuário (DEC-019) | Não | T00-04 → `1f7101a` (registro); T00-10 → `d52f581` (documentação do teste de conformidade); T00-13 → `25aebb1` (item 1: status de versão por seção; item 3: teste de conformidade) | `docs/decisoes.md` (DEC-032); `docs/testing.md` §8 (`test_contrato_modelos`: tabelas de `contracts/README.md` §2 × dataclasses; status de versão por seção) (T00-10); itens 1 e 3: `implement/tests/test_contrato_modelos.py` (`ler_contrato` lê as tabelas de §2 e a linha de status de versão por seção; `divergencias_do_contrato` compara nome, obrigatoriedade, nulabilidade e enums com as dataclasses de `implement/src/domain/models.py` da versão vigente, por `MAPA_POR_VERSAO`; contrato v1 sem linha de status = v1; "v2 aplicada" sem mapa v2 é divergência) (T00-13) |
| DEC-033 | taxonomia-proveniencia | Provisória — aguarda ratificação do PO (PO nº 8), adotada pela decisão 1 do usuário (DEC-019) | Não | T00-04 → `1f7101a` (registro) | `docs/decisoes.md` (DEC-033) |
| DEC-034 | pressoes-negativas | Provisória — aguarda ratificação do PO (PO nº 11), adotada pela decisão 1 do usuário (DEC-019) | Não | T00-04 → `1f7101a` (registro); T00-17 → `9a2f711` (parâmetros) | `docs/decisoes.md` (DEC-034); `implement/config/regras-v1.toml` `[validacao_fisica]` (T00-17) |
| DEC-035 | fonte-leituras-tela1 | Provisória — aguarda ratificação do PO (PO nº 9), adotada pela decisão 1 do usuário (DEC-019) | Não | T00-04 → `1f7101a` (registro); T00-17 → `9a2f711` (fuso de exibição) | `docs/decisoes.md` (DEC-035); `implement/.env.example` (`AQUAGRAPH_FUSO_EXIBICAO=UTC`) e `implement/src/config.py` (`Configuracao.fuso_exibicao`, validado com `zoneinfo`) (T00-17) |
| DEC-036 | limiares-atualidade | Provisória — aguarda ratificação do PO (PO nº 10), adotada pela decisão 1 do usuário (DEC-019) | Não | T00-04 → `1f7101a` (registro); T00-17 → `9a2f711` (parâmetros) | `docs/decisoes.md` (DEC-036); `docs/pendencias.md` (PND-005 resolvida provisoriamente); `implement/config/regras-v1.toml` `[atualidade]` (2 h / 24 h em tempo simulado) (T00-17) |
| DEC-037 | fixtures-catalogo | Provisória — aguarda ratificação do PO (PO nº 5, parte fixtures), adotada pela decisão 1 do usuário (DEC-019) | Não | T00-04 → `1f7101a` (registro) | `docs/decisoes.md` (DEC-037); `docs/pendencias.md` (PND-019 resolvida provisoriamente quanto aos parâmetros) |
| DEC-038 | gerador-mocks | Provisória — aguarda ratificação do PO (PO nº 26), adotada pela decisão 1 do usuário (DEC-019) | Não | T00-04 → `1f7101a` (registro) | `docs/decisoes.md` (DEC-038); `docs/pendencias.md` (PND-019 resolvida provisoriamente quanto aos parâmetros) |
| DEC-039 | sem-vinculo | Provisória — aguarda ratificação do PO (PO nº 24), adotada pela decisão 1 do usuário (DEC-019) | Não | T00-04 → `1f7101a` (registro) | `docs/decisoes.md` (DEC-039) |
| DEC-040 | persistencia-postgres | Provisória — aguarda ratificação do PO, adotada pela decisão 1 do usuário (DEC-019) | Não | T00-03 → `cf6a56d` (registro) | `docs/decisoes.md` (DEC-040; DEC-006 anotada como substituída) |
| DEC-041 | replay-persistente | Provisória — aguarda ratificação do PO, adotada pela decisão 1 do usuário (DEC-019) | Não | T00-04 → `1f7101a` (registro); TNET3-05 → `4507a1b` (item 8: spec F11) | `docs/decisoes.md` (DEC-041); `docs/pendencias.md` (PND-017); item 8 (TNET3-05): `docs/specs/F11-reproducao-temporal/spec.md` (vocabulário do item 1, estados com `encerrada` e condições de `falhou` do item 4, tick como tarefa do item 3, hash LF do item 5, importação do item 6, views do item 7), `plan.md` (componentes, esquema resumido, fluxo e validação por tarefa) e `tasks.md` (TNET3-01…12 com estado real; registro retroativo da TNET3-01 em §2; rastreio a RF-016/CA-019 e RF-012/CA-021), `docs/specs/README.md` (linha F11 e trilha TNET3 apontando para a spec) |
| DEC-042 | controle-replay | Provisória — aguarda ratificação do PO (PO nº 23), adotada pela decisão 1 do usuário (DEC-019) | Não | T00-04 → `1f7101a` (registro); T00-17 → `9a2f711` (parâmetros) | `docs/decisoes.md` (DEC-042); `implement/config/regras-v1.toml` `[severidade]` (vocabulário `informativo < atencao < alerta < critico` validado em `src/config.py`) (T00-17) |
| DEC-043 | horizonte-tela2 | Provisória — aguarda ratificação do PO (PO nº 27), adotada pela decisão 1 do usuário (DEC-019) | Não | T00-04 → `1f7101a` (registro); T00-17 → `9a2f711` (parâmetro) | `docs/decisoes.md` (DEC-043); `implement/config/regras-v1.toml` `[tela2] horizonte = "cursor"` (T00-17) |
| DEC-044 | f04-investigacao | Provisória — aguarda ratificação do PO (PO nº 14), adotada pela decisão 1 do usuário (DEC-019) | Não | T00-05 → `54d89ad` (registro); T00-17 → `9a2f711` (parâmetros) | `docs/decisoes.md` (DEC-044); `implement/config/regras-v1.toml` `[discriminacao]` (T00-17) |
| DEC-045 | f05-cenarios | Provisória — aguarda ratificação do PO (PO nº 15), adotada pela decisão 1 do usuário (DEC-019) | **Sim** (C-22: "pendente de execução" derivado em `VisaoCenario`) | T00-05 → `54d89ad` (registro); T00-17 → `9a2f711` (parâmetros) | `docs/decisoes.md` (DEC-045, item 1: desvio C-22); `docs/pendencias.md` (PND-020, lista de desvios); `implement/config/regras-v1.toml` `[simulacao]` (T00-17) |
| DEC-046 | f06-sensores | Provisória — aguarda ratificação do PO (PO nº 16), adotada pela decisão 1 do usuário (DEC-019) | Não | T00-05 → `54d89ad` (registro); T00-17 → `9a2f711` (parâmetros) | `docs/decisoes.md` (DEC-046); `implement/config/regras-v1.toml` `[discriminacao]` e `[f06]` (T00-17) |
| DEC-047 | f07-modelo | Provisória — aguarda ratificação do PO (PO nº 12), adotada pela decisão 1 do usuário (DEC-019) | Não | T00-04 → `1f7101a` (PNDs); T00-05 → `54d89ad` (registro; nota na Fronteira F07); T00-17 → `9a2f711` (parâmetros) | `docs/decisoes.md` (DEC-047); `docs/pendencias.md` (PND-011 atualizada; PND-022 aberta); `agents/README.md` (Fronteira F07: nota "Provisoriamente (DEC-047) …"); `implement/config/regras-v1.toml` `[f07]` (datas lidas como `datetime` com fuso) (T00-17) |
| DEC-048 | f08-estados | Provisória — aguarda ratificação do PO (PO nº 13), adotada pela decisão 1 do usuário (DEC-019) | Não | T00-05 → `54d89ad` (registro); T00-17 → `9a2f711` (parâmetro) | `docs/decisoes.md` (DEC-048); `implement/config/regras-v1.toml` `[f08]` (T00-17) |
| DEC-049 | f10-escopo | Provisória — aguarda ratificação do PO (PO nº 18), adotada pela decisão 1 do usuário (DEC-019) | Não | T00-05 → `54d89ad` (registro); T00-17 → `9a2f711` (parâmetros) | `docs/decisoes.md` (DEC-049); `implement/config/regras-v1.toml` `[f10]` (`habilitado = false`) (T00-17) |
| DEC-050 | f09-escopo | Misto, por item: item 2 (instalar o Ollama só com nova confirmação), Decisão do usuário/colaborador (decisão 3); item 1, Provisória — aguarda ratificação do PO (PO nº 17), adotado pela decisão 3 do usuário; itens 3–8, Provisória — aguarda ratificação do PO (PO nº 17), adotados pela decisão 1 do usuário (DEC-019) | Não | T00-05 → `54d89ad` (registro); T00-09 → `0c04895` (AGENTS.md); T00-17 → `9a2f711` (item 3: interruptor único e endpoint) | `docs/decisoes.md` (DEC-050); `AGENTS.md` §4-A (linha do Ollama: não instalado; F09 opcional e por último; instalação só com nova confirmação) (T00-09); item 3: `implement/config/regras-v1.toml` `[f09]` (`habilitado = false`), `implement/.env.example` (`AQUAGRAPH_ASSISTENTE_HABILITADO=0`, `AQUAGRAPH_OLLAMA_*`; token nunca no arquivo) e `implement/src/config.py` (`ConfiguracaoAssistente`: `AQUAGRAPH_ASSISTENTE_HABILITADO` e `AQUAGRAPH_OLLAMA_*` sobrepõem `[f09]`; `AQUAGRAPH_OLLAMA_TOKEN` só do ambiente e fora do `repr`) (T00-17) |
| DEC-051 | textos-ui | Provisória — aguarda ratificação do PO (PO nº 21; resolve também o C-29), adotada pela decisão 1 do usuário (DEC-019) | Não | T00-05 → `54d89ad` (registro) | `docs/decisoes.md` (DEC-051) |
| DEC-052 | referencia-visual | Provisória — aguarda ratificação do PO (PO nº 22), adotada pela decisão 5 do usuário | Não | T00-05 → `54d89ad` (registro) | `docs/decisoes.md` (DEC-052) |
| DEC-053 | escopo-final-implantacao | Provisória — aguarda ratificação do PO (PO nº 25) em todos os itens (1–4), adotados pelas decisões 4 e 6 do usuário; o item 4 restringe e vale de qualquer forma (AGENTS.md §2.12) | Não | T00-04 → `1f7101a` (PNDs); T00-05 → `54d89ad` (registro); T00-07 → `6a958f1` (coordenação) | `docs/decisoes.md` (DEC-053); `docs/pendencias.md` (PND-012/013/014: artefatos preparados sem execução); `docs/coordenacao-agentes.md` (§1 e §6: "infraestrutura local" separada de "implantação externa"; só a VPS fica bloqueada) |
