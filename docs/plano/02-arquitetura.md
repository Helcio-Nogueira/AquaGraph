# 2. Arquitetura alvo da implementação

> **Escopo deste capítulo.** Define como o código do AquaGraph fica organizado do estado atual
> (commit `02377f8`, 22 testes) até a conclusão: árvore de arquivos, camadas e regras de
> dependência, interfaces Python, persistência (memória e PostgreSQL), execução local no
> Windows, estratégia de testes e riscos. As decisões provisórias aparecem pelo número
> (DEC-019…DEC-053; tabela chave → DEC no cap. 1, §1.8).
>
> **Base:** `AGENTS.md` (§2, §3, §5), `docs/arquitetura.md`, `docs/architecture/SDD.md`,
> `docs/decisoes.md` (DEC-001…018), `docs/implantacao.md`, `contracts/README.md` (§2, §4, §5),
> `contracts/replay-temporal.md` v1, specs F01–F10, código em `implement/` e os experimentos
> registrados na seção 2.11.
>
> **IDs de tarefa.** Conciliados com o cap. 5, que é a fonte final: as tarefas das specs mantêm o
> ID original e as novas usam os prefixos `T00`, `TNET3`, `TOP`, `TCV`, `TMOCK`, `TUI` e `TVAL`
> (cap. 5 §5.2). Os IDs provisórios da primeira versão deste capítulo (`TFUND`, `TC2`, `T01-05a`…)
> foram substituídos.

---

## 2.0 Escolhas de arquitetura (resumo decisivo)

| # | Escolha | Justificativa curta |
|---|---|---|
| A1 | **Monólito modular** Python 3.12 com raiz `implement/` e pacote `src` **de namespace (PEP 420, sem `__init__.py`)**, imports absolutos `from src.<pacote> import …`. | É o padrão do código e dos 22 testes (DEC-024). DEC-004, DEC-009 e AGENTS §3.8: camadas lógicas, sem microsserviços. |
| A2 | **Três processos** do mesmo código: Web App Streamlit, **worker** e **agendador**, mais PostgreSQL 17.11 local. Ollama é opcional e fica por último. | DEC-013 e SDD §9: o agendador grava tarefas e o worker executa. Nenhum processo novo por camada. |
| A3 | **PostgreSQL é a fonte canônica** do estado operacional. Os repositórios **em memória**, construídos sobre o `DataStore` existente, servem só a testes e AppTest. | DEC-040; replay-temporal §"Esquema"; F01 plan ("SQLite descartado para o replay"). |
| A4 | Acesso ao banco com **SQLAlchemy 2.1 Core (sem ORM) + psycopg 3.3 (binário) + Alembic 1.20**, com SQL explícito para views, papéis e gatilhos. **APScheduler 3.11** no agendador. | É a composição de `docs/implantacao.md` §3. As versões foram instaladas e exercitadas num venv isolado (2.11, E4). Os pins ficam em DEC-027. |
| A5 | **Replay**: o núcleo puro `ReplayClock` faz a transição; o repositório aplica cada transição **atomicamente** (`SELECT … FOR UPDATE` + `revision`). A liberação acontece **só no worker**, ao executar a tarefa leve `liberacao_replay` que o agendador registra a cada 1 s; comandos do operador entram como tarefas `controle_replay` (sem tabela de pedidos). As leituras passam **só** por views que atravessam `replay_releases`. | replay-temporal §"Relógio" e §"Esquema" itens 5–7; DEC-041; DEC-042. O esquema foi validado no PostgreSQL desta máquina com ROLLBACK (2.11, E5). |
| A6 | Existe **um único `WNTRSimulationAdapter`**. Ele e `preparation.py` são os únicos módulos que importam `wntr`, sempre **de forma tardia**. A Tela 2 executa cenários **sempre por `AnalyticalTask`**, num **processo filho reutilizável** com limite de tempo. | AGENTS §3.4; C-22. Isso cumpre o SDD §4 ("Subprocesso controlado local") e o CA-043. Medido: `import wntr` leva 5,5–6 s e um filho frio leva 10–14 s; a EPS leva 0,1–1 s (2.11, E1/E7). |
| A7 | Os cinco motores de `contracts/README.md` §5.2 viram **Protocolos** em `src/services/motores.py`, implementados pelos serviços dos planos (tabela 2.4). | Resolve C-33 sem duplicar classes. |
| A8 | As entidades contratuais são gravadas como **versões append-only em JSONB** (`entity_versions`), com colunas-chave indexadas. Séries hidráulicas, tarefas, artefatos e integração ficam em **tabelas tipadas**. | O contrato v2 (DEC-032) muda campos sem exigir uma migração por campo. O histórico fica imutável (F08, arquitetura §4). |
| A9 | **Nada além do instante simulado do cursor fica visível.** Isso vale para amostras, leituras, ocorrências, eventos e laudos com carimbo de tempo. "Agora" = `data_hora_simulada` do cursor. | RNF-014; DEC-035. Os mocks ancorados na linha do tempo simulada também poderiam vazar o futuro. |
| A10 | Cada execução de cenário da Tela 2 guarda `limite_amostra` = cursor no momento da execução. Resultados acima do limite **não são persistidos**; a comparação nunca passa do cursor atual. | DEC-043; replay-temporal §7 ("inclusive nas consultas da Tela 2"). |
| A11 | Papéis PostgreSQL **NOLOGIN** `aquagraph_app`, `aquagraph_worker` e `aquagraph_prep`. O Web App entra pelo login `aquagraph_app_login` (membro de `aquagraph_app`) também em desenvolvimento; worker, agendador e ferramentas entram por `SET ROLE` a partir de `aquagraph_dev`; na VPS, todos por logins separados. O papel do Web App **só lê views** e só insere versões dos tipos permitidos (RLS). | replay-temporal §7; DEC-026, DEC-040. A negação de acesso à tabela completa foi verificada com ROLLBACK (2.11, E5). |
| A12 | Há uma **raiz de composição** única, `src/bootstrap.py`. A UI recebe os serviços por `ContextoAplicacao`; nos testes, o contexto é injetado por `st.session_state`. | Mantém a UI sem SQL nem WNTR (AGENTS §3.1). A injeção foi verificada com AppTest (2.11, E2). |
| A13 | Limiares e regras ficam **versionados** em `implement/config/regras-vN.toml` (lidos com `tomllib`; conteúdo inicial no cap. 1 §1.5). Cada análise grava `versao_regras`. | DEC-036, DEC-044, DEC-046, DEC-034; ancoragem de `docs/dados.md` §5. |
| A14 | Os dados de execução (artefatos, logs, temporários) ficam **fora do repositório e do OneDrive**, em `%LOCALAPPDATA%\AquaGraph\dados`. | É a mesma razão do DEC-025: evita sincronização, travas e lixo no Git. |
| A15 | Os testes usam **unittest** em seis níveis, com rastreio `@rastreia("CA-…", "T…")` e um **teste de arquitetura por `ast`**. | DEC-027 mantém o unittest. O protótipo passou no código atual e acusou 4 violações numa amostra negativa (2.11, E6). |
| A16 | O assistente (F09) é instanciado **só** pela raiz de composição e fica **desligado por padrão**. Ele roda no processo do Web App, no servidor, com endpoint, timeout e concorrência configuráveis. | DEC-011; DEC-050; `F09/deployment.md` ("Web App recebe… servidor envia contexto"). |

---

## 2.1 Visão de execução

```mermaid
flowchart LR
  subgraph Maq["Windows 11 — venv C:\\Users\\lucas\\.venvs\\aquagraph (Python 3.12)"]
    App["Web App Streamlit<br/>python -m streamlit run src/ui/app.py<br/>login aquagraph_app_login → papel aquagraph_app (só views)"]
    W["Worker<br/>python -m src.tasks.worker<br/>tarefas leves do replay no laço de 1 s<br/>+ 1 tarefa pesada em processo filho reutilizável"]
    S["Agendador APScheduler 3.x<br/>python -m src.tasks.scheduler<br/>liberacao_replay a cada 1 s + rotinas<br/>lock consultivo: instância única"]
    PG[("PostgreSQL 17.11 dev<br/>127.0.0.1:55432 · banco aquagraph_dev<br/>schema aquagraph")]
    FS[("AQUAGRAPH_DIR_DADOS<br/>%LOCALAPPDATA%\\AquaGraph\\dados<br/>artefatos · logs · temporários")]
    CLI["Ferramentas (operador)<br/>tools/*.py"]
    O["Ollama + Nemotron (F09, opcional)<br/>127.0.0.1:11434"]
  end
  App -- "SELECT em v_* · INSERT de pedidos e laudos" --> PG
  W -- "FOR UPDATE · liberações · tarefas · resultados" --> PG
  S -- "registra tarefas idempotentes" --> PG
  CLI -- "importações · tarefas controle_replay · migrações" --> PG
  W --> FS
  App -. "somente com [f09] habilitado (AQUAGRAPH_ASSISTENTE_HABILITADO sobrepõe)" .-> O
```

| Processo | Comando (cwd = `implement/`) | Papel no banco | Responsabilidade | Critérios |
|---|---|---|---|---|
| Web App | `python -B -m streamlit run src/ui/app.py` | `aquagraph_app` (login `aquagraph_app_login`) | Telas 1 e 2. Lê views, enfileira tarefas e registra laudos e cenários. **Nunca** avança o relógio. | CA-001…CA-010, CA-019 (§2), CA-044 |
| Worker | `python -B -m src.tasks.worker` | `aquagraph_worker` | Executa as tarefas leves do replay (`controle_replay`, `liberacao_replay` + ingestão) no laço de 1 s, reivindica uma tarefa pesada por vez (processo filho), envia heartbeat, aplica limite de tempo e reconcilia o próprio estado. | CA-019 (§2), CA-037, CA-041, CA-043 |
| Agendador | `python -B -m src.tasks.scheduler` | `aquagraph_worker` | Rotinas que **só registram tarefas**: a `liberacao_replay` devida a cada 1 s (chave `replay:{id}:{indice}`), a recuperação de tarefas abandonadas e as rotinas periódicas. Não abre navegador e não é iniciado pela UI. | CA-039 |
| Ferramentas | `python -B tools/<nome>.py` | `aquagraph_prep` ou `aquagraph_worker` | Bootstrap, migrações, importação da preparação e dos mocks, controle do replay, geração de dados. | CA-017, CA-021 (§2), CA-022 (§2) |

> Notação: numeração da DEC-023. **CA-019…CA-022** são os da seção 2 de `docs/validacao.md`
> (replay, Tela 2, Net3, mocks); a lista operacional da seção 5 virou **CA-037…CA-054**.

Ciclo do replay (comando do operador → liberação → leitura):

```mermaid
sequenceDiagram
  participant Op as replay_ctl.py ou painel do operador
  participant DB as PostgreSQL
  participant S as Agendador (1 s)
  participant W as Worker (laço de 1 s)
  participant UI as Tela 1 (fragmento de 1 s)
  Op->>DB: INSERT replay_runs (pendente) + analytical_tasks('controle_replay', iniciar)
  W->>DB: claim controle_replay → SELECT … FOR UPDATE replay_runs
  W->>W: ReplayClock.start/pause/resume/encerrar/falhar (núcleo puro)
  S->>DB: INSERT analytical_tasks('liberacao_replay', chave replay:{id}:{indice}) ON CONFLICT DO NOTHING
  W->>DB: claim liberacao_replay → FOR UPDATE → INSERT replay_releases + UPDATE cursor, revision+1 (mesma transação)
  W->>DB: ingestão: Leituras e eventos derivados (ingested_at) + analytical_tasks('deteccao', chave por amostra)
  UI->>DB: SELECT v_replay_estado / v_resultados_*_liberados
  Note over UI,DB: A UI não tem privilégio de UPDATE em replay_runs.<br/>Atualizar o navegador não avança o relógio (DEC-015).
```

---

## 2.2 Árvore alvo completa

Legenda: **(existe)** já versionado; `[tarefa]` cria ou altera o arquivo.

### 2.2.1 Raiz do repositório (somente o que esta arquitetura toca)

```
AquaGraph/
├── AGENTS.md                         (existe) regras obrigatórias
├── CLAUDE.md                         (existe, 078a34e) aponta para PROJECT_STATE.md, PLANO_MESTRE.md e AGENTS.md  DEC-022
├── PLANO_MESTRE.md                   ponto de entrada curto: resumo, marcos, tarefas e links (DEC-022)
├── docs/plano/                       capítulos do plano citados por seção: 01-decisoes (só tabelas após a T00-05), 02-arquitetura (este), 03-contrato-dados, 04-visual-telas
├── PROJECT_STATE.md                  (existe) estado por passo; atualizado em todo commit
├── README.md                         (existe) atualizar árvore e comandos (sincronização documental)
├── contracts/
│   ├── README.md                     (existe) contrato v2 — DEC-032  [TCV-01..10]
│   └── replay-temporal.md            (existe) v1 → v2 (2.6.8)  [TNET3-07]
├── deploy/                           artefatos de implantação PREPARADOS, NÃO EXECUTADOS; contexto de build = raiz  [TOP-09..13] DEC-053
│   ├── README-implantacao.md         runbook: topologia DEC-013, pré-requisitos (PND-012/013/014), checklist CA-047..CA-054, o que não foi verificado
│   ├── Dockerfile                    python:3.12-slim, usuário não root, pip install -r implement/requirements-lock.txt
│   ├── docker-compose.yml            em sintaxe JSON (YAML válido; lido por json.loads no teste): postgres:17, migrate, web, worker, agendador, caddy; só o caddy publica portas
│   ├── Caddyfile                     HTTPS + proxy reverso para o Streamlit + basic_auth (DEC-053)
│   ├── .env.example                  variáveis de produção sem segredos (logins por papel; token do Ollama por segredo)
│   ├── backup/                       pg_dump.sh/.ps1 + artefatos + manifestos sha256; restaurar.sh/.ps1 com conferência de hashes (CA-050)
│   └── tailscale/README.md           ACL restrita VPS → notebook:11434 (CA-047)
├── docs/                             (existe) specs, docs/decisoes.md canônico  DEC-021
└── mocks/                            dataset complementar GERADO — DEC-038, DEC-037  [TMOCK-04]
    ├── README.md                     (existe) reescrito: catálogo, formatos, lacunas e uso do gerador
    ├── .gitattributes                *.json, *.geojson e *.csv com -text (hash independente de plataforma)
    ├── catalogo_fixtures.json        ENTRADA mantida à mão: FX-01..FX-22 (cap. 3 §3.5.2)  [TMOCK-01] DEC-037
    ├── manifest.json                 versão do gerador, semente, data de referência, entradas e arquivos com hash
    ├── gis/setores.geojson           setor único net3, sistema ESQUEMA:net3 (DEC-028)
    ├── gis/nos.geojson               complemento cadastral sintético de nós (geometry null; não altera o .inp)
    ├── gis/trechos.geojson           material, ano, profundidade (lacunas deliberadas: CA-002/CA-009)
    ├── scada/sensores.json           metadados dos sensores S-001..S-006 ancorados em elementos Net3
    ├── scada/perfil_telemetria.json  lacunas por índice de amostra, aplicadas na ingestão do replay (DEC-035)
    ├── scada/leituras_borda.json     leitura anterior à data de referência (S-002; CA-004)
    ├── scada/alarmes.json            EV-002 (alarme SCADA)
    ├── manutencao/ordens_servico.json  OS de reparos e preventivas (histórico F07; inclui OS-999 sem vínculo: CA-005)
    ├── manutencao/relatos.json       EV-001 (relato de cliente)
    ├── manutencao/ocorrencias.json   OCO-2026-001 (nativo v2)
    ├── manutencao/inspecoes.json     INSP-002 (inconclusiva: CA-010) e INSP-003 (CA-013)
    ├── hidraulica/cenarios.json      C-ALT-01..03 (C-ALT-03 pendente: CA-006)
    ├── hidraulica/resultados_ilustrativos.json  resultado ILUSTRATIVO identificado (C-ALT-03)
    └── mapeamento/id_mapping.json    mapeamento explícito (contracts §4), 437 linhas — DEC-030
```

### 2.2.2 `implement/` — projeto, configuração, dados, migrações e implantação

```
implement/
├── README.md                       instalação, execução e testes (comandos da seção 2.7)  [T00-17]
├── requirements.txt                pins exatos das diretas: stack + six + streamlit + banco/agendador (+ scikit-learn na F07)  [T00-11] DEC-027
├── requirements-lock.txt           pip freeze de um venv limpo, gravado por tools/gerar_lock.py em UTF-8 sem BOM e LF  [T00-11] DEC-027
├── .gitattributes                  requirements*.txt text eol=lf  [T00-11]
├── .env.example                    variáveis sem segredos (2.7.2); o .env real é ignorado pelo Git  [T00-17]
├── alembic.ini                     script_location=migrations, prepend_sys_path=.  [TOP-05]
├── .streamlit/
│   └── config.toml                 tema escuro e opções de servidor/cliente  [TUI-02] DEC-052
├── config/
│   ├── README.md                   semântica e versionamento das regras
│   ├── regras-v1.toml              limiares versionados (2.5.8); conteúdo inicial no cap. 1 §1.5  [T00-17] DEC-019
│   ├── marcos.toml                 CAs de saída de cada marco (espelho da tabela 5.5.1), lidos por tools/matriz_ca.py  [T00-14]
│   └── gerador_mocks.toml          parâmetros do gerador de mocks  [TMOCK-02] DEC-038
├── data/
│   ├── reference/net3/…            (existe) Net3.inp, provenance, LICENSE, validation*/ — imutável
│   ├── prepared/net3/
│   │   ├── .gitattributes          (existe) + `topologia-v1/** -text` e `eventos-vazamento-v1/** -text`; os manifestos já
│   │   │                           versionados NÃO recebem -text (o hash LF é calculado em memória; DEC-041)  [TNET3-11, T10-08]
│   │   ├── reference-v1/           (existe) TNET3-03 — imutável, append-only
│   │   ├── topologia-v1/           NOVO: manifest.json + elementos.csv (tipo, ID nativo, ID canônico, x/y de DESENHO,
│   │   │                           atributos do .inp em SI, crs=null); única entrada de topologia do gerador de mocks  [TNET3-11, M3] DEC-030 DEC-029
│   │   └── eventos-vazamento-v1/   NOVO: 60 simulações independentes da F10 (cap. 3 §3.8.8)  [T10-08] DEC-049
│   └── environment/
│       ├── postgres-dev-validation.json            (existe) evidência da máquina do PO — NUNCA sobrescrever
│       └── postgres-dev-validation-lucas.json      evidência desta máquina (verify_postgres_dev.ps1 -Output …)  [TOP-03] DEC-026
├── reports/                        (existe) relatórios de evidência por marco
├── migrations/                     Alembic (2.6.6)
│   ├── env.py                      lê src.config; cria o schema ANTES da tabela de versão; search_path por -x schema  [TOP-05]
│   ├── script.py.mako              modelo de revisão  [TOP-05]
│   ├── bootstrap/
│   │   ├── 00_papeis.sql           papéis NOLOGIN e membership de aquagraph_dev em blocos DO idempotentes (fase a do
│   │   │                           db_bootstrap.py, conectado ao banco postgres como superusuário)  [TOP-05]
│   │   └── vps_01_banco.sql        VPS: SELECT 'CREATE DATABASE …' WHERE NOT EXISTS (…)\gexec, executado pelo psql  [TOP-05]
│   └── versions/
│       ├── 0001_replay_temporal.py     hydraulic_*, replay_runs/releases/transitions, função id_canonico(tipo, nativo),
│       │                               views v_replay_*, gatilhos, grants  [TNET3-07]
│       ├── 0001a_replay_ativo_pendente.py  v_replay_ativo: a execução ativa (inclusive pendente) e depois a mais recente  [REV-M1]
│       ├── 0002_tarefas_artefatos.py   analytical_tasks, analytical_task_events, analysis_artifacts, process_heartbeats  [TOP-01]
│       │                               (down_revision = '0001a')
│       ├── 0003_modelo_integracao.py   entity_ids, entity_versions (com RLS por tipo para aquagraph_app), network_elements,
│       │                               import_batches, unlinked_records, integration_conflicts, id_mappings(+audit), views v_entidades_*  [TOP-08]
│       └── 0004_cenarios.py            scenario_runs, scenario_node_results, scenario_link_results, views v_cenario_*  [T05-09]
└── (deploy/ fica na raiz do repositório — 2.2.1; DEC-053)
```

### 2.2.3 `implement/src/`

```
implement/src/                         pacote raiz `src` (namespace PEP 420; NÃO criar __init__.py)
├── config.py                          Configuracao (variáveis de ambiente + .env opcional; %VAR% expandido) e Regras (regras-vN.toml)  [T00-17]
├── bootstrap.py                       RAIZ DE COMPOSIÇÃO: repositórios (memória/postgres), serviços, motores, adaptador WNTR
│                                      (import tardio), assistente opcional → ContextoAplicacao  [T00-18]
├── observabilidade.py                 logging JSON (stdout + um arquivo por processo, <componente>-<pid>.log), contexto de log, remoção de segredos  [TOP-15]
├── domain/                            Camada 3 — tipos e invariantes; só biblioteca padrão
│   ├── models.py                      (existe, T01-01) 13 entidades + subestruturas; evolui com o contrato v2  [TCV-01..10]
│   ├── ids.py                         IDs canônicos Net3 (tipo + ID nativo) e conversões; resolve as 72 colisões  [TCV-02] DEC-030
│   ├── proveniencia.py                classe do conjunto (real/simulado/sintetico/ilustrativo) e envelope `Proveniencia`  [TCV-02] DEC-033
│   ├── integracao.py                  RegistroFonte, RegistroMapeamento, RelatorioImportacao (§5.1), RegistroRejeitado, RegistroSemVinculo, ConflitoImportacao  [TCV-04]
│   ├── analise.py                     IntervaloTempo, Alerta, ResultadoDeteccao, ComparacaoCenarios, AvaliacaoHipoteses,
│   │                                  ContextoInvestigacao, ParecerTecnico, Ancoragem  [TCV-03, TCV-05; ResultadoDeteccao na TCV-10]
│   ├── replay.py                      EstadoReproducao, EstadoOperacionalDTO (replay + processamento), AmostraLiberada, ResultadoNoLiberado,
│   │                                  ResultadoLigacaoLiberado  [TNET3-09; EstadoOperacionalDTO na TOP-15]
│   ├── hidraulica.py                  SerieHidraulica, LinhaNo, LinhaLigacao, ExecucaoCenario (valores puros, compartilhados por
│                                      simulation/, persistence/ e services/ sem acoplamento entre eles) + SerieResultado e amostras do contrato v2  [T05-01; TCV-03]
│   ├── tarefas.py                     AnalyticalTask (§5.4), AnalysisArtifact (§5.5) e enums de tipo/origem/estado  [TOP-01]
│   ├── ocorrencia_transicoes.py       tabela de transições da ocorrência (DEC-048)  [T08-02]
│   └── assistente.py                  AssistantQueryRequest/Response (§5.3) e Protocolo ServicoAssistente  [T09-01]
├── adapters/                          Camada 2 — RECEBER: só leitura de arquivos, sem UI e sem regra de negócio
│   ├── base_adapter.py                BaseAdapter.load(path) -> list[RegistroFonte]  [T01-02]
│   ├── gis_adapter.py                 GISAdapter (GeoJSON de complemento cadastral)  [T01-02]
│   ├── scada_adapter.py               SCADAAdapter (sensores.json, leituras_borda.json, alarmes.json; o perfil_telemetria.json é lido pela ingestão do replay)  [T01-03]
│   ├── maintenance_adapter.py         MaintenanceAdapter (ocorrências, inspeções, intervenções, eventos)  [T01-04]
│   └── hydraulic_adapter.py           HydraulicModelAdapter (topologia-v1 + mocks/hidraulica)  [T01-05]
├── services/                          aplicação: casos de uso por feature (orquestram; algoritmos em analysis/)
│   ├── motores.py                     Protocolos DiagnosticEngine, ObservabilityEngine, RiskEngine, LeakDetectionEngine,
│   │                                  SimulationEngine (assinaturas do contrato v2, cap. 3 §3.3.17)  [T00-18]
│   ├── normalization.py               unidades (mca, L/s, m/s, m, mm) e datas com timezone  [T01-08]
│   ├── id_mapping.py                  TabelaMapeamento bidirecional, unicidade, órfãos (contracts §4)  [T01-07]
│   ├── integration_service.py         DataIntegrationService: Receber→Validar→Normalizar→Vincular→Registrar→Disponibilizar  [T01-06, T01-07]
│   ├── replay_service.py              ReplayService: controle (controle_replay), liberação (liberacao_replay), falha, encerramento, estado;
│   │                                  estado_operacional() = replay + processamento (heartbeats × [operacao] worker_sem_sinal_s); usa ReplayClock + ReplayRepository  [TNET3-09; TOP-15]
│   ├── simulated_telemetry.py         ingestão na liberação: Leituras dos sensores do catálogo (perfil de telemetria) e eventos derivados; consulta até o cursor  [TNET3-12] DEC-035
│   ├── task_service.py                TaskService: enfileirar idempotente, status, listar (UI, agendador, worker)  [TOP-01]
│   ├── proveniencia.py                Proveniencia dos blocos de dados das interfaces da UI (passa ao tipo do domínio na TCV-02)  [DF-01] DEC-054
│   ├── network_query.py               NetworkQueryService (setor, trecho, ocorrência, estado do replay, mapa)  [T02-01, T02-02, T03-01, T04-01;
│   │                                  Protocolo e DTOs desde a DF-01, implementados pelo perfil demo; idem alert_service, hydraulic_data e simulated_telemetry]
│   ├── alert_service.py               AlertService: alertas derivados no instante simulado (regras versionadas)  [T02-03] DEC-036
│   ├── hydraulic_data.py              DadosHidraulicos/ValorComOrigem: pressão nos nós, vazão/velocidade no trecho  [T03-02]
│   ├── occurrence_investigation.py    OccurrenceInvestigationService (DiagnosticEngine; CA-007; contexto do simulador)  [T04-08] DEC-044
│   ├── simulation_service.py          SimulationService (SimulationEngine): snapshot, pedido de execução, run_simulation,
│   │                                  ilustrativo, comparação, parecer  [T05-03] DEC-045
│   ├── scenario_diff.py               ΔP = P_alt − P_ref (nós) e ΔQ = Q_alt − Q_ref (trechos) até limite_amostra  [T05-04]
│   ├── sensor_evaluation.py           SensorEvaluationService (ObservabilityEngine; sem_ganho)  [T06-01, T06-02] DEC-046
│   ├── priority_service.py            PriorityCalculationService (RiskEngine; ajuste de incerteza; explicabilidade)  [T07-02, T07-03] DEC-047
│   ├── field_result_service.py        FieldResultService: laudos, intervenções e transições versionadas de ocorrência  [T08-01..03] DEC-048
│   ├── inspection_suggestion.py       método alternativo após laudo inconclusivo (regras por tipo de inspeção)  [T08-05]
│   └── leak_detection_service.py      LeakDetectionService (LeakDetectionEngine; F10 experimental, score não calibrado)  [T10-02, T10-04] DEC-049
├── analysis/                          Camada 4 — algoritmos PUROS (sem E/S, sem leitura de arquivos de fornecedor)
│   ├── grafo.py                       grafo networkx a partir de No/Trecho/bombas (vizinhança, caminhos, isolamento)  [T06-01]
│   ├── observability.py               métricas de discriminação ΔP(t)/ΔQ(t) e regra sem_ganho  [T06-01, T06-02]
│   ├── indistinguishability.py        compara assinaturas de hipóteses nos sensores existentes (limiar versionado)  [T04-08]
│   ├── predictive_models.py           PredictiveFailureModel (Random Forest, scikit-learn — DEC-047; sobrevivência adiada, PND-022)  [T07-01]
│   ├── training_data.py               base temporal sintética, cortes anuais e data T (DEC-047)  [T07-09]
│   ├── leak_detection.py              baseline de regras/desvios (+ candidato RF com o conjunto de eventos, DEC-049)  [T10-02, T10-03]
│   └── leak_localization.py           ranking de trechos candidatos com evidências e incerteza  [T10-04]
├── simulation/                        Camada 4-D — ÚNICO lugar com `wntr` (import tardio)
│   ├── README.md                      (existe) atualizar
│   ├── preparation.py                 (existe, TNET3-03) prepare_reference; refatoração neutra para usar extracao.py  [T05-02]
│   ├── adapter_interface.py           SimulationAdapter (ABC) e TipoAlteracao suportada (usa SerieHidraulica de domain/)  [T05-01]
│   ├── extracao.py                    resultados WNTR → séries canônicas (unidades, IDs, bomba sem velocidade); sem `import wntr`  [T05-02]
│   ├── topologia_inp.py               leitura mínima, sem WNTR, da topologia do `.inp` (coordenadas de desenho, atributos em SI) para o perfil demo  [DF-01] DEC-054
│   └── wntr_adapter.py                WNTRSimulationAdapter: referência, topologia, cenários alterados, ilustrativo  [TNET3-11, T05-02]
├── replay/                            núcleo temporal PURO e validação do artefato de preparação
│   ├── README.md                      (existe) atualizar
│   ├── clock.py                       (existe, TNET3-04 parcial) + reidratar() e falhar(), aditivos  [TNET3-04]
│   └── preparacao.py                  carregar_preparacao(): status passed, hashes, contagens, índices contíguos,
│                                      hash do manifesto = SHA-256 dos bytes LF versionados (DEC-041)  [TNET3-08]
├── persistence/
│   ├── README.md                      (existe) atualizar
│   ├── data_store.py                  (existe, T01-09) INTACTO; base do repositório de entidades em memória
│   ├── ports.py                       Protocolos de repositório + Repositorios/transacao()  [T00-18]
│   ├── memory.py                      RepositoriosMemoria (DataStore + logs versionados + replay/tarefas em memória)  [T00-18; cada fatia estende]
│   └── postgres/
│       ├── engine.py                  criar_engine (pool dimensionado, pool_pre_ping, pool_recycle, NullPool para ferramentas e testes,
│       │                              search_path, SET ROLE), pg_disponivel()  [TOP-04] DEC-026 item 6
│       ├── tabelas.py                 sa.Table (Core) espelhando as migrações  [TOP-05; cada fatia estende]
│       ├── conversao.py               dataclass ↔ JSONB (datas ISO com offset, NaN, GeoJSON, enums)  [TOP-08]
│       ├── replay.py                  PreparationRepository (COPY transacional), ReplayRepository, ReplayReadRepository  [TNET3-08..10]
│       ├── tarefas.py                 TaskRepository (SKIP LOCKED), ArtifactRepository, HeartbeatRepository  [TOP-01, TOP-15]
│       ├── entidades.py               EntityRepository sobre entity_versions (append-only)  [TOP-08]
│       ├── integracao.py              ImportRepository, MappingRepository, NetworkElementRepository  [TOP-08]
│       └── cenarios.py                ScenarioRunRepository (execuções + séries ≤ limite_amostra)  [T05-09]
├── tasks/                             processamento assíncrono (DEC-013)
│   ├── handlers.py                    tipo de tarefa → função (liberacao_replay, controle_replay, simulacao, avaliacao_hipoteses, deteccao, localizacao, priorizacao, treinamento, ingestao)  [TOP-06; avaliacao_hipoteses na T04-08]
│   ├── executor.py                    InlineExecutor (testes) e SubprocessExecutor (filho spawn reutilizável, limite, kill)  [TOP-06]
│   ├── worker.py                      laço de 1 s: tarefas leves do replay, heartbeat, 1 tarefa pesada no filho, limite, finalização  [TOP-06]
│   └── scheduler.py                   APScheduler 3.x: lock consultivo; registra liberacao_replay (1 s) e rotinas; só registra tarefas  [TOP-06]
├── assistant/                         Camada 5 — F09, opcional, POR ÚLTIMO  DEC-050
│   ├── llm_client.py                  LocalLLMClient (ABC), OllamaClient (urllib, timeout, semáforo), ToolRegistry  [T09-01]
│   ├── tools.py                       as 4 ferramentas permitidas (contracts §5.3), sobre serviços  [T09-01]
│   ├── prompts.py                     prompt de sistema e recusa de cálculo (CA-012)  [T09-02]
│   ├── sanitizer.py                   textos de campo encapsulados como dados (CA-013)  [T09-03]
│   └── service.py                     AssistantService e AssistenteIndisponivel (falha segura, CA-011)  [T09-04]
├── demo/                              perfil `demo` (DEC-054): adaptador das interfaces de serviço da UI, sem PostgreSQL, worker nem Ollama  [DF-01; DF-04..DF-08 acrescentam]
│   ├── catalogo.py                    catálogo sintético determinístico (semente 20261101), ancorado nas fixtures do cap. 3 §3.5
│   ├── dados.py                       reference-v1 + topologia Net3 + catálogo em memória, conferidos entre si
│   ├── relogio.py                     RelogioDemonstracao: ReplayClock no processo (pausa, retomada, reinício; F5 não avança)
│   ├── servicos.py                    NetworkQueryService, AlertService, HydraulicDataService e SimulatedTelemetryService da demo
│   └── perfil.py                      criar_perfil_demo → serviços do ContextoAplicacao (só a raiz de composição o importa)
└── ui/                                Camada 6 — Streamlit (DEC-005); sem fórmulas, sem SQL, sem WNTR; acréscimos do cap. 4 §4.4.1: vm.py, theme.css, assets/, pages/galeria.py
    ├── app.py                         entrada: confere cwd = implement/ e endereço de loopback (para com st.error se não), set_page_config,
    │                                  CSS único, st.navigation com 2 páginas; sem shim de sys.path  [TUI-02]
    ├── state.py                       contexto (st.cache_resource → bootstrap; injeção por session_state) e chaves de sessão  [TUI-02]
    ├── pages/
    │   ├── tela1_monitoramento.py     Tela 1 — Monitoramento Operacional  [TUI-02 + T02-05/06, T03-03/04, T04-02, T07-04, T08-04, TUI-04]
    │   └── tela2_simulacao.py         Tela 2 — Simulação e Testes (modos Cenários e Sensores)  [TUI-02 + T05-05, T06-03]
    └── components/                    componentes reutilizáveis (convenção-âncora)
        ├── textos.py                  textos canônicos de UI (fonte única para telas e testes)  [TUI-03] DEC-051
        ├── theme.py                   tokens + theme.css próprio (.ag-*)  [TUI-02] DEC-052
        ├── formatting.py              formatação pt-BR de números, unidades e datas; ausências Desconhecido/Não informado/Não se aplica (DEC-051)  [TUI-03]
        ├── badges.py                  status, proveniência, linha de qualidade (4 dimensões), valor desconhecido  [TUI-03]
        ├── states.py                  vazio, pendente, erro, ilustrativo, indisponível  [TUI-03]
        ├── cards.py                   KPI, alerta, cartão de hipótese  [T02-05]
        ├── legend.py                  legendas e domínios FIXOS de escala (constantes de apresentação)  [T02-04]
        ├── replay_bar.py              faixa "Modo demonstração — telemetria simulada" (st.fragment, 1 s, só leitura; lê o estado operacional) + painel do operador  [TUI-02 mínima; TUI-04 completa]
        ├── system_status.py           linha "Processamento: …" desenhada dentro do fragmento da faixa; detalhes (worker, agendador, fila, assistente)  [TUI-04]
        ├── map_viewer.py              MapViewer (esquema Net3, pydeck sem mapa-base)  [T02-04, T04-03, T05-06, T07-05] DEC-029
        ├── map_layers.py              camadas pydeck a partir de DTOs prontos (sem cálculo)  [T02-04]
        ├── sector_dashboard.py        SectorDashboard  [T02-05]
        ├── sector_sync.py             seleção única (tipo, id) sincronizando mapa, painel e listas  [T02-06]
        ├── pipe_inspector.py          PipeInspector  [T03-03]
        ├── reading_timeline.py        timeline de leituras (eixo limitado ao trecho liberado)  [T03-04]
        ├── occurrence_investigator.py OccurrenceInvestigator  [T04-02]
        ├── navigation.py              "Investigar no Simulador" (session_state + query param)  [T04-04]
        ├── integration_panel.py       relatório de importação, sem vínculo e conflitos (CA-005)  [TUI-05]
        ├── scenario_comparator.py     ScenarioComparator  [T05-05]
        ├── sensor_planner.py          SensorPlanner  [T06-03, T06-04]
        ├── maintenance_prioritizer.py MaintenancePrioritizer  [T07-04]
        ├── priority_config.py         painel de sensibilidade/importâncias  [T07-06]
        ├── inspection_recorder.py     InspectionRecorder (st.dialog)  [T08-04]
        ├── detection_panel.py         F10 na Tela 1: estado do detector no replay + painel experimental sobre a divisão de teste dos eventos sintéticos, sem substituir hipóteses  [T10-07]
        └── chat_panel.py              ChatPanel (só se o contexto tiver assistente habilitado)  [T09-05]
```

### 2.2.4 `implement/tools/`

```
implement/tools/
├── prepare_net3.py              (existe) TNET3-03
├── validate_net3.py             (existe) evidência Net3; usar sempre --output NOVO fora do repo; evitar --acquire
├── setup_postgres_dev.ps1       (existe) DEC-018; já executado nesta máquina (commit 02377f8)
├── postgres_dev.ps1             (existe) Start/Stop/Status/Check/Sql + nova ação PrepararAcessos [-Banco] (aquagraph_app_login,
│                                pgpass-processos.conf sem superusuário; DEC-026)  [TOP-05, TOP-12]
├── verify_postgres_dev.ps1      (existe) usar -Output data/environment/postgres-dev-validation-lucas.json
├── POSTGRES-DEV.md              (existe) + acessos dos processos e orçamento de conexões  [TOP-05]
├── verificar_ambiente.py        Python 3.12, pins, `import wntr` (six), streamlit, sqlalchemy/psycopg, PG acessível,
│                                migrações em head, ausência de `src`/`tests` concorrentes no site-packages  [T00-11]
├── gerar_lock.py                venv descartável → pip freeze → requirements-lock.txt em UTF-8 sem BOM e LF  [T00-11] DEC-027
├── aquagraph_dev.ps1            lançador: carrega .env, define PGPASSFILE (pgpass-processos.conf), PYTHONUTF8, usuário/papel por
│                                processo e --server.address 127.0.0.1 no app; inicia app/worker/agendador  [TOP-06.d]
├── db_bootstrap.py              bootstrap em fases, com autocommit, como aquagraph_admin (pgpass.conf do setup): (a) 00_papeis.sql no
│                                banco postgres; (b) CREATE DATABASE aquagraph_test fora de transação, se ausente em pg_database  [TOP-05]
├── importar_preparacao.py       importa reference-v1 em UMA transação (COPY), idempotente por hash  [TNET3-08]
├── replay_ctl.py                iniciar | pausar | retomar | encerrar | status | listar (registra tarefas controle_replay)  [TOP-07] DEC-042
├── export_net3_topology.py      gera data/prepared/net3/topologia-v1 via WNTRSimulationAdapter  [TNET3-11, M3]
├── gerar_mocks.py               gerador determinístico → ../mocks (semente, versão, data de referência) + pacote auxiliar tools/mockgen/;
│                                lê só topologia-v1, reference-v1 e o catálogo; sem `import wntr`  [TMOCK-02] DEC-038
├── importar_mocks.py            DataIntegrationService sobre ../mocks (ou enfileira 'ingestao')  [T01-12]
├── tarefa.py                    enfileirar | estado | listar tarefas (operador e evidências)  [TOP-01]
├── matriz_ca.py                 matriz CA → teste a partir de @rastreia (ast); com --marco Mx sai com 1 só se um CA de saída de Mx
│                                (config/marcos.toml) não tiver teste aprovado ou tiver teste pulado (2.8.3)  [T00-14]
├── relatorio_operacao.py        tempos de tarefa, fila, heartbeats e memória dos processos (CA-053)  [TOP-14]
├── gerar_eventos_f10.py         eventos de vazamento INDEPENDENTES na Net3 (semente) → data/prepared/net3/eventos-vazamento-v1  [T10-08] DEC-049
├── avaliar_f10.py               split por evento; precisão, recall, F1 e falsos alarmes com versão de dados  [T10-05]
└── capturar_telas.py            capturas de tela por CDP sobre a pilha local real num schema dedicado (aquagraph_capturas),
                                 com a reprodução pausada nos cursores-alvo (cap. 4 §4.10.4)  [TUI-08]
```

### 2.2.5 `implement/tests/`

```
implement/tests/                       unittest; executar de implement/ (2.8.4); nomes das specs preservados
├── apoio.py                           rastreia(), pg_disponivel(), CasoPostgres (NullPool + dispose), CasoUI (limpa st.cache_data e
│                                      st.cache_resource no setUp), contexto_memoria(), fixture(), fábricas sintéticas  [T00-12; ampliado em T00-18, TOP-04/05 e TUI-02]
├── fixtures/                          JSON mínimos SINTÉTICOS de teste (não são os mocks do produto)
├── test_data_store.py                 (existe) 7 testes
├── test_hydraulic_preparation.py      (existe) 6 testes (EPS real)
├── test_incerteza_cadastral.py        (existe) 3 testes
├── test_replay_clock.py               (existe) 6 testes
├── test_arquitetura.py                regras de dependência AGENTS §3 por ast (2.3.3)  [T00-12]
├── test_contrato_modelos.py           contracts/README.md §2 ↔ models.py (campos, obrigatoriedade, enums)  [T00-13]
├── test_contrato_replay.py            cabeçalhos CSV e chaves do manifesto ↔ replay-temporal.md  [TNET3-08]
├── test_config.py                     carga de configuração e regras (sem segredos)  [T00-17]
├── test_replay_clock_persistencia.py  reidratar/falhar preservam as invariantes  [TNET3-04]
├── test_replay_preparacao.py          rejeita status ≠ passed, hash divergente, contagens/índices inválidos  [TNET3-08]
├── test_replay_service.py             controle, liberação, não-futuro, conclusão, novo ID (memória)  [TNET3-09]
├── test_repositorios_memoria.py       contrato dos repositórios (mixin) em memória  [T00-18]
├── test_pg_repositorios.py            o MESMO mixin no PostgreSQL (pula sem PG)  [TNET3-08; ampliado em TOP-08]
├── test_pg_migracoes.py               upgrade head em schema temporário; append-only; tabelas.py = banco  [TOP-05]
├── test_pg_replay_views.py            views não expõem o futuro; aquagraph_app sem SELECT nas tabelas  [TNET3-07, TNET3-10]
├── test_task_queue.py                 idempotência, reivindicação, heartbeat, backoff (memória)  [TOP-01]
├── test_pg_task_queue.py              SKIP LOCKED, unicidade da chave, recuperação (PG)  [TOP-01]
├── test_worker.py                     tarefas leves do replay + tarefa no filho com limite e kill; reinício  [TOP-06]
├── test_scheduler.py                  instância única; liberacao_replay e rotinas idempotentes  [TOP-06]
├── test_nucleo_sem_assistente.py      endpoint inacessível: tudo funciona; painel indisponível  [TOP-02]
├── test_normalization.py, test_id_mapping.py, test_adapters.py                 [T01-02..08]
├── test_integration.py                T01-10 (CA-005; reimportação sem duplicar)
├── test_sector_switch.py              T02-07 (CA-001 contexto único net3)
├── test_alert_service.py              T02-03 (CA-004; falha de dados ≠ ausência)
├── test_pipe_incomplete.py            T03-05 (CA-002)
├── test_reading_stale.py              T03-06 (CA-003)
├── test_indistinguishable.py          T04-06 (CA-007)
├── test_wntr_adapter.py               T05-02 (alterações suportadas, referência intacta, proveniência, preparação byte a byte)
├── test_scenario_diff.py              T05-04
├── test_scenario_pending.py           T05-07 (CA-006)
├── test_simulation_isolation.py       CA-020 (§2): a Tela 2 não altera replay, alertas nem cadastro  [TVAL-03]
├── test_sensor_no_gain.py             T06-05 (CA-008)
├── test_virtual_sensor_invariance.py  T06-06
├── test_priority_incomplete.py        T07-07 (CA-009)
├── test_priority_explain.py           T07-08
├── test_inspection_inconclusive.py    T08-06 (CA-010)
├── test_full_cycle.py                 T08-07 (E2E Detecta → Aprende, memória + WNTR real)
├── test_detection_split.py            T10-05 (CA-014)
├── test_localization_uncertainty.py   T10-06 (CA-015)
├── test_gerador_mocks.py              CA-022 (§2): determinismo, cabeçalhos sintéticos, lacunas, eventos após instalação  [TMOCK-03]
├── test_ui_shell.py                   AppTest: navegação, faixa de modo demonstração, estado do sistema  [TUI-02]
├── test_ui_tela1.py                   AppTest: Tela 1 (CA-001..004, CA-042, não-futuro na UI)  [TVAL-02]
├── test_ui_tela2.py                   AppTest: Tela 2 (CA-006, CA-044, ilustrativo × calculado)  [TVAL-05]
├── test_e2e_replay_pg.py              E2E PostgreSQL: controle → liberacao_replay → views → Tela 1 (CA-019 §2)  [TVAL-01]
├── test_llm_client.py                 timeout, semáforo, token, falha segura (sem Ollama real)  [T09-01]
├── test_assistant_integration.py      T09-06 (CA-011, CA-012, CA-013)
├── test_assistant_tools.py            T09-07 (CA-018: allowlist, argumentos, rascunho, fallback)
└── demais testes por tarefa (nomes no cap. 5 §5.4 e §5.7.2): test_verificar_ambiente.py [T00-11], test_matriz_ca.py [T00-14],
                                       test_domain_invariants.py [T01-11], test_ids_canonicos.py e test_models_v2_*.py [TCV-02..10],
                                       test_contrato_exemplos.py [TCV-07], test_pg_conexao.py [TOP-04], test_replay_ctl.py [TOP-07],
                                       test_observabilidade.py [TOP-15], test_simulated_telemetry.py [TNET3-12], test_fixtures_wntr.py [TMOCK-05],
                                       test_ui_components/replay_bar/integracao/map_viewer/ciclo.py (cap. 4 §4.10.1), test_deploy_artifacts.py [TOP-09..13]
```

### 2.2.6 Equivalência de caminhos das specs (C-03)

| Caminho nas specs/tarefas | Caminho real | Motivo |
|---|---|---|
| `src/<x>` | `implement/src/<x>` | DEC-024 |
| `tests/<x>` | `implement/tests/<x>` | idem |
| `src/ui/<componente>.*` (T02-04…T09-05) | `implement/src/ui/components/<componente>.py` | Convenção-âncora: componentes da UI ficam em `ui/components/` |
| `src/domain/models/**` (agents/README) | `implement/src/domain/models.py` + módulos irmãos | T01-01 é um módulo, não um pacote |
| `mocks/ocorrencias/` (T04-05) | `mocks/manutencao/ocorrencias.json` | Segue o catálogo de `mocks/README.md` |
| `src/analysis/leak_detection.py`, `leak_localization.py` (F10 plan) | idem, sob `implement/` | Não há pacote `detection/`; a F10 é algoritmo da Camada 4 |
| `OccurrenceInvestigationService` (F08 plan, sem definição) | `implement/src/services/occurrence_investigation.py` | Passa a existir (tabela 2.4) |

---

## 2.3 Camadas e regras de dependência

### 2.3.1 Matriz de dependências

| Camada lógica | Pacote | Pode importar (interno) | Terceiros permitidos | Proibido |
|---|---|---|---|---|
| C3 tipos de domínio | `src/domain` | — | só biblioteca padrão | qualquer outro `src.*`; numpy/pandas/wntr/streamlit/sqlalchemy |
| Configuração e logs | `src/config.py`, `src/observabilidade.py` | — | biblioteca padrão | — |
| C2 Receber | `src/adapters` | `domain` | biblioteca padrão (json, csv) | `ui`, `services`, `persistence`, `wntr`, `streamlit` |
| C4 algoritmos | `src/analysis` | `domain` | numpy, scipy, networkx, pandas (scikit-learn a partir da F07, DEC-027) | `persistence`, `adapters`, `ui`, `wntr`; leitura de arquivos |
| C4-D motor | `src/simulation` | `domain` | `wntr` (só em `wntr_adapter.py` e `preparation.py`, import tardio), numpy, pandas | `persistence`, `services`, `ui` |
| Núcleo temporal | `src/replay` | `domain` | biblioteca padrão | `persistence`, `services`, `ui` |
| Persistência (portas) | `src/persistence/ports.py`, `data_store.py` | `domain`, `replay` | biblioteca padrão | `services`, `ui` |
| Persistência (implementações) | `src/persistence/memory.py`, `src/persistence/postgres/*` | `domain`, `replay`, `persistence`, `config`, `observabilidade` | sqlalchemy, psycopg | `services`, `ui`, `simulation` |
| Aplicação | `src/services` | `domain`, `analysis`, `replay`, `config`, `observabilidade`, `persistence.ports` (só portas), `simulation.adapter_interface` (só a interface), `adapters` (só em `integration_service.py`) | numpy, pandas | implementações de persistência, `wntr`, `streamlit`, `sqlalchemy` |
| Processamento | `src/tasks` | `domain`, `services`, `replay`, `persistence.ports`, `config`, `observabilidade`; `bootstrap` só nos pontos de entrada | apscheduler (só `scheduler.py`) | `ui`, `wntr` direto |
| C5 assistente | `src/assistant` | `domain`, `services`, `config`, `observabilidade` | biblioteca padrão (urllib) | `persistence`, `simulation`, `ui`, `wntr` |
| C6 interface | `src/ui` | `domain`, `services` (tipos e DTOs), `ui`, `config`; `bootstrap` só em `ui/state.py` | streamlit, pydeck, altair, pandas | `analysis`, `simulation`, `persistence`, `adapters`, `assistant`, `replay`, `demo`, `wntr`, `sqlalchemy`, `psycopg`, `scipy`, `networkx` |
| Perfil demo (DF-01, DEC-054) | `src/demo` | `domain`, `services` (interfaces, DTOs e regras puras), `replay`, `config`, `observabilidade`, `simulation` (só `topologia_inp`) | biblioteca padrão | `persistence`, `ui`, `tasks`, `assistant`, `adapters`, `analysis`, `wntr`, `streamlit`, `sqlalchemy`, `psycopg` |
| Raiz de composição | `src/bootstrap.py` | tudo | — | — |

Regras complementares:
- `src.assistant` só pode ser importado por `src/bootstrap.py` (DEC-011).
- `src.demo` só pode ser importado por `src/bootstrap.py` (DF-01, DEC-054): a UI consome as interfaces de `src/services/`, nunca a demo.
- `src.bootstrap` só pode ser importado por `ui/state.py`, `tasks/worker.py`, `tasks/scheduler.py`, `tasks/executor.py` (processo filho) e `tools/`.
- Não há imports relativos.
- Só `tasks/worker.py` e `tasks/scheduler.py` têm `if __name__ == "__main__"` dentro de `src/`.

```mermaid
flowchart BT
  domain["domain (tipos)"]
  adapters["adapters (C2)"] --> domain
  analysis["analysis (C4 puro)"] --> domain
  simulation["simulation (C4-D, wntr)"] --> domain
  replay["replay (núcleo puro)"] --> domain
  ports["persistence.ports"] --> domain
  ports --> replay
  impl["persistence.memory / postgres"] --> ports
  services["services"] --> ports
  services --> analysis
  services --> replay
  services -. "só adapter_interface" .-> simulation
  services -. "só integration_service" .-> adapters
  tasks["tasks"] --> services
  assistant["assistant (C5)"] --> services
  ui["ui (C6)"] --> services
  boot["bootstrap (composição)"] --> impl
  boot --> simulation
  boot --> assistant
  boot --> services
  ui -. "só state.py" .-> boot
  tasks -. "pontos de entrada" .-> boot
```

### 2.3.2 As 9 regras do AGENTS §3 → mecanismo → verificação

| Regra AGENTS §3 | Mecanismo na arquitetura | Verificação automática |
|---|---|---|
| 1 Desacoplamento visual | A UI só recebe DTOs prontos (alertas, deltas, rankings, faixas). Escalas de cor usam domínios fixos de apresentação. | `test_arquitetura` (UI sem analysis, simulation, persistence, wntr, scipy, networkx). Testes de "não cálculo" na AppTest: a ordem, os valores e os rótulos exibidos são os do serviço. |
| 2 Conectores isolados | Adaptadores devolvem `RegistroFonte` bruto, sem formatação. | `test_arquitetura` (adapters sem ui, streamlit, services). |
| 3 Independência de fornecedores | Motores consomem entidades e DTOs canônicos. Só `adapters/` e `simulation/` leem formatos externos. | `test_arquitetura`: `analysis/` sem `open()`, `read_text`, `read_csv`; serviços sem `adapters` (exceto a integração). |
| 4 Isolamento do EPANET | `wntr` só em `simulation/wntr_adapter.py` e `simulation/preparation.py`. | `test_arquitetura` (lista fechada de arquivos com `wntr`). |
| 5 Imutabilidade do estado observado | Cenários em tabelas próprias. `entity_versions` e `hydraulic_*` são append-only por gatilho. O papel do app não tem UPDATE e, por **RLS** em `entity_ids`/`entity_versions`, só insere versões de `Cenario`, `Inspecao`, `Intervencao`, `Ocorrencia` e `ParecerTecnico`: nem a Tela 2 nem o assistente F09, no mesmo processo, gravam `Trecho`, `No`, `Bomba`, `Sensor` ou `Leitura` (2.6.4). Sensores virtuais não viram `Sensor`. | `test_simulation_isolation` e `test_pg_migracoes` (o papel do app não consegue inserir versão de `Trecho`, `No`, `Sensor` ou `Leitura`; UPDATE/DELETE rejeitados), `test_virtual_sensor_invariance`, `test_data_store.test_cenario_nao_modifica_cadastro` (existe). |
| 6 Desacoplamento do LLM | Só o bootstrap instancia o assistente. Sem ele, entra `AssistenteIndisponivel`. | `test_arquitetura` (import de `src.assistant` só no bootstrap), `test_nucleo_sem_assistente`, `test_ui_*` com o assistente desligado. |
| 7 Governança de contratos | Contrato = `models.py`, `tabelas.py` e migrações, sincronizados. | `test_contrato_modelos`, `test_contrato_replay`, `test_pg_migracoes` (tabelas.py = banco). |
| 8 Simplicidade de implantação | Um pacote, três pontos de entrada, um banco. | `test_arquitetura` (pontos de entrada fechados). O compose em `deploy/` tem só db, migrate, app, worker, scheduler e caddy. |
| 9 Papéis de IA distintos | O assistente do produto vive em `src/assistant/`. Arquivos de agentes de desenvolvimento (`AGENTS.md`, `CLAUDE.md`, `agents/`, `.github/`) nunca são lidos por `src/`. | `test_arquitetura`: nenhum literal em `src/` referencia esses caminhos. |

### 2.3.3 Teste de arquitetura proposto (`implement/tests/test_arquitetura.py`)

O protótipo abaixo, simplificado, rodou contra o `implement/src` real (5 testes OK) e contra uma
amostra negativa (4 falhas esperadas). Detalhes em 2.11, E6.

```python
"""AGENTS.md §3: regras de dependência entre camadas, verificadas por ast (sem importar módulos)."""
import ast
from pathlib import Path
import unittest

from apoio import rastreia  # tests/apoio.py

SRC = Path(__file__).resolve().parents[1] / "src"
PERMITIDAS = {
    "domain": set(), "config": set(), "observabilidade": set(),
    "adapters": {"domain"}, "analysis": {"domain"}, "simulation": {"domain"}, "replay": {"domain"},
    "persistence": {"domain", "replay"},
    "persistence.impl": {"domain", "replay", "persistence", "config", "observabilidade"},
    "services": {"domain", "analysis", "simulation", "replay", "persistence", "adapters", "config", "observabilidade"},
    "tasks": {"domain", "services", "replay", "persistence", "config", "observabilidade"},
    "assistant": {"domain", "services", "config", "observabilidade"},
    "ui": {"domain", "services", "ui", "config"},
    "bootstrap": {"*"},
}
EXTERNAS_PROIBIDAS = {
    "domain": {"wntr", "numpy", "pandas", "scipy", "networkx", "streamlit", "sqlalchemy", "psycopg", "apscheduler"},
    "adapters": {"wntr", "streamlit", "pydeck", "altair", "sqlalchemy", "psycopg"},
    "analysis": {"wntr", "streamlit", "sqlalchemy", "psycopg"},
    "services": {"wntr", "streamlit", "sqlalchemy", "psycopg"},
    "replay": {"wntr", "streamlit", "sqlalchemy", "psycopg"},
    "assistant": {"wntr", "streamlit", "sqlalchemy", "psycopg"},
    "ui": {"wntr", "scipy", "networkx", "sklearn", "sqlalchemy", "psycopg", "apscheduler"},
}
WNTR_PERMITIDO = {"simulation/wntr_adapter.py", "simulation/preparation.py"}
BOOTSTRAP_PERMITIDO = {"ui/state.py", "tasks/worker.py", "tasks/scheduler.py", "tasks/executor.py"}
MAIN_PERMITIDO = {"tasks/worker.py", "tasks/scheduler.py"}


def camada(rel: str) -> str:
    partes = rel.removesuffix(".py").split("/")
    if partes[0] == "persistence" and (len(partes) > 2 or partes[1:] == ["memory"]):
        return "persistence.impl"
    return partes[0]


def modulos():
    for caminho in sorted(SRC.rglob("*.py")):
        yield caminho.relative_to(SRC).as_posix(), ast.parse(caminho.read_text(encoding="utf-8"))


def importacoes(arvore):
    for no in ast.walk(arvore):  # inclui imports tardios dentro de funções
        if isinstance(no, ast.Import):
            yield from ((no.lineno, a.name, 0) for a in no.names)
        elif isinstance(no, ast.ImportFrom):
            yield no.lineno, no.module or "", no.level


class ArquiteturaTests(unittest.TestCase):
    def test_pacote_namespace_sem_init_py(self):
        self.assertEqual(list(SRC.rglob("__init__.py")), [])

    def test_sem_import_relativo(self): ...                     # level == 0 em todo ImportFrom

    @rastreia("AGENTS-3.1", "AGENTS-3.2", "AGENTS-3.3", "AGENTS-3.6")
    def test_dependencias_internas_por_camada(self): ...        # PERMITIDAS + regras complementares de 2.3.1

    @rastreia("AGENTS-3.4")
    def test_bibliotecas_externas_e_isolamento_wntr(self): ...  # EXTERNAS_PROIBIDAS + WNTR_PERMITIDO

    def test_analysis_sem_leitura_de_arquivos(self): ...        # sem chamadas open/read_text/read_csv em analysis/

    @rastreia("AGENTS-3.8")
    def test_pontos_de_entrada_unicos(self): ...                # MAIN_PERMITIDO

    @rastreia("AGENTS-3.9")
    def test_src_nao_le_artefatos_de_agentes(self): ...         # sem literais 'AGENTS.md', 'CLAUDE.md', 'agents/'
```

---

## 2.4 Equivalência motor do contrato → serviço → módulo/classe (C-33)

| Motor (`contracts/README.md` §5.2) | Módulo da arquitetura (§3.4) | Porta (Protocolo) | Implementação (serviço / classe) | Algoritmo de apoio | Feature / tarefas |
|---|---|---|---|---|---|
| A. `DiagnosticEngine.analyze_anomalies(setor_id, janela_tempo) -> list[Ocorrencia]` | 4-A Diagnóstico | `src/services/motores.py::DiagnosticEngine` | `OccurrenceInvestigationService` (`services/occurrence_investigation.py`). Reúne ocorrências do repositório (mocks + F10) e calcula `hipoteses_indistinguiveis`. | `analysis/indistinguishability.py` | F04 — T04-01, T04-08 |
| B. `ObservabilityEngine.evaluate_virtual_sensor(node_id, tipo_sensor, cenario_ids) -> RecomendacaoSensor` (v1; na v2, `localizacao_id` e `horizonte` — cap. 3 §3.3.17) | 4-B Observabilidade | `motores.py::ObservabilityEngine` | `SensorEvaluationService.evaluate_virtual_sensor(localizacao_id, tipo_sensor, cenario_ids, horizonte)`; limiar lido de `regras-vN.toml`. | `analysis/observability.py`, `analysis/grafo.py` | F06 — T06-01, T06-02 |
| C. `RiskEngine.calculate_preventive_priorities(setor_id, reference_time, model_version) -> list[AvaliacaoPrioridade]` | 4-C Risco | `motores.py::RiskEngine` | `PriorityCalculationService` (`services/priority_service.py`) | `PredictiveFailureModel` (`analysis/predictive_models.py`) | F07 — T07-01..03 |
| D. `LeakDetectionEngine.detect_and_localize(setor_id, observation_window, model_version) -> ResultadoDeteccao` | 4-A (separação F10) | `motores.py::LeakDetectionEngine` | `LeakDetectionService` (`services/leak_detection_service.py`) | `analysis/leak_detection.py`, `analysis/leak_localization.py` | F10 — T10-02..04 |
| E. `SimulationEngine.run_simulation(cenario_id) -> list[ResultadoSimulacao]` (v1; na v2, `run_simulation(cenario_id, limite_amostra) -> ResultadoSimulacao` — cap. 3 §3.3.17) | 4-D Simulação | `motores.py::SimulationEngine` | `SimulationService.run_simulation` (`services/simulation_service.py`) sobre `SimulationAdapter`/`WNTRSimulationAdapter` | `simulation/wntr_adapter.py`, `services/scenario_diff.py` | F05 — T05-01..04 |

Outras equivalências de nome:

| Nos documentos | No código | Observação |
|---|---|---|
| `SimulationService.execute_scenario(cenario_id)` (F05 plan) | `SimulationService.run_simulation(cenario_id, limite_amostra)` (contrato v2) + `request_execution(cenario_id)` | O contrato prevalece. A execução real acontece numa tarefa do worker (CA-043). |
| `SimulationAdapter.execute_or_load(cenario)` (F05 plan) | mantido no ABC. `WNTRSimulationAdapter.simulate(...)` devolve a série colunar usada na persistência | `execute_or_load` converte a série para `ResultadoSimulacao` + `SerieResultado` (contrato v2). |
| `AlteracaoCenario` (arquitetura §3.4, F05 plan) | `Alteracao` (`models.py`) | O contrato prevalece. Bomba e válvula entram pelo DEC-031. |
| `HydraulicModelAdapter` × `WNTRSimulationAdapter` × `prepare_reference` (C-22) | `HydraulicModelAdapter` só lê arquivos (topologia-v1, mocks/hidraulica). `WNTRSimulationAdapter` executa WNTR e delega a preparação a `prepare_reference`. | Um executor WNTR, um leitor de artefatos. |
| `Nó`, `Ocorrência`, `Inspeção`, `Intervenção` (plans) | `No`, `Ocorrencia`, `Inspecao`, `Intervencao` | Classes reais de `models.py`. |
| "Relógio + agendador" (SDD §5.2) | o agendador registra a `liberacao_replay` devida a cada 1 s; o worker executa o tick numa transação | `implantacao.md` §5.2 e replay-temporal ("liberação apenas por tick do worker"); DEC-041 |
| `OccurrenceInvestigationService` (F08 plan, órfão) | `services/occurrence_investigation.py` | Passa a ter responsabilidade definida (motor A). |

---

## 2.5 Interfaces principais

Todas as datas são `datetime` **com timezone**. O relógio é injetado como `Relogio = Callable[[], datetime]`.
Os nomes seguem os planos quando eles existem e o contrato §5.2 para os motores.

### 2.5.1 Persistência — portas (`src/persistence/ports.py`)

```python
from collections.abc import Callable, Sequence
from contextlib import AbstractContextManager
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Generic, Protocol, TypeVar

from src.domain.hidraulica import ExecucaoCenario, SerieHidraulica
from src.domain.integracao import ConflitoImportacao, RegistroMapeamento, RegistroSemVinculo, RelatorioImportacao
from src.domain.replay import (AmostraLiberada, EstadoReproducao,
                               ResultadoLigacaoLiberado, ResultadoNoLiberado)
from src.domain.tarefas import AnalysisArtifact, AnalyticalTask, TipoTarefa
from src.replay.clock import ReplayClock
from src.replay.preparacao import PreparacaoValidada

E = TypeVar("E")
Transicao = Callable[[ReplayClock, datetime], tuple[ReplayClock, tuple[int, ...]]]


@dataclass(frozen=True, kw_only=True)
class VersaoEntidade(Generic[E]):
    entidade: E
    versao: int
    proveniencia: str            # DEC-033
    motivo: str
    registrado_por: str
    registrado_em: datetime
    lote_id: str | None


class EntityRepository(Protocol):
    """Entidades contratuais. IDs globalmente únicos. Nada é sobrescrito: cada mudança é uma nova versão."""
    def add(self, entity: object, *, proveniencia: str, motivo: str, registrado_por: str,
            lote_id: str | None = None) -> None: ...                    # versão 1; ID repetido -> ValueError
    def append_version(self, entity: object, *, motivo: str, registrado_por: str) -> int: ...
    def get(self, entity_type: type[E], entity_id: str, *, ate: datetime | None = None) -> E | None: ...
    def list_entities(self, entity_type: type[E], *, setor_id: str | None = None,
                      ate: datetime | None = None) -> list[E]: ...       # ate = instante simulado (não-futuro)
    def history(self, entity_type: type[E], entity_id: str) -> list[VersaoEntidade[E]]: ...


class PreparationRepository(Protocol):
    def importar(self, preparacao: PreparacaoValidada) -> str: ...        # 1 transação; mesmo hash -> no-op; ID com outro hash -> erro
    def obter(self, preparation_id: str) -> PreparacaoValidada | None: ...


class ReplayRepository(Protocol):
    """Escrita do replay. Usada só pelo worker e pelas ferramentas (papel aquagraph_worker)."""
    def criar(self, replay_id: str, preparation_id: str, *, solicitado_por: str) -> None: ...  # estado pendente; o 'iniciar' chega como tarefa controle_replay
    # comandos do operador: tarefas controle_replay (DEC-042), aplicadas por aplicar(); sem tabela de pedidos
    def aplicar(self, replay_id: str, transicao: Transicao, *, agora: datetime | None = None,
                motivo: str, tarefa_id: str | None = None) -> tuple[ReplayClock, tuple[int, ...]]: ...
        # FOR UPDATE; reidrata o ReplayClock; aplica a transição pura; grava liberações, cursor,
        # revision+1 e replay_transitions na MESMA transação. agora=None -> clock_timestamp() do banco.
    def marcar_ingerida(self, replay_id: str, indices: Sequence[int], agora: datetime) -> None: ...
    def marcar_analisada(self, replay_id: str, indices: Sequence[int], agora: datetime) -> None: ...
    def em_execucao(self) -> list[str]: ...


class ReplayReadRepository(Protocol):
    """Leitura para telas e análises. Por construção, não existe método que alcance amostra não liberada."""
    def ativo(self) -> EstadoReproducao | None: ...                       # reprodução compartilhada (única ativa)
    def estado(self, replay_id: str) -> EstadoReproducao: ...
    def amostras_liberadas(self, replay_id: str) -> list[AmostraLiberada]: ...
    def resultados_nos(self, replay_id: str, *, indices: Sequence[int] | None = None,
                       nos: Sequence[str] | None = None) -> list[ResultadoNoLiberado]: ...
    def resultados_ligacoes(self, replay_id: str, *, indices: Sequence[int] | None = None,
                            ligacoes: Sequence[str] | None = None) -> list[ResultadoLigacaoLiberado]: ...


class TaskRepository(Protocol):
    def enqueue(self, tarefa: AnalyticalTask) -> tuple[AnalyticalTask, bool]: ...   # (existente ou nova, criada?)
    def claim(self, executor_id: str, agora: datetime,
              tipos: frozenset[TipoTarefa] | None = None) -> AnalyticalTask | None: ...  # FOR UPDATE SKIP LOCKED
    def heartbeat(self, tarefa_id: str, executor_id: str, agora: datetime) -> bool: ...
    def complete(self, tarefa_id: str, executor_id: str, agora: datetime, *,
                 resultado_ref: str | None, artefato_ref: str | None) -> None: ...
    def fail(self, tarefa_id: str, executor_id: str, agora: datetime, *, erro_resumido: str,
             log_ref: str | None, nova_tentativa_em: datetime | None) -> None: ...
    def recover_abandoned(self, agora: datetime, prazo: timedelta) -> list[str]: ...
    def cancel(self, tarefa_id: str, agora: datetime, motivo: str) -> None: ...
    def get(self, tarefa_id: str) -> AnalyticalTask | None: ...
    def list_recent(self, *, limite: int = 50) -> list[AnalyticalTask]: ...


class ArtifactRepository(Protocol):
    def register(self, artefato: AnalysisArtifact) -> None: ...
    def get(self, artefato_id: str) -> AnalysisArtifact | None: ...


class ImportRepository(Protocol):
    def batch_by_hash(self, fonte: str, arquivo_sha256: str) -> RelatorioImportacao | None: ...
    def save_batch(self, relatorio: RelatorioImportacao, sem_vinculo: Sequence[RegistroSemVinculo],
                   conflitos: Sequence[ConflitoImportacao]) -> None: ...
    def recent(self, limite: int = 20) -> list[RelatorioImportacao]: ...


class MappingRepository(Protocol):
    def load(self) -> list[RegistroMapeamento]: ...
    def upsert(self, registro: RegistroMapeamento, *, responsavel: str, agora: datetime) -> None: ...  # auditado


class ScenarioRunRepository(Protocol):
    def save_run(self, execucao: ExecucaoCenario, serie: SerieHidraulica) -> None: ...       # só índices <= limite_amostra
    def run_by_task(self, tarefa_id: str) -> ExecucaoCenario | None: ...                     # efeito idempotente
    def latest_run(self, cenario_id: str) -> ExecucaoCenario | None: ...
    def node_results(self, run_id: str, *, nos: Sequence[str] | None = None) -> list[ResultadoNoLiberado]: ...
    def link_results(self, run_id: str, *, ligacoes: Sequence[str] | None = None) -> list[ResultadoLigacaoLiberado]: ...


class NetworkElementRepository(Protocol):
    def importar(self, rede_versao: str, elementos: Sequence["ElementoRede"]) -> int: ...   # topologia-v1; idempotente
    def listar(self, rede_versao: str) -> list["ElementoRede"]: ...                         # tipo, IDs, x/y de desenho


class HeartbeatRepository(Protocol):
    def beat(self, componente: str, instancia: str, agora: datetime) -> None: ...
    def status(self) -> list["SinalProcesso"]: ...                                          # worker, agendador


class Repositorios(Protocol):
    entidades: EntityRepository
    preparacoes: PreparationRepository
    replay: ReplayRepository
    replay_leitura: ReplayReadRepository
    tarefas: TaskRepository
    artefatos: ArtifactRepository
    importacoes: ImportRepository
    mapeamentos: MappingRepository
    elementos: NetworkElementRepository
    cenarios: ScenarioRunRepository
    heartbeats: HeartbeatRepository
    def transacao(self) -> AbstractContextManager["Repositorios"]: ...   # tudo dentro do bloco: uma transação
```

As implementações em memória (`RepositoriosMemoria`) usam o `DataStore` para a versão 1 de cada
entidade, o que preserva a unicidade global de IDs já testada. As versões seguintes vão para um
log append-only paralelo. Um `threading.RLock` emula `FOR UPDATE`. `transacao()` restaura o estado se
houver exceção. A paridade com o PostgreSQL é garantida por um **mixin de contrato** executado
contra as duas implementações (2.6.7).

### 2.5.2 Integração — adaptadores e `DataIntegrationService`

```python
# src/domain/integracao.py (resumo)
@dataclass(frozen=True, kw_only=True)
class RegistroFonte:                 # saída de "Receber": nada validado ainda
    fonte: str                       # "gis" | "scada" | "manutencao" | "hidraulica" | "mapeamento"
    tipo_entidade: str               # "Trecho", "Sensor", "Leitura", ...
    id_externo: str | None
    posicao: int                     # ordem no arquivo (auditoria)
    dados: dict[str, object]         # payload bruto, sem coerção

# src/adapters/base_adapter.py
class BaseAdapter(ABC):
    fonte: ClassVar[str]
    versao: ClassVar[str]            # gravada na proveniência do lote
    @abstractmethod
    def load(self, path: Path) -> list[RegistroFonte]: ...

# src/services/integration_service.py
class DataIntegrationService:
    def __init__(self, repos: Repositorios, adaptadores: Mapping[str, BaseAdapter],
                 regras: Regras, relogio: Relogio) -> None: ...
    def import_source(self, fonte: str, caminho: Path, *, responsavel: str) -> RelatorioImportacao: ...
        # 1 Receber (adaptador) → 2 Validar (tipos/obrigatórios; inválidos sinalizados, não descartados)
        # → 3 Normalizar (normalization.py) → 4 Vincular (TabelaMapeamento; sem vínculo → quarentena)
        # → 5 Registrar (entidades + lote + conflitos com os dois lados) → 6 Disponibilizar.
        # Idempotente por (fonte, sha256 do arquivo): reimportar devolve o relatório anterior sem novos efeitos.
    def import_all(self, diretorio_mocks: Path, *, responsavel: str) -> list[RelatorioImportacao]: ...
    def recent_reports(self) -> list[RelatorioImportacao]: ...
```

Desvio registrado: o F01 plan escreve `load(path) -> list[DomainEntity]`. Aqui o adaptador
devolve `RegistroFonte`, porque registros inválidos ou sem vínculo **não podem** virar dataclass
válida e mesmo assim precisam ser preservados (F01 regra 6; contracts §4; DEC-039).
O F01 plan deve ser atualizado junto com a T01-02.

### 2.5.3 Replay — núcleo, serviço e worker

```python
# src/replay/clock.py — acréscimos ADITIVOS (os 6 testes atuais continuam válidos)
class ReplayClock:
    @classmethod
    def reidratar(cls, replay_id: str, preparation_id: str, sample_count: int, *, state: str, cursor: int,
                  active_elapsed: timedelta, last_real_at: datetime | None) -> "ReplayClock": ...
        # valida: -1 <= cursor < sample_count; estado compatível com cursor; timezone obrigatório
    def falhar(self, now: datetime, motivo: str) -> "ReplayClock": ...   # pendente/executando/pausada -> falhou
    def encerrar(self, now: datetime) -> "ReplayClock": ...              # pendente/executando/pausada -> encerrada (v2; DEC-041)

# src/replay/preparacao.py
@dataclass(frozen=True, kw_only=True)
class PreparacaoValidada:
    id: str; scenario_id: str; network_sha256: str; manifest_sha256: str  # SHA-256 dos bytes LF versionados (DEC-041)
    simulated_start: datetime; sample_step_s: int; sample_count: int; source: str
    manifest: dict; diretorio: Path
def carregar_preparacao(diretorio: Path) -> PreparacaoValidada: ...
    # exige status 'passed', contract_version 1, hashes de manifest['files'], contagens (169/16.393/20.111
    # em reference-v1), índices 0..n-1 contíguos, elapsed = i*3600, simulated_at = start + i h

# src/services/replay_service.py
class ReplayService:
    def __init__(self, repos: Repositorios, relogio: Relogio, regras: Regras) -> None: ...
    def criar(self, preparation_id: str, *, solicitado_por: str) -> str: ...      # novo ID; nunca reaproveita
    def pedir(self, replay_id: str, acao: Literal["iniciar", "pausar", "retomar", "encerrar"], *,
              solicitado_por: str) -> AnalyticalTask: ...                        # enfileira 'controle_replay' (DEC-042)
    def aplicar_controle(self, tarefa: AnalyticalTask) -> None: ...              # handler 'controle_replay' (worker); 'encerrar' -> encerrada
    def registrar_liberacoes_devidas(self) -> list[AnalyticalTask]: ...          # agendador, a cada 1 s; chave replay:{id}:{indice}
    def liberar(self, tarefa: AnalyticalTask) -> tuple[int, ...]: ...            # handler 'liberacao_replay' (worker); idempotente
    def falhar(self, replay_id: str, motivo: str) -> None: ...
    def estado_ativo(self) -> EstadoReproducao | None: ...                       # leitura (UI, serviços)
    def estado_operacional(self) -> EstadoOperacionalDTO: ...                    # leitura da faixa: estado_replay, cursor, instante,
        # processamento ('ativo' | 'indisponivel', pelo heartbeat do worker × [operacao] worker_sem_sinal_s) e segundos_sem_sinal
```

Entrada em `falhou` (DEC-041):
1. Preparação não `passed` ou hash divergente ao iniciar.
2. Amostra liberada com linhas incompletas. Isso é falha de dados, e não ausência de anomalia (CA-042).
3. Três ticks seguidos com falha (exceção com rollback ou erro de banco persistente).

O comando `encerrar` do operador leva ao estado terminal **`encerrada`** (v2), que não é falha:
a faixa mostra "Reprodução encerrada pelo operador", sem alerta (DEC-041, DEC-042).

A recuperação sempre cria uma nova reprodução, com **novo ID**. O relógio real que retrocede não
derruba o worker e **não conta** como falha para o item 3: ele registra o evento e pula o tick até
`agora >= last_real_at` (`test_replay_service`: relógio injetado que recua não leva a `falhou`).

### 2.5.4 Simulação — um único adaptador WNTR

```python
# src/domain/hidraulica.py — valor puro, sem wntr
@dataclass(frozen=True, kw_only=True)
class SerieHidraulica:                       # colunar: eficiente para COPY e para ΔP/ΔQ
    rede_sha256: str
    motor: str                               # "WNTR 1.5.0 / EPANET 2.2"
    proveniencia: Literal["simulado", "ilustrativo"]
    instantes_s: tuple[int, ...]
    nos: tuple["LinhaNo", ...]               # (indice, no_id nativo, tipo, pressao_mca, carga_m, demanda_ls, trace_pct)
    ligacoes: tuple["LinhaLigacao", ...]     # (indice, ligacao_id, tipo, montante, jusante, vazao_ls, velocidade_ms|None, perda_m, estado)
    convergiu: bool
    avisos: tuple[str, ...]

# src/simulation/adapter_interface.py
TipoAlteracao = Literal["no.multiplicador_demanda", "no.demanda_adicional_ls", "no.coef_emissor",
                        "trecho.vazamento_ls", "trecho.estado_operacional",
                        "bomba.estado_operacional", "bomba.velocidade_relativa"]   # pares (componente_tipo, campo) do contrato v2 (cap. 3 §3.3.13-A; DEC-031)

class SimulationAdapter(ABC):                # F05 plan (T05-01)
    @abstractmethod
    def execute_or_load(self, cenario: Cenario) -> ResultadoSimulacao: ...
    @abstractmethod
    def simulate(self, alteracoes: Sequence[Alteracao], *, ate_indice: int) -> SerieHidraulica: ...
    @abstractmethod
    def alteracoes_suportadas(self) -> frozenset[TipoAlteracao]: ...

# src/simulation/wntr_adapter.py — único executor WNTR; `import wntr` só dentro dos métodos
class WNTRSimulationAdapter(SimulationAdapter):
    VERSAO_WNTR = "1.5.0"
    def __init__(self, inp: Path, provenance: Path, *, dir_temporario: Path) -> None: ...  # confere o sha256 do .inp
    def prepare_reference(self, output: Path, *, scenario_id: str, simulated_start: datetime) -> Path: ...  # delega a preparation.py
    def export_topology(self, output: Path) -> Path: ...           # topologia-v1: x/y de DESENHO, crs=null
    def simulate(self, alteracoes, *, ate_indice) -> SerieHidraulica: ...
    def execute_or_load(self, cenario) -> ResultadoSimulacao: ...  # referência: lê o artefato preparado
    def alteracoes_suportadas(self) -> frozenset[TipoAlteracao]: ...
```

Regras de execução, verificadas no WNTR 1.5.0 em 2.11, E1:
- Cada execução **recarrega o `.inp`** (0,01 s) ou trabalha numa cópia profunda (0,03 s). A referência em disco nunca é escrita. A cópia isolou o original.
- **Demanda**: ajustar `junction.demand_timeseries_list[0].base_value`.
- **Vazamento**: `junction.emitter_coefficient`, com expoente 0,5 e coeficiente em SI (m³/s/m^0,5). O adaptador converte "q L/s a p mca" e documenta a conversão. `add_leak` só funciona no `WNTRSimulator` (PDD), e a Net3 usa DDA com `EpanetSimulator`.
- **Bomba desligada ou tubulação fechada**: além de `initial_status`, o adaptador **remove os controles cuja ação tem como alvo esse elemento**. A Net3 tem 18 controles: 14 por horário na bomba 10, 2 por nível do Tanque 1 na bomba 335 e 2 no tubo 330. Sem essa remoção, os controles podem reabrir o elemento; por exemplo, o controle 15 abre a bomba 335 quando o Tanque 1 fica abaixo de 5,21 m.
  No E1, os controles foram selecionados por `ctl.requires()`, que também lista o objeto da condição (Tanque 1). O critério "alvo da ação" deve ser implementado e testado na T05-02.
- **Velocidade de bomba**: `pump.base_speed`. O atributo existe; o efeito na vazão (a bomba 10 só abre à 01:00) está **a verificar** na T05-02.
- **Válvula**: a Net3 tem 0 válvulas; a Tela 2 não oferece válvula no MVP (DEC-031).
- **Vazamento em tubulação** (`trecho.vazamento_ls`): divisão da tubulação no ponto médio (`wntr.morph.split_pipe`) + demanda constante no nó criado. Exercitado no planejamento (`critica_viab/split_dq.py`): o `T-151` vai de `15` a `143` no `.inp`; depois da divisão, `151` liga `15` ao nó novo `L-151` e `151-B` liga `L-151` a `143`; com 10 L/s, max|ΔQ| = 0 na metade que mantém o ID `151` e 10 L/s na `151-B`. **Regra de extração fixada na T05-02.d** (em `extracao.py`):
  - a vazão do `T-151` é a do segmento do **lado de alimentação na referência** (de onde a água chega; aqui `151-B`, a partir do `N-143`), que inclui o vazamento; as duas metades ficam na série como metadado (`partes`);
  - o nó criado vira o pseudo-elemento "Ponto de vazamento" `PV-T-151`, fora de `network_elements` e das junções de nós; nenhum ID não canônico (`L-151`, `151-B`) chega a `scenario_*_results`;
  - `test_wntr_adapter` verifica |ΔQ(T-151, C-ALT-01 × referência)| ≈ 10 L/s e a ausência de IDs não canônicos nos resultados.
- A série é **truncada em `ate_indice` = `limite_amostra`** antes de qualquer persistência (DEC-043).
- A proveniência é `simulado` (WNTR real, Etapa B). `ilustrativo` vale só para o caso "Carregar Resultado Ilustrativo" (`mocks/hidraulica/resultados_ilustrativos.json`).
- `preparation.py` só é refatorado para compartilhar `extracao.py`. A regressão é regerar a referência num diretório temporário e conferir os hashes dos CSVs contra `reference-v1/manifest.json`; a sonda já reproduziu os CSVs byte a byte.

### 2.5.5 Serviços por feature (F02–F10)

```python
# F02/F03/F04 — src/services/network_query.py (+ DTOs no mesmo módulo)
class NetworkQueryService:
    def get_sectors(self) -> list[SectorSummary]: ...                     # único: net3 (DEC-028)
    def get_sector_detail(self, sector_id: str) -> SectorDetail: ...      # replay ativo resolvido internamente
    def get_pipe_detail(self, pipe_id: str) -> PipeDetail: ...            # + DadosHidraulicos (hydraulic_data.py)
    def get_occurrence_detail(self, occurrence_id: str) -> OccurrenceDetail: ...
    def get_replay_status(self) -> EstadoReproducao | None: ...
    def get_map_snapshot(self, camada: Literal["pressao", "vazao", "cadastro", "prioridade"]) -> InstantaneoMapa: ...

# F02 — src/services/alert_service.py
class AlertService:
    def derive(self, setor_id: str, instante_referencia: datetime) -> list[Alerta]: ...
        # sensor sem comunicação, leitura desatualizada (2 h/24 h em tempo SIMULADO), ocorrência aberta,
        # falha de dados (CA-042); cada alerta cita a regra e versao_regras

# F03 — src/services/hydraulic_data.py
class HydraulicDataService:
    def for_pipe(self, trecho_id: str, replay_id: str, indice: int) -> DadosHidraulicos: ...
        # pressão dos NÓS extremos; vazão/velocidade do TRECHO; bomba sem velocidade -> None (nunca 0)

# Tela 1 — src/services/simulated_telemetry.py
class SimulatedTelemetryService:
    def ingerir(self, replay_id: str, indices: Sequence[int]) -> int: ...       # na liberação (handler liberacao_replay): Leituras + eventos derivados; marca ingested_at
    def readings(self, sensor_id: str, *, ate_indice: int | None = None) -> list[Leitura]: ...
        # Leituras gravadas na ingestão (perfil de telemetria; lacuna = valor None), só até o cursor;
        # atualidade reavaliada no cursor; p < 0 → validade suspeita (DEC-034)

# F04 — src/services/occurrence_investigation.py   (DiagnosticEngine)
class OccurrenceInvestigationService:
    def analyze_anomalies(self, setor_id: str, janela_tempo: IntervaloTempo) -> list[Ocorrencia]: ...
    def assess_hypotheses(self, ocorrencia_id: str) -> AvaliacaoHipoteses: ...      # CA-007, limiar versionado; só no handler
        # 'avaliacao_hipoteses' (worker), nunca na renderização; grava ComparacaoCenarios + nova versão da ocorrência (DEC-044)
    def simulator_context(self, ocorrencia_id: str) -> ContextoInvestigacao: ...    # payload "Investigar no Simulador"

# F05 — src/services/simulation_service.py   (SimulationEngine)
class SimulationService:
    def create_alternative_scenario(self, base_id: str, nome: str, alteracoes: list[Alteracao], *,
                                    contexto: ContextoInvestigacao | None = None) -> Cenario: ...
        # snapshot: rede_versao, preparacao_base_id; a base nunca é alterada (limite_amostra é fixado na execução)
    def request_execution(self, cenario_id: str, *, origem: OrigemTarefa = "interface") -> AnalyticalTask: ...
        # chave_idempotencia = f"simulacao:{cenario_id}:{hash das alteracoes}:{limite_amostra}"
    def run_simulation(self, cenario_id: str, limite_amostra: int) -> ResultadoSimulacao: ...  # só no worker; série em SerieResultado
    def load_illustrative(self, cenario_id: str) -> ExecucaoCenario: ...            # badge ILUSTRATIVO
    def scenario_view(self, cenario_id: str) -> VisaoCenario: ...                   # estado_resultado: pendente_execucao | em_execucao | simulado | ilustrativo | falhou
    def compare_scenarios(self, cenario_ids: list[str], horizonte: IntervaloTempo) -> ComparacaoCenarios: ...
    def save_technical_opinion(self, cenario_id: str, texto: str, autor: str) -> ParecerTecnico: ...

# F05 — src/services/scenario_diff.py (função pura)
def calcular_deltas(ref: SerieHidraulica, alt: SerieHidraulica, *, ate_indice: int) -> ComparacaoCenarios: ...

# F06 — src/services/sensor_evaluation.py   (ObservabilityEngine)
class SensorEvaluationService:
    def evaluate_virtual_sensor(self, localizacao_id: str, tipo_sensor: Literal["pressao", "vazao"],
                                cenario_ids: list[str], horizonte: IntervaloTempo) -> RecomendacaoSensor: ...
        # o sensor virtual NÃO é persistido como Sensor (imutabilidade do estado observado)

# F07 — src/services/priority_service.py   (RiskEngine)
class PriorityCalculationService:
    def calculate_preventive_priorities(self, setor_id: str, reference_time: datetime,
                                        model_version: str) -> list[AvaliacaoPrioridade]: ...
    def train(self, dataset_id: str, data_corte: datetime) -> AnalysisArtifact: ...  # tarefa 'treinamento': JSON com parâmetros,
        # importâncias, métricas e hash; sem pickle/joblib. A 'priorizacao' reconstrói o modelo do mesmo dataset e confere o hash (DEC-047)
    def latest(self, setor_id: str) -> list[AvaliacaoPrioridade]: ...                # leitura da Tela 1
        # saída marcada "sintética/não validada" enquanto a PND-011 estiver aberta (DEC-047)

# F08 — src/services/field_result_service.py
class FieldResultService:
    def record_inspection(self, inspecao: Inspecao) -> Inspecao: ...
    def record_intervention(self, intervencao: Intervencao) -> Intervencao: ...
    def transition_occurrence(self, ocorrencia_id: str, novo_status: str, *, justificativa: str,
                              autor: str) -> Ocorrencia: ...
        # tabela de transições de DEC-048; laudo e transição numa única repos.transacao()

# F08 — src/services/inspection_suggestion.py (pura)
def sugerir_metodo_alternativo(inspecao: Inspecao) -> str | None: ...

# F10 — src/services/leak_detection_service.py   (LeakDetectionEngine)
class LeakDetectionService:
    def detect_and_localize(self, setor_id: str, observation_window: IntervaloTempo,
                            model_version: str) -> ResultadoDeteccao: ...
        # só amostras liberadas (RNF-014); score com calibrado=False; nunca substitui hipóteses (F04)

# Fila — src/services/task_service.py
class TaskService:
    def enqueue(self, tipo: TipoTarefa, origem: OrigemTarefa, parametros: dict, *, chave_idempotencia: str,
                prioridade: int = 5, janela_id: str | None = None, rede_versao: str | None = None,
                modelo_versao: str | None = None, limite_tentativas: int = 3) -> AnalyticalTask: ...
    def status(self, tarefa_id: str) -> AnalyticalTask | None: ...
    def recent(self, limite: int = 50) -> list[AnalyticalTask]: ...
```

Toda saída da Camada 4 leva uma `Ancoragem` com `versao_topologia` (sha256 da rede),
`intervalo_temporal_referencia`, `versao_regras` e `cenario_base_id` (`docs/dados.md` §5). As
tarefas guardam `rede_versao` e `modelo_versao` (CA-049).

### 2.5.6 Fila `AnalyticalTask`, worker e agendador

```python
# src/tasks/handlers.py
Handler = Callable[[ContextoAplicacao, AnalyticalTask], "ResultadoTarefa"]
HANDLERS: dict[TipoTarefa, Handler] = {
    "liberacao_replay": executar_liberacao, # leve, no laço principal: ReplayService.liberar + ingestão (DEC-041)
    "controle_replay":  executar_controle,  # leve, no laço principal: ReplayService.aplicar_controle (DEC-042)
    "simulacao":   executar_simulacao,    # SimulationService.run_simulation; idempotente por tarefa_id; se o cenário tem
                                          # hipotese_id, enfileira 'avaliacao_hipoteses' ao concluir
    "avaliacao_hipoteses": executar_avaliacao_hipoteses,  # OccurrenceInvestigationService.assess_hypotheses (DEC-044);
                                          # chave hipoteses:{ocorrencia_id}:{min(limite_amostra)}; também pela ação "Reavaliar Hipóteses"
    "deteccao":    executar_deteccao,     # LeakDetectionService; chave deteccao:{replay}:{indice}; marca analyzed_at
    "localizacao": executar_localizacao,
    "priorizacao": executar_priorizacao,  # PriorityCalculationService.calculate_preventive_priorities
    "treinamento": executar_treinamento,  # PriorityCalculationService.train → AnalysisArtifact
    "ingestao":    executar_ingestao,     # DataIntegrationService.import_all (idempotente por hash)
}   # 'backup' não roda localmente; só na implantação (deploy/backup) — DEC-053

# src/tasks/executor.py
class Executor(Protocol):
    def iniciar(self, tarefa: AnalyticalTask) -> None: ...
    def consultar(self) -> "EstadoExecucao": ...  # ocioso | executando | concluida(ref) | falhou(erro)
    def interromper(self) -> None: ...
class InlineExecutor: ...         # testes: executa o handler no mesmo processo
class SubprocessExecutor: ...     # filho spawn REUTILIZÁVEL (importa wntr uma vez); envia só o tarefa_id por Pipe;
                                  # o filho cria seu ContextoAplicacao (papel worker) e persiste o resultado;
                                  # o filho grava log no próprio arquivo (worker-filho-<pid>.log), nunca no do pai;
                                  # se o limite estoura ou o filho cai: terminate() + novo filho

# src/tasks/worker.py
class Worker:
    def __init__(self, contexto: ContextoAplicacao, executor: Executor, *, executor_id: str,
                 relogio: Relogio, intervalo_s: float = 1.0) -> None: ...
    def run_once(self) -> "CicloWorker": ...
        # 1 heartbeat do processo; 2 tarefas leves do replay (controle_replay, liberacao_replay), inline e em ordem;
        # 3 tarefa pesada em curso: heartbeat, limite, conclusão/falha com backoff; 4 se ocioso: claim + iniciar no filho
    def run_forever(self, parar: threading.Event | None = None) -> None: ...
def main() -> int: ...            # python -m src.tasks.worker

# src/tasks/scheduler.py
ROTINAS = (
    Rotina("liberacao_replay",    intervalo=timedelta(seconds=1)),    # liberação devida de cada reprodução em execução (DEC-041)
    Rotina("reconciliar_tarefas", intervalo=timedelta(seconds=30)),   # recover_abandoned (CA-041)
    Rotina("ingestao_mocks",      intervalo=timedelta(minutes=15)),   # 'ingestao' (proposto, não validado)
    Rotina("priorizacao",         intervalo=timedelta(minutes=24)),   # 1 dia simulado = 24 min reais (proposto)
)
def criar_agendador(contexto: ContextoAplicacao) -> "BlockingScheduler": ...  # max_instances=1, coalesce=True
def main() -> int: ...            # pg_try_advisory_lock(chave derivada do schema: um agendador por schema, o que permite o
                                  # schema aquagraph_capturas das capturas); se outro agendador do mesmo schema está ativo: sai com código 2
```

Semântica, conforme `contracts/README.md` §5.4 e `docs/implantacao.md` §4:
- A reivindicação é **atômica e curta**. O experimento E4 compilou a forma `UPDATE … WHERE id = (SELECT … FOR UPDATE SKIP LOCKED) RETURNING`. Nenhuma transação fica aberta durante o processamento.
- `chave_idempotencia` é UNIQUE e o enfileiramento usa `INSERT … ON CONFLICT DO NOTHING RETURNING`. Não há promessa de "exatamente uma vez": os efeitos são idempotentes. Por exemplo, a execução de cenário é chaveada pelo `tarefa_id`.
- **Uma tarefa pesada por vez** por worker, no processo filho. As tarefas leves do replay (`liberacao_replay`, `controle_replay`) são reivindicadas com prioridade e executadas no processo principal, sem esperar a pesada.
- Limites por tipo, propostos e não validados: simulação 120 s, avaliação de hipóteses 60 s, detecção 60 s, priorização 300 s, treinamento 900 s, ingestão 300 s. Tentativas: 3 (simulação: 2, DEC-045), com backoff de 10 s × 2ⁿ. Uma tarefa é considerada abandonada sem heartbeat por 30 s.
- A origem das tarefas disparadas pela liberação é `agendador` ("rotina automática"). Se o PO quiser `sistema`, a mudança entra no DEC-032.

### 2.5.7 Assistente (F09, opcional, por último)

```python
# src/assistant/llm_client.py
class LocalLLMClient(ABC):                                       # assinatura do F09 plan
    @abstractmethod
    def generate_response(self, prompt: str, tools: list[dict[str, Any]]) -> dict[str, Any]: ...
class OllamaClient(LocalLLMClient):
    def __init__(self, url: str, modelo: str, *, timeout_s: float, concorrencia: int,
                 token: str | None = None) -> None: ...          # urllib (biblioteca padrão); semáforo de processo
class ToolRegistry:
    PERMITIDAS = frozenset({"buscar_trecho", "buscar_leituras", "buscar_ocorrencia", "preparar_cenario_rascunho"})
    def register(self, nome: str, funcao: Callable[..., dict[str, Any]], esquema: dict[str, Any]) -> None: ...  # recusa fora da allowlist
    def call(self, nome: str, argumentos: dict[str, Any]) -> dict[str, Any]: ...  # valida argumentos e limites
    def schemas(self) -> list[dict[str, Any]]: ...

# src/assistant/service.py
class AssistantService:                                          # assinatura do F09 plan
    def __init__(self, llm_client: LocalLLMClient, tool_registry: ToolRegistry) -> None: ...
    def process_query(self, request: dict[str, Any]) -> dict[str, Any]: ...  # AssistantQueryRequest → Response (§5.3)
class AssistenteIndisponivel:                                    # objeto nulo (DEC-011)
    def process_query(self, request: dict[str, Any]) -> dict[str, Any]: ...  # status "indisponivel"; a UI mostra o texto canônico
```

O assistente roda no processo do Web App, que é o servidor do Streamlit. Ele chama o endpoint
configurado: `127.0.0.1:11434` em desenvolvimento e o endereço Tailscale na VPS. A concorrência
padrão é 1. Não há acesso a SQL, shell ou Python arbitrário. `preparar_cenario_rascunho` cria só
um `Cenario` em `rascunho`, e quem executa é o operador. A instalação do Ollama exige nova
confirmação do usuário.

### 2.5.8 Configuração e raiz de composição

```python
# src/config.py
@dataclass(frozen=True, kw_only=True)
class ConfiguracaoBanco:
    host: str; porta: int; nome: str; usuario: str; schema: str; papel: str | None; timeout_conexao_s: int
    pool_tamanho: int; pool_extra: int; sem_pool: bool   # 2/2 app e worker; 1/1 filho e agendador; sem_pool (NullPool) em ferramentas e testes (DEC-026 item 6)

@dataclass(frozen=True, kw_only=True)
class Configuracao:
    perfil: Literal["dev", "teste", "producao"]
    persistencia: Literal["postgres", "memoria"]
    banco: ConfiguracaoBanco | None
    dir_dados: Path                       # artefatos/, logs/, tmp/ — fora do repositório
    preparacao: Path; topologia: Path; mocks: Path
    regras_versao: str                    # "regras-v1"
    fuso_exibicao: str                    # DEC-035
    worker: "ConfiguracaoWorker"          # intervalo 1 s, heartbeat 5 s, abandono 30 s, limites por tipo, tentativas
    assistente: "ConfiguracaoAssistente"  # habilitado=False, url, modelo, timeout, concorrência
    log: "ConfiguracaoLog"                # nível, formato json/texto

def carregar_configuracao(ambiente: Mapping[str, str] | None = None,
                          arquivo_env: Path | None = None) -> Configuracao: ...  # sem python-dotenv
def carregar_regras(versao: str, diretorio: Path) -> "Regras": ...              # lê config/regras-vN.toml (tomllib)

# src/bootstrap.py
@dataclass(frozen=True)
class ContextoAplicacao:
    config: Configuracao; regras: "Regras"; repos: Repositorios
    consulta: NetworkQueryService; alertas: AlertService; telemetria: SimulatedTelemetryService
    replay: ReplayService; tarefas: TaskService; integracao: DataIntegrationService
    investigacao: OccurrenceInvestigationService; simulacao: SimulationService
    sensores: SensorEvaluationService; prioridade: PriorityCalculationService
    campo: FieldResultService; deteccao: LeakDetectionService
    assistente: ServicoAssistente         # AssistantService ou AssistenteIndisponivel

def criar_contexto(config: Configuracao, *, papel: str | None = None,
                   relogio: Relogio = agora_utc, repos: Repositorios | None = None) -> ContextoAplicacao: ...
```

Estrutura e conteúdo inicial de `config/regras-v1.toml`: cap. 1 §1.5 (DEC-019), com as seções `[meta]`, `[atualidade]`,
`[validacao_fisica]`, `[discriminacao]`, `[tela2]`, `[simulacao]`, `[tarefas]`, `[operacao]`, `[severidade]`, `[f06]`, `[f07]`, `[f08]`,
`[f10]` e `[f09]`. Cada análise grava `versao_regras`. O `criar_engine` usa `pool_pre_ping=True` e `pool_recycle=1800` em todo
engine com pool, para que o contexto guardado em `st.cache_resource` sobreviva a um `postgres_dev.ps1 -Action Stop/Start`.

---

## 2.6 Persistência

### 2.6.1 Princípios

1. **PostgreSQL 17 é canônico** para preparação, replay, entidades, integração, tarefas, artefatos e cenários (DEC-040; DEC-006 fica anotada como substituída). O `DataStore` em memória continua **intacto** e serve aos testes de domínio e ao perfil `memoria`.
2. Um **schema único `aquagraph`**. O SQL das migrações **não qualifica o schema**: ele vem do `search_path`, o que permite um schema temporário por classe de teste.
3. Tudo usa `timestamptz`. A sessão roda em UTC (verificado: `TimeZone=UTC`). O fuso de exibição é decisão de UI.
4. **Append-only** onde há história: preparações, séries, versões de entidade, laudos, auditoria, transições e execuções. Gatilhos rejeitam UPDATE, DELETE e TRUNCATE.
5. **Não-futuro em profundidade.** Primeiro, a API dos repositórios não expõe amostras não liberadas. Depois, as views atravessam `replay_releases` e filtram pelo cursor. Por fim, o papel do app não tem SELECT nas tabelas completas. A terceira camada é **fronteira** para o Web App, que entra pelo login `aquagraph_app_login` também em desenvolvimento; para worker, agendador e ferramentas, que em desenvolvimento entram como o dono `aquagraph_dev` com `SET ROLE`, ela só **valida os GRANTs** (o dono pode `RESET ROLE`); na VPS vale para todos (2.6.4).
6. **Arquivos grandes fora do banco.** Datasets F10, relatórios e métricas ficam em `AQUAGRAPH_DIR_DADOS/artefatos/<tipo>/<sha256>.<ext>`, com metadados em `analysis_artifacts` (contracts §5.5). Formatos: JSON e CSV. **Nenhum modelo é serializado** com `pickle` nem `joblib` (baseado em pickle): a F07 grava só parâmetros, importâncias, métricas e hash em JSON, e a tarefa `priorizacao` reconstrói o modelo de forma determinística a partir do dataset versionado, conferindo o hash (DEC-047, item 12).

### 2.6.2 Esquema — referência hidráulica e replay (`0001_replay_temporal.py`)

Os nomes de tabelas e colunas seguem `contracts/replay-temporal.md` v1. Os acréscimos da v2 estão
marcados.

```sql
CREATE TABLE hydraulic_preparations (
  id               text PRIMARY KEY,                       -- manifest.id (net3-preparation-<uuid>)
  scenario_id      text NOT NULL,
  network_sha256   char(64) NOT NULL,
  manifest_sha256  char(64) NOT NULL UNIQUE,               -- SHA-256 dos bytes LF versionados (v2; DEC-041)
  simulated_start  timestamptz NOT NULL,
  sample_step_s    integer NOT NULL CHECK (sample_step_s = 3600),
  sample_count     integer NOT NULL CHECK (sample_count > 0),
  source           text NOT NULL CHECK (source = 'simulado'),
  contract_version integer NOT NULL,
  manifest         jsonb NOT NULL,
  created_at       timestamptz NOT NULL DEFAULT now()
);
CREATE TABLE hydraulic_samples (
  preparation_id text NOT NULL REFERENCES hydraulic_preparations,
  sample_index   integer NOT NULL CHECK (sample_index >= 0),
  elapsed_s      integer NOT NULL CHECK (elapsed_s >= 0),
  simulated_at   timestamptz NOT NULL,
  PRIMARY KEY (preparation_id, sample_index)
);
CREATE TABLE hydraulic_node_results (
  preparation_id text NOT NULL, sample_index integer NOT NULL, node_id text NOT NULL,
  node_type text NOT NULL CHECK (node_type IN ('Junction','Reservoir','Tank')),
  pressao_mca double precision NOT NULL,                   -- negativas preservadas (sem coerção)
  carga_hidraulica_m double precision NOT NULL, demanda_ls double precision NOT NULL,
  qualidade_trace_pct double precision NOT NULL,
  PRIMARY KEY (preparation_id, sample_index, node_id),
  FOREIGN KEY (preparation_id, sample_index) REFERENCES hydraulic_samples
);
CREATE INDEX hydraulic_node_results_no ON hydraulic_node_results (preparation_id, node_id, sample_index);
CREATE TABLE hydraulic_link_results (
  preparation_id text NOT NULL, sample_index integer NOT NULL, link_id text NOT NULL,
  link_type text NOT NULL CHECK (link_type IN ('Pipe','Pump','Valve')),
  no_montante_id text NOT NULL, no_jusante_id text NOT NULL,
  vazao_ls double precision NOT NULL, velocidade_ms double precision, perda_carga_m double precision NOT NULL,
  estado_codigo smallint NOT NULL,
  CHECK (link_type <> 'Pump' OR velocidade_ms IS NULL),    -- bomba sem velocidade: vazio, nunca zero
  PRIMARY KEY (preparation_id, sample_index, link_id),
  FOREIGN KEY (preparation_id, sample_index) REFERENCES hydraulic_samples
);
CREATE INDEX hydraulic_link_results_lig ON hydraulic_link_results (preparation_id, link_id, sample_index);

CREATE TABLE replay_runs (
  id text PRIMARY KEY, preparation_id text NOT NULL REFERENCES hydraulic_preparations,
  state text NOT NULL CHECK (state IN ('pendente','executando','pausada','concluida','encerrada','falhou')),  -- 'encerrada': v2 (DEC-041)
  started_at timestamptz, last_real_at timestamptz,
  active_elapsed_us bigint NOT NULL DEFAULT 0 CHECK (active_elapsed_us >= 0),
  cursor integer NOT NULL DEFAULT -1 CHECK (cursor >= -1),
  acceleration integer NOT NULL DEFAULT 60 CHECK (acceleration = 60),
  poll_interval_s integer NOT NULL DEFAULT 1 CHECK (poll_interval_s = 1),
  revision bigint NOT NULL DEFAULT 0, erro text,
  created_at timestamptz NOT NULL DEFAULT now(),
  UNIQUE (id, preparation_id)
);
CREATE UNIQUE INDEX replay_runs_um_ativo ON replay_runs ((true))
  WHERE state IN ('pendente','executando','pausada');      -- uma reprodução compartilhada ativa (v2)
CREATE TABLE replay_releases (
  replay_id text NOT NULL, sample_index integer NOT NULL, preparation_id text NOT NULL,
  available_at timestamptz NOT NULL, ingested_at timestamptz, analyzed_at timestamptz,
  PRIMARY KEY (replay_id, sample_index),
  FOREIGN KEY (replay_id, preparation_id) REFERENCES replay_runs (id, preparation_id),
  FOREIGN KEY (preparation_id, sample_index) REFERENCES hydraulic_samples
);
-- (v2) comandos do operador: tarefas 'controle_replay' em analytical_tasks (DEC-042); sem tabela própria
CREATE TABLE replay_transitions (                           -- v2: auditoria append-only
  replay_id text NOT NULL REFERENCES replay_runs, revision bigint NOT NULL,
  de text, para text NOT NULL, em timestamptz NOT NULL, motivo text NOT NULL,
  PRIMARY KEY (replay_id, revision)
);
```

Views operacionais. São as **únicas** fontes de dados hidráulicos do papel `aquagraph_app`. Todas
usam `security_barrier`, para que um predicado do usuário não seja avaliado antes do filtro de
liberação. O ID canônico (DEC-030) é determinístico, então a própria 0001 cria uma função imutável
para expô-lo, sem depender da `network_elements` (que só nasce na 0003):

```sql
CREATE FUNCTION id_canonico(tipo text, nativo text) RETURNS text
LANGUAGE sql IMMUTABLE STRICT PARALLEL SAFE AS $$
  SELECT CASE tipo
    WHEN 'Junction' THEN 'N-' WHEN 'Tank' THEN 'TQ-' WHEN 'Reservoir' THEN 'RSV-'
    WHEN 'Pipe' THEN 'T-' WHEN 'Pump' THEN 'B-' WHEN 'Valve' THEN 'V-' END || nativo
$$;   -- tipo desconhecido → NULL (falha visível); test_pg_replay_views compara com src/domain/ids.py nos 216 elementos

CREATE VIEW v_replay_estado WITH (security_barrier) AS
SELECT r.id AS replay_id, r.preparation_id, p.scenario_id, p.network_sha256 AS rede_versao,
       r.state, r.cursor, p.sample_count, r.started_at, r.last_real_at, r.revision, r.erro,
       s.simulated_at AS instante_simulado_cursor               -- "agora" da Tela 1; NULL antes do início
FROM replay_runs r
JOIN hydraulic_preparations p ON p.id = r.preparation_id
LEFT JOIN hydraulic_samples s ON s.preparation_id = r.preparation_id AND s.sample_index = r.cursor;

-- Forma da revisão 0001a (REV-M1). A 0001 priorizava só 'executando'/'pausada' e ordenava por
-- started_at DESC NULLS LAST, o que punha a 'pendente' (started_at NULL), a única ativa segundo
-- replay_runs_um_ativo, atrás de execuções antigas já terminadas.
CREATE VIEW v_replay_ativo WITH (security_barrier) AS
SELECT e.* FROM v_replay_estado e
JOIN replay_runs r ON r.id = e.replay_id
ORDER BY (e.state IN ('pendente','executando','pausada')) DESC,          -- a ativa (no máximo uma)
         COALESCE(e.started_at, r.created_at) DESC,                      -- depois a mais recente
         r.created_at DESC, e.replay_id DESC                             -- desempate determinístico
LIMIT 1;

CREATE VIEW v_amostras_liberadas WITH (security_barrier) AS
SELECT l.replay_id, l.sample_index, s.elapsed_s, s.simulated_at, l.available_at, l.ingested_at, l.analyzed_at
FROM replay_releases l
JOIN replay_runs r ON r.id = l.replay_id AND l.sample_index <= r.cursor   -- defesa redundante
JOIN hydraulic_samples s ON s.preparation_id = l.preparation_id AND s.sample_index = l.sample_index;

CREATE VIEW v_resultados_nos_liberados WITH (security_barrier) AS
SELECT l.replay_id, l.sample_index, s.simulated_at, id_canonico(n.node_type, n.node_id) AS no_id, n.node_id AS no_id_nativo,
       n.node_type, n.pressao_mca, n.carga_hidraulica_m, n.demanda_ls, n.qualidade_trace_pct
FROM replay_releases l
JOIN replay_runs r ON r.id = l.replay_id AND l.sample_index <= r.cursor
JOIN hydraulic_samples s ON s.preparation_id = l.preparation_id AND s.sample_index = l.sample_index
JOIN hydraulic_node_results n ON n.preparation_id = l.preparation_id AND n.sample_index = l.sample_index;
-- v_resultados_ligacoes_liberados: mesma forma sobre hydraulic_link_results (id_canonico(link_type, link_id))
-- as views expõem o ID canônico (DEC-030) pela função id_canonico; as tabelas guardam o ID nativo (contrato do replay)
```

### 2.6.3 Esquema — demais grupos

| Migração | Tabela | Chave e restrições | Índices iniciais | Mutabilidade |
|---|---|---|---|---|
| 0002 | `analytical_tasks` | PK `id`. **Colunas = campos do contrato §5.4**, mais `limite_execucao_s`. CHECK dos enums `tipo`, `origem` e `estado`. UNIQUE `chave_idempotencia`. `parametros jsonb` sem segredos. | fila: `(prioridade DESC, criada_em) WHERE estado IN ('pendente','aguardando_nova_tentativa')`; recuperação: `(heartbeat_em) WHERE estado='executando'` | mutável (máquina de estados) |
| 0002 | `analytical_task_events` | PK `(tarefa_id, seq)`; de, para, em, executor_id, detalhe | — | append-only |
| 0002 | `analysis_artifacts` | PK `id`. Campos do contrato §5.5. `proveniencia` CHECK em `real/simulado/sintetico/ilustrativo` (contrato v2). UNIQUE `(sha256, localizacao)`. | `(execucao_id)` | append-only |
| 0002 | `process_heartbeats` | PK `(componente, instancia)`; pid, host, iniciado_em, visto_em, versao_codigo | — | mutável |
| 0003 | `entity_ids` | PK `id` (unicidade **global**, contrato §2); `tipo` | — | append-only |
| 0003 | `entity_versions` | PK `(tipo, id, versao)`; FK `id → entity_ids`. `dados jsonb` (dataclass serializada). Colunas geradas `setor_id`, `ref_trecho_id`, `ref_sensor_id`, `status` a partir de `dados`. `instante_referencia timestamptz` explícito (carimbo do evento, usado no não-futuro). `proveniencia`, `motivo`, `registrado_por`, `registrado_em`, `lote_id`. **RLS** habilitada (aqui e em `entity_ids`): política `FOR INSERT TO aquagraph_app WITH CHECK (tipo IN ('Cenario','Inspecao','Intervencao','Ocorrencia','ParecerTecnico'))`; políticas permissivas para `aquagraph_worker` e `aquagraph_prep`; o dono (views) não é afetado. | `(tipo, setor_id)`, `(tipo, ref_trecho_id)`, `(tipo, ref_sensor_id)`, `(tipo, status)`, `(tipo, instante_referencia)` | append-only |
| 0003 | `network_elements` | PK `(rede_versao, tipo, id_nativo)`; UNIQUE `id_canonico`; `x_desenho`, `y_desenho` (crs nulo), `atributos jsonb` | — | append-only por versão de rede |
| 0003 | `import_batches` | PK `lote_id`; UNIQUE `(fonte, arquivo_sha256)` (reimportação sem duplicar); `adaptador_versao`; `relatorio jsonb` (§5.1); `status` CHECK | `(concluido_em)` | append-only |
| 0003 | `unlinked_records` | PK `(lote_id, posicao)`; tipo_entidade, id_externo, motivo, `payload jsonb` (quarentena) | `(id_externo)` | append-only — DEC-039 |
| 0003 | `integration_conflicts` | PK `(lote_id, seq)`; tipo_entidade, id_interno, campo, valor e fonte **dos dois lados** | `(id_interno)` | append-only |
| 0003 | `id_mappings` | PK `(tipo_mapeamento, id_interno, sistema)`; UNIQUE `(tipo_mapeamento, sistema, id_externo)` (bidirecional, contrato §4) | — | mutável, com `id_mapping_audit` append-only alimentada por gatilho |
| 0004 | `scenario_runs` | PK `id`; `cenario_id`, `tarefa_id` UNIQUE (idempotência), `rede_versao`, `alteracoes_sha256`, `limite_amostra`, `proveniencia` CHECK (`simulado`/`ilustrativo`), `motor`, `convergiu`, `avisos jsonb`, `erro`, `iniciado_em`, `concluido_em` | `(cenario_id, concluido_em DESC)` | append-only (gravada uma vez, com as séries) |
| 0004 | `scenario_node_results` / `scenario_link_results` | PK `(run_id, sample_index, node_id ou link_id)`; mesmas grandezas da referência | PK | append-only |

Views do app sobre esses grupos:
- `v_entidades_visiveis`: versão atual de cada entidade com `instante_referencia IS NULL OR instante_referencia <= instante_simulado_cursor` da reprodução ativa.
- `v_historico_entidades_visivel`: o mesmo filtro aplicado ao histórico.
- `v_tarefas` e `v_status_sistema`: heartbeats, fila e falhas recentes.
- `v_relatorios_importacao`.
- `v_cenario_execucoes` e `v_resultados_cenario_nos`/`v_resultados_cenario_ligacoes`, com `sample_index <= limite_amostra`.

### 2.6.4 Papéis e privilégios

O bootstrap (`tools/db_bootstrap.py`, 2.6.6) roda como `aquagraph_admin`, o superusuário criado pelo
`setup_postgres_dev.ps1`, em fases com autocommit: (a) no banco `postgres`, `bootstrap/00_papeis.sql`
cria os papéis **NOLOGIN** `aquagraph_app`, `aquagraph_worker` e `aquagraph_prep` e executa
`GRANT … TO aquagraph_dev WITH SET TRUE` em blocos `DO` idempotentes; (b) o script consulta
`pg_database` e, se faltar, emite `CREATE DATABASE aquagraph_test OWNER aquagraph_dev` **fora de
transação** (`CREATE DATABASE` não roda em bloco `DO`, função ou transação — verificado na revisão
crítica, no 17.11 local). O schema `aquagraph` fica com o `env.py` do Alembic (`CREATE SCHEMA IF NOT EXISTS`). O
bootstrap precisa de superusuário porque `aquagraph_dev` não tem `CREATEROLE` nem `CREATEDB`. Em
seguida, `postgres_dev.ps1 -Action PrepararAcessos` cria o login `aquagraph_app_login` e o
`pgpass-processos.conf`, sem a senha do superusuário (DEC-026, item 4). As migrações rodam como
`aquagraph_dev`, dono dos objetos. Worker, agendador e ferramentas executam `SET ROLE <papel>` logo
após conectar, no evento `connect` do engine; o `SET ROLE` é confirmado com COMMIT para sobreviver ao
reset do pool. O Web App conecta como `aquagraph_app_login`, sem `SET ROLE`.

| Objeto | `aquagraph_app` (Web App) | `aquagraph_worker` (worker, agendador, `replay_ctl`) | `aquagraph_prep` (importações) |
|---|---|---|---|
| `hydraulic_*` | — | SELECT | SELECT, INSERT |
| `replay_runs` | — | SELECT, INSERT, UPDATE | — |
| `replay_releases` | — | SELECT, INSERT, UPDATE(`ingested_at`, `analyzed_at`) | — |
| tarefas `controle_replay` (em `analytical_tasks`) | INSERT só no modo operador (`AQUAGRAPH_MODO_OPERADOR=1`; controle na aplicação, DEC-042); avaliadores só leem | SELECT, INSERT, UPDATE | — |
| `v_replay_*`, `v_amostras_liberadas`, `v_resultados_*_liberados` | **SELECT** | SELECT | SELECT |
| `entity_ids`, `entity_versions` | INSERT **só** de `Cenario`, `Inspecao`, `Intervencao`, `Ocorrencia` e `ParecerTecnico`, imposto por RLS (`WITH CHECK (tipo IN (…))`); leitura **só** pelas views `v_entidades_*` | SELECT, INSERT | SELECT, INSERT |
| `analytical_tasks` | SELECT, INSERT (pedidos; o `RETURNING` do enfileiramento exige SELECT) | SELECT, INSERT, UPDATE | SELECT, INSERT |
| integração e mapeamentos | leitura por `v_relatorios_importacao` | SELECT | SELECT, INSERT (+UPDATE em `id_mappings`) |
| `scenario_*` | leitura pelas views `v_cenario_*` | SELECT, INSERT | — |
| `analysis_artifacts`, `process_heartbeats` | leitura por `v_status_sistema` | SELECT, INSERT, UPDATE (heartbeats) | SELECT, INSERT |

O PostgreSQL exige SELECT nas colunas devolvidas por `RETURNING`. Por isso, as inserções do papel
do app em tabelas sem SELECT direto (`entity_versions`) **não usam `RETURNING`**: o ID é gerado
pela aplicação. A verificação de chaves estrangeiras não exige privilégio extra, porque roda com
os direitos do dono.

Na VPS, preparada mas sem execução: logins separados `aquagraph_owner` (migrações),
`aquagraph_app_login` e `aquagraph_worker_login`, membros dos papéis acima, com senhas de segredo
do compose e `AQUAGRAPH_DB_PAPEL` vazio. Em desenvolvimento, o Web App já usa o mesmo
`aquagraph_app_login` (DEC-026). **Limitação conhecida:** para worker, agendador e ferramentas em
desenvolvimento, o `SET ROLE` valida os privilégios, mas não é fronteira de segurança, porque o
dono pode executar `RESET ROLE`. O `test_pg_conexao` confere que o perfil do Web App conecta como
`aquagraph_app_login` (nunca como `aquagraph_admin` nem como o dono) e que o `pgpass-processos.conf`
não tem linha de `aquagraph_admin`.

### 2.6.5 Histórico append-only

```sql
CREATE FUNCTION impedir_alteracao() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
  RAISE EXCEPTION 'tabela % é append-only: % não permitido', TG_TABLE_NAME, TG_OP;
END $$;
-- para cada tabela append-only (hydraulic_*, entity_ids, entity_versions, replay_transitions,
-- analytical_task_events, analysis_artifacts, import_batches, unlinked_records, integration_conflicts,
-- id_mapping_audit, scenario_runs, scenario_*_results):
CREATE TRIGGER <tabela>_sem_update_delete BEFORE UPDATE OR DELETE ON <tabela>
  FOR EACH ROW EXECUTE FUNCTION impedir_alteracao();
CREATE TRIGGER <tabela>_sem_truncate BEFORE TRUNCATE ON <tabela>
  FOR EACH STATEMENT EXECUTE FUNCTION impedir_alteracao();
```

A correção de um laudo ou de um cadastro é **nova versão** (`append_version`) com `motivo`. A
versão anterior permanece consultável (F08: "nenhum laudo anterior pode ser sobrescrito").

### 2.6.6 Estratégia de migração

1. **Bootstrap, uma vez por cluster.** Execute `python -B tools/db_bootstrap.py` e depois `powershell -File tools\postgres_dev.ps1 -Action PrepararAcessos`. O bootstrap é idempotente e roda em fases com autocommit: papéis em blocos `DO $$ … IF NOT EXISTS` (`00_papeis.sql`, no banco `postgres`); `CREATE DATABASE aquagraph_test` emitido fora de transação, só se ausente em `pg_database`; schema pelo `env.py`. Na VPS, `00_papeis.sql` e `vps_01_banco.sql` (`SELECT 'CREATE DATABASE …' WHERE NOT EXISTS (…)\gexec`) entram no `docker-entrypoint-initdb.d` e rodam pelo `psql`. A idempotência é verificada executando o bootstrap duas vezes na TOP-05 (a segunda relata 0 objetos criados); o `test_pg_migracoes`, que roda sem superusuário, confere o estado resultante pelo catálogo (papéis NOLOGIN, membership `WITH SET`, banco `aquagraph_test`).
2. **Alembic com revisões escritas à mão**, sem ORM e sem `autogenerate`. Use `op.execute` para tabelas, views, gatilhos e grants. Os grants do schema usam `format('%I', current_schema())`.
3. `migrations/env.py`:
   - carrega `src.config` (`prepend_sys_path = .` no `alembic.ini`);
   - aceita `-x schema=<nome>`;
   - **executa `CREATE SCHEMA IF NOT EXISTS` antes de configurar o contexto.** No modo offline (E4), o Alembic criou `alembic_version` antes do schema;
   - usa `version_table_schema=<schema>` e `transaction_per_migration=True`.
4. **Revisão prévia do DDL:** `python -m alembic -c alembic.ini upgrade head --sql`. O modo offline foi verificado no E4.
5. **Aplicar:** `python -B -m alembic -c alembic.ini upgrade head`. Cada fatia que cria tabelas acrescenta **uma** revisão, no mesmo commit da tarefa.
6. **Nunca editar uma revisão já aplicada.** A correção vem em revisão nova. `downgrade` existe só para desenvolvimento; a produção avança com correções.
7. **Contrato v2:** como as entidades estão em JSONB, mudanças de campo **não** exigem migração. Exigem migração só novos enums em CHECK, novas tabelas e novas colunas-chave.
8. `src/persistence/postgres/tabelas.py` espelha as migrações. O `test_pg_migracoes` compara as colunas do banco com as `sa.Table`.

### 2.6.7 Testes sem e com PostgreSQL

| Situação | Como roda | O que cobre |
|---|---|---|
| **Sem PostgreSQL** (sempre) | Perfil `memoria`: `RepositoriosMemoria`, `InlineExecutor`, relógio injetado | Domínio, serviços, replay (núcleo e serviço), fila, worker (ciclo), UI (AppTest) e E2E de fluxo |
| **Com PostgreSQL** (`test_pg_*`, `test_e2e_replay_pg`) | Banco **`aquagraph_test`**, nunca `aquagraph_dev`, acessado pelo `pgpass-processos.conf` (DEC-026, item 4). Schema `t_<classe>_<uuid8>` criado no `setUpClass` com `alembic upgrade head` e removido com `DROP SCHEMA … CASCADE` no `tearDownClass`; engines com `NullPool` e `dispose()` no `tearDownClass` | Paridade dos repositórios (mesmo mixin), SKIP LOCKED, unicidade, gatilhos append-only, RLS por tipo, views não-futuro, privilégios por `SET ROLE aquagraph_app` e pelo login `aquagraph_app_login`, COPY da preparação; conexões de `aquagraph_dev` em `pg_stat_activity` voltam ao número inicial ao fim da classe |
| PostgreSQL indisponível | `unittest.SkipTest("PostgreSQL indisponível …")`. Com `AQUAGRAPH_EXIGIR_PG=1`, o teste **falha** em vez de pular | Nenhum teste pulado conta como aprovado. A evidência de marco roda com `AQUAGRAPH_EXIGIR_PG=1` |

```python
# tests/apoio.py (resumo)
class CasoPostgres(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not pg_disponivel():                       # conecta em aquagraph_test com timeout de 2 s; resultado memorizado
            if os.environ.get("AQUAGRAPH_EXIGIR_PG") == "1":
                raise AssertionError("PostgreSQL exigido (AQUAGRAPH_EXIGIR_PG=1) e indisponível")
            raise unittest.SkipTest("PostgreSQL indisponível em 127.0.0.1:55432")
        cls.schema = f"t_{cls.__name__.lower()[:20]}_{uuid.uuid4().hex[:8]}"
        migrar(cls.schema)                            # alembic.command.upgrade(cfg, "head") com attributes["schema"]
        cls.contexto = contexto_postgres(cls.schema, papel="aquagraph_worker", sem_pool=True)   # NullPool
    @classmethod
    def tearDownClass(cls):
        remover_schema(cls.schema)
        cls.contexto.descartar_engines()              # engine.dispose(); pg_stat_activity volta ao número inicial
```

### 2.6.8 `contracts/replay-temporal.md` v1 → v2

Esta seção documenta, sem alterar o comportamento aprovado (DEC-041):
- `replay_transitions` e os tipos de tarefa `liberacao_replay`/`controle_replay` (sem tabela de pedidos);
- o índice "uma reprodução ativa";
- o hash do manifesto = SHA-256 dos bytes LF versionados, calculado com normalização CRLF→LF em memória (sem `-text` nos manifestos já versionados e sem regravar a cópia de trabalho; DEC-041);
- as condições de entrada em `falhou` e o estado terminal novo `encerrada` (comando `encerrar`);
- a lista de views e o uso de `security_barrier`;
- o relógio do banco (`clock_timestamp()`) como fonte única de tempo das transições;
- a correspondência entre os nomes lógicos de `docs/implantacao.md` §5.2 e as colunas.

---

## 2.7 Execução local no Windows

### 2.7.1 Comandos exatos

PowerShell 5.1:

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
& $py -B -m streamlit run src\ui\app.py --server.address 127.0.0.1 --server.port 8501   # sempre aquagraph_app_login, sem papel
```

Git Bash:

```bash
cd "/c/Users/lucas/OneDrive/Área de Trabalho/aquagraphvideo/AquaGraph/implement"
PY=/c/Users/lucas/.venvs/aquagraph/Scripts/python.exe
export PYTHONUTF8=1 PGPASSFILE="$LOCALAPPDATA/AquaGraph/PostgreSQL-17.11-5/pgpass-processos.conf"
powershell.exe -NoProfile -ExecutionPolicy Bypass -File tools/postgres_dev.ps1 -Action Start
$PY -B -m alembic -c alembic.ini upgrade head
$PY -B -m src.tasks.worker        # terminal 1
$PY -B -m src.tasks.scheduler     # terminal 2
$PY -B -m streamlit run src/ui/app.py --server.address 127.0.0.1 --server.port 8501   # terminal 3 (aquagraph_app_login)
```

Regras:
- **Sempre `python -m …` a partir de `implement/`.** O `-m` coloca o cwd no `sys.path`. O Streamlit só insere a pasta do script (`_fix_sys_path`, verificado no código 1.66.1) e só lê o `config.toml` em `<cwd>/.streamlit/` (`file_util.get_project_streamlit_file_path`, verificado na 1.66.1). Por isso **não há shim de `sys.path`** e rodar fora de `implement/` não é suportado: o `app.py` confere, no início, que `Path.cwd()/.streamlit/config.toml` existe e que `server.address` é de loopback no perfil `dev`; se não, para com `st.error` + `st.stop()` (`test_ui_shell`). Os lançadores (`aquagraph_dev.ps1`, `capturar_telas.py`) sempre passam `--server.address 127.0.0.1`.
- Nunca use o `python` do PATH, que é 3.13 (DEC-025).
- No PowerShell, não use `python -c` com aspas; prefira as ferramentas `.py`.
- A interface escuta só em `127.0.0.1`.
- O Web App conecta **sempre** como `aquagraph_app_login`, sem papel (§2.6.4; DEC-026), pelo comando acima ou pelo
  lançador: no perfil `postgres`, `src/ui/state.py` ignora o `AQUAGRAPH_DB_USUARIO`/`AQUAGRAPH_DB_PAPEL` do ambiente e
  do `.env` (o `.env.example` traz o dono, que worker, agendador e ferramentas usam). Ao abrir a página, confere a
  sessão (`session_user` = o login, `current_setting('role') = 'none'` e `NOT pg_has_role(session_user,
  'aquagraph_dev', 'MEMBER')`) e, se não for essa, para com `st.error` (REV-M2.a, achado A1; `test_ui_shell`).
- `-B` evita `__pycache__` dentro do OneDrive.
- `.\tools\postgres_dev.ps1` roda direto, porque a ExecutionPolicy CurrentUser é `RemoteSigned`.
- O Streamlit lê `implement/.streamlit/config.toml` porque é executado a partir de `implement/`.

### 2.7.2 Configuração — `implement/.env.example`

```dotenv
# AquaGraph — copie para implement/.env (ignorado pelo Git). Sem senhas: o PostgreSQL local usa o pgpass.
AQUAGRAPH_PERFIL=dev                        # dev | teste | producao
AQUAGRAPH_PERSISTENCIA=postgres             # postgres | memoria (memoria = testes e AppTest)
AQUAGRAPH_DB_HOST=127.0.0.1
AQUAGRAPH_DB_PORTA=55432
AQUAGRAPH_DB_NOME=aquagraph_dev
AQUAGRAPH_DB_USUARIO=aquagraph_dev
AQUAGRAPH_DB_SCHEMA=aquagraph
AQUAGRAPH_DB_TIMEOUT_CONEXAO_S=3
# usuário e papel por processo, definidos pelo lançador: Web App = aquagraph_app_login sem papel;
# worker/agendador = aquagraph_dev + AQUAGRAPH_DB_PAPEL=aquagraph_worker; ferramentas de importação = aquagraph_prep
AQUAGRAPH_DB_POOL_TAMANHO=2                 # DEC-026 item 6 (1 no filho e no agendador; NullPool em ferramentas e testes)
AQUAGRAPH_DB_POOL_EXTRA=2
PGPASSFILE=%LOCALAPPDATA%\AquaGraph\PostgreSQL-17.11-5\pgpass-processos.conf   # nunca o pgpass.conf do setup (superusuário)
AQUAGRAPH_TESTE_DB_NOME=aquagraph_test
AQUAGRAPH_EXIGIR_PG=0                       # 1 = testes de integração falham (não pulam) sem PostgreSQL
AQUAGRAPH_DIR_DADOS=%LOCALAPPDATA%\AquaGraph\dados
AQUAGRAPH_PREPARACAO=data/prepared/net3/reference-v1
AQUAGRAPH_TOPOLOGIA=data/prepared/net3/topologia-v1
AQUAGRAPH_MOCKS=../mocks
AQUAGRAPH_REGRAS=regras-v1
AQUAGRAPH_FUSO_EXIBICAO=UTC
AQUAGRAPH_WORKER_INTERVALO_S=1              # DEC-017: consulta a cada 1 s
AQUAGRAPH_WORKER_HEARTBEAT_S=5
AQUAGRAPH_TAREFA_PRAZO_ABANDONO_S=30
AQUAGRAPH_TAREFA_TENTATIVAS=3
AQUAGRAPH_LOG_NIVEL=INFO
AQUAGRAPH_LOG_FORMATO=json                  # json | texto
AQUAGRAPH_ASSISTENTE_HABILITADO=0           # F09 desligado; sobrepõe [f09] habilitado do regras-v1.toml (interruptor único, DEC-050)
AQUAGRAPH_OLLAMA_URL=http://127.0.0.1:11434
AQUAGRAPH_OLLAMA_MODELO=nemotron-3-nano:4b
AQUAGRAPH_OLLAMA_TIMEOUT_S=30
AQUAGRAPH_OLLAMA_CONCORRENCIA=1
# AQUAGRAPH_OLLAMA_TOKEN: só na implantação, por segredo; nunca neste arquivo
```

O `carregar_configuracao` funciona assim:
- variáveis de ambiente têm precedência sobre o `.env`;
- `%VAR%` é expandido com `os.path.expandvars`;
- no perfil `dev`, se `PGPASSFILE` faltar, usa o `pgpass-processos.conf` ao lado do `runtime.json` (nunca o `pgpass.conf` do superusuário);
- falha com mensagem clara se `persistencia=postgres` sem banco.

O `.gitignore` já ignora `.env` e não ignora `.env.example`.

### 2.7.3 Logs e observabilidade mínima

- **Formato.** `src/observabilidade.py::configurar_logs(componente)` grava JSON por linha (biblioteca padrão), em stdout e em **um arquivo por processo**, `AQUAGRAPH_DIR_DADOS/logs/<componente>-<pid>.log` (`RotatingFileHandler`, 5 MB × 3; ao iniciar, o processo apaga os arquivos do seu componente com mais de 7 dias). No Windows a rotação falha quando outro processo mantém o mesmo arquivo aberto (experimento `critica_viab/rot.py`: 15 "Logging error" com `PermissionError` em dois processos), por isso nenhum arquivo é compartilhado: o filho do executor grava em `worker-filho-<pid>.log`, e as ferramentas gravam `ferramenta-<nome>-<pid>.log` sem rotação. O `test_observabilidade` roda dois processos simultâneos e exige zero "Logging error". Os campos são `ts` (UTC), `nivel`, `componente` (app, worker, agendador, ferramenta), `evento`, `tarefa_id`, `replay_id`, `cenario_id`, `duracao_ms` e `mensagem`. DSN sem senha, `parametros` sanitizados e nenhum conteúdo do pgpass.
  Exemplo: `{"ts":"2026-11-02T16:10:03.120Z","nivel":"INFO","componente":"worker","evento":"replay.tick","replay_id":"replay-3f…","liberadas":[12],"cursor":12,"duracao_ms":8}`
- **Eventos obrigatórios.** `replay.pedido`, `replay.tick`, `replay.falhou`, `tarefa.enfileirada`, `tarefa.iniciada`, `tarefa.concluida`, `tarefa.falhou`, `tarefa.abandonada`, `executor.filho_reiniciado`, `importacao.lote`, `agendador.rotina`, `assistente.indisponivel`.
- **Sinais vitais.** `process_heartbeats` (worker e agendador a cada 5 s) e `v_status_sistema`. O limiar fica no **serviço**, não na UI: `ReplayService.estado_operacional()` devolve `processamento = "indisponivel"` quando o último heartbeat do worker tem mais de `[operacao] worker_sem_sinal_s` (10 s) e informa `segundos_sem_sinal`. O fragmento da faixa (cap. 4 §4.6.7) consulta esse DTO a cada 1 s, desenha a linha "Processamento: …" (`system_status.py`) **dentro do fragmento** e reexecuta a página quando cursor, estado **ou** processamento mudam. Assim, se o worker cai, a Tela 1 passa a mostrar **estado de falha** ("Processamento indisponível"), e não "sem alertas" (CA-042), mesmo sem o cursor andar; na Tela 2, tarefa na fila com processamento indisponível mostra "Aguardando o processamento — a execução começa quando o worker voltar". Teste: serviço com heartbeat antigo devolve `indisponivel` (`test_observabilidade`); `deve_reexecutar` como função pura (`test_ui_replay_bar`).
- **Medição (CA-053).** `tools/relatorio_operacao.py` reúne a duração por tipo de tarefa (`iniciada_em`/`concluida_em`), o tamanho da fila, os heartbeats, a memória dos processos (`Get-Process` via PowerShell) e o benchmark do view-model do mapa (mediana de 20 execuções, sem asserção; cap. 4 §4.5.7). O resultado vai para `implement/reports/`, como evidência e não como meta de capacidade.
- Não há Prometheus nem APM: estão fora do escopo e não são necessários.

---

## 2.8 Estratégia de testes

### 2.8.1 Níveis

| Nível | Onde | Banco | Ferramenta | Exemplo |
|---|---|---|---|---|
| Unidade | `test_<modulo>_*.py`, funções puras e serviços | memória | unittest | `test_scenario_diff`, `test_normalization` |
| Contrato | `test_contrato_*.py`, mixin de repositórios | memória e PG | unittest + leitura de `contracts/*.md` | `test_contrato_modelos`, `test_repositorios_memoria` |
| Integração PostgreSQL | `test_pg_*.py` | `aquagraph_test`, schema temporário | unittest + `CasoPostgres` | `test_pg_replay_views`, `test_pg_task_queue` |
| Hidráulica real | `test_hydraulic_preparation`, `test_wntr_adapter` | — | WNTR 1.5.0 (EPS real em diretório temporário) | referência intacta; bomba sem velocidade |
| UI | `test_ui_*.py` | memória | `streamlit.testing.v1.AppTest`, sem nova dependência | contexto injetado por `session_state`, textos canônicos, ausência de zero em pendente |
| E2E de fluxo | `test_full_cycle.py`, `test_e2e_replay_pg.py` | memória e PG | unittest + `InlineExecutor` + relógio injetado | Detecta → Localiza → Investiga → Prioriza → Aprende |
| Arquitetura | `test_arquitetura.py` | — | ast | 2.3.3 |

### 2.8.2 Convenções

- **Arquivos.** Os nomes das specs são preservados (2.2.5). Testes novos seguem `test_<área>.py`; os que dependem de PostgreSQL usam o prefixo `test_pg_`; os de UI, `test_ui_`.
- **Métodos.** `test_<funcionalidade>_<cenário>_<resultado_esperado>` (agents/README). Exemplo: `test_trecho_incompleto_exibe_desconhecido_sem_zero`.
- **Dados.** Fixtures sintéticas em código ou em `tests/fixtures/`. Os mocks do produto vêm do gerador. Nenhum dado de teste se apresenta como medição real (AGENTS §2.8).
- **AppTest.**
  - Use caminho absoluto: `AppTest.from_file(str(Path(__file__).resolve().parents[1] / "src/ui/app.py"))`. Caminhos relativos são resolvidos contra o arquivo de teste (E2).
  - Injete o contexto antes do `run()`: `at.session_state["_aquagraph_contexto"] = contexto_memoria(cursor=24)`.
  - Herde `CasoUI` (`tests/apoio.py`), cujo `setUp` chama `st.cache_data.clear()` e `st.cache_resource.clear()`: o cache é global ao processo, e o AppTest roda todos os testes no mesmo processo. As chaves de cache da UI incluem `ctx.identidade` (cap. 4 §4.5.6).
  - Navegue com `at.switch_page("pages/tela2_simulacao.py")` ou clicando no botão.
- **Relógio.** Sempre injetado. Nenhum teste dorme 60 s.
- **Helpers.** `tests/apoio.py` é importado como `from apoio import …`. Isso exige rodar por `discover -s tests`; um arquivo único roda com `-p`.

### 2.8.3 Rastreio CA → teste

O decorador `@rastreia("CA-007", "T04-06")` (`tests/apoio.py`) anota cada teste. Alvos aceitos:
`CA-NNN`, `RNF-NNN` e `AGENTS-3.x` (regras do AGENTS.md §3, usadas pelo `test_arquitetura`); IDs de
tarefa no segundo argumento. `tools/matriz_ca.py` lê os testes por ast e gera a matriz em
`implement/reports/matriz-ca.md` (ou `--saida`). Saída:
- **sem `--marco`:** relatório informativo, sai com 0; CA sem teste aparece como "sem teste";
- **com `--marco Mx`:** sai com **1 só** quando um CA listado como critério de saída de Mx em
  `implement/config/marcos.toml` não tem teste aprovado **ou** tem teste pulado; os demais CAs aparecem
  como "sem teste" ou "fora do marco" sem afetar o código de saída;
- em qualquer modo, alvo de `@rastreia` inexistente (ex.: `CA-999`) é listado como "alvo inválido" e,
  com `--marco`, também faz sair com 1.

O `test_matriz_ca` cobre os dois modos (linha de base do M0 sai com 0 mesmo com os CAs de produto sem
teste; marco com CA de saída sem teste ou pulado sai com 1). A numeração vem de DEC-023.

| CA | Teste(s) | Nível |
|---|---|---|
| CA-001 contexto único net3 | `test_sector_switch.py`, `test_ui_tela1.py` | serviço + UI |
| CA-002 cadastro incompleto | `test_pipe_incomplete.py`, `test_ui_tela1.py` | serviço + UI |
| CA-003 leitura desatualizada | `test_reading_stale.py` | serviço (tempo simulado) |
| CA-004 sensor sem comunicação | `test_alert_service.py` | serviço |
| CA-005 sem vínculo preservado | `test_integration.py`, `test_ui_tela1.py` (painel Integração) | integração + UI |
| CA-006 cenário pendente | `test_scenario_pending.py`, `test_ui_tela2.py` | serviço + UI |
| CA-007 hipóteses indistinguíveis | `test_indistinguishable.py` | serviço (WNTR real) |
| CA-008 sensor sem ganho | `test_sensor_no_gain.py` | serviço |
| CA-009 incompleto não reduz prioridade | `test_priority_incomplete.py` (+ `test_priority_explain.py`) | serviço |
| CA-010 inspeção inconclusiva | `test_inspection_inconclusive.py` | serviço |
| CA-011/012/013 assistente | `test_assistant_integration.py` | serviço (cliente LLM falso **identificado como falso**) |
| CA-014/015 F10 | `test_detection_split.py`, `test_localization_uncertainty.py` | análise |
| CA-016 ActiveSensing | `test_active_sensing.py` (T06-08; RF-011 incluído pela DEC-046; adiável só com registro) | serviço |
| CA-017 manifesto reprodutível | `test_hydraulic_preparation.py` (existe), `test_replay_preparacao.py` | hidráulica + contrato |
| CA-018 allowlist e fallback | `test_assistant_tools.py` (T09-07) | serviço |
| CA-019 (§2) replay determinístico | `test_replay_clock*.py`, `test_replay_service.py`, `test_pg_replay_views.py`, `test_e2e_replay_pg.py` | unidade → E2E PG |
| CA-020 (§2) isolamento da Tela 2 | `test_simulation_isolation.py` | serviço + PG |
| CA-021 (§2) preparação e proveniência | `test_hydraulic_preparation.py`, `test_wntr_adapter.py` | hidráulica |
| CA-022 (§2) coerência dos mocks | `test_gerador_mocks.py` | unidade |
| CA-037 tarefa atômica | `test_task_queue.py`, `test_pg_task_queue.py` | unidade + PG |
| CA-038 núcleo sem notebook | `test_nucleo_sem_assistente.py` | integração |
| CA-039 rotinas sem navegador | `test_scheduler.py` | integração |
| CA-040 reimportação | `test_integration.py`, `test_pg_repositorios.py` (preparação) | integração |
| CA-041 reinício e recuperação | `test_worker.py`, `test_pg_task_queue.py` | integração |
| CA-042 falha ≠ ausência | `test_alert_service.py`, `test_ui_tela1.py` | serviço + UI |
| CA-043 simulação longa | `test_worker.py` (limite e kill do filho), `test_ui_tela2.py` (status) | integração + UI |
| CA-044, CA-046 sem SLM | `test_ui_tela2.py`, `test_ui_shell.py` | UI |
| CA-045 notebook desconectado | `test_worker.py` (o worker não depende do assistente) | integração |
| CA-047 endpoint privado | `test_llm_client.py` (timeout, semáforo, token). A rede privada fica **a verificar na VPS** | unidade |
| CA-048…CA-054 | `deploy/` + checklist. **Não executáveis localmente** (Docker ausente; deploy não autorizado) | documental |

### 2.8.4 Comandos

```bash
cd implement
# suíte completa (hoje: 22 testes; ~12–38 s nesta máquina)
/c/Users/lucas/.venvs/aquagraph/Scripts/python.exe -B -m unittest discover -s tests -v
# um arquivo
/c/Users/lucas/.venvs/aquagraph/Scripts/python.exe -B -m unittest discover -s tests -p "test_arquitetura.py" -v
# fechamento de marco: integração PostgreSQL obrigatória (pulado ≠ aprovado)
AQUAGRAPH_EXIGIR_PG=1 /c/Users/lucas/.venvs/aquagraph/Scripts/python.exe -B -m unittest discover -s tests -v
/c/Users/lucas/.venvs/aquagraph/Scripts/python.exe -B tools/matriz_ca.py --marco M1   # sai com 1 se um CA de saída do M1 não passou
```

A evidência de cada passo (AGENTS §4) registra:
- o comando;
- as contagens `Ran N`, `OK`/`FAILED` e `skipped=K`;
- a matriz CA quando houver mudança de critério.

Teste pulado nunca é relatado como passado.

---

## 2.9 Riscos técnicos e mitigação

| # | Risco | Evidência | Impacto | Mitigação |
|---|---|---|---|---|
| R1 | `import wntr` é lento (5,5–6 s) e um filho spawn frio leva 10–14 s | E7 | Simulação da Tela 2 lenta e Web App lento ao iniciar | Import **tardio** de `wntr`, para que o Web App nunca o carregue. **Filho reutilizável** no `SubprocessExecutor`, reiniciado só após timeout ou queda. A UI mostra status (CA-043). |
| R2 | WNTR 1.5.0 importa `six` sem declarar | sonda de ambiente | Instalação limpa quebra a hidráulica | `six==1.17.0` em `requirements.txt`; `verificar_ambiente.py` faz smoke `import wntr` (DEC-027). |
| R3 | Coordenadas de desenho da Net3 passam na validação WGS84 de `models.py` | C-06 | Mapa geográfico falso | Mapa esquemático com x/y de `network_elements` e sem mapa-base. Campo de CRS no contrato v2. Teste de UI sem `st.map` nem tiles (DEC-029). |
| R4 | 72 IDs nativos colidem entre nós e ligações | C-07 | Seleção e joins errados | IDs canônicos por tipo (DEC-030). A seleção da UI é `(tipo, id)`. `network_elements` tem PK com tipo. |
| R5 | Vazamento de futuro por mocks com data, joins ou eixos de gráfico | RNF-014, C-13, C-45 | Viola DEC-015 | Defesa em três camadas (2.6.1, item 5). `instante_referencia`. `limite_amostra`. Testes de não-futuro em serviços, views e AppTest. |
| R6 | Pacote de namespace `src`/`tests` sombreado por um pacote de mesmo nome no site-packages | PEP 420; hoje não existe nenhum | Imports trocados silenciosamente | `verificar_ambiente.py` checa o site-packages. `test_arquitetura` exige que `src` resolva para `implement/src`. |
| R7 | OneDrive (travas, sincronização, latência) e caminho com acento | ambiente | Testes ou arquivos instáveis | Dados de execução em `%LOCALAPPDATA%`, venv fora, `-B`, temporários do sistema. Os testes atuais já passam no caminho com "Área". Alembic e Streamlit nesse caminho: **a verificar** na primeira fatia. |
| R8 | `core.autocrlf=true` muda hashes | C-17 | Manifesto "inválido" em outro SO | Hash dos bytes LF versionados calculado com normalização CRLF→LF em memória, sem regravar a cópia de trabalho (DEC-041). `-text` só em artefatos novos, criados com LF; os manifestos já versionados ficam sem o atributo, para não aparecerem modificados. |
| R9 | PostgreSQL não inicia com o Windows | DEC-018 | Testes pulados ou app sem dados | Passo de retomada (`postgres_dev.ps1 -Action Start`). Skip explícito. `AQUAGRAPH_EXIGIR_PG=1` no fechamento de marco. |
| R10 | Controles da Net3 reabrem bomba ou tubo alterado | E1 (18 controles) | Cenário errado e silencioso | O adaptador remove os controles que agem sobre o elemento. Teste de vazão nula no período. |
| R11 | O vazamento só funciona via emissor (EpanetSimulator/DDA) | E1 | Modelo de vazamento limitado | Emissor documentado, com a conversão L/s → coeficiente no adaptador. Rótulo `simulado`. Limitação exibida. |
| R12 | Relógio de parede retrocede (NTP) ou há relógios diferentes entre processos | `ReplayClock` rejeita | Worker parado ou cursor incoerente | Relógio do banco (`clock_timestamp()`) nas transições. O worker registra o erro e pula o tick. |
| R13 | Worker parado por muito tempo libera uma rajada de amostras ao voltar | semântica do contrato | Backlog de análises | Rajada contígua (comportamento aprovado). Tarefas de detecção coalescidas por janela. Banner de estado. |
| R14 | Divergência entre memória e PostgreSQL | — | Testes verdes e produção quebrada | Mixin de contrato único nas duas implementações. Teste E2E no PG. |
| R15 | `SET ROLE` em desenvolvimento não é fronteira de segurança | 2.6.4 | Falsa sensação de isolamento | O Web App, processo exposto, entra pelo login `aquagraph_app_login` também em desenvolvimento, e o arquivo de senhas dos processos não tem a senha do superusuário (DEC-026). Para worker e ferramentas, documentado. Na VPS, logins separados para todos. Os testes de privilégio validam os GRANTs e a RLS. |
| R16 | API do Streamlit muda | 1.66.1 recém-lançado | UI quebra ao atualizar | Pin exato. Suíte AppTest. CSS só em classes `.ag-*` e `st-key-*`. |
| R17 | Mudanças do contrato v2 em cascata | C-11 | Retrabalho em `models.py`, repositórios e UI | Entidades em JSONB. Conversão única (`postgres/conversao.py`). Testes de contrato. Mudança síncrona (AGENTS §3.7). |
| R18 | O filho do executor cai por erro nativo do EPANET (DLL) | risco conhecido | Worker morto | Isolamento em processo filho. Queda → `fail` com backoff. Novo filho. |
| R19 | pandas 3.x ou numpy 2.5 com WNTR 1.5.0 em caminhos ainda não exercitados | stack recente | Erros nos cenários | A preparação já roda idêntica (E1, sonda). `test_wntr_adapter` cobre cada tipo de alteração. **A verificar** a cada novo uso de API WNTR. |
| R20 | Novas dependências (SQLAlchemy, psycopg, Alembic, APScheduler; scikit-learn na F07) | AGENTS §5 | Governança | DEC e pins. Compatibilidade testada em venv isolado (E4). Nenhuma instalação no venv do projeto fora das tarefas da DEC-027 (T00-11, TOP-04, TOP-05, TOP-06, T07-09, TUI-08). |
| R21 | Assistente: injeção de prompt e ferramentas | F09 | Ação indevida | Allowlist fechada no servidor, sanitização, sem SQL nem shell. Desligado por padrão. Instalação só com nova confirmação (DEC-050). |
| R22 | Artefatos de implantação não verificáveis aqui (Docker ausente) | ambiente | Compose ou Caddy com erro | Marcados "preparados, não executados". Checklist em `deploy/README.md`. Nenhuma alegação de disponibilidade (DEC-053). |

---

## 2.10 Atualizações documentais exigidas e decisões referenciadas

Documentos a sincronizar nas tarefas correspondentes (AGENTS §1.6 e §3.7):

| Documento | Mudança |
|---|---|
| `docs/arquitetura.md` | Princípio 2 (processos), §6.1 (fonte da Tela 1 = replay), §7 (Etapas), nova matriz de componentes (tabelas 2.3 e 2.4) |
| `docs/architecture/SDD.md` | §4: "subprocesso controlado local" = `SubprocessExecutor` (o §5.2 já é coerente: o agendador registra e o worker libera) |
| `docs/implantacao.md` | §1 (estado), §3 (versões fixadas), §5.2 (vocabulário; tarefas `liberacao_replay`/`controle_replay`) |
| `contracts/replay-temporal.md` | v2 (2.6.8) |
| `docs/specs/F01…/plan.md` | assinatura `load(path) -> list[RegistroFonte]`; perfis de persistência |
| `docs/specs/F05…/plan.md` | `run_simulation`/`request_execution`; tarefa persistente; `limite_amostra` |
| `docs/specs/F08…/plan.md` | `OccurrenceInvestigationService` definido; histórico versionado |
| `docs/testing.md`, `docs/development.md` | Estratégia real (2.8) e comandos (2.7), em português |
| `implement/*/README.md` | módulos novos e comandos |
| `docs/decisoes.md` | DEC-006 anotada como substituída; decisões técnicas deste capítulo registradas sob as chaves abaixo |

Decisões provisórias usadas neste capítulo:
DEC-019, DEC-024, DEC-022, DEC-021,
DEC-023, DEC-028, DEC-029, DEC-030,
DEC-031, DEC-037, DEC-032, DEC-033,
DEC-035, DEC-036, DEC-034,
DEC-040, DEC-041, DEC-044, DEC-045,
DEC-046, DEC-047, DEC-048, DEC-050, DEC-049,
DEC-026, DEC-025, DEC-027, DEC-051,
DEC-052, DEC-042, DEC-039, DEC-038,
DEC-043, DEC-053.

Decisões técnicas deste capítulo, a registrar em `docs/decisoes.md` junto da chave indicada:

| Decisão | Chave |
|---|---|
| Pacote de namespace sem `__init__.py` | DEC-024 |
| Entidades em JSONB versionado e papéis NOLOGIN com `SET ROLE` | DEC-040 |
| Tarefas leves do replay no laço do worker, relógio do banco e hash dos bytes LF | DEC-041 |
| Executor em subprocesso reutilizável | DEC-045 |
| SQLAlchemy Core sem ORM | DEC-027 |

---

## 2.11 Evidências desta elaboração e itens a verificar

Todos os experimentos rodaram em `…\scratchpad\plan\experimentos\`. O repositório não foi alterado:
`git status --porcelain` saiu vazio antes e depois.

| # | Comando / script | Resultado observado |
|---|---|---|
| E0 | `implement/`: `python -B -m unittest discover -s tests -v` (venv externo) | `Ran 22 tests in 38.354s` — **OK** |
| E1 | `exp01_wntr_api.py` (WNTR 1.5.0 sobre `Net3.inp`) | 97 nós (92 junções, 3 tanques, 2 reservatórios); 119 ligações (117 tubos, 2 bombas, **0 válvulas**); 18 controles (bomba 10 por horário; bomba 335 e tubo 330 pelo nível do Tanque 1). EPS em processo: **0,12–0,15 s**. Emissor 0,001 → demanda de 6,86 L/s no nó 123 (pressão 47,08 → 47,01 mca). Tubo 105 fechado → vazão 0. Bomba 335 com os controles 15/16 removidos e `initial_status=Closed` → vazão 0 de 0 a 2 h. Coordenadas x 8–44,86 e y 0–31,06. `deepcopy` isolou o original. Carga do `.inp` 0,01 s; cópia 0,03 s. `run_sim(file_prefix, save_hyd, use_hyd, hydfile, version=2.2, convergence_error=False)`. |
| E2 | `exp02_mimic` (estrutura `src` de namespace + AppTest) | AppTest com `st.navigation`, `switch_page` e `session_state` entre páginas: 2 testes OK. Caminho relativo em `from_file` falha (é resolvido contra o arquivo de teste). Injeção de contexto por `session_state`: OK. `python -m streamlit run src/ui/app.py`: health `ok` e `GET /` 200. Filho spawn importando `src.*`: OK. `terminate()` por limite: `exitcode -15`. |
| E3 | `exp03_streamlit_api.py` | Streamlit 1.66.1 com `st.fragment(run_every=…)`, `st.dialog`, `st.navigation`, `st.Page`, `st.switch_page`, `st.pydeck_chart(on_select, selection_mode)`, `st.altair_chart(on_select)`, `st.dataframe(on_select)`, `st.segmented_control`, `st.badge` e `st.html`. `client.showErrorDetails` padrão `full`. |
| E4 | `exp04_db_stack.py` em **venv isolado** (`venv-db`, Python 3.12.0) | psycopg 3.3.6 (impl binary, `pq.version()` = 180004, ou seja, libpq 18.4), SQLAlchemy 2.1.6, Alembic 1.20.1, APScheduler 3.11.3. Transitivos: Mako 1.4.3 e tzlocal 5.4.5. SQL compilado: `UPDATE … WHERE id = (SELECT … FOR UPDATE SKIP LOCKED) RETURNING` e `INSERT … ON CONFLICT DO NOTHING RETURNING`. Alembic `--sql` offline gera DDL revisável, mas cria `alembic_version` **antes** do schema. APScheduler: 4 execuções em ~2,2 s (intervalo de 0,5 s). |
| E5 | `exp05_postgres_rollback.py` contra o PostgreSQL 17.11 desta máquina, **só com ROLLBACK** | Conexão SCRAM via `PGPASSFILE` em 63 ms. Sessão em UTC. `aquagraph_dev`: `rolcreaterole=false` e CREATE no banco = true. Tick com `FOR UPDATE` e controle otimista (1 linha). Tick repetido: 0 inserções. View de liberadas: máximo índice 1 de 5, **0 linhas futuras**. CHECK `cursor >= -1` funciona. Papel NOLOGIN: lê a view (1 linha) e é **negado** na tabela completa (`InsufficientPrivilege`). Após ROLLBACK: 0 papéis e 0 schemas `ag_exp_*`. |
| E6 | `exp06_test_arquitetura.py` contra `implement/src` real e contra uma amostra negativa | Código atual: **5/5 OK**. Amostra negativa: **4 falhas** (wntr na UI, UI → persistence, import relativo, `__init__.py`). |
| E7 | `exp07_spawn_custo.py` e `-X importtime` | `import wntr` 5,55–6,02 s em processo (maior custo: `wntr.epanet.io` → `wntr.network` → `matplotlib.pylab` ≈ 1,28 s). Filho spawn com import e EPS: **13,8 s e 11,3 s**; EPS no filho 1,02 e 0,28 s. |
| E8 | `pip index versions` (PyPI, 2026-11-02) | Últimas versões: psycopg/psycopg-binary 3.3.6, SQLAlchemy 2.1.6, alembic 1.20.1, APScheduler 3.11.3 (3.x), scikit-learn 1.9.1. |
| E9 | Estado do ambiente | PostgreSQL 17.11 escutando em `127.0.0.1:55432` (`runtime.json`, instalado em 2026-11-02T16:04Z; commit `02377f8`). Nenhum pacote `src` ou `tests` no topo do site-packages. |

**A verificar** (não executado neste capítulo):
- `alembic upgrade head` **online** no PostgreSQL local;
- o bootstrap de papéis com `GRANT … TO aquagraph_dev WITH SET TRUE` seguido de `SET ROLE` por `aquagraph_dev`. Só a semântica de `SET ROLE` foi provada, como superusuário. Verificado na revisão crítica (PostgreSQL 17.11 local, sem efeito colateral): `CREATE DATABASE` dentro de bloco `DO` falha ("cannot be executed from a function"), daí o bootstrap em fases; e `aquagraph_dev` não conecta em `aquagraph_test` com o `pgpass.conf` atual ("no password supplied"; a linha 96 do `setup_postgres_dev.ps1` grava a senha dele só para o banco `aquagraph_dev`), daí a ação `PrepararAcessos`;
- RLS em `entity_versions` com os papéis por `SET ROLE` e pelo login `aquagraph_app_login`;
- o pool com `pool_pre_ping` depois de `postgres_dev.ps1 -Action Stop/Start`;
- COPY da preparação (16.393 + 20.111 linhas) e seu tempo;
- (depois verificado no spike S-UI-01 do cap. 4 §4.5.2: `OrthographicView`, eixo Y e preservação de zoom);
- Streamlit e Alembic executados no caminho com acento;
- o filho reutilizável com troca de mensagens por `Pipe`;
- Docker, Caddy, Tailscale e backup/restauração na VPS (não autorizados);
- Ollama e Nemotron (instalação exige nova confirmação).
