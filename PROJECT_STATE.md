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
| **Marco atual** | M0 — Fundação e governança · passo 3/15 concluído |
| **Passo deste commit** | T00-04 — decisões provisórias de dados, domínio e replay em `docs/decisoes.md`; PND-020/021/022 abertas e PNDs atualizadas em `docs/pendencias.md` (`git log --grep T00-04`) |
| **Hash do passo anterior** | `cf6a56d` |
| **Próximo passo exato** | **M0 · passo 4/15 · T00-05** `docs(decisoes)`: registrar em `docs/decisoes.md` §2, depois da DEC-043, as DEC-044, DEC-045, DEC-046, DEC-047, DEC-048, DEC-050, DEC-049, DEC-051, DEC-052 e DEC-053, com o status **de cada item** e o desvio declarado do C-22 (DEC-045, item 1). Status no cap. 1: DEC-050 mista por item (item 2: Decisão do usuário/colaborador, decisão 3); DEC-052 provisória adotada pela decisão 5 do usuário; DEC-053 provisória em todos os itens, adotada pelas decisões 4 e 6 do usuário — corrigir na §9 deste arquivo as linhas da DEC-052 ("Decisão do usuário/colaborador") e da DEC-053 ("Misto"), que divergem do cap. 1. Texto-fonte: `docs/plano/01-decisoes.md` §1.3, Blocos F e G; mesmo formato e mesmas adaptações das T00-03/T00-04 (título `### DEC-NNN: …`, campos Responsável/Data/Ratificação da §1.1, ", adotada pela decisão 1 do usuário (DEC-019)" no status quando ele não cita a decisão do usuário, "§1.x" → `` `docs/plano/01-decisoes.md` §1.x ``); atualizar a nota de abertura da série (números faltantes). Em `agents/README.md`, Fronteira F07 (`:152`), acrescentar a nota da DEC-047 ("Provisoriamente (DEC-047): RF treinado em base sintética rotulada, sem dados elegíveis; as métricas não são evidência de desempenho"). Reduzir `docs/plano/01-decisoes.md` às §1.4–§1.12, sem duplicar o texto das DECs, preservando o que as DEC-021 e DEC-027 citam das §1.1 e §1.2. Critério de pronto: linha T00-05 em `docs/plano/05-marcos.md` §5.4.1 |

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
| M0 | Fundação e governança | 🟡 em andamento | 3/15 | este (T00-04) | — |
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
| **Total** | | | **3/189** | | |

Legenda: ⚪ não iniciado · 🟡 em andamento · ✅ concluído e verificado · ⛔ bloqueado

### Tarefas do marco atual (M0)

Estados conforme a DEC-020: `Planejada`, `Pronta`, `Em execução`, `Bloqueada`, `Em revisão`, `Concluída`, `Verificada`, `Integrada`.

| Passo | ID | Descrição | Estado | Commit |
|---|---|---|---|---|
| — | T00-01 | `CLAUDE.md` + `PROJECT_STATE.md` (retomada entre sessões) | Concluída | `078a34e` |
| 1 | T00-02 | Plano mestre e capítulos em `docs/plano/` | Concluída | `760bd39` |
| 2 | T00-03 | DECs de governança e fundação em `docs/decisoes.md` | Concluída | `cf6a56d` |
| 3 | T00-04 | DECs de dados, domínio e replay; PNDs novas | Concluída | este — `git log --grep T00-04` |
| 4 | T00-05 | DECs de features, UI e escopo; cap. 1 reduzido às tabelas | Pronta | — |
| 5 | T00-06 | Renumeração de CA/RF, matriz e índice de specs | Planejada | — |
| 6 | T00-07 | Auditoria, pendências e coordenação sincronizadas | Planejada | — |
| 7 | T00-09 | Raiz do código e propriedade (AGENTS.md §4-A, agents/README, specs/README) | Planejada | — |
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
| 2026-11-02 | 1 | Clone; branch `feature/mvp-aquagraph`; leitura integral do repositório (10 agentes); venv Python 3.12 e 22 testes verificados; decisões do usuário registradas; PostgreSQL 17.11 dev instalado; plano mestre elaborado (linha de base em 5 capítulos, revisão adversarial) e versionado; DECs de governança e fundação registradas; DECs de dados, domínio e replay registradas e PNDs atualizadas (PND-020/021/022 abertas) | `078a34e`, `02377f8`, `760bd39`, `cf6a56d`, T00-04 |

---

## 8. Último relatório de entrega

Passo: M0 · 3/15 · tarefa T00-04 · commit: este (`git log --grep T00-04`) · passo anterior: `cf6a56d` · 2026-11-02
Tarefa(s): T00-04 · Papel exercido: 1 — Especificação e Produto · Branch: `feature/mvp-aquagraph`

1. **Tarefas concluídas:** T00-04 — decisões provisórias de dados, domínio e replay registradas em `docs/decisoes.md` §2: DEC-028..DEC-039 (entre a DEC-027 e a DEC-040) e DEC-041..DEC-043 (depois da DEC-040), com o texto de `docs/plano/01-decisoes.md` §1.3 (Blocos C, D e E), o status de cada uma e os desvios declarados (C-07 na DEC-030, item 7; C-08 na DEC-031, item 5); nota de abertura da série atualizada. Em `docs/pendencias.md`, conforme `docs/plano/01-decisoes.md` §1.6: PND-020 (com a lista à parte de desvios C-08, C-22 e C-07), PND-021 e PND-022 abertas; PND-011 atualizada; PND-005, 010, 012, 013, 014, 016, 017 e 019 atualizadas; nova seção de detalhamento "Atualização de 2026-11-02", sem reescrever o histórico.
2. **Arquivos alterados:** `docs/decisoes.md` (modificado), `docs/pendencias.md` (modificado), `PROJECT_STATE.md` (modificado).
3. **Critérios verificados e evidências:**

   | Critério ("Pronto quando", `docs/plano/05-marcos.md` §5.4.1) | Resultado observado | Evidência |
   |---|---|---|
   | DEC-028, 029, 030, 031, 037, 032, 033, 035, 036, 034, 041, 042, 043, 039 e 038 registradas | As 15 DECs presentes, em ordem numérica: DEC-028 (l. 675) … DEC-039 (l. 1167), DEC-040 (l. 1203), DEC-041 (l. 1250) … DEC-043 (l. 1386) | `grep -n "^### DEC-0" docs/decisoes.md` |
   | Texto fiel ao cap. 1 | Comparação linha a linha de cada bloco com `docs/plano/01-decisoes.md`: as únicas diferenças são o título (`### DEC-NNN: …`), o acréscimo ", adotada pela decisão 1 do usuário (DEC-019)" no status, os três campos comuns da §1.1 (Responsável, Data, Ratificação) e as três referências "§1.x" explicitadas como `docs/plano/01-decisoes.md` §1.x (DEC-029: §1.4 e §1.6; DEC-031: §1.1) — 111 linhas diferentes no total, todas desses tipos | script de comparação com `difflib` (scratchpad, fora do repositório) |
   | Desvios declarados (C-07, C-08) | DEC-030 item 7 "Desvio da resolução recomendada (C-07)" (l. 791); DEC-031 item 5 "Desvio da resolução recomendada (C-08)" (l. 843), com justificativa e custo de reversão | `grep -n "Desvio da resolução recomendada (C-0[78])" docs/decisoes.md` |
   | Status de cada item (cap. 1 §1.1) | As 15 DECs: "Provisória — aguarda ratificação do PO", com a decisão do PO de origem quando o cap. 1 a cita e "adotada pela decisão 1 do usuário (DEC-019)"; nenhuma mistura status. §9 deste arquivo atualizada com o mesmo status | `grep -c "adotada pela decisão 1 do usuário (DEC-019)" docs/decisoes.md` → 20 (5 da T00-03 + 15) |
   | PND-020 (com a lista à parte de desvios), PND-021 e PND-022 abertas | Linhas novas na tabela da §2 e seções de detalhamento; a PND-020 lista à parte C-08 (DEC-031 item 5), C-22 (DEC-045 item 1) e C-07 (DEC-030 item 7), com o custo de reversão de cada um | `grep -n "PND-02[012]" docs/pendencias.md` (l. 41–43, 102–114) |
   | PND-011 atualizada | Status: "Aberta quanto à elegibilidade da base real — dependência scikit-learn decidida provisoriamente (DEC-027/DEC-047); a F07 roda sobre base sintética rotulada e suas métricas não são evidência de desempenho"; detalhamento com o texto da §1.6 (pré-condição da T07-09; sem ele, vale a CT-03) | `git diff docs/pendencias.md` |
   | Demais PNDs conforme o cap. 1 §1.6 | PND-005 → "Resolvida provisoriamente (2 h / 24 h em tempo simulado) — DEC-036"; PND-010/016 → artefatos versionados (`49cd26f`, `0e6d380`, conferidos com `git show --stat`) — DEC-022; PND-012/013/014 → continuam abertas, artefatos preparados sem execução (DEC-053); PND-017 → implementação local pelas TNET3-05 em diante (DEC-041); PND-019 → "Resolvida provisoriamente quanto aos parâmetros; geração pendente — DEC-037, DEC-038" | `git diff docs/pendencias.md` |

4. **Testes executados e resultado:**

   | Teste ou comando | Resultado | Saída relevante |
   |---|---|---|
   | `-B -m unittest discover -s tests -v` (a partir de `implement/`) | passou | `Ran 22 tests in 6.571s` / `OK` |

   Verificações não executadas: nenhuma (o passo só altera documentação).
5. **Limitações e pendências:**
   - Adaptações de forma, as mesmas da T00-03: (a) origem "adotada pela decisão 1 do usuário (DEC-019)" no status (cap. 1 §1.1); (b) campos comuns da §1.1 repetidos em cada entrada; (c) "§1.x" → `docs/plano/01-decisoes.md` §1.x.
   - As DECs registradas citam DECs ainda não registradas em `docs/decisoes.md` (DEC-044..DEC-053); entram na T00-05.
   - A PND-020 cita o desvio C-22 (DEC-045), e as PND-011, 012–014 e 022 citam a DEC-047 e a DEC-053, que só são registradas na T00-05; a §9 já aponta esses arquivos nas linhas da DEC-047 e da DEC-053.
   - Na §9, as linhas da DEC-052 ("Decisão do usuário/colaborador") e da DEC-053 ("Misto") divergem do cap. 1 (DEC-052: provisória adotada pela decisão 5 do usuário; DEC-053: provisória em todos os itens, adotada pelas decisões 4 e 6); a correção fica para a T00-05, que registra essas DECs.
   - Na PND-021 e na PND-022, o responsável (Helcio Nogueira) e o impacto foram preenchidos a partir das DEC-029 e DEC-047; a §1.6 do cap. 1 não os fixa.
   - Registrar as DECs não implementa os artefatos que elas preveem (contrato v2, `src/domain/ids.py`, catálogo de fixtures, gerador, replay persistente etc.): cada um fica na tarefa citada na própria DEC.
6. **Mudanças de contrato ou decisões necessárias:** nenhuma mudança de contrato (a DEC-032 só é registrada; a aplicação é nos passos TCV). DEC-028..039 e DEC-041..043 registradas como provisórias, aguardando ratificação do PO (PND-020); desvio C-08 com pedido de ratificação prioritário, antes da TCV-02.b (M3).
   Impacto em migrações: nenhum.

---

## 9. Decisões provisórias e mapa de reversão

O texto integral está em `docs/plano/01-decisoes.md` e passa para `docs/decisoes.md` nas
tarefas T00-03, T00-04 e T00-05. Esta tabela é o **mapa de reversão** (DEC-019): sempre que
um passo implementar uma decisão, registre aqui o ID da tarefa, o commit e os arquivos.

| DEC | Chave | Status | Desvio da resolução recomendada? | Commits (tarefa → hash) | Arquivos e módulos que a implementam |
|---|---|---|---|---|---|
| DEC-019 | politica-provisorias | Decisão do usuário/colaborador (decisão 1) | Não | T00-03 → `cf6a56d`; T00-04 → este | `docs/decisoes.md` (§1: dois status novos; DEC-019); `docs/pendencias.md` (PND-020 aberta, com a lista à parte de desvios C-08, C-22 e C-07) |
| DEC-020 | papeis-branch-push | Misto, por item: itens 3 e 4, Decisão do usuário/colaborador (decisões 4 e 7); itens 1, 2 e 5–7, Provisória — aguarda ratificação do PO (PO nº 1), adotados pelas decisões 4 e 7 do usuário | Não | T00-01 → `078a34e`; T00-03 → `cf6a56d` | `CLAUDE.md`, `docs/decisoes.md` |
| DEC-021 | registro-decisoes-canonico | Provisória — aguarda ratificação do PO, adotada pela decisão 1 do usuário (DEC-019) | Não | T00-03 → `cf6a56d` | `docs/decisoes.md` (registro único; notas "Atualização (2026-11-02)" nas DECs antigas) |
| DEC-022 | arquivo-estado | Misto, por item: cadência (item 2), Decisão do usuário/colaborador (decisão 7); itens 1–6, Provisória — aguarda ratificação do PO (PO nº 28), adotados pela decisão 7 do usuário | Não | T00-01 → `078a34e`; T00-02 → `760bd39`; T00-03 → `cf6a56d`; T00-04 → este | `PROJECT_STATE.md`, `CLAUDE.md`, `PLANO_MESTRE.md`, `docs/plano/`, `docs/decisoes.md`; `docs/pendencias.md` (PND-010/PND-016: artefatos versionados) |
| DEC-023 | numeracao-ca-rf | Provisória — aguarda ratificação do PO (PO nº 2), adotada pela decisão 1 do usuário (DEC-019) | Não | T00-03 → `cf6a56d` (registro) | `docs/decisoes.md` |
| DEC-024 | raiz-codigo | Provisória — aguarda ratificação do PO (PO nº 3), adotada pela decisão 1 do usuário (DEC-019) | Não | T00-03 → `cf6a56d` (registro) | `docs/decisoes.md` (DEC-024; nota na DEC-005) |
| DEC-025 | venv-externo | Misto, por item: caminho do venv nesta máquina, Decisão do usuário/colaborador (local); regra geral do item 1 e itens 2–5, Provisória — aguarda ratificação do PO (PO nº 19), adotados pela decisão 1 do usuário | Não | T00-03 → `cf6a56d` (registro) | (ambiente local; §3); `docs/decisoes.md` (DEC-025; nota na DEC-002) |
| DEC-026 | postgres-local | Misto, por item: item 1, Decisão do usuário/colaborador (decisão 2); itens 2–6, Provisória — aguarda ratificação do PO (PO nº 19), adotados pela decisão 2 do usuário | Não | instância instalada fora do repositório (registrada em `02377f8`); T00-03 → `cf6a56d` (registro) | (ambiente local; §3); `docs/decisoes.md` (DEC-026; nota na DEC-018) |
| DEC-027 | dependencias | Provisória — aguarda ratificação do PO (PO nº 20), adotada pela decisão 1 do usuário (DEC-019) | Não | T00-03 → `cf6a56d` (registro); T00-04 → este (PND-011) | `docs/decisoes.md` (DEC-027; notas nas DEC-002, DEC-005 e DEC-013); `docs/pendencias.md` (PND-011: dependência scikit-learn decidida provisoriamente) |
| DEC-028 | setor-unico | Provisória — aguarda ratificação do PO (PO nº 5), adotada pela decisão 1 do usuário (DEC-019) | Não | T00-04 → este (registro) | `docs/decisoes.md` (DEC-028) |
| DEC-029 | mapa-esquematico | Provisória — aguarda ratificação do PO (PO nº 4), adotada pela decisão 1 do usuário (DEC-019) | Não | T00-04 → este (registro) | `docs/decisoes.md` (DEC-029); `docs/pendencias.md` (PND-021) |
| DEC-030 | ids-net3 | Provisória — aguarda ratificação do PO (PO nº 5, parte IDs), adotada pela decisão 1 do usuário (DEC-019) | **Sim** (C-07: vínculo narrativo no catálogo de fixtures) | T00-04 → este (registro) | `docs/decisoes.md` (DEC-030, item 7: desvio C-07); `docs/pendencias.md` (PND-020, lista de desvios) |
| DEC-031 | bombas-valvulas | Provisória — aguarda ratificação do PO (PO nº 6), adotada pela decisão 1 do usuário (DEC-019) | **Sim** (C-08: entidades `Bomba`/`Valvula`; sem válvula experimental) | T00-04 → este (registro) | `docs/decisoes.md` (DEC-031, item 5: desvio C-08); `docs/pendencias.md` (PND-020, lista de desvios) |
| DEC-032 | contrato-v2 | Provisória — aguarda ratificação do PO (PO nº 7), adotada pela decisão 1 do usuário (DEC-019) | Não | T00-04 → este (registro) | `docs/decisoes.md` (DEC-032) |
| DEC-033 | taxonomia-proveniencia | Provisória — aguarda ratificação do PO (PO nº 8), adotada pela decisão 1 do usuário (DEC-019) | Não | T00-04 → este (registro) | `docs/decisoes.md` (DEC-033) |
| DEC-034 | pressoes-negativas | Provisória — aguarda ratificação do PO (PO nº 11), adotada pela decisão 1 do usuário (DEC-019) | Não | T00-04 → este (registro) | `docs/decisoes.md` (DEC-034) |
| DEC-035 | fonte-leituras-tela1 | Provisória — aguarda ratificação do PO (PO nº 9), adotada pela decisão 1 do usuário (DEC-019) | Não | T00-04 → este (registro) | `docs/decisoes.md` (DEC-035) |
| DEC-036 | limiares-atualidade | Provisória — aguarda ratificação do PO (PO nº 10), adotada pela decisão 1 do usuário (DEC-019) | Não | T00-04 → este (registro) | `docs/decisoes.md` (DEC-036); `docs/pendencias.md` (PND-005 resolvida provisoriamente) |
| DEC-037 | fixtures-catalogo | Provisória — aguarda ratificação do PO (PO nº 5, parte fixtures), adotada pela decisão 1 do usuário (DEC-019) | Não | T00-04 → este (registro) | `docs/decisoes.md` (DEC-037); `docs/pendencias.md` (PND-019 resolvida provisoriamente quanto aos parâmetros) |
| DEC-038 | gerador-mocks | Provisória — aguarda ratificação do PO (PO nº 26), adotada pela decisão 1 do usuário (DEC-019) | Não | T00-04 → este (registro) | `docs/decisoes.md` (DEC-038); `docs/pendencias.md` (PND-019 resolvida provisoriamente quanto aos parâmetros) |
| DEC-039 | sem-vinculo | Provisória — aguarda ratificação do PO (PO nº 24), adotada pela decisão 1 do usuário (DEC-019) | Não | T00-04 → este (registro) | `docs/decisoes.md` (DEC-039) |
| DEC-040 | persistencia-postgres | Provisória — aguarda ratificação do PO, adotada pela decisão 1 do usuário (DEC-019) | Não | T00-03 → `cf6a56d` (registro) | `docs/decisoes.md` (DEC-040; DEC-006 anotada como substituída) |
| DEC-041 | replay-persistente | Provisória — aguarda ratificação do PO, adotada pela decisão 1 do usuário (DEC-019) | Não | T00-04 → este (registro) | `docs/decisoes.md` (DEC-041); `docs/pendencias.md` (PND-017) |
| DEC-042 | controle-replay | Provisória — aguarda ratificação do PO (PO nº 23), adotada pela decisão 1 do usuário (DEC-019) | Não | T00-04 → este (registro) | `docs/decisoes.md` (DEC-042) |
| DEC-043 | horizonte-tela2 | Provisória — aguarda ratificação do PO (PO nº 27), adotada pela decisão 1 do usuário (DEC-019) | Não | T00-04 → este (registro) | `docs/decisoes.md` (DEC-043) |
| DEC-044 | f04-investigacao | Provisória — aguarda ratificação do PO | Não | — | — |
| DEC-045 | f05-cenarios | Provisória — aguarda ratificação do PO | **Sim** (C-22: "pendente de execução" derivado em `VisaoCenario`) | — | — |
| DEC-046 | f06-sensores | Provisória — aguarda ratificação do PO | Não | — | — |
| DEC-047 | f07-modelo | Provisória — aguarda ratificação do PO | Não | T00-04 → este (PNDs; DEC registrada na T00-05) | `docs/pendencias.md` (PND-011 atualizada; PND-022 aberta) |
| DEC-048 | f08-estados | Provisória — aguarda ratificação do PO | Não | — | — |
| DEC-049 | f10-escopo | Provisória — aguarda ratificação do PO | Não | — | — |
| DEC-050 | f09-escopo | Misto, por item (cap. 1) | Não | — | — |
| DEC-051 | textos-ui | Provisória — aguarda ratificação do PO | Não | — | — |
| DEC-052 | referencia-visual | Decisão do usuário/colaborador | Não | — | — |
| DEC-053 | escopo-final-implantacao | Misto, por item (cap. 1) | Não | T00-04 → este (PNDs; DEC registrada na T00-05) | `docs/pendencias.md` (PND-012/013/014: artefatos preparados sem execução) |
