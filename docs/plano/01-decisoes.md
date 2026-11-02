# Capítulo 1 — Registro de decisões provisórias (DEC-019 a DEC-053)

> Versionado em `docs/plano/01-decisoes.md` pela T00-02 (o `PLANO_MESTRE.md` traz só resumo, marcos e links — DEC-022). Redigido em 2026-11-02 sobre a branch `feature/mvp-aquagraph` (HEAD `0e6d380`), sem alterar o repositório.
> Destino normativo: `docs/decisoes.md` §2. A última decisão existente é a **DEC-018**, então esta série começa na **DEC-019**. Depois da cópia (T00-03..05), `docs/plano/01-decisoes.md` mantém só as §1.4–§1.12, sem duplicar o texto das DECs.
> **Consolidação (2026-11-02).** Capítulo conciliado com os caps. 2–5: entidades, campos, IDs da Net3 e fixtures seguem o cap. 3; módulos, caminhos e nomes de teste, o cap. 2; tarefas e marcos, o cap. 5; textos e telas, o cap. 4. A DEC-027 segue `docs/implantacao.md` §3 (documento de planejamento, não DEC) e a resolução recomendada do C-27; da DEC-013 (Aceita) vem só o APScheduler 3.x. Três DECs se afastam, na forma, da resolução recomendada (C-07, C-08, C-22): os desvios estão declarados nelas e listados na PND-020. As reconciliações estão na §1.12; a revisão final, no fim da §1.12.

## 1.1 Finalidade e uso

- Na redação, o plano citava decisões por chave (`{{DEC:chave}}`); na consolidação, todas as citações dos caps. 2–5 foram trocadas pelo número da tabela da §1.8. Este capítulo fixa o conteúdo de cada decisão. São **35 chaves → 35 decisões, DEC-019 a DEC-053**. Nenhum número é reutilizado.
- A série cobre as **28 decisões reservadas ao PO** do cruzamento (`cruzamento.md` §5) e os conflitos **C-01 a C-45** que exigem escolha. As §1.10 e §1.11 provam a cobertura.
- **Entrada no repositório.** A primeira tarefa documental do plano faz três coisas: copia DEC-019..DEC-053 para `docs/decisoes.md` §2 no mesmo formato, acrescenta os dois status novos à §1 e grava as notas de atualização das DECs antigas (§1.4). Commit: `docs(decisoes): DEC-019 a DEC-053 — decisões provisórias`.
- **Precedência** (cruzamento §1 + DEC-019), da maior para a menor: DEC "Aceita", DEC desta série, `contracts/*.md`, spec/plan mais recente, demais documentos. Quando uma DEC desta série toca uma DEC aceita, ela diz exatamente qual parte muda e gera uma nota de atualização (§1.4). Nada muda em silêncio (AGENTS.md §2.4 e §3.7).

| Status | Significado |
|---|---|
| **Provisória — aguarda ratificação do PO** | Assunto reservado ao PO, ou formalização técnica, adotado pela DEC-019 conforme a resolução recomendada pelo verificador cruzado. Inclui **todo item que toque uma das 28 decisões do PO**, mesmo quando a escolha veio do usuário; nesse caso o status cita a origem ("adotada pela decisão N do usuário"). Vale até o PO marcar "Aceita" ou "Rejeitada". |
| **Decisão do usuário/colaborador** | Reservado ao que é **só local** a esta execução, decidido pelo colaborador em 2026-11-02 (decisões 1–7): a política de provisórias (DEC-019), o caminho do venv nesta máquina, a instalação e o uso do PostgreSQL e do Ollama nesta máquina e a cadência de commits e de push. |

Quando uma DEC mistura os dois status, cada item indica o seu. A tabela §9 do `PROJECT_STATE.md` (cap. 5 §5.11.1) repete o status de cada item. Campos comuns a todas as entradas:
- **Data:** 2026-11-02.
- **Responsável:** proposta do executor (agente de implementação no Papel 1), por autorização do colaborador.
- **Ratificação:** Helcio Nogueira (PO).

**Verificações feitas para este capítulo (2026-11-02).** Experimentos descartáveis ficaram em `scratchpad/plan/experimentos/decisoes/`.

| Verificação | Comando ou fonte | Resultado observado |
|---|---|---|
| Versões no PyPI | `C:\Users\lucas\.venvs\aquagraph\Scripts\python.exe -m pip index versions <pacote>` | streamlit **1.66.1** (última; instalada), six **1.17.0**, python-dateutil **4.0.0**, psycopg / psycopg-binary **3.3.6**, scikit-learn **1.9.1**, APScheduler **3.11.3**, Alembic **1.20.1**, SQLAlchemy **2.1.6**, altair **6.3.0**, pydeck **0.9.3**, joblib **1.6.0**, threadpoolctl **3.7.0** |
| Resolução sem instalar | `pip install --dry-run --quiet --ignore-installed --only-binary=:all: -c constraints-stack.txt "<pacote>==<versão>" --report …` (restrições: os 6 pins da stack + six + python-dateutil 4.0.0 + streamlit 1.66.1) | Todos resolvem sem mexer nos pins. Há wheel `cp312-win_amd64` para psycopg-binary 3.3.6, scikit-learn 1.9.1 e SQLAlchemy 2.1.6. Os transitivos novos estão listados na DEC-027. |
| Dependências declaradas | `importlib.metadata.requires("streamlit")` | `altair>=5,<7` e `pydeck>=0.8.0b4,<1` são obrigatórias; `pandas<4,>=1.5.3`. O wntr 1.5.0 não declara `six`. O pandas 3.1.0 exige `python-dateutil>=2.9.0`. |
| Hash do manifesto (C-17) | `git show HEAD:<manifest.json> \| sha256sum` × `sha256sum <arquivo>` | `reference-v1/manifest.json`: blob `331762ce…` × cópia de trabalho `3e1df4b8…` (`i/lf w/crlf`). O mesmo ocorre em `reference/net3/validation/manifest.json`. **Confirmado.** |
| PostgreSQL local | `%LOCALAPPDATA%\AquaGraph\PostgreSQL-17.11-5\runtime.json` (lido sem segredos) + `netstat -an` | PostgreSQL 17.11 (build 17.11-5), instalado em 2026-11-02T16:04:16Z. Escuta só no loopback, `127.0.0.1:55432` **LISTENING**. `smoke_test: passed`; sem serviço Windows. O SHA-256 do ZIP é igual ao da DEC-018. |
| `sys.path` do Streamlit | Leitura de `streamlit/web/bootstrap.py` (`_fix_sys_path`) | O Streamlit insere apenas a pasta do script. A raiz `implement/` entra no caminho por `python -m` executado com cwd = `implement/`. |
| WNTR 1.5.0 em cenários | Experimento paralelo do plano `exp01_wntr_api` (lido) | Funcionam: demanda ×1,5, emissor 0,001, tubulação 105 fechada, velocidade da bomba 10 = 0,8 e bomba 335 desligada com seus controles removidos. Cada EPS de 168 h leva ≈0,12–0,15 s. O `deepcopy` isola o modelo original. |
| psycopg × PostgreSQL 17.11 | Experimento paralelo do plano `exp05_postgres_rollback` (lido; venv isolado; tudo em ROLLBACK) | Conexão SCRAM via PGPASSFILE em 63 ms. A view de liberações expõe 0 linhas futuras. Tick com `FOR UPDATE` e controle otimista; tick repetido insere 0 linhas. O papel de app sem acesso à tabela completa recebe `InsufficientPrivilege`. |

## 1.2 Formato de cada entrada

Cada DEC traz: **Chave(s)**, **Status**, **Contexto** (C-xx, PND-xxx, nº da decisão do PO no cruzamento §5, documentos), **Decisão** (concreta e com parâmetros), **Alternativas consideradas**, **Consequências**, **Artefatos afetados** (arquivos e tarefas) e **Como reverter**.

Caminhos `src/…` e `tests/…` são relativos a `implement/` (DEC-024). Os parâmetros numéricos provisórios ficam em `implement/config/regras-v1.toml` (DEC-019; conteúdo inicial na §1.5).

---

## 1.3 Decisões

### Bloco A — Governança e processo

#### DEC-019 — Política de decisões provisórias

- **Chave:** `politica-provisorias`
- **Status:** Decisão do usuário/colaborador (decisão 1 de 2026-11-02).
- **Contexto:**
  - 28 decisões reservadas ao PO bloqueiam o código (cruzamento §5–§6).
  - AGENTS.md §1.3 manda registrar o bloqueio e seguir com tarefas independentes.
  - `docs/coordenacao-agentes.md` §10 proíbe resolver pendências "por inferência silenciosa".
  - O PO não participa desta execução (C-30).
- **Decisão:**
  1. Toda decisão reservada ao PO de que o plano precise é adotada como **provisória**, seguindo a resolução recomendada pelo verificador cruzado (`cruzamento.md` §3). Cada uma vira uma DEC própria em `docs/decisoes.md`, com status "Provisória — aguarda ratificação do PO". Um registro explícito, rastreável e reversível não é inferência silenciosa.
     - **Desvio da resolução recomendada.** Quando uma DEC desta série se afasta dela, mesmo só na forma, a DEC traz o item "Desvio da resolução recomendada (C-xx)", com justificativa e custo de reversão. O desvio entra na lista à parte da PND-020 (§1.6), para decisão do PO e ciência do usuário. Hoje há três: C-07 (DEC-030), C-08 (DEC-031) e C-22 (DEC-045).
  2. A §1 de `docs/decisoes.md` passa a ter mais dois status: "Provisória — aguarda ratificação do PO" e "Decisão do usuário/colaborador".
  3. **Reversibilidade obrigatória:**
     - (a) Parâmetros numéricos provisórios ficam só em `implement/config/regras-v1.toml`. O arquivo é lido por `src/config.py` (`carregar_regras`) com `tomllib` (biblioteca padrão); cada versão é um arquivo novo `regras-vN.toml`, com `versao_regras` igual ao nome, e cada parâmetro é comentado com a sua DEC.
     - (b) Textos de UI ficam só em `src/ui/components/textos.py` (DEC-051).
     - (c) As mudanças de contrato são marcadas como "v2 provisória", com uma tabela mudança → DEC (DEC-032).
     - (d) **Mapa de reversão.** Todo commit cita na mensagem as DECs que implementa (campo "Contrato/decisões", cap. 5 §5.11.3), e o §9 do `PROJECT_STATE.md` mantém, por DEC, os commits e os arquivos que a implementam. Um commit pode implementar mais de uma DEC: os passos de contrato agrupam mudanças por entidade (DEC-032). Reverter uma DEC rejeitada é, portanto, um **commit de correção** guiado por esse mapa; `git revert` só se usa em commit sem dependentes (CT-01).
     - (e) Toda DEC traz a seção "Como reverter".
  4. **Fora da política** (exigem autorização específica):
     - deploy em VPS, domínio, provedor e backups externos (PND-012/013/014);
     - instalação do Ollama/Nemotron (nova confirmação do usuário — DEC-050);
     - dados reais (Etapa C, PND-004);
     - merge ou push na `main`;
     - sobrescrita de evidência do PO.

     A **PND-011 continua aberta quanto à elegibilidade da base real**: a F07 roda sobre base sintética rotulada (DEC-047), o que não a resolve. Só a parte "dependência scikit-learn" fica decidida, e provisoriamente (DEC-027/DEC-047).
  5. **Ratificação.** O PO muda o status para "Aceita" ou "Rejeitada". Se rejeitar, o executor segue o "Como reverter" e registra uma DEC substituta. O `PROJECT_STATE.md` mantém a tabela "Decisões aguardando ratificação" (DEC, chave, impacto se rejeitada).
  6. Critério verificado sob decisão provisória é relatado como **"Verificado sob DEC provisória"**; quando a evidência vem da Net3 simulada ou de dados sintéticos, também como **"Verificado em demonstração"** (vocabulário da DEC-023).
- **Alternativas consideradas:**
  - Aguardar o PO: bloqueia todo o MVP.
  - Decidir sem registrar: viola AGENTS.md §2.4 e a coordenação §10.
  - Escolher sempre a opção mais conservadora: às vezes é impossível de implementar (ex.: exigir WGS84 de uma Net3 sem CRS).
- **Consequências:** o plano avança. O risco de retrabalho fica limitado aos itens rejeitados, e reunir todos os parâmetros num só lugar facilita a auditoria.
- **Artefatos afetados:**
  - `docs/decisoes.md` §1 e §2;
  - `docs/pendencias.md` (PND-020, §1.6);
  - `PROJECT_STATE.md`;
  - novos (tarefa T00-17): `implement/config/regras-v1.toml`, `src/config.py` e o teste `tests/test_config.py`, que garante que todo parâmetro lido existe e tem o tipo esperado.
- **Como reverter:** suspender as DECs provisórias não ratificadas e voltar ao modo "bloqueio registrado" (AGENTS.md §1.3) nos itens afetados.

#### DEC-020 — Papel do executor, branch, commits e push

- **Chave:** `papeis-branch-push`
- **Status:**
  - Itens 3 e 4 (cadência de commits e de push): Decisão do usuário/colaborador (decisões 4 e 7).
  - Itens 1, 2 e 5–7 (papel do executor, branch de integração, suspensão do padrão de branch por tarefa, estados, IDs e propriedade): Provisória — aguarda ratificação do PO (decisão do PO nº 1), adotados pelas decisões 4 e 7 do usuário.
- **Contexto:** C-30.
  - `docs/coordenacao-agentes.md` §11 prevê uma branch por feature, `feature/<id>-<descricao-curta>`.
  - Os estados `Planejada … Integrada` da coordenação (`:200-201`) não incluem o "Concluída" usado na §6.
  - Os IDs `TASK-012`/`US-003`/`REQ-001` de `AGENTS.md:70` e `agents/README.md:67-68` são ilustrativos.
  - A tabela de propriedade de `agents/README.md` deixa sem dono: `src/services/**`, `src/persistence/**`, `src/replay/**`, `implement/tools/**`, `implement/data/**`, `requirements.txt`, AGENTS.md, README.md e vários documentos.
  - Os documentos só tratam de Copilot e Codex.
- **Decisão:**
  1. **Executor único.** Um agente de implementação, operado pelo colaborador, acumula os Papéis 1–5 de `agents/README.md`. Em cada relatório de entrega (formato do AGENTS.md §4) ele declara o papel exercido.
     - **Pode:** especificar (como provisório), implementar, testar, commitar e publicar a branch de integração.
     - **Não pode:** fazer merge ou push na `main`, fazer deploy, instalar o Ollama sem nova confirmação, alterar dados reais, apagar trabalho existente ou sobrescrever evidência do PO.
  2. **Branch única:** `feature/mvp-aquagraph`, criada a partir da `main` em `0e6d380`. Não há branch por tarefa nesta execução: o padrão da coordenação §11 fica suspenso. A integração na `main` só acontece por PR revisado pelo PO.
  3. **Commits atômicos.** Uma tarefa vira um commit, com código, testes, documentação e `PROJECT_STATE.md` juntos.
     - Mensagem: `<tipo>(<escopo>): <ID-da-tarefa> <resumo em pt-BR>`, com tipos `feat`, `fix`, `docs`, `test`, `refactor`, `chore`, `build`, `data` ou `style`. Exemplo: `feat(F05): T05-02 adaptador WNTR executa cenários`.
     - Pré-condição: suíte `unittest` verde (comando na DEC-024).
     - Rodapé de coautoria conforme a instrução vigente do ambiente.
  4. **Push:** `git push origin feature/mvp-aquagraph`, só ao fim de um marco verificado (suíte verde, CAs do marco com evidência e `PROJECT_STATE.md` atualizado). Nunca `--force`; nunca na `main`.
  5. **Estados de tarefa:**
     - `Planejada`, `Pronta`, `Em execução`, `Bloqueada`, `Em revisão`;
     - `Concluída`: commit feito com os testes da tarefa verdes;
     - `Verificada`: CAs com evidência registrada;
     - `Integrada`: publicada no remoto ao fim do marco.
  6. **IDs canônicos** são os já em uso: RF-, RNF-, CA-, DEC-, PND-, Txx-yy, TNET3-xx, TOP-xx. Os exemplos `TASK-012`/`US-003`/`REQ-001` são apenas ilustrativos. Tarefas novas recebem ID no backlog do `PLANO_MESTRE.md`.
  7. **Propriedade.** Esta tabela completa `agents/README.md` §"Resumo de Propriedade"; os caminhos `src/**` de lá passam a ser lidos como `implement/src/**`.

| Caminho (novo ou sem dono) | Papel responsável |
|---|---|
| `AGENTS.md`, `README.md`, `CLAUDE.md`, `PLANO_MESTRE.md`, `docs/plano/**`, `PROJECT_STATE.md`, `.github/**`, `docs/arquitetura.md`, `docs/architecture/**`, `docs/requirements.md`, `docs/coordenacao-agentes.md`, `docs/development.md`, `docs/design/**` | 1 — Especificação e Produto |
| `implement/src/persistence/**`, `implement/src/replay/**`, `implement/src/config.py`, `implement/src/bootstrap.py`, `implement/src/observabilidade.py`, `implement/migrations/**`, `implement/alembic.ini`, `implement/config/**`, `implement/data/**`, `implement/tools/**` (inclui `tools/mockgen/`), `docs/dados.md`, `docs/implantacao.md`, `deploy/**`, `implement/requirements*.txt` (aprovação do Papel 1) | 2 — Dados e Integração |
| `implement/.streamlit/**` | 3 — Interface |
| `implement/src/tasks/**`; módulos analíticos de `implement/src/services/**` (`simulation_service.py`, `sensor_evaluation.py`, `priority_service.py`) | 4 — Simulação e Análise |
| Módulos de consulta, integração e campo de `implement/src/services/**` (`network_query.py`, `alert_service.py`, `integration_service.py`, `field_result_service.py`) | 2 — Dados e Integração |
| `implement/reports/**`, `docs/auditoria.md` | 5 — Validação |

- **Alternativas consideradas:**
  - Branch por tarefa: overhead sem revisor paralelo; o usuário preferiu branch única.
  - Push a cada commit: publica estados intermediários.
  - Push só no final: risco de perder trabalho.
- **Consequências:** histórico linear e revisável, com um único PR para a `main`, revisado pelo PO. Exercer um papel por vez reduz edições concorrentes (AGENTS.md §2.6).
- **Artefatos afetados:**
  - `CLAUDE.md` (já reflete os itens 2–4);
  - `docs/coordenacao-agentes.md` §6, §8 e §11 (nota "suspenso nesta execução — DEC-020");
  - `agents/README.md` (propriedade e IDs);
  - `AGENTS.md` §4 (nota sobre IDs);
  - `PROJECT_STATE.md`.
- **Como reverter:** criar branches por marco ou feature a partir de `feature/mvp-aquagraph`. O vocabulário antigo de estados é subconjunto do novo.

#### DEC-021 — Registro canônico de decisões

- **Chave:** `registro-decisoes-canonico`
- **Status:** Provisória — aguarda ratificação do PO. C-28 não pede decisão de produto; a ratificação aqui é só formal.
- **Contexto:** C-28.
  - `docs/architecture/decisions/README.md` diz "None yet", usa estados em inglês e traz um template de ADR.
  - `docs/development.md:7` manda "Record consequential decisions in an ADR".
  - Isso contradiz o `docs/decisoes.md` (DEC-001..018), exigido pelo AGENTS.md §5 e chamado de "ADRs" em `docs/architecture/SDD.md:119`.
  - `docs/testing.md` e `docs/development.md` são modelos genéricos em inglês ("Draft", "TBD").
- **Decisão:**
  1. **Registro único.** `docs/decisoes.md` é o único registro de decisões, numerado `DEC-NNN` em sequência e sem reutilização. Uma DEC substituída mantém o texto e recebe a nota "Substituída por DEC-NNN" ou "Atualização (DEC-NNN)".
  2. **Pasta de ADRs aposentada.** `docs/architecture/decisions/` deixa de ser usada. O README da pasta recebe o aviso "Não usado — registro canônico em `docs/decisoes.md` (DEC-021)". `0000-template.md` permanece; nada é apagado.
  3. **Documentos de processo reescritos.** `docs/development.md` e `docs/testing.md` passam a descrever, em pt-BR, o processo real:
     - venv e comandos (DEC-025);
     - `unittest` (DEC-027);
     - rastreio CA → teste pelo decorador `@rastreia("CA-…", "<tarefa>")` de `tests/apoio.py`, lido por `tools/matriz_ca.py` (cap. 2 §2.8.3);
     - teste de conformidade contrato ↔ `models.py` (DEC-032);
     - testes de PostgreSQL pulados com motivo explícito quando o servidor estiver parado (DEC-026).
  4. **Formato.** Novas DECs seguem a §1.2 deste capítulo.
- **Alternativas consideradas:**
  - Migrar para ADRs `0001-…`: duplicaria 18 DECs e quebraria o vínculo com o AGENTS.md.
  - Manter os dois registros: deixa ambígua a fonte de verdade.
- **Consequências:** o PO ratifica tudo num único lugar.
- **Artefatos afetados:** `docs/decisoes.md`, `docs/architecture/decisions/README.md`, `docs/development.md`, `docs/testing.md`.
- **Como reverter:** reativar a pasta de ADRs com um `0001` que aponte para `docs/decisoes.md`.

#### DEC-022 — Arquivo de estado, plano mestre e sincronização documental

- **Chave:** `arquivo-estado`
- **Status:**
  - Cadência (atualizar o `PROJECT_STATE.md` no commit de cada passo, item 2): Decisão do usuário/colaborador (decisão 7).
  - Itens 1–6 quanto ao local, ao conteúdo e ao dono dos arquivos de plano e de estado e à sincronização documental: Provisória — aguarda ratificação do PO (decisão do PO nº 28), adotados pela decisão 7 do usuário.
- **Contexto:**
  - C-04: README, implantação, validação, coordenação, roadmap, auditoria e pendências declaram estados desatualizados.
  - Não existe arquivo de estado do projeto.
  - C-30.
  - O verificador sugeriu `docs/estado-projeto.md`; a convenção-âncora fixa a raiz do repositório.
- **Decisão:**
  1. **`PLANO_MESTRE.md`** (raiz) é o ponto de entrada versionado do plano e fica curto: resumo executivo, marcos e tarefas (cap. 5) e links. Arquitetura, contrato e UI ficam em `docs/plano/02-arquitetura.md`, `docs/plano/03-contrato-dados.md` e `docs/plano/04-visual-telas.md`, citados por seção. O texto das DECs fica **só** em `docs/decisoes.md`; `docs/plano/01-decisoes.md` guarda as tabelas §1.4–§1.12. Mudanças de plano entram por commit `docs(plano): …`.
  2. **`PROJECT_STATE.md`** (raiz) é o estado vivo, atualizado no mesmo commit de cada passo. Seções fixas (numeração e modelos no cap. 5, §5.11):
     - Marco atual.
     - Passo corrente pelo ID da tarefa (o commit se localiza com `git log --grep <ID>`) e hash do passo **anterior**, já conhecido; um commit não registra o próprio hash.
     - Próximo passo exato (ID, arquivos, arquivo e seção do plano, comando de verificação).
     - Bloqueios.
     - Decisões aguardando ratificação.
     - Última verificação: comando, data e resultado literal (ex.: `Ran 22 tests … OK`).
     - Ambiente: venv e PostgreSQL ligado/desligado.
     - Histórico dos últimos 10 passos.
  3. **`CLAUDE.md`** (raiz) só aponta para `PROJECT_STATE.md`, `PLANO_MESTRE.md` e `AGENTS.md` e repete as regras desta execução. Ele já existe e é coerente com esta DEC.
  4. **Dono.** O executor, no Papel 1, mantém os dois arquivos; o PO lê e ratifica.
  5. **Sincronização documental ampla**, autorizada provisoriamente e feita em tarefas documentais atômicas:
     - Fonte de verdade: o git, `docs/auditoria.md` §6 e estas DECs.
     - Documentos: `README.md`, `docs/coordenacao-agentes.md`, `docs/roadmap.md`, `docs/validacao.md`, `docs/implantacao.md`, `docs/auditoria.md`, `docs/pendencias.md`, `docs/specs/README.md`, `docs/arquitetura.md`, `docs/architecture/SDD.md`, `docs/produto.md`, `docs/dados.md`.
     - `AGENTS.md`: só correções. O segundo "## 4." passa a "## 4-A. Stack Verificada", **sem renumerar** §5 e §6, que o plano e a orquestração citam; caminhos; na stack, uma subtabela "Planejadas (DEC-027, provisória)", da qual cada pacote só passa para "Verificada" no commit que o instala e testa.
     - Regra: corrigir o estado declarado sem apagar o histórico, acrescentando "Atualizado em AAAA-MM-DD — ver DEC-0NN".
  6. **Um único estado.** A §6 de `docs/coordenacao-agentes.md` deixa de manter estado próprio e passa a apontar para `PROJECT_STATE.md`.
- **Alternativas consideradas:**
  - `docs/estado-projeto.md`: fica fora da raiz, que é o que o `CLAUDE.md` lê primeiro.
  - Estado dentro de `coordenacao-agentes.md`: mistura guia de processo com estado.
- **Consequências:** qualquer sessão retoma o trabalho pelo `PROJECT_STATE.md`. C-04, C-29, C-31, C-32 e C-39 viram tarefas documentais, sem decisão de produto.
- **Artefatos afetados:** `PLANO_MESTRE.md`, `docs/plano/**`, `PROJECT_STATE.md`, `CLAUDE.md` e os documentos do item 5.
- **Como reverter:** mover o `PROJECT_STATE.md` para `docs/` e ajustar o `CLAUDE.md`; para um plano num arquivo só, concatenar `docs/plano/*.md` no `PLANO_MESTRE.md`.

#### DEC-023 — Numeração canônica de CA e RF e vocabulário de status

- **Chave:** `numeracao-ca-rf`
- **Status:** Provisória — aguarda ratificação do PO (decisão do PO nº 2).
- **Contexto:** C-01 (bloqueante), C-02, C-31.
  - `docs/validacao.md` usa duas vezes os IDs CA-019..CA-022:
    - §2, de 2026-11-01: replay, isolamento da Tela 2, preparação Net3 e coerência do mock;
    - §5 + matriz, de 2026-10-30: lista operacional da implantação, CA-019..CA-036.
  - `docs/requirements.md` tem RF-012/RF-013 em dobro (§1, de 11-01, × §3, de 10-30).
  - O sentido da §2 já é usado por `contracts/replay-temporal.md:95`, `implement/src/replay/README.md`, `docs/auditoria.md`, `docs/pendencias.md` e pelo README da Net3.
- **Decisão:**
  1. CA-019..CA-022 **mantêm o sentido da §2** de `docs/validacao.md`.
  2. A lista operacional da §5 é renumerada **com deslocamento +18, mantendo a ordem**. O título da §2 passa a "CA-001 a CA-022" e o da §5, "CA-037 a CA-054".

| Antigo (§5) | Novo | Resumo |
|---|---|---|
| CA-019 | **CA-037** | Registrar tarefa, reivindicar atomicamente e não duplicar efeitos |
| CA-020 | **CA-038** | Notebook desligado: núcleo segue disponível |
| CA-021 | **CA-039** | Rotinas agendadas rodam sem navegador e sem multiplicação |
| CA-022 | **CA-040** | Reimportar lote não duplica |
| CA-023 | **CA-041** | Reinício preserva dados e reconcilia tarefas |
| CA-024 | **CA-042** | Falha de dados ≠ ausência de anomalia |
| CA-025 | **CA-043** | Simulação demorada não bloqueia; status, limite e tentativas |
| CA-026 | **CA-044** | Formulário de simulação funciona sem o SLM |
| CA-027 | **CA-045** | Desconectar o notebook não cancela tarefa aceita |
| CA-028 | **CA-046** | Assistente indisponível é informado sem bloquear |
| CA-029 | **CA-047** | Endpoint Ollama privado, com autenticação, timeout e concorrência |
| CA-030 | **CA-048** | PostgreSQL não exposto |
| CA-031 | **CA-049** | Resultados registram dados, janela, rede, modelo e versões |
| CA-032 | **CA-050** | Backup restaurado inclui banco e artefatos |
| CA-033 | **CA-051** | Fonte simulada no servidor sinaliza esgotamento |
| CA-034 | **CA-052** | Repetição de cenário preserva a identificação da reprodução |
| CA-035 | **CA-053** | Consumo de recursos medido |
| CA-036 | **CA-054** | VPS, domínio, início, retenção e RPO/RTO registrados |

  3. **RF.** Os RF de 11-01 da §1 de requirements.md recebem números novos; os da §3 permanecem.

| Antes | Depois | Sentido e CA |
|---|---|---|
| RF-012 (§1) | **RF-016** | Reproduzir estados hidráulicos preparados → CA-019 |
| RF-013 (§1) | **RF-017** | Executar cenários isolados na Tela 2 → CA-020 |
| RF-012 (§3) | RF-012 (mantido) | Experimentos Net3 reproduzíveis → CA-017, CA-021 |
| RF-013 (§3) | RF-013 (mantido) | Ferramentas autorizadas do assistente → CA-018 |
| RF-014 → CA-019 operacional | RF-014 → **CA-037** | Tarefas persistentes |
| RF-015 → CA-020 operacional | RF-015 → **CA-038** | Núcleo sem notebook |

  4. **Rastreio dos CAs da §2:**
     - CA-019 → RF-016, RNF-013, RNF-014, DEC-015, DEC-017 (spec F11, DEC-041);
     - CA-020 → RF-017, RNF-008, DEC-015 (F05);
     - CA-021 → RF-012, RNF-007, RNF-013;
     - CA-022 → RF-001, RF-007, RNF-003, RNF-013.

     A matriz ganha as linhas de CA-021, CA-022 e CA-037..CA-054. TOP-01 passa a CA-037 e TOP-02, a CA-038.
  5. **Seções de `docs/requirements.md`:** 1 RF, 2 RNF, 3 Requisitos adicionais (RF-009..RF-017), 4 Escopo temporal.
  6. **Vocabulário único de status** (requisitos e CAs):
     - `Especificado`;
     - `Em implementação`;
     - `Implementado — não verificado`;
     - `Verificado` (evidência registrada);
     - `Verificado sob DEC provisória`;
     - `Verificado em demonstração (Net3 simulada + dados sintéticos) — não é validação operacional`: **obrigatório** para todo CA cuja evidência venha da Net3 simulada ou dos mocks, o que, no MVP, é quase todo CA de produto (AGENTS.md §2.10; `docs/validacao.md` §4). Combina com o anterior quando houver DEC provisória;
     - `Planejado — depende de autorização` (ex.: VPS);
     - `Bloqueado — <motivo>`.

     Nenhum documento usa "validado" ou "validação" para resultado de demonstração sem essa ressalva (checagem na T00-15 e na T00-16).

     Os valores atuais "Aceito", "Especificado; não implementado/não verificado/implementação ausente" passam a `Especificado`. O status de "Pendente de artefato Net3" (RF-012) será revisto pela tarefa documental com base nas evidências TNET3-02/03.
  7. Nenhum teste é rastreado a CA-019..CA-022 antes do commit da renumeração.
- **Alternativas consideradas:**
  - Renumerar a §2: quebraria referências já em código e evidências.
  - Sufixos (CA-019a/b): frágil e difícil de ler.
- **Consequências:** `docs/implantacao.md` §9 passa de "CA-019–036" para "CA-037–054", e a F05 passa a citar RF-017.
- **Artefatos afetados:** `docs/validacao.md`, `docs/requirements.md`, `docs/implantacao.md`, `docs/specs/README.md`, `docs/specs/F05-comparacao-cenarios/spec.md`, `docs/auditoria.md`, `docs/pendencias.md`.
- **Como reverter:** as tabelas de/para acima permitem renumerar de volta de forma mecânica.

#### DEC-024 — `implement/` como raiz Python

- **Chave:** `raiz-codigo`
- **Status:** Provisória — aguarda ratificação do PO (decisão do PO nº 3).
- **Contexto:**
  - C-03: o código real está em `implement/src` e `implement/tests`, mas AGENTS.md:100, DEC-005, `agents/README.md`, `docs/specs/README.md:40` e todos os tasks.md citam `src/` e `tests/` na raiz.
  - Os imports usam `from src…` com cwd = `implement/` (`data_store.py:10`, testes).
  - Problema P7 do ambiente: os testes só rodam a partir de `implement/`.
- **Decisão:**
  1. **`implement/` é a raiz Python.** Caminhos `src/…` e `tests/…` das specs, planos, tasks e de `agents/README.md` são relativos a ela. Para não reescrever cada linha, os tasks.md ganham uma nota no topo: "caminhos relativos a `implement/` (DEC-024)".
  2. **Estrutura:**
     - imports `from src.<pacote> import …`;
     - testes em `implement/tests/test_*.py`, com `unittest` e sem `__init__.py` (pacotes de namespace, como hoje);
     - ferramentas em `implement/tools/`;
     - UI: entrada `implement/src/ui/app.py`, páginas em `implement/src/ui/pages/`, componentes em `implement/src/ui/components/`, tema em `implement/.streamlit/config.toml`;
     - pastas não Python: `implement/migrations/` (Alembic: `env.py`, `versions/NNNN_*.py` com SQL explícito via `op.execute` e `bootstrap/*.sql`), `implement/config/` (TOML) e `deploy/` na raiz do repositório (DEC-053).
     - `models.py` continua sendo módulo, não o pacote `src/domain/models/**` citado em `agents/README.md`; os tipos novos do contrato v2 vão para módulos irmãos em `src/domain/` (cap. 2 §2.2.3).
  3. **Comandos canônicos**, sempre a partir de `implement/`:
     - testes: `C:\Users\lucas\.venvs\aquagraph\Scripts\python.exe -B -m unittest discover -s tests -v`;
     - UI: `C:\Users\lucas\.venvs\aquagraph\Scripts\python.exe -m streamlit run src/ui/app.py`.

     A partir da raiz, os testes também rodam com `PYTHONPATH=implement`. Nenhum `src/` ou `tests/` é criado na raiz.
- **Alternativas consideradas:**
  - Mover o código para `src/` na raiz: perde histórico e quebra scripts que assumem `implement/`.
  - `pyproject.toml` com `pip install -e`: empacotamento desnecessário no MVP.
- **Consequências:** caminhos estáveis para todo o plano.
- **Artefatos afetados:**
  - `AGENTS.md` §4-A, a "Stack Verificada" (o segundo "## 4.", renomeado sem renumerar §5 e §6; DEC-022): "Web App Python em `implement/src/ui/`";
  - DEC-005 (nota, §1.4);
  - `agents/README.md`;
  - `docs/specs/README.md` §3;
  - `docs/specs/*/tasks.md` (nota de topo);
  - PND-002 (texto).
- **Como reverter:** `git mv implement/src src` e equivalentes, ajustando comandos. É mecânico, mas desaconselhado.

### Bloco B — Ambiente e dependências

#### DEC-025 — venv externo ao OneDrive e Python 3.12

- **Chave:** `venv-externo`
- **Status:**
  - Item 1 quanto ao caminho do venv **nesta máquina**: Decisão do usuário/colaborador (local).
  - Regra geral do item 1 (venv fora de pastas sincronizadas) e itens 2–5: Provisória — aguarda ratificação do PO (decisão do PO nº 19, parte venv/Python).
- **Contexto:** C-26.
  - DEC-002 e os comandos documentados usam `..\.venv\Scripts\python.exe` com Python 3.12.10.
  - Nesta máquina o venv fica em `C:\Users\lucas\.venvs\aquagraph`, com Python **3.12.0**.
  - O `python` do PATH é a 3.13 e não serve.
  - Problemas do ambiente:
    - P2: `pip check` não detecta a falta de `six`.
    - P10: no PowerShell 5.1, `python -c` com aspas falha.
- **Decisão:**
  1. **Local do venv.** O venv fica **fora de pastas sincronizadas**; nesta máquina, em `C:\Users\lucas\.venvs\aquagraph`. Não se usa `.venv` na raiz: o OneDrive sincronizaria milhares de arquivos e travaria arquivos em uso. O `.gitignore` já ignora `.venv/` e `venv/`.
  2. **Versão do Python.** Aceita-se qualquer 3.12.x; hoje é a 3.12.0. As ferramentas `preparation.py`/`validate_net3.py` continuam exigindo major.minor = 3.12. A diferença 3.12.0 × 3.12.10 não mudou nenhum resultado (hashes dos CSV preparados iguais — `ambiente.md` §8.2), e atualizar o patch é opcional.
  3. **Verificação de ambiente.** Nova ferramenta `implement/tools/verificar_ambiente.py`, rodada no início de cada sessão e registrada no `PROJECT_STATE.md`. Ela:
     - confere se o Python é 3.12;
     - lê os pins de `implement/requirements.txt` e compara com `importlib.metadata.version`;
     - importa `wntr`, `streamlit` e, quando estiverem fixados, `psycopg`, `sqlalchemy`, `alembic`, `apscheduler` e `sklearn`;
     - imprime um JSON e sai com código ≠ 0 se houver divergência.

     Ela complementa o `pip check`, que não detecta o caso do `six` (P2).
  4. **Comandos de terminal.**
     - Documentação: comandos com `<venv>\Scripts\python.exe`, mais uma nota com o caminho desta máquina.
     - Git Bash: `PYTHONIOENCODING=utf-8` antes do comando.
     - PowerShell: código Python em arquivos `.py`, nunca com `python -c` e aspas.
  5. Caminhos absolutos da máquina do PO (`C:\Users\helci\…`) em evidências antigas (`provenance.json`, manifestos, relatório) são históricos e não serão reescritos.
- **Alternativas consideradas:**
  - `.venv` na raiz do repositório: conflita com o OneDrive.
  - Conda ou uv: ausentes da máquina e sem justificativa.
- **Consequências:** o ambiente é reproduzível pelo lock da DEC-027, e nenhum código depende do caminho do venv.
- **Artefatos afetados:**
  - `docs/development.md` (setup);
  - `README.md` §3;
  - `implement/data/reference/net3/README.md` (comandos);
  - `docs/auditoria.md` (nota);
  - `PROJECT_STATE.md` (seção Ambiente);
  - novo: `implement/tools/verificar_ambiente.py` e `tests/test_verificar_ambiente.py`;
  - correção de `implement/tools/validate_net3.py`: hoje, com o diretório padrão já existente, o `mkdir(exist_ok=False)` fica fora do `try` e o comando termina em `FileExistsError`. Ele passará a exigir um `--output` novo e a gravar o manifesto de falha.
- **Como reverter:** recriar o venv em outro local e atualizar a seção Ambiente; o código não depende do caminho.

#### DEC-026 — PostgreSQL 17 de desenvolvimento nesta máquina

- **Chave:** `postgres-local`
- **Status:**
  - Item 1 (usar a instância já instalada nesta máquina): Decisão do usuário/colaborador (decisão 2).
  - Itens 2–6 (evidência separada, controle, acessos e segredos, papéis, conexões): Provisória — aguarda ratificação do PO (decisão do PO nº 19), adotados pela decisão 2 do usuário.
- **Contexto:**
  - C-26: a DEC-018 instalou e verificou o PostgreSQL na máquina do PO; aqui não havia instância.
  - `verify_postgres_dev.ps1` grava, por padrão, em `data/environment/postgres-dev-validation.json`, arquivo versionado com a evidência do PO.
  - `postgres_dev.ps1` sempre conecta como `aquagraph_dev`, mas `replay-temporal.md` §7 exige papéis separados.
- **Decisão:**
  1. **Instância local.** Usar a instância PostgreSQL **17.11** já presente em `%LOCALAPPDATA%\AquaGraph\PostgreSQL-17.11-5`:
     - verificado em 2026-11-02: `runtime.json` (instalada às 16:04:16Z, loopback, `smoke_test: passed`, sem serviço Windows) e porta `127.0.0.1:55432` em LISTENING;
     - a instalação foi feita nesta sessão de planejamento via `implement/tools/setup_postgres_dev.ps1`;
     - parâmetros da DEC-018: banco `aquagraph_dev`, dono `aquagraph_dev` (sem superuser, createdb ou createrole), `aquagraph_admin` como superusuário só local, UTF8, UTC, SCRAM-SHA-256.
  2. **Evidência local separada.** A partir de `implement/`, rodar `powershell -File tools\verify_postgres_dev.ps1 -Output data/environment/postgres-dev-validation-lucas.json`. **Nunca** sobrescrever `postgres-dev-validation.json`. A ferramenta passa a recusar a gravação quando o destino já existir e `-Output` não for informado (tarefa de ferramenta).
  3. **Controle explícito.** O servidor é ligado e desligado só por `tools\postgres_dev.ps1 -Action Start|Stop|Check`. Aplicação e testes nunca o ligam sozinhos.
     - Os testes de integração herdam `CasoPostgres` (`tests/apoio.py`) e usam o banco `aquagraph_test`, criado pelo bootstrap (item 5) e acessível pelo arquivo de senhas dos processos (item 4): pulam com motivo explícito quando o servidor está parado e **falham** com `AQUAGRAPH_EXIGIR_PG=1` (cap. 2 §2.6.7).
     - O fechamento de um marco que dependa do banco exige que esses testes **rodem**, não que sejam pulados.
  4. **Segredos e acessos.** As credenciais ficam só em `%LOCALAPPDATA%` (pgpass/DPAPI). Nada disso vai para o Git.
     - O `pgpass.conf` criado pelo setup tem a senha do superusuário (`*:aquagraph_admin`) e a do `aquagraph_dev` **só para o banco `aquagraph_dev`** (linha 96 do `setup_postgres_dev.ps1`; na revisão crítica, `aquagraph_dev` não conectou em `aquagraph_test` nem em `postgres` por ele: "no password supplied"). Fica restrito às ferramentas de administração do banco (`tools/db_bootstrap.py` e `tools\postgres_dev.ps1`, inclusive `-AsAdmin`); nenhum processo da aplicação (Web App, worker, agendador, filho do executor) nem os testes o recebem.
     - Nova ação `tools\postgres_dev.ps1 -Action PrepararAcessos [-Banco <nome>]` (TOP-05), idempotente e no estilo do setup (que recusa nova execução): lê as senhas de `credentials.dpapi.json` por DPAPI sem imprimi-las; como `aquagraph_admin`, cria o papel LOGIN `aquagraph_app_login` (membro de `aquagraph_app`, sem outro privilégio) com senha aleatória guardada no mesmo arquivo DPAPI; e grava `pgpass-processos.conf`, com a mesma ACL privada, contendo `aquagraph_dev` e `aquagraph_app_login` para os bancos `aquagraph_dev` e `aquagraph_test` e **nenhuma** linha de `aquagraph_admin`. A TOP-12 acrescenta `aquagraph_restore_test` com `-Banco`. Tudo registrado em `implement/tools/POSTGRES-DEV.md`.
     - `PGPASSFILE` dos processos (`implement/.env.example`, lançador `aquagraph_dev.ps1`, testes) aponta para `pgpass-processos.conf`. Conexão sem senha no código, configurável pelas variáveis `AQUAGRAPH_DB_*` (cap. 2 §2.7.2); padrão `127.0.0.1:55432`, banco `aquagraph_dev`.
  5. **Papéis.** `aquagraph_app`, `aquagraph_worker` e `aquagraph_prep` são papéis **NOLOGIN**, criados por `tools/db_bootstrap.py` (como `aquagraph_admin`, só local), em fases com autocommit (cap. 2 §2.6.6):
     - (a) conectado ao banco `postgres`, papéis e `GRANT … TO aquagraph_dev WITH SET TRUE` em blocos `DO … IF NOT EXISTS` (`implement/migrations/bootstrap/00_papeis.sql`);
     - (b) `CREATE DATABASE aquagraph_test OWNER aquagraph_dev`, emitido fora de transação depois de consultar `pg_database` em Python, porque `CREATE DATABASE` não roda dentro de bloco `DO`, função ou transação (verificado na revisão crítica, no PostgreSQL 17.11 local);
     - (c) o schema `aquagraph` fica a cargo do `env.py` do Alembic (`CREATE SCHEMA IF NOT EXISTS`).

     Na VPS, um `.sql` separado (`bootstrap/vps_01_banco.sql`, com `SELECT 'CREATE DATABASE …' WHERE NOT EXISTS (…)\gexec`) roda pelo `psql`. **Conexões:** o Web App entra como `aquagraph_app_login` também em desenvolvimento, espelhando a VPS; como não pode fazer `RESET ROLE` para o dono, a camada de privilégios vale como fronteira para ele. Worker, agendador, ferramentas e testes entram como `aquagraph_dev` e fazem `SET ROLE` para o papel do processo; para eles, o `SET ROLE` só valida os GRANTs (cap. 2 §2.6.4). Na VPS, logins separados para todos. Privilégios na DEC-040.
  6. **Orçamento de conexões.** A instância aceita `max_connections = 20`, com 3 reservadas ao superusuário: sobram 17. Pool do SQLAlchemy com `pool_pre_ping=True` e `pool_recycle=1800` em todo engine: `pool_size=2`/`max_overflow=2` no Web App e no worker; `1`/`1` no filho do executor e no agendador (que mantém ainda uma conexão dedicada ao lock consultivo); `NullPool` em ferramentas e testes, com `engine.dispose()` ao fim de cada classe de teste. Os tamanhos são configuráveis (`AQUAGRAPH_DB_POOL_TAMANHO`, `AQUAGRAPH_DB_POOL_EXTRA`) e o orçamento (app 4, worker 4, filho 2, agendador 2, ferramentas e testes até 5) fica em `POSTGRES-DEV.md`.
- **Alternativas consideradas:**
  - Docker: ausente nesta máquina.
  - SQLite: descartado pelo plano da F01 e pelo contrato do replay.
  - Só memória: não resolve a PND-017.
- **Consequências:** a PND-017 pode ser implementada e verificada localmente. Isso **não** é implantação operacional; o limite da DEC-018 continua valendo.
- **Artefatos afetados:**
  - `implement/data/environment/postgres-dev-validation-lucas.json` (novo);
  - `implement/tools/verify_postgres_dev.ps1` (proteção contra sobrescrita);
  - `implement/tools/postgres_dev.ps1` (ação `PrepararAcessos`; TOP-05 e TOP-12);
  - bootstrap `implement/migrations/bootstrap/00_papeis.sql` + `vps_01_banco.sql` + `implement/tools/db_bootstrap.py` (TOP-05);
  - `implement/tools/POSTGRES-DEV.md` (seções "segunda máquina", "acessos dos processos" e "orçamento de conexões");
  - DEC-018 (nota, §1.4);
  - `PROJECT_STATE.md`.
- **Como reverter:** `postgres_dev.ps1 -Action Stop` e remover `%LOCALAPPDATA%\AquaGraph\PostgreSQL-17.11-5`, que fica fora do Git. Os testes em memória continuam funcionando.

#### DEC-027 — Dependências mínimas e pins

- **Chave:** `dependencias`
- **Status:** Provisória — aguarda ratificação do PO (decisão do PO nº 20).
- **Contexto:** C-27 e C-26.
  - AGENTS.md §5 manda verificar a stack e a biblioteca padrão, justificar e fixar versões em `requirements.txt`, arquivo que não existe.
  - DEC-002 proíbe dependência nova sem justificativa escrita.
  - DEC-005 cita Folium/Pydeck/Plotly só como exemplo.
  - DEC-008 e a PND-011 citam o scikit-learn.
  - A DEC-013 (Aceita) cita só o APScheduler 3.x. SQLAlchemy + psycopg e Alembic aparecem só em `docs/implantacao.md` §3 (`:57-58`, `:223`), um documento de planejamento que diz que "as versões exatas ainda dependem da verificação da stack" (verificação cruzada: afirmação "DEC-013 traz SQLAlchemy, psycopg, Alembic" refutada).
  - Problema P1: `import wntr` falha sem `six`.
  - PyPI e dry-run: §1.1.
- **Decisão — critério do mínimo necessário, dentro da stack aprovada.**
  - Só entra pacote quando a biblioteca padrão e a stack aprovada não bastam. A stack aprovada é a da DEC-002/DEC-003 mais o APScheduler 3.x da DEC-013 (Aceita). SQLAlchemy, psycopg e Alembic vêm do planejamento de `docs/implantacao.md` §3 e da resolução recomendada do C-27 ("psycopg/SQLAlchemy/Alembic/APScheduler na fatia PostgreSQL; scikit-learn condicionado a PND-011"); por isso esta DEC é **provisória** e não invoca precedência de DEC Aceita.
  - Cada pacote entra no marco em que é usado, em commit próprio que atualiza `requirements.txt`, o lock e esta DEC.

| Pacote (pin) | Tipo | Justificativa (por que stdlib/stack não bastam) | Entra |
|---|---|---|---|
| `wntr==1.5.0`, `numpy==2.5.4`, `pandas==3.1.0`, `scipy==1.18.1`, `networkx==3.7`, `matplotlib==3.11.2` | stack aprovada | DEC-002/DEC-003 (já aprovados) | 1º commit de ambiente |
| `six==1.17.0` | direta (correção) | O WNTR 1.5.0 importa `six` em 6 módulos sem declará-lo. O python-dateutil 4.0.0 (2026-11-01) deixou de trazê-lo, e `import wntr` falha com `ModuleNotFoundError`. É a última versão. | 1º commit de ambiente |
| `python-dateutil==4.0.0` | transitiva fixada | Dependência do pandas (`>=2.9.0`) e do matplotlib; o código não a usa (`datetime`/`zoneinfo` bastam). Fica fixada porque foi a mudança na 4.0.0 que quebrou o ambiente, e esta é a versão com que a suíte passou. | 1º commit de ambiente |
| `streamlit==1.66.1` | direta | DEC-005; última versão. Exige `pandas<4` (compatível); smoke test e `AppTest` OK. O `streamlit.testing.v1.AppTest` dispensa pacote extra para testar a UI. | 1º commit de ambiente |
| `pydeck==0.9.3` | direta (já transitiva) | Mapa esquemático em `OrthographicView` sem mapa-base (DEC-029). Nenhum download novo. | 1º commit de UI |
| `altair==6.3.0` | direta (já transitiva) | Gráficos de série e comparação (`st.altair_chart`). Nenhum download novo. | 1º commit de UI |
| `psycopg[binary]==3.3.6` (psycopg 3.3.6 + psycopg-binary 3.3.6) | direta | **Driver PostgreSQL**: a stdlib não tem driver. A variante binária embute a libpq (sem compilador nem libpq local no Windows). Há wheel `cp312-win_amd64`, e os transitivos (`tzdata`, `typing_extensions`) já estão no venv. | M1 (TOP-04) |
| `SQLAlchemy==2.1.6` (só **Core**, sem ORM) | direta | `implantacao.md` §3 e resolução recomendada do C-27. Pool, evento `connect` para o `SET ROLE`, `sa.Table` espelhando as migrações e `INSERT … ON CONFLICT`/`FOR UPDATE SKIP LOCKED` compilados (verificado no `exp04`); SQL explícito para views, papéis e gatilhos (cap. 2 §2.6). Transitivo `typing_extensions` já presente. | M1 (TOP-04) |
| `alembic==1.20.1` (+ `Mako==1.4.3`, `MarkupSafe==3.0.4`) | direta | `implantacao.md` §3 e resolução recomendada do C-27. Revisões escritas à mão com `op.execute`, sem `autogenerate`; `--sql` gera DDL revisável (verificado no `exp04`). | M1 (TOP-05) |
| `APScheduler==3.11.3` (+ `tzlocal==5.4.5`; `tzdata` já presente) | direta | DEC-013 ("APScheduler 3.x, uma instância"). `BlockingScheduler` com as rotinas definidas no código, `max_instances=1` e `coalesce=True`. A persistência das rotinas não é necessária: os efeitos são tarefas idempotentes no banco (`chave_idempotencia`), e a instância única vem de `pg_try_advisory_lock` (cap. 2 §2.5.6). | M2 (TOP-06) |
| `scikit-learn==1.9.1` (+ `joblib==1.6.0`, `threadpoolctl==3.7.0`, `cloudpickle==3.1.2`, transitivos; `narwhals` 2.28.0 já presente) | direta, **condicionada à PND-011** | `RandomForestClassifier` da F07 (DEC-008/DEC-047) e candidato RF da F10 (DEC-049); o scipy não tem Random Forest. Há wheel `cp312-win_amd64`; requer `numpy>=1.24.1` e `scipy>=1.10.0`, compatíveis com os pins. Só é instalado na T07-09 **depois** de a PND-011 registrar "dependência scikit-learn decidida provisoriamente (DEC-027/DEC-047)" (§1.6); sem esse registro, vale a CT-03 (`scipy.stats`). O `joblib` entra só como transitivo: nenhum modelo é serializado com ele (DEC-047, item 12). | M7 (T07-09) |
| `websockets==17.4` | direta (já transitiva do Streamlit: `websockets<18,>=12.0.0`) | Só a ferramenta de evidência `tools/capturar_telas.py` (CDP; cap. 4 §4.10.4). Nenhum módulo de `src/` a importa; nenhum download novo. | M2 (TUI-08) |

  1. **Migrações:** Alembic com revisões escritas à mão.
     - Arquivos `implement/migrations/versions/NNNN_<nome>.py`, com SQL explícito via `op.execute` (tabelas, views, gatilhos e grants); sem `autogenerate`.
     - `implement/migrations/env.py` cria o schema **antes** da tabela de versão (no modo offline, o Alembic a criava antes; `exp04`) e aceita `-x schema=<nome>` para os schemas temporários de teste.
     - Papéis e banco de teste ficam no bootstrap em fases de `tools/db_bootstrap.py` (`bootstrap/00_papeis.sql` + `CREATE DATABASE` fora de transação), executado como superusuário local (DEC-026, item 5); o schema fica com o `env.py`.
     - Uma revisão aplicada nunca é editada: correção é revisão nova (cap. 2 §2.6.6).
  2. **Acesso ao banco:** SQLAlchemy 2.1 **Core** sobre psycopg 3, em repositórios (DEC-040); nenhum ORM. O `exp05` validou views, `FOR UPDATE`, inserção idempotente e papéis no PostgreSQL desta máquina.
  3. **Agendador:** APScheduler 3.11.3 em `src/tasks/scheduler.py` (`python -m src.tasks.scheduler`).
     - Instância única **por schema** por `pg_try_advisory_lock(<chave derivada do schema>)`; um segundo agendador do mesmo schema sai com código 2 (o schema `aquagraph_capturas` da ferramenta de capturas tem o seu).
     - Só registra tarefas idempotentes (`INSERT … ON CONFLICT DO NOTHING` por `chave_idempotencia`), inclusive a `liberacao_replay` devida a cada 1 s (DEC-041).
     - Janelas devidas calculadas a partir do banco: depois de um reinício, só as que faltam são registradas.
     - Não depende de navegador (CA-039). O desenho funcional é o da DEC-013 (agendador registra, worker executa) e de `implantacao.md` §3.
  4. **Testes:** `unittest` (stdlib) continua sendo o executor. O pytest 9.2.0 instalado no venv é opcional, não entra em `requirements.txt` e nenhum teste importa `pytest`.
  5. **Biblioteca padrão no lugar de pacotes:** `tomllib` (regras), `urllib.request` (HTTP do Ollama na F09; sem `requests` nem cliente `ollama`), `zoneinfo` (fusos; `tzdata` fixado via lock), `hashlib`/`json`/`csv`, `threading`/`signal` (worker e agendador), `logging`.
  6. **Excluídos explicitamente:** o ORM do SQLAlchemy (só Core), Celery, Redis, FastAPI, SHAP, lifelines, folium, plotly, streamlit-folium, `requests` como dependência direta e o cliente Python `ollama`.
  7. **Arquivos:**
     - `implement/requirements.txt`: só as diretas, com pins exatos e comentário apontando para esta DEC.
     - `implement/requirements-lock.txt`: `pip freeze` completo de um **venv limpo** instalado só a partir do `requirements.txt` (exclui pytest e dependências dele). Gerado por `implement/tools/gerar_lock.py` (biblioteca padrão): cria o venv descartável com `venv`, instala o `requirements.txt`, captura o `pip freeze` por `subprocess` e grava **UTF-8 sem BOM, com LF**. Não se usa o redirecionamento `>` do PowerShell 5.1: verificado nesta máquina, ele grava UTF-16LE com BOM (`FF FE`) num PowerShell sem perfil e UTF-8 com BOM (`EF BB BF`) no PowerShell do agente; o Git trataria o primeiro como binário e uma leitura `encoding="utf-8"` quebraria no segundo.

```powershell
# a partir de implement/
C:\Users\lucas\.venvs\aquagraph\Scripts\python.exe -B tools\gerar_lock.py --saida requirements-lock.txt
```

     `implement/.gitattributes` recebe `requirements*.txt text eol=lf`, e o `test_verificar_ambiente.py` rejeita BOM e bytes NUL nos dois arquivos. Verificação, no venv de trabalho:

```powershell
C:\Users\lucas\.venvs\aquagraph\Scripts\python.exe -m pip install -r implement\requirements-lock.txt
C:\Users\lucas\.venvs\aquagraph\Scripts\python.exe -m pip check
C:\Users\lucas\.venvs\aquagraph\Scripts\python.exe -B implement\tools\verificar_ambiente.py
```

- **Alternativas consideradas:**
  - Só psycopg, com executor de migrações próprio (`schema_migrations`) e agendador em laço com stdlib (versão inicial desta DEC): 6 distribuições a menos, mas diverge do APScheduler da DEC-013 (Aceita), do planejamento de `implantacao.md` §3 e da resolução recomendada do C-27, e exige cerca de 250 linhas de código próprio. Fica como caminho de reversão.
  - `python-dateutil==2.9.0.post0`: traria o `six`, mas não é a versão testada.
  - Só `requirements.txt`, sem lock: deixa os transitivos flutuarem, que é a causa do incidente do `six`.
- **Consequências:**
  - +8 distribuições para banco e agendador (psycopg, psycopg-binary, SQLAlchemy, alembic, Mako, MarkupSafe, APScheduler, tzlocal), +4 para a F07 e `websockets` declarado (já instalado).
  - A nota da §1.4 na DEC-013 registra só o pin do APScheduler e remete o resto a esta DEC.
- **Artefatos afetados:** `implement/requirements.txt`, `implement/requirements-lock.txt`, `implement/.gitattributes`, `implement/tools/gerar_lock.py`, `implement/tools/verificar_ambiente.py`, `implement/alembic.ini`, `implement/migrations/**`, `src/persistence/postgres/**`, `src/tasks/scheduler.py`, AGENTS.md §4-A ("Stack Verificada": subtabela "Planejadas (DEC-027, provisória)"; cada pacote passa a "Verificada" no commit que o instala e testa — DEC-022), DEC-002, DEC-005 e DEC-013 (notas, §1.4).
- **Como reverter, por item:**
  - Alembic: executor SQL próprio que aplique, em ordem, o SQL das revisões (tabela `schema_migrations`).
  - APScheduler: laço próprio chamando a mesma `registrar_rotinas_devidas(agora)`, com o mesmo lock consultivo.
  - SQLAlchemy: repositórios com psycopg direto (o SQL de views e gatilhos já é explícito).
  - Qualquer pacote: remover do `requirements.txt` e gerar o lock de novo.

### Bloco C — Modelo de dados e contrato

#### DEC-028 — Setor único `net3`: detalhes de implementação

- **Chave:** `setor-unico`
- **Status:** Provisória — aguarda ratificação do PO. Implementa a DEC-016 (Aceita); fixa o nome do setor previsto na decisão do PO nº 5.
- **Contexto:** C-05.
  - DEC-016 e o CA-001 definem contexto único.
  - A spec F02 e T02-01/06/07 falam em listar e trocar setores.
  - `docs/arquitetura.md:256` prevê seletor de setor; `docs/produto.md:104`, seleção de setores.
  - Exemplos "setor-alpha"/"Setor Alpha" em `contracts/README.md` (`:77-78, 140, 206, 239, 468, 552, 774-778, 796, 1228`), `mocks/README.md:108,152` e `implement/src/persistence/README.md:14`.
  - A matriz do CA-001 cita "mock de setores Alpha e Beta".
  - O ID `net3` já é usado no manifesto e no `scenario.json`.
- **Decisão:**
  1. **Setor canônico:**
     - `id="net3"`;
     - `nome="Net3 — setor demonstrativo"`;
     - `fonte="net3_inp"`;
     - `versao_topologia` = SHA-256 do `Net3.inp` (o campo `sistema_origem_id` dá lugar ao mapa `sistema_origem_ids`; cap. 3 §3.3.3);
     - `sistema_coordenadas="ESQUEMA:net3"` (DEC-029);
     - `geometria_contorno` = retângulo do `[BACKDROP]` do `.inp`, no sistema `ESQUEMA:net3`.
  2. **Sem seletor.** A UI não tem seletor de setor; o cabeçalho mostra o contexto fixo. A API mantém o parâmetro `setor_id` por compatibilidade com o contrato (`get_sector_detail("net3")`); a listagem retorna exatamente 1 setor.
  3. **F02 reescrita:**
     - T02-01 → "Carregar o contexto do setor `net3`";
     - T02-06 → "Sincronizar o contexto único: mapa, indicadores, sensores, ocorrências e alertas";
     - T02-07 → "Teste E2E do contexto único (CA-001)", em `tests/test_sector_switch.py` (nome da spec preservado).

     A matriz do CA-001 passa a "Teste E2E do contexto único `net3`". Em `docs/validacao.md:17`, "isolamento entre setores" vira "isolamento entre referência e cenários".
  4. **Exemplos.** Os exemplos de contratos e mocks trocam "setor-alpha" por `net3`. É mudança só de exemplo, registrada no histórico do contrato v2 (DEC-032).
- **Alternativas consideradas:** seletor com uma única opção, que é informação desnecessária (decisão 5 do usuário).
- **Consequências:** F02 fica mais simples; o CA-001 passa a ser testável sem fixtures Alpha/Beta.
- **Artefatos afetados:**
  - `docs/specs/F02-consulta-setor/{spec,plan,tasks}.md`;
  - `docs/arquitetura.md` §3.6;
  - `docs/produto.md` §8;
  - `docs/validacao.md` (matriz e `:17`);
  - `contracts/README.md` (exemplos);
  - `mocks/README.md`;
  - `implement/src/persistence/README.md`.
- **Como reverter:** reativar o seletor. O contrato não muda, porque `setor_id` foi mantido.

#### DEC-029 — Mapa esquemático em coordenadas de desenho

- **Chave:** `mapa-esquematico`
- **Status:** Provisória — aguarda ratificação do PO (decisão do PO nº 4).
- **Contexto:** C-06 (bloqueante).
  - O contrato (§1 e §2.1–2.4) e a DEC-007 exigem WGS84.
  - O `[COORDINATES]` da Net3 está em unidades de desenho: x 8,0–44,86 e y 0,0–31,06, com `BACKDROP UNITS None`, `coordinate_crs: null` e `[VERTICES]` vazio.
  - O desenho não tem escala: a razão entre comprimento e distância desenhada vai de 1 a ≈25.951 (`visual.md` §3.8).
  - `models.py:88-91` aceita essas coordenadas como lon/lat sem aviso. Tratadas assim, a rede cairia entre 8°E–45°E e 0°–31°N.
  - Não há PND nem DEC sobre o tema.
- **Decisão:**
  1. **Representação.** **Mapa esquemático** no plano cartesiano das coordenadas de desenho, com Y para cima. Sem mapa-base, tiles, rosa-dos-ventos ou escala em km. Rótulo fixo: "Esquema da rede Net3 — sem localização geográfica" (DEC-051). As ligações são segmentos retos entre os nós extremos, porque a Net3 não tem vértices.
  2. **Contrato v2.** Novo campo obrigatório `Setor.sistema_coordenadas: str`, com valor `EPSG:4326` ou `ESQUEMA:<setor>` (Net3: `ESQUEMA:net3`; cap. 3 §3.3.3). Na tabela de unidades, "Coordenadas" passa a ser: graus WGS84 quando `EPSG:4326`; unidades de desenho do modelo (adimensionais, sem escala métrica) quando `ESQUEMA:<setor>`.
  3. **Validação.**
     - `_check_geometry` em `models.py` mantém a validação de estrutura GeoJSON e passa a exigir números finitos.
     - A **checagem de faixa WGS84 sai do modelo** e vai para `src/services/normalization.py::validar_coordenadas(geometria, sistema)`, aplicada na integração da F01 só quando o setor é `EPSG:4326`; com `ESQUEMA:<setor>`, a coordenada precisa cair dentro do contorno do setor (cap. 3 §3.9.1).
     - Testes: coordenadas da Net3 aceitas como `ESQUEMA:net3`; as mesmas coordenadas rejeitadas quando declaradas `EPSG:4326` e fora da faixa.
  4. **Sem georreferência sintética.** Nenhuma transformação afim para lon/lat fictícios: criaria uma localização falsa (DEC-015, produto §6).
  5. **Medidas e renderização.** Nenhuma distância é calculada a partir das coordenadas de desenho; extensões vêm do `.inp`, convertidas para metros. A renderização usa pydeck `OrthographicView` com `map_provider=None` (DEC-027). Se o mapa falhar, a UI cai para lista (F02).
  6. **DEC-007.** Continua valendo para dados georreferenciados (Etapa C) e recebe nota de atualização (§1.4).
- **Alternativas consideradas:**
  - (b) Transformação afim sintética para lon/lat, rotulada como ilustrativa: rejeitada, porque exporta coordenadas falsas que parecem localização real.
  - (c) Manter WGS84 implícito: rejeitada, porque é um erro silencioso.
- **Consequências:**
  - Os componentes de mapa de F02–F06 consomem coordenadas de desenho.
  - Exportar para GIS fica proibido quando o sistema é `ESQUEMA:<setor>`.
  - Uma georreferência real fica para dados autorizados (PND-021, §1.6).
- **Artefatos afetados:**
  - `contracts/README.md` §1 e exemplos de §2.1–2.4;
  - `src/domain/models.py` (`Setor` e `_check_geometry`);
  - `src/services/normalization.py` (`validar_coordenadas`);
  - `tests/test_geometria_sistema_coordenadas.py`;
  - DEC-007 (nota);
  - `docs/dados.md`;
  - `docs/produto.md` ("mapa georreferenciado" → "mapa esquemático da rede");
  - spec e plan da F02 (Folium → pydeck ortográfico).
- **Como reverter:** o campo é aditivo. Uma georreferência sintética, se o PO a exigir, entraria só em `src/services/normalization.py`.

#### DEC-030 — IDs canônicos dos elementos Net3 e `id_mapping`

- **Chave:** `ids-net3`
- **Status:** Provisória — aguarda ratificação do PO (decisão do PO nº 5, parte IDs; PND-019 parcial).
- **Contexto:** C-07 (bloqueante).
  - 72 IDs da Net3 existem ao mesmo tempo como nó e como ligação (ex.: `10` é Junction e é Pump).
  - O contrato exige ID único "em todo o sistema", e o `DataStore` rejeita duplicata entre tipos.
  - Não existe tabela de tipos WNTR → contrato.
  - `mocks/README.md:44` prevê `mapeamento/id_mapping.json`, que ninguém cria.
- **Decisão:**
  1. **Formato `<prefixo>-<id nativo>`**, com o ID nativo preservado exatamente (sem preenchimento nem mudança de caixa):
     - junções (Junction): `N-` (ex.: `N-10`, `N-15`); tanques (Tank): `TQ-` (`TQ-1`…`TQ-3`); reservatórios (Reservoir): `RSV-` (`RSV-Lake`, `RSV-River`);
     - tubulações (Pipe): `T-` (ex.: `T-20`);
     - bombas (Pump): `B-` (`B-10`, `B-335`);
     - válvulas (Valve): `V-` (a Net3 não tem);
     - sensores: `S-` + 3 dígitos sequenciais (`S-001`…); não existem no `.inp` e vêm do catálogo da DEC-037;
     - setor: `net3`.

     O prefixo separa os espaços de nomes de nós e ligações, então a unicidade vale por construção.
  2. **Origem.** No e Trecho levam `sistema_origem_ids={"epanet": "<id nativo>"}`.
  3. **Tipos:**
     - Junction → `junção`, Reservoir → `reservatório`, Tank → `tanque` (`No.tipo`);
     - Pipe → entidade `Trecho` (só tubulações); Pump → entidade `Bomba`; Valve → entidade `Valvula` (DEC-031; tabela completa no cap. 3 §3.4.2);
     - `bomba_conexão` (`No.tipo`) não é usado na Net3.
  4. **`mocks/mapeamento/id_mapping.json`.** Tabela explícita (contrato §4), gerada de forma determinística pelo gerador (DEC-038) a partir do `Net3.inp`:
     - 216 registros `sistema="epanet"` (97 nós + 119 ligações), ex.: `{"tipo_mapeamento":"trecho","id_interno":"T-20","sistema":"epanet","id_externo":"20"}`;
     - registros dos sistemas mock (`gis`, `scada`): total de 437 linhas (epanet 216, gis 215, scada 6), no formato v2 do cap. 3 §3.4.5; o código de OS legado (`sap`) fica em `sistema_origem_ids` da `Intervencao`;
     - busca nos dois sentidos; nenhuma heurística (contrato §4, regras 1–5).
  5. **Artefatos preparados imutáveis.** Os CSVs de `reference-v1` mantêm os IDs nativos, protegidos por hash. A tradução nativo → canônico acontece na camada de integração/consulta (`src/domain/ids.py`: `id_no(tipo_wntr, nativo)`, `id_ligacao(tipo_wntr, nativo)`, `nativo_de(id_canonico)`; cap. 3 §3.4.4). As tabelas `hydraulic_*_results` guardam IDs nativos, como no contrato do replay. As views operacionais expõem IDs canônicos pela função SQL imutável `id_canonico(tipo, nativo)`, criada na migração 0001 (o ID canônico é determinístico; a 0001 não depende da `network_elements`, que só nasce na 0003). Um teste de paridade compara a função com `src/domain/ids.py` nos 216 elementos (cap. 2 §2.6.2).
  6. **IDs narrativos.** Os IDs narrativos dos CAs e mocks (T-003, N-005, S-001…) são trocados pelos canônicos via catálogo de fixtures (DEC-037), cuja tabela de migração (cap. 3 §3.5.3) é o vínculo versionado narrativo → Net3.
  7. **Desvio da resolução recomendada (C-07).** A recomendação pedia um `id_mapping.json` "ligando as fixtures narrativas a elementos Net3 concretos". Aqui esse vínculo fica em `mocks/catalogo_fixtures.json` (tabela de migração, muitos-para-um), e o `id_mapping.json` guarda só sistemas externos (`epanet`, `gis`, `scada`), como manda o contrato §4. Justificativa: IDs narrativos de documento não são IDs de sistema de origem, e misturá-los criaria aliases ambíguos (o legado `T-004` e o `T-010` apontam ambos para `T-151`). Custo de reversão **baixo**: o gerador pode acrescentar linhas `sistema="legado_doc"` a partir do catálogo, sem mudar o restante.
- **Alternativas consideradas:**
  - Prefixos em inglês (`J-`, `P-`, `PU-`): equivalentes, mas destoam dos nomes das entidades.
  - UUIDs: ilegíveis.
  - Manter IDs nativos e relaxar a unicidade: viola o contrato.
- **Consequências:** `N-10` e `B-10` convivem. A UI mostra o ID canônico e "EPANET: 10" no tooltip e no painel.
- **Artefatos afetados:**
  - `contracts/README.md` §4 (exemplo com Net3);
  - `mocks/mapeamento/id_mapping.json`;
  - `src/domain/ids.py`;
  - `tests/test_ids_canonicos.py`: 216 IDs únicos, ida e volta, 72 colisões resolvidas;
  - `docs/dados.md`.
- **Como reverter:** trocar o mapa de prefixos num único módulo e gerar o mapeamento de novo (é determinístico).

#### DEC-031 — Bombas, válvulas e alterações oferecidas na Tela 2

- **Chave:** `bombas-valvulas`
- **Status:** Provisória — aguarda ratificação do PO (decisão do PO nº 6).
- **Contexto:** C-08, C-09.
  - No contrato, Trecho é só "tubulação (pipe)", e `Alteracao.componente_tipo` admite `no`, `trecho` e `sensor`.
  - A Net3 tem 2 bombas e 0 válvulas:
    - bomba `10`, de Lake para 10, com controles por horário;
    - bomba `335`, de 60 para 61, controlada pelo nível do tanque 1;
    - a tubulação 330 também é controlada.
  - Pedem válvulas: CA-008 (VRP), CA-012 (V-02), CA-020, F05 (manobra de válvula), F06 (`:50,60`), dados.md e arquitetura.md.
  - O experimento `exp01` verificou as alterações no WNTR (§1.1).
- **Decisão:**
  1. **Contrato v2** (campo a campo no cap. 3 §3.3.5–§3.3.7).
     - `Trecho` passa a significar **só tubulação**. Bombas e válvulas ganham entidades próprias: `Bomba` (IDs `B-…`; curva de carga, estado inicial, controle por regra) e `Valvula` (IDs `V-…`; sem instâncias na Net3).
     - `ResultadoTrecho` continua só para tubulações; a série de ligações (`AmostraResultadoLigacao`) cobre tubulação, bomba e válvula, com velocidade `null` em bombas; `ResultadoSimulacao.resultados_bombas` traz o instantâneo das bombas.
     - A F07 ranqueia só tubulações.
  2. **Alterações oferecidas** (lista fechada de pares `componente_tipo`/`campo`, aplicadas a todo o horizonte do cenário; cap. 3 §3.3.13-A).

| Componente | `campo` | Domínio | Implementação WNTR (adaptador) | Verificação |
|---|---|---|---|---|
| Nó (junção) | `multiplicador_demanda` | (0, 5] | multiplica as demandas do nó | exp01 ✅ |
| Nó (junção) | `demanda_adicional_ls` | [0, 500] L/s | demanda constante com padrão `[1.0]` (não herda o padrão 1) | a verificar (mesma API de demanda) |
| Nó (junção) | `coef_emissor` | (0, 10] L/s/m^0,5 | `emitter_coefficient` convertido para SI (orifício, dependente da pressão) | exp01 ✅ |
| Tubulação | `estado_operacional` | `aberto` \| `fechado` | `initial_status` + remoção dos controles que agem sobre a tubulação (ex.: `T-330`) | exp01 ✅ (fechada) |
| Tubulação | `vazamento_ls` | (0, 200] L/s | `split_pipe` no ponto médio + demanda constante no nó criado; regra de extração para a tubulação dividida fixada na T05-02.d (cap. 2 §2.5.4) | verificado no planejamento (`net3_cenarios_fixture.py`, `critica_viab/split_dq.py`); confirmado no `test_wntr_adapter` |
| Bomba | `estado_operacional` | `ligada` \| `desligada` | remove os controles da bomba; `initial_status` Open/Closed | exp01 ✅ (desligada) |
| Bomba | `velocidade_relativa` | (0, 1,2] (a UI oferece 0,5–1,2) | `base_speed` | exp01 ✅ (efeito na vazão a verificar na T05-02) |
| Sensor | `localizacao_no_id` / `localizacao_trecho_id` | — | não altera a hidráulica (F06) | — |

  3. **Sem válvulas no MVP** (desvio declarado no item 5). Nenhuma válvula é inserida nos cenários. Na UI, o fechamento de tubulação aparece como "Fechar tubulação (equivale a fechar registro)".
  4. **CAs reescritos** com fenômenos que existem na Net3:
     - CA-008: em vez de "a jusante de VRP", o nó `N-60`, isolado pelo reservatório River, escolhido com evidência WNTR (DEC-037);
     - CA-012: "Qual será a pressão exata no nó `N-15` se eu desligar a bomba `B-335`?";
     - CA-020: "altera demanda, bomba, fechamento de tubulação, vazamento ou sensores".
  5. **Desvio da resolução recomendada (C-08).** A recomendação era "contrato v2 com **tipo de ligação** (pipe/pump/valve) e `Alteracao.componente_tipo` incluindo bomba/válvula; […] válvula só inserida no snapshot como alteração experimental". Esta DEC segue a parte de `Alteracao` e mantém o tipo de ligação nas séries (`AmostraResultadoLigacao.ligacao_tipo ∈ {tubulacao, bomba, valvula}`), no `id_mapping` (`tipo_mapeamento`) e em `network_elements`, mas se afasta em dois pontos:
     - (a) **forma do cadastro:** entidades `Bomba` e `Valvula` em vez do campo `Trecho.tipo_ligacao`. Justificativa: bombas e tubulações não compartilham atributos (curva de carga × material, ano, profundidade); o campo único exigiria `nao_aplicavel` em vários enums, e a F07 ranqueia só tubulações;
     - (b) **válvula experimental:** nenhuma inserção de válvula é oferecida no MVP. Justificativa: a Net3 tem 0 válvulas, e uma válvula sintética acrescenta topologia inexistente e complica a comparação com a referência.

     **Custo de reversão:** (a) é **alto** — voltar a `Trecho.tipo_ligacao` exige mover registros de `Bomba` para `Trecho`, reintroduzir `nao_aplicavel` e refazer exemplos e testes; é mitigado porque não existem dados v1 persistidos e a série já usa o tipo de ligação. (b) é **baixo** — a inserção experimental seria aditiva (novo par `valvula`/`inserir`, atrás de uma flag em `[tela2]`). Os dois pontos estão na lista de desvios da PND-020, com pedido de ratificação prioritário, de preferência antes da TCV-02.b (M3); sem resposta, a DEC segue provisória (DEC-019).
- **Alternativas consideradas:**
  - Campo `Trecho.tipo_ligacao` (bomba como Trecho; resolução recomendada do C-08 e versão inicial desta DEC): menos tipos, mas mistura atributos de tubulação e de bomba e exige o valor `nao_aplicavel` em vários enums. Substituído na consolidação pelo modelo do cap. 3, como desvio declarado (item 5).
  - Inserir válvulas sintéticas no snapshot, como alteração experimental (resolução recomendada do C-08): acrescenta topologia que não existe na Net3 e complica a comparação com a referência. Fica fora do MVP, como desvio declarado (item 5).
- **Consequências:** a Tela 2 só oferece o que o motor executa. As alterações são validadas em `Alteracao` (DEC-032) e no adaptador.
- **Artefatos afetados:**
  - `contracts/README.md` §2.3, §2.10;
  - `src/domain/models.py`;
  - `src/simulation/wntr_adapter.py`;
  - `docs/validacao.md` (CA-008, CA-012, CA-020);
  - spec F05 §4.2;
  - spec F06 (`:50`, `:60`);
  - `docs/dados.md`, `docs/arquitetura.md:172`, `docs/architecture/SDD.md:78`;
  - `docs/roadmap.md:106` ("manobras de válvulas reais" → "fechamento de tubulações e operação de bombas");
  - `mocks/README.md` (N-010).
- **Como reverter:** as entidades `Bomba` e `Valvula` são aditivas; voltar a `Trecho.tipo_ligacao` (resolução recomendada) exige mover os registros e reintroduzir `nao_aplicavel` (custo alto, item 5). Por isso a ratificação deste ponto é pedida com prioridade, de preferência antes da TCV-02.b.

#### DEC-032 — Contrato v2 (proposta única, aplicação síncrona)

- **Chave:** `contrato-v2`
- **Status:** Provisória — aguarda ratificação do PO (decisão do PO nº 7).
- **Contexto:** C-11 (bloqueante), C-16, C-40, mais os campos que as DEC-029..DEC-049 exigem. O AGENTS.md proíbe alterar contrato em silêncio e exige atualizar ao mesmo tempo os consumidores, as specs e os testes (§2.4 e §3.7). O código atual implementa fielmente o contrato v1 (cruzamento §2).
- **Decisão:**
  1. **Versões dos contratos.**
     - `contracts/README.md` passa a "Versão 2 — provisória (DEC-032)", com uma §6 nova, "Histórico de versões", em formato de tabela: mudança | seção | DEC | passo | compatibilidade. É o **único changelog** do contrato: não existe `contracts/CHANGELOG.md`.
     - **Status de versão por seção.** Como as seções F07, F06 e F10 só são aplicadas na hora do uso (M7, M11, M13), cada seção do contrato traz uma linha de status: "v2 aplicada (TCV-xx)" ou "v1 vigente; v2 proposta (DEC-032), aplicação na TCV-xx". O `test_contrato_modelos` lê essa linha e compara a seção com as dataclasses **da versão vigente**, o que mantém a atualização síncrona (AGENTS.md §3.7) durante a versão mista do M3 ao M13.
     - `contracts/replay-temporal.md` passa à versão 2 pelas mudanças da DEC-041.
     - A docstring de `models.py` passa a citar a v2.
  2. **Mudanças da v2.** Os 16 grupos abaixo são distribuídos pelos passos TCV do cap. 5 (§5.4.4); cada passo é **um** commit com contrato + `models.py` + testes + exemplos e pode reunir grupos de DECs diferentes da mesma entidade. Por isso a reversão de uma DEC de contrato é feita por commit de correção, guiado pelo mapa de reversão (DEC-019, item 3d).

| # | Mudança | DEC | Passo (cap. 5) |
|---|---|---|---|
| a | `Setor.sistema_coordenadas` (`EPSG:4326` \| `ESQUEMA:<setor>`) e `Setor.versao_topologia`; tabela de unidades das coordenadas; checagem WGS84 movida para a integração | DEC-029 | TCV-02.a |
| b | `Trecho` = tubulação; entidades novas `Bomba` e `Valvula`; `OrigemAtributo` (`cadastro`/`modelo`/`estimativa`/`desconhecido`) nos atributos da tubulação; `material` em vocabulário controlado | DEC-031 | TCV-02.b |
| c | `Alteracao`: `componente_tipo` + `bomba`/`valvula`, campo `unidade` e pares (`componente_tipo`, `campo`) da lista fechada, validados em `__post_init__` | DEC-031 | TCV-03 |
| d | `No.elevacao_hipotese: str \| None`, obrigatória quando `elevacao_origem="estimada"`; `elevacao_origem` ganha o valor `modelo` e passa a obrigatório no contrato (C-40). Nós da Net3: `modelo` (cota lida do `.inp`); `estimada` só na fixture `N-120` (cap. 3 §3.5.2) | DEC-032 | TCV-02.b |
| e | Envelope `Proveniencia` obrigatório em toda entidade de topo; `Leitura.origem` + `simulada`; `Leitura.valor = None` quando indisponível (NaN proibido em dado persistido e na serialização, C-40) | DEC-033 | TCV-02.a (envelope); TCV-04.a (`Leitura`) |
| f | `ResultadoSimulacao` = **cabeçalho de uma execução**, com `execucao_id`, `serie_id`, `rede_versao` e proveniência `simulado` \| `ilustrativo`; a série fica em `SerieResultado` + `AmostraResultadoNo`/`AmostraResultadoLigacao`, com o vocabulário de colunas do replay; `run_simulation(cenario_id, limite_amostra) -> ResultadoSimulacao`; `motor_simulacao="WNTR 1.5.0 / EPANET 2.2"` (cap. 3 §3.3.14, §3.3.16-G) | DEC-045 | TCV-03 |
| g | `Cenario.rede_versao` (SHA-256 do `.inp`), `preparacao_base_id`, `limite_amostra`, `ocorrencia_id`/`hipotese_id`; `Cenario.status` + `em_execucao` e `falhou`; estado derivado `VisaoCenario.estado_resultado` (com `pendente_execucao`) no §5 (DEC-045, item 1); mapeamento `scenario.json` → `Cenario` (`id="net3-reference-v1"`, `status="simulado"`, `timestamp_referencia=instante_inicial_simulado`; cap. 3 §3.3.16-H) | DEC-045 | TCV-03 |
| h | `Ocorrencia`: `hipoteses_indistinguiveis: bool \| None`, `comparacao_id`, `informacoes_ausentes`, `recomendacoes: list[Recomendacao]`, `severidade`, `origem_deteccao`, `historico_status`; `Hipotese`: `evidencias_favor/contra`, `informacoes_ausentes`, `localizacao_ids`; `Evidencia`: `sensor_id`, `valor`, `unidade`, `desvio`, `referencia_desvio` opcionais e tipo `inspecao`; novas descrições de `confianca`/`score` | DEC-044 | TCV-05 |
| i | Subestrutura `TransicaoStatus` (lista append-only `Ocorrencia.historico_status`); `Inspecao.versao`, `Inspecao.substitui_id`; `Intervencao.motivo`, `ocorrencia_id`, `diametro_instalado_mm` | DEC-048 | TCV-05 (`TransicaoStatus`); TCV-06 (`Inspecao`, `Intervencao`) |
| j | `RecomendacaoSensor`: `sem_ganho`, `comparacao_id`, `delta_max_abs`, `unidade_delta`, `limiar`, `regra_id`, `limitacoes`, `dados_ausentes`, `modalidade`, `objetivo`; nova assinatura de `evaluate_virtual_sensor` (§5.2-B) | DEC-046 | TCV-09 |
| k | `AvaliacaoPrioridade`: `ajuste_incerteza`, `calibrado` (false no MVP), `consequencia_estimada`; exemplo AP-001 migrado | DEC-047 | TCV-08 |
| l | Tipos novos (lista completa no cap. 3 §3.3.16): `IntervaloTempo`, `Alerta`, `ComparacaoCenarios`, `ParecerTecnico`, `ResultadoDeteccao`, `RelatorioImportacao` (§5.1, com `total_sem_vinculo`), `RegistroRejeitado`, `ConflitoImportacao`, `RegistroSemVinculo`, `RegistroMapeamento`, `SerieResultado` e amostras | DEC-049, 042, 045, 039 | `IntervaloTempo`: TCV-02.a; `SerieResultado`, `ComparacaoCenarios`, `ParecerTecnico`: TCV-03; integração: TCV-04.b; `Alerta`: TCV-05; `ResultadoDeteccao`: TCV-10 |
| m | `AnalyticalTask.tipo` + `liberacao_replay`, `controle_replay` e `avaliacao_hipoteses` (DEC-044) | DEC-041, DEC-042, DEC-044 | TOP-01 (M2) |
| n | `AnalysisArtifact`: classificação de proveniência alinhada a `{real, simulado, sintetico, ilustrativo}` | DEC-033 | TOP-01 (M2) |
| o | Convenções de sinal (§1); unidades `%` (`qualidade_trace_pct`), `BRL` (`custo_estimado`), `m` (nível); valores de enum acentuados mantidos e documentados como strings exatas; IDs externos (Setor: string; Nó/Trecho: mapa) documentados como estão | DEC-034, C-40 | TCV-02.a |
| p | Exemplos: Alpha → `net3`; IDs narrativos → canônicos; OC-001 coerente com CEN-002 (AP-001 fica com o grupo k) | DEC-028, DEC-037 | TCV-07 |

     Os grupos m e n mudam a §5.4/§5.5 do contrato na TOP-01 (M2), antes do M3, porque a fila precisa dos tipos novos. É a única mudança de contrato fora de um passo TCV, feita com as mesmas regras (contrato + `src/domain/tarefas.py` + teste no mesmo commit, status "v2 aplicada (TOP-01)" na seção) e registrada no §6.
  3. **Aplicação.**
     - Num marco próprio, **antes** dos adaptadores da F01.
     - Inclui um teste de conformidade, `tests/test_contrato_modelos.py` (T00-13), que lê as tabelas de campos de `contracts/README.md`, respeita o status de versão de cada seção e compara com as dataclasses (nome, obrigatoriedade, nulabilidade e enum). Ele falha em qualquer divergência silenciosa (C-28).
     - Os 22 testes atuais precisam continuar verdes; só os fixtures recebem os campos obrigatórios novos.
  4. **Equivalência entre motores do contrato e serviços** (resolve C-33 na tarefa documental):

| Motor (§5.2) | Implementação | Módulo (em `implement/`) |
|---|---|---|
| A. `DiagnosticEngine` | `OccurrenceInvestigationService` (indistinguibilidade em `analysis/indistinguishability.py`) | `src/services/occurrence_investigation.py` |
| B. `ObservabilityEngine` | `SensorEvaluationService` | `src/services/sensor_evaluation.py` (+ `src/analysis/observability.py`) |
| C. `RiskEngine` | `PriorityCalculationService` + `PredictiveFailureModel` | `src/services/priority_service.py`, `src/analysis/predictive_models.py` |
| D. `LeakDetectionEngine` | `LeakDetectionService` (algoritmos em `analysis/leak_detection.py` e `analysis/leak_localization.py`) | `src/services/leak_detection_service.py` |
| E. `SimulationEngine` | `SimulationService` sobre o `WNTRSimulationAdapter` | `src/services/simulation_service.py`, `src/simulation/wntr_adapter.py` |
| F04/F08 `OccurrenceInvestigationService` | É o próprio motor A | `src/services/occurrence_investigation.py` |

     Os Protocolos ficam em `src/services/motores.py`; a tabela do cap. 2 §2.4 é a fonte desta equivalência.

- **Alternativas consideradas:**
  - Mudar o contrato aos poucos, feature a feature: gera várias rodadas de mudança e contraria a recomendação de uma proposta única.
  - Arquivo `contracts/v2/README.md` separado: duplica o contrato.
- **Consequências:**
  - As mudanças são aditivas, salvo o enum de `material_origem` e o de `AnalysisArtifact` (sem consumidores hoje).
  - O `DataStore` só amplia `_ENTITY_TYPES` (cap. 3 §3.3.18); a lógica não muda.
  - Specs e mocks são atualizados no mesmo marco.
- **Artefatos afetados:** `contracts/README.md` (inclui a §6 "Histórico de versões" e o status por seção), `contracts/replay-temporal.md`, `src/domain/models.py`, `tests/test_*`, `docs/dados.md`, specs F01–F10 (seções de contrato) e `mocks/README.md`.
- **Como reverter:** cada linha da tabela está ligada a uma DEC e a um passo. Se uma DEC for rejeitada, um commit de correção desfaz os campos do grupo dela (guiado pelo §9 do `PROJECT_STATE.md`), atualiza o status da seção e registra a reversão no §6. `git revert` só vale para o último passo, quando ele não tem dependentes (CT-01).

#### DEC-033 — Taxonomia: origem do valor × proveniência do conjunto × rótulo de UI

- **Chave:** `taxonomia-proveniencia`
- **Status:** Provisória — aguarda ratificação do PO (decisão do PO nº 8).
- **Contexto:** C-12, C-13.
  - `Leitura.origem` no contrato e no código: `medida, estimada, interpolada, default`.
  - `docs/dados.md:85-88`, `arquitetura.md:176` e o plano da F03 usam `medida, estimada, simulada, ilustrativa`, com `pendente`/`nao_verificada`.
  - Os artefatos usam `real, simulado, sintetico, estimado`.
  - O manifesto traz `source="simulado"` e `temporal_origin="demonstracao_sintetica"`; `implantacao.md:180` usa `fonte=mock`.
  - `ResultadoSimulacao` não tem proveniência.
  - A F01 fala em 5 dimensões; o RNF-003, em quatro.
- **Decisão:** três eixos independentes.

  **(a) Origem do valor** (método de obtenção do valor, não o canal): `Leitura.origem` ganha `simulada` (valor de motor hidráulico) e `medida` fica só para instrumento real (Etapa C); os atributos ganham a origem `modelo` (valor lido do `.inp`). "Ilustrativa" **não** é origem: é classe do conjunto (cap. 3 §3.6.1).

  **(b) Proveniência do conjunto ou artefato:**

| Valor | Quando |
|---|---|
| `real` | Medição de concessionária (Etapa C). Não ocorre no MVP. |
| `simulado` | Calculado pelo WNTR/EPANET a partir da Net3, sem dado sintético somado: replay e execuções da Tela 2. |
| `sintetico` | Produzido para demonstração: o modelo Net3 em si (`provenance.json`), o gerador determinístico de mocks (cadastro complementar, histórico, perfis de sensores e eventos sintéticos) e os eventos de vazamento da F10 (vazamentos sorteados, multiplicadores de demanda e ruído sintéticos), com as saídas do detector calibrado sobre eles. |
| `ilustrativo` | Resultado predefinido, sem cálculo WNTR identificável; só pela ação "Carregar Resultado Ilustrativo". |

  - Onde fica gravada: envelope `Proveniencia` (`classe`, `conjunto_id`, `lote_id`, `importado_em`, `gerado_por`), obrigatório em toda entidade de topo, mais a classificação de `AnalysisArtifact` (cap. 3 §3.3.2). Saídas de motores herdam a classe mais restritiva entre os dados consumidos (cap. 3 §3.6.2).
  - `temporal_origin="demonstracao_sintetica"` continua como metadado do eixo de tempo (datas de demonstração).
  - `Disponibilidade pendente` e `Validade nao_verificada` não são adotados: prevalecem os enums do contrato.

  **(c) Rótulo de UI**, derivado da classe e da `fonte` e definido em `src/ui/components/textos.py`:
  - `simulado` → "Simulado — Net3/WNTR";
  - `sintetico` com `fonte = net3_inp` (atributos lidos do `.inp`: diâmetro, extensão, cota, topologia) → "Modelo Net3 — exemplo EPANET", com o chip de origem "Modelo";
  - `sintetico` das demais fontes (mocks, registros da UI) → "Sintético — dado demonstrativo";
  - `sintetico` da F10 → "Experimental — eventos sintéticos" (+ "Não calibrado" no score);
  - `ilustrativo` → "Resultado Ilustrativo — Mock Demonstrativo";
  - `real` → "Medição real" (não usado no MVP).

  Assim o modelo Net3 e o mock nunca aparecem como a mesma coisa (DEC-015). A UI mostra a **origem** na quádrupla de qualidade ("Simulada · Disponível · Válida · Atual") e a **proveniência** uma vez, no selo do bloco; a proveniência não se repete na quádrupla (cap. 4 §4.2.3–§4.2.4).

  **Outras regras:**
  - Leituras derivadas do replay: `origem="simulada"`; `proveniencia.classe="simulado"`; `fonte="replay_net3"` (vocabulário controlado do cap. 3 §3.6.3); a preparação e o índice da amostra ficam em `preparacao_id` e `indice_amostra`.
  - A quádrupla do RNF-003 continua sendo de 4 dimensões. A "qualidade" da F01 é `qualidade_notas`/`qualidade_cadastro`, não uma quinta dimensão.
  - O `ValorComOrigem` do plano da F03 passa a ter `valor` (pode ser nulo), `unidade`, `origem` (enum de origem do campo) e `proveniencia`.
- **Alternativas consideradas:** manter `origem="medida"` para leituras simuladas, com a proveniência ao lado (versão inicial desta DEC). Trocada na consolidação: quem lesse só `origem` tomaria valor simulado por medido (AGENTS.md §2, regra 8). O CA-003 continua valendo, porque a origem registrada não muda por defasagem.
- **Consequências:** nenhum valor simulado ou sintético é apresentado como medição real (DEC-015). O CA-003 continua valendo, com o texto "a origem registrada (no MVP, `simulada`) permanece inalterada" (cap. 3 §3.6.4).
- **Artefatos afetados:** `contracts/README.md` §2.5, §2.11, §5.5; `src/domain/models.py`; `docs/dados.md` §1 (premissa 4) e §3.2; `docs/arquitetura.md` §3.3; plano da F03; `src/ui/components/textos.py`.
- **Como reverter:** os campos de proveniência são aditivos.

#### DEC-034 — Pressões negativas, faixa física e convenções de sinal

- **Chave:** `pressoes-negativas`
- **Status:** Provisória — aguarda ratificação do PO (decisão do PO nº 11).
- **Contexto:** C-15.
  - `arquitetura.md:160` define pressão ∈ [0, 150] mca; `dados.md:32`, "pressões não negativas".
  - `replay-temporal.md:31` determina "sem coerção".
  - O manifesto registra 8 amostras negativas no nó `10`, com mínimo −0,6586295366287231 mca em 169.200 s.
  - Demanda negativa nas fontes, 5.219 linhas de vazão negativa e perda de carga de até −29,47 m nas bombas.
- **Decisão:**
  1. Valores simulados **nunca** são cortados nem coagidos.
  2. **Validade para proveniência `simulado`:** pressão < 0 mca → `validade="suspeita"`, com `qualidade_notas="Pressão negativa em simulação por demanda (DDA/EPANET); valor do modelo preservado"`. Acima de 0, `valida`. Não há teto para dados simulados.
  3. A faixa de plausibilidade **[0, 150] mca vale só para proveniência `real`** (Etapa C): fora dela, `suspeita`.
  4. **Convenções de sinal** (contrato v2 §1):
     - `vazao_ls > 0` = sentido nó de montante → nó de jusante (node1 → node2 do `.inp`); negativo = sentido oposto, indicado na UI como "jusante → montante" com o valor original;
     - `perda_carga_m = H_montante − H_jusante`, assinada; negativa indica ganho de carga (bombas);
     - `demanda_ls > 0` = consumo; negativa = fornecimento (reservatórios e tanques).
  5. **UI e análises.** A pressão negativa aparece fora da escala de cor, com a legenda "< 0 mca · valor do modelo preservado". Os detectores (F10) trabalham com resíduos em relação à referência, então esse artefato do modelo não vira alarme sozinho.
- **Alternativas consideradas:**
  - Marcar como `invalida`: esconderia um artefato do modelo.
  - Cortar em 0: falsifica o dado.
  - Simular por pressão (PDD): mudaria a referência Net3 já preparada e verificada.
- **Consequências:** o CA-003 e o RNF-003 continuam coerentes, e o nó `10` aparece honestamente.
- **Artefatos afetados:** `contracts/README.md` §1, §2.11; `docs/arquitetura.md:160`; `docs/dados.md:32`; `implement/config/regras-v1.toml` (`[validacao_fisica]`, regra `validacao-fisica-v1`); serviço de ingestão do replay (DEC-041).
- **Como reverter:** mudar o parâmetro em `regras-v1.toml`.

#### DEC-035 — Fonte das leituras da Tela 1, "agora", linha do tempo e fuso

- **Chave:** `fonte-leituras-tela1`
- **Status:** Provisória — aguarda ratificação do PO (decisão do PO nº 9).
- **Contexto:** C-13.
  - `arquitetura.md:106` (11-01) diz que a Tela 1 é replay; `:318-321` (10-29), que lê `mocks/scada/leituras.json` com origem "medida".
  - O exemplo L-010 vem como "medida"/"scada_telemetria", o que contraria a DEC-015.
  - As datas dos mocks são de 2026-10-28 (−03:00), e o replay vai de 2026-11-01T00:00Z a 2026-11-08T00:00Z.
  - O "agora" não está definido.
  - O mock de S-001 transmite "a cada 15 min", contra amostras de 3.600 s no replay.
- **Decisão:**
  1. **As leituras da Tela 1 vêm só do replay** de `net3-reference-v1` (DEC-015/017).
     - Cada sensor do catálogo (DEC-037) fica ancorado num elemento Net3: pressão num nó → `pressao_mca` de `nodes.csv`; vazão numa ligação → `vazao_ls` de `links.csv`.
     - A `Leitura` da amostra *i* é criada na ingestão, quando a amostra é liberada (DEC-041), com `origem="simulada"`, `proveniencia.classe="simulado"`, `fonte="replay_net3"` e `timestamp=data_hora_simulada(i)`; amostra em lacuna do perfil gera `Leitura` com `valor=None` e `disponibilidade="indisponivel"`.
     - Os sensores **selecionados** do RNF-014 são os do catálogo com `virtual=false`.
     - Não há exceção: a F10 não troca a fonte da Tela 1 nem injeta eventos no replay (DEC-049, item 6).
  2. **"Agora"** = `data_hora_simulada` da amostra do cursor.
     - Antes do início, não há "agora" e a UI mostra "Reprodução não iniciada".
     - Depois de concluída, "agora" é a última amostra (168 h) e a UI informa que não há reinício automático.
     - Consultas e eventos com `timestamp` posterior ao "agora" não aparecem: não há futuro.
  3. **Mocks SCADA** fornecem só metadados (`mocks/scada/sensores.json`), **perfis de telemetria** em tempo simulado (`mocks/scada/perfil_telemetria.json`: lacunas por índice de amostra, aplicadas na ingestão) e casos de borda anteriores à data de referência (`scada/leituras_borda.json`, `scada/alarmes.json`). Exemplos (cap. 3 §3.8.6):
     - S-002, vazão no `T-149` (FX-04): última leitura de borda em 2026-10-31T00:00Z e lacuna nas amostras 0–168; o CA-004 aparece a partir do cursor 1, quando a idade passa de 24 h;
     - S-003, pressão no `N-127` (FX-06): lacunas **recorrentes** nas amostras 1–6, 49–54, 97–102 e 145–150; o CA-003 aparece nos cursores 3–6, 51–54, 99–102 e 147–150, ou seja, a cada 48 min de reprodução, e não só nos primeiros minutos (o roteiro de demonstração também pausa num desses cursores — TVAL-07).

     Fora do replay, o único valor sem simulação é **um valor sintético estimado**: a leitura de borda do S-002 (`L-S-002-M24`), com origem `estimada`, classe `sintetico` e nota de método ("valor da amostra 0, na mesma hora do dia, 24 h antes da janela simulada"). A nota aparece também no `mocks/README.md` e no popover da leitura. `mocks/scada/leituras.json` deixa de existir, e o exemplo L-010 é substituído por `L-S-003-000`.
  4. **Linha do tempo única.** Tudo fica ancorado na linha do replay. O histórico sintético (cadastro, falhas, intervenções) é anterior à data de referência `2026-11-01T00:00:00Z` (DEC-038). A cadência dos sensores é 1 amostra por hora simulada.
  5. **Fuso.**
     - Armazenamento e contrato: ISO 8601 com offset (no banco, `timestamptz` em UTC).
     - Exibição: **UTC**, com o rótulo "UTC · data de demonstração". Os padrões da Net3 são horas do modelo, e exibir em −03:00 deslocaria o pico diário em 3 h.
  6. A faixa "Modo demonstração — telemetria simulada" fica sempre visível na Tela 1 (SDD.md:80).
- **Alternativas consideradas:**
  - `mocks/scada/leituras.json` como fonte: contraria a DEC-015/017 e desconecta a linha do tempo.
  - Ruído sintético nas leituras: seria medição inventada; fica de fora.
- **Consequências:** CA-003 e CA-004 são demonstrados no próprio replay, e a Tela 1 nunca mostra o futuro.
- **Artefatos afetados:** `docs/arquitetura.md` §6.1; `mocks/README.md` §2–5; spec da F03; `src/services/simulated_telemetry.py` (TNET3-12); `mocks/scada/sensores.json` e `perfil_telemetria.json`.
- **Como reverter:** a ingestão é o único ponto de entrada das leituras, então trocar a fonte é uma mudança local.

#### DEC-036 — Limiares de atualidade e de comunicação (PND-005)

- **Chave:** `limiares-atualidade`
- **Status:** Provisória — aguarda ratificação do PO (decisão do PO nº 10; PND-005).
- **Contexto:** C-14. Os documentos citam 2 h para leitura desatualizada (PND-005 "Em Análise", arquitetura `:319`, contrato `leitura_max_2h`, validação `:47`) e 24 h sem comunicação (validação `:56`), mas não dizem se é tempo simulado ou real. Pela DEC-017, 1 h simulada = 60 s reais.
- **Decisão:**
  1. **Desatualizada** quando `agora_simulado − leitura.timestamp > 2 h` (estritamente maior).
  2. **`sem_comunicacao`** quando `agora_simulado − ultima_comunicacao > 24 h`.
  3. **`intermitente` e `desativado`** vêm só dos metadados do sensor; não são derivados. Nos demais casos, `ativo`.
  4. **Tempo de referência.** Tudo é medido em **tempo simulado**. Em tempo real, a 60×, qualquer leitura ficaria desatualizada em 2 minutos.
  5. **Versão da regra.** `atualidade_regra="leitura_max_2h"` e, para o status do sensor, `comunicacao_max_24h` (cap. 3 §3.7.4); cada análise grava `versao_regras="regras-v1"`. Parâmetros `[atualidade]` em `regras-v1.toml`.
  6. **Atualidade reavaliada na consulta.** O valor gravado vale só para `atualidade_avaliada_em`; o serviço de consulta reavalia a atualidade para o cursor corrente (cap. 3 §3.7.4).
  7. A PND-005 passa a "Resolvida provisoriamente (DEC-036)".
- **Alternativas consideradas:**
  - Tempo real: incompatível com a aceleração de 60×.
  - Gravar a atualidade na ingestão: ela fica obsoleta logo depois.
- **Consequências:** CA-003 e CA-004 ficam testáveis com relógio injetado.
- **Artefatos afetados:** `contracts/README.md` §2.5 (exemplo); `docs/pendencias.md` (PND-005); `regras-v1.toml`; `src/services/simulated_telemetry.py` e `src/services/alert_service.py`; `tests/test_atualidade.py`.
- **Como reverter:** mudar os parâmetros.

### Bloco D — Dados demonstrativos

#### DEC-037 — Catálogo único de fixtures ancorado na Net3

- **Chave:** `fixtures-catalogo`
- **Status:** Provisória — aguarda ratificação do PO (decisão do PO nº 5, parte fixtures; PND-019).
- **Contexto:** C-10, C-09, C-07. Os IDs e números das fixtures divergem entre `validacao.md` (10-29), specs, `mocks/README.md` (11-01) e contratos:
  - S-001 × S-003;
  - T-010 × T-004;
  - N-020 × N-010;
  - T-015 × T-003;
  - OS-999 × INT-999;
  - C-REF × CEN-001;
  - OC-001 incoerente com CEN-002.

  T-010, N-020, T-015, T-009, N-008 e V-02 não existem em lugar nenhum. Nenhum deles existe na Net3.
- **Decisão:**
  1. **Catálogo único** em `mocks/catalogo_fixtures.json` (entrada versionada, mantida à mão), com versão legível em `mocks/README.md`. O conteúdo normativo está no cap. 3 §3.5: 22 papéis `FX-01`…`FX-22`, cada um com elemento canônico Net3 (ou ID de registro), CA ou regra, critério verificado no WNTR/`reference-v1` e a tabela de migração dos IDs legados (§3.5.3). Depois de congelado o catálogo, `validacao.md`, specs e exemplos de contrato passam a citar os IDs canônicos.
  2. **Zona escolhida por simulação WNTR:** ramal industrial `N-141 → T-149 → N-143 → T-151 → N-15` (pontes do grafo). H1 = vazamento de 10 L/s no meio do `T-151` × H2 = +10 L/s de consumo no `N-15`: Δ = 0,9938 mca no `N-15` e ≤ 8×10⁻⁶ mca nos outros 96 nós, desde a amostra 0. O resultado vale para limiares de 0,1, 0,2 e 0,5 mca e não depende do horizonte do cursor.
  3. **Papéis principais por CA:**

| CA | Fixture(s) | Elemento |
|---|---|---|
| CA-002, CA-009 | FX-10 | `T-169` (material, ano e profundidade nulos; sem OS) |
| CA-003 | FX-06, FX-22 | S-003 no `N-127`, lacunas recorrentes nas amostras 1–6, 49–54, 97–102 e 145–150; `L-S-003-000` |
| CA-004 | FX-04 | S-002 (vazão) no `T-149`, sem comunicação |
| CA-005 | FX-17 | `OS-999` → `PIPE-XYZ` (quarentena) |
| CA-006 | FX-21 | `C-ALT-03` (desligar `B-335`), `pronto`, sem resultado |
| CA-007 | FX-20, FX-02, FX-03, FX-05 | `OCO-2026-001`; H1 no `T-151`, H2 no `N-15`; S-001 no `N-143` |
| CA-008 | FX-07 (sem ganho), FX-08 (com ganho) | `N-60` (isolado pelo River); `N-15` |
| CA-010 | FX-03 | `INSP-002`, acústica inconclusiva no `T-151` |
| CA-012 | FX-02, FX-14 | `N-15`, `B-335` |
| CA-013 | FX-15 | `INSP-003` no `T-247` |
| RNF-003, C-15 | FX-12 | S-006 no `N-10` (pressão simulada negativa) |

  4. **Conjunto de sensores** (os "selecionados" do RNF-014): S-001…S-006, congelados no catálogo (cap. 3 §3.8.6).
  5. **Evidência.** Os valores que justificam a escolha foram medidos no planejamento (cap. 3 §3.1) e são reverificados no produto pela tarefa TMOCK-05 (`tests/test_fixtures_wntr.py`, com o adaptador WNTR), com tolerância de 10⁻³ mca.
  6. **Testes sem IDs fixos.** Os testes resolvem as fixtures pelo papel (`fixture("FX-07")`, em `tests/apoio.py`), nunca por ID escrito à mão.
  7. **Visibilidade no tempo.** `OCO-2026-001` é aberta em 2026-10-30T09:00Z, a partir do relato `EV-001` (anterior à data de referência), e já aparece na amostra 0; nenhum registro mock fica depois da data de referência.
- **Alternativas consideradas:**
  - Manter os IDs narrativos como aliases no `id_mapping` (resolução recomendada do C-07): nomes duplicados. O vínculo narrativo → Net3 fica na tabela de migração do catálogo, como desvio de forma declarado na DEC-030 (item 7).
  - Escolher IDs sem simulação: seria inventar resultados (a escolha do cap. 3 foi medida no WNTR e é reverificada pela TMOCK-05).
  - Critérios calculados pelo gerador na hora da geração (versão inicial desta DEC): adiava a escolha e deixava os CAs sem elemento conhecido.
- **Consequências:** CA-007 e CA-008 ficam fisicamente verdadeiros na Net3, verificados pelo motor.
- **Artefatos afetados:** `mocks/catalogo_fixtures.json`, `mocks/README.md`, `docs/validacao.md` (CA-002..CA-013), exemplos de `contracts/README.md`, specs F03–F09 (§CA), `tests/apoio.py` (`fixture()`), `tests/test_fixtures_wntr.py` (TMOCK-05).
- **Como reverter:** trocar elementos do catálogo numa nova versão e reexecutar a TMOCK-05; os testes acompanham, porque resolvem pelo papel.

#### DEC-038 — Gerador determinístico de mock data

- **Chave:** `gerador-mocks`
- **Status:** Provisória — aguarda ratificação do PO (decisão do PO nº 26; PND-019).
- **Contexto:** C-43.
  - `mocks/README.md:21` diz que as bases serão geradas "na primeira tarefa da F01", mas nenhuma tarefa gera mocks.
  - T04-05 aponta para `mocks/ocorrencias/`, divergente da árvore planejada.
  - Não há arquivo de `EventoOperacional`.
  - `implantacao.md` §5.3 exige gerador determinístico com fonte, versão, semente, data de referência e regras/faixas, e o CA-022 cobra o mesmo.
- **Decisão:**
  1. **Ferramenta.** `implement/tools/gerar_mocks.py` + pacote auxiliar `implement/tools/mockgen/` (ferramenta, fora de `src/`), com parâmetros em `implement/config/gerador_mocks.toml`. Entradas: só `data/prepared/net3/topologia-v1/` (exportada pelo adaptador WNTR na TNET3-11, com IDs canônicos e unidades SI), `reference-v1` e o catálogo. O gerador **não importa `wntr`** nem lê o `.inp` (AGENTS.md §3, regra 4); o `test_mockgen_sem_import_wntr` garante isso por `ast`.
  2. **Parâmetros:**
     - `versao_gerador="aquagraph-mockgen@1.0.0"` (SemVer) e `conjunto_id="mocks-net3@1.0.0+s20261101"`;
     - `semente=20261101`;
     - `data_referencia="2026-11-01T00:00:00+00:00"` (início do replay);
     - `inicio_historico="2006-01-01T00:00:00+00:00"`;
     - `rede="Net3.inp sha256 ea3e825c…"`.
  3. **Volumes, faixas, lacunas e processos** — fonte única: cap. 3 §3.8.3–§3.8.6.
     - Cadastro das 117 tubulações por diâmetro e material, com anos por material; diâmetro e extensão vêm do `.inp`.
     - 14 lacunas deliberadas: as 9 originais, reancoradas em elementos Net3, e 5 novas.
     - Histórico de falhas por taxa λ dependente de material, extensão, idade, pressão média e diâmetro (≈ 166 falhas em 2006–2026 no experimento; contagens efetivas no manifesto), com verdade oculta: os atributos verdadeiros não são gravados.
     - Sensores S-001…S-006 com perfis de telemetria (lacunas do S-003 recorrentes, DEC-035); cenários `C-ALT-01..03`; `OCO-2026-001`, `INSP-002`, `INSP-003`, `EV-001` e `EV-002`.
     - Os **eventos operacionais derivados** das mudanças de `estado_codigo` (B-10, B-335 e T-330; 42 na semana) **não** são gerados aqui: o worker os cria ao liberar cada amostra (DEC-041), para não expor o futuro.
  4. **Regras:**
     - a idade é derivada da instalação e da data de referência;
     - nenhum evento antes da instalação;
     - nenhum fato depois da data de referência, exceto eventos roteirizados da demonstração, que só aparecem via cursor;
     - substituições não alteram o `Trecho` (DEC-048);
     - mesma semente → mesmos bytes;
     - todo registro tem `fonte` do vocabulário controlado (`mock_gis`, `mock_scada`, `mock_manutencao`, `mock_hidraulica`; cap. 3 §3.6.3) e `Proveniencia.classe="sintetico"` (`ilustrativo` no resultado ilustrativo), com `gerado_por="aquagraph-mockgen@1.0.0"`.
  5. **Saída** conforme o cap. 3 §3.8.3 (todo JSON no formato `{cabecalho, registros}`; `mocks/.gitattributes` com `-text`):
     - `manifest.json`: versão, semente, data de referência, entradas com hash, SHA-256 de cada arquivo, contagens, lacunas e limitações;
     - `mapeamento/id_mapping.json`;
     - `gis/setores.geojson`, `gis/nos.geojson`, `gis/trechos.geojson`;
     - `scada/sensores.json`, `scada/perfil_telemetria.json`, `scada/leituras_borda.json`, `scada/alarmes.json`;
     - `manutencao/ordens_servico.json`, `manutencao/relatos.json`, `manutencao/ocorrencias.json`, `manutencao/inspecoes.json`;
     - `hidraulica/cenarios.json`, `hidraulica/resultados_ilustrativos.json`.

     `catalogo_fixtures.json` é entrada mantida à mão (DEC-037).
  6. **Teste de reprodutibilidade.** `tests/test_gerador_mocks.py` gera em diretório temporário e compara os hashes com o manifesto versionado (CA-022).
- **Alternativas consideradas:**
  - JSON escrito à mão: incoerente e não reproduzível.
  - Aleatoriedade sem semente: não determinística.
- **Consequências:** desbloqueia T01-02..T01-05 (antes "bloqueadas por mocks concretos") e é a base sintética da F07 (DEC-047).
- **Artefatos afetados:** `implement/tools/gerar_mocks.py`, `implement/tools/mockgen/**`, `implement/config/gerador_mocks.toml`, `mocks/**`, `mocks/README.md`, T04-05 (caminho corrigido para `mocks/manutencao/ocorrencias.json`) e PND-019.
- **Como reverter:** mudar os parâmetros no TOML e gerar uma nova versão do gerador.

#### DEC-039 — Registros externos sem vínculo: quarentena

- **Chave:** `sem-vinculo`
- **Status:** Provisória — aguarda ratificação do PO (decisão do PO nº 24).
- **Contexto:** C-36.
  - A spec da F01 diz "sinalizar sem descartar" e também "rejeitar com motivo".
  - Ela pede `sem_vinculo=true` na entidade, mas o contrato exige FK válida (`:697`) e põe o órfão só em `registros_sem_vinculo` (`:1176`).
  - O exemplo de relatório (24/23/1) é ambíguo.
  - "Sem duplicatas" (F01) × o `DataStore` rejeita reenvio.
  - Datas: "UTC" (F01) × "com timezone" (contrato).
- **Decisão:**
  1. **Quarentena.** Registro cujo ID externo não tem mapeamento:
     - **não** vira entidade de domínio: as invariantes de FK e o `models.py` não mudam;
     - **não** é descartado: vai para a tabela/coleção `registros_sem_vinculo`.
  2. **`RegistroSemVinculo` (contrato v2; campos no cap. 3 §3.3.16-F):**
     - `id` (`SV-<lote>-<n>`), `lote_id`, `sistema`, `tipo_entidade_alvo`, `id_externo`, `motivo`, `registro_bruto` (JSON), `recebido_em`, `proveniencia`;
     - `estado_revisao ∈ {pendente, vinculado_manualmente, descartado_manualmente}`;
     - `revisado_por`, `revisado_em`, `justificativa_revisao`.
  3. **Contagens no relatório de importação** (§5.1):
     - `rejeitado` = inválido (schema ou unidade);
     - sem vínculo = em quarentena, em contagem própria (`total_sem_vinculo`);
     - exemplo do CA-005: 24 recebidos, 23 validados, 0 rejeitados, 1 em quarentena.
  4. **UI.** Painel secundário "Pendências de integração" na Tela 1, com o rótulo "Sem vínculo conhecido" (CA-005, item 4). Vincular manualmente exige criar um registro de mapeamento auditável (contrato §4, regra 3) e reimportar.
  5. **Regras correlatas da F01:**
     - **Idempotência por lote:** chave = `fonte` + SHA-256 do arquivo, verificada na camada de integração; reimportar não duplica. O `DataStore` continua rejeitando duplicatas.
     - **Datas:** ISO 8601 com timezone (contrato), normalizadas para UTC só na persistência.
- **Alternativas consideradas:**
  - Flag `sem_vinculo` na entidade: exige FK nulável e quebra as invariantes.
  - Só relatório: perde o registro, contrariando o CA-005 ("não é descartado", "acessível para auditoria").
- **Consequências:** o CA-005 fica atendido integralmente, sem associação forçada.
- **Artefatos afetados:** `contracts/README.md` §5.1 + entidades novas; `src/services/integration_service.py`; repositório de quarentena; spec da F01 (`:26`, `:49`, `:57`, `:58`); `tests/test_sem_vinculo.py`.
- **Como reverter:** a quarentena é aditiva. Para adotar a flag, migrar as linhas para entidades com FK nulável (exige mudança de contrato).

### Bloco E — Persistência e reprodução

#### DEC-040 — PostgreSQL como fonte canônica do estado operacional

- **Chave:** `persistencia-postgres`
- **Status:** Provisória — aguarda ratificação do PO. C-18 não pede decisão de produto, porque a DEC-013 e a DEC-018 já decidem; a ratificação é formal.
- **Contexto:** C-18.
  - A DEC-006 (JSON/`DataStore`) não tem nota de substituição, embora a DEC-013 diga que a altera.
  - RNF-004 fala em "processo local".
  - `arquitetura.md` (Princípio 2 e §7) e SDD §4 ("subprocesso controlado") estão defasados.
  - O `DataStore` não atualiza nem persiste.
- **Decisão:**
  1. **O que vai para o PostgreSQL** (fonte canônica do estado operacional):
     - replay: preparações, amostras, resultados, execuções, liberações e leituras derivadas;
     - `AnalyticalTask` e metadados de artefatos;
     - cenários, alterações e resultados de cenário;
     - ocorrências e transições, inspeções, intervenções e pareceres;
     - avaliações da F07, recomendações da F06 e detecções da F10;
     - lotes, quarentena e `id_mapping`.

     Tudo no schema `aquagraph` do banco `aquagraph_dev` local.
  2. **`DataStore` em memória** continua servindo para testes unitários e como área de validação na importação, sem persistência.
  3. **Acesso** por repositórios:
     - portas em `src/persistence/ports.py` (`Protocol`);
     - implementação `src/persistence/memory.py`, sobre o `DataStore`, para testes e AppTest;
     - implementação `src/persistence/postgres/` com SQLAlchemy Core + psycopg e SQL explícito para views, papéis e gatilhos;
     - migrações Alembic (DEC-027); entidades contratuais como versões append-only em JSONB (`entity_versions`; cap. 2 §2.6).
  4. **Papéis e privilégios:**
     - `aquagraph_dev`: dono, aplica migrações.
     - `aquagraph_worker`: DML nas tabelas operacionais; executa ticks e tarefas.
     - `aquagraph_prep`: importações (preparação Net3 e mocks).
     - `aquagraph_app`: `SELECT` só nas views operacionais; `INSERT` em tarefas e em versões de entidade **só dos tipos** `Cenario`, `Inspecao`, `Intervencao`, `Ocorrencia` e `ParecerTecnico`, imposto no banco por RLS em `entity_ids` e `entity_versions` (`FOR INSERT TO aquagraph_app WITH CHECK (tipo IN (…))`); assim nem a Tela 2 nem o assistente F09, que rodam no mesmo processo, conseguem gravar versão de `Trecho`, `No`, `Bomba`, `Sensor` ou `Leitura` (AGENTS.md §3.5); nenhum `UPDATE` (mudança de status = nova versão append-only); nenhum acesso às tabelas `hydraulic_*`. Matriz completa no cap. 2 §2.6.4.
     - Tabelas append-only (laudos, transições, pareceres, liberações) não recebem `UPDATE`/`DELETE` de nenhum papel de aplicação.
  5. **WNTR fora do Web App.** O WNTR roda num **processo filho reutilizável** do worker (`SubprocessExecutor`), com limite de tempo e reinício após timeout ou queda (`EpanetSimulator` em diretório temporário por execução); o Web App nunca importa `wntr` (cap. 2 §2.0, A6).
  6. **Artefatos grandes** (ex.: relatórios e métricas da F07 e da F10) ficam em `%LOCALAPPDATA%\AquaGraph\dados\artefatos\` (`AQUAGRAPH_DIR_DADOS`), fora do Git, em JSON/CSV, com hash e metadados em `AnalysisArtifact`. Nenhum modelo é serializado com `pickle`/`joblib` (DEC-047, item 12).
  7. **Notas e correções de documentos:**
     - DEC-006: nota "Substituída quanto à persistência operacional pela DEC-013, DEC-018 e DEC-040; `DataStore` mantido para testes" (§1.4).
     - RNF-004: "monólito modular numa só base de código; processos Web App, worker e agendador separados; sem microsserviços".
     - Correções em `arquitetura.md` (Princípio 2, §7: Camada 3 no MVP = PostgreSQL) e em SDD §4.
- **Alternativas consideradas:**
  - SQLite: o contrato do replay exige PostgreSQL, e o SQLite não tem papéis nem views com privilégio.
  - Arquivos JSON: sem transações nem concorrência.
- **Consequências:** atende RNF-009/010 e dá base às tarefas do replay e das features.
- **Artefatos afetados:** `src/persistence/**`, `implement/migrations/versions/0001_*.py` em diante, DEC-006 (nota), `docs/requirements.md` (RNF-004), `docs/arquitetura.md`, `docs/architecture/SDD.md` §4.
- **Como reverter:** os repositórios abstraem o armazenamento, e a implementação em memória continua disponível.

#### DEC-041 — Replay persistente (PND-017)

- **Chave:** `replay-persistente`
- **Status:** Provisória — aguarda ratificação do PO. C-17 e C-44 não pedem decisão de produto, salvo o enum de tarefa (DEC-032 m).
- **Contexto:** C-17, C-44.
  - Os nomes de coluna divergem entre `replay-temporal.md` §5–6 e `implantacao.md` §5.2.
  - `clock.py` não tem `started_at`/`revision`/`erro`, usa 60 s fixos e campos `init=False` sem API de reidratação.
  - O estado `falhou` existe, mas nada chega a ele.
  - "Consulta" é ambígua.
  - O hash do manifesto depende da plataforma (blob `331762ce…` × cópia `3e1df4b8…`, verificado).
  - O `AnalyticalTask` não tem tipo para liberação.
  - Não há spec nem tasks do replay; a PND-017 está aberta.
- **Decisão:**
  1. **Fonte normativa e vocabulário.** A fonte é `contracts/replay-temporal.md` (v1, 2026-11-01 20:49). Os nomes de tabelas e colunas dela, em inglês, são o **vocabulário único**. A v2 do arquivo ganha um glossário que mapeia os termos de `implantacao.md` §5.2:
     - `reproducao_id` → `replay_runs.id`;
     - `ultima_posicao_processada` → `cursor`;
     - `fator_aceleracao` → `acceleration`;
     - `frequencia_consulta` → `poll_interval_s`;
     - `instante_inicio_real` → `started_at`;
     - `passo_amostra` → `sample_step_s`;
     - `instante_inicial_simulado` → `simulated_start`;
     - `data_hora_simulada` → `hydraulic_samples.simulated_at`;
     - `disponibilizada_em` / `ingerida_em` / `analisada_em` → `available_at` / `ingested_at` / `analyzed_at`.

     "Consulta: 1 s real" é o intervalo de varredura do agendador, não uma consulta da UI.
  2. **Relógio único:** `clock_timestamp()` do PostgreSQL, lido dentro da transação do tick e válido para todos os processos. O `ReplayClock` continua sendo o núcleo puro, com os acréscimos aditivos `ReplayClock.reidratar(...)` e `falhar(...)` (cap. 2 §2.5.3); `acceleration`/`sample_step_s` vêm da execução, sem os 60 s fixos no código.
  3. **Tick como tarefa.**
     - O agendador (ciclo de 1 s) verifica as execuções em `executando`. Se o índice devido for maior que o cursor, registra uma `AnalyticalTask` `liberacao_replay` com `chave_idempotencia="replay:{id}:{indice_devido}"`.
     - O worker executa, **numa única transação**:
       1. `SELECT … FOR UPDATE` em `replay_runs`;
       2. recalcula o índice devido;
       3. insere as liberações contíguas (`available_at=now`);
       4. atualiza `cursor`, `active_elapsed_us`, `last_real_at` e `revision`.
     - Depois, faz a ingestão: leituras dos sensores do catálogo e eventos derivados das mudanças de estado de bombas e do by-pass (`ingested_at`; cap. 3 §3.8.6) e, quando a F10 existir, registro das tarefas `deteccao` (`analyzed_at` ao concluir; `null` enquanto não houver análise).
     - As tarefas leves do replay (`liberacao_replay`, `controle_replay`) rodam no laço principal do worker, antes das pesadas, que rodam no processo filho (cap. 2 §2.5.6).
     - Tick repetido não duplica nada, porque a PK é `(replay_id, sample_index)`.
  4. **Estados terminais.** A v2 do contrato do replay acrescenta o estado terminal **`encerrada`** aos cinco da v1 (`pendente`, `executando`, `pausada`, `concluida`, `falhou`), para que uma decisão do operador nunca apareça como falha.
     - **`encerrada`:** comando `encerrar` do operador (DEC-042). Na faixa, "Reprodução encerrada pelo operador"; severidade `informativo`, sem banner.
     - **`falhou`**, com `erro`:
       - (a) na partida: preparação com status ≠ `passed` ou hash da rede/manifesto divergente → a execução já nasce em `falhou`;
       - (b) 3 ticks seguidos com falha na mesma execução: exceção com rollback ou falha de dados persistente. O **relógio real que retrocede não conta** como falha: o worker registra o evento e pula o tick até `agora >= last_real_at` (cap. 2 §2.5.3), para que um ajuste de NTP não derrube a reprodução compartilhada;
       - (c) amostra liberada com linhas incompletas (falha de dados, não ausência de anomalia — CA-042).

     O cursor nunca recua. Não há retomada: recuperar ou recomeçar significa abrir uma **nova execução com novo ID** sobre a mesma preparação. Execuções encerradas ou que falharam ficam guardadas para auditoria.
  5. **Hash estável do manifesto.**
     - `manifest_sha256` = SHA-256 dos **bytes LF versionados**, calculado por `carregar_preparacao` sobre os bytes lidos com normalização CRLF→LF **em memória**. Dá `331762ce…` em qualquer checkout, inclusive nesta cópia CRLF (`3e1df4b8…` no disco), sem regravar nada.
     - A cópia de trabalho **nunca** é regravada pelo plano. Os manifestos já versionados (`reference-v1/manifest.json` e `reference/net3/validation/manifest.json`) **não** recebem `-text`: com o atributo, a cópia CRLF desta máquina passaria a aparecer modificada, e limpá-la exigiria `git checkout --`, que a coordenação (§11) e o AGENTS.md §2.5 proíbem sem autorização explícita. Se um dia for preciso regravar, só com autorização do usuário registrada no `PROJECT_STATE.md` e depois de conferir que `git diff --ignore-cr-at-eol -- <arquivo>` sai vazio.
     - Artefatos novos (`topologia-v1/`, `eventos-vazamento-v1/`, `mocks/`) nascem com LF e com `-text` em padrões que não alcançam os manifestos existentes.
     - `preparation.py` passa a gravar JSON com `newline="\n"`.
     - O importador confere o SHA-256 de cada CSV e do cenário listados no manifesto (já conferem: esses arquivos já têm `-text`).
  6. **Importação.** `implement/tools/importar_preparacao.py --preparacao data/prepared/net3/reference-v1`:
     - transacional, via `COPY`;
     - valida as contagens (169 amostras, 16.393 linhas de nó, 20.111 de ligação);
     - rejeita importação parcial e reimportação do mesmo ID (append-only).

     As diferenças de chaves entre manifestos (`seed` × `random_seed`…) ficam como estão: os artefatos são imutáveis, e o importador só lê o schema do manifesto de **preparação**.
  7. **Views** `v_amostras_liberadas`, `v_resultados_nos_liberados` e `v_resultados_ligacoes_liberados`:
     - fazem junção com `replay_releases` e expõem os IDs canônicos pela função SQL imutável `id_canonico(tipo, nativo)`, criada na própria 0001 (DEC-030, item 5);
     - o papel de app só tem `SELECT` nelas;
     - um teste confirma que nenhuma linha futura fica visível (como no `exp05`).
  8. **Spec.** Criar `docs/specs/F11-reproducao-temporal/` (spec, plan e tasks), rastreada a RF-016/CA-019 e RF-012/CA-021, mantendo o prefixo **TNET3**:
     - documentadas retroativamente: TNET3-01 (obtenção e validação do `.inp`), TNET3-02 (manifesto reprodutível, CA-017), TNET3-03 (preparação, CA-021), TNET3-04 (núcleo do relógio);
     - TNET3-05 em diante no backlog do plano: migração, importação, views/papéis, tick, agendador, controles (DEC-042), ingestão e integração com a Tela 1.
- **Alternativas consideradas:**
  - Tick direto no laço do worker, sem tarefa: mais simples, mas contraria `implantacao.md` §5.2 (agendador registra tarefa idempotente).
  - Tick disparado pela UI: proibido.
- **Consequências:** CA-019 verificável localmente com o PostgreSQL da DEC-026.
- **Artefatos afetados:**
  - `contracts/replay-temporal.md` (v2);
  - `src/replay/clock.py`, `src/replay/preparacao.py`;
  - `src/services/replay_service.py`, `src/services/simulated_telemetry.py`;
  - `src/persistence/postgres/replay.py`;
  - `src/tasks/handlers.py`, `src/tasks/worker.py`, `src/tasks/scheduler.py`;
  - `implement/migrations/versions/0001_replay_temporal.py`;
  - `implement/tools/importar_preparacao.py`;
  - os `.gitattributes`;
  - `src/simulation/preparation.py`;
  - `docs/specs/F11-reproducao-temporal/**`;
  - `docs/specs/README.md`;
  - matriz de `validacao.md`.
- **Como reverter:** o tick como tarefa pode ser trocado por um laço do worker que chame a mesma função.

#### DEC-042 — Controle do replay, perfis de acesso e severidade de alertas

- **Chave:** `controle-replay`
- **Status:** Provisória — aguarda ratificação do PO (decisão do PO nº 23).
- **Contexto:** C-35.
  - A DEC-017 prevê pausa e retomada explícitas.
  - A reprodução é compartilhada (`implantacao.md:168`).
  - Nenhuma tarefa trata dos controles nem do banner.
  - A severidade só existe em `EventoOperacional`; os mocks trazem `prioridade_investigacao=8.5`.
- **Decisão:**
  1. **Quem controla.** Só o **operador da demonstração**: o colaborador, no ambiente local; o PO, numa implantação futura.
     - Comandos: `iniciar` (nova execução para uma preparação), `pausar`, `retomar` e `encerrar` (leva a execução ao estado terminal `encerrada`, DEC-041; como há uma única execução ativa, é o caminho para um novo início antes do fim da série).
     - Não há "reiniciar" (novo início = novo ID), nem mudança de velocidade (60× fixo), nem salto no tempo.
  2. **Canais de controle:**
     - CLI `implement/tools/replay_ctl.py {iniciar|pausar|retomar|encerrar|status|listar} [--replay-id]`;
     - painel "Controle da demonstração" na UI, exibido **só** com `AQUAGRAPH_MODO_OPERADOR=1` na partida do servidor (padrão: desligado).

     Os dois canais apenas registram tarefas `controle_replay` (origem `interface`). O worker as executa dentro da transação do replay; a pausa processa o tick devido e congela o tempo. A UI nunca libera amostras.
  3. **Avaliadores: somente leitura.** Veem a faixa e o estado da reprodução, sem nenhum controle.
  4. **Uma única execução ativa (reprodução compartilhada)**, garantida por índice único parcial em `replay_runs` para os estados `pendente`, `executando` e `pausada` (cap. 2 §2.6.2).
  5. **Severidade e banner.**
     - Escala: o enum de `EventoOperacional.severidade` (`informativo < atencao < alerta < critico`).
     - O `AlertService` (F02) deriva entidades `Alerta` (contrato v2) das regras abaixo, versionadas em `[severidade]`:

| Fonte | Severidade |
|---|---|
| Sensor `sem_comunicacao` | `atencao` |
| Sensor `intermitente` | `informativo` |
| Sensor `desativado` | sem alerta (listado como inativo) |
| Leitura desatualizada | `informativo` |
| Pressão negativa simulada | `informativo` |
| Ocorrência | `Ocorrencia.severidade`: `alerta` na fixture; **`atencao` quando a origem é a detecção experimental da F10** (o mesmo teto da linha "Detecção experimental": uma detecção não calibrada nunca acende o banner); escolhida pelo operador quando manual |
| Evento operacional | `EventoOperacional.severidade`, **só** se ≥ `atencao` e se o evento ocorreu na última `janela_evento_operacional_h` (1 h simulada); eventos `informativo` (ex.: os 42 acionamentos de B-10, B-335 e T-330) não geram alerta e vão para a linha do tempo da aba Aprende |
| Leitura inválida | `alerta` |
| Detecção experimental (F10) sem ocorrência aberta | `atencao` (teto: nunca `critico`) |
| Reprodução em `falhou` | `critico` |
| Reprodução `encerrada` pelo operador | sem alerta; o estado aparece só na faixa (`informativo`) |

     - O banner só aparece quando há alerta ativo com severidade ≥ `alerta`: "N situação(ões) exige(m) atenção" + a maior severidade. Sem texto de probabilidade. O banner e as linhas de alerta e de ocorrência levam o **selo de proveniência** do item (ex.: `Sintético — dado demonstrativo` para a `OCO-2026-001`; `Experimental — eventos sintéticos` para origem F10). Um item de origem experimental nunca aparece sem esse selo.
     - O KPI "Alertas ativos" conta os alertas acima; como eventos `informativo` não viram alerta, ele não incha com operação rotineira.
     - `prioridade_investigacao` do mock é descartada.
- **Alternativas consideradas:**
  - Botões para todos: um avaliador poderia pausar a reprodução compartilhada.
  - Partida automática junto com o servidor: mudança de estado oculta, contrária às operações explícitas.
- **Consequências:** atende DEC-017, CA-019 e CA-004 sem dar controle a visitantes.
- **Artefatos afetados:** `implement/tools/replay_ctl.py`, `src/ui/components/replay_bar.py` (+ painel "Controle da demonstração"), `src/services/alert_service.py`, `regras-v1.toml` (`[severidade]`), contrato v2 (`Alerta`, `Ocorrencia.severidade`), spec da F02 (`status_comunicacao != "ativo"` substituído pela tabela acima), `tests/test_alert_service.py` (eventos `informativo` não viram alerta; detecção F10 nunca gera banner nem linha sem o selo `Experimental`; encerramento sem alerta).
- **Como reverter:** flag de ambiente e regras no TOML.

#### DEC-043 — Horizonte da referência visível na Tela 2

- **Chave:** `horizonte-tela2`
- **Status:** Provisória — aguarda ratificação do PO (decisão do PO nº 27).
- **Contexto:** C-45. `replay-temporal.md:78-81` e a spec F05 `:59-61` impõem os limites do cursor também na Tela 2; o SDD e a arquitetura falam em "referência completa".
- **Decisão:**
  1. **Referência na Tela 2** = amostras de 0 até o **cursor** da execução de contexto (a ativa ou a mais recente da preparação).
  2. **Cenários alternativos.** Cada execução usa as mesmas condições iniciais da referência e grava a série só até `limite_amostra` = cursor no momento da execução (a simulação truncada é idêntica à completa no trecho comum, verificado no cap. 3 §3.1; ≈0,15 s por execução). As comparações usam o horizonte comum, nunca além do cursor atual (`ComparacaoCenarios`, cap. 3 §3.3.16-C); para estender a comparação depois que o replay avança, executa-se de novo, gerando outro `ResultadoSimulacao`. Isso vale para tabelas, deltas no mapa, avaliação da F06 e indistinguibilidade da F04.
  3. **Rastreio.** O cenário registra `preparacao_base_id` e `limite_amostra`; a tarefa registra o `replay_id`. Resultados persistidos da F04/F06 registram o horizonte usado.
  4. **Bordas.**
     - Cursor −1: a Tela 2 permite editar cenários e mostra "Aguardando amostras liberadas — a comparação usa somente o período já reproduzido".
     - Reprodução concluída: horizonte 0..168.
  5. Parâmetro `[tela2] horizonte = "cursor"`.
- **Alternativas consideradas:**
  - Referência completa: vaza o futuro em relação à Tela 1.
  - Simular e gravar 168 h e expor até o cursor da consulta (versão inicial desta DEC): grava o futuro hipotético no banco; trocada na consolidação pela gravação até `limite_amostra`, que é o desenho dos caps. 2 e 3.
  - Simular a partir do estado no cursor (níveis de tanque no cursor): operacionalmente atraente, mas complexo; fica para depois.
- **Consequências:** a Tela 2 não revela o futuro (RNF-014), e as comparações crescem a cada nova execução, à medida que o replay avança.
- **Artefatos afetados:** `src/services/simulation_service.py`, `src/services/scenario_diff.py`, spec da F05 §4.4, `regras-v1.toml`.
- **Como reverter:** `horizonte = "completo"`.

### Bloco F — Funcionalidades

#### DEC-044 — F04: estruturas de investigação e indistinguibilidade calculada

- **Chave:** `f04-investigacao`
- **Status:** Provisória — aguarda ratificação do PO (decisão do PO nº 14).
- **Contexto:** C-21.
  - O plano da F04 (`:28-53`) define `Evidencia`/`Hipotese`/`Recomendacao` diferentes do contrato §2.7.
  - `confianca` e `score` são "probabilidade" no contrato, mas a F04 diz que as hipóteses **não** são probabilidades.
  - CA-007 exige `hipoteses_indistinguiveis`.
  - O plano diz que as hipóteses "não são geradas algoritmicamente", enquanto o RF-004 pede "teste de serviço".
  - Limiar: 0,1 mca no mock × "ruído dos sensores" no CA-007.
- **Decisão:**
  1. **Estruturas** (contrato v2, DEC-032 h):
     - `Hipotese.evidencias_favor/evidencias_contra/informacoes_ausentes: list[str]`;
     - `Evidencia` com campos opcionais `sensor_id`, `valor`, `unidade`, `desvio` e `referencia_desvio`;
     - o enum `Evidencia.tipo` ganha `inspecao` (laudos da F08) e mapeia os valores da spec (`leitura_anomala` → `leitura`; `evento_operacional` → `evento`; `informacao_ausente` não é evidência e vai para `informacoes_ausentes`);
     - `Ocorrencia.recomendacoes: list[Recomendacao{tipo ∈ {investigar_simulador, inspecao_campo, adicionar_medicao}, descricao, evidencias_suporte, limitacoes, informacoes_ausentes, parametros}]` (cap. 3 §3.3.11).

     O `OccurrenceDetail` do plano é a própria `Ocorrencia` v2 com as referências resolvidas.
  2. **Semântica:**
     - `Hipotese.confianca` = "suporte relativo não calibrado (0–1)". A UI **não** a exibe nem ordena por ela; as hipóteses aparecem em ordem estável, por ID.
     - `TrechoCandidato.score` = "pontuação relativa não calibrada". **Quando há score**, ordena os candidatos, exibidos como posição (1º, 2º…) com o selo "Não calibrado". **Quando todos os scores são nulos** (caso da `OCO-2026-001`, cujos candidatos vêm do catálogo), os candidatos aparecem em ordem de ID com o rótulo "Lista não ordenada", nunca como 1º/2º.
     - Só as descrições do contrato mudam; os nomes ficam.
  3. **Indistinguibilidade calculada** por `OccurrenceInvestigationService.assess_hypotheses(ocorrencia_id)` (motor A, `DiagnosticEngine`), com o algoritmo em `src/analysis/indistinguishability.py` e o resultado gravado como `ComparacaoCenarios` (`comparacao_id` na ocorrência):
     - **Quem dispara e quando.** Uma tarefa `avaliacao_hipoteses` (handler novo, DEC-032 grupo m), com `chave_idempotencia = "hipoteses:{ocorrencia_id}:{min(limite_amostra)}"`. Ela é enfileirada automaticamente ao fim de cada tarefa `simulacao` de cenário ligado a uma hipótese (`Cenario.hipotese_id`) e pela ação explícita "Reavaliar Hipóteses". Calcula a comparação em [0, min(limite_amostra_i, cursor)] e grava a `ComparacaoCenarios` e uma nova versão da ocorrência. Nada é gravado durante a renderização: a UI só lê `hipoteses_indistinguiveis` e, quando é `null`, mostra "Não avaliado — execute os cenários das hipóteses".
     - Para cada par de hipóteses com `cenarios_associados`, calcula Δ_s = max_t |X_h1(t,s) − X_h2(t,s)| em cada sensor existente, ativo e não virtual *s*, com t ∈ [0, cursor] (DEC-043). Com o cursor em −1 não há horizonte: a tarefa termina sem gravar e a ocorrência continua "não avaliada".
     - O par é **indistinguível** se Δ_s < limiar em **todos** os sensores. Limiares em `[discriminacao]`, compartilhados com a F06: pressão **0,2 mca**, vazão **1,0 L/s**.
     - `hipoteses_indistinguiveis = true` se houver pelo menos um par nessa condição; o serviço lista os pares, e `null` significa "não avaliado".
     - Quando verdadeiro, a ocorrência recebe as recomendações `adicionar_medicao` (→ F06) e `investigar_simulador`, com o texto "Hipóteses indistinguíveis com a instrumentação atual" (DEC-051).
  4. **Origem das hipóteses no MVP:** catálogo de fixtures (`OCO-2026-001`) ou candidatos da F10. Nenhum texto é gerado livremente.
  5. **Origem da detecção.** Novo `Ocorrencia.origem_deteccao ∈ {automatica, manual, campo}` (telemetria conta como `automatica`). `fonte` continua livre. A linguagem é de investigação, nunca "provável vazamento".
- **Alternativas consideradas:**
  - Flag vinda do mock (plano F04): não satisfaz o teste de serviço do RF-004.
  - Pontuação bayesiana: probabilidade não calibrada, fora do escopo.
- **Consequências:** o CA-007 é verificado pelo motor na Net3 (FX-20: H1 no `T-151`, H2 no `N-15`).
- **Artefatos afetados:** `contracts/README.md` §2.7, §5.2-A, §5.4 (`avaliacao_hipoteses`); `src/analysis/indistinguishability.py`; `src/services/occurrence_investigation.py`; `src/tasks/handlers.py` (`avaliacao_hipoteses`); `src/services/network_query.py`; `src/ui/components/occurrence_investigator.py`; plano e tasks da F04; `tests/test_indistinguishable.py`.
- **Como reverter:** limiares no TOML; o cálculo fica isolado no `DiagnosticEngine`.

#### DEC-045 — F05: estado pendente, ações, execução, interfaces e parecer

- **Chave:** `f05-cenarios`
- **Status:** Provisória — aguarda ratificação do PO (decisão do PO nº 15).
- **Contexto:** C-22, C-16.
  - Não existe estado "pendente" em `Cenario.status`.
  - As ações divergem entre o CA-006 e a F05.
  - Parecer técnico sem entidade.
  - Três interfaces diferentes (`execute_or_load`, `execute_scenario`, `run_simulation`).
  - Adaptadores sobrepostos (T01-05 × T05-02 × `prepare_reference`).
  - Síncrono × worker; payload de "Investigar no simulador" indefinido; ciclo F04 ↔ F05.
- **Decisão:**
  1. **"Pendente" é derivado, não gravado.** `SimulationService.scenario_view(cenario_id).estado_resultado ∈ {pendente_execucao, em_execucao, falhou, simulado, ilustrativo}`:
     - `pendente_execucao`: `status ∈ {rascunho, pronto}`, sem resultado e sem tarefa ativa;
     - `em_execucao`: tarefa pendente ou executando;
     - `falhou`: a última tarefa falhou (mensagem visível);
     - `simulado`: há resultado `simulado` (rótulo de UI "Calculado — Net3/WNTR");
     - `ilustrativo`: só há resultado `ilustrativo`.

     `Cenario.status` ganha `em_execucao` e `falhou` (máquina de estados no cap. 3 §3.3.13-M); "pendente" continua derivado. A UI mostra "Resultado Pendente de Execução" sem zeros (CA-006).

     O estado **entra no contrato v2**: `VisaoCenario` (`cenario_id`, `estado_resultado`, `tarefa_id`, `mensagem`) passa a ser tipo de serviço do §5, com o enum acima (cap. 3 §3.3.17).

     **Desvio da resolução recomendada (C-22), só de forma.** A recomendação pedia "estado 'pendente de execução' no contrato v2" sem dizer se gravado ou derivado. Aqui ele é valor **derivado** de `VisaoCenario.estado_resultado` e **não** um valor de `Cenario.status`. Justificativa: um status gravado precisaria de reconciliação a cada resultado ou tarefa, e um resultado ilustrativo não muda o status (o cenário segue pendente de execução real). Custo de reversão **baixo**: acrescentar `pendente_execucao` ao enum de `Cenario.status` é mudança MINOR, num único passo TCV. Listado na PND-020.
  2. **Ações:**
     - "Executar Simulação": sempre disponível para alterações suportadas;
     - "Carregar Resultado Ilustrativo": só quando existe resultado ilustrativo para o cenário em `mocks/hidraulica/resultados_ilustrativos.json`, e sempre com o selo.
  3. **Execução.**
     - Tarefa persistente `simulacao` (origem `interface`), executada pelo worker, no processo filho, via `SimulationService.run_simulation(cenario_id, limite_amostra)` sobre o `WNTRSimulationAdapter`.
     - Limites: `timeout_s=120` e `limite_tentativas=2`, só para erros transitórios. Não convergência ou parâmetros inválidos → `falhou` com mensagem descritiva, sem nova tentativa.
     - Enquanto a tarefa estiver em execução, a UI acompanha com `st.fragment(run_every=2)`.
     - Testes unitários usam `[simulacao] modo="sincrono"`.
  4. **Interfaces unificadas:**
     - `SimulationEngine.run_simulation(cenario_id, limite_amostra) -> ResultadoSimulacao` (cabeçalho da execução + `SerieResultado`; cap. 3 §3.3.17), implementado por `SimulationService` (`src/services/simulation_service.py`) sobre o `WNTRSimulationAdapter`;
     - o carregamento do modelo e a conversão de unidades são compartilhados com `prepare_reference` (refatorados para `src/simulation/extracao.py`; cap. 2 §2.2.3);
     - `SimulationService`: `create_alternative_scenario(...)`, `request_execution(cenario_id) -> AnalyticalTask`, `scenario_view(cenario_id)`, `compare_scenarios(cenario_ids, horizonte) -> ComparacaoCenarios`, `load_illustrative(...)` e `save_technical_opinion(...)` (assinaturas no cap. 2 §2.5.5);
     - `AlteracaoCenario` = `Alteracao` do contrato;
     - o T01-05 (JSON) fica restrito a cenários mock e resultados ilustrativos.
  5. **Comparação** (`src/services/scenario_diff.py`):
     - ΔP(t) = P_alt − P_ref (mca) nos nós e ΔQ(t) = Q_alt − Q_ref (L/s) nas ligações;
     - variação percentual = 100·Δ/|ref| só quando |ref| ≥ 0,1; senão, "—";
     - resumo por elemento: max|Δ| no horizonte (DEC-043) e valor no cursor;
     - mapa com escala divergente centrada em 0; curvas da referência em linha contínua e da alternativa tracejada;
     - tolerância nos testes: 1e-6.
  6. **Parecer técnico.** Nova entidade append-only `ParecerTecnico` (cap. 3 §3.3.16-D: `cenario_ids` ≥ 1, `comparacao_id`, `ocorrencia_id`, `conclusoes`, `limitacoes`, `autor`, `criado_em`, `versao`, `substitui_id`), escrita pelo operador; nada é gerado automaticamente.
  7. **"Investigar no Simulador" (da F04).**
     - Payload (cap. 3 §3.3.13): `{ocorrencia_id, hipotese_ids, trechos_candidatos, limite_amostra}`, só IDs e o cursor, sem valores hidráulicos; guardado em `st.session_state["contexto_investigacao"]`, com o query param `?ocorrencia=<id>` para link direto.
     - A Tela 2 **reabre** os `cenarios_associados` que a hipótese já tem (na `OCO-2026-001`, `C-ALT-01` para H1 e `C-ALT-02` para H2), para não duplicar cenários nem desligar a Tela 2 da comparação da F04. Só para hipótese **sem** cenário associado ela cria um **rascunho**, preenchido a partir de `Hipotese.localizacao_ids` (vazamento → `trecho/vazamento_ls`; consumo → `no/demanda_adicional_ls`), com a magnitude em branco e nunca executado automaticamente.
     - Cenário executado com `hipotese_id` dispara, ao fim da tarefa `simulacao`, a `avaliacao_hipoteses` da ocorrência (DEC-044, item 3).
     - T04-04 depende de T05-05; a F05 não depende da F04 (a semente é opcional), então não há ciclo.
  8. **Isolamento (CA-020).** Resultados da Tela 2 ficam em tabelas próprias (`scenario_runs`, `scenario_node_results`, `scenario_link_results`), sem acesso de escrita às tabelas do replay, às leituras ou aos alertas.
- **Alternativas consideradas:**
  - Execução síncrona na UI (≈0,15 s): mais simples, mas perde rastreio e não atende o CA-043.
  - Valor novo `pendente_execucao` no enum de `Cenario.status` (leitura literal da resolução recomendada do C-22): desnecessário, porque o estado é derivado; desvio de forma declarado no item 1.
- **Consequências:** Etapa B (WNTR real nos cenários) com distinção clara entre calculado e ilustrativo.
- **Artefatos afetados:** `src/simulation/wntr_adapter.py`, `src/simulation/extracao.py`, `src/simulation/preparation.py` (refatoração sem mudar a saída: testes de hash), `src/services/simulation_service.py`, `src/services/scenario_diff.py`, `src/ui/pages/` (Tela 2), plano e tasks da F05, `tests/test_scenario_pending.py`.
- **Como reverter:** `[simulacao] modo`. As interfaces ficam estáveis atrás de `SimulationEngine`.

#### DEC-046 — F06: limiares, estatística, múltiplos cenários e ActiveSensing

- **Chave:** `f06-sensores`
- **Status:** Provisória — aguarda ratificação do PO (decisão do PO nº 16).
- **Contexto:** C-23.
  - Limiar: 0,5 mca no plano × 0,2 no CA-008 × 0,1 no mock.
  - A assinatura só aceita `node_id`, embora a spec permita trecho e ΔQ.
  - Estatística temporal e agregação para mais de 2 cenários indefinidas; a base também (mocks × Net3).
  - RF-011/CA-016 → T06-08 inexistente.
- **Decisão:**
  1. **Base:** resultados Net3/WNTR dos cenários comparados (F05), no horizonte da DEC-043.
  2. **Limiares** em `[discriminacao]`, compartilhados com a F04: pressão **0,2 mca** (CA-008 canônico; substitui o 0,5 do plano), vazão **1,0 L/s**.
  3. **Estatística:** Δ_par = max_t |X_a(t) − X_b(t)| no ponto candidato (pressão no nó; vazão na ligação).
  4. **Dois ou mais cenários.** Avaliam-se todos os pares *P*.
     - *D_exist* = pares já discriminados por algum sensor existente;
     - *D_novo* = pares discriminados pelo ponto candidato;
     - `ganho_observabilidade = |D_novo \ D_exist| / |P \ D_exist|`, ou 0 se não sobrar par a discriminar (justificativa: "pares já discriminados pela instrumentação atual");
     - `sem_ganho = (ganho == 0)`.
  5. **Assinatura** (§5.2-B v2; cap. 3 §3.3.17): `evaluate_virtual_sensor(localizacao_id, tipo_sensor: Literal["pressao","vazao"], cenario_ids, horizonte: IntervaloTempo) -> RecomendacaoSensor`, com ≥ 2 cenários. Pressão → nó; vazão → trecho.
  6. **Saída:**
     - `tipo_recomendacao="instalacao"`;
     - `prioridade`: `alta` se ganho ≥ 0,5 (`[f06] prioridade_alta_min`); `media` se 0 < ganho < 0,5; `baixa` se `sem_ganho`;
     - `justificativa` com a frase canônica do CA-008 quando `sem_ganho`;
     - `limitacoes` (ex.: "Acústica fora do cálculo no MVP"; "Sem ruído instrumental modelado; o limiar representa a resolução do instrumento");
     - `dados_ausentes`.
  7. **Física intocada.** O sensor virtual nunca altera a hidráulica (T06-06).
  8. **RF-011/CA-016 entram no escopo** como as últimas tarefas da F06:
     - T06-07: `modalidade ∈ {investigacao, planejamento}` e `objetivo ∈ {discriminacao, cobertura}` na recomendação; o modo planejamento ranqueia candidatos sobre um conjunto de cenários;
     - T06-08: teste de independência — a seleção é feita no conjunto A e o ganho relatado é avaliado num conjunto B disjunto.

     Se o marco estourar, T06-07/08 são as primeiras a serem adiadas, com registro.
- **Alternativas consideradas:**
  - Limiar de 0,5 mca: contradiz o CA-008.
  - Média de |Δ|: dilui diferenças transitórias.
- **Consequências:** o CA-008 é verificado com a FX-07 (`N-60`) e o caso positivo com a FX-08 (`N-15`).
- **Artefatos afetados:** `src/services/sensor_evaluation.py`; contrato v2 (§2.12, §5.2-B); plano e tasks da F06 (+T06-07/08); `docs/validacao.md` (CA-008, CA-016); `tests/test_sensor_no_gain.py`, `tests/test_virtual_sensor_invariance.py`.
- **Como reverter:** parâmetros no TOML.

#### DEC-047 — F07: modelo preditivo sobre base sintética, não validado

- **Chave:** `f07-modelo`
- **Status:** Provisória — aguarda ratificação do PO (decisão do PO nº 12). A **PND-011 continua aberta quanto à elegibilidade da base real**; a parte "registrar decisão sobre dependência scikit-learn" fica decidida provisoriamente aqui e na DEC-027 (§1.6).
- **Contexto:** C-19 (bloqueante).
  - A DEC-008 (Aceita) prevê Random Forest e análise de sobrevivência, com horizonte de 12 meses, divisão temporal e explicabilidade, e cita o scikit-learn.
  - `produto.md` §4.C e Regra 4 ("regra aberta") e `arquitetura.md` §7 ("fórmula ponderada") são anteriores.
  - Indefinidos: fórmula do ajuste de incerteza (DEC-014 não define), mapeamento score → categoria → faixas, texto do selo, consequência, base e data T, SHAP.
  - Idade: "ano corrente" × "data de referência"; x5 "vizinhança" × DEC-008; evento de falha sem marcador.
- **Decisão:**
  1. **Abordagem.** A DEC-008 prevalece, e os textos antigos são conciliados como "propensão não calibrada, explicável e auditável".
     - Modelo: `RandomForestClassifier` (scikit-learn 1.9.1) com `random_state=20261101`, `n_estimators=300`, `min_samples_leaf=5`, `class_weight="balanced"` (`[f07]`).
     - **Análise de sobrevivência não entra no MVP**: a DEC-008 fica atendida em parte, e a pendência é registrada (PND-022).
  2. **Base sintética** do gerador (DEC-038): 117 tubulações (bombas excluídas), falhas de 2006-01-01 até a data de referência (exclusive), pelo processo do cap. 3 §3.8.5.
     - `dataset_id="net3-falhas-sinteticas-v1@<sha256 do manifesto de mocks>"`;
     - `modelo_id="f07-rf-sintetico-v1"`;
     - `fonte="modelo_demonstrativo_nao_validado"`.
  3. **Divisão temporal**, com data de referência **R = 2026-11-01T00:00Z** e corte **T = 2025-11-01T00:00Z**:
     - **treino:** cortes anuais c ∈ {2015-11-01, …, 2024-11-01}; atributos com dados < c; rótulo = falha em [c, c+12 m), sempre com c+12 m ≤ T;
     - **teste:** atributos em T (dados < T); rótulo em [T, T+12 m);
     - **exibição:** atributos em R, com o modelo treinado só com rótulos ≤ T.

     Novo treino só pela tarefa versionada `treinamento`.
  4. **Atributos** (DEC-008):
     - material (one-hot, incluindo `desconhecido`);
     - idade = ano(c) − `ano_instalacao`;
     - `diametro_mm`, `extensao_m`;
     - número de intervenções anteriores **no próprio trecho** (sem vizinhança, como na DEC-008);
     - pressão média = média de (P_montante + P_jusante)/2 na simulação de referência. É uma **propriedade do modelo hidráulico**, de proveniência `simulado`, e não uma observação posterior a R.
  5. **Imputação conservadora**: nunca reduz o risco (quantis em `[f07]`: `imputacao_idade_quantil`, `imputacao_diametro_quantil`, `imputacao_extensao_quantil`, `imputacao_historico_quantil`).
     - idade ausente → P75 das idades observadas;
     - diâmetro ausente → P25;
     - extensão ausente → mediana;
     - material ausente → categoria `desconhecido`;
     - histórico indisponível → P75 das contagens.
  6. **Saída:**
     - `propensao_falha_12m` = `predict_proba` (não calibrada; `calibrado=false`);
     - `ajuste_incerteza = min(0,30; 0,10 × n_ausentes)`, contando material, ano de instalação, diâmetro, extensão e histórico; material com origem `estimativa` não conta como ausente;
     - `score_prioridade = min(1; propensão + ajuste_incerteza)`.
     - **Categoria por posição** entre as 117 tubulações:

| Faixa do ranking | Categoria |
|---|---|
| 10% do topo | `critica` |
| próximos 15% | `alta` |
| próximos 25% | `media` |
| próximos 25% | `baixa` |
| 25% finais | `insignificante` |

     - **Piso:** com `incerteza_cadastral ∈ {alta, indeterminada}`, a categoria é no mínimo `media`. É isso que garante o CA-009.
     - **`incerteza_cadastral`**, justificada por `fatores_ausentes`:
       - 0 ausentes → `baixa`;
       - 1 ausente, ou material estimado → `media`;
       - 2 ou mais → `alta`;
       - trecho sem nenhum registro cadastral no mock GIS → `indeterminada`.
     - `validade_ate = data_avaliacao + 30 dias`.
  7. **Explicabilidade** sem SHAP:
     - global: `feature_importances_`;
     - local: ablação — contribuição_j = p(x) − p(x com o atributo j trocado pela mediana ou moda da população), gravada em `fatores`;
     - mais `fatores_ausentes` e o `ajuste_incerteza` exposto.
  8. **Consequência estimada** (campo v2), por quantis de |Q| médio da simulação de referência: ≥ P75 → `alta`; ≥ P50 → `media`; abaixo → `baixa`; sem dado → `indeterminada` (quantis em `[f07]`: `consequencia_quantil_alta`, `consequencia_quantil_media`). **Não** entra no score: nenhum produto de risco é inventado.
  9. **Evento de falha** (definição do cap. 3 §3.3.12): propriedade derivada `Intervencao.evento_falha`, verdadeira quando `motivo ∈ {rompimento, vazamento}` **e** `tipo ∈ {reparo_pontual, substituicao_trecho}`, com o campo novo `Intervencao.motivo` do contrato v2 (DEC-032, grupo i). É assim que o gerador produz o histórico (cap. 3 §3.8.5: cada falha vira OS `reparo_pontual` com motivo `vazamento` ou `rompimento`, sem `Inspecao` nem `Ocorrencia`). O vínculo `Inspecao` → `Ocorrencia` é opcional e não entra na definição; exigi-lo deixaria a base de treino sem nenhum rótulo. A T07-09 testa que as contagens de eventos de treino e de teste batem com as do manifesto de mocks (no experimento de planejamento: 157 antes de T e 9 no ano de teste; a verificar no gerador).
  10. **Exibição na Tela 1.** A fila é exibida, não ocultada:
      - selo permanente "Modelo demonstrativo — histórico sintético, não validado em rede real";
      - selo de incerteza por linha (DEC-051);
      - faixas no mapa "Alta" (`critica`/`alta`), "Média" e "Baixa" (`baixa`/`insignificante`), com hachura "Incerteza alta";
      - propensão com 2 casas decimais, rotulada "não calibrada"; sem "%", sem R$, sem "99%".
  11. **Avaliação no teste** [T, T+12 m): ROC AUC, precisão@10%, recall@10% e Brier (descritivo), comparados com um ranking só por idade. Relatório `implement/reports/f07-avaliacao-sintetica.md` com o aviso "sintético — não valida desempenho real".
  12. **Execução:** tarefas `treinamento` (manual) e `priorizacao` (diária e sob demanda) no worker. **Nenhum modelo é serializado** (sem `pickle` nem `joblib`, que é baseado em pickle). O treino é determinístico (`random_state` fixo) e barato (117 tubulações × 10 cortes), então:
      - a `treinamento` grava em JSON, no diretório de artefatos e com hash em `AnalysisArtifact`, só os parâmetros, o `dataset_id` (hash do manifesto de mocks), as importâncias, as métricas e o hash das importâncias;
      - a `priorizacao` reconstrói o modelo a partir do **mesmo** dataset versionado e dos mesmos parâmetros e confere o hash das importâncias com o do artefato antes de pontuar; se divergir, falha com mensagem, sem pontuar.

      Isso não é retreino automático (agents/README.md): nenhum dado novo entra no modelo; a reconstrução reproduz o artefato registrado.
- **Alternativas consideradas:**
  - Fórmula ponderada (`produto.md`): contraria a DEC-008, que é Aceita.
  - Ocultar a fila até a PND-011: o usuário incluiu a F07 no escopo.
  - SHAP: dependência extra.
  - Sobrevivência com `scipy.stats`: adiada.
- **Consequências:** a F07 é demonstrável, honesta (não validada) e auditável. CA-009 é verificado com a FX-10 (`T-169`).
- **Artefatos afetados:** `src/analysis/predictive_models.py`, `src/services/priority_service.py`, `regras-v1.toml` (`[f07]`), contrato v2 §2.13 e §5.2-C, spec/plan/tasks da F07, `docs/produto.md` §4.C/Regra 4, `docs/arquitetura.md` §7, PND-011/022, `tests/test_priority_incomplete.py`, `tests/test_priority_explain.py`, e `agents/README.md` (Fronteira F07, `:152`, que hoje condiciona o Random Forest a "dados históricos elegíveis" e proíbe tratar mocks como evidência de desempenho), com a nota: "Provisoriamente (DEC-047): RF treinado em base sintética rotulada, sem dados elegíveis; as métricas não são evidência de desempenho".
- **Como reverter:** parâmetros no TOML; o modelo pode ser trocado atrás da interface `PredictiveFailureModel`.

#### DEC-048 — F08: enums canônicos, transições, justificativa e versões de laudo

- **Chave:** `f08-estados`
- **Status:** Provisória — aguarda ratificação do PO (decisão do PO nº 13).
- **Contexto:** C-20.
  - As specs F02/F04/F08 usam `detectada`; o contrato e o código, `aberta`.
  - O resultado da inspeção e o tipo de reparo divergem entre spec e contrato.
  - Transições incompletas; justificativa sem campo; laudo sem versão.
  - `OccurrenceInvestigationService` não está definido.
  - "Atualiza cadastro" (arquitetura `:288`) × "só histórico" (spec).
- **Decisão:**
  1. **Os enums do contrato** (implementados e testados) **são canônicos.** Tabela de equivalência a partir das specs:
     - `detectada` → `aberta`;
     - `confirmado` → `vazamento_confirmado` | `ruptura_confirmada` (o operador escolhe);
     - `nao_encontrado` → `normal`;
     - `inconclusivo` → `inconclusivo`;
     - `outro_problema` → `anomalia_detectada`;
     - `reabilitacao` → `revestimento`.
  2. **Transições** (módulo `src/domain/ocorrencia_transicoes.py`):

| De | Gatilho | Para | Exigência |
|---|---|---|---|
| `aberta` | operador inicia a investigação, ou primeira inspeção registrada | `em_investigacao` | — |
| `aberta` / `em_investigacao` | inspeção `vazamento_confirmado` ou `ruptura_confirmada` | `confirmada` | — |
| `confirmada` | intervenção `reparo_pontual`, `substituicao_trecho` ou `revestimento` com status `concluida` | `resolvida` | `timestamp_resolucao = data_fim` |
| `aberta` / `em_investigacao` | inspeção `normal` | `descartada` | justificativa obrigatória (≥ 10 caracteres, `[f08] justificativa_min_caracteres`) |
| `aberta` / `em_investigacao` | inspeção `inconclusivo` | `em_investigacao` | recomendação de método alternativo (CA-010) |
| `aberta` / `em_investigacao` | inspeção `anomalia_detectada` | `em_investigacao` | recomendação "registrar nova ocorrência para o problema encontrado" |
| `resolvida`, `descartada` | — | (terminais; sem reabertura) | nova ocorrência, se necessário |

  3. **Histórico append-only.** Toda transição acrescenta uma `TransicaoStatus` (`de`, `para`, `em`, `por`, `justificativa`, `inspecao_id`, `intervencao_id`) à lista `Ocorrencia.historico_status`, gravada como nova versão da ocorrência (cap. 3 §3.3.11). O status corrente é a última transição.
  4. **Laudos imutáveis.** Uma correção cria **nova** `Inspecao` com `versao = n+1` e `substitui_id`. O `PipeDetail` mostra a versão vigente, com acesso às anteriores.
  5. **Cadastro: só histórico.** A `Intervencao` é acrescentada (com `material_utilizado` e `diametro_instalado_mm`); o `Trecho` não é sobrescrito no MVP. Corrige `arquitetura.md:288`.
  6. **Serviços.** `FieldResultService` (`src/services/field_result_service.py`) cuida de registros e transições. O `OccurrenceInvestigationService` da F08 é o motor A (`src/services/occurrence_investigation.py`; cap. 2 §2.4).
  7. **Recomendação após inconclusivo** (`src/services/inspection_suggestion.py`) sai de uma tabela por `tipo_inspecao`. Acústica → "Recomenda-se reagendamento em período noturno ou realização de correlação acústica." (DEC-051).
  8. Inspeção sem ocorrência é permitida (`ocorrencia_id` nulo) e não gera transição.
- **Alternativas consideradas:**
  - Enums das specs: quebrariam um contrato implementado e testado.
  - Atualizar o status no lugar, sem histórico: viola "laudos preservados".
- **Consequências:** CA-010 e o ciclo Detecta → Aprende (T08-07) ficam testáveis.
- **Artefatos afetados:** contrato v2 (§2.7–2.9 + `TransicaoStatus`), specs e planos F02/F04/F08, `src/domain/ocorrencia_transicoes.py`, `src/services/field_result_service.py`, `src/services/inspection_suggestion.py`, `tests/test_inspection_inconclusive.py`, `tests/test_full_cycle.py`.
- **Como reverter:** a tabela de transições fica num único módulo.

#### DEC-049 — F10: experimental, baseline de regras e eventos de vazamento independentes

- **Chave:** `f10-escopo`
- **Status:** Provisória — aguarda ratificação do PO (decisão do PO nº 18).
- **Contexto:** C-25.
  - O SDD põe a F10 em escopo; roadmap e coordenação, não ("bloqueada por dados").
  - `ResultadoDeteccao`/`IntervaloTempo` não estão definidos.
  - T10-01 está pendente.
  - O RF só entra "após dependência e dataset elegível" (plano `:15`).
  - A decisão 6 do usuário inclui a F10 experimental.
- **Decisão:**
  1. **Escopo.** A F10 entra **como experimental**, depois de F01–F08 e da infraestrutura local:
     - T10-01, T10-02, T10-04, T10-06 e T10-07 seguem o plano;
     - T10-03 (candidato RF) e T10-05 só depois de existir o conjunto de eventos independentes, no mesmo marco, por último, com o scikit-learn já aprovado (DEC-027).
  2. **Definições da T10-01:**
     - unidade de análise = setor `net3` × amostra horária;
     - janela = **6 amostras** (6 h simuladas);
     - entradas = leituras **liberadas** dos sensores do catálogo (RNF-014) + a série de referência no mesmo índice;
     - rótulos = existência de evento de vazamento ativo na janela, usados só na avaliação, nunca na inferência.
  3. **Eventos independentes** (especificação completa no cap. 3 §3.8.8).
     - 60 simulações independentes de 168 h (45 com vazamento + 15 de controle), com `semente_eventos=20261102`: nó de vazamento sorteado entre 85 junções elegíveis, vazão constante U(2, 15) L/s a partir de um início sorteado, variabilidade diária de demanda e ruído de medição sintéticos e rotulados.
     - **Classe `sintetico`** (DEC-033): o conjunto, os rótulos e todo `ResultadoDeteccao` herdam essa classe, porque os eventos, os multiplicadores e o ruído são sintéticos e o detector é calibrado sobre eles (`gerado_por = "gerar_eventos_f10@<versão>"`). Selo de UI: "Experimental — eventos sintéticos" (+ "Não calibrado" no score).
     - Divisão **por evento** 36/12/12 (60/20/20, treino/validação/teste), sem janelas compartilhadas (CA-014).
     - Versionados em `implement/data/prepared/net3/eventos-vazamento-v1/`: `manifest.json`, `eventos.csv`, `series_sensores.csv` (só os sensores do catálogo; 60.840 linhas) e `rotulos.csv` (acesso restrito ao código de avaliação).
     - Gerados por `implement/tools/gerar_eventos_f10.py` (T10-08).
  4. **Baseline (T10-02).**
     - Resíduo r_s(t) = X_s(t) − X_ref,s(t) por sensor.
     - **Alerta** quando |r_s| > k·σ_s por ≥ m amostras consecutivas, com **k = 3** e **m = 2**. σ_s é estimado em janelas sem evento da validação, com piso igual à resolução (0,2 mca / 1,0 L/s).
     - `score = max_s |r_s|/(k·σ_s)`, limitado a [0, 1], com `score_calibrado=false`.
  5. **Localização (T10-04).**
     - Assinaturas de sensibilidade: uma simulação WNTR por elemento candidato com vazamento de referência (opção do cap. 3 §3.8.8: 85 junções elegíveis × 5 L/s), decidida na T10-04.
     - Similaridade = cosseno entre o resíduo observado e a assinatura, na janela.
     - Retorna os **5** melhores candidatos com similaridade ≥ **0,5**.
     - "Evidência insuficiente" quando a melhor fica abaixo de 0,5 ou quando a diferença entre as duas primeiras é < **0,05**. Nesse caso, os candidatos são devolvidos como região, sem pretensão de ordem.
     - `TrechoCandidato.score` = similaridade (não calibrada).
  6. **Integração.**
     - `ResultadoDeteccao` (contrato v2) com `alerta=true` cria uma `Ocorrencia` (`origem_deteccao="automatica"`, **`severidade="atencao"`**, o teto da detecção experimental, DEC-042) com os candidatos e o selo "Experimental — eventos sintéticos", e o fluxo segue na F04. Uma detecção experimental nunca acende o banner (que exige ≥ `alerta`).
     - Roda como tarefa `deteccao` por amostra liberada (DEC-041).
     - **A F10 fica fora da fonte da Tela 1** (DEC-035 sem exceção): o detector roda sobre as janelas liberadas do replay de `reference-v1`, cujo resíduo é nulo por construção (as leituras são a própria série de referência, sem ruído); por isso essa execução é só verificação de sanidade, não evidência de falso alarme. A demonstração da detecção e da localização usa o **painel experimental** sobre a divisão de teste dos eventos sintéticos (T10-07): o operador escolhe um evento de teste e vê o alarme por janela e os candidatos. Não há preparação de demonstração com evento injetado no replay.
     - **Falso alarme:** taxa de falsos alarmes por 24 h medida nos eventos de **controle** da divisão de teste (com ruído sintético) e nas janelas anteriores ao início de cada vazamento de teste; o relatório registra a taxa, sem exigir zero.
  7. **Avaliação** (CA-014/015): precisão, recall, F1, falsos alarmes por 24 h e acerto@5 na localização, no conjunto de teste, baseline × RF. Relatório `implement/reports/f10-avaliacao-experimental.md` com o aviso "experimental — Net3 simulada; não representa rede real".
  8. Configuração `[f10] habilitado = false` até o marco da F10.
- **Alternativas consideradas:**
  - Excluir a F10: o usuário a incluiu como experimental.
  - Só RF: precisa do conjunto de eventos, e o plano manda fazer o baseline antes.
- **Consequências:** o ciclo Detecta → Localiza ganha uma demonstração honesta, sem probabilidade calibrada (CA-015, RNF-006).
- **Artefatos afetados:** `src/analysis/leak_detection.py`, `src/analysis/leak_localization.py`, `implement/tools/gerar_eventos_f10.py`, `implement/data/prepared/net3/eventos-vazamento-v1/` (manifesto com classe `sintetico`), contrato v2 (`ResultadoDeteccao`; o `IntervaloTempo` já entra na TCV-02.a), spec/plan/tasks da F10 (colunas padronizadas), `src/ui/components/detection_panel.py` (painel experimental sobre a divisão de teste), `tests/test_detection_split.py` (falsos alarmes nos controles; herança da classe `sintetico`), `tests/test_localization_uncertainty.py`.
- **Como reverter:** `habilitado=false`; os módulos da F10 são isolados.

#### DEC-050 — F09: incremento opcional final, endpoint configurável e allowlist

- **Chave:** `f09-escopo`
- **Status:**
  - Item 2 (instalar o Ollama nesta máquina só com nova confirmação): Decisão do usuário/colaborador (decisão 3).
  - Item 1 (escopo: F09 por último e opcional) e itens 3–8: Provisória — aguarda ratificação do PO (decisão do PO nº 17); o item 1 foi adotado pela decisão 3 do usuário.
- **Contexto:** C-24.
  - O status da F09 diverge (Pós-MVP × MVP).
  - Endpoint `localhost:11434` (DEC-010) × Tailscale (DEC-013).
  - Quem chama o modelo diverge: o worker (diagrama) ou o Web App (`deployment.md`).
  - As permissões divergem: só leitura + rascunho (contrato §5.3) × "registrar tarefa/simulação" (RF-013, `deployment.md`).
  - Textos e links divergentes; CA-018 → T09-07 inexistente.
- **Decisão:**
  1. **Por último e opcional.** A F09 é o **último** incremento, depois da F10 e dos artefatos de implantação. O núcleo nunca depende dela (DEC-011).
  2. **Instalação.** Ollama + `nemotron-3-nano:4b` (~2,8–2,9 GB) só serão instalados nesta máquina com **nova confirmação explícita do usuário** naquele momento. Até lá, a F09 é implementada e testada com `FakeLLMClient` e pelo caminho de indisponibilidade (CA-011).
  3. **Endpoint configurável:**
     - `AQUAGRAPH_OLLAMA_URL` (padrão `http://127.0.0.1:11434`);
     - `AQUAGRAPH_OLLAMA_MODELO` (padrão `nemotron-3-nano:4b`);
     - `AQUAGRAPH_OLLAMA_TIMEOUT_S` (padrão 30);
     - concorrência 1 (lock no processo).

     **Interruptor único:** `[f09] habilitado` em `regras-v1.toml` é o padrão (`false`); a variável `AQUAGRAPH_ASSISTENTE_HABILITADO` (0/1), quando definida, o sobrepõe. As variáveis `AQUAGRAPH_OLLAMA_*` sobrepõem os demais campos de `[f09]`. Nenhum outro nome liga o assistente.

     Em produção (futuro): endereço Tailscale + token em cabeçalho, lido do ambiente. Agora só existe o ponto de configuração.
  4. **Quem chama:** só o serviço do lado do servidor (`src/assistant/service.py`), dentro do processo do Streamlit. O navegador nunca chama o modelo. HTTP via `urllib.request` (`POST /api/chat` com ferramentas), sem dependência nova.
  5. **Permissões** = allowlist do contrato §5.3:
     - `buscar_trecho`, `buscar_leituras` e `buscar_ocorrencia`: só leitura, pelos serviços de consulta, respeitando o cursor;
     - `preparar_cenario_rascunho`: cria um `Cenario` com status `rascunho`, que **não é executado**.

     **Proibidos:** executar simulação, registrar tarefa, encerrar ocorrência, comandos e cálculo de pressão. A origem `assistente` de `AnalyticalTask` não é usada no MVP. Os argumentos são validados: IDs canônicos e intervalo ≤ cursor.
  6. **Injeção de prompt.** Dados de campo vão como blocos citados e marcados como dados (CA-013).
  7. **Textos:** "Assistente indisponível no momento"; ações "Investigar no Simulador" (`abrir_tela_2`) e "Solicitar Inspeção de Campo" (`abrir_modal_inspecao`) (DEC-051).
  8. **Rastreio.** Os requisitos da spec F09 passam a incluir RF-013 e RNF-008. O CA-011 passa a RF-013/RNF-004. Cria-se a T09-07 (teste de allowlist, status e fallback; CA-018).
- **Alternativas consideradas:**
  - Cliente Python `ollama`: dependência extra.
  - Chamada direta do navegador: expõe o endpoint.
  - Assistente registrando tarefas: amplia permissões sem necessidade no MVP.
- **Consequências:** a F09 é demonstrável sem instalar nada (fake) e segura quando instalada.
- **Artefatos afetados:** `src/assistant/**`, `src/ui/components/chat_panel.py`, spec/plan/tasks e `deployment.md` da F09, `contracts/README.md` §5.3 (exemplo `setor_id=net3`), `regras-v1.toml` (`[f09]`).
- **Como reverter:** `[f09] habilitado=false`, que é o padrão até a instalação.

### Bloco G — Interface e escopo

#### DEC-051 — Textos canônicos de UI e nomes das telas

- **Chave:** `textos-ui`
- **Status:** Provisória — aguarda ratificação do PO (decisão do PO nº 21; resolve também o C-29).
- **Contexto:**
  - C-38: há textos divergentes para CA-006, CA-009, CA-011, ilustrativo e nulos.
  - C-29: as telas aparecem como "Monitoramento e Diagnóstico"/"Simulação e Planejamento" (10-29) e como "Monitoramento Operacional"/"Simulação e Testes" (DEC-015, 11-01).
- **Decisão:**
  - Módulo único **`src/ui/components/textos.py`**, com constantes. Os CAs citam essas strings exatas e os testes (`AppTest`) as conferem.
  - pt-BR, vírgula decimal e unidade separada por espaço (ex.: "42,4 mca").
  - Inicial maiúscula em cada palavra só em botões e selos.

| Caso | Texto canônico | Origem escolhida |
|---|---|---|
| Nome da Tela 1 | Monitoramento Operacional | DEC-015 |
| Nome da Tela 2 | Simulação e Testes | DEC-015 |
| Faixa de modo | Modo demonstração — telemetria simulada | SDD §5.1 |
| Rótulo do mapa | Esquema da rede Net3 — sem localização geográfica | DEC-029 |
| CA-006 estado | Resultado Pendente de Execução | `validacao.md` (CA canônico) |
| CA-006 ações | Executar Simulação · Carregar Resultado Ilustrativo | `validacao.md` |
| Ilustrativo | Resultado Ilustrativo — Mock Demonstrativo | spec F05 |
| Simulado / modelo / sintético | Simulado — Net3/WNTR · Modelo Net3 — exemplo EPANET (atributos do `.inp`; chip "Modelo") · Sintético — dado demonstrativo (mocks e registros da UI) | DEC-033 |
| Selo F10 | Experimental — eventos sintéticos · Não calibrado | DEC-049 |
| CA-009 selo (`alta`) | Incerteza Alta — Dados Insuficientes | `validacao.md` (alinha com o enum da DEC-014) |
| Selo (`indeterminada` / `media`) | Incerteza Indeterminada — Dados Insuficientes · Incerteza Média | derivado |
| Selo do modelo F07 | Modelo demonstrativo — histórico sintético, não validado em rede real | DEC-047 |
| CA-007 | Hipóteses indistinguíveis com a instrumentação atual | `validacao.md` |
| Candidatos sem score | Lista não ordenada | DEC-044 |
| F04 não avaliada | Não avaliado — execute os cenários das hipóteses | DEC-044 |
| CA-008 | A instalação de sensor neste nó não melhora a discriminação entre as hipóteses investigadas | `validacao.md` |
| CA-010 | Recomenda-se reagendamento em período noturno ou realização de correlação acústica. | spec F08 |
| CA-011 | Assistente indisponível no momento | `validacao.md` |
| CA-005 | Sem vínculo conhecido | `validacao.md` |
| Nulos com origem explícita "desconhecida" (`material_origem`, `elevacao_origem`) | Desconhecido | CA-002 |
| Outros nulos cadastrais (ano, profundidade, diâmetro, extensão) | Não informado | CA-002 |
| Velocidade de bomba (grandeza de tubulação sem sentido para a entidade `Bomba`) | Não se aplica | DEC-031 |
| Ações F04 | Investigar no Simulador · Solicitar Inspeção de Campo · Adicionar Medição | F04 + contrato §5.3 |
| Ações F05/F08 | Criar Cenário Alternativo · Registrar Resultado de Campo | specs F05/F08 |
| Estados da reprodução | Reprodução não iniciada · Reprodução em andamento · Reprodução pausada · Reprodução concluída — sem reinício automático · Reprodução encerrada pelo operador · Reprodução interrompida por falha | DEC-041/042 |
| Estados vazios | Nenhum sensor neste setor · Sem leituras disponíveis · Dados hidráulicos não disponíveis · Sem evidências disponíveis para análise | specs F02–F04 |

- **Acréscimos incorporados na consolidação:** os textos marcados (+) no cap. 4 §4.7 (cabeçalho da Tela 2, chips de estado de cenário, tarefa, sensor e ocorrência, severidades, falha de dados, velocidade, formato do instante, ações extras, F04 sem candidatos, F10 insuficiente e mapa indisponível) passam a fazer parte desta DEC.
- **Alternativas consideradas:** cada componente definir suas próprias strings, o que mantém a divergência.
- **Consequências:** os CAs ficam testáveis por igualdade exata de string.
- **Artefatos afetados:** `src/ui/components/textos.py`; `docs/validacao.md` (CA-006, CA-009, CA-011); specs F05, F07 e F09; `docs/implantacao.md` §2 (mensagem do assistente); `docs/roadmap.md` (`ILUSTRATIVO`); `docs/produto.md`, `docs/arquitetura.md` e SDD (nomes das telas).
- **Como reverter:** trocar as constantes num único arquivo.

#### DEC-052 — Imagem de referência como inspiração não normativa

- **Chave:** `referencia-visual`
- **Status:** Provisória — aguarda ratificação do PO (decisão do PO nº 22), adotada pela decisão 5 do usuário.
- **Contexto:** C-34.
  - `docs/design/frontend-reference.png` é na verdade um JPEG de 1705×933, e nenhum documento o cita.
  - A imagem mostra Ribeirão Preto, mapa "ao vivo", 9 setores, "86% prob. de vazamento", seca/enchentes, clima, "+4,8 p.p." etc.
  - Esse conteúdo contraria a DEC-016, `produto.md` §6, o CA-015/RNF-006 e a Net3 sem CRS.
- **Decisão:**
  1. A imagem é **inspiração não normativa**, só de layout e tema.
  2. **Mantém-se:**
     - tema escuro (azul-marinho com acento ciano);
     - barra lateral com **2 itens** (Tela 1 e Tela 2, nomes da DEC-051);
     - cards com borda esquerda de severidade;
     - mapa como protagonista, com painel de detalhes à direita;
     - tooltip com linha de proveniência;
     - fontes de dados num único popover "Fontes de dados" no rodapé, com o texto "Rede: Net3 (WNTR 1.5.0) · Resultados: simulados (EPANET 2.2) · Cadastro complementar: sintético · Telemetria: simulada (reprodução)"; não se repetem na barra lateral nem na legenda do mapa;
     - cabeçalho com o instante simulado;
     - faixa do ciclo "Detecta → Localiza → Investiga → Prioriza → Aprende" (opcional).
  3. **Descarta-se:**
     - cidade real ("Ribeirão Preto — SP") e mapa-base OSM;
     - "ao vivo";
     - métricas sem lastro: km, ligações, habitantes, 9 setores, "cobertura 68%", "+4,8 p.p.";
     - módulos de seca/enchentes e clima (Open-Meteo, temperatura);
     - qualquer probabilidade (camada "Probabilidade de vazamento", "86%");
     - avatar e notificações;
     - rosa-dos-ventos e escala em km;
     - botão "Iniciar Demo" para avaliadores;
     - tagline não documentada.
  4. **Regras de qualidade:**
     - contraste de texto ≥ 4,5:1 (WCAG AA);
     - severidade nunca só por cor (ícone + texto);
     - nenhum número decorativo — "sem informação desnecessária".
  5. Um `docs/design/README.md` registra esta DEC e o formato real do arquivo, que não é renomeado.
- **Alternativas consideradas:** tratar a imagem como normativa, o que importaria conteúdo proibido.
- **Consequências:** a UI fica limpa e coerente com as regras epistêmicas.
- **Artefatos afetados:** `docs/design/README.md` (novo), `implement/.streamlit/config.toml` (tema), `src/ui/**`.
- **Como reverter:** revisar a lista de elementos mantidos e descartados.

#### DEC-053 — Escopo de "finalizar", artefatos de implantação e autenticação

- **Chave:** `escopo-final-implantacao`
- **Status:** Provisória — aguarda ratificação do PO (decisão do PO nº 25) em todos os itens: escopo de "finalizar" (item 1), artefatos de implantação (item 2), autenticação do Web App (item 3) e limites (item 4), adotados pelas decisões 4 e 6 do usuário. O item 4 restringe e vale de qualquer forma: nada é implantado sem autorização (AGENTS.md §2.12).
- **Contexto:** C-41, C-42.
  - AGENTS.md §2.12 proíbe deploy sem autorização.
  - PND-012/013/014 estão abertas.
  - O roadmap §4 manda implementar a infraestrutura "antes ou em paralelo", mas a coordenação marca "Bloqueada por PND-012–014", misturando infraestrutura local com VPS.
  - Os critérios CA-047..CA-054 dependem da VPS.
  - Não há especificação de autenticação do Web App público.
- **Decisão:**
  1. **"Finalizar" é:**
     - (a) Etapa A completa: F01–F08 com Tela 1 e Tela 2;
     - (b) Etapa B: WNTR real nos cenários da Tela 2, com distinção visual entre calculado e ilustrativo;
     - (c) infraestrutura local: PostgreSQL dev, worker, agendador e replay persistente (F11/TNET3);
     - (d) F10 experimental;
     - (e) F09 opcional no fim (DEC-050);
     - (f) **preparação, sem execução**, da implantação.

     **Fora:** a Etapa C (dados reais, PND-004) e a execução da implantação. Os critérios CA-047..CA-054 que dependem de VPS terminam como `Planejado — depende de autorização`.
  2. **Artefatos de implantação** em `deploy/` (raiz do repositório; o contexto de build é a raiz, porque usa `implement/` e `mocks/`):
     - `Dockerfile` (`python:3.12-slim`, instalação por `implement/requirements-lock.txt`);
     - `docker-compose.yml`: serviços `postgres:17`, `migrate` (Alembic, execução única), `web` (Streamlit), `worker`, `agendador` e `caddy` (só o `caddy` publica portas). Escrito **em sintaxe JSON**, que é YAML válido e que o Compose aceita (a verificar quando houver Docker), para que o `test_deploy_artifacts.py` o leia com `json.loads`, sem PyYAML (nenhuma dependência nova);
     - `Caddyfile` (HTTPS + `basic_auth`);
     - `.env.example` (sem segredos);
     - `backup/pg_dump.ps1` e `backup/pg_dump.sh`, mais `backup/restaurar.*`;
     - `README-implantacao.md`: runbook com provisionamento, Tailscale para o Ollama, backups, teste de restauração e checklist CA-047..CA-054;
     - `tailscale/README.md`: ACL restrita VPS → notebook:11434 (CA-047).

     Validação possível aqui: só revisão estática, porque não há Docker. Tudo marcado como "não executado; não verificado em VPS".
  3. **Autenticação do Web App público** (C-41):
     - **Caddy `basic_auth`** (hash bcrypt via variável de ambiente) na frente do Streamlit, que fica só na rede interna;
     - avaliadores em modo somente leitura (DEC-042);
     - localmente, bind em `127.0.0.1` sem autenticação;
     - login nativo do Streamlit (`st.login`, OIDC) não é adotado, porque exige provedor de identidade.
  4. **Só com autorização do PO:** VPS, domínio, provedor, Tailscale, backups externos e qualquer execução de deploy (PND-012/013/014 continuam abertas; DEC-013 continua "Aceita como planejada; não executada").
- **Alternativas consideradas:**
  - Executar a implantação agora: não autorizado.
  - Acesso público aberto, só leitura e sem autenticação: risco de exposição; o PO decide na ratificação.
- **Consequências:** o escopo fica fechado e verificável localmente, com o caminho de implantação documentado e pronto para autorização.
- **Artefatos afetados:** `deploy/**`; `docs/implantacao.md` (§3 tecnologias conforme DEC-027, §9 CA-037..054); `docs/roadmap.md` §4–5; `docs/coordenacao-agentes.md` §6 (separar "infraestrutura local" de "implantação externa").
- **Como reverter:** os artefatos ficam isolados em `deploy/`; a autenticação é configuração do Caddy.

---

## 1.4 Notas a acrescentar em DECs existentes (`docs/decisoes.md`)

| DEC existente | Nota "Atualização (2026-11-02)" |
|---|---|
| DEC-002 | Local do venv conforme DEC-025 (fora de pastas sincronizadas; `.venv` não usado); dependências e pins conforme DEC-027 (`implement/requirements.txt` + lock). |
| DEC-005 | Caminho `implement/src/ui/` (DEC-024); bibliotecas de visualização pydeck/altair, já dependências do Streamlit (DEC-027); mapa esquemático (DEC-029); nomes das telas conforme DEC-051. |
| DEC-006 | **Substituída** quanto à persistência operacional pela DEC-013, DEC-018 e DEC-040; o `DataStore` em memória continua para testes e validação de importação. |
| DEC-007 | WGS84 vale para dados georreferenciados (Etapa C). Redes sem CRS usam `Setor.sistema_coordenadas = "ESQUEMA:<setor>"` (DEC-029). |
| DEC-008 | Implementação no MVP conforme DEC-047: RF sobre base sintética rotulada "não validada"; sobrevivência adiada (PND-022); dependência scikit-learn decidida provisoriamente (DEC-027/DEC-047); a elegibilidade da base real (PND-011) continua aberta. |
| DEC-010 | Endpoint e modelo configuráveis (DEC-050); instalação só com nova confirmação do usuário. |
| DEC-013 | Desenho funcional mantido; o APScheduler 3.x desta DEC fica fixado em 3.11.3 (DEC-027). As demais bibliotecas de banco (SQLAlchemy, psycopg, Alembic) não vêm desta DEC: estão na DEC-027 (provisória), a partir de `docs/implantacao.md` §3. O relógio do replay libera amostras por tarefa `liberacao_replay` registrada pelo agendador (DEC-041). Implantação: artefatos preparados sem execução (DEC-053). |
| DEC-016 | Detalhes do contexto único conforme DEC-028. |
| DEC-017 | Vocabulário de persistência, tick como tarefa e estados de falha conforme DEC-041; controles conforme DEC-042. |
| DEC-018 | Segunda instância de desenvolvimento na máquina do colaborador, com evidência separada (DEC-026). |

## 1.5 Parâmetros provisórios — conteúdo inicial de `implement/config/regras-v1.toml`

```toml
[meta]
versao_regras = "regras-v1"               # DEC-019

[atualidade]                              # DEC-036 (tempo simulado)
regra_atualidade = "leitura_max_2h"
regra_comunicacao = "comunicacao_max_24h"
limiar_desatualizada_h = 2                # desatualizada se idade > 2 h
limiar_sem_comunicacao_h = 24             # sem_comunicacao se idade > 24 h

[validacao_fisica]                        # DEC-034; faixas do cap. 3 §3.9.1
regra_id = "validacao-fisica-v1"
pressao_simulada_minima_valida_mca = 0.0  # < 0 → "suspeita" (valor preservado; sem teto para dado simulado)
pressao_real_valida_mca = [0.0, 150.0]    # só proveniência "real" (Etapa C)
pressao_real_suspeita_mca = [-5.0, 200.0] # fora da válida e dentro desta → "suspeita"; fora → "invalida"
nivel_tanque_tolerancia_m = 0.5           # fora de [nivel_min_m, nivel_max_m] por até 0,5 m → "suspeita"
velocidade_valida_ms = [0.0, 3.0]
velocidade_suspeita_max_ms = 6.0
trace_pct = [0.0, 100.0]
cota_m = [-50.0, 3000.0]
diametro_max_mm = 3000.0
extensao_max_m = 50000.0
ano_instalacao_min = 1850
profundidade_max_m = 10.0

[discriminacao]                           # DEC-044 e DEC-046; parâmetros de observabilidade do cap. 3 §3.9.6
regra_id = "observabilidade-v1"
limiar_pressao_mca = 0.2
limiar_vazao_ls = 1.0
estatistica = "max_abs"

[tela2]                                   # DEC-043
horizonte = "cursor"                      # "completo" para reverter

[simulacao]                               # DEC-045
modo = "tarefa"                           # "sincrono" só em testes unitários
timeout_s = 120
limite_tentativas = 2
referencia_minima_percentual = 0.1        # |ref| mínimo para variação %

[tarefas]                                 # cap. 2 §2.5.6 (propostos, não validados)
limite_s = { simulacao = 120, avaliacao_hipoteses = 60, deteccao = 60, priorizacao = 300, treinamento = 900, ingestao = 300 }
limite_tentativas = 3                     # a simulação usa [simulacao].limite_tentativas

[operacao]                                # cap. 2 §2.7.3 (CA-042)
worker_sem_sinal_s = 10                   # heartbeat mais antigo → processamento "indisponivel" (calculado no serviço)

[severidade]                              # DEC-042
sensor_sem_comunicacao = "atencao"
sensor_intermitente = "informativo"
leitura_desatualizada = "informativo"
pressao_negativa_simulada = "informativo"
leitura_invalida = "alerta"
ocorrencia_deteccao_experimental = "atencao"  # ocorrência criada pela F10: teto, nunca banner
deteccao_experimental = "atencao"         # teto: nunca "critico"
evento_operacional_minimo = "atencao"     # eventos "informativo" não viram alerta (linha do tempo)
janela_evento_operacional_h = 1           # tempo simulado
reproducao_falhou = "critico"             # "encerrada" pelo operador não gera alerta
banner_minimo = "alerta"

[f06]                                     # DEC-046
prioridade_alta_min = 0.5                 # ganho ≥ 0,5 → "alta"; 0 < ganho < 0,5 → "media"

[f07]                                     # DEC-047
data_referencia = "2026-11-01T00:00:00+00:00"
data_corte_T = "2025-11-01T00:00:00+00:00"
primeiro_corte_treino = "2015-11-01T00:00:00+00:00"
random_state = 20261101
n_estimators = 300
min_samples_leaf = 5
class_weight = "balanced"
ajuste_por_fator_ausente = 0.10
ajuste_maximo = 0.30
fracoes_categoria = { critica = 0.10, alta = 0.15, media = 0.25, baixa = 0.25, insignificante = 0.25 }
piso_categoria_incerteza = "media"
validade_dias = 30
imputacao_idade_quantil = 0.75            # imputação conservadora (nunca reduz o risco)
imputacao_diametro_quantil = 0.25
imputacao_extensao_quantil = 0.50
imputacao_historico_quantil = 0.75
consequencia_quantil_alta = 0.75          # |Q| médio ≥ P75 → "alta"
consequencia_quantil_media = 0.50         # ≥ P50 → "media"

[f08]                                     # DEC-048
justificativa_min_caracteres = 10         # descarte (inspeção "normal")

[f10]                                     # DEC-049
habilitado = false
semente_eventos = 20261102
n_eventos = 60
divisao = [0.6, 0.2, 0.2]
janela_amostras = 6
k_sigma = 3.0
m_consecutivas = 2
similaridade_minima = 0.5
margem_minima_top2 = 0.05
top_candidatos = 5

[f09]                                     # DEC-050 (AQUAGRAPH_ASSISTENTE_HABILITADO sobrepõe "habilitado"; AQUAGRAPH_OLLAMA_* sobrepõem o resto)
habilitado = false
url = "http://127.0.0.1:11434"
modelo = "nemotron-3-nano:4b"
timeout_s = 30
concorrencia = 1
```

O `tests/test_config.py` verifica a presença e o tipo de **todas** as seções acima (`[meta]`, `[atualidade]`, `[validacao_fisica]`, `[discriminacao]`, `[tela2]`, `[simulacao]`, `[tarefas]`, `[operacao]`, `[severidade]`, `[f06]`, `[f07]`, `[f08]`, `[f10]`, `[f09]`) e que nenhum parâmetro numérico provisório citado nas DECs fica fora do arquivo (DEC-019, item 3a). Os parâmetros do gerador de mocks ficam em `implement/config/gerador_mocks.toml` (DEC-038): `versao_gerador`, `semente = 20261101`, `data_referencia`, `inicio_historico`, coortes de material, lacunas, meta de taxa de falha e perfis de sensores.

## 1.6 Pendências a registrar ou atualizar em `docs/pendencias.md`

| PND | Ação | DEC |
|---|---|---|
| PND-005 | → "Resolvida provisoriamente (2 h / 24 h em tempo simulado)" | DEC-036 |
| PND-010 / PND-016 | Texto: artefatos já versionados (`49cd26f`, `0e6d380`) — tarefa documental | DEC-022 |
| PND-011 | Texto atualizado (não por inferência silenciosa: coordenação §10): "dependência scikit-learn **decidida provisoriamente** (DEC-027/DEC-047); a **elegibilidade da base real continua aberta**; a F07 roda sobre base sintética rotulada e suas métricas não são evidência de desempenho". Esse registro, feito na T00-04, é pré-condição para instalar o scikit-learn na T07-09; sem ele, vale a CT-03 | DEC-047, DEC-027 |
| PND-012/013/014 | **Continuam abertas**; artefatos preparados sem execução | DEC-053 |
| PND-017 | Implementação local pelas tarefas TNET3-05 em diante | DEC-041 |
| PND-019 | → "Resolvida provisoriamente quanto aos parâmetros; geração pendente" | DEC-037, DEC-038 |
| **PND-020 (nova)** | Ratificação das decisões provisórias DEC-019..DEC-053 — responsável: Helcio Nogueira. Traz **à parte** a lista de desvios da resolução recomendada pelo verificador, para decisão explícita: (1) C-08, DEC-031 item 5 — entidades `Bomba`/`Valvula` em vez de `Trecho.tipo_ligacao` (reversão de custo alto; pedido prioritário, antes da TCV-02.b) e nenhuma válvula experimental (custo baixo); (2) C-22, DEC-045 item 1 — "pendente de execução" derivado em `VisaoCenario`, não gravado em `Cenario.status` (custo baixo); (3) C-07, DEC-030 item 7 — vínculo narrativo → Net3 no catálogo de fixtures, não no `id_mapping.json` (custo baixo) | DEC-019 |
| **PND-021 (nova)** | Georreferência real da rede (CRS) — só com dados autorizados (Etapa C) | DEC-029 |
| **PND-022 (nova)** | Análise de sobrevivência da F07 (parte da DEC-008 adiada) | DEC-047 |

## 1.7 Itens a verificar (não verificados neste capítulo)

1. `python -m streamlit run src/ui/app.py` a partir de `implement/` resolve `from src…`: verificado em experimentos do planejamento (cap. 2 §2.11, E2; cap. 4 §4.6.1); falta confirmar no repositório, na TUI-02 (DEC-024).
2. `demanda_adicional_ls` no WNTR 1.5.0 (T05-02.b). O vazamento por divisão da tubulação (`vazamento_ls`) já foi exercitado no planejamento (`net3_cenarios_fixture.py`; `critica_viab/split_dq.py`: na metade que mantém o ID `151`, ΔQ = 0; na metade `151-B`, do lado de alimentação, ΔQ = 10 L/s); falta fixar e testar a regra de extração no produto (T05-02.d; DEC-031).
3. `OrthographicView` do pydeck com seleção `on_select`, eixo Y e zoom preservado: **aprovado em experimento de planejamento não versionado** (spike S-UI-01, cap. 4 §4.5.2; evidência só no scratchpad desta sessão). Precisa ser **reverificado** na TUI-01, que reexecuta o spike dentro do repositório (teste + log + capturas versionados) antes de qualquer componente de mapa; só então a nota "aprovado" entra na DEC-029 (DEC-029).
4. Instalação de `psycopg[binary]==3.3.6`, `SQLAlchemy==2.1.6`, `alembic==1.20.1`, `APScheduler==3.11.3` e `scikit-learn==1.9.1` **no venv de trabalho**: só o dry-run foi feito aqui. A pilha de banco foi exercitada num venv isolado (`exp04`, `exp05`).
5. Contagens efetivas do gerador (≈ 194 ordens de serviço, ≈ 166 falhas; registradas no manifesto) e reverificação das fixtures CA-007/CA-008 com o adaptador WNTR do produto (TMOCK-05). Os valores do cap. 3 §3.1 vieram de scripts de planejamento.
6. Reprodutibilidade do `requirements-lock.txt` em Linux (Docker ausente nesta máquina; DEC-053).
7. `deploy/**`: apenas revisão estática.

---

## 1.8 (a) Tabela chave → DEC (usada para substituir `{{DEC:chave}}` nos demais capítulos)

| Chave | DEC |
|---|---|
| `politica-provisorias` | **DEC-019** |
| `papeis-branch-push` | **DEC-020** |
| `registro-decisoes-canonico` | **DEC-021** |
| `arquivo-estado` | **DEC-022** |
| `numeracao-ca-rf` | **DEC-023** |
| `raiz-codigo` | **DEC-024** |
| `venv-externo` | **DEC-025** |
| `postgres-local` | **DEC-026** |
| `dependencias` | **DEC-027** |
| `setor-unico` | **DEC-028** |
| `mapa-esquematico` | **DEC-029** |
| `ids-net3` | **DEC-030** |
| `bombas-valvulas` | **DEC-031** |
| `contrato-v2` | **DEC-032** |
| `taxonomia-proveniencia` | **DEC-033** |
| `pressoes-negativas` | **DEC-034** |
| `fonte-leituras-tela1` | **DEC-035** |
| `limiares-atualidade` | **DEC-036** |
| `fixtures-catalogo` | **DEC-037** |
| `gerador-mocks` | **DEC-038** |
| `sem-vinculo` | **DEC-039** |
| `persistencia-postgres` | **DEC-040** |
| `replay-persistente` | **DEC-041** |
| `controle-replay` | **DEC-042** |
| `horizonte-tela2` | **DEC-043** |
| `f04-investigacao` | **DEC-044** |
| `f05-cenarios` | **DEC-045** |
| `f06-sensores` | **DEC-046** |
| `f07-modelo` | **DEC-047** |
| `f08-estados` | **DEC-048** |
| `f10-escopo` | **DEC-049** |
| `f09-escopo` | **DEC-050** |
| `textos-ui` | **DEC-051** |
| `referencia-visual` | **DEC-052** |
| `escopo-final-implantacao` | **DEC-053** |

## 1.9 (b) Tabela-resumo

| DEC | Tema | Conflitos | Decisão em uma linha |
|---|---|---|---|
| DEC-019 | Política de provisórias | — (cruzamento §5) | Decisões do PO adotadas como provisórias, registradas e reversíveis (parâmetros em `regras-v1.toml`). |
| DEC-020 | Papéis, branch, push | C-30 | Executor único com Papéis 1–5; branch `feature/mvp-aquagraph`; 1 tarefa = 1 commit; push por marco; nada na `main`. |
| DEC-021 | Registro canônico | C-28 | `docs/decisoes.md` é o único registro; pasta de ADR desativada; `testing.md`/`development.md` reescritos. |
| DEC-022 | Arquivo de estado | C-04, C-30 | `PROJECT_STATE.md` + `PLANO_MESTRE.md` na raiz; `CLAUDE.md` aponta; sincronização documental autorizada. |
| DEC-023 | Numeração CA/RF | C-01, C-02, C-31 | §2 mantém CA-019..022; §5 vira CA-037..054; RF §1 vira RF-016/RF-017; status unificado. |
| DEC-024 | Raiz do código | C-03 | `implement/` é a raiz Python; `src/`/`tests/` das specs são relativos a ela. |
| DEC-025 | venv | C-26 | venv fora do OneDrive, Python 3.12.x; `verificar_ambiente.py` além do `pip check`. |
| DEC-026 | PostgreSQL local | C-26 | Usa o PostgreSQL 17.11 dev desta máquina; evidência local separada; papéis por bootstrap. |
| DEC-027 | Dependências | C-27, C-26 | Pins exatos + lock (gerado em UTF-8/LF por `gerar_lock.py`); six, dateutil, streamlit, pydeck, altair; psycopg[binary], SQLAlchemy Core e Alembic (`implantacao.md` §3, C-27) e APScheduler 3.x (DEC-013) na infraestrutura local; sklearn na F07, condicionado ao registro da PND-011; websockets só para a ferramenta de capturas. |
| DEC-028 | Setor único | C-05 | Setor `net3` "Net3 — setor demonstrativo"; sem seletor; F02 e exemplos migrados. |
| DEC-029 | Mapa | C-06 | Mapa esquemático em coordenadas de desenho; `Setor.sistema_coordenadas = "ESQUEMA:net3"`; sem mapa-base nem georreferência sintética. |
| DEC-030 | IDs Net3 | C-07 | `N-`/`TQ-`/`RSV-`/`T-`/`B-`/`V-` + ID nativo, sensores `S-NNN`; `id_mapping.json` explícito (437 linhas); CSVs preparados intocados. |
| DEC-031 | Bombas e válvulas | C-08, C-09 | Entidades `Bomba` e `Valvula` (`Trecho` = tubulação; **desvio declarado** do `tipo_ligacao` recomendado); Tela 2 com demanda, emissor, vazamento em tubulação, fechar tubulação, bomba liga/desliga/velocidade; sem válvula experimental (desvio declarado). |
| DEC-032 | Contrato v2 | C-11, C-16, C-40 | Proposta única de 16 grupos de mudança, distribuídos pelos passos TCV (e TOP-01 para §5.4/§5.5), com status de versão por seção, changelog único no §6 do contrato e teste de conformidade contrato ↔ `models.py`. |
| DEC-033 | Proveniência | C-12, C-13 | Três eixos: origem do valor (`Leitura.origem` + `simulada`) × classe do conjunto no envelope `Proveniencia` {real, simulado, sintetico, ilustrativo} × rótulo de UI. |
| DEC-034 | Pressões negativas | C-15 | Sem coerção; pressão simulada < 0 = "suspeita"; [0, 150] só para dado real; convenções de sinal no contrato. |
| DEC-035 | Fonte da Tela 1 | C-13 | Leituras só do replay; agora = `data_hora_simulada` do cursor; mocks SCADA só metadados e perfis; exibição em UTC. |
| DEC-036 | Atualidade | C-14, PND-005 | 2 h desatualizada e 24 h sem comunicação, em tempo simulado, calculadas na consulta. |
| DEC-037 | Fixtures | C-10, C-09 | Catálogo único FX-01..FX-22 do cap. 3 (ramal `N-141→T-149→N-143→T-151→N-15`), escolhido por simulação WNTR e reverificado na TMOCK-05; testes resolvem pelo papel. |
| DEC-038 | Gerador de mocks | C-43, PND-019 | `aquagraph-mockgen` 1.0.0, semente 20261101, referência 2026-11-01, histórico desde 2006-01-01, saída byte-determinística com manifesto e hashes. |
| DEC-039 | Sem vínculo | C-36 | Quarentena `RegistroSemVinculo` + contagem própria no relatório; idempotência por lote; datas com fuso. |
| DEC-040 | Persistência | C-18 | PostgreSQL canônico do estado operacional; repositórios SQLAlchemy Core + psycopg; `DataStore` para testes; DEC-006 substituída. |
| DEC-041 | Replay persistente | C-17, C-44 | Vocabulário de `replay-temporal.md`; tick como tarefa; estado terminal `encerrada` separado de `falhou`; relógio que retrocede não conta como falha; hash LF calculado em memória, sem regravar a cópia de trabalho; spec F11/TNET3. |
| DEC-042 | Controle do replay | C-35 | Só o operador controla (CLI ou flag de ambiente), com `iniciar`/`pausar`/`retomar`/`encerrar` registrados como tarefas `controle_replay`; avaliadores só leitura; severidade e banner por regras versionadas, com selo de proveniência no banner; eventos `informativo` fora dos alertas. |
| DEC-043 | Horizonte da Tela 2 | C-45 | Referência e comparações só até o cursor; cada execução grava a série até `limite_amostra` (cursor na execução). |
| DEC-044 | F04 | C-21 | Estruturas a favor/contra/ausentes no contrato; confiança e score "não calibrados"; indistinguibilidade calculada (0,2 mca / 1,0 L/s). |
| DEC-045 | F05 | C-22, C-16 | Pendente derivado; Executar ou Carregar Ilustrativo; execução por tarefa no worker (processo filho); `run_simulation` com cabeçalho por execução + série; `ParecerTecnico`. |
| DEC-046 | F06 | C-23 | Limiares 0,2 mca / 1,0 L/s; max\|Δ\|; ganho = fração de pares novos discriminados; trecho permitido; RF-011/CA-016 incluídos. |
| DEC-047 | F07 | C-19, PND-011 | RF (DEC-008) sobre base sintética, T = 2025-11-01; ajuste +0,10 por fator ausente (máx. 0,30); categorias por quantil com piso; selo "não validado". |
| DEC-048 | F08 | C-20 | Enums do contrato canônicos; tabela de transições; `TransicaoStatus` append-only; laudos versionados; cadastro só por histórico. |
| DEC-049 | F10 | C-25 | Experimental: baseline 3σ/2 amostras + localização por assinatura (top-5, sim ≥ 0,5); 60 eventos independentes de classe `sintetico`; F10 fora da fonte da Tela 1 (painel sobre a divisão de teste); ocorrência automática com severidade `atencao`; RF depois. |
| DEC-050 | F09 | C-24 | Opcional e por último; instalar só com nova confirmação; endpoint configurável; servidor chama via urllib; allowlist só leitura + rascunho. |
| DEC-051 | Textos de UI | C-38, C-29 | `src/ui/components/textos.py` com strings canônicas; telas "Monitoramento Operacional" e "Simulação e Testes". |
| DEC-052 | Referência visual | C-34 | Imagem só como inspiração de tema e layout; descartar cidade real, seca/enchentes, clima, probabilidades e "ao vivo". |
| DEC-053 | Escopo final | C-41, C-42 | Finalizar = local completo + F10 + F09 opcional + artefatos `deploy/` sem execução; Caddy `basic_auth` para o Web App público. |

## 1.10 (c) Matriz decisão do PO nº 1..28 → DEC (cobertura total)

| Nº | Decisão do PO (cruzamento §5) | DEC |
|---|---|---|
| 1 | Autoridade, papéis do executor, branch de integração e padrão de branch | DEC-020 (+DEC-019) |
| 2 | Numeração de CA-019..CA-022 e RF-012/RF-013 duplicados | DEC-023 |
| 3 | Raiz canônica do código | DEC-024 |
| 4 | Representação espacial da Net3 sem CRS | DEC-029 |
| 5 | IDs canônicos Net3, mapeamento das fixtures, nome do setor `net3` | DEC-030, DEC-037, DEC-028 |
| 6 | Bombas/válvulas no contrato, alterações da Tela 2 e destino de CA-008/CA-012/CA-020 | DEC-031 |
| 7 | Aprovação do contrato v2 | DEC-032 |
| 8 | Taxonomia de origem/proveniência e rotulagem de leituras mock | DEC-033 |
| 9 | Fonte das leituras da Tela 1, "agora", linha do tempo e fuso | DEC-035 |
| 10 | PND-005: limiares 2 h / 24 h, tempo simulado ou real | DEC-036 |
| 11 | Pressões negativas e faixa [0, 150] | DEC-034 |
| 12 | F07: ML × fórmula, scikit-learn/SHAP, base sintética, T, ajuste, faixas, selo, consequência, exibição | DEC-047 (+DEC-027) |
| 13 | F08: enums, estado inicial, transições, justificativa, versionamento, cadastro × histórico | DEC-048 |
| 14 | F04/CA-007: estruturas, semântica de confiança/score, indistinguibilidade e limiar | DEC-044 |
| 15 | F05: pendente, ações, parecer, execução, payload de "Investigar no Simulador" | DEC-045 |
| 16 | F06: limiares sem_ganho/ΔQ, estatística, mais de 2 cenários, RF-011/CA-016 | DEC-046 |
| 17 | F09: escopo, endpoint, chamador, permissões, instalação do Ollama | DEC-050 |
| 18 | F10: escopo (baseline × RF), T10-01, eventos Net3 | DEC-049 |
| 19 | Ambiente: PostgreSQL dev nesta máquina, evidência separada, venv e Python | DEC-026, DEC-025 |
| 20 | Dependências e `requirements.txt`; pytest × unittest | DEC-027 |
| 21 | Textos canônicos de UI | DEC-051 |
| 22 | Imagem de referência | DEC-052 |
| 23 | Controles da reprodução e fonte da severidade/banner | DEC-042 |
| 24 | Destino dos registros sem vínculo | DEC-039 |
| 25 | Escopo de "finalizar", implantação externa e autenticação do Web App | DEC-053 |
| 26 | Parâmetros do gerador de mock data (PND-019) | DEC-038 |
| 27 | Horizonte da referência visível na Tela 2 | DEC-043 |
| 28 | Local e dono do arquivo de estado; sincronização documental ampla | DEC-022 |

Todas as 28 decisões têm DEC. As chaves sem decisão correspondente do PO (DEC-019, DEC-021, DEC-040, DEC-041) formalizam processo ou implementam DECs já aceitas.

## 1.11 Conflitos C-01..C-45 → DEC ou tarefa documental

| Conflito | Destino |
|---|---|
| C-01 Colisão CA-019..022 | DEC-023 |
| C-02 RF-012/013 duplicados, status | DEC-023 |
| C-03 Raiz do código | DEC-024 |
| C-04 Estados desatualizados | Resolvido por tarefa documental (autorizada pela DEC-022) |
| C-05 Setor único × Alpha/Beta | DEC-028 |
| C-06 CRS/mapa | DEC-029 |
| C-07 IDs Net3 | DEC-030 |
| C-08 Bombas/válvulas sem entidade | DEC-031 |
| C-09 Fixtures com válvulas | DEC-031 + DEC-037 |
| C-10 Fixtures divergentes | DEC-037 |
| C-11 Campos ausentes do contrato | DEC-032 |
| C-12 Taxonomia de proveniência | DEC-033 |
| C-13 Fonte das leituras da Tela 1 | DEC-035 (+DEC-033) |
| C-14 Atualidade | DEC-036 |
| C-15 Pressões negativas e sinais | DEC-034 |
| C-16 Série temporal × snapshot; `scenario.json` | DEC-032 (itens f, g) + DEC-045 |
| C-17 Replay: nomes, falhou, hash | DEC-041 |
| C-18 Persistência | DEC-040 |
| C-19 F07 | DEC-047 |
| C-20 F08 | DEC-048 |
| C-21 F04 | DEC-044 |
| C-22 F05 | DEC-045 |
| C-23 F06 | DEC-046 |
| C-24 F09 | DEC-050 |
| C-25 F10 | DEC-049 |
| C-26 Ambiente e ferramentas | DEC-025 + DEC-026 (correções de `validate_net3.py`/`verify_postgres_dev.ps1` como tarefas de ferramenta) |
| C-27 Dependências | DEC-027 |
| C-28 Registro duplo e testes genéricos | DEC-021 (reescrita de `testing.md` como tarefa documental) |
| C-29 Nomes das telas | DEC-051 (aplicação por tarefa documental) |
| C-30 Governança de processo | DEC-020 + DEC-022 |
| C-31 Rastreabilidade (matriz, índice) | Resolvido por tarefa documental, após a DEC-023 |
| C-32 Estrutura e numeração documental | Resolvido por tarefa documental |
| C-33 Nomes de motores e serviços | Resolvido por tarefa documental (tabela de equivalência fixada na DEC-032, item 4) |
| C-34 Imagem de referência | DEC-052 |
| C-35 Componentes de UI sem tarefa | DEC-042 (controles, severidade) + tarefas de UI do plano |
| C-36 F01: sem vínculo, reprocessamento, datas | DEC-039 |
| C-37 Lacunas de F02/F03 | Resolvido por tarefa documental (revisão contra DEC-032/035/042) |
| C-38 Textos de UI | DEC-051 |
| C-39 Fronteira Etapa A/B | Resolvido por tarefa documental (roadmap e arquitetura §7, conforme DEC-053) |
| C-40 Inconsistências internas do contrato | DEC-032 |
| C-41 Autenticação do Web App | DEC-053 |
| C-42 Escopo de "finalizar" | DEC-053 |
| C-43 Gerador de mocks e EventoOperacional | DEC-038 (+DEC-037) |
| C-44 Replay sem spec/tasks | DEC-041 (spec F11) |
| C-45 Horizonte da Tela 2 | DEC-043 |

## 1.12 Reconciliações da consolidação (2026-11-02)

Regra aplicada: prevalece o capítulo dono do tema (decisões → cap. 1; módulos, caminhos e testes → cap. 2; entidades, IDs da Net3 e fixtures → cap. 3; UI → cap. 4; tarefas e marcos → cap. 5). Acima dessa regra ficam uma DEC Aceita e a resolução recomendada pelo verificador (DEC-019). **Quando o capítulo dono se afastou da resolução recomendada, prevaleceu o capítulo dono, e o afastamento virou desvio declarado** na DEC correspondente e na lista da PND-020: C-08 (DEC-031, item 5), C-22 (DEC-045, item 1) e C-07 (DEC-030, item 7). Não há outro caso.

| Tema | Escolha consolidada | Fonte | Onde foi ajustado |
|---|---|---|---|
| Pilha de banco e agendador | SQLAlchemy 2.1 Core + psycopg 3.3 + Alembic 1.20 (planejamento de `implantacao.md` §3 e resolução recomendada do C-27) + APScheduler 3.11 (único item vindo da DEC-013) | `implantacao.md` §3, C-27, DEC-013 (só o APScheduler), cap. 2 | DEC-027 (provisória, sem precedência de DEC Aceita), DEC-040, nota da DEC-013 |
| Tick do replay | Tarefa `liberacao_replay` registrada pelo agendador a cada 1 s e executada no laço principal do worker; comandos do operador como tarefas `controle_replay` (sem tabela `replay_requests`) | DEC-041/042, `implantacao.md` §5.2 | cap. 2 |
| Encerrar reprodução | Comando `encerrar` → estado terminal `encerrada` (v2 do contrato do replay), distinto de `falhou` | revisão final | DEC-041, DEC-042, DEC-051; caps. 2 e 4 |
| Hash do manifesto | SHA-256 dos bytes LF versionados, calculado em memória (CRLF→LF); sem `-text` nos manifestos já versionados e sem regravar a cópia de trabalho | DEC-041 (revisão final) | caps. 2, 3 e 5 |
| Horizonte da Tela 2 | Série gravada até `limite_amostra` (cursor na execução); comparação nunca além do cursor | caps. 2 e 3 | DEC-043 |
| Arquivo de regras | `implement/config/regras-vN.toml` (um arquivo por versão), lido por `src/config.py` | DEC-019 (formato) + cap. 2 (módulo) | caps. 1, 2 e 3 |
| IDs Net3 | `N-`, `TQ-`, `RSV-`, `T-`, `B-`, `V-` + ID nativo; sensores `S-NNN` | cap. 3 | DEC-030; cap. 4 |
| Bombas e válvulas | Entidades `Bomba` e `Valvula`; `Trecho` = tubulação; tipo de ligação mantido nas séries, no `id_mapping` e em `network_elements` | cap. 3, contra a resolução recomendada do C-08 (desvio declarado) | DEC-031 (item 5), DEC-032; cap. 2; cap. 5 (TCV-02.b) |
| Coordenadas | `Setor.sistema_coordenadas = "ESQUEMA:net3"` | cap. 3 | DEC-028, DEC-029; cap. 4 |
| Origem das leituras do replay | `Leitura.origem = "simulada"`; envelope `Proveniencia` | cap. 3 | DEC-033, DEC-035; cap. 4 |
| Fixtures | Catálogo FX-01..FX-22 do cap. 3 §3.5.2 | cap. 3 | DEC-035, DEC-037, DEC-044, DEC-046, DEC-047; cap. 4 |
| Tipos do contrato v2 | `RelatorioImportacao`, `ConflitoImportacao`, `TransicaoStatus`, `Recomendacao`, `SerieResultado`; `ResultadoSimulacao` por execução; `substitui_id` | cap. 3 | DEC-032, DEC-039, DEC-044, DEC-045, DEC-048; cap. 2 |
| Assinaturas de motor (v2) | `run_simulation(cenario_id, limite_amostra) -> ResultadoSimulacao`; `evaluate_virtual_sensor(localizacao_id, tipo_sensor, cenario_ids, horizonte)`; `compare_scenarios(cenario_ids, horizonte)` | cap. 3 §3.3.17 | DEC-045, DEC-046; cap. 2 |
| Severidade de alertas | Tabela da DEC-042 (+ leitura inválida, detecção experimental, reprodução falhou) | DEC-042 | cap. 3 §3.3.16-B |
| Limiar de comunicação | `> 24 h` (estrito) | DEC-036 | cap. 3 §3.7.4 |
| Validade da avaliação F07 | `data_avaliacao + 30 dias` | DEC-047 | cap. 3 §3.7.5 |
| Severidade da fixture `OCO-2026-001` | `alerta`, com `origem_deteccao = "manual"` (relato) | DEC-042, DEC-044 | cap. 3 |
| Módulos | `src/tasks/{handlers,executor,worker,scheduler}.py`, `src/persistence/{ports,memory}.py` + `postgres/`, `src/services/replay_service.py`, `src/domain/ids.py`, `src/ui/components/{textos,replay_bar,chat_panel}.py`, `implement/migrations/` | cap. 2 | caps. 1, 3, 4 e 5 |
| Gerador de mocks | `implement/tools/gerar_mocks.py` + `tools/mockgen/`; testes em `tests/test_gerador_mocks.py` | cap. 2 (caminho) + cap. 3 (conteúdo) | DEC-038; caps. 3 e 5 |
| `models.py` | Continua módulo; tipos novos em módulos irmãos | DEC-024 + cap. 2 | cap. 3 |
| Pasta de implantação | `deploy/` na raiz | DEC-053 | cap. 2 |
| Evidência local do PostgreSQL | `implement/data/environment/postgres-dev-validation-lucas.json` | caps. 2 e 5 | DEC-026 |
| Spec da reprodução | `docs/specs/F11-reproducao-temporal/` (prefixo de tarefa TNET3) | DEC-041 | cap. 5 |
| WNTR no worker | Processo filho reutilizável com limite de tempo | cap. 2 | DEC-040 |
| Assistente e tarefas | Sem `AnalyticalTask(origem="assistente")` no MVP | DEC-050 | cap. 5 (T09-08) |
| Tipos de commit | `feat`, `fix`, `docs`, `test`, `refactor`, `chore`, `build`, `data`, `style` | caps. 1 e 5 | DEC-020; cap. 5 |
| Tarefas novas | T00-17, T00-18, TOP-15, TNET3-12, TUI-08, TMOCK-05 | cobertura dos caps. 1–4 | cap. 5 |

**Revisão final (2026-11-02).** Ajustes feitos depois da consolidação, a partir da revisão crítica; cada um está no texto da DEC citada:

| Tema | Mudança | DECs e capítulos |
|---|---|---|
| Status | Todo item que toca uma das 28 decisões do PO passou a "Provisória — aguarda ratificação do PO", com a decisão do usuário como origem; "Decisão do usuário" ficou só para o que é local | §1.1; DEC-020, 022, 026, 050, 052, 053 |
| Reversão | Sem a promessa "uma DEC por commit": reversão por commit de correção guiado pelo mapa do §9 do `PROJECT_STATE.md`; grupos do contrato distribuídos pelos passos TCV | DEC-019, DEC-032; caps. 3 e 5 |
| Banco local | `aquagraph_test` e `aquagraph_app_login` no arquivo de senhas dos processos, sem a senha do superusuário; bootstrap em fases (`CREATE DATABASE` fora de transação); RLS nas versões de entidade; orçamento de conexões | DEC-026, DEC-040; cap. 2 |
| Proveniência | Selo "Modelo Net3 — exemplo EPANET"; F10 com classe `sintetico`; selo no banner; quádrupla sem repetir a proveniência | DEC-033, 042, 049, 051; caps. 3 e 4 |
| F10 | Fora da fonte da Tela 1 (sem preparação de evento injetado); ocorrência automática com `atencao`; falso alarme medido nos controles de teste | DEC-035, 042, 049; caps. 4 e 5 |
| F04/F05 | Tarefa `avaliacao_hipoteses`; "Investigar no Simulador" reabre os cenários das hipóteses; candidatos sem score em lista não ordenada | DEC-044, DEC-045; caps. 2, 4 e 5 |
| F07 | Evento de falha pela definição do cap. 3; sem `pickle`/`joblib`; scikit-learn condicionado ao registro da PND-011; nota na Fronteira F07 de `agents/README.md` | DEC-047, DEC-027 |
| Dados | Lacunas recorrentes do S-003; leitura de borda declarada como valor sintético estimado | DEC-035, DEC-037, DEC-038; cap. 3 |
| Vocabulário | "Verificado em demonstração … — não é validação operacional"; M14 = "Verificação integrada" | DEC-023, DEC-019; cap. 5 |
