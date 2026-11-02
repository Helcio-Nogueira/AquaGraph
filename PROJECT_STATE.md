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
| **Marco atual** | M0 — Fundação e governança · passo 2/15 concluído |
| **Passo deste commit** | T00-03 — decisões provisórias de governança e fundação em `docs/decisoes.md` (`git log --grep T00-03`) |
| **Hash do passo anterior** | `760bd39` |
| **Próximo passo exato** | **M0 · passo 3/15 · T00-04** `docs(decisoes)`: registrar em `docs/decisoes.md` §2 as DEC-028, DEC-029, DEC-030, DEC-031, DEC-037, DEC-032, DEC-033, DEC-035, DEC-036, DEC-034, DEC-041, DEC-042, DEC-043, DEC-039 e DEC-038, com o status **de cada item** e os desvios declarados (C-07 na DEC-030, C-08 na DEC-031). As DEC-028..DEC-039 entram entre a DEC-027 e a DEC-040; as DEC-041..DEC-043, depois da DEC-040. Texto-fonte: `docs/plano/01-decisoes.md` §1.3, Blocos C, D e E; mesmo formato e mesmas adaptações da T00-03 (título `### DEC-NNN: …`, campos Responsável/Data/Ratificação da §1.1, "§1.x" → `` `docs/plano/01-decisoes.md` §1.x ``). Em `docs/pendencias.md`, conforme `docs/plano/01-decisoes.md` §1.6: abrir PND-020 (com a lista à parte de desvios C-08, C-22 e C-07), PND-021 e PND-022; atualizar a PND-011 ("dependência scikit-learn decidida provisoriamente; elegibilidade aberta") e as demais PNDs da tabela. Critério de pronto: linha T00-04 em `docs/plano/05-marcos.md` §5.4.1 |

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
| M0 | Fundação e governança | 🟡 em andamento | 2/15 | este (T00-03) | — |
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
| **Total** | | | **2/189** | | |

Legenda: ⚪ não iniciado · 🟡 em andamento · ✅ concluído e verificado · ⛔ bloqueado

### Tarefas do marco atual (M0)

Estados conforme a DEC-020: `Planejada`, `Pronta`, `Em execução`, `Bloqueada`, `Em revisão`, `Concluída`, `Verificada`, `Integrada`.

| Passo | ID | Descrição | Estado | Commit |
|---|---|---|---|---|
| — | T00-01 | `CLAUDE.md` + `PROJECT_STATE.md` (retomada entre sessões) | Concluída | `078a34e` |
| 1 | T00-02 | Plano mestre e capítulos em `docs/plano/` | Concluída | `760bd39` |
| 2 | T00-03 | DECs de governança e fundação em `docs/decisoes.md` | Concluída | este — `git log --grep T00-03` |
| 3 | T00-04 | DECs de dados, domínio e replay; PNDs novas | Pronta | — |
| 4 | T00-05 | DECs de features, UI e escopo; cap. 1 reduzido às tabelas | Planejada | — |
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
| PND-020 | DEC-019..DEC-053 aguardam ratificação do PO | Uma decisão rejeitada exige um commit de correção guiado pela §9 | Seguir com as provisórias; registrar commits na §9 | Ratificação ou rejeição do PO |
| Desvio C-08 (DEC-031) | Entidades `Bomba`/`Valvula` em vez de `Trecho.tipo_ligacao` (resolução recomendada) e nenhuma válvula experimental | Reversão **cara** depois da TCV-02.b (M3) | Pedir ao PO a confirmação desse ponto antes da TCV-02.b | Confirmação do PO ou volta para `tipo_ligacao` antes do M3 |
| Desvios C-22 (DEC-045) e C-07 (DEC-030) | "Pendente de execução" derivado; vínculo narrativo no catálogo de fixtures | Reversão barata | Informar o PO | Ratificação |
| R12 | Permissão de push em `origin` ainda não testada | Fechamento dos marcos | Testar no fechamento do M0; nunca `--force` | Push aceito |
| PND-012/013/014 | VPS, domínio, backups externos e Tailscale | M15 só prepara artefatos | Nada a executar sem autorização | Autorização do PO/usuário |
| DEC-050 | Instalação do Ollama/Nemotron (F09) | M16 | Perguntar ao usuário ao chegar no M16 | Confirmação do usuário |

---

## 7. Histórico de sessões

| Data | Sessão | O que foi feito | Commits |
|---|---|---|---|
| 2026-11-02 | 1 | Clone; branch `feature/mvp-aquagraph`; leitura integral do repositório (10 agentes); venv Python 3.12 e 22 testes verificados; decisões do usuário registradas; PostgreSQL 17.11 dev instalado; plano mestre elaborado (linha de base em 5 capítulos, revisão adversarial) e versionado; DECs de governança e fundação registradas | `078a34e`, `02377f8`, `760bd39`, T00-03 |

---

## 8. Último relatório de entrega

Passo: M0 · 2/15 · tarefa T00-03 · commit: este (`git log --grep T00-03`) · passo anterior: `760bd39` · 2026-11-02
Tarefa(s): T00-03 · Papel exercido: 1 — Especificação e Produto · Branch: `feature/mvp-aquagraph`

1. **Tarefas concluídas:** T00-03 — decisões provisórias de governança e fundação registradas em `docs/decisoes.md` §2: DEC-019, DEC-020, DEC-021, DEC-022, DEC-023, DEC-024, DEC-025, DEC-026, DEC-027 e DEC-040, com o texto de `docs/plano/01-decisoes.md` §1.3 e o status de cada item; notas "Atualização (2026-11-02)" da §1.4 do cap. 1 gravadas nas DEC-002, 005, 006 (anotada como **Substituída** quanto à persistência operacional), 007, 008, 010, 013, 016, 017 e 018; os dois status novos acrescentados à §1 de `docs/decisoes.md`.
2. **Arquivos alterados:** `docs/decisoes.md` (modificado), `PROJECT_STATE.md` (modificado).
3. **Critérios verificados e evidências:**

   | Critério ("Pronto quando", `docs/plano/05-marcos.md` §5.4.1) | Resultado observado | Evidência |
   |---|---|---|
   | DEC-019, 020, 021, 023, 024, 022, 025, 027, 026 e 040 registradas | As 10 DECs presentes, em ordem numérica (DEC-040 depois da DEC-027; DEC-028..039 entram na T00-04) | `grep -n "^### DEC-0[1-4][0-9]" docs/decisoes.md` → DEC-019 (l. 219) … DEC-027 (l. 596), DEC-040 (l. 675) |
   | Texto fiel ao cap. 1 | Comparação linha a linha de cada bloco com `docs/plano/01-decisoes.md`: as únicas diferenças são o título (`### DEC-NNN: …`), os campos comuns da §1.1 (Responsável, Data, Ratificação), a citação da decisão do usuário no status e as referências "§1.x" explicitadas como `docs/plano/01-decisoes.md` §1.x (DEC-021 item 4 traz a lista de campos da §1.2) | script de comparação com `difflib` (scratchpad, fora do repositório) |
   | Cada item com o seu status (cap. 1 §1.1) | DEC-019: "Decisão do usuário/colaborador (decisão 1)"; DEC-020, 022, 025 e 026: status por item; DEC-021, 023, 024, 027 e 040: "Provisória — aguarda ratificação do PO", citando "adotada pela decisão 1 do usuário (DEC-019)" | `grep -n "Status:\|Provisória — aguarda" docs/decisoes.md` |
   | Notas da §1.4 gravadas nas DECs antigas; DEC-006 anotada como substituída | 10 notas "Atualização (2026-11-02)"; DEC-006: "**Substituída** quanto à persistência operacional pela DEC-013, DEC-018 e DEC-040; o `DataStore` em memória continua para testes e validação de importação." | `grep -c "Atualização (2026-11-02)" docs/decisoes.md` → 10; `grep -n Substituída docs/decisoes.md` → l. 80 |
   | §1 com os dois status novos | "Provisória — aguarda ratificação do PO" e "Decisão do usuário/colaborador" na lista da §1, com o significado da §1.1 do cap. 1 | `git diff docs/decisoes.md` (§1) |

4. **Testes executados e resultado:**

   | Teste ou comando | Resultado | Saída relevante |
   |---|---|---|
   | `-B -m unittest discover -s tests -v` (a partir de `implement/`) | passou | `Ran 22 tests in 6.813s` / `OK` |

   Verificações não executadas: nenhuma (o passo só altera documentação).
5. **Limitações e pendências:**
   - Adaptações de forma: (a) no status das DEC-021, 023, 024, 027, 040 e da regra geral da DEC-025, acrescentada a origem "adotada pela decisão 1 do usuário (DEC-019)", exigida pelo critério da T00-03 e pela §1.1 do cap. 1; (b) campos comuns da §1.1 repetidos em cada entrada; (c) nota de abertura da série antes da DEC-019 ("cap. N" = `docs/plano/0N-*.md`; caminhos relativos a `implement/`).
   - As notas da §1.4 citam DECs ainda não registradas em `docs/decisoes.md` (DEC-028, 029, 041, 042, 047, 050, 051, 053); entram na T00-04 e na T00-05.
   - A DEC-027 cita as verificações de `docs/plano/01-decisoes.md` §1.1, e a DEC-021 cita o formato da §1.2. A T00-05 reduz o cap. 1 às §1.4–§1.12: ela precisa preservar essas referências (a lista de campos da §1.2 já está copiada na DEC-021, item 4).
   - Registrar as DECs não implementa os artefatos que elas preveem (ex.: `regras-v1.toml`, `verificar_ambiente.py`, lock, papéis do banco): cada um fica na tarefa citada na própria DEC.
6. **Mudanças de contrato ou decisões necessárias:** nenhuma mudança de contrato. DEC-019..027 e DEC-040 registradas como provisórias (DEC-019 e itens locais: decisão do usuário/colaborador), aguardando ratificação do PO (PND-020, aberta na T00-04).
   Impacto em migrações: nenhum.

---

## 9. Decisões provisórias e mapa de reversão

O texto integral está em `docs/plano/01-decisoes.md` e passa para `docs/decisoes.md` nas
tarefas T00-03, T00-04 e T00-05. Esta tabela é o **mapa de reversão** (DEC-019): sempre que
um passo implementar uma decisão, registre aqui o ID da tarefa, o commit e os arquivos.

| DEC | Chave | Status | Desvio da resolução recomendada? | Commits (tarefa → hash) | Arquivos e módulos que a implementam |
|---|---|---|---|---|---|
| DEC-019 | politica-provisorias | Decisão do usuário/colaborador (decisão 1) | Não | T00-03 → este | `docs/decisoes.md` (§1: dois status novos; DEC-019) |
| DEC-020 | papeis-branch-push | Misto, por item: itens 3 e 4, Decisão do usuário/colaborador (decisões 4 e 7); itens 1, 2 e 5–7, Provisória — aguarda ratificação do PO (PO nº 1), adotados pelas decisões 4 e 7 do usuário | Não | T00-01 → `078a34e`; T00-03 → este | `CLAUDE.md`, `docs/decisoes.md` |
| DEC-021 | registro-decisoes-canonico | Provisória — aguarda ratificação do PO, adotada pela decisão 1 do usuário (DEC-019) | Não | T00-03 → este | `docs/decisoes.md` (registro único; notas "Atualização (2026-11-02)" nas DECs antigas) |
| DEC-022 | arquivo-estado | Misto, por item: cadência (item 2), Decisão do usuário/colaborador (decisão 7); itens 1–6, Provisória — aguarda ratificação do PO (PO nº 28), adotados pela decisão 7 do usuário | Não | T00-01 → `078a34e`; T00-02 → `760bd39`; T00-03 → este | `PROJECT_STATE.md`, `CLAUDE.md`, `PLANO_MESTRE.md`, `docs/plano/`, `docs/decisoes.md` |
| DEC-023 | numeracao-ca-rf | Provisória — aguarda ratificação do PO (PO nº 2), adotada pela decisão 1 do usuário (DEC-019) | Não | T00-03 → este (registro) | `docs/decisoes.md` |
| DEC-024 | raiz-codigo | Provisória — aguarda ratificação do PO (PO nº 3), adotada pela decisão 1 do usuário (DEC-019) | Não | T00-03 → este (registro) | `docs/decisoes.md` (DEC-024; nota na DEC-005) |
| DEC-025 | venv-externo | Misto, por item: caminho do venv nesta máquina, Decisão do usuário/colaborador (local); regra geral do item 1 e itens 2–5, Provisória — aguarda ratificação do PO (PO nº 19), adotados pela decisão 1 do usuário | Não | T00-03 → este (registro) | (ambiente local; §3); `docs/decisoes.md` (DEC-025; nota na DEC-002) |
| DEC-026 | postgres-local | Misto, por item: item 1, Decisão do usuário/colaborador (decisão 2); itens 2–6, Provisória — aguarda ratificação do PO (PO nº 19), adotados pela decisão 2 do usuário | Não | instância instalada fora do repositório (registrada em `02377f8`); T00-03 → este (registro) | (ambiente local; §3); `docs/decisoes.md` (DEC-026; nota na DEC-018) |
| DEC-027 | dependencias | Provisória — aguarda ratificação do PO (PO nº 20), adotada pela decisão 1 do usuário (DEC-019) | Não | T00-03 → este (registro) | `docs/decisoes.md` (DEC-027; notas nas DEC-002, DEC-005 e DEC-013) |
| DEC-028 | setor-unico | Provisória — aguarda ratificação do PO | Não | — | — |
| DEC-029 | mapa-esquematico | Provisória — aguarda ratificação do PO | Não | — | — |
| DEC-030 | ids-net3 | Provisória — aguarda ratificação do PO | **Sim** (C-07: vínculo narrativo no catálogo de fixtures) | — | — |
| DEC-031 | bombas-valvulas | Provisória — aguarda ratificação do PO | **Sim** (C-08: entidades `Bomba`/`Valvula`; sem válvula experimental) | — | — |
| DEC-032 | contrato-v2 | Provisória — aguarda ratificação do PO | Não | — | — |
| DEC-033 | taxonomia-proveniencia | Provisória — aguarda ratificação do PO | Não | — | — |
| DEC-034 | pressoes-negativas | Provisória — aguarda ratificação do PO | Não | — | — |
| DEC-035 | fonte-leituras-tela1 | Provisória — aguarda ratificação do PO | Não | — | — |
| DEC-036 | limiares-atualidade | Provisória — aguarda ratificação do PO | Não | — | — |
| DEC-037 | fixtures-catalogo | Provisória — aguarda ratificação do PO | Não | — | — |
| DEC-038 | gerador-mocks | Provisória — aguarda ratificação do PO | Não | — | — |
| DEC-039 | sem-vinculo | Provisória — aguarda ratificação do PO | Não | — | — |
| DEC-040 | persistencia-postgres | Provisória — aguarda ratificação do PO, adotada pela decisão 1 do usuário (DEC-019) | Não | T00-03 → este (registro) | `docs/decisoes.md` (DEC-040; DEC-006 anotada como substituída) |
| DEC-041 | replay-persistente | Provisória — aguarda ratificação do PO | Não | — | — |
| DEC-042 | controle-replay | Provisória — aguarda ratificação do PO | Não | — | — |
| DEC-043 | horizonte-tela2 | Provisória — aguarda ratificação do PO | Não | — | — |
| DEC-044 | f04-investigacao | Provisória — aguarda ratificação do PO | Não | — | — |
| DEC-045 | f05-cenarios | Provisória — aguarda ratificação do PO | **Sim** (C-22: "pendente de execução" derivado em `VisaoCenario`) | — | — |
| DEC-046 | f06-sensores | Provisória — aguarda ratificação do PO | Não | — | — |
| DEC-047 | f07-modelo | Provisória — aguarda ratificação do PO | Não | — | — |
| DEC-048 | f08-estados | Provisória — aguarda ratificação do PO | Não | — | — |
| DEC-049 | f10-escopo | Provisória — aguarda ratificação do PO | Não | — | — |
| DEC-050 | f09-escopo | Misto, por item (cap. 1) | Não | — | — |
| DEC-051 | textos-ui | Provisória — aguarda ratificação do PO | Não | — | — |
| DEC-052 | referencia-visual | Decisão do usuário/colaborador | Não | — | — |
| DEC-053 | escopo-final-implantacao | Misto, por item (cap. 1) | Não | — | — |
