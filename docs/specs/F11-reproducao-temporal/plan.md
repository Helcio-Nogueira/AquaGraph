# F11 — Plano de Implementação: Reprodução Temporal Persistente da Net3

> Caminhos relativos a `implement/` (DEC-024), salvo `contracts/` e `docs/`. Desenho detalhado em
> `docs/plano/02-arquitetura.md` §2.5.3 (núcleo e serviço), §2.5.6 (fila, worker e agendador) e
> §2.6 (esquema, papéis, append-only, migrações e testes); dados em `docs/plano/03-contrato-dados.md`
> §3.7 (janela e "agora") e §3.8.6 (ingestão); faixa da Tela 1 em `docs/plano/04-visual-telas.md` §4.6.7.

## 1. Componentes afetados

| Componente | Arquivo | Situação | Tarefa |
|---|---|---|---|
| Utilitário de obtenção e validação da Net3 | `tools/validate_net3.py` | **Existente** (`49cd26f`); padrões seguros aplicados na TNET3-06 | TNET3-01 (feita), TNET3-06 |
| Preparação de séries completas | `src/simulation/preparation.py`, `tools/prepare_net3.py` | **Existente** (`0e6d380`); passa a gravar JSON com `newline="\n"` | TNET3-03 (feita), TNET3-08 |
| Núcleo do relógio | `src/replay/clock.py` (`ReplayClock`) | **Existente**; acréscimos aditivos `reidratar`, `falhar`, `encerrar` e parâmetros explícitos | TNET3-04 |
| Leitura da preparação validada | `src/replay/preparacao.py` (`PreparacaoValidada`, `carregar_preparacao`) | Novo | TNET3-08 |
| Esquema do replay | `migrations/versions/0001_replay_temporal.py` | Novo (Alembic, SQL explícito) | TNET3-07 |
| Repositórios do replay | `src/persistence/postgres/replay.py` (`PreparationRepository`, `ReplayReadRepository`) e equivalentes em `src/persistence/memory.py` | Novo | TNET3-08, TNET3-10 |
| Importador | `tools/importar_preparacao.py` | Novo | TNET3-08 |
| Domínio do replay | `src/domain/replay.py` | Novo | TNET3-09 |
| Serviço | `src/services/replay_service.py` (`ReplayService`) | Novo | TNET3-09, TNET3-10 |
| Topologia exportada | `src/simulation/wntr_adapter.py` (construtor e `export_topology`), `tools/export_net3_topology.py`, `data/prepared/net3/topologia-v1/` | Novo | TNET3-11 |
| Telemetria simulada | `src/services/simulated_telemetry.py` (`ingerir`, `readings`) | Novo | TNET3-12 |
| Handlers, worker, agendador, CLI | `src/tasks/{handlers,worker,scheduler}.py`, `tools/replay_ctl.py` | Novos, em outras trilhas | TOP-06, TOP-07 |
| Faixa de reprodução | `src/ui/components/replay_bar.py` | Novo, em outra trilha | TUI-02, TUI-04 |

## 2. Contratos

- **Entrada:** `implement/data/reference/net3/Net3.inp` + `provenance.json` (referência imutável) e
  a preparação `implement/data/prepared/net3/reference-v1/` (manifesto de preparação, `contract_version` 1).
- **Contrato do replay:** `contracts/replay-temporal.md` v1 é a fonte normativa. A v2 (TNET3-07)
  documenta, sem mudar o comportamento aprovado (cap. 2 §2.6.8): glossário de `implantacao.md` §5.2,
  `replay_transitions`, estado `encerrada`, condições de `falhou`, índice "uma reprodução ativa", hash
  LF do manifesto, views com `security_barrier` e `clock_timestamp()` como relógio único.
- **Fila:** tipos `liberacao_replay` e `controle_replay` em `contracts/README.md` §5.4, aplicados na
  TOP-01 (DEC-032, grupo m). Nenhuma outra mudança de contrato pertence a esta trilha.
- **Saída para consumidores:** `EstadoReproducao`/`EstadoOperacionalDTO` do `ReplayService` e as
  views `v_replay_estado`, `v_replay_ativo`, `v_amostras_liberadas`, `v_resultados_nos_liberados` e
  `v_resultados_ligacoes_liberados`.

## 3. Esquema (resumo; DDL em cap. 2 §2.6.2)

| Objeto | Chave e restrições principais | Mutabilidade |
|---|---|---|
| `hydraulic_preparations` | PK `id` (= `manifest.id`); `manifest_sha256` UNIQUE; `sample_step_s = 3600`; `source = 'simulado'`; `manifest jsonb` | append-only |
| `hydraulic_samples` | PK `(preparation_id, sample_index)`; `elapsed_s`, `simulated_at` | append-only |
| `hydraulic_node_results` / `hydraulic_link_results` | PK `(preparation_id, sample_index, node_id)` ou `(…, link_id)`; FK para a amostra; bomba sem velocidade (CHECK) | append-only |
| `replay_runs` | PK `id`; `state` com os 6 estados (inclui `encerrada`, v2); `cursor >= -1`; `acceleration = 60`; `poll_interval_s = 1`; `revision`; índice único parcial "uma ativa" | mutável (máquina de estados) |
| `replay_releases` | PK `(replay_id, sample_index)`; FKs para a execução e para a amostra; `available_at`, `ingested_at`, `analyzed_at` | inserção + UPDATE só de `ingested_at`/`analyzed_at` |
| `replay_transitions` | PK `(replay_id, revision)`; `de`, `para`, `em`, `motivo` | append-only |
| `id_canonico(tipo, nativo)` | função SQL `IMMUTABLE STRICT`; tipo desconhecido → `NULL` | — |
| Views `v_replay_*`, `v_amostras_liberadas`, `v_resultados_*_liberados` | `security_barrier`; junção com `replay_releases` e filtro `sample_index <= cursor` | leitura |

Papéis (cap. 2 §2.6.4): `aquagraph_app` só lê as views; `aquagraph_worker` lê e escreve
`replay_runs`/`replay_releases`; `aquagraph_prep` insere em `hydraulic_*`. Em desenvolvimento, o
Web App entra pelo login `aquagraph_app_login` (fronteira real); worker e ferramentas entram como
`aquagraph_dev` com `SET ROLE` (valida os GRANTs, não é fronteira).

## 4. Fluxo

```mermaid
flowchart TD
    INP["Net3.inp + provenance.json (TNET3-01)"] --> PREP["Preparação reference-v1 (TNET3-03)"]
    PREP --> IMP["importar_preparacao.py: transação, hashes LF, contagens (TNET3-08)"]
    IMP --> HP[("hydraulic_* (append-only)")]
    CTL["replay_ctl.py / painel do operador"] -->|controle_replay| FILA[("analytical_tasks")]
    AG["Agendador (1 s)"] -->|"liberacao_replay replay:{id}:{indice}"| FILA
    FILA --> W["Worker: SELECT FOR UPDATE + liberações + cursor + revision (TNET3-09)"]
    W --> RR[("replay_runs / replay_releases / replay_transitions")]
    W --> ING["Ingestão: leituras e eventos derivados (TNET3-12)"]
    HP --> V["Views security_barrier ≤ cursor (TNET3-10)"]
    RR --> V
    V --> UI["Tela 1 / serviços: somente leitura"]
```

## 5. Decisões técnicas

1. **Tick como tarefa** (DEC-041, item 3): o agendador só registra; o worker libera numa transação
   com `SELECT … FOR UPDATE` e `revision`. Alternativa descartada: tick direto no laço do worker
   (contraria `implantacao.md` §5.2); tick pela UI é proibido.
2. **Relógio único** `clock_timestamp()` do PostgreSQL dentro da transação; o `ReplayClock` continua
   puro e recebe o tempo injetado.
3. **Hash do manifesto** sobre os bytes LF, com normalização em memória; sem `-text` nos manifestos
   já versionados e sem regravar a cópia de trabalho (DEC-041, item 5; risco R08).
4. **Importação** por `COPY` numa transação; as diferenças de chaves entre os manifestos de validação
   e de preparação (`seed` × `random_seed`) ficam como estão, porque o importador só lê o manifesto de preparação.
5. **Não-futuro em três camadas:** API dos repositórios, views filtradas pelo cursor e papel do app
   sem SELECT nas tabelas completas (cap. 2 §2.6.1, item 5).
6. **Recuperação por novo ID**, nunca por retomada de execução terminal.

## 6. Dependências

| Dependência | Tipo | Situação |
|---|---|---|
| WNTR 1.5.0, numpy, pandas (pins de `requirements.txt`) | Biblioteca | Fixadas (T00-11) |
| PostgreSQL 17.11 local, `aquagraph_test`, papéis e `pgpass-processos.conf` | Infraestrutura | Instância instalada; verificação, driver e migrações em TOP-03, TOP-04 e TOP-05 (M1) |
| `psycopg[binary]`, SQLAlchemy Core, Alembic | Biblioteca | Pins planejados (DEC-027), entram na TOP-04/TOP-05 |
| Portas de persistência e `bootstrap.py` | Código | T00-18 (M1) |
| Fila `AnalyticalTask` | Código + contrato | TOP-01 (M2) |
| Worker, agendador (APScheduler, DEC-027), CLI, observabilidade | Código | TOP-06, TOP-07, TOP-15 (M2) |
| Contrato v2 de Sensor/Leitura/EventoOperacional e dataset de mocks | Contrato + dados | TCV-04, TMOCK-04 (M3), para a TNET3-12 |

## 7. Validação

| Tipo | Teste | Resultado esperado | Tarefa |
|---|---|---|---|
| Unitário (existente) | `test_hydraulic_preparation.py` | Séries completas, hashes, conversões, bombas, pressão negativa, destino existente recusado | TNET3-03 |
| Unitário (existente) | `test_replay_clock.py` | Limites 59/60 s, atraso, idempotência, pausa, retrocesso, conclusão em 168 min | TNET3-04 |
| Unitário | `test_replay_preparacao.py`, `test_contrato_replay.py` | Aceita `reference-v1` (169/97/119/16.393/20.111); recusa status, hash, contagem e reimportação; `manifest_sha256 = 331762ce…` | TNET3-08 |
| PostgreSQL | `test_pg_replay_views.py` | App sem acesso às tabelas-base; `id_canonico` = `src/domain/ids.py` nos 216 elementos; nada além do cursor | TNET3-07, TNET3-10 |
| PostgreSQL | `test_pg_repositorios.py` | Paridade memória × PostgreSQL; rollback total; concorrência com efeito único | TNET3-08, TNET3-09 |
| Serviço | `test_replay_service.py` | Transações, tick repetido, `falhou`, `encerrada`, relógio que recua, novo ID (CA-052) | TNET3-09 |
| Integração | `test_net3_topology.py` | 97 nós, 119 ligações, `crs=None`, IDs canônicos | TNET3-11 |
| Integração | `test_simulated_telemetry.py` | 1.014 leituras, 42 eventos `informativo`, nada além do cursor | TNET3-12 |
| E2E | `test_e2e_replay_pg.py`, `test_ui_replay_bar.py`, `test_ui_tela1.py` | CA-019, CA-041, CA-051 | TVAL-01, TUI-04, TVAL-02 |

Testes de banco usam o `CasoPostgres` (`aquagraph_test`, schema temporário por classe, `NullPool`) e,
no fechamento de marco, `AQUAGRAPH_EXIGIR_PG=1` sem pulos (cap. 2 §2.6.7; DEC-026).

## 8. Riscos

| Risco (cap. 5 §5.8) | Mitigação nesta trilha |
|---|---|
| R02 — instância local falha | `postgres_dev.ps1 -Action Check` no início da sessão; contingência CT-02 |
| R07 — concorrência duplica liberação | PK, `SELECT FOR UPDATE`, `revision`, teste com duas conexões |
| R08 — hash instável por CRLF | normalização LF em memória; nada de `git checkout --` |
| R16 — testes de banco pulados | `AQUAGRAPH_EXIGIR_PG=1` no fechamento |
| R20 — 168 min impedem demonstração completa | relógio injetado nos testes; execução real completa no M14 (TVAL-06) |
