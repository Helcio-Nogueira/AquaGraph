# Fluxo de desenvolvimento

| Campo | Valor |
|---|---|
| **Status** | Vigente — reescrito na T00-10 (2026-11-02) |
| **Fontes** | `AGENTS.md` §1, §2, §5 e §6; `docs/plano/02-arquitetura.md` §2.2 e §2.7; `docs/plano/05-marcos.md` §5.5.3, §5.10 e §5.11; `docs/decisoes.md` DEC-019, DEC-020, DEC-021, DEC-024, DEC-025, DEC-026 e DEC-027 |
| **Dono** | Papel 1 — Especificação e Produto (`agents/README.md`) |

> Este documento descreve o processo real de desenvolvimento do AquaGraph. Ferramentas que ainda não
> existem no repositório estão marcadas com a tarefa que as cria (ex.: "[T00-11]"); até essa tarefa ser
> concluída, o item é **planejado**, não disponível. A estratégia de testes está em [testing.md](testing.md).

---

## 1. Ciclo SDD

O AquaGraph segue o SDD (Spec-Driven Development) do `AGENTS.md` §1: problema → valor operacional → validação **antes** das escolhas tecnológicas. Em cada tarefa:

1. Ler todas as instruções e especificações relevantes antes de editar.
2. Identificar a tarefa atribuída e as dependências dela.
3. Verificar que contratos e interfaces estão estáveis; se houver pendência, registrar o bloqueio e seguir com tarefas independentes.
4. Implementar a menor fatia completa que entregue valor verificável.
5. Verificar os critérios de aceite com evidência concreta.
6. Atualizar a documentação para refletir o estado real.
7. Reportar no formato obrigatório de entrega (`AGENTS.md` §4).

**Ordem de leitura ao retomar uma sessão** (`CLAUDE.md`):

1. [`PROJECT_STATE.md`](../PROJECT_STATE.md): onde o trabalho parou e o próximo passo exato.
2. [`PLANO_MESTRE.md`](../PLANO_MESTRE.md) e, em `docs/plano/05-marcos.md` §5.6, o marco atual.
3. O capítulo do tema da tarefa em `docs/plano/` (cap. 1 decisões; cap. 2 arquitetura; cap. 3 contrato e dados; cap. 4 visual).
4. As regras obrigatórias do [`AGENTS.md`](../AGENTS.md).

## 2. Ambiente

### 2.1 Python e venv (DEC-025)

- O venv fica **fora de pastas sincronizadas**. Nesta máquina: `C:\Users\lucas\.venvs\aquagraph`. Não se usa `.venv` na raiz: o OneDrive sincronizaria milhares de arquivos e travaria arquivos em uso.
- Aceita-se qualquer Python **3.12.x** (hoje, 3.12.0). As ferramentas `preparation.py`/`validate_net3.py` exigem major.minor = 3.12.
- **Nunca** use o `python` do PATH, que é 3.13.
- Nos comandos, `<venv>\Scripts\python.exe` designa o Python do venv; nesta máquina, `C:\Users\lucas\.venvs\aquagraph\Scripts\python.exe` (Git Bash: `/c/Users/lucas/.venvs/aquagraph/Scripts/python.exe`).
- **Git Bash:** `PYTHONIOENCODING=utf-8` (ou `PYTHONUTF8=1`) antes do comando.
- **PowerShell 5.1:** código Python em arquivos `.py`, nunca `python -c` com aspas. Não gere arquivos com o redirecionamento `>`: ele grava UTF-16LE com BOM (ou UTF-8 com BOM, conforme o perfil).
- Use `-B` em todo comando, para não gerar `__pycache__` dentro do OneDrive.
- Verificação do ambiente [T00-11]: `<venv>\Scripts\python.exe -B tools\verificar_ambiente.py` (a partir de `implement/`), rodada no início de cada sessão. Confere o Python 3.12, compara os pins de `implement/requirements.txt` com as versões instaladas, importa `wntr` e `streamlit` (e os demais pacotes quando fixados), imprime um JSON e sai com código ≠ 0 se houver divergência. Complementa o `pip check`, que não detecta a falta do `six`.

### 2.2 Dependências (AGENTS.md §5, DEC-027)

- Só entra pacote quando a biblioteca padrão e a stack aprovada não bastam. Antes de adicionar: verificar a stack e a biblioteca padrão, justificar por escrito e registrar em `docs/decisoes.md`.
- Pins exatos em `implement/requirements.txt` (só as diretas) e `implement/requirements-lock.txt` (`pip freeze` de um venv limpo) [T00-11]. O lock é gerado por `implement/tools/gerar_lock.py` (UTF-8 sem BOM, LF), nunca pelo `>` do PowerShell.
- Cada pacote entra no marco em que é usado, em commit próprio que atualiza `requirements.txt`, o lock e a DEC-027. A lista de pacotes planejados e o marco de entrada de cada um estão no `AGENTS.md` §4-A ("Planejadas (DEC-027, provisória)").
- O `unittest` é o executor de testes; o pytest instalado no venv é opcional e não entra em `requirements.txt` (DEC-027, item 4).

Recriar o ambiente a partir do lock [T00-11]:

```powershell
C:\Users\lucas\.venvs\aquagraph\Scripts\python.exe -m pip install -r implement\requirements-lock.txt
C:\Users\lucas\.venvs\aquagraph\Scripts\python.exe -m pip check
C:\Users\lucas\.venvs\aquagraph\Scripts\python.exe -B implement\tools\verificar_ambiente.py
```

### 2.3 PostgreSQL local (DEC-026)

- Instância PostgreSQL **17.11** em `127.0.0.1:55432`, instalada em `%LOCALAPPDATA%\AquaGraph\PostgreSQL-17.11-5` (fora do repositório), sem serviço Windows: **não inicia com o Windows**.
- **Controle explícito:** o servidor é ligado e desligado só por `tools\postgres_dev.ps1 -Action Start|Stop|Check` (também `Status`). Aplicação e testes nunca o ligam sozinhos.
- Banco `aquagraph_dev` para desenvolvimento; banco **`aquagraph_test`** para testes (criado pelo bootstrap da TOP-05). Os testes nunca usam `aquagraph_dev` (ver [testing.md](testing.md), seção 6).
- **Segredos:** as credenciais ficam só em `%LOCALAPPDATA%` (pgpass/DPAPI); nada vai para o Git. O `pgpass.conf` do setup (com a senha do superusuário) fica restrito às ferramentas de administração do banco; os processos e os testes usam `pgpass-processos.conf` [TOP-05].
- A evidência desta máquina vai em `implement/data/environment/postgres-dev-validation-lucas.json` [TOP-03]. **Nunca** sobrescrever `postgres-dev-validation.json`, que é a evidência do PO.

## 3. Raiz do código (DEC-024)

- **`implement/` é a raiz Python.** Caminhos `src/…` e `tests/…` das specs, planos e tasks são relativos a ela (`src/…` = `implement/src/…`). Nenhum `src/` ou `tests/` é criado na raiz.
- Imports: `from src.<pacote> import …`. Sem `__init__.py` (pacotes de namespace).
- Testes em `implement/tests/test_*.py`, com `unittest`; ferramentas em `implement/tools/`.
- UI: entrada `implement/src/ui/app.py`, páginas em `implement/src/ui/pages/`, componentes em `implement/src/ui/components/`, tema em `implement/.streamlit/config.toml` [TUI-02].
- Pastas não Python: `implement/migrations/` (Alembic), `implement/config/` (TOML) e `deploy/` na raiz do repositório (DEC-053).
- **Todo comando roda a partir de `implement/`.** A partir da raiz, os testes também rodam com `PYTHONPATH=implement`.

A árvore alvo completa, com a tarefa que cria cada arquivo, está no cap. 2 §2.2; a propriedade das pastas por papel, em `agents/README.md`.

## 4. Comandos

### 4.1 Disponíveis hoje

Git Bash:

```bash
cd "/c/Users/lucas/OneDrive/Área de Trabalho/aquagraphvideo/AquaGraph/implement"
PY=/c/Users/lucas/.venvs/aquagraph/Scripts/python.exe
powershell.exe -NoProfile -ExecutionPolicy Bypass -File tools/postgres_dev.ps1 -Action Status
powershell.exe -NoProfile -ExecutionPolicy Bypass -File tools/postgres_dev.ps1 -Action Start   # se estiver parado
$PY -B -m unittest discover -s tests -v                                                        # suíte completa
```

PowerShell 5.1:

```powershell
$repo = 'C:\Users\lucas\OneDrive\Área de Trabalho\aquagraphvideo\AquaGraph'
$py   = 'C:\Users\lucas\.venvs\aquagraph\Scripts\python.exe'
Set-Location "$repo\implement"
.\tools\postgres_dev.ps1 -Action Status
& $py -B -m unittest discover -s tests -v
```

Os demais comandos de teste (arquivo único, `AQUAGRAPH_EXIGIR_PG=1`, `matriz_ca.py`) estão em [testing.md](testing.md), seção 3.

### 4.2 Sequência completa prevista (cap. 2 §2.7.1)

Copiada do cap. 2 §2.7.1. Cada comando passa a existir na tarefa indicada na tabela seguinte.

```powershell
$repo = 'C:\Users\lucas\OneDrive\Área de Trabalho\aquagraphvideo\AquaGraph'
$py   = 'C:\Users\lucas\.venvs\aquagraph\Scripts\python.exe'
Set-Location "$repo\implement"
$env:PYTHONUTF8 = '1'
$env:PGPASSFILE = "$env:LOCALAPPDATA\AquaGraph\PostgreSQL-17.11-5\pgpass-processos.conf"   # sem a senha do superusuário

.\tools\postgres_dev.ps1 -Action Status                     # não inicia com o Windows
.\tools\postgres_dev.ps1 -Action Start                      # se estiver parado
& $py -B tools\verificar_ambiente.py                        # versões, import wntr, PG, migrações
& $py -B tools\db_bootstrap.py                              # 1x por cluster; usa o pgpass.conf do setup (aquagraph_admin) só aqui
.\tools\postgres_dev.ps1 -Action PrepararAcessos            # 1x: aquagraph_app_login + pgpass-processos.conf
& $py -B -m alembic -c alembic.ini upgrade head             # schema aquagraph em aquagraph_dev
& $py -B tools\importar_preparacao.py --preparacao data\prepared\net3\reference-v1
& $py -B tools\importar_mocks.py --mocks ..\mocks
& $py -B tools\replay_ctl.py iniciar --cenario net3-reference-v1   # usa a preparação importada; o worker libera a amostra 0

# Um terminal para cada processo (ou: .\tools\aquagraph_dev.ps1 -Componente app|worker|agendador|todos)
& $py -B -m src.tasks.worker
& $py -B -m src.tasks.scheduler
& $py -B -m streamlit run src\ui\app.py --server.address 127.0.0.1 --server.port 8501
```

| Comando | Disponível a partir de |
|---|---|
| `postgres_dev.ps1 -Action Status\|Start\|Stop\|Check` | Hoje |
| `tools\verificar_ambiente.py` | T00-11 (M0) |
| `tools\db_bootstrap.py`, `postgres_dev.ps1 -Action PrepararAcessos`, `alembic … upgrade head` | TOP-05 (M1) |
| `tools\importar_preparacao.py` | TNET3-08 (M1) |
| `-m src.tasks.worker`, `-m src.tasks.scheduler`, `tools\aquagraph_dev.ps1` | TOP-06 (M2) |
| `tools\replay_ctl.py` | TOP-07 (M2) |
| `streamlit run src\ui\app.py` | TUI-02 (M2) |
| `tools\importar_mocks.py` | T01-12 (M4) |

Regras (cap. 2 §2.7.1):

- **Sempre `python -m …` a partir de `implement/`.** O `-m` coloca o cwd no `sys.path`; o Streamlit só lê o `config.toml` em `<cwd>/.streamlit/`. Por isso não há shim de `sys.path`, e rodar fora de `implement/` não é suportado: o `app.py` confere, no início, que `Path.cwd()/.streamlit/config.toml` existe e que `server.address` é de loopback no perfil `dev`.
- Nunca use o `python` do PATH, que é 3.13 (DEC-025).
- No PowerShell, não use `python -c` com aspas; prefira as ferramentas `.py`.
- A interface escuta só em `127.0.0.1`.
- `-B` evita `__pycache__` dentro do OneDrive.
- `.\tools\postgres_dev.ps1` roda direto, porque a ExecutionPolicy CurrentUser é `RemoteSigned`.

A configuração por variáveis de ambiente (`implement/.env.example`, T00-17) está no cap. 2 §2.7.2.

## 5. Ciclo de um passo

Cada passo do plano é **uma tarefa e um commit** (DEC-020; `docs/plano/05-marcos.md` §5.6).

### 5.1 Preparado (antes de iniciar; `docs/plano/05-marcos.md` §5.10.1)

1. Dependências da tarefa `Concluída`.
2. Decisões necessárias registradas (provisórias valem) e seção do contrato aplicada.
3. Fixture disponível no catálogo.
4. Arquivo de teste nomeado.
5. Recursos externos disponíveis e isolados: banco `aquagraph_test` para testes, porta e diretórios de saída fora do repositório.
6. Lista de arquivos permitidos definida.

Sem isso, a tarefa fica `Bloqueada` e não `Em execução`.

### 5.2 Procedimento comum (`docs/plano/05-marcos.md` §5.5.3)

1. `git status` limpo e branch `feature/mvp-aquagraph`.
2. Implementar só os arquivos da tarefa.
3. `<venv>\Scripts\python.exe -B -m unittest discover -s tests -v` a partir de `implement/`.
4. Atualizar o `PROJECT_STATE.md` (§5.11).
5. Stage seletivo (`git add <arquivos>`, nunca `git add .` ou `-A`).
6. Conferir `git diff --cached`: nenhum segredo e nenhum arquivo fora do escopo.
7. Commit com a mensagem de §5.11.3 (seção 7 abaixo).

O fechamento de marco é um passo próprio: suíte com `AQUAGRAPH_EXIGIR_PG=1` (a partir do M1), relatório de aceite por `tools/matriz_ca.py --marco Mx`, relatório do marco em `implement/reports/marcos/Mx.md`, revisão independente nos marcos críticos e push da branch (ver [testing.md](testing.md), seção 9, e `docs/plano/05-marcos.md` §5.5.3).

### 5.3 Pronto por tarefa (`docs/plano/05-marcos.md` §5.10.2)

1. **Escopo:** `git diff --stat` contém só os arquivos previstos. Fora deles, só `PROJECT_STATE.md` e, quando o comportamento muda, a spec ou o README do pacote.
2. **Critério de pronto da tarefa** ("Pronto quando" ou coluna Evidência do `tasks.md`) atendido, com evidência concreta: saída de teste, comando ou captura.
3. **Suíte completa** verde a partir de `implement/`. Nenhum teste de banco pulado quando a tarefa toca o banco. Testes novos com `@rastreia` quando verificam um CA, e nomes `test_<funcionalidade>_<cenário>_<resultado>`.
4. **Guardas** `test_arquitetura` e `test_contrato_modelos` verdes. Nenhuma mudança de contrato fora de um passo TCV com DEC, salvo a §5.4/§5.5 na TOP-01, com as mesmas regras (AGENTS.md §2, regra 4; §3, regra 7).
5. **Dependências:** nenhuma nova sem DEC e pin em `implement/requirements.txt` (AGENTS.md §5); `verificar_ambiente.py` verde.
6. **Documentação:** spec, `tasks.md` ou README do pacote atualizados quando o comportamento muda; `PROJECT_STATE.md` atualizado (§5.11).
7. **Rotulagem:** mock, sintético, simulado e ilustrativo identificados; nenhuma métrica sem lastro; nenhuma heurística apresentada como modelo treinado (AGENTS.md §2, regras 8–10).
8. **Segurança:** `git diff --cached` sem credenciais; stage seletivo.
9. **Commit** atômico com o ID da tarefa (§5.11.3).
10. **Verificações não executadas** declaradas como "não executado", com motivo (AGENTS.md §2, regra 11).

Os itens 4 e 5 passam a ser verificáveis quando as respectivas ferramentas existirem (`test_arquitetura` na T00-12, `test_contrato_modelos` na T00-13, `verificar_ambiente.py` na T00-11).

## 6. Decisões (DEC-021)

- **Registro único:** [`docs/decisoes.md`](decisoes.md) é o único registro de decisões, numerado `DEC-NNN` em sequência e sem reutilização. Uma DEC substituída mantém o texto e recebe a nota "Substituída por DEC-NNN" ou "Atualização (DEC-NNN)".
- **Pasta de ADRs aposentada:** `docs/architecture/decisions/` não é usada (o README da pasta traz o aviso; `0000-template.md` permanece só como histórico).
- **Status:** os definidos em `docs/decisoes.md` §1 (Decisão Aceita, Proposta Técnica, Decisão Pendente, Hipótese Provisória, "Provisória — aguarda ratificação do PO" e "Decisão do usuário/colaborador"); quando uma DEC mistura status, cada item indica o seu.
- **Formato** de uma DEC nova (DEC-021, item 4): **Chave(s)**, **Status**, **Contexto** (C-xx, PND-xxx, nº da decisão do PO, documentos), **Decisão** (concreta e com parâmetros), **Alternativas consideradas**, **Consequências**, **Artefatos afetados** (arquivos e tarefas) e **Como reverter**.
- **Decisões provisórias (DEC-019):** decisões reservadas ao PO são adotadas com o status "Provisória — aguarda ratificação do PO" e implementadas de forma fácil de reverter. Todo passo que implementa uma DEC registra a tarefa, o commit e os arquivos no `PROJECT_STATE.md` §9, o **mapa de reversão**.
- Pendências que não podem ser decididas agora vão para `docs/pendencias.md` (PND-NNN).

## 7. Branch, commits e push (DEC-020)

- Trabalho na branch `feature/mvp-aquagraph`. Nunca commitar nem fazer push na `main`.
- Cada passo concluído e verificado vira **um commit atômico**, com o ID da tarefa na mensagem e o `PROJECT_STATE.md` atualizado no mesmo commit.
- Push da branch somente ao fim de cada marco verificado; nunca `--force`.
- Nenhuma alteração destrutiva nem reescrita de trabalho alheio (AGENTS.md §2, regra 5). Em particular, a cópia de trabalho nunca é regravada com `git checkout --` sem autorização explícita do usuário registrada no `PROJECT_STATE.md` (`docs/plano/05-marcos.md` §5.8, R08).

Mensagem de commit (`docs/plano/05-marcos.md` §5.11.3):

```text
<tipo>(<escopo>): <ID> <resumo no imperativo, até 72 caracteres>

Tarefas: <ID>[, <ID>]
Critérios: <CA ou critério> — <resultado> (<evidência curta>)
Testes: PY -B -m unittest discover -s tests -v → Ran <n> tests OK (<k> pulados)
Não executado: <item — motivo> | nenhum
Limitações: <…> | nenhuma
Contrato/decisões: <nenhuma | TCV-xx | DEC-0xx provisória>

<rodapé de atribuição exigido pela sessão>
```

Tipos: `feat`, `fix`, `test`, `docs`, `refactor`, `build`, `chore`, `data`, `style`. O escopo é a área (`f01`…`f10`, `replay`, `worker`, `persistencia`, `contrato`, `mocks`, `ui`, `deploy`, `estado`, `decisoes`). O commit se localiza depois com `git log --grep <ID>`.

## 8. Documentação sincronizada

- Mudança de comportamento atualiza, no mesmo passo, a spec, o `tasks.md` ou o README do pacote (AGENTS.md §1, item 6).
- Mudança de contrato compartilhado atualiza, no mesmo commit, os consumidores, as specs e as suítes de validação afetadas (AGENTS.md §3, regra 7; DEC-032).
- O `PROJECT_STATE.md` é o registro central de estado: §1 (onde estamos e próximo passo exato), §4 (progresso), §6 (bloqueios), §8 (último relatório de entrega) e §9 (mapa de reversão), conforme `docs/plano/05-marcos.md` §5.11.
