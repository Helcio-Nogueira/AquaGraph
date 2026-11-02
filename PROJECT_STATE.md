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
| **Marco atual** | M0 — Fundação e governança · passo 5/15 concluído |
| **Passo deste commit** | T00-06 — renumeração de CA e RF da DEC-023: em `docs/validacao.md`, CA-019..CA-022 mantêm o sentido da §2 (título "CA-001 a CA-022"), a lista operacional da §5 vira CA-037..CA-054, a matriz cobre CA-001…CA-022 e CA-037…CA-054 e o vocabulário único de status entra na §1; em `docs/requirements.md`, os RF duplicados da §1 viram RF-016/RF-017 (§3.2), RF-014 → CA-037, RF-015 → CA-038 e status no vocabulário único; `docs/implantacao.md` §9 → "CA-037–054"; índice de `docs/specs/README.md` com os IDs novos (`git log --grep T00-06`) |
| **Hash do passo anterior** | `54d89ad` |
| **Próximo passo exato** | **M0 · passo 6/15 · T00-07** `docs(estado)`: sincronizar os registros de estado (linha T00-07 de `docs/plano/05-marcos.md` §5.4.1; defasagens listadas em §5.3.4 e §5.3.5). Arquivos: `docs/auditoria.md` — **nova seção datada de 2026-11-02, sem reescrever o histórico**, que registra o estado verificado (Net3 versionada e preparada em `reference-v1`; suíte com 22 testes, não 10; PostgreSQL 17.11 dev instalado; plano em `docs/plano/`; DECs provisórias DEC-019..DEC-053; renumeração da DEC-023 aplicada na T00-06); `docs/pendencias.md` — corrigir "pendente de versionamento" e "Net3 bloqueada" onde o `.inp` já está versionado e conferir a citação do cap. 1 §1.3 em `docs/pendencias.md:94` (seção removida na T00-05; destino indicado no cabeçalho do cap. 1); `docs/coordenacao-agentes.md` — backlog (§6, l. 132–154, inclusive "Estado da primeira rodada") apontando para o `PROJECT_STATE.md` como registro central e "Bloqueada" revisto conforme §5.3.4 (mocks → TMOCK no M3; F07 constrói com DEC-047; F10 → T10-08; implantação: só a VPS fica bloqueada). A DEC-023 também lista `docs/auditoria.md` e `docs/pendencias.md`: neles, as citações de CA-019 já usam o sentido da §2 (conferir com `git grep -n "CA-0"`). Antes de editar, levantar as frases defasadas com `git grep -n -e "pendente de versionamento" -e "10 testes" -e "Net3 bloqueada" -e "Bloqueada" -- docs/`. Critério de pronto: frases corrigidas; backlog da coordenação aponta para o `PROJECT_STATE.md`; histórico da auditoria preservado (`git diff` só com acréscimos nas seções antigas) |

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
| M0 | Fundação e governança | 🟡 em andamento | 5/15 | este (T00-06) | — |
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
| **Total** | | | **5/189** | | |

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
| 5 | T00-06 | Renumeração de CA/RF, matriz e índice de specs | Concluída | este — `git log --grep T00-06` |
| 6 | T00-07 | Auditoria, pendências e coordenação sincronizadas | Pronta | — |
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
| 2026-11-02 | 1 | Clone; branch `feature/mvp-aquagraph`; leitura integral do repositório (10 agentes); venv Python 3.12 e 22 testes verificados; decisões do usuário registradas; PostgreSQL 17.11 dev instalado; plano mestre elaborado (linha de base em 5 capítulos, revisão adversarial) e versionado; DECs de governança e fundação registradas; DECs de dados, domínio e replay registradas e PNDs atualizadas (PND-020/021/022 abertas); DECs de features, UI e escopo registradas e cap. 1 reduzido às tabelas; renumeração de CA e RF da DEC-023 aplicada (validação, requisitos, implantação §9 e índice de specs) | `078a34e`, `02377f8`, `760bd39`, `cf6a56d`, `1f7101a`, `54d89ad`, T00-06 |

---

## 8. Último relatório de entrega

Passo: M0 · 5/15 · tarefa T00-06 · commit: este (`git log --grep T00-06`) · passo anterior: `54d89ad` · 2026-11-02
Tarefa(s): T00-06 · Papel exercido: 1 — Especificação e Produto + 5 — Validação · Branch: `feature/mvp-aquagraph`

1. **Tarefas concluídas:** T00-06 — renumeração de CA e RF da DEC-023 aplicada. `docs/validacao.md`: CA-019..CA-022 mantêm o sentido da §2 (reprodução, isolamento da Tela 2, preparação Net3, coerência do mock), com o rastreio do item 4 (CA-019 → RF-016…, CA-020 → RF-017…); título da §2 = "CA-001 a CA-022"; lista operacional da §5 renumerada com deslocamento +18, na mesma ordem (título "CA-037 a CA-054"); matriz com 40 linhas (CA-001…CA-022 e CA-037…CA-054; tarefas e testes previstos copiados de `docs/plano/05-marcos.md` §5.7.2); bloco "Numeração e vocabulário de status (DEC-023)" na §1, com o vocabulário do item 6 copiado; CA-001 sem Alpha/Beta e "isolamento entre referência e cenários" (DEC-028, item 3). `docs/requirements.md`: seções na ordem do item 5 (1 RF, 2 RNF, 3 Requisitos adicionais RF-009..RF-017, 4 Escopo temporal); RF-012/RF-013 da §1 viraram RF-016/RF-017 (§3.2, com as colunas originais); RF-012/RF-013 da §3 mantidos; RF-014 → CA-037 e RF-015 → CA-038; status no vocabulário único ("Aceito" e "Especificado; …" → `Especificado`; RNF-012 → `Planejado — depende de autorização`; RF-012 revisto pelas evidências TNET3-02/03 → `Em implementação`, com nota). `docs/implantacao.md` §9: "CA-037–054". `docs/specs/README.md`: catálogo com os RF e CAs novos por feature (linhas de RF da matriz §5.7.2) e tabela das trilhas transversais (TNET3, TOP, TMOCK) sem spec própria.
2. **Arquivos alterados:** `docs/validacao.md` (modificado), `docs/requirements.md` (modificado), `docs/implantacao.md` (modificado, só §9), `docs/specs/README.md` (modificado), `docs/architecture/SDD.md` (modificado, l. 43), `docs/plano/05-marcos.md` (modificado, l. 503), `PROJECT_STATE.md` (modificado).
3. **Critérios verificados e evidências:**

   | Critério ("Pronto quando", `docs/plano/05-marcos.md` §5.4.1, e saída do M0) | Resultado observado | Evidência |
   |---|---|---|
   | Busca por CA-019, CA-020, CA-021 e CA-022 em `docs/` com um único significado por ID | Fora das tabelas de/para, todas as ocorrências usam o sentido da §2. O sentido antigo só aparece nas tabelas de/para da DEC-023 (`docs/decisoes.md` l. 396–462) e de `docs/plano/05-marcos.md` (§5.7.1, l. 932–935; inventário l. 185–186, "que passa a CA-037/CA-038"). Fora de `docs/`, as citações (`contracts/replay-temporal.md:96`, `implement/src/replay/README.md:23`, `implement/data/reference/net3/README.md:4`, `implement/reports/net3-preparacao-postgres.md:114`) já usavam o sentido da §2 | `git grep -n "CA-0NN"` para cada ID, com leitura do contexto de cada linha |
   | Busca pela faixa antiga de CAs canônicos vazia (saída do M0) | Nenhuma ocorrência no repositório | `git grep -n "CA-001 a CA-01[8]"` → saída 1, sem linhas; a busca pela cadeia literal também sai com 1 |
   | Matriz cobre CA-001…CA-022 e CA-037…CA-054 | 40 linhas, uma por CA, nessa ordem | `grep -o -E "^\| \*\*CA-0[0-9]{2}" docs/validacao.md` → CA-001…CA-022, CA-037…CA-054 |
   | Existem RF-016 e RF-017 | `docs/requirements.md` §3.2, l. 70–71; rastreados em `docs/validacao.md` (CA-019, CA-020, CA-043, CA-051, CA-052) | `git grep -n -E "RF-01[67]" -- docs` |
   | Título da §2 = "CA-001 a CA-022" | `docs/validacao.md:37` — `## 2. Critérios de Aceite Canônicos (CA-001 a CA-022)`; §5 em l. 274 — "(CA-037 a CA-054)" | `grep -n "^## \|^### " docs/validacao.md` |
   | CA-001 sem Alpha/Beta | Nenhuma ocorrência em `docs/validacao.md`; matriz: "Teste E2E do contexto único `net3`" | `grep -n -i "alpha\|beta" docs/validacao.md` → saída 1 |
   | Vocabulário único de status (DEC-023, item 6) | `docs/requirements.md`: 29 `Especificado`, 1 `Em implementação¹` (RF-012), 1 `Planejado — depende de autorização` (RNF-012); nenhum "Aceito", "não verificado", "implementação ausente" ou "Pendente de artefato" | `grep -o -E "\| (Especificado\|Em implementação¹\|Planejado — depende de autorização) \|$" docs/requirements.md \| sort \| uniq -c` |
   | `docs/implantacao.md` §9 com os IDs novos | l. 222 e 226: "CA-037–054" | `grep -n "CA-037–054" docs/implantacao.md` |
   | Índice de specs com os IDs novos | Todo CA de CA-001…CA-022 e CA-037…CA-054 aparece no catálogo ou na tabela de trilhas; F05 cita RF-017 e CA-020 | `sed -n 20,46p docs/specs/README.md` |

4. **Testes executados e resultado:**

   | Teste ou comando | Resultado | Saída relevante |
   |---|---|---|
   | `-B -m unittest discover -s tests -v` (a partir de `implement/`) | passou | `Ran 22 tests in 14.801s` / `OK` |

   Verificações não executadas: nenhuma (o passo só altera documentação).
5. **Limitações e pendências:**
   - **Fora da lista de arquivos da T00-06, com justificativa:** `docs/architecture/SDD.md:43` citava a faixa antiga de CAs e faria falhar o critério de saída do M0 (busca vazia), por isso passou a "CA-001 a CA-022 e … CA-037 a CA-054". Em `docs/plano/05-marcos.md:503`, o próprio critério de saída do M0 continha a cadeia buscada e nunca ficaria vazio; a busca foi reescrita com colchete (`CA-01[8]`), que encontra as mesmas ocorrências sem encontrar a si mesma. Nenhuma outra linha do plano mudou.
   - **Artefatos da DEC-023 fora desta linha:** `docs/specs/F05-comparacao-cenarios/spec.md` ainda não cita RF-017 (nenhuma citação conflitante; fica para a revisão da spec da F05, T05-08); `docs/auditoria.md` e `docs/pendencias.md` só citam CA-019 no sentido da §2 e não precisaram de renumeração (T00-07 confere).
   - **Defasagens de outras tarefas, não alteradas:** a spec da F02 (`docs/specs/F02-consulta-setor/spec.md:56`) ainda descreve o CA-001 como "troca de setor" (reescrita da F02 pela DEC-028, na T02-08, M5); `README.md:44` descreve `validacao.md` com uma faixa de CAs antiga (T00-08, M5); `docs/validacao.md` §4 ("Limites das evidências") continua defasado (T00-08) e a §5 segue com título de nível 3 e depois da §3, como antes.
   - RF-016 ficou `Especificado`, pela regra de conversão literal do item 6 da DEC-023, embora TNET3-03 esteja feita e TNET3-04 parcial; só o RF-012 foi revisto por evidência, como o item 6 manda.
   - A matriz é a **prevista**: os testes citados, salvo os marcados "(existente)", ainda não existem; nenhum teste foi rastreado a CA neste passo (a anotação `@rastreia` vem com a T00-12/T00-14).
6. **Mudanças de contrato ou decisões necessárias:** nenhuma mudança de contrato. DEC-023 aplicada e DEC-028 aplicada em `docs/validacao.md` (matriz do CA-001 e §1), ambas provisórias, aguardando ratificação do PO (PND-020).
   Impacto em migrações: nenhum.

---

## 9. Decisões provisórias e mapa de reversão

O texto integral de cada DEC está só em `docs/decisoes.md` §2 (copiado do cap. 1 nas
tarefas T00-03, T00-04 e T00-05); `docs/plano/01-decisoes.md` guarda só as tabelas §1.4–§1.12. Esta tabela é o **mapa de reversão** (DEC-019): sempre que
um passo implementar uma decisão, registre aqui o ID da tarefa, o commit e os arquivos.

| DEC | Chave | Status | Desvio da resolução recomendada? | Commits (tarefa → hash) | Arquivos e módulos que a implementam |
|---|---|---|---|---|---|
| DEC-019 | politica-provisorias | Decisão do usuário/colaborador (decisão 1) | Não | T00-03 → `cf6a56d`; T00-04 → `1f7101a` | `docs/decisoes.md` (§1: dois status novos; DEC-019); `docs/pendencias.md` (PND-020 aberta, com a lista à parte de desvios C-08, C-22 e C-07) |
| DEC-020 | papeis-branch-push | Misto, por item: itens 3 e 4, Decisão do usuário/colaborador (decisões 4 e 7); itens 1, 2 e 5–7, Provisória — aguarda ratificação do PO (PO nº 1), adotados pelas decisões 4 e 7 do usuário | Não | T00-01 → `078a34e`; T00-03 → `cf6a56d` | `CLAUDE.md`, `docs/decisoes.md` |
| DEC-021 | registro-decisoes-canonico | Provisória — aguarda ratificação do PO, adotada pela decisão 1 do usuário (DEC-019) | Não | T00-03 → `cf6a56d`; T00-05 → `54d89ad` | `docs/decisoes.md` (registro único; notas "Atualização (2026-11-02)" nas DECs antigas; série DEC-019..DEC-053 completa na T00-05) |
| DEC-022 | arquivo-estado | Misto, por item: cadência (item 2), Decisão do usuário/colaborador (decisão 7); itens 1–6, Provisória — aguarda ratificação do PO (PO nº 28), adotados pela decisão 7 do usuário | Não | T00-01 → `078a34e`; T00-02 → `760bd39`; T00-03 → `cf6a56d`; T00-04 → `1f7101a`; T00-05 → `54d89ad`; T00-06 → este | `PROJECT_STATE.md`, `CLAUDE.md`, `PLANO_MESTRE.md`, `docs/plano/`, `docs/decisoes.md`; `docs/pendencias.md` (PND-010/PND-016: artefatos versionados); `docs/plano/01-decisoes.md` reduzido às §1.4–§1.12 (texto das DECs só em `docs/decisoes.md`) e descrição do cap. 1 no `PLANO_MESTRE.md` (T00-05); `docs/plano/05-marcos.md` l. 503 (critério de saída do M0 reescrito para não encontrar a si mesmo, T00-06) |
| DEC-023 | numeracao-ca-rf | Provisória — aguarda ratificação do PO (PO nº 2), adotada pela decisão 1 do usuário (DEC-019) | Não | T00-03 → `cf6a56d` (registro); T00-06 → este (aplicação) | `docs/decisoes.md` (DEC-023); `docs/validacao.md` (§1: numeração e vocabulário único de status; §2 "CA-001 a CA-022", rastreio de CA-019/CA-020 a RF-016/RF-017; matriz com CA-001…CA-022 e CA-037…CA-054; §5 "CA-037 a CA-054"); `docs/requirements.md` (§3.1 e §3.2: RF-016/RF-017; RF-014 → CA-037, RF-015 → CA-038; status no vocabulário único; seções 1–4 na ordem do item 5); `docs/implantacao.md` §9 ("CA-037–054"); `docs/specs/README.md` (índice com os IDs novos e trilhas transversais); `docs/architecture/SDD.md` (l. 43, faixa de CAs); `docs/plano/05-marcos.md` (critério de saída do M0: busca que não encontra a si mesma) |
| DEC-024 | raiz-codigo | Provisória — aguarda ratificação do PO (PO nº 3), adotada pela decisão 1 do usuário (DEC-019) | Não | T00-03 → `cf6a56d` (registro) | `docs/decisoes.md` (DEC-024; nota na DEC-005) |
| DEC-025 | venv-externo | Misto, por item: caminho do venv nesta máquina, Decisão do usuário/colaborador (local); regra geral do item 1 e itens 2–5, Provisória — aguarda ratificação do PO (PO nº 19), adotados pela decisão 1 do usuário | Não | T00-03 → `cf6a56d` (registro) | (ambiente local; §3); `docs/decisoes.md` (DEC-025; nota na DEC-002) |
| DEC-026 | postgres-local | Misto, por item: item 1, Decisão do usuário/colaborador (decisão 2); itens 2–6, Provisória — aguarda ratificação do PO (PO nº 19), adotados pela decisão 2 do usuário | Não | instância instalada fora do repositório (registrada em `02377f8`); T00-03 → `cf6a56d` (registro) | (ambiente local; §3); `docs/decisoes.md` (DEC-026; nota na DEC-018) |
| DEC-027 | dependencias | Provisória — aguarda ratificação do PO (PO nº 20), adotada pela decisão 1 do usuário (DEC-019) | Não | T00-03 → `cf6a56d` (registro); T00-04 → `1f7101a` (PND-011) | `docs/decisoes.md` (DEC-027; notas nas DEC-002, DEC-005 e DEC-013); `docs/pendencias.md` (PND-011: dependência scikit-learn decidida provisoriamente) |
| DEC-028 | setor-unico | Provisória — aguarda ratificação do PO (PO nº 5), adotada pela decisão 1 do usuário (DEC-019) | Não | T00-04 → `1f7101a` (registro); T00-06 → este (CA-001 sem Alpha/Beta) | `docs/decisoes.md` (DEC-028); `docs/validacao.md` (matriz do CA-001: "Teste E2E do contexto único `net3`"; §1: "isolamento entre referência e cenários"; CA-001 item 3 sem Alpha/Beta) |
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
| DEC-053 | escopo-final-implantacao | Provisória — aguarda ratificação do PO (PO nº 25) em todos os itens (1–4), adotados pelas decisões 4 e 6 do usuário; o item 4 restringe e vale de qualquer forma (AGENTS.md §2.12) | Não | T00-04 → `1f7101a` (PNDs); T00-05 → `54d89ad` (registro) | `docs/decisoes.md` (DEC-053); `docs/pendencias.md` (PND-012/013/014: artefatos preparados sem execução) |
