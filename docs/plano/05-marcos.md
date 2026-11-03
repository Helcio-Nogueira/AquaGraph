# 5. Marcos, sequência e rastreabilidade

> **Estado de referência deste capítulo (verificado em 2026-11-02; na consolidação, HEAD `02377f8`, que registra o PostgreSQL 17.11 dev instalado):** branch `feature/mvp-aquagraph`, HEAD `078a34e` ("docs(estado): cria PROJECT_STATE.md e CLAUDE.md…"), base `main` = `origin/main` = `0e6d380`; árvore limpa (`git status --porcelain --ignored` vazio); suíte reexecutada nesta data a partir de `implement/` com o venv externo: `Ran 22 tests … OK` (7 DataStore, 3 incerteza cadastral, 6 preparação hidráulica, 6 relógio).
>
> Este capítulo organiza **todo** o trabalho até a conclusão definida pelo usuário em 2026-11-02: Etapa A completa (F01–F08, Tela 1 e Tela 2), Etapa B (WNTR real nos cenários e distinção calculado × ilustrativo), infraestrutura local (PostgreSQL, worker, agendador, replay persistente), F10 experimental, artefatos de implantação preparados e não executados, e F09 opcional no fim. A Etapa C (dados reais de concessionária) fica fora.

---

### 5.1 Convenções

| Convenção | Regra |
|---|---|
| Interpretador | `PY` = `C:\Users\lucas\.venvs\aquagraph\Scripts\python.exe` (Git Bash: `/c/Users/lucas/.venvs/aquagraph/Scripts/python.exe`), conforme DEC-025. O `python` do PATH (3.13) nunca é usado. |
| Diretório de execução | Todo comando Python roda a partir de `implement/` (DEC-024). Os caminhos `src/…` e `tests/…` dos `tasks.md` valem como `implement/src/…` e `implement/tests/…`. |
| Interface | Componentes que os `tasks.md` preveem como `src/ui/<nome>.*` ficam em `implement/src/ui/components/<nome>.py`. Páginas ficam em `implement/src/ui/pages/`, a entrada em `implement/src/ui/app.py` e o tema em `implement/.streamlit/config.toml`. |
| Passo | 1 passo = 1 commit atômico na `feature/mvp-aquagraph`, com o ID da tarefa na mensagem, que também atualiza o `PROJECT_STATE.md` (DEC-020, DEC-022). Por padrão, 1 tarefa = 1 passo. Tarefas grandes viram passos `Txx-yy.a`, `Txx-yy.b`…, cada um com seu commit e seu critério de pronto: **obrigatórios** na TCV-02, TCV-04, TOP-06, TOP-08 e T05-02 (contam no total) e opcionais na TMOCK-02. |
| Push | Só ao fim de cada marco verificado: `git push origin feature/mvp-aquagraph`. Nada vai para a `main`. |
| Numeração de requisitos | CA e RF seguem DEC-023, na forma recomendada em C-01/C-02 (tabela 5.7.1). |
| Decisões | Decisões provisórias aparecem pelo número (DEC-019…DEC-053; tabela chave → DEC no cap. 1, §1.8). |
| Incerteza | "a verificar" marca o que não verifiquei. |
| Estados de tarefa | Vocabulário único da DEC-020: `Planejada` → `Pronta` → `Em execução` → `Em revisão` → `Concluída` (commit feito com os testes da tarefa verdes) → `Verificada` (CAs da tarefa com evidência registrada) → `Integrada` (publicada no push do marco), com `Bloqueada` como desvio possível. É o vocabulário de `docs/coordenacao-agentes.md` §8 acrescido de `Concluída` e `Verificada` (C-30). No inventário, "feita" = `Concluída`, `Verificada` ou `Integrada`. |

---

### 5.2 Esquema de IDs de tarefa

**Decisão:** os IDs que já existem são preservados e os prefixos que os documentos já usam são reaproveitados. Prefixos novos só são criados para trabalho transversal sem dono. Assim nenhum ID citado em código, contrato ou validação muda de significado, e cada commit fica rastreável por um único ID.

| Prefixo | Escopo | Origem | Justificativa |
|---|---|---|---|
| `T01-01`…`T10-07` | Tarefas das features F01–F10 | Existentes nos `tasks.md` | São preservadas. Uma tarefa nova que pertence a uma feature **continua a sequência dela** (ex.: `T01-11`, `T02-08`, `T06-07`, `T09-08`). |
| `TNET3-xx` | Trilha Net3 e reprodução temporal: aquisição, preparação, importação, replay persistente, consultas restritas | Já usado em código (`clock.py`, `preparation.py`), em `contracts/replay-temporal.md`, na auditoria e em `docs/validacao.md` (TNET3-02) | A feature de replay pedida em C-44 formaliza TNET3-01…04 e continua a numeração a partir de 05. |
| `TOP-xx` | Operação e infraestrutura: PostgreSQL local, fila persistente, worker, agendador, artefatos de implantação | `TOP-01`/`TOP-02` já citados em `docs/validacao.md:234-235` | O prefixo é mantido com o mesmo sentido (tarefa persistente; núcleo sem notebook) e continua a partir de 03. |
| `T00-xx` | Fundação: governança, decisões, sincronização documental, ambiente, testes transversais | Novo | "00" = antes de F01. Agrupa o que não pertence a nenhuma feature. |
| `TCV-xx` | Contrato v2: proposta e aplicação síncrona por seção | Novo | AGENTS.md §3, regra 7, exige atualização síncrona de contrato, consumidores e testes. Um prefixo próprio torna cada mudança de contrato auditável (`git log --grep TCV-`). |
| `TMOCK-xx` | Catálogo de fixtures, gerador determinístico e dataset de mocks | Novo | PND-019 e C-43: nenhuma tarefa gera os mocks, e o dataset alimenta F01, F04, F07 e F08. |
| `TUI-xx` | Casca da UI, sistema visual, componentes transversais, faixa de reprodução, painel de integração | Novo | C-35: componentes sem tarefa. Responsabilidade do Papel 3. |
| `TVAL-xx` | Validação transversal: E2E, CAs operacionais locais, roteiro de demonstração, evidências | Novo | O Papel 5 não tem tarefa transversal nos `tasks.md`. |

---

### 5.3 Inventário das tarefas existentes (estado real verificado)

#### 5.3.1 Códigos de evidência

| Código | Evidência (verificada em 2026-11-02, HEAD `078a34e`) |
|---|---|
| **E1** | `git ls-files implement/src` lista apenas `domain/models.py`, `persistence/data_store.py` (+README), `replay/clock.py` (+README) e `simulation/preparation.py` (+README). Não existem `adapters/`, `services/`, `ui/`, `analysis/`, `assistant/` nem `worker/`. O arquivo previsto pela tarefa não existe. |
| **E2** | `git ls-files mocks` retorna só `mocks/README.md`. |
| **E3** | Suíte reexecutada a partir de `implement/` (`PY -B -m unittest discover -s tests -v`): `Ran 22 tests … OK`. |
| **E4** | Na primeira verificação deste capítulo, o PostgreSQL estava ausente. Atualização da consolidação: a instância 17.11 dev foi instalada durante o planejamento (commit `02377f8`; `runtime.json` com `smoke_test: passed`; `127.0.0.1:55432` em LISTENING — DEC-026); a evidência local separada ainda não foi gerada (TOP-03). `implement/data/environment/postgres-dev-validation.json` é evidência da máquina do PO. |
| **E5** | `git grep` sem nenhuma ocorrência do ID. |
| **E6** | A sonda de ambiente (`understand/ambiente.md` §8) reexecutou `validate_net3.py` e `prepare_net3.py` em diretórios novos fora do repositório. Resultados: `passed`; `timeseries_summary_si.csv` idêntico (SHA `179d8f65…`); `samples.csv`, `nodes.csv`, `links.csv` e `scenario.json` idênticos byte a byte aos de `reference-v1`. |

#### 5.3.2 Tarefas dos `tasks.md` (70)

**F01 — Integrar e normalizar dados demonstrativos**

| ID | Entrega | Arquivo (em `implement/`) | Estado real | Evidência | Ajuste exigido | Marco |
|---|---|---|---|---|---|---|
| T01-01 | Modelo de domínio (13 entidades + 7 subestruturas) | `src/domain/models.py` | **Feita** | Commit `6058838`; E3 (`test_incerteza_cadastral`, uso em `test_data_store`). A conformidade campo a campo com o contrato foi verificada por script na verificação cruzada, mas não está versionada | Faltam teste de conformidade (T00-13) e testes das invariantes (T01-11). `_check_geometry` aceita coordenadas de desenho da Net3 como lon/lat; tratar em TCV-02 | M0 (complementos) |
| T01-02 | GISAdapter | `src/adapters/gis_adapter.py` | Não iniciada | E1, E2 | Lê só o enriquecimento cadastral ausente da Net3, gerado por TMOCK-02. A geometria segue DEC-029; o vínculo é por `id_mapping.json` (DEC-030) | M4 |
| T01-03 | SCADAAdapter | `src/adapters/scada_adapter.py` | Não iniciada | E1, E2 | Lê só metadados de sensores e leituras de borda (DEC-035). As leituras operacionais vêm do replay | M4 |
| T01-04 | MaintenanceAdapter | `src/adapters/maintenance_adapter.py` | Não iniciada | E1, E2 | Ocorrências, inspeções, intervenções e eventos no formato do contrato v2 (TCV-05, TCV-06) | M4 |
| T01-05 | HydraulicModelAdapter | `src/adapters/hydraulic_adapter.py` | Não iniciada | E1. `preparation.py` exporta séries, mas não cria entidades | Lê a topologia de `data/prepared/net3/topologia-v1/` (gerada na TNET3-11) e, só para cenários mock e resultados ilustrativos, `mocks/hidraulica/` (C-22). Converte ft→m e in→mm; IDs por DEC-030; bombas por DEC-031 | M4 |
| T01-06 | DataIntegrationService + relatório de importação | `src/services/integration_service.py` | Não iniciada | E1 | Relatório no formato do contrato §5.1, com contagens por entidade e por fonte | M4 |
| T01-07 | Conflitos e registros sem vínculo | (mesmo arquivo de T01-06) | Não iniciada | E1 | Destino dos registros sem vínculo por DEC-039; idempotência por chave de lote (C-36) | M4 |
| T01-08 | Normalização de unidades e datas | `src/services/normalization.py` | Não iniciada | E1 | **Antecipada para antes dos adaptadores**: os modelos exigem unidades canônicas já na construção (docstring de `models.py`) | M4 (1º passo) |
| T01-09 | DataStore em memória | `src/persistence/data_store.py` | **Feita** | Commit `6058838`; E3 (`test_data_store`, 7 testes) | Continua servindo a testes e staging (DEC-040). Sem update/delete, por desenho. A persistência operacional fica em TOP-08 | — |
| T01-10 | Teste de integração completo | `tests/test_integration.py` | Não iniciada | E1 | Verifica também CA-040 (reimportação) | M4 |

**F02 — Consultar rede por setor**

| ID | Entrega | Arquivo | Estado real | Evidência | Ajuste exigido | Marco |
|---|---|---|---|---|---|---|
| T02-01 | `NetworkQueryService.get_sectors()` | `src/services/network_query.py` | Não iniciada | E1 | Contexto único `net3` (DEC-028): devolve uma lista de 1 item | M5 |
| T02-02 | `get_sector_detail()` | idem | Não iniciada | E1 | Valores hidráulicos só da amostra liberada (RNF-014) | M5 |
| T02-03 | AlertService (sem comunicação, desatualizada, ocorrência aberta) | `src/services/alert_service.py` | Não iniciada | E1 | Limiares versionados e medidos em tempo simulado (DEC-036). Estado "falha de dados" distinto de "sem alerta" (CA-042). Severidade por DEC-042 | M5 |
| T02-04 | MapViewer | `src/ui/components/map_viewer.py` | Não iniciada | E1 | Esquema sem mapa-base (DEC-029). Arquivo compartilhado com T04-03, T05-06 e T07-05: editar em sequência | M5 |
| T02-05 | SectorDashboard | `src/ui/components/sector_dashboard.py` | Não iniciada | E1 | Só indicadores documentados (sensores, alertas, ocorrências abertas) | M5 |
| T02-06 | Sincronização da seleção | `src/ui/components/sector_sync.py` | Não iniciada | E1 | "Trocar setor" passa a ser sincronizar a seleção (tipo + ID) dentro do contexto único | M5 |
| T02-07 | Teste E2E de CA-001 | `tests/test_sector_switch.py` | Não iniciada | E1 | CA-001 = contexto único; a matriz deixa de citar Alpha/Beta (T00-06) | M5 |

**F03 — Inspecionar trecho e leituras**

| ID | Entrega | Arquivo | Estado real | Evidência | Ajuste exigido | Marco |
|---|---|---|---|---|---|---|
| T03-01 | `get_pipe_detail()` | `src/services/network_query.py` | Não iniciada | E1 | — | M6 |
| T03-02 | Dados hidráulicos (pressão nos nós, vazão no trecho) | `src/services/hydraulic_data.py` | Não iniciada | E1 | Fonte = amostra liberada do replay. Proveniência por DEC-033; pressões negativas por DEC-034 | M6 |
| T03-03 | PipeInspector | `src/ui/components/pipe_inspector.py` | Não iniciada | E1 | Textos de nulos por DEC-051 | M6 |
| T03-04 | Linha do tempo de leituras | `src/ui/components/reading_timeline.py` | Não iniciada | E1 | Eixo limitado ao cursor | M6 |
| T03-05 | Teste de CA-002 | `tests/test_pipe_incomplete.py` | Não iniciada | E1 | Fixture do catálogo (DEC-037) | M6 |
| T03-06 | Teste de CA-003 | `tests/test_reading_stale.py` | Não iniciada | E1 | Atualidade em tempo simulado | M6 |

**F04 — Investigar ocorrência**

| ID | Entrega | Arquivo | Estado real | Evidência | Ajuste exigido | Marco |
|---|---|---|---|---|---|---|
| T04-01 | `get_occurrence_detail()` | `src/services/network_query.py` | Não iniciada | E1 | Estruturas de DEC-044 (TCV-05) | M9 |
| T04-02 | OccurrenceInvestigator | `src/ui/components/occurrence_investigator.py` | Não iniciada | E1 | Linguagem de investigação; hipóteses sem ordem probabilística | M9 |
| T04-03 | Destaque de candidatos no mapa | `src/ui/components/map_viewer.py` | Não iniciada | E1 | — | M9 |
| T04-04 | Navegação "Investigar no simulador" | `src/ui/components/navigation.py` | Não iniciada | E1 | Depende de T05-05 (ciclo F04↔F05), por isso sai no M10. Payload por DEC-045; reabre os `cenarios_associados` das hipóteses e só cria rascunho para hipótese sem cenário | M10 |
| T04-05 | Mock de hipóteses indistinguíveis | `mocks/manutencao/ocorrencias.json` (e não `mocks/ocorrencias/`) | Não iniciada | E2 | Fica restrita à **definição versionada**: a `OCO-2026-001` com HIP-01/HIP-02 ligadas a `C-ALT-01`/`C-ALT-02` (TMOCK-04) e o teste de que a definição é coerente. O resultado da indistinguibilidade fica no banco e não é versionado: é produzido pela tarefa `avaliacao_hipoteses` (T04-08) depois que o motor executa os cenários. A dependência fica invertida em relação ao `tasks.md` (o mock vem antes do serviço) | M9 |
| T04-06 | Teste de CA-007 | `tests/test_indistinguishable.py` | Não iniciada | E1 | Indistinguibilidade calculada, com limiar versionado (DEC-044) | M9 |

**F05 — Comparar cenários**

| ID | Entrega | Arquivo | Estado real | Evidência | Ajuste exigido | Marco |
|---|---|---|---|---|---|---|
| T05-01 | Interface do motor + estruturas de alteração | `src/simulation/adapter_interface.py` | Não iniciada | E1 | Nome único `SimulationEngine.run_simulation` (C-22, C-33). Alterações por DEC-031 | M8 |
| T05-02 | Adaptador Net3/WNTR (4 passos) | `src/simulation/wntr_adapter.py`, `src/simulation/extracao.py` | Não iniciada (insumos prontos: `preparation.py`, `reference-v1`; construtor e `export_topology` já criados na TNET3-11) | E1 | Um único adaptador WNTR, evoluído a partir de `prepare_reference` (C-22), em passos com critério próprio: **.a** `extracao.py` e refatoração de `preparation.py`, com regressão byte a byte dos CSVs de `reference-v1`; **.b** alterações de nó (multiplicador, demanda adicional, emissor); **.c** bomba (estado e velocidade) e fechamento de tubulação, com remoção dos controles que agem sobre o elemento; **.d** vazamento em tubulação por divisão, com a regra de extração do cap. 2 §2.5.4 (ΔQ(T-151) ≈ 10 L/s; nenhum ID não canônico nos resultados) | M8 |
| T05-03 | SimulationService com clonagem imutável | `src/services/simulation_service.py` | Não iniciada | E1 | Persistência isolada (T05-09) | M10 |
| T05-04 | Deltas ΔP/ΔQ | `src/services/scenario_diff.py` | Não iniciada | E1 | Fórmula percentual e caso P_ref = 0 definidos na revisão T05-08 | M10 |
| T05-05 | ScenarioComparator (Tela 2) | `src/ui/components/scenario_comparator.py` | Não iniciada | E1 | Horizonte por DEC-043 | M10 |
| T05-06 | Deltas no mapa | `src/ui/components/map_viewer.py` | Não iniciada | E1 | — | M10 |
| T05-07 | Teste de CA-006 | `tests/test_scenario_pending.py` | Não iniciada | E1 | Texto e ações por DEC-051 e DEC-045 | M10 |

**F06 — Avaliar pontos de medição**

| ID | Entrega | Arquivo | Estado real | Evidência | Ajuste exigido | Marco |
|---|---|---|---|---|---|---|
| T06-01 | SensorEvaluationService | `src/services/sensor_evaluation.py` | Não iniciada | E1 | Base Net3/WNTR; aceita nó ou trecho; limiares e estatística por DEC-046 | M11 |
| T06-02 | Caso "sem ganho" | idem | Não iniciada | E1 | Campo `sem_ganho` entra pela TCV-09 | M11 |
| T06-03 | SensorPlanner | `src/ui/components/sensor_planner.py` | Não iniciada | E1 | Clique no mapa ou formulário | M11 |
| T06-04 | Justificativas, limitações e ausências | idem | Não iniciada | E1 | — | M11 |
| T06-05 | Teste de CA-008 | `tests/test_sensor_no_gain.py` | Não iniciada | E1 | A Net3 não tem VRP (C-09): o nó insensível é a FX-07 (`N-60`), escolhida por simulação e reverificada na TMOCK-05 | M11 |
| T06-06 | Teste de invariância do sensor virtual | `tests/test_virtual_sensor_invariance.py` | Não iniciada | E1 | — | M11 |

**F07 — Priorizar inspeções e manutenção**

| ID | Entrega | Arquivo | Estado real | Evidência | Ajuste exigido | Marco |
|---|---|---|---|---|---|---|
| T07-01 | PredictiveFailureModel | `src/analysis/predictive_models.py` | Não iniciada (a coordenação a registra como "Bloqueada por PND-011") | E1 | DEC-047: saída "sintética/não validada" enquanto PND-011 estiver aberta. Dependência por DEC-027 | M7 |
| T07-02 | PriorityCalculationService | `src/services/priority_service.py` | Não iniciada | E1 | Ajuste de incerteza por DEC-047 | M7 |
| T07-03 | Explicabilidade | idem | Não iniciada | E1 | — | M7 |
| T07-04 | MaintenancePrioritizer | `src/ui/components/maintenance_prioritizer.py` | Não iniciada | E1 | Rótulo "Pontuação (não calibrada)" | M7 |
| T07-05 | Camada de prioridade no mapa | `src/ui/components/map_viewer.py` | Não iniciada | E1 | As faixas vêm do serviço; a UI não as calcula | M7 |
| T07-06 | Painel de sensibilidade e importância | `src/ui/components/priority_config.py` | Não iniciada | E1 | Sem "simular manutenção" na Tela 1 (C-19) | M7 |
| T07-07 | Teste de CA-009 | `tests/test_priority_incomplete.py` | Não iniciada | E1 | — | M7 |
| T07-08 | Teste de split temporal e explicabilidade | `tests/test_priority_explain.py` | Não iniciada | E1 | Relatório `implement/reports/f07-avaliacao-sintetica.md` com o aviso "sintético — não valida desempenho real" (DEC-047) | M7 |

**F08 — Registrar resultados de campo**

| ID | Entrega | Arquivo | Estado real | Evidência | Ajuste exigido | Marco |
|---|---|---|---|---|---|---|
| T08-01 | FieldResultService | `src/services/field_result_service.py` | Não iniciada | E1 | Histórico append-only no PostgreSQL (DEC-048) | M12 |
| T08-02 | Máquina de estados da ocorrência | idem | Não iniciada | E1 | Usa os enums canônicos do contrato | M12 |
| T08-03 | Histórico do trecho | idem | Não iniciada | E1 | Refletido no `PipeDetail` (F03) | M12 |
| T08-04 | InspectionRecorder | `src/ui/components/inspection_recorder.py` | Não iniciada | E1 | Diálogo (`st.dialog`) aberto pela chave `ag_dialogo` e preservado durante as liberações (cap. 4 §4.6.4) | M12 |
| T08-05 | Sugestão de método alternativo | `src/services/inspection_suggestion.py` | Não iniciada | E1 | — | M12 |
| T08-06 | Teste de CA-010 | `tests/test_inspection_inconclusive.py` | Não iniciada | E1 | — | M12 |
| T08-07 | E2E Detecta → Aprende | `tests/test_full_cycle.py` | Não iniciada | E1 | — | M12 |

**F09 — Assistente de IA (opcional, por último)**

| ID | Entrega | Arquivo | Estado real | Evidência | Ajuste exigido | Marco |
|---|---|---|---|---|---|---|
| T09-01 | `LocalLLMClient` + `ToolRegistry` | `src/assistant/llm_client.py` | Não iniciada | E1 | Endpoint configurável; allowlist do contrato §5.3 (DEC-050) | M16 |
| T09-02 | Prompt e recusa de cálculo (CA-012) | `src/assistant/prompts.py` | Não iniciada | E1 | Exemplo sem a válvula "V-02", que não existe na Net3 (C-09); pergunta canônica com `N-15` e `B-335` (DEC-031) | M16 |
| T09-03 | Sanitização (CA-013) | `src/assistant/sanitizer.py` | Não iniciada | E1 | — | M16 |
| T09-04 | Degradação graciosa (CA-011) | `src/assistant/service.py` | Não iniciada | E1 | Mensagem por DEC-051 | M16 |
| T09-05 | ChatPanel | `src/ui/components/chat_panel.py` | Não iniciada | E1 | — | M16 |
| T09-06 | Teste integrado CA-011…013 | `tests/test_assistant_integration.py` | Não iniciada | E1 | Cliente LLM falso, rotulado como mock (AGENTS.md §2, regra 8) | M16 |

**F10 — Detecção e localização experimental**

| ID | Entrega | Arquivo | Estado real | Evidência | Ajuste exigido | Marco |
|---|---|---|---|---|---|---|
| T10-01 | Unidade, janela, rótulos e informação disponível | `docs/specs/F10-deteccao-localizacao/spec.md` | Não iniciada | A spec F10 não define esses itens (C-25) | DEC-049 | M13 |
| T10-02 | Baseline de regras/desvios | `src/analysis/leak_detection.py` | Não iniciada | E1 | Usa só amostras liberadas (RNF-014) | M13 |
| T10-03 | Candidato Random Forest | idem | Não iniciada (a coordenação a registra como "Bloqueada por dados") | E1 | **Condicional**: só com o dataset de eventos (T10-08) e a dependência aprovada em DEC-027 | M13 (condicional) |
| T10-04 | Ranking de localização e evidências | `src/analysis/leak_localization.py` | Não iniciada | E1 | Score marcado como não calibrado | M13 |
| T10-05 | Teste de CA-014 | `tests/test_detection_split.py` | Não iniciada | E1 | Sem T10-03, verifica o split por evento e as métricas da baseline; falsos alarmes por 24 h medidos nos eventos de controle da divisão de teste (com ruído) e nas janelas anteriores a cada vazamento, sem exigir zero; herança da classe `sintetico`; a comparação com RF fica "não executada"; relatório `implement/reports/f10-avaliacao-experimental.md` (DEC-049) | M13 |
| T10-06 | Teste de CA-015 | `tests/test_localization_uncertainty.py` | Não iniciada | E1 | — | M13 |
| T10-07 | Integração à Tela 1 | `src/ui/components/detection_panel.py` (nome proposto; o `tasks.md` não define) | Não iniciada | E1 | Não substitui as hipóteses concorrentes (plan F10, passo 6). Mostra o estado do detector sobre o replay e o painel experimental sobre a divisão de teste dos eventos sintéticos; não muda a fonte da Tela 1 (DEC-035, DEC-049) | M13 |

#### 5.3.3 Tarefas citadas fora dos `tasks.md`

| ID | Onde é citada | Entrega | Estado real | Evidência | Encaminhamento | Marco |
|---|---|---|---|---|---|---|
| TNET3-01 | Em nenhum documento (E5) | Aquisição, inspeção e validação da Net3 (PND-010/016) | **Feita** (trabalho equivalente) | Commit `49cd26f`; `tools/validate_net3.py`; `data/reference/net3/validation-detailed/`; E6 | Registro retroativo na spec da reprodução (TNET3-05) | M1 (registro) |
| TNET3-02 | `docs/validacao.md:232` (CA-017) | Manifesto reprodutível e execução controlada | **Parcial** | A referência sem alterações está coberta pelos manifestos `validation-detailed` e `reference-v1` (E6). A execução experimental com alterações não existe (E1: sem `wntr_adapter.py`) | Concluir junto com T05-02 | M8 |
| TNET3-03 | `contracts/replay-temporal.md`, auditoria, código | Preparação completa `reference-v1` | **Feita** | Commit `0e6d380`; E3 (6 testes); E6 | O hash do `manifest.json` depende de CRLF (C-17); tratado em TNET3-08 | — |
| TNET3-04 | Idem | Relógio determinístico e replay | **Parcial** | E3 (6 testes). Não há persistência, worker nem agendador; `falhou` é inalcançável; o relógio não pode ser reidratado; os 60 s estão fixos no código | Completar no M2 | M2 |
| TOP-01 | `docs/validacao.md:234` (CA-019 §5, que passa a CA-037) | Tarefa persistente, idempotência e recuperação | Citada, não definida; não iniciada | E1, E4; não aparece em `docs/implantacao.md` (E5) | Definida em 5.4.3 | M2 |
| TOP-02 | `docs/validacao.md:235` (CA-020 §5, que passa a CA-038) | Núcleo com o notebook desligado | Citada, não definida; não iniciada | E1 | Definida em 5.4.3 | M14 (reexecutada no M16) |
| T06-07 | Em nenhum documento (E5) | — | **Inexistente** | E5 | Criada para as modalidades ActiveSensing (RF-011) | M11 |
| T06-08 | `docs/validacao.md:231` (CA-016) | Teste de investigação × planejamento | Citada, não definida | Não aparece em `F06/tasks.md` | Definida em 5.4.8 | M11 |
| T09-07 | `docs/validacao.md:233` (CA-018) | Teste de allowlist, status e fallback | Citada, não definida | Não aparece em `F09/tasks.md` | Definida em 5.4.8 | M16 |
| T00-01 | Nova; já executada | `CLAUDE.md` + `PROJECT_STATE.md` | **Feita** | Commit `078a34e` | — | M0 |

#### 5.3.4 Resumo e divergências entre o estado documentado e o real

- **Tasks.md:** 70 tarefas. Feitas: 2 (T01-01 e T01-09). Parciais: 0. Não iniciadas: 68.
- **Fora dos tasks.md:**
  - feitas: TNET3-01 (trabalho equivalente), TNET3-03 e T00-01;
  - parciais: TNET3-02 e TNET3-04;
  - citadas sem definição: TOP-01, TOP-02, T06-08 e T09-07;
  - inexistente: T06-07.
- **"Bloqueadas por mocks concretos"** (T01-02 a T01-05, `docs/coordenacao-agentes.md` §6): o bloqueio cai com TMOCK-01 a TMOCK-04 no M3.
- **F07 "Bloqueada por PND-011":** o modelo pode ser construído com DEC-047 (saída sintética e não validada). O que continua bloqueado é afirmar calibração.
- **F10 "Bloqueada por dados":** o dataset de eventos é gerado por T10-08 com o motor WNTR (M8). O candidato RF continua condicional.
- **"Implantação bloqueada por PND-012/013/014":** isso só vale para a VPS (C-42). A infraestrutura local (M1, M2) não está bloqueada; a implantação externa fica só como artefatos (M15).
- **Documentos defasados:** "Net3 pendente de versionamento", "10 testes" e "sem `.inp`" (C-04) são corrigidos na T00-07 e na T00-08.

#### 5.3.5 Ajustes transversais às tarefas existentes

São registrados nos `tasks.md` pela tarefa de revisão de spec da feature (T02-08, T03-07, T04-07, T05-08, T06-09, T07-09, T08-08, T09-09) ou pela T00-09:

1. Os caminhos ficam relativos a `implement/` (DEC-024). Componentes de UI vão para `src/ui/components/`.
2. T01-08 é executada antes dos adaptadores, e T04-05 antes do serviço T04-01. As duas inversões ficam registradas com justificativa no `tasks.md`.
3. T04-04 vai para depois de T05-05, o que quebra o ciclo F04↔F05 (C-22).
4. T02-01, T02-06 e T02-07 passam a tratar o contexto único `net3` (DEC-028).
5. O motor WNTR (T05-01 e T05-02) é antecipado para o M8, antes da F04. A F04 calcula a indistinguibilidade a partir de cenários executados (DEC-044), e a F10 precisa de eventos simulados. A ordem de entrega **das features** ao usuário (F04 antes de F05) continua a do roadmap.
6. `map_viewer.py` recebe quatro tarefas (T02-04, T04-03, T05-06, T07-05) e `network_query.py` recebe três (T02-01/02, T03-01, T04-01). As edições são sempre sequenciais.

---

### 5.4 Novas tarefas

Em todas as tabelas, "Pronto quando" é o critério de pronto específico. Ele se soma à definição de pronto geral (5.10).

#### 5.4.1 T00 — fundação

| ID | Entrega | Papel | Depende de | Artefatos | Pronto quando | Marco |
|---|---|---|---|---|---|---|
| T00-01 | Arquivos de retomada de sessão | Coordenação | — | `CLAUDE.md`, `PROJECT_STATE.md` | **Feita** (`078a34e`) | M0 |
| T00-02 | Plano mestre e tabela de marcos | Coordenação | T00-01 | `PLANO_MESTRE.md` (resumo, marcos e tarefas, links), `docs/plano/01-decisoes.md`, `docs/plano/02-arquitetura.md`, `docs/plano/03-contrato-dados.md`, `docs/plano/04-visual-telas.md`, `PROJECT_STATE.md` §4 | Plano versionado sem um arquivo único de ≈660 KB: o `PLANO_MESTRE.md` fica curto e cita os capítulos por arquivo e seção (DEC-022); §4 com M0…M16 e contagem de passos | M0 |
| T00-03 | Decisões provisórias de governança e fundação | Especificação e Produto | T00-02 | `docs/decisoes.md` | DEC-019, DEC-020, DEC-021, DEC-023, DEC-024, DEC-022, DEC-025, DEC-027, DEC-026 e DEC-040 registradas, **cada item com o seu status** (cap. 1 §1.1: "Provisória — aguarda ratificação do PO", citando a decisão do usuário que a adotou, ou "Decisão do usuário/colaborador" só no que é local); notas de atualização da §1.4 do cap. 1 gravadas nas DECs antigas (DEC-006 anotada como substituída) e §1 de `docs/decisoes.md` com os dois status novos | M0 |
| T00-04 | Decisões provisórias de dados, domínio e replay | Especificação e Produto | T00-03 | `docs/decisoes.md`, `docs/pendencias.md` | DEC-028, DEC-029, DEC-030, DEC-031, DEC-037, DEC-032, DEC-033, DEC-035, DEC-036, DEC-034, DEC-041, DEC-042, DEC-043, DEC-039 e DEC-038 registradas, com os desvios declarados (C-07, C-08); PND-020 (com a lista à parte de desvios), PND-021 e PND-022 abertas; PND-011 atualizada ("dependência scikit-learn decidida provisoriamente; elegibilidade aberta") e demais PNDs conforme o cap. 1 §1.6 | M0 |
| T00-05 | Decisões provisórias de features, UI e escopo | Especificação e Produto | T00-04 | `docs/decisoes.md`, `docs/plano/01-decisoes.md`, `agents/README.md` (nota na Fronteira F07) | DEC-044, DEC-045, DEC-046, DEC-047, DEC-048, DEC-050, DEC-049, DEC-051, DEC-052 e DEC-053 registradas (com o desvio do C-22); `docs/plano/01-decisoes.md` passa a guardar só as §1.4–§1.12, sem duplicar o texto das DECs | M0 |
| T00-06 | Renumeração de CA e RF + matriz | Especificação e Produto + Validação | T00-03 | `docs/validacao.md`, `docs/requirements.md`, `docs/implantacao.md` §9, `docs/specs/README.md` | uma busca por CA-019, CA-020, CA-021 e CA-022 em `docs/` mostra um único significado por ID; matriz cobre CA-001…CA-022 e CA-037…CA-054; existem RF-016 e RF-017; título da §2 = "CA-001 a CA-022"; CA-001 sem Alpha/Beta | M0 |
| T00-07 | Sincronização dos registros de estado | Coordenação | T00-06 | `docs/auditoria.md` (nova seção datada de 2026-11-02, sem reescrever o histórico), `docs/pendencias.md`, `docs/coordenacao-agentes.md` | Corrigidos: "pendente de versionamento", "10 testes", "Net3 bloqueada"; backlog da coordenação aponta para o `PROJECT_STATE.md` como registro central | M0 |
| T00-08 | Sincronização de produto e arquitetura (no marco da primeira tela, não no M0 — R09) | Especificação e Produto | T00-07 | `README.md` §2/§4, `docs/roadmap.md` (com a nota "ordem respeitada, exceto F09 depois de F10 — decisão 3 do usuário; DEC-050"), `docs/implantacao.md` §1, `docs/validacao.md` §4, `docs/produto.md` §8, `docs/arquitetura.md` §3.6/§7, `docs/requirements.md` (RNF-004) | Nomes das telas (DEC-015, C-29), setor único (C-05), fronteira A/B (C-39), RNF-004 e Princípio 2 (C-18) coerentes; inversão F09/F10 declarada no roadmap | M5 |
| T00-09 | Raiz do código e propriedade de pastas | Coordenação | T00-03 | `AGENTS.md` (segundo "## 4." renomeado "## 4-A. Stack Verificada", **sem renumerar** §5 e §6; `implement/src/ui/`; subtabela "Planejadas (DEC-027, provisória)" — cada pacote só passa a "Verificada" no commit que o instala e testa), `agents/README.md`, `docs/specs/README.md`, nota de topo "caminhos relativos a `implement/`" nos `docs/specs/*/tasks.md` (DEC-024) | Caminhos `implement/src/**`; `git grep -n "AGENTS.md §5\|AGENTS.md §6"` continua apontando para as seções certas; tabela de propriedade cobre `services/`, `persistence/`, `replay/`, `tasks/`, `tools/`, `data/`, `reports/`, `migrations/`, `deploy/`, `docs/plano/` e `implement/requirements*.txt` (C-30) | M0 |
| T00-10 | Estratégia real de testes e desenvolvimento | Validação | T00-06 | `docs/testing.md`, `docs/development.md`, `docs/architecture/decisions/README.md` | Documentados: unittest, comandos, níveis, AppTest, banco de teste isolado, tag de CA na docstring e nomes `test_<funcionalidade>_<cenário>_<resultado>`; diretório de ADR marcado "não usado" (DEC-021) | M0 |
| T00-11 | Dependências fixadas e verificação do ambiente | Coordenação | T00-03 | `implement/requirements.txt` e `implement/requirements-lock.txt` (DEC-027), `implement/tools/gerar_lock.py`, `implement/.gitattributes` (`requirements*.txt text eol=lf`), `implement/tools/verificar_ambiente.py`, `implement/tests/test_verificar_ambiente.py` | Um venv descartável fora do repositório instala só a partir do lock; o lock é gerado por `gerar_lock.py` (UTF-8 sem BOM, LF; nunca por `>` do PowerShell); `verificar_ambiente.py` confirma Python 3.12, os pins e `import wntr`; o teste rejeita BOM e bytes NUL nos dois arquivos | M0 |
| T00-12 | Teste de arquitetura | Validação | T00-09 | `implement/tests/test_arquitetura.py`, `implement/tests/apoio.py` (`rastreia`) | Regras de 5.4.9 e do cap. 2 §2.3 verificadas por `ast`, sem dependência nova | M0 |
| T00-13 | Conformidade entre contrato e modelos | Validação | T00-12 | `implement/tests/test_contrato_modelos.py` | Campos e enums das tabelas de `contracts/README.md` §2 iguais aos das dataclasses | M0 |
| T00-14 | Relatório de aceite rastreável (RNF-005) | Validação | T00-12 | `implement/tools/matriz_ca.py`, `implement/config/marcos.toml` (CAs de saída de cada marco, espelho da tabela 5.5.1), `implement/tests/test_matriz_ca.py` | Gera `implement/reports/aceite/<marco>.md` com CA → testes (decorador `@rastreia` de `tests/apoio.py`; alvos `CA-`, `RNF-` e `AGENTS-3.x`) → resultado; CA sem teste aparece como "sem teste"; testes pulados são listados. Com `--marco Mx`, sai com 1 **só** se um CA de saída de Mx não tiver teste aprovado ou tiver teste pulado (cap. 2 §2.8.3); a linha de base do M0 sai com 0 | M0 |
| T00-15 | Sincronização documental do candidato a versão local | Coordenação | M13 | Auditoria, validação (status dos CAs), requisitos (status), roadmap, README | Nenhuma afirmação além da evidência do relatório de aceite; todo CA verificado com Net3 ou mocks marcado "Verificado em demonstração (Net3 simulada + dados sintéticos) — não é validação operacional" (DEC-023); `git grep -n -i "validad"` nos documentos alterados não acha "validado/validação" para resultado de demonstração sem essa ressalva | M14 |
| T00-16 | Sincronização final depois da F09 | Coordenação | M16 | Idem | Idem | M16 |
| T00-17 | Configuração e regras versionadas | Coordenação | T00-11 | `implement/config/regras-v1.toml` (conteúdo inicial do cap. 1 §1.5), `implement/config/README.md`, `src/config.py` (`carregar_configuracao`, `carregar_regras`), `implement/.env.example`, `implement/README.md`, `tests/test_config.py` | Todas as seções do §1.5 do cap. 1 presentes (`[meta]`…`[f09]`, inclusive `[validacao_fisica]`, `[operacao]`, `[f06]` e `[f08]`) e todo parâmetro lido com o tipo esperado; variáveis de ambiente prevalecem sobre o `.env` e sobre o TOML onde a DEC prevê (ex.: `AQUAGRAPH_ASSISTENTE_HABILITADO`); nenhum segredo versionado (DEC-019) | M0 |
| T00-18 | Portas de persistência, repositórios em memória, motores e raiz de composição | Dados e Integração | T00-17, T00-12 | `src/persistence/ports.py`, `src/persistence/memory.py`, `src/services/motores.py`, `src/bootstrap.py` (`ContextoAplicacao`, perfil `memoria`), `tests/apoio.py` (`contexto_memoria`, `fixture`), `tests/test_repositorios_memoria.py` | Mixin de contrato verde em memória; `test_arquitetura` verde; cada fatia seguinte estende as portas | M1 |

#### 5.4.2 TNET3 — reprodução temporal

| ID | Entrega | Papel | Depende de | Artefatos | Pronto quando | Marco |
|---|---|---|---|---|---|---|
| TNET3-05 | Spec, plan e tasks da reprodução temporal (C-44) | Especificação e Produto | T00-06 | `docs/specs/F11-reproducao-temporal/{spec,plan,tasks}.md`; linha nova em `docs/specs/README.md` | TNET3-01…12 formalizadas, rastreadas a RF-016/RF-012 e CA-019/CA-021 | M1 |
| TNET3-06 | Padrões seguros dos utilitários Net3 (C-26) | Simulação e Análise | — | `implement/tools/validate_net3.py` | `--output` obrigatório e sempre diretório novo; `--acquire` não dispara validação num diretório existente; teste manual registrado com saída fora do repositório | M1 |
| TNET3-07 | Esquema PostgreSQL do replay | Dados e Integração | TOP-05 | `implement/migrations/versions/0001_replay_temporal.py` (Alembic, SQL explícito) com grants aos papéis criados no bootstrap (TOP-05); `contracts/replay-temporal.md` v2 (DEC-041) | 7 tabelas (4 `hydraulic_*`, `replay_runs` com o estado `encerrada` da v2, `replay_releases`, `replay_transitions`), função imutável `id_canonico(tipo, nativo)`, views operacionais com `security_barrier` que expõem o ID canônico sem depender da `network_elements` (DEC-030) e grants `app`/`worker`/`prep`; `test_pg_replay_views.py` prova que o papel de aplicação não lê as tabelas-base e que `id_canonico` coincide com `src/domain/ids.py` nos 216 elementos | M1 |
| TNET3-08 | Importação transacional e append-only da preparação | Dados e Integração | TNET3-07, T00-18 | `implement/src/replay/preparacao.py`, `implement/src/persistence/postgres/replay.py` (`PreparationRepository`), `implement/tools/importar_preparacao.py`, `preparation.py` gravando JSON com LF | `test_replay_preparacao.py`, `test_contrato_replay.py` e `test_pg_repositorios.py`: aceita `reference-v1` (169/97/119/16.393/20.111); recusa status ≠ `passed`, hash divergente, contagem errada e reimportação; rollback total; `manifest_sha256` = SHA-256 dos bytes LF versionados, calculado com normalização CRLF→LF em memória (`331762ce…` nesta cópia CRLF); **sem** `-text` nos manifestos já versionados e **sem** regravar a cópia de trabalho (`git status` limpo; DEC-041) | M1 |
| TNET3-09 | Serviço transacional do replay | Simulação e Análise | TNET3-04, TNET3-08 | `implement/src/services/replay_service.py` (`ReplayService`), `implement/src/domain/replay.py` | `test_replay_service.py` (memória) e `test_pg_repositorios.py` (PostgreSQL): `SELECT FOR UPDATE` + `revision`; liberações, cursor e revisão na mesma transação; tick repetido não duplica; duas conexões concorrentes produzem um único efeito; transição para `falhou` e, pelo `encerrar`, para `encerrada`; relógio real que recua é registrado e pulado, sem levar a `falhou`; novo início exige novo ID (CA-052) | M2 |
| TNET3-10 | Consultas restritas ao cursor | Dados e Integração | TNET3-09 | `ReplayReadRepository` (`implement/src/persistence/postgres/replay.py`), views `v_replay_*`/`v_resultados_*_liberados` e `ReplayService.estado_ativo` | `test_pg_replay_views.py`: índice maior que o cursor nunca é devolvido, nem pelo serviço nem pelas views (RNF-014); estado, instante simulado e última atualização expostos para a UI | M2 |
| TNET3-11 | Topologia Net3 exportada pelo adaptador WNTR (antecipada para o M3: é a entrada do gerador de mocks) | Simulação e Análise | TCV-02 | `implement/src/simulation/wntr_adapter.py` (versão inicial: construtor e `export_topology`), `implement/tools/export_net3_topology.py`, `implement/data/prepared/net3/topologia-v1/` (com `-text` desde a criação) | `test_net3_topology.py`: 97 nós e 119 ligações; hash conferido com `provenance.json`; coordenadas de desenho com `crs=None`; DN, extensão e cotas em SI; tipos WNTR mapeados para `N-`/`TQ-`/`RSV-`/`T-`/`B-` (DEC-030); nenhum `import wntr` fora de `src/simulation` | M3 |
| TNET3-12 | Ingestão da liberação: leituras e eventos derivados | Simulação e Análise | TNET3-09, TOP-06, TOP-08, TCV-04, TMOCK-04, T01-03 | `implement/src/services/simulated_telemetry.py` (`ingerir`, `readings`), chamado pelo handler da `liberacao_replay` | `test_simulated_telemetry.py`: ao fim da reprodução, 1.014 leituras (821 disponíveis, 193 indisponíveis: S-002 169 e S-003 24, nas lacunas recorrentes) e 42 eventos derivados `informativo`; `origem="simulada"`, classe `simulado`; lacuna do perfil vira leitura indisponível, sem valor inventado; nada além do cursor; `ingested_at` preenchido (DEC-035, DEC-041) | M4 |

#### 5.4.3 TOP — operação e infraestrutura

| ID | Entrega | Papel | Depende de | Artefatos | Pronto quando | Marco |
|---|---|---|---|---|---|---|
| TOP-01 | Fila persistente de `AnalyticalTask` | Dados e Integração | TOP-05 | `implement/migrations/versions/0002_tarefas_artefatos.py`, `src/domain/tarefas.py`, `src/services/task_service.py`, `src/persistence/postgres/tarefas.py`, `tools/tarefa.py`; `contracts/README.md` §5.4/§5.5 com status "v2 aplicada (TOP-01)" (grupos m e n da DEC-032: tipos `liberacao_replay`, `controle_replay`, `avaliacao_hipoteses`; classificação de `AnalysisArtifact`) — única mudança de contrato fora de um passo TCV | `test_task_queue.py` e `test_pg_task_queue.py` (CA-037): registro idempotente por `chave_idempotencia`; reivindicação atômica (`FOR UPDATE SKIP LOCKED`); heartbeat; reconciliação de tarefas abandonadas (CA-041); `test_contrato_modelos` verde com a §5.4/§5.5 em v2 | M2 |
| TOP-02 | Núcleo sem o notebook do assistente | Validação | M13 (reexecução no M16) | `implement/tests/test_nucleo_sem_assistente.py` | Com o endpoint do assistente inacessível, Web App, consultas, ingestão, simulação, F07, F10 e formulários funcionam (CA-038, CA-044) | M14 |
| TOP-03 | PostgreSQL 17.11 dev nesta máquina | Coordenação | T00-11, DEC-026 | Instância já instalada por `implement/tools/setup_postgres_dev.ps1` (DEC-026; verificada em 2026-11-02); `verify_postgres_dev.ps1` sem saída padrão sobre arquivo versionado; `postgres_dev.ps1 -Action Sql -AsAdmin`; `implement/tools/POSTGRES-DEV.md` (seção "segunda máquina"); nova evidência `implement/data/environment/postgres-dev-validation-lucas.json` | `postgres_dev.ps1 -Action Check` mostra 17.11 em 127.0.0.1:55432 sem superusuário (CA-048 local); `git diff` vazio em `postgres-dev-validation.json`, a evidência do PO | M1 |
| TOP-04 | Driver PostgreSQL e conexão | Dados e Integração | TOP-03, DEC-027 | `implement/requirements.txt` (`psycopg[binary]`, `SQLAlchemy`), `implement/src/persistence/postgres/engine.py` (`criar_engine` com `pool_size`/`max_overflow` configuráveis, `pool_pre_ping`, `pool_recycle`, `NullPool` em ferramentas e testes; `pg_disponivel`) | `test_pg_conexao.py`: conecta lendo `runtime.json` e o `pgpass-processos.conf` fora do repositório; `git grep` não encontra nenhuma senha; transação com rollback; depois de cada classe, as conexões de `aquagraph_dev` em `pg_stat_activity` voltam ao número inicial; orçamento de conexões em `POSTGRES-DEV.md` (DEC-026, item 6) | M1 |
| TOP-05 | Migrações versionadas, acessos dos processos e banco de teste isolado | Dados e Integração | TOP-04 | `implement/alembic.ini`, `implement/migrations/{env.py,script.py.mako}`, `implement/migrations/bootstrap/00_papeis.sql` + `vps_01_banco.sql` + `tools/db_bootstrap.py` (fases com autocommit: papéis NOLOGIN no banco `postgres`; `CREATE DATABASE aquagraph_test` fora de transação; schema pelo `env.py`), `tools/postgres_dev.ps1 -Action PrepararAcessos` (login `aquagraph_app_login`; `pgpass-processos.conf` com `aquagraph_dev` e `aquagraph_app_login` para `aquagraph_dev` e `aquagraph_test`, sem `aquagraph_admin`; senhas por DPAPI, nunca impressas), `POSTGRES-DEV.md`, `src/persistence/postgres/tabelas.py`, `tests/apoio.py` (`CasoPostgres`); Alembic conforme DEC-027 | `db_bootstrap.py` executado duas vezes (a segunda relata 0 objetos criados; saída no relatório do passo); `test_pg_migracoes.py`: estado do bootstrap conferido pelo catálogo, aplica do zero e reaplica sem efeito; `tabelas.py` = banco; `test_pg_conexao`: conecta em `aquagraph_test` e em `aquagraph_dev` pelo `pgpass-processos.conf`, que não tem linha de `aquagraph_admin`; os testes usam `aquagraph_test` e nunca `aquagraph_dev`; executado com `AQUAGRAPH_EXIGIR_PG=1`, sem testes pulados | M1 |
| TOP-06 | Worker e agendador (4 passos) | Simulação e Análise | TOP-01, TNET3-09 | **.a** `src/tasks/handlers.py`, `InlineExecutor` e `Worker.run_once` com as tarefas leves do replay; **.b** `SubprocessExecutor` (spawn, `Pipe`, limite, kill, log próprio do filho) — o filho reutilizável com `Pipe` ainda está "a verificar" (cap. 2 §2.11); **.c** `src/tasks/scheduler.py` (APScheduler, pin da DEC-027, lock consultivo por schema); **.d** `tools/aquagraph_dev.ps1` (usuário/papel e `PGPASSFILE` por processo; `--server.address 127.0.0.1` no app) | **.a** `test_worker.py`: tarefas leves inline, em ordem; **.b** `test_worker.py`: tarefa pesada no filho, com limite e kill, filho reiniciado; **.c** `test_scheduler.py`: registra a `liberacao_replay` a cada 1 s e a `reconciliar_tarefas`; um segundo agendador do mesmo schema sai sem registrar nada (CA-039); funciona sem navegador; **.d** os três processos sobem e param pelo lançador | M2 |
| TOP-07 | Controle do replay | Dados e Integração | TOP-06 | `implement/tools/replay_ctl.py` (`iniciar`, `pausar`, `retomar`, `encerrar`, `status`, `listar`), que registra tarefas `controle_replay` | `test_replay_ctl.py`; a UI dos avaliadores só lê, conforme DEC-042 | M2 |
| TOP-08 | Esquema do modelo digital e repositórios (3 passos) | Dados e Integração | TOP-05, T00-18, TCV-02…06 | `implement/migrations/versions/0003_modelo_integracao.py` (uma revisão por passo, se preciso: 0003a/b/c) e `src/persistence/postgres/{entidades,integracao,conversao}.py`, com extensão de `src/persistence/memory.py`: **.a** `network_elements` + `NetworkElementRepository` (importa `topologia-v1`); **.b** `entity_ids`/`entity_versions` com RLS por tipo para `aquagraph_app`, `conversao.py` (dataclass ↔ JSONB) e views `v_entidades_*`; **.c** integração e mapeamentos (`import_batches`, `unlinked_records`, `integration_conflicts`, `id_mappings` + auditoria) | Em cada passo, `test_repositorios_memoria.py` e `test_pg_repositorios.py` (a mesma bateria, mixin) contra as duas implementações; no .b, `test_pg_migracoes` prova que o papel do app não insere versão de `Trecho`, `No`, `Sensor` ou `Leitura` (DEC-040) | M4 |
| TOP-09 | Imagem de contêiner | Coordenação | M14 | `deploy/Dockerfile` | Verificação estática em `test_deploy_artifacts.py`; o build não é executado porque não há Docker (a verificar quando houver) | M15 |
| TOP-10 | Compose: banco, migrate, web, worker, agendador e Caddy | Coordenação | TOP-09 | `deploy/docker-compose.yml`, escrito **em sintaxe JSON** (YAML válido; o Compose aceita — a verificar quando houver Docker) | PostgreSQL sem porta publicada (CA-048); volumes persistentes; teste estático com `json.loads`, sem PyYAML (DEC-053) | M15 |
| TOP-11 | Caddy, autenticação e segredos | Coordenação | TOP-10 | `deploy/Caddyfile`, `deploy/.env.example` | Autenticação do Web App conforme DEC-053; nenhum segredo real nos arquivos | M15 |
| TOP-12 | Backup e restauração | Dados e Integração | TOP-08 | `deploy/backup/` (`pg_dump` + artefatos); `tools/postgres_dev.ps1 -Action PrepararAcessos -Banco aquagraph_restore_test` (cria o banco como `aquagraph_admin` e acrescenta a linha dele ao `pgpass-processos.conf`) | Ensaio local: restaurar em `aquagraph_restore_test` e comparar contagens e hashes (CA-050 parcial; destino externo depende de PND-013) | M15 |
| TOP-13 | Runbook e checklist de implantação | Coordenação | TOP-09…12 | `deploy/README-implantacao.md` e `deploy/tailscale/README.md` (runbook), `docs/implantacao.md`, checklist de CA-047…CA-054 | Cada CA da VPS marcado "planejado — não executado"; nenhum deploy | M15 |
| TOP-14 | Medição local de recursos | Validação | M13 | `tools/relatorio_operacao.py`, `implement/reports/recursos-local.md` | CPU, RAM, tempo de simulação e fila medidos nesta máquina (CA-053 parcial; não vale para a VPS) | M14 |
| TOP-15 | Observabilidade mínima | Simulação e Análise | TOP-06 | `src/observabilidade.py` (logs JSON por linha, **um arquivo por processo** `<componente>-<pid>.log`, sem segredos), heartbeats de worker e agendador (`process_heartbeats`, `HeartbeatRepository`), view `v_status_sistema`, `ReplayService.estado_operacional()` com `[operacao] worker_sem_sinal_s` | `test_observabilidade.py`: eventos obrigatórios do cap. 2 §2.7.3 registrados; DSN sem senha nos logs; dois processos escrevendo ao mesmo tempo sem nenhum "Logging error"; o serviço devolve `processamento = "indisponivel"` com heartbeat do worker mais antigo que 10 s (CA-042) | M2 |

#### 5.4.4 TCV — contrato v2

Cada passo TCV altera, **no mesmo commit**:
- `contracts/README.md`, incluindo a linha da §6 "Histórico de versões" (único changelog; não há `contracts/CHANGELOG.md`) e o status de versão da seção ("v2 aplicada (TCV-xx)");
- `implement/src/domain/models.py` e os módulos irmãos de `src/domain/` (cap. 2 §2.2.3), além de `DomainEntity` e `_ENTITY_TYPES` em `data_store.py` se surgir entidade nova;
- os testes de conformidade e de invariantes;
- os exemplos do contrato;
- as specs que citam os campos alterados.

| ID | Entrega | Depende de | Pronto quando | Marco |
|---|---|---|---|---|
| TCV-01 | Proposta completa do contrato v2 (DEC-032) | T00-04, T00-05 | Toda mudança de C-11, C-16 e C-40 listada com consumidores afetados e o passo que a aplica (mapa grupo → passo da DEC-032); status "provisório"; cada seção com o seu status de versão ("v1 vigente; v2 proposta, aplicação na TCV-xx") | M3 |
| TCV-02 | Identidade, topologia e coordenadas (2 passos) | TCV-01 | **.a** regras transversais (§1, convenções de sinal), `Proveniencia`, `IntervaloTempo`, Setor v2 com `sistema_coordenadas = "ESQUEMA:net3"` e `ids.py` (DEC-030, DEC-029, DEC-033); **.b** No, Trecho (só tubulação), entidades `Bomba` e `Valvula` (DEC-031, **desvio declarado** da resolução recomendada do C-08 — ratificação pedida com prioridade na PND-020) e `No.elevacao_hipotese`; coordenada de desenho não passa mais como WGS84 | M3 |
| TCV-03 | Cenários, resultados e proveniência | TCV-02 | Estado "pendente de execução" no contrato como valor derivado de `VisaoCenario.estado_resultado` (§5; desvio de forma do C-22, DEC-045); `Alteracao` com bomba/válvula (DEC-031); proveniência do resultado (`simulado` × `ilustrativo`, DEC-033); `ResultadoSimulacao` por execução + `SerieResultado`; `limite_amostra`; série temporal por amostra; mapeamento `scenario.json` → `Cenario`; parecer técnico (DEC-045) | M3 |
| TCV-04 | Importação, leituras e validade (2 passos) | TCV-03 | **.a** Sensor, Leitura (`origem = simulada`), EventoOperacional e linha do tempo das leituras (DEC-035, DEC-036); validade de pressão negativa e convenções de sinal (DEC-034); `versao_regras`; **.b** envelope de importação e vínculo (DEC-039), contrato §4/§5.1 v2 | M3 |
| TCV-05 | Investigação de ocorrência e alertas | TCV-04 | Evidências a favor, contra e ausentes; recomendações; `hipoteses_indistinguiveis`; suporte relativo não calibrado (DEC-044); `Alerta` como tipo de serviço; fonte da severidade (DEC-042) | M3 |
| TCV-06 | Registro de campo | TCV-05 | Enums canônicos com mapeamento dos valores das specs; justificativa de descarte; versão de laudo; diâmetro instalado (DEC-048) | M3 |
| TCV-07 | Exemplos migrados e executáveis | TCV-06 | `test_contrato_exemplos.py`: todo exemplo JSON das seções já em v2 usa `net3` e IDs canônicos e instancia os modelos; o AP-001 fica para a TCV-08, porque a §2.13 continua "v1 vigente" até lá | M3 |
| TCV-08 | Seção F07 | M6 | Natureza da saída, ajuste de incerteza e consequência (DEC-047); `calibrado`; **AP-001 migrado**; status da §2.13 → "v2 aplicada (TCV-08)" | M7 |
| TCV-09 | Seção F06 | M10 | `sem_ganho`, limitações, dados ausentes, localização em nó ou trecho, modalidade e objetivo (DEC-046); status da §2.12 → "v2 aplicada" | M11 |
| TCV-10 | Seção F10 | M9 | `ResultadoDeteccao` (classe `sintetico`) e indicador de calibração (DEC-049); o `IntervaloTempo` já entrou na TCV-02.a; status da seção → "v2 aplicada" | M13 |

O conteúdo campo a campo de cada TCV está no cap. 3 §3.3, e o mapa grupo → passo, na DEC-032. TCV-02 e TCV-04 são feitas em dois passos cada (`.a`/`.b`, obrigatórios); a TMOCK-02 pode ser feita em passos `.a`–`.d` (opcionais), na divisão do cap. 3 §3.10. Cada passo é um commit que pode reunir grupos de DECs diferentes da mesma entidade; a reversão de uma DEC é por commit de correção, guiada pelo §9 do `PROJECT_STATE.md` (DEC-019, item 3d).

As seções F07, F06 e F10 entram só na hora do uso: o dataset de mocks não depende delas, e aplicá-las junto da feature mantém o contrato estável no restante do tempo. A proposta completa (TCV-01) fixa a forma final desde o M3, e o **status de versão por seção** ("v1 vigente; v2 proposta (DEC-032), aplicação na TCV-xx") deixa a versão mista do M3 ao M13 explícita: o `test_contrato_modelos` lê esse status e compara cada seção com as dataclasses da versão vigente, o que preserva a atualização síncrona (AGENTS.md §3, regra 7).

#### 5.4.5 TMOCK — dados demonstrativos

| ID | Entrega | Papel | Depende de | Artefatos | Pronto quando | Marco |
|---|---|---|---|---|---|---|
| TMOCK-01 | Catálogo único de fixtures ancorado na Net3 (DEC-037) | Dados e Integração | TCV-02 | `mocks/catalogo_fixtures.json` (FX-01..FX-22 do cap. 3 §3.5.2), `mocks/.gitattributes`, `mocks/README.md`; fixtures dos CAs em `docs/validacao.md` | CA-002…CA-010 apontam para elementos Net3 canônicos; somem os IDs inexistentes (T-010, N-020, T-015, T-009, N-008, V-02) | M3 |
| TMOCK-02 | Gerador determinístico | Dados e Integração | TMOCK-01, TNET3-11, TCV-06 | `implement/tools/gerar_mocks.py`, `implement/tools/mockgen/`, `implement/config/gerador_mocks.toml` | Parâmetros de DEC-038; lê só `topologia-v1/`, `reference-v1` e o catálogo (`test_mockgen_sem_import_wntr`: nenhum `import wntr`, nenhuma leitura do `.inp`); todo registro gerado é validado pelos modelos; lacunas do S-003 recorrentes; inclui eventos operacionais sintéticos (C-43) | M3 |
| TMOCK-03 | Testes de coerência (CA-022) | Validação | TMOCK-02 | `implement/tests/test_gerador_mocks.py` | A mesma semente gera os mesmos bytes; a idade deriva da data de instalação e da data de referência; nenhum evento precede a instalação; nada fica após a janela; proveniência sintética | M3 |
| TMOCK-04 | Dataset v1 gerado e versionado | Dados e Integração | TMOCK-03 | `mocks/{gis,scada,manutencao,hidraulica,mapeamento}/…`, `mocks/manifest.json`, `mocks/.gitattributes` (`-text`) | Os hashes do manifesto conferem num checkout com `core.autocrlf=true` | M3 |
| TMOCK-05 | Verificação física das fixtures CA-007/CA-008 com o adaptador WNTR | Simulação e Análise | T05-02, TMOCK-04 | `tests/test_fixtures_wntr.py` (`test_fixture_ca007_indistinguivel`, `test_fixture_ca008_sem_ganho`) | Δ(N-15) ∈ [0,99; 1,00] mca com 10 L/s e < 10⁻³ mca nos demais nós; `N-60` sem ganho (cap. 3 §3.1 e §3.5) | M8 |

#### 5.4.6 TUI — casca da UI e sistema visual

| ID | Entrega | Depende de | Artefatos | Pronto quando | Marco |
|---|---|---|---|---|---|
| TUI-01 | Spike do mapa esquemático (S-UI-01) **reexecutado no repositório** | TUI-08, TNET3-11 | `tests/test_ui_map_viewer.py` (primeira versão: `test_s_ui_01` portado, sobre `topologia-v1`), roteiro de capturas do spike e `implement/reports/evidencias/M5/spike-s-ui-01/` (log + capturas versionados); só depois, nota "aprovado" na DEC-029 e no `PROJECT_STATE.md`. Até lá, o estado é "aprovado em experimento de planejamento não versionado" (cap. 4 §4.5.2) | `OrthographicView` renderiza com eixo Y correto, a seleção `on_select` funciona em nó e em ligação e o zoom se mantém, com evidência versionada, **ou** o fallback em Altair é adotado (CT-04) | M5 |
| TUI-02 | Casca, navegação, tema e **faixa mínima** (fatia vertical "reprodução visível") | T00-18, TNET3-10, TOP-15 | `src/ui/app.py` (confere cwd e endereço; sem shim), `src/ui/state.py`, `src/ui/pages/tela1_monitoramento.py`, `src/ui/pages/tela2_simulacao.py`, `implement/.streamlit/config.toml`, `src/ui/components/theme.py` + `theme.css`, `src/ui/assets/aquagraph.svg`, versão mínima de `replay_bar.py` (estado, amostra e instante de `replay.estado_operacional()`, sem quádrupla), `docs/design/README.md` (DEC-052) | `test_ui_shell.py` (AppTest): duas páginas com os nomes da DEC-015 e nenhuma exceção; faixa mínima lida do estado operacional; reexecutar a página não altera o cursor; `app.py` para fora de `implement/`; tema escuro inspirado na referência, sem o conteúdo dela (DEC-052); uma captura da faixa avançando (TUI-08) | M2 |
| TUI-03 | Componentes de estado, proveniência e qualidade | TUI-02, TCV-04 | `src/ui/components/{badges,states,formatting,textos,vm,dialogos}.py`, `src/ui/pages/galeria.py` (só com `AQUAGRAPH_GALERIA=1`) | `test_ui_components.py`: textos canônicos (DEC-051); nulo nunca vira "0" nem vazio; quádrupla sempre presente e sem a proveniência; atributos do `.inp` como `Modelo` e nunca como `Sintético — dado demonstrativo` | M5 |
| TUI-04 | Faixa de reprodução completa, controle do operador e estado do sistema | TUI-03, TNET3-10, TOP-15 | `src/ui/components/replay_bar.py` (`deve_reexecutar`, processamento dentro do fragmento, diálogo aberto; + painel "Controle da demonstração" com `AQUAGRAPH_MODO_OPERADOR=1`), `src/ui/components/system_status.py` | `test_ui_replay_bar.py`: só lê o estado; não mostra nada além do cursor; cobre os 6 estados (inclui "encerrada pelo operador"); faixa "Modo demonstração — telemetria simulada"; fim da série sinalizado (CA-051); reexecuta com mudança de cursor, estado ou processamento e nunca com diálogo aberto; processamento indisponível vira falha (CA-042) | M5 |
| TUI-05 | Aba "Integração" (pendências de integração) | T01-10, TUI-03 | `src/ui/components/integration_panel.py` | `test_ui_integracao.py`: relatório de importação, registros sem vínculo e conflitos visíveis (CA-005, item 4) | M6 |
| TUI-06 | Selo calculado × ilustrativo e rodapé de fontes | T05-05 | `badges.py` e rodapé da casca | Todo resultado exibido traz o selo `Simulado — Net3/WNTR` ou `Resultado Ilustrativo — Mock Demonstrativo` (Etapa B) | M10 |
| TUI-07 | Revisão visual e de acessibilidade | M13 | Tema e CSS | Contraste dos tokens verificado; capturas das duas telas em 1600×1250, 1366×768 e 1536×864, com o topo do mapa ≤ 380 px nas duas resoluções de notebook (`getBoundingClientRect`); nenhuma informação decorativa, repetida ou sem lastro (checklist cap. 4 §4.9) | M14 |
| TUI-08 | Ferramenta de capturas de tela por CDP | TUI-02 | `tools/capturar_telas.py`, `tools/roteiro_capturas.json`; pin `websockets==17.4` (DEC-027) | Capturas sobre a **pilha local real** no schema `aquagraph_capturas` (`--preparar` importa a preparação e, a partir do M4, os mocks; executa `replay_ctl iniciar`; espera o cursor-alvo; `pausar`; captura; `retomar`), sem código de teste em `src/`; `capturas.json` com URL, commit, versões, resolução, **cursor** e verificações; sem navegador, termina com aviso e o marco usa só AppTest (cap. 4 §4.10.4) | M2 |

#### 5.4.7 TVAL — validação transversal e demonstração

| ID | Entrega | Depende de | Artefatos | Pronto quando | Marco |
|---|---|---|---|---|---|
| TVAL-01 | E2E do replay com banco | TOP-06, TOP-07 | `tests/test_e2e_replay_pg.py` | Com relógio injetado: start, ticks atrasados, reinício do worker, pausa e retomada, conclusão após 168 min simulados, novo ID (CA-019 no backend, CA-041, CA-051) | M2 |
| TVAL-02 | Tela 1 sem dado futuro e refresh inerte | TUI-04, T02-04 | `tests/test_ui_tela1.py` | AppTest: reexecutar a página não altera `replay_runs.cursor` e nenhum dado passa do cursor (CA-019 completo) | M5 |
| TVAL-03 | Isolamento da Tela 2 | T05-07 | `tests/test_simulation_isolation.py` | Hashes e contagens da referência, do replay, dos alertas e dos históricos são iguais antes e depois de executar um cenário (CA-020, CA-052) | M10 |
| TVAL-04 | E2E de UI do ciclo completo | T08-07 | `tests/test_ui_ciclo.py` | Ocorrência → simulador → laudo inconclusivo → ocorrência continua em investigação, com o diálogo de registro aberto pela chave `ag_dialogo` (no AppTest, um `st.dialog` aberto só por clique perde o botão na reexecução; cap. 4 §4.6.4) | M12 |
| TVAL-05 | E2E consolidado das duas telas | M13 | `tests/test_ui_tela1.py`, `tests/test_ui_tela2.py` | Fluxos principais verdes | M14 |
| TVAL-06 | CAs operacionais locais | TVAL-05 | `tests/test_operacao_local.py` + uma execução real de 168 min registrada | CA-037…CA-046, CA-049, CA-051 e CA-052 verificados, ou justificado o motivo de não verificar | M14 |
| TVAL-07 | Roteiro de demonstração e evidências | TVAL-06 | `docs/demo/roteiro-demonstracao.md`, `implement/reports/evidencias/` | Roteiro executado do zero (instalação → demonstração) com checklist e marcações de tempo: `replay_ctl pausar` no cursor 4 (ou 52, 100, 148) para mostrar o CA-003; os cursores em que o N-10 fica negativo (0, 23, 47, 71, 95, 119, 143, 167) para a pressão negativa; capturas feitas com a reprodução pausada no cursor-alvo; nenhuma etapa depende de "pegar" uma janela de 1 minuto | M14 |
| TVAL-08 | Smoke real com Ollama | T09-06 + confirmação do usuário | `implement/reports/f09-smoke.md` | Executado só se a instalação for autorizada; caso contrário, registrado como "não executado" | M16 |

#### 5.4.8 Tarefas novas dentro das features

| ID | Entrega | Papel | Depende de | Artefatos | Pronto quando | Marco |
|---|---|---|---|---|---|---|
| T01-11 | Testes das invariantes do modelo (complemento de T01-01) | Validação | — | `tests/test_domain_invariants.py` | Cobertas as invariantes de No, Trecho, Sensor, geometria, ordem de datas, Cenario, RecomendacaoSensor e as faixas [0,1] | M0 |
| T01-12 | Ingestão como tarefa persistente | Dados e Integração | TOP-01, T01-06 | Handler `ingestao`; `tools/importar_mocks.py` | `test_ingestion_task.py`: lote idempotente; reimportar não duplica (CA-040); relatório persistido no banco e exportável para fora do repositório | M4 |
| T02-08 | Revisão de spec, plan e tasks da F02 | Especificação e Produto | T00-06 | `docs/specs/F02-consulta-setor/*` | Contexto único, replay, `Alerta` e regra de status coerentes com as decisões | M5 |
| T03-07 | Revisão da spec F03 | Especificação e Produto | TCV-04 | `docs/specs/F03-inspecao-trecho/*` | Origem por atributo, valor com origem (v2), replay | M6 |
| T04-07 | Revisão da spec F04 | Especificação e Produto | TCV-05 | `docs/specs/F04-investigacao-ocorrencia/*` | Estruturas, limiar e payload | M9 |
| T04-08 | Comparação de hipóteses (indistinguibilidade) | Simulação e Análise | T05-02, T04-01, T05-10 | `src/analysis/indistinguishability.py` + `OccurrenceInvestigationService.assess_hypotheses` (`src/services/occurrence_investigation.py`) + handler `avaliacao_hipoteses` (`src/tasks/handlers.py`), enfileirado ao fim de cada `simulacao` de cenário com `hipotese_id` e pela ação "Reavaliar Hipóteses" | ΔP nos sensores existentes abaixo do limiar versionado resulta em `hipoteses_indistinguiveis = true`, calculado em [0, min(limite_amostra, cursor)] e gravado como nova versão da ocorrência pela tarefa, nunca na renderização; com cursor −1, nada é gravado (`test_indistinguishable.py`) | M9 |
| T05-08 | Revisão da spec F05 | Especificação e Produto | TCV-03 | `docs/specs/F05-comparacao-cenarios/*` | Pendência, ações, parecer, execução assíncrona, horizonte e interface unificada | M8 |
| T05-09 | Persistência isolada de cenários e resultados | Dados e Integração | TOP-08, TCV-03 | `implement/migrations/versions/0004_cenarios.py`, `src/persistence/postgres/cenarios.py` (`ScenarioRunRepository`) | `test_scenario_store.py`: execução e versão próprias; nenhuma escrita em tabelas do replay | M8 |
| T05-10 | Execução de cenário como tarefa | Simulação e Análise | TOP-06, T05-02 | Handler `simulacao` (processo filho); `tools/tarefa.py enfileirar simulacao` | `test_simulation_task.py`: limite de tempo, status e nova tentativa (CA-043); manifesto do experimento (CA-017, CA-049) | M8 |
| T05-11 | Parecer técnico | Interface + Dados e Integração | T05-05 | Serviço + componente | `test_parecer.py`: parecer persistido e versionado (DEC-045) | M10 |
| T06-07 | Modalidades ActiveSensing (RF-011) | Simulação e Análise | T06-02 | `src/services/sensor_evaluation.py` | O resultado identifica modalidade, objetivo, restrições e métrica de ganho. Incluída pela DEC-046 (item 8); adiável com registro se o marco estourar | M11 |
| T06-08 | Teste de CA-016 | Validação | T06-07 | `tests/test_active_sensing.py` | Seleção avaliada em cenários independentes | M11 |
| T06-09 | Revisão da spec F06 | Especificação e Produto | TCV-09 | `docs/specs/F06-avaliacao-sensores/*` | Limiares, assinatura e RF-011 | M11 |
| T07-09 | Revisão da spec F07 + base temporal sintética | Especificação e Produto + Simulação e Análise | TCV-08, TMOCK-04, PND-011 atualizada (T00-04) | `docs/specs/F07-priorizacao-manutencao/*`, `src/analysis/training_data.py`; pin `scikit-learn==1.9.1` só se a PND-011 já registra a dependência como decidida provisoriamente (senão, CT-03) | Data de corte T, ativos sem falha e eventos datados; evento de falha = `Intervencao.evento_falha` (`motivo` em {rompimento, vazamento} e `tipo` em {reparo_pontual, substituicao_trecho}; DEC-047, item 9); contagens de eventos de treino e de teste iguais às do manifesto de mocks (planejamento: 157 e 9); dataset rotulado como sintético | M7 |
| T07-10 | Priorização como tarefa persistente | Simulação e Análise | T07-03, TOP-01 | Handlers `priorizacao` e `treinamento` | `test_priority_task.py`: nada roda na renderização (RNF-008); `modelo_id` e `dataset_id` registrados; nenhum `pickle`/`joblib`: o treinamento grava JSON (parâmetros, importâncias, métricas, hash) e a priorização reconstrói o modelo do mesmo dataset e confere o hash (DEC-047, item 12) | M7 |
| T08-08 | Revisão da spec F08 | Especificação e Produto | TCV-06 | `docs/specs/F08-registro-campo/*` | Enums e transições | M12 |
| T09-07 | Teste de CA-018 | Validação | T09-08 | `tests/test_assistant_tools.py` | Allowlist, argumentos validados (IDs canônicos, intervalo ≤ cursor), rascunho criado com ID e status `rascunho`, nenhuma tarefa registrada pelo assistente, fallback convencional | M16 |
| T09-08 | Ferramentas da allowlist e cliente configurável | Simulação e Análise | T09-01 | `src/assistant/tools.py`, configuração `[f09]` | Timeout, concorrência e autenticação configuráveis; cada chamada de ferramenta registrada em log de auditoria; sem `AnalyticalTask(origem="assistente")` no MVP (DEC-050) | M16 |
| T09-09 | Revisão da spec F09 | Especificação e Produto | M15 | `docs/specs/F09-assistente-ia/*` | Status, endpoint, ferramentas e textos | M16 |
| T10-08 | Eventos de vazamento independentes | Simulação e Análise | T05-02, T10-01 | `tools/gerar_eventos_f10.py`; `implement/data/prepared/net3/eventos-vazamento-v1/` (classe `sintetico`; sem preparação de demonstração injetada no replay — DEC-049) | `test_leak_events.py`: semente, versão, classe `sintetico` e split por evento registrados | M13 |
| T10-09 | Detecção por janela liberada | Simulação e Análise | T10-02, TOP-06 | Handler `deteccao` | `test_detection_task.py`: preenche `analyzed_at`; falha de dados é diferente de "sem anomalia" (CA-042) | M13 |

**Contagem:** 93 tarefas novas (87 da versão inicial + 6 incluídas na consolidação: T00-17, T00-18, TNET3-12, TOP-15, TMOCK-05 e TUI-08).
- T00: 18, das quais T00-01 já feita.
- TNET3: 8.
- TOP: 15 (TOP-01 e TOP-02 apenas formalizadas).
- TCV: 10.
- TMOCK: 5.
- TUI: 8.
- TVAL: 8.
- Novas em features: 21.

Com as 70 dos `tasks.md` e as 4 TNET3 que já existiam (01–04), o plano soma 167 tarefas. Isso dá **189 passos** (commits): 167 tarefas − 5 já feitas (T00-01, TNET3-01, TNET3-03, T01-01, T01-09) + 17 passos de fechamento de marco + 10 passos a mais das tarefas divididas obrigatoriamente (TCV-02 e TCV-04 em 2; TOP-06 e T05-02 em 4; TOP-08 em 3). Os passos opcionais da TMOCK-02 (`.a`–`.d`, cap. 3 §3.10) não entram na conta; por isso 189 é um **mínimo**.

#### 5.4.9 Regras do teste de arquitetura (T00-12)

O `test_arquitetura.py` percorre `implement/src/**/*.py` com `ast` e falha quando:

1. `wntr` é importado fora de `src/simulation/` (as ferramentas em `implement/tools/` ficam fora da varredura). Fonte: AGENTS.md §3, regra 4.
2. `streamlit`, `pydeck` ou `altair` são importados fora de `src/ui/`. Fonte: AGENTS.md §3, regras 1 e 2.
3. `src/domain/` importa algo além da biblioteca padrão.
4. `src/ui/` importa `src.persistence`, `src.simulation`, `src.analysis`, `src.replay`, `src.adapters`, `src.assistant` ou o driver de banco. A UI consome `src.services` (tipos e DTOs) e recebe os serviços pelo `ContextoAplicacao`; só `ui/state.py` importa `src.bootstrap`; importar tipos de `src.domain` é permitido.
5. Fora de `src/bootstrap.py`, algum módulo importa `src.assistant` (o `chat_panel.py` recebe o serviço pelo `ContextoAplicacao`). Fonte: regra 6 (LLM desacoplado).
6. `src/adapters/` abre arquivo em modo de escrita (RNF-002).

A matriz completa (camadas, bibliotecas externas proibidas, pontos de entrada únicos e ausência de `__init__.py`) está no cap. 2 §2.3; o teste cobre as duas listas.

---

### 5.5 Sequência de marcos

#### 5.5.1 Visão geral

| Marco | Objetivo (fatia vertical) | Passos | CAs de saída | Demonstração | Push |
|---|---|---|---|---|---|
| M0 | Fundação: plano, decisões provisórias, estado e numeração sincronizados, dependências fixadas, guardas de arquitetura e contrato | 15 | — (RNF-001, RNF-005) | Venv novo a partir de `implement/requirements-lock.txt`; suíte; relatório de aceite de base | Sim (1º push) |
| M1 | PostgreSQL local e base fixa Net3 persistida | 9 | CA-021, CA-040 (preparação), CA-048 (local) | Importação de `reference-v1`; reimportação recusada; papel de aplicação sem acesso às tabelas-base | Sim |
| M2 | Reprodução temporal persistente (worker, agendador e fila) **e a primeira fatia de UI: reprodução visível** | 14 | CA-019 (backend + faixa: refresh inerte), CA-037, CA-039, CA-041, CA-051, CA-052 | Worker liberando 1 amostra por minuto; reinício recupera; pausa e retomada; a faixa mínima da Tela 1 acompanha o cursor e F5 não o avança | Sim |
| M3 | Contrato v2, topologia exportada e dados demonstrativos coerentes | 15 | CA-022 | Gerador reproduz o dataset versionado byte a byte; exemplos do contrato válidos | Sim |
| M4 | F01: modelo digital integrado (Net3 + mocks) persistido | 14 | CA-005 (serviço), CA-040 | Ingestão como tarefa; relatório com registros sem vínculo e conflitos; segunda execução sem duplicar | Sim |
| M5 | Tela 1 v1 (mapa, F02 e faixa completa) | 14 | CA-001, CA-004, CA-019 (completo), CA-042 (parcial) | Tela 1 com esquema Net3, alertas e reprodução avançando; F5 não avança o relógio | Sim |
| M6 | F03: inspeção de trecho, leituras e aba Integração | 9 | CA-002, CA-003, CA-005 (completo) | Painel de trecho com "Desconhecido"; leitura desatualizada; linha do tempo até o cursor | Sim |
| M7 | F07: priorização preventiva na Tela 1 | 12 | CA-009, CA-049 (F07) | Ranking com pontuação não calibrada, camada no mapa, trecho incompleto fora da faixa mínima | Sim |
| M8 | Motor de simulação Net3/WNTR (Etapa B, backend) | 11 | CA-017, CA-020 (backend), CA-043, CA-049 | Cenário com vazamento executado como tarefa; manifesto do experimento; replay intacto | Sim |
| M9 | F04: investigação de ocorrência | 8 | CA-007 | Ocorrência com hipóteses indistinguíveis calculadas; candidatos no mapa | Sim |
| M10 | F05: Tela 2 (cenários) e "Investigar no simulador" | 10 | CA-006, CA-020 (completo), CA-052 | Da ocorrência à Tela 2; pendente → execução → ΔP; Tela 1 inalterada | Sim |
| M11 | F06: planejamento de sensores (Tela 2, Modo 2) | 11 | CA-008, CA-016 (incluído pela DEC-046; adiável só com registro) | Sensor virtual "sem ganho" e sensor com ganho | Sim |
| M12 | F08: registro de campo e ciclo "Aprende" | 10 | CA-010, ciclo E2E | Laudo inconclusivo mantém a investigação; laudo confirmado entra no histórico | Sim |
| M13 | F10: detecção e localização experimental | 11 | CA-014, CA-015, CA-042 | Detector por janela liberada; ranking com múltiplos candidatos e score não calibrado | Sim |
| M14 | Verificação integrada, operação local e roteiro (candidato a versão local) | 8 | Todos os CAs do escopo local, como "Verificado em demonstração — não é validação operacional" (DEC-023); CA-038, CA-044, CA-053 (parcial) | Roteiro completo: Detecta → Localiza → Investiga → Prioriza → Aprende | Sim |
| M15 | Artefatos de implantação (preparados, não executados) | 6 | CA-047…CA-054 registrados como planejados; CA-050 (ensaio local) | Revisão dos artefatos; teste estático verde | Sim |
| M16 | F09: assistente (opcional) e sincronização final | 12 | CA-011, CA-012, CA-013, CA-018, CA-045, CA-046, CA-047 (configuração) | Painel do assistente; com o Ollama desligado, tudo funciona | Sim |

#### 5.5.2 Dependências entre marcos e caminho crítico

```mermaid
flowchart LR
  M0 --> M1 --> M2
  M0 --> M3
  M1 --> M4
  M2 --> M4
  M3 --> M4
  M4 --> M5
  M2 --> M5
  M5 --> M6 --> M7
  M2 --> M8
  M3 --> M8
  M4 --> M8
  M6 --> M9
  M8 --> M9 --> M10 --> M11
  M9 --> M12
  M8 --> M13
  M9 --> M13
  M7 --> M14
  M11 --> M14
  M12 --> M14
  M13 --> M14 --> M15 --> M16
```

- **Ordem do roadmap respeitada, exceto F09 depois de F10** (decisão 3 do usuário; DEC-050): F01 (M4) → F02 (M5) → F03 (M6) → F07 (M7) → F04 (M9) → F05 (M10) → F06 (M11) → F08 (M12) → F10 (M13) → F09 (M16). O `docs/roadmap.md` lista F09 antes de F10; a inversão é registrada nele na T00-08.
- **Desvio na ordem de tarefas:** o backend da F05 (M8) vem antes da F04. O motor WNTR é infraestrutura de F04, F05, F06 e F10 (DEC-003; coordenação §4: adaptadores antes dos serviços que os consomem).
- **Fatia vertical cedo:** o M2 termina com a casca e a faixa mínima da Tela 1 (TUI-02) e a ferramenta de capturas (TUI-08): no passo ≈ 36, a reprodução persistente já aparece no navegador, com F5 inerte. A sincronização documental ampla de produto e arquitetura (T00-08) foi para o M5, o marco da primeira tela completa (R09). O mapa entra no M5, depois da TUI-01, porque depende da `topologia-v1` (M3).
- **Caminho crítico:** M0 → M1 → M2 → M4 → M5 → M6 → M9 → M10 → M12 → M14.
- **O que pode ser antecipado num bloqueio do banco** (contingência, 5.9):
  - M3 inteiro (contrato, `topologia-v1` e mocks) não usa banco;
  - do M8, só as tarefas que não usam banco: T05-01, T05-02 (.a–.d), TNET3-02 e TMOCK-05. O M8 completo depende do M2 (fila e worker) e do M4 (migração 0003, base da T05-09 e da 0004);
  - M13 depende de M8 e M9 (a TCV-10 depende só do M9).

#### 5.5.3 Procedimento comum

**Em todo passo:**
1. `git status` limpo e branch `feature/mvp-aquagraph`.
2. Implementar só os arquivos da tarefa.
3. `PY -B -m unittest discover -s tests -v` a partir de `implement/`.
4. Atualizar o `PROJECT_STATE.md` (5.11).
5. Stage seletivo (`git add <arquivos>`, nunca `git add .` ou `-A`).
6. Conferir `git diff --cached`: nenhum segredo e nenhum arquivo fora do escopo.
7. Commit com a mensagem de 5.11.3.

**No fechamento de marco (um passo próprio):**
1. Rodar a suíte com `AQUAGRAPH_EXIGIR_PG=1` (a partir do M1) e gerar o relatório de aceite: `PY -B tools/matriz_ca.py --marco Mx --saida reports/aceite/Mx.md`. O comando sai com 1 se algum CA de saída do Mx (`config/marcos.toml`) não tiver teste aprovado ou tiver teste pulado; nesse caso o marco não fecha.
2. Escrever o relatório do marco em `implement/reports/marcos/Mx.md` (6 seções, 5.11.4).
3. Marcar o marco como concluído no `PROJECT_STATE.md` (estado das tarefas: `Verificada`).
4. Fazer o commit.
5. Nos marcos críticos (M1, M2, M3, M8, M10, M12), revisão independente: `/code-review` sobre o diff do marco. Em M15, também `/security-review`. Tratar ou registrar os achados.
6. `git fetch origin`, `git log --oneline HEAD..origin/main` para registrar divergência e `git push origin feature/mvp-aquagraph` (no M0, `-u`).
7. O hash do push e o estado `Integrada` só existem depois do push: ficam registrados no **primeiro passo do marco seguinte** (§4 e §9 do `PROJECT_STATE.md`), nunca num commit extra nem num hash presumido.

---

### 5.6 Detalhamento dos marcos

Em cada marco, a lista de passos já está na ordem de execução, e **cada item é um commit**. O prefixo `tipo(escopo)` sugere a mensagem. Todo marco termina com o passo de fechamento e o push descritos em 5.5.3.

#### M0 — Fundação e governança

- **Objetivo:** plano e estado versionados; decisões do PO adotadas como provisórias e registradas; documentação coerente com o repositório; ambiente reproduzível só a partir do repositório; testes que protegem arquitetura e contrato.
- **Depende de:** nada.
- **Passos:**
  1. `docs(plano)` T00-02: `PLANO_MESTRE.md` (resumo, marcos e tarefas, links), `docs/plano/01..04-*.md` e §4 do `PROJECT_STATE.md`.
  2. `docs(decisoes)` T00-03: governança e fundação, com o status de cada item.
  3. `docs(decisoes)` T00-04: dados, domínio e replay; PNDs novas, PND-011 atualizada e lista de desvios na PND-020.
  4. `docs(decisoes)` T00-05: features, UI e escopo; `docs/plano/01-decisoes.md` reduzido às tabelas.
  5. `docs(validacao)` T00-06: renumeração de CA e RF, matriz e índice de specs.
  6. `docs(estado)` T00-07: auditoria, pendências e coordenação.
  7. `docs(governanca)` T00-09: raiz do código e propriedade (AGENTS.md §4-A sem renumerar, agents/README.md, specs/README.md).
  8. `docs(testes)` T00-10: `testing.md`, `development.md`, ADR marcado como não usado.
  9. `build(deps)` T00-11: `implement/requirements.txt`, lock gerado por `gerar_lock.py`, `.gitattributes`, `verificar_ambiente.py`, `test_verificar_ambiente.py`.
  10. `feat(config)` T00-17: `src/config.py`, `config/regras-v1.toml`, `.env.example`.
  11. `test(arquitetura)` T00-12.
  12. `test(contrato)` T00-13.
  13. `test(dominio)` T01-11.
  14. `feat(validacao)` T00-14: relatório de aceite (`matriz_ca.py`, `config/marcos.toml`).
  15. Fechamento do M0.

  A sincronização de produto e arquitetura (T00-08) fica para o M5 (R09).
- **Critérios de saída:**
  - Suíte verde: os 22 testes existentes mais `test_verificar_ambiente`, `test_config`, `test_arquitetura`, `test_contrato_modelos`, `test_domain_invariants` e `test_matriz_ca`.
  - `git grep -n "CA-001 a CA-01[8]"` vazio (o colchete evita que a busca encontre esta própria linha).
  - Cada CA com um único significado.
  - O `PROJECT_STATE.md` lista todas as decisões provisórias, com o status de cada item, os arquivos e os commits que as implementam (mapa de reversão).
- **Demonstração:**
  - `PY -B tools/verificar_ambiente.py`.
  - Instalação num venv descartável (`%TEMP%`) com `pip install -r requirements-lock.txt` (a partir de `implement/`), depois `import wntr` e a suíte.
  - `PY -B tools/matriz_ca.py --marco M0`: linha de base honesta, com os CAs de produto marcados "sem teste" e saída 0 (o M0 não tem CA de produto como critério de saída).
- **Push:** `git push -u origin feature/mvp-aquagraph`. A permissão de push é verificada aqui (R12).

#### M1 — PostgreSQL local e base fixa Net3 persistida

- **Objetivo:** PostgreSQL 17.11 dev operando nesta máquina com evidência separada (DEC-026); esquema do replay aplicado; `reference-v1` importada de forma transacional e append-only (DEC-041).
- **Depende de:** M0.
- **Passos:**
  1. `docs(replay)` TNET3-05: spec, plan e tasks da reprodução (`docs/specs/F11-reproducao-temporal/`), com registro retroativo de TNET3-01.
  2. `fix(tools)` TNET3-06: padrões do `validate_net3.py`.
  3. `chore(infra)` TOP-03: verificação da instância já instalada, ajustes de `verify_postgres_dev.ps1` e `postgres_dev.ps1 -AsAdmin`, evidência `postgres-dev-validation-lucas.json`.
  4. `feat(persistencia)` T00-18: portas, repositórios em memória, motores e `bootstrap.py`.
  5. `feat(persistencia)` TOP-04: driver, SQLAlchemy Core e `postgres/engine.py`.
  6. `feat(persistencia)` TOP-05: Alembic, bootstrap em fases, `aquagraph_test`, `PrepararAcessos` (`aquagraph_app_login` e `pgpass-processos.conf`) e `CasoPostgres`.
  7. `feat(replay)` TNET3-07: revisão `0001_replay_temporal` e grants.
  8. `feat(replay)` TNET3-08: importação.
  9. Fechamento do M1, com revisão independente.
- **Critérios de saída:**
  - `test_pg_conexao`, `test_pg_migracoes`, `test_pg_replay_views`, `test_replay_preparacao` e `test_pg_repositorios` executados com `AQUAGRAPH_EXIGIR_PG=1`, **sem testes pulados** (o `aquagraph_test` precisa estar no `pgpass-processos.conf`; TOP-05).
  - Nenhum processo da aplicação recebe o `pgpass.conf` com a senha do superusuário.
  - CA-021: preparação registrada com hash da rede, hash do manifesto, contagens e proveniência.
  - CA-040: reimportação recusada sem nenhum efeito.
  - CA-048 local: escuta só em 127.0.0.1.
  - A evidência do PO continua intacta.
- **Demonstração:**
  - `powershell -File tools\postgres_dev.ps1 -Action Check`.
  - `PY -B tools/importar_preparacao.py --preparacao data/prepared/net3/reference-v1`: importação aceita.
  - O mesmo comando de novo: "recusada: preparação já registrada (append-only)".
  - Consulta como papel de aplicação numa tabela-base: `permission denied`.
- **Riscos:** R02, R08, R16.

#### M2 — Reprodução temporal persistente operando

- **Objetivo:** fechar a TNET3-04 e operar o replay de forma persistente, com worker, agendador e fila, e entregar a primeira fatia vertical de UI ("reprodução visível"): a casca e a faixa mínima da Tela 1 acompanhando o cursor. A UI só consulta; a liberação acontece apenas pelo tick do worker.
- **Depende de:** M1.
- **Passos:**
  1. `feat(replay)` TNET3-04: reidratação do `ReplayClock`, transições para `falhou` e para `encerrada` (v2, DEC-041), parâmetros explícitos (60 e 3600 da DEC-017); os 6 testes atuais continuam passando.
  2. `feat(replay)` TNET3-09: `ReplayService`.
  3. `feat(replay)` TNET3-10: views e `ReplayReadRepository`.
  4. `feat(worker)` TOP-01: fila (e §5.4/§5.5 do contrato em v2).
  5. `feat(worker)` TOP-06.a: handlers, `InlineExecutor` e `Worker.run_once` com as tarefas leves.
  6. `feat(worker)` TOP-06.b: `SubprocessExecutor` (spawn, `Pipe`, limite, kill).
  7. `feat(worker)` TOP-06.c: agendador, lock consultivo por schema e pin do APScheduler (DEC-027).
  8. `chore(worker)` TOP-06.d: `tools/aquagraph_dev.ps1`.
  9. `feat(worker)` TOP-15: logs JSON por processo, heartbeats e `estado_operacional()`.
  10. `feat(replay)` TOP-07: `replay_ctl.py`.
  11. `test(replay)` TVAL-01: E2E.
  12. `feat(ui)` TUI-02: casca, tema e faixa mínima (fatia vertical "reprodução visível").
  13. `feat(ui)` TUI-08: ferramenta de capturas (pilha local real, schema `aquagraph_capturas`).
  14. Fechamento do M2, com revisão independente.
- **Critérios de saída:**
  - CA-019 no backend: liberação em ordem, sem duplicar, só pelo worker.
  - CA-037, CA-039 e CA-041 (replay e fila).
  - CA-051: estado `concluida` sinalizado.
  - CA-052: novo início exige novo ID.
  - RNF-009, RNF-010 e RNF-014: `test_pg_replay_views`.
  - Fatia de UI: `test_ui_shell` verde; a faixa mostra estado, amostra e instante do cursor e F5 não o altera; uma captura da faixa avançando em `implement/reports/evidencias/M2/ui/`.
- **Demonstração:**
  - Terminais 1 e 2: `PY -B -m src.tasks.worker` e `PY -B -m src.tasks.scheduler` (ou `tools\aquagraph_dev.ps1 -Componente todos`).
  - Terminal 3: `PY -B tools/replay_ctl.py iniciar --cenario net3-reference-v1` e `status` a cada minuto (cursor +1 por minuto).
  - Parar o worker por 3 minutos e religar: o cursor alcança o devido de forma contígua, com `count(releases) = cursor + 1`.
  - `pausar`, esperar e `retomar`.
  - Mostrar que um segundo agendador sai sem registrar nada e que dois workers não duplicam efeitos.
  - Terminal 4: `PY -B -m streamlit run src/ui/app.py --server.address 127.0.0.1` (ou `tools\aquagraph_dev.ps1 -Componente app`; nos dois, o Web App conecta como `aquagraph_app_login`, sem papel, e para com erro se a sessão do banco for outra — cap. 2 §2.7.1): a faixa avança uma amostra por minuto; F5 seguido de `replay_ctl status`: o cursor não muda.
- **Riscos:** R07, R16, R20.

#### M3 — Contrato v2 e dados demonstrativos coerentes

- **Objetivo:** contrato v2 aprovado provisoriamente (DEC-032) e aplicado nas seções que F01 e os mocks exigem; topologia exportada pelo adaptador WNTR (TNET3-11), entrada do gerador; catálogo de fixtures ancorado na Net3; dataset determinístico gerado (DEC-038).
- **Depende de:** M0. Não depende do banco, por isso pode ser antecipado (CT-02).
- **Passos:**
  1. `docs(contrato)` TCV-01.
  2. `feat(contrato)` TCV-02.a: regras transversais, `Proveniencia`, `IntervaloTempo`, Setor, `ids.py`.
  3. `feat(contrato)` TCV-02.b: No, Trecho, `Bomba`, `Valvula` (desvio declarado do C-08).
  4. `feat(contrato)` TCV-03.
  5. `feat(contrato)` TCV-04.a: Sensor, Leitura, EventoOperacional.
  6. `feat(contrato)` TCV-04.b: integração (§4/§5.1).
  7. `feat(contrato)` TCV-05.
  8. `feat(contrato)` TCV-06.
  9. `test(contrato)` TCV-07.
  10. `feat(simulacao)` TNET3-11: `topologia-v1` exportada pelo adaptador WNTR.
  11. `docs(mocks)` TMOCK-01.
  12. `feat(mocks)` TMOCK-02 (lê só `topologia-v1`, `reference-v1` e o catálogo).
  13. `test(mocks)` TMOCK-03.
  14. `data(mocks)` TMOCK-04.
  15. Fechamento do M3, com revisão independente.
- **Critérios de saída:**
  - `test_contrato_modelos`, `test_contrato_exemplos`, `test_domain_invariants`, `test_net3_topology` e `test_gerador_mocks` verdes.
  - CA-022 verificado.
  - A §6 "Histórico de versões" do `contracts/README.md` lista cada mudança com o status provisório e o passo; cada seção traz o seu status de versão.
- **Demonstração:**
  - `PY -B tools/gerar_mocks.py --verificar`: regera num diretório temporário com a semente da DEC-038 e compara os hashes com `mocks/manifest.json` (saída 0).
  - Conferir: bytes idênticos.
  - Abrir `mocks/manifest.json`: gerador, versão, semente, data de referência e hashes.
- **Riscos:** R05, R08, R10.

#### M4 — F01: modelo digital integrado e persistido

- **Objetivo:** Net3 (topologia) e mocks (atributos ausentes, sensores, histórico) integrados num modelo único, com IDs canônicos, proveniência, conflitos e registros sem vínculo; ingestão como tarefa persistente.
- **Depende de:** M1, M2 e M3.
- **Passos:**
  1. `feat(f01)` T01-08: normalização.
  2. `feat(f01)` T01-05.
  3. `feat(f01)` T01-02.
  4. `feat(f01)` T01-03.
  5. `feat(f01)` T01-04.
  6. `feat(f01)` T01-06.
  7. `feat(f01)` T01-07.
  8. `feat(persistencia)` TOP-08.a: `network_elements`.
  9. `feat(persistencia)` TOP-08.b: entidades (RLS por tipo), `conversao.py` e views.
  10. `feat(persistencia)` TOP-08.c: integração e mapeamentos.
  11. `feat(replay)` TNET3-12: ingestão de leituras e eventos derivados.
  12. `feat(f01)` T01-12.
  13. `test(f01)` T01-10.
  14. Fechamento do M4.
- **Critérios de saída:**
  - CA-005: registro sem vínculo preservado, contabilizado e não associado à força, com destino conforme DEC-039.
  - CA-040: reimportação com as mesmas contagens.
  - CA-022 no dado integrado: atributos sintéticos nunca rotulados como observados.
  - `test_repositorios_memoria` e `test_pg_repositorios` verdes (mesmo mixin).
  - Leituras e eventos derivados do replay gerados na ingestão (TNET3-12), sem nada além do cursor.
- **Demonstração:**
  - `PY -B tools/importar_mocks.py --enfileirar` com o worker ativo.
  - `PY -B tools/importar_mocks.py --relatorio <lote> --exportar %TEMP%\lote.json`: contagens por entidade e fonte, conflitos e sem vínculo.
  - Segunda execução: "0 registros novos".
- **Riscos:** R05, R09.

#### M5 — Casca da UI e Tela 1 v1 (F02 + reprodução)

- **Objetivo:** Tela 1 completa com sistema visual limpo: esquema Net3 (DEC-029) acima da dobra, indicadores, alertas e a faixa de reprodução completa, sem nenhum dado além do cursor. A casca e a faixa mínima já vêm do M2.
- **Depende de:** M2 e M4.
- **Passos:**
  1. `docs(produto)` T00-08: README, roadmap (com a inversão F09/F10 declarada), implantação, validação §4, produto, arquitetura, RNF-004.
  2. `test(ui)` TUI-01: spike do mapa reexecutado no repositório (teste + log + capturas versionados); só então a nota "aprovado" na DEC-029.
  3. `docs(f02)` T02-08.
  4. `feat(ui)` TUI-03.
  5. `feat(f02)` T02-01.
  6. `feat(f02)` T02-02.
  7. `feat(f02)` T02-03.
  8. `feat(ui)` TUI-04.
  9. `feat(f02)` T02-04.
  10. `feat(f02)` T02-05.
  11. `feat(f02)` T02-06.
  12. `test(f02)` T02-07.
  13. `test(ui)` TVAL-02.
  14. Fechamento do M5.
- **Critérios de saída:**
  - CA-001: contexto único sincronizado.
  - CA-004: sensor sem comunicação no resumo, com o tempo desde o último contato calculado pelo serviço em tempo simulado.
  - CA-019 completo: refresh inerte e nada além do cursor.
  - CA-042 parcial: estado explícito de falha de dados e de processamento indisponível (worker parado por mais de 10 s), mesmo com o cursor parado.
  - Textos conforme DEC-051.
  - Layout: topo do mapa ≤ 380 px em 1366×768 e 1536×864 (capturas com medida).
- **Demonstração:**
  - Com worker e agendador ativos: `PY -B -m streamlit run src/ui/app.py --server.address 127.0.0.1 --server.port 8501`; capturas com `PY -B tools/capturar_telas.py --preparar` (schema `aquagraph_capturas`, reprodução pausada nos cursores-alvo).
  - Faixa "Modo demonstração — telemetria simulada" avançando uma amostra por minuto.
  - F5 seguido de `replay_ctl status`: o cursor não muda.
  - Camada de pressão com o nó de pressão negativa sinalizado, valor preservado (DEC-034).
- **Riscos:** R04, R17.

#### M6 — F03: inspeção de trecho, leituras e aba Integração

- **Objetivo:** painel de detalhes do trecho com cadastro, hidráulica da amostra liberada e linha do tempo até o cursor; aba Integração mostrando o relatório de importação.
- **Depende de:** M5.
- **Passos:**
  1. `docs(f03)` T03-07.
  2. `feat(f03)` T03-01.
  3. `feat(f03)` T03-02.
  4. `feat(f03)` T03-03.
  5. `feat(f03)` T03-04.
  6. `test(f03)` T03-05.
  7. `test(f03)` T03-06.
  8. `feat(ui)` TUI-05.
  9. Fechamento do M6.
- **Critérios de saída:**
  - CA-002: nulos com o texto canônico e qualidade "parcial".
  - CA-003: "desatualizada" em tempo simulado (DEC-036), preservando valor, timestamp e origem.
  - CA-005 completo (painel de pendências).
  - RNF-003: quádrupla visível.
- **Demonstração:** clicar no trecho da fixture de cadastro incompleto; ver a leitura desatualizada do sensor da fixture; a linha do tempo termina no cursor; a aba Integração mostra o registro sem vínculo.

#### M7 — F07: priorização preventiva na Tela 1

- **Objetivo:** fila de priorização preventiva explicável na Tela 1. A incerteza cadastral nunca reduz a prioridade e toda saída é rotulada como sintética e não validada.
- **Depende de:** M6 (painel de detalhe), M4 (histórico integrado) e M2 (fila de tarefas).
- **Passos:**
  1. `feat(contrato)` TCV-08.
  2. `feat(f07)` T07-09: revisão da spec e base temporal sintética, com o pin `scikit-learn==1.9.1` da DEC-027 **só se** a PND-011 já registra a dependência como decidida provisoriamente (T00-04); sem esse registro, ou com rejeição, vale a CT-03 (sobrevivência via `scipy.stats`).
  3. `feat(f07)` T07-01.
  4. `feat(f07)` T07-02.
  5. `feat(f07)` T07-03.
  6. `feat(f07)` T07-10.
  7. `test(f07)` T07-07.
  8. `test(f07)` T07-08.
  9. `feat(f07)` T07-04.
  10. `feat(f07)` T07-05.
  11. `feat(f07)` T07-06.
  12. Fechamento do M7.
- **Critérios de saída:**
  - CA-009: o trecho incompleto não cai para a faixa mínima e o selo segue DEC-051.
  - Split temporal sem vazamento.
  - CA-049: `modelo_id`, `dataset_id` e versões registrados.
  - Toda saída rotulada "sintética/não validada" (DEC-047).
- **Demonstração:** tabela de priorização com "Pontuação (não calibrada)", camada no mapa, painel de fatores presentes e ausentes.
- **Riscos:** R06, R19.

#### M8 — Motor de simulação Net3/WNTR (backend da Etapa B)

- **Objetivo:** um único motor WNTR que aplica as alterações suportadas, executa a EPS como tarefa persistente e registra cada experimento, sem tocar a referência nem o replay.
- **Depende de:** M2 (fila e worker), M3 (contrato de cenário) e M4 (migração 0003, base da T05-09). Não depende da UI. Num bloqueio do banco, só as tarefas sem banco podem ser antecipadas: T05-01, T05-02 (.a–.d), TNET3-02 e TMOCK-05 (CT-02).
- **Passos:**
  1. `docs(f05)` T05-08.
  2. `feat(simulacao)` T05-01.
  3. `refactor(simulacao)` T05-02.a: `extracao.py` e `preparation.py` refatorado, com regressão byte a byte.
  4. `feat(simulacao)` T05-02.b: alterações de nó (demanda, demanda adicional, emissor).
  5. `feat(simulacao)` T05-02.c: bomba (estado, velocidade) e fechamento de tubulação, com remoção de controles.
  6. `feat(simulacao)` T05-02.d: vazamento em tubulação, com a regra de extração da tubulação dividida (DEC-031).
  7. `test(simulacao)` TNET3-02: manifesto do experimento.
  8. `test(mocks)` TMOCK-05: verificação física das fixtures CA-007/CA-008.
  9. `feat(f05)` T05-09.
  10. `feat(f05)` T05-10.
  11. Fechamento do M8, com revisão independente.
- **Critérios de saída:**
  - CA-017: origem, hash, alterações, semente, versão do motor e falhas registrados; sem o arquivo, a execução é bloqueada.
  - CA-020 no backend: referência e replay intactos.
  - CA-043: tempo limite, status e nova tentativa.
  - CA-049.
  - Fixtures CA-007/CA-008 confirmadas pelo adaptador (TMOCK-05).
- **Demonstração:**
  - Com worker e agendador ativos, primeiro `PY -B tools/replay_ctl.py iniciar --cenario net3-reference-v1` e esperar o cursor ≥ 0 (com o cursor em −1 não há horizonte, DEC-043); depois `PY -B tools/tarefa.py enfileirar simulacao --cenario C-ALT-01` (vazamento de 10 L/s no `T-151`; ΔQ(T-151) ≈ 10 L/s).
  - Manifesto do experimento e resultado com proveniência `simulado` (selo `Simulado — Net3/WNTR`).
  - `replay_ctl status` e o hash da referência inalterados.
- **Nota:** um experimento exploratório da fase de planejamento, feito fora do repositório e que não é entregável, indica que a WNTR 1.5.0 aplica essas alterações e roda a EPS da Net3 em cerca de 0,15 s por execução nesta máquina, e que `deepcopy` isola o modelo original. Esse resultado precisa ser confirmado nos testes do T05-02.

#### M9 — F04: investigação de ocorrência

- **Objetivo:** investigação com evidências, hipóteses concorrentes e trechos candidatos, com a indistinguibilidade calculada a partir dos cenários executados pelo motor.
- **Depende de:** M6 (Tela 1 com painéis) e M8 (motor).
- **Passos:**
  1. `docs(f04)` T04-07.
  2. `feat(f04)` T04-01.
  3. `test(f04)` T04-05: definição versionada da ocorrência e dos cenários das hipóteses (o resultado do motor fica no banco, não no Git).
  4. `feat(f04)` T04-08: indistinguibilidade + tarefa `avaliacao_hipoteses`.
  5. `feat(f04)` T04-02.
  6. `feat(f04)` T04-03.
  7. `test(f04)` T04-06.
  8. Fechamento do M9.
- **Critérios de saída:**
  - CA-007: indistinguibilidade calculada nos sensores existentes, com limiar versionado (DEC-044).
  - Nenhuma hipótese apresentada como "mais provável".
  - Linguagem de investigação, verificada por teste dos textos.
- **Demonstração:** com o replay iniciado (`replay_ctl iniciar`, cursor ≥ 0), executar `C-ALT-01` e `C-ALT-02` (`tarefa.py enfileirar simulacao`); a `avaliacao_hipoteses` roda sozinha ao fim de cada execução. Abrir a ocorrência da fixture; ver evidências a favor, contra e ausentes, o aviso "indistinguíveis com a instrumentação atual" e os candidatos em `Lista não ordenada`, destacados no mapa. Só são exibidas ações já funcionais.

#### M10 — F05: Tela 2 (cenários) e "Investigar no simulador"

- **Objetivo:** Tela 2, Modo 1, com cenários isolados (clonagem imutável, execução assíncrona, comparação ΔP/ΔQ, parecer) e a ponte da Tela 1 para a Tela 2.
- **Depende de:** M9.
- **Passos:**
  1. `feat(f05)` T05-03.
  2. `feat(f05)` T05-04.
  3. `feat(f05)` T05-05.
  4. `feat(f05)` T05-06.
  5. `test(f05)` T05-07.
  6. `feat(f05)` T05-11.
  7. `feat(ui)` TUI-06.
  8. `feat(f04)` T04-04.
  9. `test(f05)` TVAL-03.
  10. Fechamento do M10, com revisão independente.
- **Critérios de saída:**
  - CA-006: texto e ações conforme DEC-051 e DEC-045, sem zeros.
  - CA-020 completo.
  - CA-052.
  - Distinção calculado × ilustrativo em toda a tela (Etapa B).
  - Horizonte conforme DEC-043.
- **Demonstração:**
  - Na ocorrência, "Investigar no simulador" abre a Tela 2 com o contexto.
  - Criar a alternativa: aparece o estado pendente com as duas ações; executar: status assíncrono; mapa de ΔP e curvas Ref × Alt; salvar o parecer.
  - Voltar à Tela 1: nada mudou.

#### M11 — F06: planejamento de sensores (Tela 2, Modo 2)

- **Objetivo:** posicionamento de sensor virtual com ganho de discriminação ou "sem ganho" justificado, sem alterar a física da rede.
- **Depende de:** M10.
- **Passos:**
  1. `feat(contrato)` TCV-09.
  2. `docs(f06)` T06-09.
  3. `feat(f06)` T06-01.
  4. `feat(f06)` T06-02.
  5. `test(f06)` T06-06.
  6. `test(f06)` T06-05.
  7. `feat(f06)` T06-03.
  8. `feat(f06)` T06-04.
  9. `feat(f06)` T06-07 (incluída pela DEC-046; adiável só com registro).
  10. `test(f06)` T06-08 (idem).
  11. Fechamento do M11.
- **Critérios de saída:**
  - CA-008: o nó insensível é escolhido por simulação, não por VRP (C-09).
  - CA-016 (incluído pela DEC-046); se T06-07/08 forem adiadas por estouro do marco, o adiamento fica registrado e o CA-016 aparece como "adiado com registro", nunca como "condicional".
  - Invariância física do sensor virtual.
- **Demonstração:** selecionar os dois cenários de hipótese; clicar no nó insensível mostra "sem ganho", com justificativa e limitações; clicar num nó discriminante mostra o ganho.

#### M12 — F08: registro de campo e ciclo "Aprende"

- **Objetivo:** fechar o ciclo Detecta → Aprende com laudos e intervenções versionados (append-only) e transições de estado auditáveis.
- **Depende de:** M9 (ocorrências) e M6 (histórico do trecho).
- **Passos:**
  1. `docs(f08)` T08-08.
  2. `feat(f08)` T08-01 (laudos, intervenções e transições como versões append-only em `entity_versions`; migração nova só se a F08 exigir tabela própria).
  3. `feat(f08)` T08-02.
  4. `feat(f08)` T08-03.
  5. `feat(f08)` T08-05.
  6. `test(f08)` T08-06.
  7. `feat(f08)` T08-04.
  8. `test(f08)` T08-07.
  9. `test(ui)` TVAL-04.
  10. Fechamento do M12, com revisão independente.
- **Critérios de saída:**
  - CA-010.
  - Matriz completa de transições (DEC-048).
  - Laudos append-only, sem sobrescrita.
  - E2E Detecta → Aprende verde.
  - Nenhum retreino automático.
- **Demonstração:** registrar um laudo acústico inconclusivo: a ocorrência continua em investigação e aparece a sugestão de método alternativo. Registrar um laudo confirmado com reparo: a intervenção aparece no histórico do trecho e as versões anteriores continuam visíveis.

#### M13 — F10: detecção e localização experimental

- **Objetivo:** detector e localizador experimentais que rodam sobre janelas liberadas, separados da F07 e sem alegar calibração (DEC-049).
- **Depende de:** M8 (eventos simulados) e M9 (integração com a investigação).
- **Passos:**
  1. `docs(f10)` T10-01.
  2. `feat(contrato)` TCV-10.
  3. `feat(f10)` T10-08.
  4. `feat(f10)` T10-02.
  5. `feat(f10)` T10-04.
  6. `feat(f10)` T10-09.
  7. `feat(f10)` T10-03 (condicional).
  8. `test(f10)` T10-05.
  9. `test(f10)` T10-06.
  10. `feat(f10)` T10-07.
  11. Fechamento do M13.
- **Critérios de saída:**
  - CA-014: split por evento e métricas registradas com a versão dos dados. A comparação com RF só vale se T10-03 for executada; caso contrário, fica registrada como "não executada".
  - CA-015.
  - CA-042: falha de dados distinta de "sem anomalia".
  - RNF-006.
  - Nenhum acesso a amostra futura.
- **Demonstração:** o detector roda por janela liberada no replay ativo e, como a `reference-v1` não tem vazamento, mostra "sem detecção experimental" (resíduo nulo por construção; sanidade, não evidência). No painel `Avaliação experimental — eventos sintéticos de teste`, escolher um evento de teste: alarme por janela e candidatos com "score não calibrado" e o selo `Experimental — eventos sintéticos`, ao lado das hipóteses, sem substituí-las. A taxa de falsos alarmes vem dos eventos de controle da divisão de teste (relatório da T10-05).

#### M14 — Verificação integrada e candidato a versão local

- **Objetivo:** verificar o conjunto, operar localmente de ponta a ponta (incluindo uma reprodução real completa) e entregar o roteiro de demonstração. Nada aqui é validação operacional: todo CA verificado com a Net3 simulada ou com mocks é relatado como "Verificado em demonstração (Net3 simulada + dados sintéticos) — não é validação operacional" (DEC-023; AGENTS.md §2.10).
- **Depende de:** M7, M11, M12 e M13.
- **Passos:**
  1. `test(ui)` TVAL-05.
  2. `test(operacao)` TOP-02.
  3. `test(operacao)` TVAL-06, com execução real de 168 min registrada.
  4. `docs(operacao)` TOP-14.
  5. `style(ui)` TUI-07.
  6. `docs(demo)` TVAL-07.
  7. `docs(estado)` T00-15.
  8. Fechamento do M14, com relatório de aceite completo.
- **Critérios de saída:** todo CA do escopo local verificado com evidência e com o status da DEC-023 ("Verificado em demonstração…" quando a evidência é Net3 ou mock), ou registrado com motivo explícito de não verificação (5.7.3).
- **Demonstração:** executar `docs/demo/roteiro-demonstracao.md` do zero:
  1. instalação a partir de `implement/requirements-lock.txt`;
  2. banco ativo;
  3. worker ativo;
  4. Tela 1;
  5. ocorrência;
  6. Tela 2;
  7. sensores;
  8. priorização;
  9. laudo.

#### M15 — Artefatos de implantação (preparados, não executados)

- **Objetivo:** deixar tudo pronto para uma decisão futura de implantação (DEC-053) sem executar nenhum deploy.
- **Depende de:** M14.
- **Passos:**
  1. `build(deploy)` TOP-09.
  2. `build(deploy)` TOP-10.
  3. `build(deploy)` TOP-11.
  4. `feat(deploy)` TOP-12, com ensaio local de restauração.
  5. `docs(deploy)` TOP-13.
  6. Fechamento do M15, com `/security-review`.
- **Critérios de saída:**
  - `test_deploy_artifacts.py` verde: serviços esperados, PostgreSQL sem porta publicada, nenhum segredo, variáveis documentadas em `.env.example`.
  - CA-050 parcial (local).
  - CA-047…CA-054 registrados como "planejado — não executado", com dependência de PND-012/013/014.
- **Demonstração:** leitura guiada do runbook e do checklist; ensaio local de restauração.

#### M16 — F09: assistente (opcional) e sincronização final

- **Objetivo:** assistente contextual opcional, que nunca é dependência do núcleo, e sincronização documental final.
- **Depende de:** M14 (núcleo estável) e, para o LLM real, confirmação do usuário.
- **Portão (sem commit):** pedir ao usuário a confirmação para instalar Ollama e Nemotron 3 Nano 4B (cerca de 2,8–2,9 GB), conforme DEC-050. Sem confirmação, o marco segue só com o cliente falso e TVAL-08 fica "não executado".
- **Passos:**
  1. `docs(f09)` T09-09.
  2. `feat(f09)` T09-01.
  3. `feat(f09)` T09-08.
  4. `feat(f09)` T09-02.
  5. `feat(f09)` T09-03.
  6. `feat(f09)` T09-04.
  7. `feat(f09)` T09-05.
  8. `test(f09)` T09-06.
  9. `test(f09)` T09-07.
  10. `test(f09)` TVAL-08 (condicional).
  11. `docs(estado)` T00-16.
  12. Fechamento do M16, com reexecução da TOP-02.
- **Critérios de saída:**
  - CA-011, CA-012, CA-013, CA-018.
  - CA-045 e CA-046.
  - CA-047, só a parte de configuração: timeout, concorrência e autenticação.
  - CA-038 reexecutado com o assistente implementado e desligado.
- **Demonstração:** com o Ollama desligado, o painel mostra a mensagem canônica de indisponibilidade e o restante funciona. Se houver Ollama autorizado, uma pergunta factual com citações e uma pergunta de pressão recusada, com oferta de rascunho na Tela 2.

---

### 5.7 Matriz de rastreabilidade final

#### 5.7.1 Renumeração aplicada (DEC-023, resolução recomendada em C-01/C-02)

| ID atual | Significado | ID adotado |
|---|---|---|
| CA-019…CA-022 (`docs/validacao.md` §2) | Reprodução determinística; isolamento da Tela 2; preparação Net3; coerência do mock | **Mantidos** |
| CA-019…CA-036 (`docs/validacao.md` §5, operacionais) | Tarefa persistente … registro da VPS | **CA-037…CA-054** (CA-0xx → CA-0xx+18) |
| RF-012 (§1, 2026-11-01) | Reproduzir estados hidráulicos no tempo simulado | **RF-016** |
| RF-013 (§1, 2026-11-01) | Cenários isolados na Tela 2 | **RF-017** |
| RF-012 e RF-013 (§3, 2026-10-30) | Experimentos Net3; ferramentas do assistente | **Mantidos** |

Os CAs operacionais renumerados ficam assim:

| Novo ID | Critério |
|---|---|
| CA-037 | Tarefa atômica |
| CA-038 | Notebook desligado |
| CA-039 | Rotinas sem navegador |
| CA-040 | Reimportação |
| CA-041 | Reinício e reconciliação |
| CA-042 | Falha de dados ≠ ausência de anomalia |
| CA-043 | Simulação demorada |
| CA-044 | Formulário sem SLM |
| CA-045 | Notebook não cancela tarefa aceita |
| CA-046 | Assistente indisponível informado |
| CA-047 | Endpoint Ollama privado |
| CA-048 | PostgreSQL não exposto |
| CA-049 | Resultados registram versões |
| CA-050 | Backup restaurado |
| CA-051 | Fonte simulada sinaliza esgotamento |
| CA-052 | Repetição não é observação nova |
| CA-053 | Consumo medido |
| CA-054 | VPS registrada antes da liberação |

#### 5.7.2 RF/RNF → feature → CA → tarefa → teste

Todos os testes ficam em `implement/tests/`. Tarefas de implementação e de verificação aparecem separadas por "→".

| Requisito | Feature/trilha | CA | Tarefas (implementação → verificação) | Teste(s) previsto(s) | Marco |
|---|---|---|---|---|---|
| RF-001 | F01 | CA-005 | T01-02…T01-08, T01-12, TUI-05 → T01-10 | `test_integration.py`, `test_integration_service.py`, `test_ui_integracao.py` | M4, M6 |
| RF-001 | F01 / TMOCK | CA-022 | TMOCK-01, TMOCK-02, TMOCK-04, T01-06 → TMOCK-03 | `test_gerador_mocks.py`, `test_integration.py` | M3, M4 |
| RF-001, RF-014 | F01 / TNET3 | CA-040 | T01-12, TNET3-08 → T01-10 | `test_ingestion_task.py`, `test_replay_preparacao.py` | M1, M4 |
| RF-002 | F02 | CA-001 | T02-01, T02-02, T02-04…T02-06 → T02-07 | `test_sector_switch.py`, `test_network_query.py` | M5 |
| RF-002 | F02 | CA-004 | TNET3-12, T02-03, T02-04 → T02-03 | `test_alert_service.py`, `test_simulated_telemetry.py` | M4, M5 |
| RF-002, RF-009 | F02 / F10 | CA-042 | T02-03, TUI-03, TOP-15, T10-09 → T10-09 | `test_alert_service.py`, `test_observabilidade.py`, `test_detection_task.py`, `test_ui_tela1.py` | M2, M5, M13 |
| RF-003 | F03 | CA-002 | T03-01, T03-03 → T03-05 | `test_pipe_incomplete.py` | M6 |
| RF-003 | F03 | CA-003 | TNET3-12, T03-02, T03-04 → T03-06 | `test_reading_stale.py`, `test_hydraulic_data.py`, `test_simulated_telemetry.py` | M4, M6 |
| RF-004 | F04 | CA-007 | T04-01, T04-05, T04-08, T04-02, T04-03 → T04-06, TMOCK-05 | `test_indistinguishable.py`, `test_occurrence_detail.py`, `test_fixtures_wntr.py` | M8, M9 |
| RF-005 | F05 | CA-006 | T05-03…T05-06, T05-11, T04-04 → T05-07 | `test_scenario_pending.py`, `test_simulation_service.py`, `test_scenario_diff.py`, `test_parecer.py`, `test_ui_navigation.py` | M10 |
| RF-006 | F06 | CA-008 | T06-01…T06-04 → T06-05, T06-06, TMOCK-05 | `test_sensor_no_gain.py`, `test_virtual_sensor_invariance.py`, `test_fixtures_wntr.py` | M8, M11 |
| RF-007 | F07 | CA-009 | T07-01…T07-06, T07-09, T07-10 → T07-07, T07-08 | `test_priority_incomplete.py`, `test_priority_explain.py`, `test_priority_task.py` | M7 |
| RF-008 | F08 | CA-010 | T08-01…T08-05 → T08-06, T08-07, TVAL-04 | `test_inspection_inconclusive.py`, `test_field_result_service.py`, `test_full_cycle.py`, `test_ui_ciclo.py` | M12 |
| RF-009 | F10 | CA-014 | T10-01, T10-02, T10-03 (condicional), T10-08, T10-09 → T10-05 | `test_detection_split.py`, `test_leak_events.py` | M13 |
| RF-010 | F10 | CA-015 | T10-04, T10-07 → T10-06 | `test_localization_uncertainty.py`, `test_ui_tela1.py` | M13 |
| RF-011 | F06 | CA-016 | T06-07 → T06-08 (incluídos pela DEC-046; adiáveis só com registro) | `test_active_sensing.py` | M11 |
| RF-012 | TNET3 / F05 | CA-017 | TNET3-01, T05-02, T05-10 → TNET3-02 | `test_net3_experiment_manifest.py`, `test_simulation_task.py` | M8 |
| RF-012 | TNET3 | CA-021 | TNET3-01, TNET3-03, TNET3-08 → TNET3-08 | `test_hydraulic_preparation.py` (existente), `test_replay_preparacao.py` | M1 |
| RF-013 | F09 | CA-018 | T09-01, T09-08 → T09-07 | `test_assistant_tools.py` | M16 |
| RF-014 | TOP | CA-037 | TOP-01 → TOP-01 | `test_task_queue.py` | M2 |
| RF-014 | TOP | CA-039 | TOP-06 → TOP-06 | `test_scheduler.py`, `test_worker.py` | M2 |
| RF-014 | TOP / TNET3 | CA-041 | TOP-01, TOP-06, TNET3-09 → TVAL-01, TVAL-06 | `test_e2e_replay_pg.py`, `test_task_queue.py`, `test_operacao_local.py` | M2, M14 |
| RF-015 | TOP | CA-038 | TOP-02 (reexecução no M16) | `test_nucleo_sem_assistente.py` | M14, M16 |
| RF-015 | TOP / F05 | CA-044 | T05-05, TOP-02 | `test_nucleo_sem_assistente.py` | M14 |
| RF-015 | F09 | CA-045 | T09-08 → TOP-02 | `test_nucleo_sem_assistente.py` | M16 |
| RF-015 | F09 | CA-046 | T09-04, T09-05 → T09-06 | `test_assistant_integration.py` | M16 |
| RF-016 | TNET3 | CA-019 | TNET3-04, TNET3-07…TNET3-10, TOP-06, TOP-07, TUI-04 → TVAL-01, TVAL-02 | `test_replay_clock.py` (existente), `test_replay_service.py`, `test_pg_replay_views.py`, `test_e2e_replay_pg.py`, `test_ui_replay_bar.py`, `test_ui_tela1.py` | M2, M5 |
| RF-016 | TNET3 | CA-051 | TNET3-10, TUI-04 | `test_ui_replay_bar.py`, `test_e2e_replay_pg.py` | M2, M5 |
| RF-016, RF-017 | TNET3 / F05 | CA-052 | TNET3-09, T05-09 → TVAL-03 | `test_replay_service.py`, `test_simulation_isolation.py` | M2, M10 |
| RF-017 | F05 | CA-020 | T05-03, T05-09, T05-10 → TVAL-03 | `test_simulation_isolation.py`, `test_scenario_store.py` | M8, M10 |
| RF-017 | F05 | CA-043 | T05-10 | `test_simulation_task.py` | M8 |
| RF-012, RF-007, RF-009 | F05 / F07 / F10 | CA-049 | T05-02, T07-02, T10-02 | `test_net3_experiment_manifest.py`, `test_priority_explain.py`, `test_detection_split.py` | M7, M8, M13 |
| RNF-001 | Fundação | — | T00-11 | `test_verificar_ambiente.py` | M0 |
| RNF-002 | Todas | — | T00-12, T09-01 | `test_arquitetura.py` (regra 6), `test_assistant_tools.py` (comandos proibidos) | M0, M16 |
| RNF-003 | F01–F09 | CA-003, CA-012, CA-013, CA-022 | TUI-03, T03-02, T03-04, T09-02, T09-03 | `test_ui_components.py`, `test_reading_stale.py`, `test_assistant_integration.py` | M5, M6, M16 |
| RNF-004 | Arquitetura / F09 | CA-011 | T00-12, T09-04 | `test_arquitetura.py` (regra 5), `test_assistant_integration.py` | M0, M16 |
| RNF-005 | Todas | Todos | T00-14, TUI-08, TVAL-07 | `test_matriz_ca.py` + `reports/aceite/Mx.md` + capturas (`capturas.json`) | M0…M16 |
| RNF-006 | F07 / F10 | CA-014, CA-015 | T07-08, T10-05, T10-06 | `test_priority_explain.py`, `test_detection_split.py`, `test_localization_uncertainty.py` | M7, M13 |
| RNF-007 | TNET3 / F05 | CA-017, CA-021 | T00-17, TNET3-02, T05-02 | `test_config.py`, `test_net3_experiment_manifest.py`, `test_hydraulic_preparation.py` | M0, M1, M8 |
| RNF-008 | TOP / F05 / F07 / F09 | CA-018, CA-020, CA-043 | TOP-01, T05-10, T07-10, T09-08 | `test_task_queue.py`, `test_simulation_task.py`, `test_priority_task.py`, `test_assistant_tools.py` | M2, M7, M8, M16 |
| RNF-009 | TOP | CA-037, CA-041 | TOP-01, TOP-03…TOP-05, TOP-08, T00-18 | `test_task_queue.py`, `test_pg_migracoes.py`, `test_repositorios_memoria.py`, `test_pg_repositorios.py` | M1, M2, M4 |
| RNF-010 | TOP | CA-037, CA-040, CA-041 | TOP-01, T01-12, TNET3-08 | `test_task_queue.py`, `test_ingestion_task.py`, `test_replay_preparacao.py` | M1, M2, M4 |
| RNF-011 | Implantação | CA-047, CA-048 | TOP-03 (local), TOP-10, TOP-11, T09-08 | `test_deploy_artifacts.py`, `test_assistant_tools.py` (configuração do cliente) + evidência local de escuta | M1, M15, M16 |
| RNF-012 | Implantação | CA-054 | TOP-13 | Checklist documental (não executável localmente) | M15 |
| RNF-013 | TNET3 / TMOCK | CA-019, CA-021, CA-022 | TNET3-08, TMOCK-02 | `test_replay_preparacao.py`, `test_gerador_mocks.py` | M1, M3 |
| RNF-014 | TNET3 / F02 / F10 | CA-019 | TNET3-10, TVAL-02, T10-02 | `test_pg_replay_views.py`, `test_ui_tela1.py`, `test_detection_split.py` | M2, M5, M13 |
| (sem RF) | Implantação | CA-050 | TOP-12 | Ensaio local de restauração + `test_deploy_artifacts.py` | M15 |
| (sem RF) | Operação | CA-053 | TOP-14 | `reports/recursos-local.md` | M14 |

**Regra de rastreio executável:** todo teste que verifica um CA é anotado com o decorador `@rastreia("CA-007", "T04-06")` de `tests/apoio.py` (cap. 2 §2.8.3); alvos aceitos: `CA-`, `RNF-` e `AGENTS-3.x`. O `matriz_ca.py` (T00-14) monta a matriz real a partir dessas anotações e lista:
- CA sem teste (informativo, salvo se for CA de saída do marco);
- alvo de `@rastreia` inválido;
- testes pulados.

Com `--marco Mx`, sai com 1 **só** quando um CA de saída do Mx (`implement/config/marcos.toml`) não tem teste aprovado ou tem teste pulado, ou quando há alvo inválido; os demais CAs aparecem como "sem teste" sem afetar a saída.

A tabela acima é a matriz **prevista**. O relatório de aceite de cada marco é a matriz **verificada**.

#### 5.7.3 Fora da execução local, ou executado só em parte

| Item | Situação | Motivo |
|---|---|---|
| CA-047 (caminho privado Tailscale), CA-048 (VPS), CA-050 (destino externo), CA-053 (capacidade da VPS), CA-054 | Parciais ou só documentados | Deploy não autorizado; PND-012/013/014 abertas (DEC-053) |
| RNF-012 (≥ 1 mês de disponibilidade) | Não executável | Depende da VPS |
| CA-014 (comparação RF × baseline) | Condicional | T10-03 depende de dataset elegível e da dependência aprovada |
| CA-016 | No escopo (DEC-046); adiável só com registro se o M11 estourar | DEC-046 |
| CA-011, CA-012, CA-013, CA-018 com LLM real | Condicionais | Instalação do Ollama exige nova confirmação (DEC-050); com cliente falso, os testes rodam sempre |
| Etapa C (PND-004, PND-007) | Fora do escopo | Exige dados autorizados de concessionária |

---

### 5.8 Registro de riscos

| ID | Risco | Prob. | Impacto | Mitigação | Sinal de alerta | Contingência |
|---|---|---|---|---|---|---|
| R01 | O PO não ratifica ou altera decisões provisórias já implementadas | Média | Alto | Registro no M0 e pedido de ratificação em lote. Cada decisão implementada num ponto isolado: textos em `textos.py`, limiares em `versao_regras`, contrato com changelog. Mapa de reversão no `PROJECT_STATE.md` | DEC marcada "Rejeitada" ou "Alterada" | CT-01 |
| R02 | A instância local do PostgreSQL falha (serviço parado, ACL, porta 55432 ocupada, antivírus) | Baixa | Alto | Instância 17.11 já instalada e escutando em 127.0.0.1:55432 (DEC-026, verificada em 2026-11-02); `postgres_dev.ps1 -Action Check` no início de cada sessão | Erro no `setup_postgres_dev.ps1` | CT-02 |
| R03 | Dependência não declarada quebra o ambiente recriado (`six`, `python-dateutil` 4.0.0) | Média | Alto | `six==1.17.0` no `requirements.txt`; smoke `import wntr` no `verificar_ambiente.py`; venv descartável a cada mudança de dependência | `ModuleNotFoundError` | Reinstalar a partir do `requirements.txt`, cujos pins foram verificados pela sonda de ambiente de 2026-11-02 |
| R04 | `OrthographicView` ou a seleção do pydeck falham no Streamlit 1.66.1 | Baixa | Médio | Spike S-UI-01 aprovado no planejamento (cap. 4 §4.5.2) e registrado na TUI-01; view-model independente da biblioteca; pin exato do Streamlit | Spike reprovado | CT-04 |
| R05 | As fixtures não reproduzem CA-007 ou CA-008 na Net3 | Média | Médio | Elementos escolhidos por simulação reprodutível; limiares versionados | ΔP acima do limiar | CT-05 |
| R06 | Saídas de F07 ou F10 lidas como modelo calibrado | Média | Alto | Rótulos obrigatórios testados; nenhuma "%" ou "probabilidade" na UI; item 7 da definição de pronto | Esse texto aparece na UI | Corrigir antes do push (bloqueia o fechamento) |
| R07 | Concorrência no worker duplica liberação ou corrompe o cursor | Baixa | Alto | PK `(replay_id, sample_index)`, `SELECT FOR UPDATE`, `revision`, advisory lock; teste com duas conexões | `count(releases) ≠ cursor + 1` | Parar o worker; iniciar novo replay com novo ID; nunca editar linhas à mão |
| R08 | Hash instável por CRLF (`core.autocrlf=true`) | Alta | Médio | Hash do manifesto = SHA-256 dos bytes LF versionados, calculado com normalização CRLF→LF em memória (DEC-041); `-text` só em artefatos novos, criados com LF; os manifestos já versionados ficam sem o atributo | Importação recusa preparação válida | Conferir a normalização em memória e o hash do blob (`git cat-file -p HEAD:<arquivo>`, só leitura). **Nunca** regravar a cópia de trabalho com `git checkout --` sem autorização explícita do usuário registrada no `PROJECT_STATE.md` (coordenação §11; AGENTS.md §2.5), e mesmo assim só depois de `git diff --ignore-cr-at-eol -- <arquivo>` sair vazio; artefato aprovado nunca é editado |
| R09 | O escopo documental (45 conflitos) atrasa o código | Média | Médio | M0 limitado a decisões, estado, numeração, raiz, dependências e guardas (15 passos); sincronização de produto e arquitetura (T00-08) no M5; revisões de spec só no marco da feature; primeira fatia de UI já no fim do M2 | M0 passa de 15 passos | Levar os ajustes não bloqueantes para o marco da feature |
| R10 | O contrato v2 quebra consumidores | Média | Médio | Aplicação por seção; conformidade e exemplos testados | Suíte vermelha depois de um TCV | `git revert` do commit da seção e divisão em partes menores |
| R11 | O OneDrive interfere no repositório (lock, cópia de conflito) | Média | Médio | venv e banco fora do OneDrive; saídas de execução fora do repositório | "conflict copy" ou erro de lock no git | Pausar a sincronização durante o passo; registrar |
| R12 | Push recusado (permissão em `Helcio-Nogueira/AquaGraph`) ou `origin/main` divergente | Média | Médio | `git fetch` antes de cada push; primeiro push no fim do M0 | `Permission denied` ou divergência | CT-07, CT-08 |
| R13 | Ollama não autorizado ou lento sem GPU (15,8 GB de RAM) | Alta | Baixo | F09 opcional e por último; cliente falso; núcleo independente (regra 5 de 5.4.9) | Sem confirmação | CT-06 |
| R14 | Perda de contexto entre sessões | Média | Médio | `PROJECT_STATE.md` com o próximo passo exato; ID em cada commit; `CLAUDE.md` | Sessão sem saber onde parou | Ler `PROJECT_STATE.md` e `git log --oneline -10` |
| R15 | O volume de passos (no mínimo 189) excede o tempo disponível | Média | Alto | Caminho crítico primeiro; cada marco entrega algo demonstrável já enviado | Atraso acumulado | Fechar o M14 com o que existir; M13, M15 e M16 em ordem de valor |
| R16 | Testes de banco pulados em silêncio | Média | Alto | A partir do M1, a definição de pronto exige zero pulados em testes de banco; o relatório de aceite lista os pulados | Relatório com "skipped" | Bloquear o fechamento do marco |
| R17 | UI lenta ou cintilante com o fragmento de 1 s | Média | Baixo | Fragmento só na faixa; mapa redesenhado só quando o cursor muda; `st.cache_data` na topologia | CPU alta ou zoom perdido | Aumentar o intervalo do fragmento da UI; o tick do worker continua 1 s |
| R18 | Versões de driver, agendador ou scikit-learn incompatíveis | Baixa | Médio | Instalação em venv descartável antes de fixar (DEC-027) | Conflito de resolução | CT-03 |
| R19 | Vazamento temporal no treino da F07 | Média | Alto | Data de corte T fixa no dataset; teste anti-leakage (T07-08) | Métrica irrealista | Invalidar o modelo e corrigir o split |
| R20 | A reprodução de 168 min impede uma demonstração completa | Alta | Baixo | Testes com relógio injetado; demonstração com os minutos iniciais | — | Uma execução real completa no M14 (TVAL-06) |

---

### 5.9 Plano de contingência para bloqueios

**Regra geral** (AGENTS.md §2, regra 13): ao encontrar um bloqueio,
1. registrar o impacto no `PROJECT_STATE.md` §6 com ID, condição de retomada e marco afetado;
2. marcar as tarefas como `Bloqueada`;
3. seguir para o próximo trabalho independente do grafo de 5.5.2.

Contorno silencioso nunca é aceito: mock sem rótulo, teste relaxado ou dado inventado.

| ID | Bloqueio | Ação imediata | Trabalho que continua | Retomada |
|---|---|---|---|---|
| CT-01 | O PO reverte uma decisão provisória | Nova DEC "substitui DEC-0xx"; tarefa de ajuste com o prefixo da área (ex.: TCV-11, T05-12); consultar o mapa de reversão; `git revert` só em commits sem dependentes | O resto do marco atual | Ajuste concluído e suíte verde |
| CT-02 | PostgreSQL indisponível | M1 e M2 marcados `Bloqueada` | Antecipar o M3 inteiro (contrato, `topologia-v1` e mocks, sem banco) e, do M8, só as tarefas sem banco: T05-01, T05-02 (.a–.d), TNET3-02 e TMOCK-05. O resto do M8 (T05-09, T05-10) depende da fila e do worker (M2) e das migrações 0003/0004. M4 com o repositório em memória atrás da mesma interface. A Tela 1 **não** começa sem replay persistente. Uma demonstração com o `ReplayClock` em memória só é aceita com o rótulo "não operacional" e não conta para o CA-019 | `postgres_dev.ps1 -Action Check` passa |
| CT-03 | Dependência negada (scikit-learn, agendador, driver) | DEC registrando a alternativa | F07 com sobrevivência via `scipy.stats` (DEC-008 permite); F10 só com baseline; sem o APScheduler, laço do worker com relógio monotônico e lock de instância | — |
| CT-04 | Spike do mapa reprovado | Adotar Altair (`mark_rule` + `mark_circle`) | Resto da Tela 1 | Se Altair também falhar: matplotlib estático e lista (F02: "falha no mapa → lista") |
| CT-05 | Fixture não reproduz o CA | Varredura simulada em outros elementos Net3 | Outros CAs do marco | Sem nenhum elemento viável: PND nova e CA marcado "não reproduzível na Net3 — aguarda PO", sem forçar o resultado |
| CT-06 | Ollama não confirmado | F09 só com cliente falso rotulado | Todo o M16, exceto TVAL-08 | Confirmação do usuário |
| CT-07 | Push recusado | Manter os commits locais, registrar e pedir permissão ou credencial ao usuário. Nunca `--force` nem outra branch remota sem autorização | Marco seguinte | Permissão concedida |
| CT-08 | `origin/main` avançou | `git merge origin/main` dentro da `feature/mvp-aquagraph` (nunca rebase de histórico já enviado); suíte completa; registrar | — | Merge verificado |
| CT-09 | Teste intermitente | Não marcar pronto; isolar a causa (tempo real, ordem, banco compartilhado). Nunca relaxar a asserção | Tarefas sem relação com o teste | Causa corrigida |
| CT-10 | Bloqueio sem trabalho independente | Parar, registrar e pedir decisão ao usuário | — | Decisão registrada |

---

### 5.10 Definição de preparado e de pronto

#### 5.10.1 Preparado (antes de iniciar uma tarefa)

1. Dependências da tarefa (5.3, 5.4) `Concluída`.
2. Decisões necessárias registradas (provisórias valem) e seção do contrato aplicada.
3. Fixture disponível no catálogo.
4. Arquivo de teste nomeado.
5. Recursos externos disponíveis e isolados: banco `aquagraph_test` para testes, porta e diretórios de saída fora do repositório.
6. Lista de arquivos permitidos definida.

Sem isso, a tarefa fica `Bloqueada` e não `Em execução`.

#### 5.10.2 Pronto por tarefa (AGENTS.md §6 + checklist da coordenação §8)

1. **Escopo:** `git diff --stat` contém só os arquivos previstos. Fora deles, só `PROJECT_STATE.md` e, quando o comportamento muda, a spec ou o README do pacote.
2. **Critério de pronto da tarefa** ("Pronto quando" ou coluna Evidência do `tasks.md`) atendido, com evidência concreta: saída de teste, comando ou captura.
3. **Suíte completa** verde a partir de `implement/`. Nenhum teste de banco pulado quando a tarefa toca o banco. Testes novos com `@rastreia` quando verificam um CA, e nomes `test_<funcionalidade>_<cenário>_<resultado>`.
4. **Guardas** `test_arquitetura` e `test_contrato_modelos` verdes. Nenhuma mudança de contrato fora de um passo TCV com DEC, salvo a §5.4/§5.5 na TOP-01, com as mesmas regras (AGENTS.md §2, regra 4; §3, regra 7).
5. **Dependências:** nenhuma nova sem DEC e pin em `implement/requirements.txt` (AGENTS.md §5); `verificar_ambiente.py` verde.
6. **Documentação:** spec, `tasks.md` ou README do pacote atualizados quando o comportamento muda; `PROJECT_STATE.md` atualizado (5.11).
7. **Rotulagem:** mock, sintético, simulado e ilustrativo identificados; nenhuma métrica sem lastro; nenhuma heurística apresentada como modelo treinado (AGENTS.md §2, regras 8–10).
8. **Segurança:** `git diff --cached` sem credenciais; stage seletivo.
9. **Commit** atômico com o ID da tarefa (5.11.3).
10. **Verificações não executadas** declaradas como "não executado", com motivo (AGENTS.md §2, regra 11).

#### 5.10.3 Pronto por marco (AGENTS.md §6)

| Item do AGENTS.md §6 | Como é verificado no fechamento do marco |
|---|---|
| Todos os critérios de aceite passam com evidências concretas | `reports/aceite/Mx.md` mostra "passou" em todos os CAs de saída do marco, com saída real; CAs condicionais ou fora do escopo aparecem como tal (5.7.3) |
| A documentação reflete o estado real | `PROJECT_STATE.md` com o marco concluído e o próximo passo exato; `docs/auditoria.md` atualizado quando há evidência nova verificável; status dos CAs em `docs/validacao.md` apenas para CAs verificados |
| Nenhum contrato compartilhado alterado silenciosamente | `git log <início-do-marco>..HEAD -- contracts/ implement/src/domain/` contém só commits TCV-xx com DEC citada |
| Nenhum resultado de teste inventado | Trechos de saída reais no relatório do marco; testes pulados listados; nenhuma afirmação sem comando reproduzível |

Itens operacionais adicionais:
- todas as tarefas do marco `Concluída`, ou movidas com justificativa registrada;
- demonstração executada com evidência;
- revisão independente nos marcos críticos;
- `git status` limpo e `git stash list` vazio;
- push feito.

---

### 5.11 Relatório de entrega adaptado ao `PROJECT_STATE.md`

O `PROJECT_STATE.md` (T00-01) mantém as seções 1–7 que já existem e ganha duas. O relatório de 6 seções do AGENTS.md §4 aparece em três níveis, para que o arquivo continue curto ("leia este arquivo primeiro"):

| Nível | Onde | Conteúdo | Ciclo de vida |
|---|---|---|---|
| Passo | `PROJECT_STATE.md` §8 "Último relatório de entrega" | 6 seções do AGENTS.md §4 + campos da coordenação | Substituído a cada passo; o histórico fica no corpo do commit |
| Passo | Corpo da mensagem de commit | As 6 seções condensadas | Permanente (`git log --grep <ID>`) |
| Marco | `implement/reports/marcos/Mx.md` | 6 seções completas do marco + relatório de aceite | Permanente, versionado no passo de fechamento |

#### 5.11.1 Seções do `PROJECT_STATE.md` atualizadas a cada passo

- **§1 Onde estamos agora:** última atualização, branch, marco atual, passo deste commit **pelo ID da tarefa** (o commit se localiza com `git log --grep <ID>`; um commit não pode registrar o próprio hash), hash do passo **anterior** (já conhecido), próximo passo exato (ID, ação, arquivo e seção do plano em `docs/plano/`).
- **§4 Progresso por marco:**

  | Marco | Objetivo | Estado | Passos (feitos/total) | Último commit conhecido | Push (hash) |
  |---|---|---|---|---|---|

  O hash do push e o estado `Integrada` de um marco são gravados no primeiro passo do marco seguinte. Abaixo dela, a tabela das tarefas **do marco atual**:

  | ID | Estado (vocabulário da DEC-020) | Commit (preenchido no passo seguinte; o do passo corrente é "este — `git log --grep <ID>`") |
  |---|---|---|

  Marcos encerrados mostram só a linha-resumo.
- **§6 Bloqueios e pendências abertas:**

  | ID (CT-xx/PND) | Bloqueio | Impacto | Ação | Condição de retomada |
  |---|---|---|---|---|

- **§7 Histórico de sessões:** uma linha por sessão.
- **§8 Último relatório de entrega** (nova): modelo em 5.11.2.
- **§9 Decisões provisórias e mapa de reversão** (nova):

  | DEC | Chave | Status por item ("Provisória — aguarda ratificação do PO", com a decisão do usuário que a adotou; "Decisão do usuário/colaborador" só no que é local; "Aceita"; "Rejeitada") | Desvio da resolução recomendada? | Commits (IDs de tarefa e hashes) | Arquivos e módulos que a implementam |
  |---|---|---|---|---|---|

  Atualizada sempre que um passo implementa uma decisão. É o **mapa de reversão** (DEC-019, item 3d): um commit pode implementar várias DECs, e reverter uma delas é um commit de correção guiado por esta tabela.

#### 5.11.2 Modelo da §8 (AGENTS.md §4 + coordenação §8)

```markdown
## 8. Último relatório de entrega

Passo: <Mx> · <n>/<total> · tarefa <ID> · commit: este (localizar com `git log --grep <ID>`) · passo anterior: <hash curto> · <data>
Tarefa(s): <ID> · Papel exercido: <papel> · Branch: feature/mvp-aquagraph

1. Tarefas concluídas: <ID> — <resumo do comportamento entregue>
2. Arquivos alterados: <caminho completo> (novo|modificado|removido), …
3. Critérios verificados e evidências:
   | Critério (CA ou "Pronto quando") | Resultado observado | Evidência (comando/saída/captura) |
4. Testes executados e resultado:
   | Teste ou comando | Resultado (passou/falhou/pulado) | Saída relevante |
   Verificações não executadas: <item — motivo>
5. Limitações e pendências: <restrição, caso de borda, pendência com justificativa>
6. Mudanças de contrato ou decisões necessárias: <nenhuma | TCV-xx | DEC-0xx provisória aguardando PO>
   Impacto em migrações: <nenhum | revisão Alembic NNNN_<nome>.py>
```

#### 5.11.3 Mensagem de commit

```text
<tipo>(<escopo>): <ID> <resumo no imperativo, até 72 caracteres>

Tarefas: <ID>[, <ID>]
Critérios: <CA ou critério> — <resultado> (<evidência curta>)
Testes: PY -B -m unittest discover -s tests -v → Ran <n> tests OK (<k> pulados)
Não executado: <item — motivo> | nenhum
Limitações: <…> | nenhuma
Contrato/decisões: <nenhuma | TCV-xx | DEC-0xx provisória>

<rodapé de atribuição exigido pela sessão>
```

Tipos: `feat`, `fix`, `test`, `docs`, `refactor`, `build`, `chore`, `data`, `style` (DEC-020). O escopo é a área (`f01`…`f10`, `replay`, `worker`, `persistencia`, `contrato`, `mocks`, `ui`, `deploy`, `estado`, `decisoes`).

#### 5.11.4 Relatório de marco (`implement/reports/marcos/Mx.md`)

1. **Tarefas concluídas:** todas as do marco, com commit.
2. **Arquivos alterados:** `git diff --stat <início>..<fim>` resumido.
3. **Critérios verificados e evidências:** cópia do relatório de aceite do marco, mais a evidência da demonstração (comandos e capturas em `implement/reports/evidencias/Mx/`).
4. **Testes executados:** contagem total, novos testes e pulados (zero nos de banco).
5. **Limitações e pendências:** inclui CAs condicionais ou fora do escopo e riscos acionados.
6. **Mudanças de contrato e decisões:** TCVs aplicados e DECs provisórias implementadas no marco, com status de ratificação.
7. **Integração:** hash do push, resultado do `git fetch`, divergência com `origin/main` e achados da revisão independente.
