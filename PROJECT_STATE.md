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
| **Branch de trabalho** | `feature/mvp-aquagraph` (base `main` @ `0e6d380`) |
| **Marco atual** | M0 — Fundação e governança · passo 9/15 concluído |
| **Passo deste commit** | T00-11 — dependências fixadas e verificação do ambiente (DEC-027, itens 4 e 7 e tabela de pacotes; DEC-025, item 3; cap. 2 §2.2.2 e §2.2.4): `implement/requirements.txt` (só as 9 diretas do "1º commit de ambiente" da DEC-027, com pins exatos, linha `# -*- coding: utf-8 -*-` para o pip e comentário apontando para a DEC-027; sem pytest); `implement/requirements-lock.txt` (44 pins, `pip freeze` de um venv limpo, gerado por `tools/gerar_lock.py`, UTF-8 sem BOM e LF); `implement/tools/gerar_lock.py` (biblioteca padrão: venv descartável em `%TEMP%` → `pip install -r requirements.txt` → `pip check` → `pip freeze` por `subprocess` → grava UTF-8 sem BOM e LF → apaga o venv); `implement/.gitattributes` (`requirements*.txt text eol=lf`); `implement/tools/verificar_ambiente.py` (Python 3.12, pins × `importlib.metadata.version`, `--lock` para conferir também o lock, `import wntr` e `streamlit` — e psycopg/sqlalchemy/alembic/apscheduler/sklearn quando fixados —, `src`/`tests` concorrentes no site-packages, JSON na saída e código 1 se divergir); `implement/tests/test_verificar_ambiente.py` (8 testes; rejeita BOM, NUL e CR nos dois arquivos); `AGENTS.md` §4-A: `six`, `python-dateutil` e `streamlit` passam de "Planejadas" para "Verificada" (regra da própria §4-A; DEC-027, Artefatos afetados) (`git log --grep T00-11`) |
| **Hash do passo anterior** | `d52f581` |
| **Próximo passo exato** | **M0 · passo 10/15 · T00-17** `feat(config)`: configuração e regras versionadas (linha T00-17 de `docs/plano/05-marcos.md` §5.4.1; conteúdo inicial das regras em `docs/plano/01-decisoes.md` §1.5; `docs/plano/02-arquitetura.md` §2.5.8 — `Configuracao`, `carregar_configuracao(ambiente=None, …)` e `carregar_regras(versao, diretorio)` com `tomllib` — e §2.7.2 — `implement/.env.example` e funcionamento do `carregar_configuracao`; árvore em §2.2.2 e §2.2.3; DEC-019). Arquivos: `implement/config/regras-v1.toml` (todas as seções do §1.5 do cap. 1, `[meta]`…`[f09]`, inclusive `[validacao_fisica]`, `[operacao]`, `[f06]` e `[f08]`), `implement/config/README.md` (semântica e versionamento das regras), `implement/src/config.py` (`carregar_configuracao`, `carregar_regras`; só biblioteca padrão), `implement/.env.example` (variáveis sem segredos do §2.7.2), `implement/README.md` (instalação, execução e testes, comandos do §2.7) e `implement/tests/test_config.py`. Critério de pronto: todas as seções do §1.5 do cap. 1 presentes e todo parâmetro lido com o tipo esperado; variáveis de ambiente prevalecem sobre o `.env` e sobre o TOML onde a DEC prevê (ex.: `AQUAGRAPH_ASSISTENTE_HABILITADO`); nenhum segredo versionado (DEC-019); suíte verde e `tools/verificar_ambiente.py` verde (§5.10.2, item 5) |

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
| Testes | unittest, a partir de `implement/`: `-B -m unittest discover -s tests -v` → `Ran 30 tests ... OK` (~13 s) |
| PostgreSQL | **17.11, instalado em 2026-11-02** via `implement/tools/setup_postgres_dev.ps1`: `127.0.0.1:55432`, banco `aquagraph_dev`, usuário `aquagraph_dev`, só loopback, sem serviço Windows. Binários, dados e credenciais ficam em `%LOCALAPPDATA%\AquaGraph\PostgreSQL-17.11-5`, fora do repositório. SHA-256 do ZIP `80379b2c…f82f`, igual ao de `implement/tools/POSTGRES-DEV.md`. Smoke test aprovado. Não sobrescrever `implement/data/environment/postgres-dev-validation.json` (evidência do PO): a evidência desta máquina vai em arquivo separado (TOP-03, M1) |
| Ollama / LLM | Ausente. F09 fica para o M16, e a instalação depende de nova confirmação do usuário |
| Docker | Ausente (não é necessário no escopo local) |
| Material de planejamento | Cópia local, **não versionada**, dos relatórios de leitura e dos experimentos de planejamento: `C:\Users\lucas\.aquagraph\planejamento-2026-11-02\` (ex.: spike do mapa e capturas via CDP). Não é evidência: cada experimento é refeito no repositório pela tarefa correspondente |

Cuidados conhecidos:
- `core.autocrlf=true`: artefatos com SHA-256 em manifesto precisam de regra `-text` no `.gitattributes` (DEC-041: hash LF calculado em memória).
- No PowerShell 5.1, `python -c "..."` perde as aspas. Prefira scripts `.py` ou o Git Bash. Não gere arquivos com `>` no PowerShell 5.1 (sai em UTF-16).
- `validate_net3.py` e `prepare_net3.py` só escrevem num `--output` novo. Em verificações, use um diretório fora do repositório e nunca rode `--acquire` sem necessidade.

---

## 4. Progresso por marco

| Marco | Objetivo | Estado | Passos (feitos/total) | Último commit conhecido | Push (hash) |
|---|---|---|---|---|---|
| M0 | Fundação e governança | 🟡 em andamento | 9/15 | este (T00-11) | — |
| M1 | PostgreSQL local e base fixa Net3 persistida | ⚪ | 0/9 | — | — |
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
| **Total** | | | **9/189** | | |

Legenda: ⚪ não iniciado · 🟡 em andamento · ✅ concluído e verificado · ⛔ bloqueado

### Tarefas do marco atual (M0)

Estados conforme a DEC-020: `Planejada`, `Pronta`, `Em execução`, `Bloqueada`, `Em revisão`, `Concluída`, `Verificada`, `Integrada`.

| Passo | ID | Descrição | Estado | Commit |
|---|---|---|---|---|
| — | T00-01 | `CLAUDE.md` + `PROJECT_STATE.md` (retomada entre sessões) | Concluída | `078a34e` |
| 1 | T00-02 | Plano mestre e capítulos em `docs/plano/` | Concluída | `760bd39` |
| 2 | T00-03 | DECs de governança e fundação em `docs/decisoes.md` | Concluída | `cf6a56d` |
| 3 | T00-04 | DECs de dados, domínio e replay; PNDs novas | Concluída | `1f7101a` |
| 4 | T00-05 | DECs de features, UI e escopo; cap. 1 reduzido às tabelas | Concluída | `54d89ad` |
| 5 | T00-06 | Renumeração de CA/RF, matriz e índice de specs | Concluída | `db83ecb` |
| 6 | T00-07 | Auditoria, pendências e coordenação sincronizadas | Concluída | `6a958f1` |
| 7 | T00-09 | Raiz do código e propriedade (AGENTS.md §4-A, agents/README, specs/README) | Concluída | `0c04895` |
| 8 | T00-10 | `testing.md`, `development.md`, ADR marcado "não usado" | Concluída | `d52f581` |
| 9 | T00-11 | `requirements.txt` + lock, `.gitattributes`, `verificar_ambiente.py` | Concluída | este — `git log --grep T00-11` |
| 10 | T00-17 | `src/config.py`, `config/regras-v1.toml`, `.env.example` | Pronta | — |
| 11 | T00-12 | Teste de arquitetura | Planejada | — |
| 12 | T00-13 | Conformidade contrato ↔ modelos | Planejada | — |
| 13 | T01-11 | Invariantes do modelo | Planejada | — |
| 14 | T00-14 | Relatório de aceite (`matriz_ca.py`, `config/marcos.toml`) | Planejada | — |
| 15 | — | Fechamento do M0 + 1º push (`git push -u origin feature/mvp-aquagraph`) | Planejada | — |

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
| R12 | Permissão de push em `origin` ainda não testada | Fechamento dos marcos | Testar no fechamento do M0; nunca `--force` | Push aceito |
| PND-012/013/014 | VPS, domínio, backups externos e Tailscale | M15 só prepara artefatos | Nada a executar sem autorização | Autorização do PO/usuário |
| DEC-050 | Instalação do Ollama/Nemotron (F09) | M16 | Perguntar ao usuário ao chegar no M16 | Confirmação do usuário |

---

## 7. Histórico de sessões

| Data | Sessão | O que foi feito | Commits |
|---|---|---|---|
| 2026-11-02 | 1 | Clone; branch `feature/mvp-aquagraph`; leitura integral do repositório (10 agentes); venv Python 3.12 e 22 testes verificados; decisões do usuário registradas; PostgreSQL 17.11 dev instalado; plano mestre elaborado (linha de base em 5 capítulos, revisão adversarial) e versionado; DECs de governança e fundação registradas; DECs de dados, domínio e replay registradas e PNDs atualizadas (PND-020/021/022 abertas); DECs de features, UI e escopo registradas e cap. 1 reduzido às tabelas; renumeração de CA e RF da DEC-023 aplicada (validação, requisitos, implantação §9 e índice de specs); auditoria, pendências e coordenação sincronizadas com o estado real; raiz do código `implement/` e propriedade de pastas aplicadas (AGENTS.md §4-A, agents/README, specs/README e tasks.md); estratégia real de testes e desenvolvimento documentada (`docs/testing.md`, `docs/development.md`) e pasta de ADR marcada "não usado"; dependências fixadas (`requirements.txt` + lock gerado por `gerar_lock.py`), `.gitattributes` e `verificar_ambiente.py`, com instalação comprovada num venv descartável em `%TEMP%` só a partir do lock | `078a34e`, `02377f8`, `760bd39`, `cf6a56d`, `1f7101a`, `54d89ad`, `db83ecb`, `6a958f1`, `0c04895`, `d52f581`, T00-11 |

---

## 8. Último relatório de entrega

Passo: M0 · 9/15 · tarefa T00-11 · commit: este (`git log --grep T00-11`) · passo anterior: `d52f581` · 2026-11-02
Tarefa(s): T00-11 · Papel exercido: Coordenação (linha T00-11 de `docs/plano/05-marcos.md` §5.4.1), com o Papel 2 — Dados e Integração, dono de `implement/tools/**` e de `implement/requirements*.txt` (com aprovação do Papel 1), e o Papel 1 — Especificação e Produto para o `AGENTS.md` (`agents/README.md`, complemento da propriedade; DEC-020, item 7) · Branch: `feature/mvp-aquagraph`

1. **Tarefas concluídas:** T00-11 — dependências fixadas e verificação do ambiente (DEC-027, itens 4 e 7 e linha "1º commit de ambiente" da tabela; DEC-025, item 3). `implement/requirements.txt`: só as 9 diretas (`wntr==1.5.0`, `numpy==2.5.4`, `pandas==3.1.0`, `scipy==1.18.1`, `networkx==3.7`, `matplotlib==3.11.2`, `six==1.17.0`, `python-dateutil==4.0.0`, `streamlit==1.66.1`), comentário apontando para a DEC-027 e o marco de entrada dos demais pacotes; sem pytest; primeira linha `# -*- coding: utf-8 -*-` (sem a declaração, o pip 23.2.1 de um venv novo decodifica o arquivo pela codificação do sistema, cp1252). `implement/tools/gerar_lock.py` (biblioteca padrão): exige Python 3.12, cria venv descartável com `venv` em `%TEMP%` (recusa caminho dentro do repositório), `pip install -r requirements.txt`, `pip check`, `pip freeze` por `subprocess`, ordena pelo nome PEP 503, rejeita linha sem pin exato, grava UTF-8 sem BOM com LF e apaga o venv (`--manter-venv` para diagnóstico). `implement/requirements-lock.txt`: 44 pins gerados por ele. `implement/.gitattributes`: `requirements*.txt text eol=lf`. `implement/tools/verificar_ambiente.py`: Python 3.12; pins de `requirements.txt` (e, com `--lock`, de todo o lock, mais a coerência requirements × lock) contra `importlib.metadata.version`; `import wntr` e `streamlit` (e `psycopg`, `sqlalchemy`, `alembic`, `apscheduler`, `sklearn` quando estiverem fixados); pacotes `src`/`tests` concorrentes no site-packages (R6 do cap. 2); JSON em UTF-8 na saída e código 1 se houver divergência; PostgreSQL e migrações listados em `nao_verificado` (entram no M1). `implement/tests/test_verificar_ambiente.py`: 8 testes (bytes sem BOM, NUL e CR nos dois arquivos; diretas do M0; lock com as diretas e sem pytest; pin inexato rejeitado; versão divergente ou ausente reprovada; Python fora da 3.12 reprovado; CLI `--lock` aprovada no ambiente atual; formatação do lock). `AGENTS.md` §4-A: `six`, `python-dateutil` e `streamlit` (com versão) passam de "Planejadas" para "Verificada", pela regra da própria §4-A e pelos Artefatos afetados da DEC-027.
2. **Arquivos alterados:** `implement/requirements.txt` (novo), `implement/requirements-lock.txt` (novo), `implement/.gitattributes` (novo), `implement/tools/gerar_lock.py` (novo), `implement/tools/verificar_ambiente.py` (novo), `implement/tests/test_verificar_ambiente.py` (novo), `AGENTS.md` (modificado, §4-A), `PROJECT_STATE.md` (modificado).
3. **Critérios verificados e evidências:**

   | Critério ("Pronto quando", `docs/plano/05-marcos.md` §5.4.1) | Resultado observado | Evidência |
   |---|---|---|
   | Um venv descartável fora do repositório instala só a partir do lock | Venv novo em `C:\Users\lucas\AppData\Local\Temp\aquagraph-prova-lock-T00-11` (Python 3.12.0, pip 23.2.1, 0 pacotes antes) instalou os 44 pins; `pip freeze` igual ao lock; `pip check` limpo; `import wntr, six, streamlit` OK; suíte completa verde nele; venv apagado depois | `pip install -r requirements-lock.txt` → `Successfully installed … wntr-1.5.0`; `diff` freeze × lock → sem diferenças; `pip check` → `No broken requirements found.`; `wntr 1.5.0 six 1.17.0 streamlit 1.66.1`; `Ran 30 tests in 12.760s` / `OK`; listagem de `%TEMP%` → nenhum `aquagraph-prova*`/`aquagraph-lock*` |
   | O lock é gerado por `gerar_lock.py` (UTF-8 sem BOM, LF; nunca por `>` do PowerShell) | Lock gravado pelo próprio script (`write_bytes`), com o venv descartável `aquagraph-lock-*` apagado ao fim | saída `lock gravado em …\implement\requirements-lock.txt (venv descartável C:\Users\lucas\AppData\Local\Temp\aquagraph-lock-o854nrwk, apagado)`; bytes: CR 0, NUL 0, sem BOM (nos dois arquivos e nos dois scripts); `git check-attr` → `text: set`, `eol: lf` para `requirements.txt` e `requirements-lock.txt` |
   | `verificar_ambiente.py` confirma Python 3.12, os pins e `import wntr` | No venv de trabalho: `"ok": true`, Python 3.12.0, 9 pins ok, `wntr` 1.5.0 e `streamlit` 1.66.1 importados, saída 0; no venv descartável com `--lock`: 53 conferências (9 + 44) ok, saída 0 | `-B tools/verificar_ambiente.py` → `exit=0`; `--lock` no venv descartável → `ok True python 3.12.0`, `pins conferidos 53 todos ok True` |
   | Divergência sai com código ≠ 0 (DEC-025, item 3; P1/P2) | Sem o `six` no venv descartável, o `pip check` passa e o `verificar_ambiente.py` reprova | `pip uninstall -y six`; `pip check` → `No broken requirements found.` (saída 0); `verificar_ambiente.py` → `exit=1`, divergências `six (requirements): esperada 1.17.0, instalada None` e `import wntr: ModuleNotFoundError: No module named 'six'` |
   | O teste rejeita BOM e bytes NUL nos dois arquivos | `test_requirements_e_lock_bytes_sem_bom_nul_nem_cr_aceitos` verifica BOM UTF-8/UTF-16, NUL e CR em `requirements.txt` e `requirements-lock.txt` | `-p "test_verificar_ambiente.py"` → `Ran 8 tests in 18.789s` / `OK` |
   | Pins só do que é usado a partir deste marco (DEC-027) | `requirements.txt` = 9 diretas do "1º commit de ambiente"; banco, agendador, pydeck/altair, websockets e scikit-learn ficam para os marcos da DEC-027; pytest fora dos dois arquivos | `test_requirements_diretas_do_primeiro_commit_de_ambiente_fixadas` e `test_lock_contem_as_diretas_com_a_mesma_versao_e_sem_pytest` passaram |
   | Escopo (§5.10.2, item 1) | Os 6 arquivos da linha T00-11, `PROJECT_STATE.md` e `AGENTS.md` §4-A (justificado no item 5) | `git status --short` |

4. **Testes executados e resultado:**

   | Teste ou comando | Resultado | Saída relevante |
   |---|---|---|
   | `-B -m unittest discover -s tests -v` (a partir de `implement/`, venv de trabalho) | passou | `Ran 30 tests in 12.534s` / `OK` (22 existentes + 8 novos; 0 pulados) |
   | `-B -m unittest discover -s tests -p "test_verificar_ambiente.py" -v` | passou | `Ran 8 tests in 18.789s` / `OK` |
   | Suíte completa no venv descartável instalado só do lock | passou | `Ran 30 tests in 12.760s` / `OK` |
   | `-B tools/verificar_ambiente.py` (venv de trabalho) e `--lock` (venv descartável) | passou | `"ok": true`, saída 0 nos dois |
   | `-B tools/gerar_lock.py --saida requirements-lock.txt` | passou | 44 pins; `No broken requirements found.`; venv descartável apagado |

   Verificações não executadas: PostgreSQL acessível e migrações em head no `verificar_ambiente.py` — não implementados, entram com o M1 (TOP-04/TOP-05) e aparecem em `nao_verificado` no JSON; instalação do lock em Linux (Dockerfile `python:3.12-slim`) — fora do escopo local (M15); reinstalação do lock no venv de trabalho (comando da DEC-027, item 7) — não executada porque o venv de trabalho já tem exatamente as versões do lock (`diff` freeze × lock só mostra `pytest`, `pluggy`, `iniconfig`, `Pygments` e `colorama`, do pytest opcional).
5. **Limitações e pendências:**
   - O lock foi gerado em Windows (cabeçalho "Python 3.12.0 (win32)"). O `pip freeze` não guarda marcadores de plataforma; a instalação em Linux (M15) precisa ser conferida quando o Dockerfile existir.
   - `AGENTS.md` §4-A não está na lista de arquivos da linha T00-11, mas a regra da própria §4-A ("cada pacote só passa para a tabela 'Verificada' no commit que o instala e testa"), a linha T00-09 e os Artefatos afetados da DEC-027 pedem a mudança neste commit; só as três linhas do "1º commit de ambiente" foram movidas.
   - `docs/development.md` e `docs/testing.md` ainda marcam `verificar_ambiente.py` e `gerar_lock.py` como "[T00-11]" (planejado). Os comandos documentados funcionam como descritos; a troca da marcação fica para a próxima sincronização documental, fora do escopo deste passo.
   - O `verificar_ambiente.py` procura `src`/`tests` concorrentes só no `purelib`/`platlib` do interpretador; a exigência de que `src` resolva para `implement/src` é do `test_arquitetura` (T00-12).
6. **Mudanças de contrato ou decisões necessárias:** nenhuma mudança de contrato. DEC-027 (itens 4 e 7; 1º commit de ambiente) e DEC-025 (item 3) implementadas; ambas provisórias, aguardando ratificação do PO (PND-020).
   Impacto em migrações: nenhum.

---

## 9. Decisões provisórias e mapa de reversão

O texto integral de cada DEC está só em `docs/decisoes.md` §2 (copiado do cap. 1 nas
tarefas T00-03, T00-04 e T00-05); `docs/plano/01-decisoes.md` guarda só as tabelas §1.4–§1.12. Esta tabela é o **mapa de reversão** (DEC-019): sempre que
um passo implementar uma decisão, registre aqui o ID da tarefa, o commit e os arquivos.

| DEC | Chave | Status | Desvio da resolução recomendada? | Commits (tarefa → hash) | Arquivos e módulos que a implementam |
|---|---|---|---|---|---|
| DEC-019 | politica-provisorias | Decisão do usuário/colaborador (decisão 1) | Não | T00-03 → `cf6a56d`; T00-04 → `1f7101a`; T00-10 → `d52f581` (descrição) | `docs/decisoes.md` (§1: dois status novos; DEC-019); `docs/pendencias.md` (PND-020 aberta, com a lista à parte de desvios C-08, C-22 e C-07); `docs/development.md` §6 (decisões provisórias e mapa de reversão no `PROJECT_STATE.md` §9) (T00-10) |
| DEC-020 | papeis-branch-push | Misto, por item: itens 3 e 4, Decisão do usuário/colaborador (decisões 4 e 7); itens 1, 2 e 5–7, Provisória — aguarda ratificação do PO (PO nº 1), adotados pelas decisões 4 e 7 do usuário | Não | T00-01 → `078a34e`; T00-03 → `cf6a56d`; T00-07 → `6a958f1`; T00-09 → `0c04895`; T00-10 → `d52f581` (descrição do processo) | `CLAUDE.md`, `docs/decisoes.md`; `docs/coordenacao-agentes.md` (cabeçalho; §4 e §11: nota "suspenso nesta execução — DEC-020", branch única `feature/mvp-aquagraph`; §6 sem estado próprio; §8: estados `Concluída` e `Verificada`; §12: commits pelo executor único) (T00-07); `AGENTS.md` §4 (nota: IDs `TASK-012`/`US-003`/`REQ-001` ilustrativos, item 6) e `agents/README.md` (nota de IDs no Papel 1, item 6; caminhos `implement/src/**` e `implement/tests/**`, nota de caminhos e tabela "Complemento da propriedade" copiada do item 7, com nota do executor único, item 1) (T00-09); `docs/development.md` §5 (um passo = uma tarefa = um commit) e §7 (branch `feature/mvp-aquagraph`, commit atômico com o ID, push só no fim do marco, formato da mensagem da §5.11.3) (T00-10) |
| DEC-021 | registro-decisoes-canonico | Provisória — aguarda ratificação do PO, adotada pela decisão 1 do usuário (DEC-019) | Não | T00-03 → `cf6a56d`; T00-05 → `54d89ad`; T00-10 → `d52f581` (itens 2 e 3) | `docs/decisoes.md` (registro único; notas "Atualização (2026-11-02)" nas DECs antigas; série DEC-019..DEC-053 completa na T00-05); item 2: `docs/architecture/decisions/README.md` (aviso "Não usado — registro canônico em `docs/decisoes.md` (DEC-021)"; texto anterior mantido como histórico; `0000-template.md` intacto); item 3: `docs/testing.md` e `docs/development.md` reescritos em pt-BR com o processo real; `docs/development.md` §6 (registro único e formato do item 4) (T00-10) |
| DEC-022 | arquivo-estado | Misto, por item: cadência (item 2), Decisão do usuário/colaborador (decisão 7); itens 1–6, Provisória — aguarda ratificação do PO (PO nº 28), adotados pela decisão 7 do usuário | Não | T00-01 → `078a34e`; T00-02 → `760bd39`; T00-03 → `cf6a56d`; T00-04 → `1f7101a`; T00-05 → `54d89ad`; T00-06 → `db83ecb`; T00-07 → `6a958f1`; T00-09 → `0c04895` | `PROJECT_STATE.md`, `CLAUDE.md`, `PLANO_MESTRE.md`, `docs/plano/`, `docs/decisoes.md`; `docs/pendencias.md` (PND-010/PND-016: artefatos versionados); `docs/plano/01-decisoes.md` reduzido às §1.4–§1.12 (texto das DECs só em `docs/decisoes.md`) e descrição do cap. 1 no `PLANO_MESTRE.md` (T00-05); `docs/plano/05-marcos.md` l. 503 (critério de saída do M0 reescrito para não encontrar a si mesmo, T00-06); itens 5 e 6, sincronização documental (T00-07): `docs/auditoria.md` (§7 "Sincronização do estado em 2026-11-02" e notas "Atualizado em 2026-11-02" nas §§1–6, só com acréscimos), `docs/pendencias.md` (notas nas PND-010/016 e PND-017, citação do antigo cap. 1 §1.3 → `docs/decisoes.md` §2, seção "sincronização do estado (T00-07)"), `docs/coordenacao-agentes.md` (§1 notas e classificação, §3 Papel 4, §6 apontando para o `PROJECT_STATE.md`, §9 e §10 notas); item 5, `AGENTS.md` (T00-09): segundo "## 4." renomeado "## 4-A. Stack Verificada" sem renumerar §5 e §6, com nota de numeração |
| DEC-023 | numeracao-ca-rf | Provisória — aguarda ratificação do PO (PO nº 2), adotada pela decisão 1 do usuário (DEC-019) | Não | T00-03 → `cf6a56d` (registro); T00-06 → `db83ecb` (aplicação); T00-07 → `6a958f1` (conferência em `docs/auditoria.md` e `docs/pendencias.md`, sem renumeração); T00-10 → `d52f581` (descrição) | `docs/decisoes.md` (DEC-023); `docs/validacao.md` (§1: numeração e vocabulário único de status; §2 "CA-001 a CA-022", rastreio de CA-019/CA-020 a RF-016/RF-017; matriz com CA-001…CA-022 e CA-037…CA-054; §5 "CA-037 a CA-054"); `docs/requirements.md` (§3.1 e §3.2: RF-016/RF-017; RF-014 → CA-037, RF-015 → CA-038; status no vocabulário único; seções 1–4 na ordem do item 5); `docs/implantacao.md` §9 ("CA-037–054"); `docs/specs/README.md` (índice com os IDs novos e trilhas transversais); `docs/architecture/SDD.md` (l. 43, faixa de CAs); `docs/plano/05-marcos.md` (critério de saída do M0: busca que não encontra a si mesma); `docs/testing.md` §1 (rótulo "Verificado em demonstração … não é validação operacional") e §7 (numeração dos alvos de `@rastreia` e matriz prevista CA-001…CA-022, CA-037…CA-054) (T00-10) |
| DEC-024 | raiz-codigo | Provisória — aguarda ratificação do PO (PO nº 3), adotada pela decisão 1 do usuário (DEC-019) | Não | T00-03 → `cf6a56d` (registro); T00-09 → `0c04895` (aplicação); T00-10 → `d52f581` (descrição) | `docs/decisoes.md` (DEC-024; nota na DEC-005); `AGENTS.md` §4-A (nota "Raiz do código"; Frontend "Web App Python em `implement/src/ui/`") e §5 (`implement/requirements.txt`); `agents/README.md` (caminhos `implement/src/**`/`implement/tests/**`; `src/domain/models/**` → `implement/src/domain/**`; `src/components/**` → `implement/src/ui/components/**`); `docs/specs/README.md` §1 e §3 (caminhos relativos a `implement/`); nota de topo "Caminhos relativos a `implement/` (DEC-024)" nos 10 `docs/specs/*/tasks.md` (T00-09); `docs/development.md` §3 (raiz `implement/`, imports `from src.`, sem `__init__.py`, comandos a partir de `implement/`) e `docs/testing.md` §2 (T00-10) |
| DEC-025 | venv-externo | Misto, por item: caminho do venv nesta máquina, Decisão do usuário/colaborador (local); regra geral do item 1 e itens 2–5, Provisória — aguarda ratificação do PO (PO nº 19), adotados pela decisão 1 do usuário | Não | T00-03 → `cf6a56d` (registro); T00-10 → `d52f581` (documentação do setup); T00-11 → este (item 3: `verificar_ambiente.py`) | (ambiente local; §3); `docs/decisoes.md` (DEC-025; nota na DEC-002); `docs/development.md` §2.1 (venv fora do OneDrive, Python 3.12.x, nunca o `python` do PATH, `-B`, cuidados do Git Bash e do PowerShell 5.1, `verificar_ambiente.py` [T00-11]) e `docs/testing.md` §2 (T00-10); item 3: `implement/tools/verificar_ambiente.py` (Python 3.12, pins de `requirements.txt` e, com `--lock`, do lock × `importlib.metadata.version`, `import wntr`/`streamlit` e dos pacotes de banco/agendador/sklearn quando fixados, `src`/`tests` concorrentes no site-packages, JSON e saída 1 se divergir; PostgreSQL e migrações declarados "não verificados" até o M1) e `implement/tests/test_verificar_ambiente.py`; §2 deste arquivo (comando no início da sessão) (T00-11) |
| DEC-026 | postgres-local | Misto, por item: item 1, Decisão do usuário/colaborador (decisão 2); itens 2–6, Provisória — aguarda ratificação do PO (PO nº 19), adotados pela decisão 2 do usuário | Não | instância instalada fora do repositório (registrada em `02377f8`); T00-03 → `cf6a56d` (registro); T00-10 → `d52f581` (item 3 e regras de teste do item 4, documentados) | (ambiente local; §3); `docs/decisoes.md` (DEC-026; nota na DEC-018); `docs/testing.md` §6 (banco `aquagraph_test`, `CasoPostgres`, pulo com motivo explícito, falha com `AQUAGRAPH_EXIGIR_PG=1`, testes nunca ligam o servidor, `pgpass-processos.conf`, `NullPool`) e `docs/development.md` §2.3 (controle explícito, segredos fora do Git, evidência separada) (T00-10) |
| DEC-027 | dependencias | Provisória — aguarda ratificação do PO (PO nº 20), adotada pela decisão 1 do usuário (DEC-019) | Não | T00-03 → `cf6a56d` (registro); T00-04 → `1f7101a` (PND-011); T00-09 → `0c04895` (AGENTS.md); T00-10 → `d52f581` (item 4 e política, documentados); T00-11 → este (item 7 e 1º commit de ambiente da tabela de pacotes; AGENTS.md §4-A) | `docs/decisoes.md` (DEC-027; notas nas DEC-002, DEC-005 e DEC-013); `docs/pendencias.md` (PND-011: dependência scikit-learn decidida provisoriamente); `AGENTS.md` §4-A (subtabela "Planejadas (DEC-027, provisória)": cada pacote só passa a "Verificada" no commit que o instala e testa) e §5 (pins em `implement/requirements.txt`) (T00-09); `docs/testing.md` §2 (`unittest` como executor; pytest opcional, fora de `requirements.txt`, nenhum teste importa `pytest`; `AppTest` sem dependência nova) e `docs/development.md` §2.2 (critério do mínimo necessário, pins, lock por `gerar_lock.py`) (T00-10); `implement/requirements.txt` (9 diretas do 1º commit de ambiente: `wntr`, `numpy`, `pandas`, `scipy`, `networkx`, `matplotlib`, `six`, `python-dateutil`, `streamlit`; sem pytest), `implement/requirements-lock.txt` (44 pins), `implement/tools/gerar_lock.py`, `implement/.gitattributes` (`requirements*.txt text eol=lf`), `implement/tests/test_verificar_ambiente.py` (BOM, NUL e CR rejeitados; pins × lock) e `AGENTS.md` §4-A (`six`, `python-dateutil` e `streamlit` passam de "Planejadas" para "Verificada") (T00-11) |
| DEC-028 | setor-unico | Provisória — aguarda ratificação do PO (PO nº 5), adotada pela decisão 1 do usuário (DEC-019) | Não | T00-04 → `1f7101a` (registro); T00-06 → `db83ecb` (CA-001 sem Alpha/Beta) | `docs/decisoes.md` (DEC-028); `docs/validacao.md` (matriz do CA-001: "Teste E2E do contexto único `net3`"; §1: "isolamento entre referência e cenários"; CA-001 item 3 sem Alpha/Beta) |
| DEC-029 | mapa-esquematico | Provisória — aguarda ratificação do PO (PO nº 4), adotada pela decisão 1 do usuário (DEC-019) | Não | T00-04 → `1f7101a` (registro) | `docs/decisoes.md` (DEC-029); `docs/pendencias.md` (PND-021) |
| DEC-030 | ids-net3 | Provisória — aguarda ratificação do PO (PO nº 5, parte IDs), adotada pela decisão 1 do usuário (DEC-019) | **Sim** (C-07: vínculo narrativo no catálogo de fixtures) | T00-04 → `1f7101a` (registro) | `docs/decisoes.md` (DEC-030, item 7: desvio C-07); `docs/pendencias.md` (PND-020, lista de desvios) |
| DEC-031 | bombas-valvulas | Provisória — aguarda ratificação do PO (PO nº 6), adotada pela decisão 1 do usuário (DEC-019) | **Sim** (C-08: entidades `Bomba`/`Valvula`; sem válvula experimental) | T00-04 → `1f7101a` (registro) | `docs/decisoes.md` (DEC-031, item 5: desvio C-08); `docs/pendencias.md` (PND-020, lista de desvios) |
| DEC-032 | contrato-v2 | Provisória — aguarda ratificação do PO (PO nº 7), adotada pela decisão 1 do usuário (DEC-019) | Não | T00-04 → `1f7101a` (registro); T00-10 → `d52f581` (documentação do teste de conformidade; implementação na T00-13) | `docs/decisoes.md` (DEC-032); `docs/testing.md` §8 (`test_contrato_modelos`: tabelas de `contracts/README.md` §2 × dataclasses; status de versão por seção) (T00-10) |
| DEC-033 | taxonomia-proveniencia | Provisória — aguarda ratificação do PO (PO nº 8), adotada pela decisão 1 do usuário (DEC-019) | Não | T00-04 → `1f7101a` (registro) | `docs/decisoes.md` (DEC-033) |
| DEC-034 | pressoes-negativas | Provisória — aguarda ratificação do PO (PO nº 11), adotada pela decisão 1 do usuário (DEC-019) | Não | T00-04 → `1f7101a` (registro) | `docs/decisoes.md` (DEC-034) |
| DEC-035 | fonte-leituras-tela1 | Provisória — aguarda ratificação do PO (PO nº 9), adotada pela decisão 1 do usuário (DEC-019) | Não | T00-04 → `1f7101a` (registro) | `docs/decisoes.md` (DEC-035) |
| DEC-036 | limiares-atualidade | Provisória — aguarda ratificação do PO (PO nº 10), adotada pela decisão 1 do usuário (DEC-019) | Não | T00-04 → `1f7101a` (registro) | `docs/decisoes.md` (DEC-036); `docs/pendencias.md` (PND-005 resolvida provisoriamente) |
| DEC-037 | fixtures-catalogo | Provisória — aguarda ratificação do PO (PO nº 5, parte fixtures), adotada pela decisão 1 do usuário (DEC-019) | Não | T00-04 → `1f7101a` (registro) | `docs/decisoes.md` (DEC-037); `docs/pendencias.md` (PND-019 resolvida provisoriamente quanto aos parâmetros) |
| DEC-038 | gerador-mocks | Provisória — aguarda ratificação do PO (PO nº 26), adotada pela decisão 1 do usuário (DEC-019) | Não | T00-04 → `1f7101a` (registro) | `docs/decisoes.md` (DEC-038); `docs/pendencias.md` (PND-019 resolvida provisoriamente quanto aos parâmetros) |
| DEC-039 | sem-vinculo | Provisória — aguarda ratificação do PO (PO nº 24), adotada pela decisão 1 do usuário (DEC-019) | Não | T00-04 → `1f7101a` (registro) | `docs/decisoes.md` (DEC-039) |
| DEC-040 | persistencia-postgres | Provisória — aguarda ratificação do PO, adotada pela decisão 1 do usuário (DEC-019) | Não | T00-03 → `cf6a56d` (registro) | `docs/decisoes.md` (DEC-040; DEC-006 anotada como substituída) |
| DEC-041 | replay-persistente | Provisória — aguarda ratificação do PO, adotada pela decisão 1 do usuário (DEC-019) | Não | T00-04 → `1f7101a` (registro) | `docs/decisoes.md` (DEC-041); `docs/pendencias.md` (PND-017) |
| DEC-042 | controle-replay | Provisória — aguarda ratificação do PO (PO nº 23), adotada pela decisão 1 do usuário (DEC-019) | Não | T00-04 → `1f7101a` (registro) | `docs/decisoes.md` (DEC-042) |
| DEC-043 | horizonte-tela2 | Provisória — aguarda ratificação do PO (PO nº 27), adotada pela decisão 1 do usuário (DEC-019) | Não | T00-04 → `1f7101a` (registro) | `docs/decisoes.md` (DEC-043) |
| DEC-044 | f04-investigacao | Provisória — aguarda ratificação do PO (PO nº 14), adotada pela decisão 1 do usuário (DEC-019) | Não | T00-05 → `54d89ad` (registro) | `docs/decisoes.md` (DEC-044) |
| DEC-045 | f05-cenarios | Provisória — aguarda ratificação do PO (PO nº 15), adotada pela decisão 1 do usuário (DEC-019) | **Sim** (C-22: "pendente de execução" derivado em `VisaoCenario`) | T00-05 → `54d89ad` (registro) | `docs/decisoes.md` (DEC-045, item 1: desvio C-22); `docs/pendencias.md` (PND-020, lista de desvios) |
| DEC-046 | f06-sensores | Provisória — aguarda ratificação do PO (PO nº 16), adotada pela decisão 1 do usuário (DEC-019) | Não | T00-05 → `54d89ad` (registro) | `docs/decisoes.md` (DEC-046) |
| DEC-047 | f07-modelo | Provisória — aguarda ratificação do PO (PO nº 12), adotada pela decisão 1 do usuário (DEC-019) | Não | T00-04 → `1f7101a` (PNDs); T00-05 → `54d89ad` (registro; nota na Fronteira F07) | `docs/decisoes.md` (DEC-047); `docs/pendencias.md` (PND-011 atualizada; PND-022 aberta); `agents/README.md` (Fronteira F07: nota "Provisoriamente (DEC-047) …") |
| DEC-048 | f08-estados | Provisória — aguarda ratificação do PO (PO nº 13), adotada pela decisão 1 do usuário (DEC-019) | Não | T00-05 → `54d89ad` (registro) | `docs/decisoes.md` (DEC-048) |
| DEC-049 | f10-escopo | Provisória — aguarda ratificação do PO (PO nº 18), adotada pela decisão 1 do usuário (DEC-019) | Não | T00-05 → `54d89ad` (registro) | `docs/decisoes.md` (DEC-049) |
| DEC-050 | f09-escopo | Misto, por item: item 2 (instalar o Ollama só com nova confirmação), Decisão do usuário/colaborador (decisão 3); item 1, Provisória — aguarda ratificação do PO (PO nº 17), adotado pela decisão 3 do usuário; itens 3–8, Provisória — aguarda ratificação do PO (PO nº 17), adotados pela decisão 1 do usuário (DEC-019) | Não | T00-05 → `54d89ad` (registro); T00-09 → `0c04895` (AGENTS.md) | `docs/decisoes.md` (DEC-050); `AGENTS.md` §4-A (linha do Ollama: não instalado; F09 opcional e por último; instalação só com nova confirmação) (T00-09) |
| DEC-051 | textos-ui | Provisória — aguarda ratificação do PO (PO nº 21; resolve também o C-29), adotada pela decisão 1 do usuário (DEC-019) | Não | T00-05 → `54d89ad` (registro) | `docs/decisoes.md` (DEC-051) |
| DEC-052 | referencia-visual | Provisória — aguarda ratificação do PO (PO nº 22), adotada pela decisão 5 do usuário | Não | T00-05 → `54d89ad` (registro) | `docs/decisoes.md` (DEC-052) |
| DEC-053 | escopo-final-implantacao | Provisória — aguarda ratificação do PO (PO nº 25) em todos os itens (1–4), adotados pelas decisões 4 e 6 do usuário; o item 4 restringe e vale de qualquer forma (AGENTS.md §2.12) | Não | T00-04 → `1f7101a` (PNDs); T00-05 → `54d89ad` (registro); T00-07 → `6a958f1` (coordenação) | `docs/decisoes.md` (DEC-053); `docs/pendencias.md` (PND-012/013/014: artefatos preparados sem execução); `docs/coordenacao-agentes.md` (§1 e §6: "infraestrutura local" separada de "implantação externa"; só a VPS fica bloqueada) |
