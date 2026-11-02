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
| **Marco atual** | M0 — Fundação e governança · passo 6/15 concluído |
| **Passo deste commit** | T00-07 — registros de estado sincronizados com o git (DEC-022): `docs/auditoria.md` ganhou a §7 "Sincronização do estado em 2026-11-02" (branch única, Net3 versionada e preparada, 22 testes, PostgreSQL 17.11 dev, plano, DEC-019..DEC-053, renumeração da DEC-023) e notas "Atualizado em 2026-11-02" nas seções antigas, só com acréscimos; `docs/pendencias.md` com notas de versionamento e de PostgreSQL, citação do cap. 1 §1.3 corrigida para `docs/decisoes.md` §2 e seção "sincronização do estado (T00-07)"; `docs/coordenacao-agentes.md` com o backlog (§6) apontando para o `PROJECT_STATE.md`, bloqueios revistos conforme §5.3.4, infraestrutura local separada da implantação externa (DEC-053) e notas "suspenso nesta execução — DEC-020" nas §4 e §11 (`git log --grep T00-07`) |
| **Hash do passo anterior** | `db83ecb` |
| **Próximo passo exato** | **M0 · passo 7/15 · T00-09** `docs(governanca)`: raiz do código e propriedade de pastas (linha T00-09 de `docs/plano/05-marcos.md` §5.4.1; DEC-024, DEC-020 item 7, DEC-027 e DEC-022 item 5, em `docs/decisoes.md`). Arquivos: `AGENTS.md` — o segundo "## 4." (l. 89) vira "## 4-A. Stack Verificada", **sem renumerar** §5 e §6; Frontend como "Web App Python em `implement/src/ui/`" (DEC-024); subtabela "Planejadas (DEC-027, provisória)", em que cada pacote só passa a "Verificada" no commit que o instala e testa; `agents/README.md` — caminhos `src/**` lidos como `implement/src/**` e tabela de propriedade completada com a tabela da DEC-020 item 7; `docs/specs/README.md` §3 — caminhos relativos a `implement/`; nota de topo "caminhos relativos a `implement/` (DEC-024)" nos 10 `docs/specs/*/tasks.md`. A DEC-020 lista também uma nota sobre IDs ilustrativos (item 6) no AGENTS.md §4 e no `agents/README.md`: conferir. Antes de editar, registrar a saída de `git grep -n "AGENTS.md §5\|AGENTS.md §6"` (hoje 7 linhas). Critério de pronto: caminhos `implement/src/**`; a mesma busca continua apontando para as seções certas; tabela de propriedade cobre `services/`, `persistence/`, `replay/`, `tasks/`, `tools/`, `data/`, `reports/`, `migrations/`, `deploy/`, `docs/plano/` e `implement/requirements*.txt` (C-30) |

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
   /c/Users/lucas/.venvs/aquagraph/Scripts/python.exe -B -c "import wntr, streamlit; print(wntr.__version__, streamlit.__version__)"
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
| Pacotes | wntr 1.5.0, networkx 3.7, numpy 2.5.4, pandas 3.1.0, scipy 1.18.1, matplotlib 3.11.2, six 1.17.0 (exigido pelo WNTR, que não o declara), streamlit 1.66.1 (com pydeck 0.9.3 e altair 6.3.0), pytest 9.2.0 (opcional). Os pins entram em `implement/requirements.txt` na T00-11 |
| Testes | unittest, a partir de `implement/`: `-B -m unittest discover -s tests -v` → `Ran 22 tests ... OK` (~12 s) |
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
| M0 | Fundação e governança | 🟡 em andamento | 6/15 | este (T00-07) | — |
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
| **Total** | | | **6/189** | | |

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
| 6 | T00-07 | Auditoria, pendências e coordenação sincronizadas | Concluída | este — `git log --grep T00-07` |
| 7 | T00-09 | Raiz do código e propriedade (AGENTS.md §4-A, agents/README, specs/README) | Pronta | — |
| 8 | T00-10 | `testing.md`, `development.md`, ADR marcado "não usado" | Planejada | — |
| 9 | T00-11 | `requirements.txt` + lock, `.gitattributes`, `verificar_ambiente.py` | Planejada | — |
| 10 | T00-17 | `src/config.py`, `config/regras-v1.toml`, `.env.example` | Planejada | — |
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
| 2026-11-02 | 1 | Clone; branch `feature/mvp-aquagraph`; leitura integral do repositório (10 agentes); venv Python 3.12 e 22 testes verificados; decisões do usuário registradas; PostgreSQL 17.11 dev instalado; plano mestre elaborado (linha de base em 5 capítulos, revisão adversarial) e versionado; DECs de governança e fundação registradas; DECs de dados, domínio e replay registradas e PNDs atualizadas (PND-020/021/022 abertas); DECs de features, UI e escopo registradas e cap. 1 reduzido às tabelas; renumeração de CA e RF da DEC-023 aplicada (validação, requisitos, implantação §9 e índice de specs); auditoria, pendências e coordenação sincronizadas com o estado real | `078a34e`, `02377f8`, `760bd39`, `cf6a56d`, `1f7101a`, `54d89ad`, `db83ecb`, T00-07 |

---

## 8. Último relatório de entrega

Passo: M0 · 6/15 · tarefa T00-07 · commit: este (`git log --grep T00-07`) · passo anterior: `db83ecb` · 2026-11-02
Tarefa(s): T00-07 · Papel exercido: Coordenação (1 — Especificação e Produto, dono de `docs/coordenacao-agentes.md`, + 5 — Validação, dono de `docs/auditoria.md`; DEC-020 item 7) · Branch: `feature/mvp-aquagraph`

1. **Tarefas concluídas:** T00-07 — registros de estado sincronizados com o estado real (DEC-022, itens 5 e 6; fonte de verdade: o git). `docs/auditoria.md`: nova §7 "Sincronização do estado em 2026-11-02 (T00-07)", com tabela verificada (branch única `feature/mvp-aquagraph` a partir de `0e6d380` e padrão de branch por tarefa suspenso pela DEC-020; Net3 versionada em `49cd26f` e preparada em `reference-v1` no `0e6d380`; suíte com 22 testes, não 10; PostgreSQL 17.11 dev instalado nesta máquina, fora do repositório; plano em `PLANO_MESTRE.md` e `docs/plano/`; DEC-019..DEC-053 provisórias; renumeração da DEC-023 aplicada na T00-06; o que continua ausente) e lista das frases antigas superadas; nas §§1–6, só acréscimos: linha "Atualização" no cabeçalho e notas "Atualizado em 2026-11-02 — ver DEC-0NN". `docs/pendencias.md`: notas datadas no encaminhamento da PND-010/016 e na PND-017; citação do antigo cap. 1 §1.3 corrigida para `docs/decisoes.md` §2 (destino indicado no cabeçalho do cap. 1); nova seção "Atualização de 2026-11-02: sincronização do estado (T00-07)". `docs/coordenacao-agentes.md`: linha "Atualização" no cabeçalho; nota de estado na §1 e classificação dividida em Net3 / infraestrutura local / implantação externa (DEC-053); Papel 4 sem "Net3 permanece bloqueada"; §4 e §11 com a nota "suspenso nesta execução — DEC-020"; §6 sem estado próprio, apontando para o `PROJECT_STATE.md`, com a tabela de 2026-10-31 mantida como histórico e uma coluna de revisão conforme `docs/plano/05-marcos.md` §5.3.4 (mocks → TMOCK-01..04 no M3; F07 construída com a DEC-047; F10 → T10-08 com o motor do M8; só a VPS fica bloqueada); "Estado da primeira rodada" marcado como histórico; notas na §8 (estados `Concluída`/`Verificada`, registro central), §9 (`.inp` versionado), §10 (PND-020/021/022) e §12 (commits pelo executor único).
2. **Arquivos alterados:** `docs/auditoria.md` (modificado, só acréscimos), `docs/pendencias.md` (modificado), `docs/coordenacao-agentes.md` (modificado), `PROJECT_STATE.md` (modificado).
3. **Critérios verificados e evidências:**

   | Critério ("Pronto quando", `docs/plano/05-marcos.md` §5.4.1) | Resultado observado | Evidência |
   |---|---|---|
   | "pendente de versionamento" corrigido | Em `docs/auditoria.md`, as frases antigas (§1 l. 16, §2, §5, §6) foram mantidas como histórico e cada uma ganhou nota "Atualizado em 2026-11-02" com os commits `49cd26f`/`0e6d380`; a §7 lista as frases superadas. Em `docs/pendencias.md`, o encaminhamento de 2026-11-01 ("aguardam versionamento/integração") ganhou a nota datada | `git grep -n -i -e "pendentes de versionamento" -e "versionamento pendente" -e "aguardam" -- docs/auditoria.md docs/pendencias.md`, com leitura das notas adjacentes |
   | "10 testes" corrigido | As duas ocorrências (`docs/auditoria.md` l. 51 e l. 103) são histórico de 2026-11-01 e têm nota logo abaixo ("hoje são 22"); a §7 registra 22 testes (7 DataStore, 3 incerteza cadastral, 6 preparação, 6 relógio) | `git grep -n "10 testes" -- docs/`; contagem por módulo na saída `-v` da suíte |
   | "Net3 bloqueada" corrigido | `docs/coordenacao-agentes.md`: "Net3 e implantação — Bloqueadas" virou três linhas (Net3 versionada e preparada; infraestrutura local sem bloqueio; implantação externa bloqueada só para execução); Papel 4: "Net3 versionada e preparada, com o motor WNTR do produto no M8"; §9: `.inp` versionado. Nenhuma ocorrência de "Net3 permanece bloqueada" ou "Net3 bloqueada" nos três arquivos | `git grep -n -i -e "Net3 bloqueada" -e "Net3 permanece bloqueada" -- docs/auditoria.md docs/pendencias.md docs/coordenacao-agentes.md` → saída 1, sem linhas |
   | Backlog da coordenação aponta para o `PROJECT_STATE.md` como registro central | §6 (l. 145–166): nota "Esta seção não mantém mais estado próprio. O registro central do estado das tarefas é o `PROJECT_STATE.md`…"; "Bloqueada" na coluna histórica e revisto na coluna "Revisão de 2026-11-02"; "Estado da primeira rodada" e §8 apontam para o `PROJECT_STATE.md` | `git grep -n "PROJECT_STATE" -- docs/coordenacao-agentes.md` → 5 linhas |
   | Histórico da auditoria preservado (`git diff` só com acréscimos nas seções antigas) | 69 linhas acrescentadas, 0 removidas | `git diff --numstat -- docs/auditoria.md` → `69	0`; `git diff docs/auditoria.md \| grep -c "^-[^-]"` → 0 |
   | Estado verificado registrado na §7 da auditoria | Branch e base: `feature/mvp-aquagraph`, `main` = `origin/main` = `0e6d380`; 19 arquivos Net3 versionados; PostgreSQL em execução e escutando só no loopback; 35 títulos DEC-019..DEC-053 | `git branch --show-current`; `git rev-parse --short main` e `origin/main` → `0e6d380`; `git ls-files implement/data/reference/net3 implement/data/prepared/net3 \| wc -l` → 19; `tools/postgres_dev.ps1 -Action Status` → `pg_ctl: server is running`; `netstat -an` → `127.0.0.1:55432 … LISTENING`; `grep -c "^### DEC-0(19\|2x\|3x\|4x\|5[0-3]):" docs/decisoes.md` → 35 |
   | Citação do cap. 1 §1.3 em `docs/pendencias.md` conferida | A §1.3 foi removida na T00-05; o cabeçalho do cap. 1 indica o destino `docs/decisoes.md` §2, que passou a ser citado | `sed -n 1,9p docs/plano/01-decisoes.md`; `grep -n "§1.3" docs/pendencias.md` |
   | Citações de CA em `docs/auditoria.md` e `docs/pendencias.md` (DEC-023) | CA-019 (auditoria §6, pendências PND-017) = reprodução temporal; CA-009 (PND-006/008) = prioridade com evidências insuficientes: ambos no sentido de `docs/validacao.md` §2; nenhuma renumeração | `git grep -n "CA-0" -- docs/auditoria.md docs/pendencias.md`; `docs/validacao.md` l. 116 e 192 |

4. **Testes executados e resultado:**

   | Teste ou comando | Resultado | Saída relevante |
   |---|---|---|
   | `-B -m unittest discover -s tests -v` (a partir de `implement/`, venv externo) | passou | `Ran 22 tests in 17.367s` / `OK` |
   | `tools/postgres_dev.ps1 -Action Status` (só leitura) | passou | `pg_ctl: server is running (PID: 14892)` |
   | `import wntr` no venv externo | passou | `1.5.0` |

   Verificações não executadas: smoke test do PostgreSQL (`-Action Check`) — não necessário para um passo documental; a §7 da auditoria cita o smoke test da instalação (`02377f8`) e deixa a evidência versionada desta máquina para a TOP-03 (M1).
5. **Limitações e pendências:**
   - Em `docs/auditoria.md`, as frases antigas ("pendentes de versionamento", "10 testes", "não há `.inp`") continuam no texto por exigência do critério (histórico preservado); a correção está nas notas datadas e na §7. Em `docs/coordenacao-agentes.md` §6, "Bloqueada" continua na coluna histórica de 2026-10-31.
   - `docs/coordenacao-agentes.md` §12 (Copilot CLI) recebeu uma nota da DEC-020 (itens 1 e 3), além das §6, §8 e §11 listadas como artefatos da DEC-020, porque descrevia commits só por outra instância, o que contradiz o executor único.
   - **Defasagens de outros documentos, não alteradas (fora desta linha):** `docs/roadmap.md:108` ("Sem o `.inp`, a tarefa permanece bloqueada") e `docs/validacao.md:215` ficam para a T00-08 (M5), que também trata `README.md` §2/§4 e `docs/implantacao.md` §1. `docs/decisoes.md:172` (limite da DEC-017) é texto de decisão aceita e não foi alterado.
   - A evidência versionada do PostgreSQL desta máquina continua pendente (TOP-03, M1); `implement/data/environment/postgres-dev-validation.json` não foi tocado (evidência do PO).
6. **Mudanças de contrato ou decisões necessárias:** nenhuma mudança de contrato. DEC-022 (itens 5 e 6), DEC-020 (notas na coordenação) e DEC-053 (infraestrutura local × implantação externa) aplicadas; todas provisórias, aguardando ratificação do PO (PND-020).
   Impacto em migrações: nenhum.

---

## 9. Decisões provisórias e mapa de reversão

O texto integral de cada DEC está só em `docs/decisoes.md` §2 (copiado do cap. 1 nas
tarefas T00-03, T00-04 e T00-05); `docs/plano/01-decisoes.md` guarda só as tabelas §1.4–§1.12. Esta tabela é o **mapa de reversão** (DEC-019): sempre que
um passo implementar uma decisão, registre aqui o ID da tarefa, o commit e os arquivos.

| DEC | Chave | Status | Desvio da resolução recomendada? | Commits (tarefa → hash) | Arquivos e módulos que a implementam |
|---|---|---|---|---|---|
| DEC-019 | politica-provisorias | Decisão do usuário/colaborador (decisão 1) | Não | T00-03 → `cf6a56d`; T00-04 → `1f7101a` | `docs/decisoes.md` (§1: dois status novos; DEC-019); `docs/pendencias.md` (PND-020 aberta, com a lista à parte de desvios C-08, C-22 e C-07) |
| DEC-020 | papeis-branch-push | Misto, por item: itens 3 e 4, Decisão do usuário/colaborador (decisões 4 e 7); itens 1, 2 e 5–7, Provisória — aguarda ratificação do PO (PO nº 1), adotados pelas decisões 4 e 7 do usuário | Não | T00-01 → `078a34e`; T00-03 → `cf6a56d`; T00-07 → este | `CLAUDE.md`, `docs/decisoes.md`; `docs/coordenacao-agentes.md` (cabeçalho; §4 e §11: nota "suspenso nesta execução — DEC-020", branch única `feature/mvp-aquagraph`; §6 sem estado próprio; §8: estados `Concluída` e `Verificada`; §12: commits pelo executor único) (T00-07) |
| DEC-021 | registro-decisoes-canonico | Provisória — aguarda ratificação do PO, adotada pela decisão 1 do usuário (DEC-019) | Não | T00-03 → `cf6a56d`; T00-05 → `54d89ad` | `docs/decisoes.md` (registro único; notas "Atualização (2026-11-02)" nas DECs antigas; série DEC-019..DEC-053 completa na T00-05) |
| DEC-022 | arquivo-estado | Misto, por item: cadência (item 2), Decisão do usuário/colaborador (decisão 7); itens 1–6, Provisória — aguarda ratificação do PO (PO nº 28), adotados pela decisão 7 do usuário | Não | T00-01 → `078a34e`; T00-02 → `760bd39`; T00-03 → `cf6a56d`; T00-04 → `1f7101a`; T00-05 → `54d89ad`; T00-06 → `db83ecb`; T00-07 → este | `PROJECT_STATE.md`, `CLAUDE.md`, `PLANO_MESTRE.md`, `docs/plano/`, `docs/decisoes.md`; `docs/pendencias.md` (PND-010/PND-016: artefatos versionados); `docs/plano/01-decisoes.md` reduzido às §1.4–§1.12 (texto das DECs só em `docs/decisoes.md`) e descrição do cap. 1 no `PLANO_MESTRE.md` (T00-05); `docs/plano/05-marcos.md` l. 503 (critério de saída do M0 reescrito para não encontrar a si mesmo, T00-06); itens 5 e 6, sincronização documental (T00-07): `docs/auditoria.md` (§7 "Sincronização do estado em 2026-11-02" e notas "Atualizado em 2026-11-02" nas §§1–6, só com acréscimos), `docs/pendencias.md` (notas nas PND-010/016 e PND-017, citação do antigo cap. 1 §1.3 → `docs/decisoes.md` §2, seção "sincronização do estado (T00-07)"), `docs/coordenacao-agentes.md` (§1 notas e classificação, §3 Papel 4, §6 apontando para o `PROJECT_STATE.md`, §9 e §10 notas) |
| DEC-023 | numeracao-ca-rf | Provisória — aguarda ratificação do PO (PO nº 2), adotada pela decisão 1 do usuário (DEC-019) | Não | T00-03 → `cf6a56d` (registro); T00-06 → `db83ecb` (aplicação); T00-07 → este (conferência em `docs/auditoria.md` e `docs/pendencias.md`, sem renumeração) | `docs/decisoes.md` (DEC-023); `docs/validacao.md` (§1: numeração e vocabulário único de status; §2 "CA-001 a CA-022", rastreio de CA-019/CA-020 a RF-016/RF-017; matriz com CA-001…CA-022 e CA-037…CA-054; §5 "CA-037 a CA-054"); `docs/requirements.md` (§3.1 e §3.2: RF-016/RF-017; RF-014 → CA-037, RF-015 → CA-038; status no vocabulário único; seções 1–4 na ordem do item 5); `docs/implantacao.md` §9 ("CA-037–054"); `docs/specs/README.md` (índice com os IDs novos e trilhas transversais); `docs/architecture/SDD.md` (l. 43, faixa de CAs); `docs/plano/05-marcos.md` (critério de saída do M0: busca que não encontra a si mesma) |
| DEC-024 | raiz-codigo | Provisória — aguarda ratificação do PO (PO nº 3), adotada pela decisão 1 do usuário (DEC-019) | Não | T00-03 → `cf6a56d` (registro) | `docs/decisoes.md` (DEC-024; nota na DEC-005) |
| DEC-025 | venv-externo | Misto, por item: caminho do venv nesta máquina, Decisão do usuário/colaborador (local); regra geral do item 1 e itens 2–5, Provisória — aguarda ratificação do PO (PO nº 19), adotados pela decisão 1 do usuário | Não | T00-03 → `cf6a56d` (registro) | (ambiente local; §3); `docs/decisoes.md` (DEC-025; nota na DEC-002) |
| DEC-026 | postgres-local | Misto, por item: item 1, Decisão do usuário/colaborador (decisão 2); itens 2–6, Provisória — aguarda ratificação do PO (PO nº 19), adotados pela decisão 2 do usuário | Não | instância instalada fora do repositório (registrada em `02377f8`); T00-03 → `cf6a56d` (registro) | (ambiente local; §3); `docs/decisoes.md` (DEC-026; nota na DEC-018) |
| DEC-027 | dependencias | Provisória — aguarda ratificação do PO (PO nº 20), adotada pela decisão 1 do usuário (DEC-019) | Não | T00-03 → `cf6a56d` (registro); T00-04 → `1f7101a` (PND-011) | `docs/decisoes.md` (DEC-027; notas nas DEC-002, DEC-005 e DEC-013); `docs/pendencias.md` (PND-011: dependência scikit-learn decidida provisoriamente) |
| DEC-028 | setor-unico | Provisória — aguarda ratificação do PO (PO nº 5), adotada pela decisão 1 do usuário (DEC-019) | Não | T00-04 → `1f7101a` (registro); T00-06 → `db83ecb` (CA-001 sem Alpha/Beta) | `docs/decisoes.md` (DEC-028); `docs/validacao.md` (matriz do CA-001: "Teste E2E do contexto único `net3`"; §1: "isolamento entre referência e cenários"; CA-001 item 3 sem Alpha/Beta) |
| DEC-029 | mapa-esquematico | Provisória — aguarda ratificação do PO (PO nº 4), adotada pela decisão 1 do usuário (DEC-019) | Não | T00-04 → `1f7101a` (registro) | `docs/decisoes.md` (DEC-029); `docs/pendencias.md` (PND-021) |
| DEC-030 | ids-net3 | Provisória — aguarda ratificação do PO (PO nº 5, parte IDs), adotada pela decisão 1 do usuário (DEC-019) | **Sim** (C-07: vínculo narrativo no catálogo de fixtures) | T00-04 → `1f7101a` (registro) | `docs/decisoes.md` (DEC-030, item 7: desvio C-07); `docs/pendencias.md` (PND-020, lista de desvios) |
| DEC-031 | bombas-valvulas | Provisória — aguarda ratificação do PO (PO nº 6), adotada pela decisão 1 do usuário (DEC-019) | **Sim** (C-08: entidades `Bomba`/`Valvula`; sem válvula experimental) | T00-04 → `1f7101a` (registro) | `docs/decisoes.md` (DEC-031, item 5: desvio C-08); `docs/pendencias.md` (PND-020, lista de desvios) |
| DEC-032 | contrato-v2 | Provisória — aguarda ratificação do PO (PO nº 7), adotada pela decisão 1 do usuário (DEC-019) | Não | T00-04 → `1f7101a` (registro) | `docs/decisoes.md` (DEC-032) |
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
| DEC-050 | f09-escopo | Misto, por item: item 2 (instalar o Ollama só com nova confirmação), Decisão do usuário/colaborador (decisão 3); item 1, Provisória — aguarda ratificação do PO (PO nº 17), adotado pela decisão 3 do usuário; itens 3–8, Provisória — aguarda ratificação do PO (PO nº 17), adotados pela decisão 1 do usuário (DEC-019) | Não | T00-05 → `54d89ad` (registro) | `docs/decisoes.md` (DEC-050) |
| DEC-051 | textos-ui | Provisória — aguarda ratificação do PO (PO nº 21; resolve também o C-29), adotada pela decisão 1 do usuário (DEC-019) | Não | T00-05 → `54d89ad` (registro) | `docs/decisoes.md` (DEC-051) |
| DEC-052 | referencia-visual | Provisória — aguarda ratificação do PO (PO nº 22), adotada pela decisão 5 do usuário | Não | T00-05 → `54d89ad` (registro) | `docs/decisoes.md` (DEC-052) |
| DEC-053 | escopo-final-implantacao | Provisória — aguarda ratificação do PO (PO nº 25) em todos os itens (1–4), adotados pelas decisões 4 e 6 do usuário; o item 4 restringe e vale de qualquer forma (AGENTS.md §2.12) | Não | T00-04 → `1f7101a` (PNDs); T00-05 → `54d89ad` (registro); T00-07 → este (coordenação) | `docs/decisoes.md` (DEC-053); `docs/pendencias.md` (PND-012/013/014: artefatos preparados sem execução); `docs/coordenacao-agentes.md` (§1 e §6: "infraestrutura local" separada de "implantação externa"; só a VPS fica bloqueada) |
