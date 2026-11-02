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
| **Marco atual** | M0 — Fundação e governança · passo 15/15 concluído: **M0 concluído e verificado** (push pendente; depois, M1 — PostgreSQL local e base fixa Net3 persistida, 0/9) |
| **Passo deste commit** | FECHA-M0 — fechamento do M0 (`docs/plano/05-marcos.md` §5.6, M0: passo 15, critérios de saída e demonstração; procedimento de §5.5.3, itens 1–4, sem o push; relatório de marco em §5.11.4): suíte completa verde (`Ran 194 tests ... OK`, 0 pulados; no M0 sem `AQUAGRAPH_EXIGIR_PG=1`); relatório de aceite `implement/reports/aceite/M0.md` gerado por `PY -B tools/matriz_ca.py --marco M0 --saida reports/aceite/M0.md` (saída 0: 11/63 alvos aprovados, 29 testes anotados, 0 pulados, 0 alvos inválidos, 40 CAs de produto "sem teste"); demonstração executada (`verificar_ambiente.py` `"ok": true`; venv descartável em `%TEMP%` instalado só do lock — `pip freeze` = lock, `import wntr` ok, suíte 194 OK, `matriz_ca --marco M0` saída 0 — e apagado) com evidência em `implement/reports/evidencias/M0/demonstracao.md`; relatório do marco `implement/reports/marcos/M0.md` (7 seções de §5.11.4; seção 7 "push pendente — executado pelo coordenador após este commit"); tarefas do M0 `Verificada` (`git log --grep FECHA-M0`) |
| **Hash do passo anterior** | `e606518` |
| **Próximo passo exato** | **(a) Push do M0** — feito pelo coordenador logo após o commit FECHA-M0 (`docs/plano/05-marcos.md` §5.5.3, item 6; §5.6, M0, "Push"; R12 em §5.8 e CT-07/CT-08 em §5.9): `git fetch origin`, `git log --oneline HEAD..origin/main` (registrar a divergência; se `origin/main` avançou, CT-08: `git merge origin/main` na branch, suíte completa, registrar) e `git push -u origin feature/mvp-aquagraph`, nunca `--force` (se recusado, CT-07: manter os commits locais, registrar na §6 e pedir permissão ou credencial ao usuário). **(b) M1 · passo 1/9 · TNET3-05** — `docs(replay)`: spec, plan e tasks da reprodução temporal (`docs/plano/05-marcos.md` §5.4.2, linha TNET3-05; §5.6, M1, passo 1; C-44 e DEC-041 em `docs/decisoes.md`; cap. 1 §1.12, "Spec da reprodução"). Arquivos: `docs/specs/F11-reproducao-temporal/spec.md`, `plan.md` e `tasks.md` (novos, no padrão das specs existentes, ex.: `docs/specs/F01-integracao-dados/`) e uma linha nova em `docs/specs/README.md`. Pronto quando: TNET3-01…12 formalizadas, rastreadas a RF-016/RF-012 e CA-019/CA-021, com registro retroativo da TNET3-01 (trabalho equivalente no commit `49cd26f`: `tools/validate_net3.py`, `data/reference/net3/validation-detailed/`; §5.3.3). No mesmo commit do passo 1 do M1: gravar na §4 o hash do push do M0 e o estado `Integrada` das tarefas do M0 (e na §9 onde couber), abrir a tabela de tarefas do M1 e reduzir o M0 à linha-resumo (§5.5.3, item 7; §5.11.1). Antes de começar o M1: subir o PostgreSQL (§2, item 3) |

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
- `validate_net3.py` e `prepare_net3.py` só escrevem num `--output` novo. Em verificações, use um diretório fora do repositório e nunca rode `--acquire` sem necessidade.

---

## 4. Progresso por marco

| Marco | Objetivo | Estado | Passos (feitos/total) | Último commit conhecido | Push (hash) |
|---|---|---|---|---|---|
| M0 | Fundação e governança | ✅ concluído e verificado | 15/15 | este (FECHA-M0) | — (push pendente: coordenador, após o commit FECHA-M0; hash registrado no passo 1 do M1) |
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
| **Total** | | | **15/189** | | |

Legenda: ⚪ não iniciado · 🟡 em andamento · ✅ concluído e verificado · ⛔ bloqueado

### Tarefas do marco atual (M0 — concluído; aguarda o push)

Estados conforme a DEC-020: `Planejada`, `Pronta`, `Em execução`, `Bloqueada`, `Em revisão`, `Concluída`, `Verificada`, `Integrada`.

| Passo | ID | Descrição | Estado | Commit |
|---|---|---|---|---|
| — | T00-01 | `CLAUDE.md` + `PROJECT_STATE.md` (retomada entre sessões) | Verificada | `078a34e` |
| 1 | T00-02 | Plano mestre e capítulos em `docs/plano/` | Verificada | `760bd39` |
| 2 | T00-03 | DECs de governança e fundação em `docs/decisoes.md` | Verificada | `cf6a56d` |
| 3 | T00-04 | DECs de dados, domínio e replay; PNDs novas | Verificada | `1f7101a` |
| 4 | T00-05 | DECs de features, UI e escopo; cap. 1 reduzido às tabelas | Verificada | `54d89ad` |
| 5 | T00-06 | Renumeração de CA/RF, matriz e índice de specs | Verificada | `db83ecb` |
| 6 | T00-07 | Auditoria, pendências e coordenação sincronizadas | Verificada | `6a958f1` |
| 7 | T00-09 | Raiz do código e propriedade (AGENTS.md §4-A, agents/README, specs/README) | Verificada | `0c04895` |
| 8 | T00-10 | `testing.md`, `development.md`, ADR marcado "não usado" | Verificada | `d52f581` |
| 9 | T00-11 | `requirements.txt` + lock, `.gitattributes`, `verificar_ambiente.py` | Verificada | `7a694d0` |
| 10 | T00-17 | `src/config.py`, `config/regras-v1.toml`, `.env.example` | Verificada | `9a2f711` |
| 11 | T00-12 | Teste de arquitetura (`test_arquitetura.py`, `apoio.py` com `rastreia`) | Verificada | `331c752` |
| 12 | T00-13 | Conformidade contrato ↔ modelos (`test_contrato_modelos.py`) | Verificada | `25aebb1` |
| 13 | T01-11 | Invariantes do modelo (`test_domain_invariants.py`) | Verificada | `936813f` |
| 14 | T00-14 | Relatório de aceite (`matriz_ca.py`, `config/marcos.toml`, `test_matriz_ca.py`) | Verificada | `e606518` |
| 15 | FECHA-M0 | Fechamento do M0: relatório de aceite (`reports/aceite/M0.md`), demonstração (`reports/evidencias/M0/`) e relatório do marco (`reports/marcos/M0.md`); 1º push pelo coordenador após o commit | Verificada | este — `git log --grep FECHA-M0` |

Próxima tarefa: **TNET3-05** (M1, passo 1/9) — `Pronta` (depende só de T00-06, concluída), depois do push do M0. O primeiro passo do M1 grava o hash do push e o estado `Integrada` das tarefas acima, abre a tabela do M1 e deixa o M0 só com a linha-resumo (§5.5.3, item 7; §5.11.1).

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
| R12 | Permissão de push em `origin` ainda não testada | Fechamento dos marcos | Testar no push do M0, feito pelo coordenador logo após o commit FECHA-M0 (`git fetch origin`, divergência registrada, `git push -u origin feature/mvp-aquagraph`); se recusado, CT-07; nunca `--force` | Push aceito (hash registrado no passo 1 do M1) |
| PND-012/013/014 | VPS, domínio, backups externos e Tailscale | M15 só prepara artefatos | Nada a executar sem autorização | Autorização do PO/usuário |
| DEC-050 | Instalação do Ollama/Nemotron (F09) | M16 | Perguntar ao usuário ao chegar no M16 | Confirmação do usuário |

---

## 7. Histórico de sessões

| Data | Sessão | O que foi feito | Commits |
|---|---|---|---|
| 2026-11-02 | 1 | Clone; branch `feature/mvp-aquagraph`; leitura integral do repositório (10 agentes); venv Python 3.12 e 22 testes verificados; decisões do usuário registradas; PostgreSQL 17.11 dev instalado; plano mestre elaborado (linha de base em 5 capítulos, revisão adversarial) e versionado; DECs de governança e fundação registradas; DECs de dados, domínio e replay registradas e PNDs atualizadas (PND-020/021/022 abertas); DECs de features, UI e escopo registradas e cap. 1 reduzido às tabelas; renumeração de CA e RF da DEC-023 aplicada (validação, requisitos, implantação §9 e índice de specs); auditoria, pendências e coordenação sincronizadas com o estado real; raiz do código `implement/` e propriedade de pastas aplicadas (AGENTS.md §4-A, agents/README, specs/README e tasks.md); estratégia real de testes e desenvolvimento documentada (`docs/testing.md`, `docs/development.md`) e pasta de ADR marcada "não usado"; dependências fixadas (`requirements.txt` + lock gerado por `gerar_lock.py`), `.gitattributes` e `verificar_ambiente.py`, com instalação comprovada num venv descartável em `%TEMP%` só a partir do lock; configuração e regras versionadas (`regras-v1.toml` do cap. 1 §1.5, `src/config.py`, `.env.example`, `implement/README.md` e `config/README.md`); teste de arquitetura por `ast` (`test_arquitetura.py`, verde no `src` real e falhando numa amostra negativa) e decorador `rastreia` (`tests/apoio.py`); conformidade contrato v1 ↔ `models.py` (`test_contrato_modelos.py`, verde no contrato real e acusando cada divergência plantada); invariantes do modelo testadas (`test_domain_invariants.py`, 61 testes, 25 mutantes de `models.py` detectados numa cópia fora do repositório); relatório de aceite rastreável (`tools/matriz_ca.py`, `config/marcos.toml` espelhando a tabela 5.5.1, `test_matriz_ca.py`; linha de base do M0 com saída 0); **fechamento do M0**: relatório de aceite `reports/aceite/M0.md` (saída 0), demonstração executada (venv descartável em `%TEMP%` só do lock, `import wntr`, suíte 194 OK) com evidência em `reports/evidencias/M0/`, relatório do marco `reports/marcos/M0.md` e tarefas `Verificada`; push do M0 pendente (coordenador) | `078a34e`, `02377f8`, `760bd39`, `cf6a56d`, `1f7101a`, `54d89ad`, `db83ecb`, `6a958f1`, `0c04895`, `d52f581`, `7a694d0`, `9a2f711`, `331c752`, `25aebb1`, `936813f`, `e606518`, FECHA-M0 |

---

## 8. Último relatório de entrega

Passo: M0 · 15/15 · tarefa FECHA-M0 · commit: este (`git log --grep FECHA-M0`) · passo anterior: `e606518` · 2026-11-02
Tarefa(s): FECHA-M0 (fechamento do M0) · Papel exercido: Coordenação + Validação (`docs/plano/05-marcos.md` §5.5.3, fechamento de marco, itens 1–4; §5.6, M0, passo 15) · Branch: `feature/mvp-aquagraph`

1. **Tarefas concluídas:** FECHA-M0 — fechamento do M0 sem o push. Suíte completa verde; relatório de aceite gerado no repositório (`PY -B tools/matriz_ca.py --marco M0 --saida reports/aceite/M0.md`, saída 0); demonstração do §5.6 executada (`verificar_ambiente.py`; venv descartável em `%TEMP%` instalado só do lock, `import wntr`, suíte e `matriz_ca --marco M0`; venv apagado) e evidência guardada em `implement/reports/evidencias/M0/demonstracao.md`; relatório do marco `implement/reports/marcos/M0.md` com as 7 seções de §5.11.4 (seção 3 com a cópia literal do relatório de aceite; seção 7 "push pendente — executado pelo coordenador após este commit"); M0 marcado como concluído e verificado (§4: 15/15; tarefas `Verificada`). O push e o estado `Integrada` ficam para o coordenador e para o passo 1 do M1 (§5.5.3, itens 6–7).
2. **Arquivos alterados:** `implement/reports/aceite/M0.md` (novo, gerado pela ferramenta), `implement/reports/evidencias/M0/demonstracao.md` (novo), `implement/reports/marcos/M0.md` (novo), `PROJECT_STATE.md` (modificado: §§1, 4, 6, 7, 8 e 9).
3. **Critérios verificados e evidências:**

   | Critério (§5.6 M0, critérios de saída e demonstração; §5.5.3; §5.10.3) | Resultado observado | Evidência |
   |---|---|---|
   | Suíte verde: 22 existentes + `test_verificar_ambiente`, `test_config`, `test_arquitetura`, `test_contrato_modelos`, `test_domain_invariants`, `test_matriz_ca` | `Ran 194 tests` / `OK`, 0 pulados: 22 existentes + 8 + 31 + 26 + 21 + 61 + 25 (172 novos no M0) | `PY -B -m unittest discover -s tests -v` (contagem por módulo nas linhas `ok`) |
   | Relatório de aceite do M0 (`--marco M0`) sai com 0 | `marco M0 aprovado (saída 0); alvos com teste aprovado: 11/63; testes anotados executados: 29; pulados: 0; alvos inválidos: 0`; 40 CAs "sem teste" (linha de base honesta) | `implement/reports/aceite/M0.md` |
   | `git grep -n "CA-001 a CA-01[8]"` vazio | nenhuma linha (saída 1 do `git grep`) | comando na raiz |
   | Cada CA com um único significado | 22 cabeçalhos `### CA-NNN:` com 22 IDs distintos em `docs/validacao.md` §2; matriz §3 com 40 linhas sem ID repetido; catálogo do `matriz_ca.py` com 40 CAs; sentido antigo de CA-019…022 só nas tabelas de/para (DEC-023; cap. 5 §5.7.1) | `grep -cE`/`uniq -d` em `docs/validacao.md`; relatório de aceite |
   | §9 lista todas as decisões provisórias com status, arquivos e commits | 35 linhas (DEC-019…DEC-053), todas as colunas preenchidas; nenhum "→ este" pendente de passo anterior (T00-14 → `e606518`) | contagem das linhas da §9 |
   | Demonstração: `PY -B tools/verificar_ambiente.py` | `"ok": true`, saída 0 (Python 3.12.0, 9 pins, `import wntr` 1.5.0 e `streamlit` 1.66.1); `--lock`: 53 pins ok, saída 0 | `implement/reports/evidencias/M0/demonstracao.md` §1 |
   | Demonstração: venv descartável em `%TEMP%` só do lock, `import wntr` e a suíte | instalação e `pip check` com saída 0; `pip freeze` = lock (44 = 44); `import wntr, six, streamlit` ok; `verificar_ambiente.py --lock` `"ok": true`; `Ran 194 tests in 18.931s` / `OK`; venv apagado | idem, §2 |
   | Demonstração: `PY -B tools/matriz_ca.py --marco M0` | saída 0 no venv de trabalho e no descartável | idem, §3 |
   | Contrato não alterado no marco (§5.10.3) | `git log --oneline 0e6d380..HEAD -- contracts/ implement/src/domain/` vazio | comando na raiz |
   | Relatório do marco (§5.11.4) | 7 seções: tarefas com commit, `git diff --stat` resumido (51 arquivos, +14.285/−183), critérios e cópia do aceite, testes, limitações, decisões, integração (push pendente) | `implement/reports/marcos/M0.md` |
   | Escopo e bytes | só os 3 arquivos de `implement/reports/` e o `PROJECT_STATE.md`; arquivos novos em UTF-8 sem BOM e sem CR | `git status --short`; `head -c 3 \| od` e contagem de CR → 0 |

4. **Testes executados e resultado:**

   | Teste ou comando | Resultado | Saída relevante |
   |---|---|---|
   | `-B -m unittest discover -s tests -v` (a partir de `implement/`, venv de trabalho) | passou | `Ran 194 tests in 19.399s` / `OK` (0 pulados); repetida ao fim do passo com o mesmo resultado |
   | `PYTHONIOENCODING=utf-8 PY -B tools/matriz_ca.py --marco M0 --saida reports/aceite/M0.md` | saída 0 | `marco M0 aprovado (saída 0)` |
   | `PY -B tools/verificar_ambiente.py` e `--lock` | passou | `"ok": true`, saída 0 |
   | Venv descartável (`%TEMP%\aquagraph-m0-demo`): `pip install -r requirements-lock.txt`, `pip check`, `pip freeze` × lock, `import wntr`, `verificar_ambiente.py --lock`, suíte e `matriz_ca --marco M0` | passou | `freeze = lock (diff vazio)`; `Ran 194 tests in 18.931s` / `OK`; `marco M0 aprovado (saída 0)` |

   Verificações não executadas: suíte com `AQUAGRAPH_EXIGIR_PG=1` — vale a partir do M1 (§5.5.3, item 1), e o M0 não tem teste de banco; PostgreSQL e migrações no `verificar_ambiente.py` — a partir do M1 (TOP-04/TOP-05); `git fetch origin`, divergência com `origin/main` e `git push -u origin feature/mvp-aquagraph` — executados pelo coordenador após este commit (§5.5.3, item 6); revisão independente — não exigida no M0 (§5.5.3, item 5).
5. **Limitações e pendências:**
   - A instalação do lock no venv descartável usou as wheels do cache local do `pip` (índices consultados no PyPI; nenhum "Downloading"): não prova o download numa máquina sem cache. Linux fica para o M15.
   - O relatório de aceite tem carimbo de data/hora da geração; regerá-lo muda só essa linha.
   - R12 continua aberto até o push (§6). As tarefas do M0 ficam `Verificada`; `Integrada` e o hash do push entram no passo 1 do M1.
   - Pendências herdadas: `docs/testing.md` §7.2 sem o destino padrão `reports/aceite/<marco>.md` (T00-14); T00-08 no M5; PND-020 (ratificação das DEC-019…053) e confirmação do desvio C-08 antes da TCV-02.b (M3).
6. **Mudanças de contrato ou decisões necessárias:** nenhuma (contrato, `src/` e testes intocados). Nenhuma DEC nova; a §9 registra o fechamento na DEC-020 (item 4: push só depois do marco verificado) e na DEC-022 (item 2: relatório no nível de marco) e troca "T00-14 → este" pelo hash `e606518` nas DEC-023 e DEC-026.
   Impacto em migrações: nenhum.

---

## 9. Decisões provisórias e mapa de reversão

O texto integral de cada DEC está só em `docs/decisoes.md` §2 (copiado do cap. 1 nas
tarefas T00-03, T00-04 e T00-05); `docs/plano/01-decisoes.md` guarda só as tabelas §1.4–§1.12. Esta tabela é o **mapa de reversão** (DEC-019): sempre que
um passo implementar uma decisão, registre aqui o ID da tarefa, o commit e os arquivos.

| DEC | Chave | Status | Desvio da resolução recomendada? | Commits (tarefa → hash) | Arquivos e módulos que a implementam |
|---|---|---|---|---|---|
| DEC-019 | politica-provisorias | Decisão do usuário/colaborador (decisão 1) | Não | T00-03 → `cf6a56d`; T00-04 → `1f7101a`; T00-10 → `d52f581` (descrição); T00-17 → `9a2f711` (item 3a) | `docs/decisoes.md` (§1: dois status novos; DEC-019); `docs/pendencias.md` (PND-020 aberta, com a lista à parte de desvios C-08, C-22 e C-07); `docs/development.md` §6 (decisões provisórias e mapa de reversão no `PROJECT_STATE.md` §9) (T00-10); item 3a: `implement/config/regras-v1.toml` (parâmetros provisórios do cap. 1 §1.5, cada seção comentada com a sua DEC; `[meta] versao_regras`), `implement/config/README.md` (semântica e versionamento: versão usada não se edita, `regras-vN.toml` novo), `implement/src/config.py` (`carregar_regras` com `tomllib`, `ESQUEMA_REGRAS`, `versao_regras` igual ao nome do arquivo) e `implement/tests/test_config.py` (T00-17) |
| DEC-020 | papeis-branch-push | Misto, por item: itens 3 e 4, Decisão do usuário/colaborador (decisões 4 e 7); itens 1, 2 e 5–7, Provisória — aguarda ratificação do PO (PO nº 1), adotados pelas decisões 4 e 7 do usuário | Não | T00-01 → `078a34e`; T00-03 → `cf6a56d`; T00-07 → `6a958f1`; T00-09 → `0c04895`; T00-10 → `d52f581` (descrição do processo); FECHA-M0 → este (item 4: marco verificado antes do push; estados `Verificada`) | `CLAUDE.md`, `docs/decisoes.md`; `docs/coordenacao-agentes.md` (cabeçalho; §4 e §11: nota "suspenso nesta execução — DEC-020", branch única `feature/mvp-aquagraph`; §6 sem estado próprio; §8: estados `Concluída` e `Verificada`; §12: commits pelo executor único) (T00-07); `AGENTS.md` §4 (nota: IDs `TASK-012`/`US-003`/`REQ-001` ilustrativos, item 6) e `agents/README.md` (nota de IDs no Papel 1, item 6; caminhos `implement/src/**` e `implement/tests/**`, nota de caminhos e tabela "Complemento da propriedade" copiada do item 7, com nota do executor único, item 1) (T00-09); `docs/development.md` §5 (um passo = uma tarefa = um commit) e §7 (branch `feature/mvp-aquagraph`, commit atômico com o ID, push só no fim do marco, formato da mensagem da §5.11.3) (T00-10); item 4 ("só ao fim de um marco verificado"): `implement/reports/marcos/M0.md` (marco verificado: suíte verde, relatório de aceite e demonstração; seção 7 com o push pendente) e §4 deste arquivo (tarefas do M0 `Verificada`; `Integrada` só depois do push, no passo 1 do M1) (FECHA-M0) |
| DEC-021 | registro-decisoes-canonico | Provisória — aguarda ratificação do PO, adotada pela decisão 1 do usuário (DEC-019) | Não | T00-03 → `cf6a56d`; T00-05 → `54d89ad`; T00-10 → `d52f581` (itens 2 e 3) | `docs/decisoes.md` (registro único; notas "Atualização (2026-11-02)" nas DECs antigas; série DEC-019..DEC-053 completa na T00-05); item 2: `docs/architecture/decisions/README.md` (aviso "Não usado — registro canônico em `docs/decisoes.md` (DEC-021)"; texto anterior mantido como histórico; `0000-template.md` intacto); item 3: `docs/testing.md` e `docs/development.md` reescritos em pt-BR com o processo real; `docs/development.md` §6 (registro único e formato do item 4) (T00-10) |
| DEC-022 | arquivo-estado | Misto, por item: cadência (item 2), Decisão do usuário/colaborador (decisão 7); itens 1–6, Provisória — aguarda ratificação do PO (PO nº 28), adotados pela decisão 7 do usuário | Não | T00-01 → `078a34e`; T00-02 → `760bd39`; T00-03 → `cf6a56d`; T00-04 → `1f7101a`; T00-05 → `54d89ad`; T00-06 → `db83ecb`; T00-07 → `6a958f1`; T00-09 → `0c04895`; FECHA-M0 → este (item 2: relatório no nível de marco, cap. 5 §5.11) | `PROJECT_STATE.md`, `CLAUDE.md`, `PLANO_MESTRE.md`, `docs/plano/`, `docs/decisoes.md`; `docs/pendencias.md` (PND-010/PND-016: artefatos versionados); `docs/plano/01-decisoes.md` reduzido às §1.4–§1.12 (texto das DECs só em `docs/decisoes.md`) e descrição do cap. 1 no `PLANO_MESTRE.md` (T00-05); `docs/plano/05-marcos.md` l. 503 (critério de saída do M0 reescrito para não encontrar a si mesmo, T00-06); itens 5 e 6, sincronização documental (T00-07): `docs/auditoria.md` (§7 "Sincronização do estado em 2026-11-02" e notas "Atualizado em 2026-11-02" nas §§1–6, só com acréscimos), `docs/pendencias.md` (notas nas PND-010/016 e PND-017, citação do antigo cap. 1 §1.3 → `docs/decisoes.md` §2, seção "sincronização do estado (T00-07)"), `docs/coordenacao-agentes.md` (§1 notas e classificação, §3 Papel 4, §6 apontando para o `PROJECT_STATE.md`, §9 e §10 notas); item 5, `AGENTS.md` (T00-09): segundo "## 4." renomeado "## 4-A. Stack Verificada" sem renumerar §5 e §6, com nota de numeração; item 2 (relatório em três níveis do cap. 5 §5.11, nível de marco): `implement/reports/marcos/M0.md` (7 seções de §5.11.4, com a cópia do relatório de aceite `implement/reports/aceite/M0.md` e a evidência `implement/reports/evidencias/M0/demonstracao.md`) (FECHA-M0) |
| DEC-023 | numeracao-ca-rf | Provisória — aguarda ratificação do PO (PO nº 2), adotada pela decisão 1 do usuário (DEC-019) | Não | T00-03 → `cf6a56d` (registro); T00-06 → `db83ecb` (aplicação); T00-07 → `6a958f1` (conferência em `docs/auditoria.md` e `docs/pendencias.md`, sem renumeração); T00-10 → `d52f581` (descrição); T00-14 → `e606518` (guarda executável da numeração) | `docs/decisoes.md` (DEC-023); `docs/validacao.md` (§1: numeração e vocabulário único de status; §2 "CA-001 a CA-022", rastreio de CA-019/CA-020 a RF-016/RF-017; matriz com CA-001…CA-022 e CA-037…CA-054; §5 "CA-037 a CA-054"); `docs/requirements.md` (§3.1 e §3.2: RF-016/RF-017; RF-014 → CA-037, RF-015 → CA-038; status no vocabulário único; seções 1–4 na ordem do item 5); `docs/implantacao.md` §9 ("CA-037–054"); `docs/specs/README.md` (índice com os IDs novos e trilhas transversais); `docs/architecture/SDD.md` (l. 43, faixa de CAs); `docs/plano/05-marcos.md` (critério de saída do M0: busca que não encontra a si mesma); `docs/testing.md` §1 (rótulo "Verificado em demonstração … não é validação operacional") e §7 (numeração dos alvos de `@rastreia` e matriz prevista CA-001…CA-022, CA-037…CA-054) (T00-10); guarda executável (T00-14): `implement/tools/matriz_ca.py` (`ler_catalogo`: CAs existentes lidos de `docs/validacao.md` na numeração da DEC-023 — CA-001…CA-022 e CA-037…CA-054; alvo de `@rastreia` fora dela, ex.: `CA-023` ou `CA-999`, é "alvo inválido" e reprova o marco) e `implement/tests/test_matriz_ca.py` (`test_catalogo_real_cas_rnfs_e_regras_agents_completos`) |
| DEC-024 | raiz-codigo | Provisória — aguarda ratificação do PO (PO nº 3), adotada pela decisão 1 do usuário (DEC-019) | Não | T00-03 → `cf6a56d` (registro); T00-09 → `0c04895` (aplicação); T00-10 → `d52f581` (descrição); T00-12 → `331c752` (item 2: guarda executável) | `docs/decisoes.md` (DEC-024; nota na DEC-005); `AGENTS.md` §4-A (nota "Raiz do código"; Frontend "Web App Python em `implement/src/ui/`") e §5 (`implement/requirements.txt`); `agents/README.md` (caminhos `implement/src/**`/`implement/tests/**`; `src/domain/models/**` → `implement/src/domain/**`; `src/components/**` → `implement/src/ui/components/**`); `docs/specs/README.md` §1 e §3 (caminhos relativos a `implement/`); nota de topo "Caminhos relativos a `implement/` (DEC-024)" nos 10 `docs/specs/*/tasks.md` (T00-09); `docs/development.md` §3 (raiz `implement/`, imports `from src.`, sem `__init__.py`, comandos a partir de `implement/`) e `docs/testing.md` §2 (T00-10); item 2: `implement/tests/test_arquitetura.py` (`violacoes_init_py`: nenhum `__init__.py` em `src/`; `violacoes_imports_relativos`; imports internos só como `src.<camada>`, e módulo fora das camadas acusado) (T00-12) |
| DEC-025 | venv-externo | Misto, por item: caminho do venv nesta máquina, Decisão do usuário/colaborador (local); regra geral do item 1 e itens 2–5, Provisória — aguarda ratificação do PO (PO nº 19), adotados pela decisão 1 do usuário | Não | T00-03 → `cf6a56d` (registro); T00-10 → `d52f581` (documentação do setup); T00-11 → `7a694d0` (item 3: `verificar_ambiente.py`) | (ambiente local; §3); `docs/decisoes.md` (DEC-025; nota na DEC-002); `docs/development.md` §2.1 (venv fora do OneDrive, Python 3.12.x, nunca o `python` do PATH, `-B`, cuidados do Git Bash e do PowerShell 5.1, `verificar_ambiente.py` [T00-11]) e `docs/testing.md` §2 (T00-10); item 3: `implement/tools/verificar_ambiente.py` (Python 3.12, pins de `requirements.txt` e, com `--lock`, do lock × `importlib.metadata.version`, `import wntr`/`streamlit` e dos pacotes de banco/agendador/sklearn quando fixados, `src`/`tests` concorrentes no site-packages, JSON e saída 1 se divergir; PostgreSQL e migrações declarados "não verificados" até o M1) e `implement/tests/test_verificar_ambiente.py`; §2 deste arquivo (comando no início da sessão) (T00-11) |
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
| DEC-041 | replay-persistente | Provisória — aguarda ratificação do PO, adotada pela decisão 1 do usuário (DEC-019) | Não | T00-04 → `1f7101a` (registro) | `docs/decisoes.md` (DEC-041); `docs/pendencias.md` (PND-017) |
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
