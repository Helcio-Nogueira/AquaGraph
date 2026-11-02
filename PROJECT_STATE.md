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
| **Marco atual** | M0 — Fundação e governança · passo 1/15 concluído |
| **Passo deste commit** | T00-02 — plano mestre versionado (`git log --grep T00-02`) |
| **Hash do passo anterior** | `02377f8` |
| **Próximo passo exato** | **M0 · passo 2/15 · T00-03** `docs(decisoes)`: registrar em `docs/decisoes.md` as DEC-019, DEC-020, DEC-021, DEC-022, DEC-023, DEC-024, DEC-025, DEC-026, DEC-027 e DEC-040, com o status **de cada item**. O texto-fonte está em `docs/plano/01-decisoes.md`, Blocos A, B e E. Junto: gravar nas DECs antigas as notas de §1.4 do cap. 1 (DEC-006 anotada como substituída) e acrescentar os dois status novos na §1 de `docs/decisoes.md`. Critério de pronto: linha T00-03 em `docs/plano/05-marcos.md` §5.4 |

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
| M0 | Fundação e governança | 🟡 em andamento | 1/15 | este (T00-02) | — |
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
| **Total** | | | **1/189** | | |

Legenda: ⚪ não iniciado · 🟡 em andamento · ✅ concluído e verificado · ⛔ bloqueado

### Tarefas do marco atual (M0)

Estados conforme a DEC-020: `Planejada`, `Pronta`, `Em execução`, `Bloqueada`, `Em revisão`, `Concluída`, `Verificada`, `Integrada`.

| Passo | ID | Descrição | Estado | Commit |
|---|---|---|---|---|
| — | T00-01 | `CLAUDE.md` + `PROJECT_STATE.md` (retomada entre sessões) | Concluída | `078a34e` |
| 1 | T00-02 | Plano mestre e capítulos em `docs/plano/` | Concluída | este — `git log --grep T00-02` |
| 2 | T00-03 | DECs de governança e fundação em `docs/decisoes.md` | Pronta | — |
| 3 | T00-04 | DECs de dados, domínio e replay; PNDs novas | Planejada | — |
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
| 2026-11-02 | 1 | Clone; branch `feature/mvp-aquagraph`; leitura integral do repositório (10 agentes); venv Python 3.12 e 22 testes verificados; decisões do usuário registradas; PostgreSQL 17.11 dev instalado; plano mestre elaborado (linha de base em 5 capítulos, revisão adversarial) e versionado | `078a34e`, `02377f8`, T00-02 |

---

## 8. Último relatório de entrega

Passo: M0 · 1/15 · tarefa T00-02 · commit: este (`git log --grep T00-02`) · passo anterior: `02377f8` · 2026-11-02
Tarefa(s): T00-02 · Papel exercido: 1 — Especificação e Produto (coordenação) · Branch: `feature/mvp-aquagraph`

1. **Tarefas concluídas:** T00-02 — plano mestre versionado: `PLANO_MESTRE.md` curto (modo de usar, resumo executivo e índice de marcos) e cinco capítulos em `docs/plano/`, com M0…M16 e a contagem de passos nesta §4.
2. **Arquivos alterados:** `PLANO_MESTRE.md` (novo), `docs/plano/01-decisoes.md` (novo), `docs/plano/02-arquitetura.md` (novo), `docs/plano/03-contrato-dados.md` (novo), `docs/plano/04-visual-telas.md` (novo), `docs/plano/05-marcos.md` (novo), `PROJECT_STATE.md` (modificado).
3. **Critérios verificados e evidências:**

   | Critério | Resultado observado | Evidência |
   |---|---|---|
   | "Plano versionado sem um arquivo único de ≈660 KB; `PLANO_MESTRE.md` curto que cita os capítulos" | `PLANO_MESTRE.md` com 16 KB; capítulos de 124 KB a 204 KB em `docs/plano/` | `wc -c PLANO_MESTRE.md docs/plano/*.md` |
   | "§4 com M0…M16 e contagem de passos" | 17 marcos, 189 passos no total | §4 deste arquivo; `docs/plano/05-marcos.md` §5.5.1 |

4. **Testes executados e resultado:**

   | Teste ou comando | Resultado | Saída relevante |
   |---|---|---|
   | `-B -m unittest discover -s tests -v` (a partir de `implement/`) | passou | `Ran 22 tests ... OK` |

   Verificações não executadas: nenhuma (o passo só altera documentação).
5. **Limitações e pendências:** adaptação de forma em relação à T00-02: o cap. 5 também foi para `docs/plano/05-marcos.md`, em vez de ficar no `PLANO_MESTRE.md`, para manter o mestre curto, como pede o próprio critério. Os experimentos de planejamento citados nos capítulos não são evidência versionada (ver §3).
6. **Mudanças de contrato ou decisões necessárias:** nenhuma mudança de contrato. As DEC-019..053 estão só no plano; o registro em `docs/decisoes.md` começa na T00-03.
   Impacto em migrações: nenhum.

---

## 9. Decisões provisórias e mapa de reversão

O texto integral está em `docs/plano/01-decisoes.md` e passa para `docs/decisoes.md` nas
tarefas T00-03, T00-04 e T00-05. Esta tabela é o **mapa de reversão** (DEC-019): sempre que
um passo implementar uma decisão, registre aqui o ID da tarefa, o commit e os arquivos.

| DEC | Chave | Status | Desvio da resolução recomendada? | Commits (tarefa → hash) | Arquivos e módulos que a implementam |
|---|---|---|---|---|---|
| DEC-019 | politica-provisorias | Decisão do usuário/colaborador | Não | — | — |
| DEC-020 | papeis-branch-push | Misto, por item (cap. 1) | Não | T00-01 → `078a34e` | `CLAUDE.md` |
| DEC-021 | registro-decisoes-canonico | Provisória — aguarda ratificação do PO | Não | — | — |
| DEC-022 | arquivo-estado | Misto, por item (cap. 1) | Não | T00-01 → `078a34e`; T00-02 → este | `PROJECT_STATE.md`, `CLAUDE.md`, `PLANO_MESTRE.md`, `docs/plano/` |
| DEC-023 | numeracao-ca-rf | Provisória — aguarda ratificação do PO | Não | — | — |
| DEC-024 | raiz-codigo | Provisória — aguarda ratificação do PO | Não | — | — |
| DEC-025 | venv-externo | Provisória — aguarda ratificação do PO | Não | — | (ambiente local; §3) |
| DEC-026 | postgres-local | Decisão do usuário/colaborador | Não | — (instância instalada fora do repositório; registrada em `02377f8`) | (ambiente local; §3) |
| DEC-027 | dependencias | Provisória — aguarda ratificação do PO | Não | — | — |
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
| DEC-040 | persistencia-postgres | Provisória — aguarda ratificação do PO | Não | — | — |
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
