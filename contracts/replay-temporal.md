# Preparação hidráulica e reprodução temporal — versão 1.2

Escopo autorizado pelo Product Owner em 2026-11-01: preparar séries completas
da Net3 e registrar o esquema de persistência antes da liberação temporal.
Configuração aprovada: 1 hora simulada equivale a 60 segundos reais, consulta a
cada segundo, pausa/retomada explícitas e término sem reinício automático.
O adendo 1.2 acrescenta a velocidade opcional de 30 s por hora simulada (DEC-028,
provisória) e as avaliações agendadas de risco (DEC-029, provisória); 60 s continua
o padrão.

## Artefato de preparação (TNET3-03)

A referência .inp é imutável e conferida com provenance.json. WNTR 1.5.0 e
EPANET 2.2 são exigidos. A preparação usa as opções originais da referência,
sem simular novamente por consulta de UI. A Net3 inteira é o setor net3.

Saída em diretório novo, com manifest.json, cenário, samples.csv, nodes.csv,
links.csv e relatório EPANET. Falhas deixam manifesto de erro e não são dados
operacionais. Consumidores devem exigir status passed e conferir os hashes.

- samples.csv: indice_amostra (zero-based), instante_relativo_s e data_hora_simulada
  (ISO 8601 com timezone). A origem simulada deve ser fornecida explicitamente
  pelo chamador; é data de demonstração, não data histórica observada.
- nodes.csv: indice_amostra, instante_relativo_s, no_id, no_tipo, pressao_mca,
  carga_hidraulica_m, demanda_ls e qualidade_trace_pct. Tipo preserva Junction,
  Reservoir ou Tank. Pressão/carga WNTR em metros; vazão de demanda m3/s x 1000
  resulta em L/s. TRACE Lake é percentual, não mg/L.
- links.csv: indice_amostra, instante_relativo_s, ligacao_id, ligacao_tipo,
  no_montante_id, no_jusante_id, vazao_ls, velocidade_ms, perda_carga_m e
  estado_codigo. Tipo preserva Pipe, Pump ou Valve; bombas não são renomeadas
  para trechos. Velocidade para bomba é desconhecida (campo CSV vazio).
  perda_carga_m é carga de montante menos carga de jusante, assinada; valor
  negativo indica ganho de carga. Não se interpreta gradiente m/km como metros.
- Não há coerção de pressões ou vazões negativas para zero. Fonte de toda a
  preparação é simulado, motor WNTR/EPANET, ancorada no hash Net3.
- Manifesto: versão do contrato, execução, cenário, rede/hash, data de preparo,
  ambiente/versões, opções, unidades, contagens, avisos/falhas, hashes dos CSVs,
  origem temporal sintética e ausência de aleatoriedade (semente null).
- O campo timestamp_simulacao da entidade ResultadoSimulacao permanece instante
  da execução; não é reutilizado como instante simulado de cada amostra.
  As entidades canônicas existentes não são alteradas.

## Relógio determinístico (TNET3-04)

- Passo amostral: 3600 s simulados; fator: 60 (padrão, DEC-017) ou 120 no PostgreSQL
  (30 s por hora, DEC-028, adendo 1.2); consulta: 1 s real. O núcleo isolado
  `ReplayClock` permanece no fator 60.
- Estados: pendente, executando, pausada, concluida ou falhou.
- Cursor inicial -1: nenhuma amostra liberada. Ao iniciar, amostra 0 é liberada.
- Tempo ativo exclui pausas. Índice devido = floor(segundos_ativos / segundos_por_hora), limitado
  à última amostra. A liberação ocorre apenas por tick do worker, nunca pela UI.
- Tick atrasado libera o intervalo contíguo devido; tick repetido não duplica.
- Consulta lê somente índices <= cursor persistido. O relógio atual não concede
  acesso a amostras ainda não processadas.
- Pausa processa o tick devido e congela o tempo ativo; retomada conserva a fração
  do minuto. Relógio real retrocedendo causa erro, sem recuar ou avançar cursor.
- Ao liberar a última amostra, marcar concluida. Novo início exige novo ID;
  não existe loop implícito. Para 169 amostras, a última vence em 168 minutos.
- data_hora_simulada, disponibilizada_em, ingerida_em e analisada_em são distintos;
  ausência de processamento/análise permanece null, nunca recebe data inventada.

## Esquema PostgreSQL (PND-017; aplicado e validado no desenvolvimento local)

A persistência operacional exige PostgreSQL; o núcleo Python e seus testes
isolados não substituem banco, agendador, worker ou controle de acesso.

1. hydraulic_preparations: id PK, scenario_id, network_sha256, manifest_sha256,
   simulated_start timestamptz, sample_step_s, sample_count, source e created_at.
   Referências aprovadas são append-only; não aceitar substituição por ID.
2. hydraulic_samples: (preparation_id FK, sample_index) PK, elapsed_s,
   simulated_at timestamptz. Índices contíguos, tempo amostral consistente.
3. hydraulic_node_results: (preparation_id, sample_index, node_id) PK, FK para
   hydraulic_samples, tipo e grandezas canônicas de nodes.csv.
4. hydraulic_link_results: (preparation_id, sample_index, link_id) PK, FK para
   hydraulic_samples, tipo/endpoints e grandezas canônicas de links.csv.
5. replay_runs: id PK, preparation_id FK, state, started_at, last_real_at,
   active_elapsed_us, cursor, acceleration IN (60,120) (migração 004), poll_interval_s=1,
   revision (controle otimista), erro opcional. Restart cria outro id.
6. replay_releases: (replay_id FK, sample_index) PK, preparation_id,
   available_at, ingested_at nullable, analyzed_at nullable, FK para amostra.
   Worker bloqueia replay_runs com SELECT FOR UPDATE; inserção das liberações,
   atualização do cursor e revisão ocorrem na mesma transação.
7. Consultas operacionais atravessam replay_releases e nunca leem diretamente
   a referência completa. O papel de aplicação possui SELECT somente nas views
   operacionais; preparação/worker usam papéis separados. Limites de cursor
   e versão/replay são obrigatórios, inclusive nas consultas da Tela 2.
8. Ingestão de preparação deve ser transacional, validar contagem/hashes e
   rejeitar importação parcial ou preparação com status diferente de passed.

O esquema foi aplicado e validado no PostgreSQL local aquagraph_dev pela migração
001_replay.sql e 002_link_velocity.sql (schema versão 2), com papéis separados, importação das séries, agendador, worker e
consultas restritas. O escopo de backend da PND-017 está implementado e aguarda
revisão/versionamento. Isso não declara UI integrada, implantação externa,
telemetria real ou serviço automático instalado.

## Aceite desta fatia

TNET3-03: séries completas, unidades verificadas, checksum preservado, número de
linhas por tipo/amostra consistente, provenance simulado explícita e falha segura.
TNET3-04: núcleo isolado testado com relógio injetado para limites 59/60 s, atraso,
duplicação, pausa/retomada, conclusão e proibição de consulta futura. O núcleo isolado não comprova CA-019. A nova integração verifica os critérios de backend no PostgreSQL real; o E2E das telas permanece pendente.

## Adendo 1.1 — API persistente e processamento

Compatibilidade: os CSVs e manifestos preparados continuam versão 1, sem mudar
colunas ou unidades. Este adendo especifica a implementação da persistência e
da consulta, sincronizada com seus clientes Python, CLI e testes.

### Estruturas e papéis
- aq_private: seis tabelas do esquema acima, mais replay_jobs e schema_migrations.
- aquagraph_replay_owner: dono sem login/superuser; triggers bloqueiam UPDATE,
  DELETE e TRUNCATE da referência. Migrações são versionadas por hash de texto
  com finais de linha normalizados; reaplicação divergente é recusada.
- aquagraph_preparer: EXECUTE somente em import_preparation(jsonb).
- aquagraph_scheduler: EXECUTE somente em schedule(text).
- aquagraph_worker: EXECUTE em create_replay, transition e work_once; pelo adendo
  1.2, também na sobrecarga create_replay(id, preparação, seconds_per_hour) e em
  record_risk_assessment.
- aquagraph_reader: SELECT somente nas views aq_operational: runs/samples/nodes/links,
  complementary_records (contrato integracao-mocks) e, pelo adendo 1.2,
  risk_assessments/risk_pending.
- Nenhum dos quatro papéis de aplicação lê aq_private, altera referências ou
  recebe privilégios de proprietário. Funções definidoras usam search_path fixo
  e nomes qualificados; EXECUTE público é revogado. Administradores são uma
  fronteira de manutenção privilegiada, não credenciais para a aplicação.

### Funções aq_api
- import_preparation(payload jsonb): insere referência/amostras/nós/ligações em
  uma transação. Arquivos são verificados pelo importador antes da chamada;
  PKs, FKs, sequência temporal e contagens/IDs também são verificados no banco.
  Mesmo ID/hash é idempotente; ID existente divergente é erro sem sobrescrita.
- create_replay(id text, preparation_id text): novo ID, pendente, cursor -1.
- transition(id, action, requested_at timestamptz nullable, expected_revision bigint nullable):
  start/tick/pause/resume/fail. Horário normal vem do servidor após bloqueio;
  requested_at é usado em testes determinísticos pelo papel de worker, nunca
  por consultas de aplicação. expected_revision opcional rejeita controle obsoleto.
- schedule(replay_id nullable): insere jobs devidos com chave única por
  reprodução/segundo, sem carregar WNTR ou ler dados hidráulicos.
- work_once(replay_id nullable): reivindica job com FOR UPDATE SKIP LOCKED.
  O bloqueio de replay_runs, todas as liberações e a atualização do cursor
  ocorrem na mesma transação da conclusão da tarefa.
- Erro de publicação reverte liberações/cursor; falha de tarefa é registrada
  como falhou, com reprodução parada e histórico preservado. Conexão interrompida
  antes do commit reverte também o consumo do job, permitindo reconsulta.
- available_at e ingested_at registram o aceite da amostra no worker; analyzed_at
  permanece NULL até haver avaliação registrada (adendo 1.2). F10 não é executada.

### Consultas e execução
- Views security_barrier unem obrigatoriamente as liberações ao cursor e à
  preparação correta. Pedido de índice futuro retorna amostra null/listas vazias,
  sem adiantar relógio, importar resultados ou recalcular a hidráulica.
- Retorno nodal: node_id/node_type, pressure_mca, head_m, demand_ls, quality_pct.
  Retorno de ligações: link_id/link_type, start_node_id/end_node_id, flow_ls,
  velocity_ms nullable somente para Pump (obrigatório para Pipe/Valve), headloss_m
  e status_code. Unidades são as mesmas dos CSVs. A migração 002 reforça essa
  nulabilidade no banco sem modificar o arquivo/hash da migração 001 aplicada.
- ReplayReader sempre usa o papel de leitura. Preparador, scheduler e worker
  usam conexões próprias. CLI control usa worker; CLI read usa reader.
- O processo explícito serve agenda e processa em cadência-alvo de 1 s,
  compensando o tempo das consultas com relógio monotônico. Pode ser interrompido
  sem perder estado. Ctrl+C encerra o serviço, mas não pausa o tempo da reprodução;
  para congelar o relógio usar pause. Retomar serviço sem pausa processa atrasos.
- Nenhum serviço automático de Windows, UI, VPS ou integração com concessionária
  foi criado. Credenciais e cluster continuam fora do repositório/OneDrive.
- A validação real de referência é registrada em
  implement/data/environment/replay-postgres-validation-schema-v2.json (2026-11-07):
  43 testes na suíte final, sem falhas/erros/ignores, schema 2 com hashes das
  migrações 001/002 conferidos e constraint de velocidade validada;
  169/16.393/20.111 registros no banco e prova de uma hora simulada liberada
  após 61,328325 s reais, sem acesso à amostra futura. Manifestos anteriores
  de schema 1 são históricos e não comprovam o estado atual.
  A latência do processo/SQL pode atrasar a liberação, nunca autoriza antecipá-la.

## Adendo 1.2 — velocidade e avaliações agendadas (DEC-028, DEC-029; provisórias)

Compatibilidade: assinaturas, colunas e retornos anteriores preservados. Arquivos e
hashes das migrações 001–003 inalterados; `004_replay_speed.sql` e
`005_risk_assessments.sql` aplicadas no `aquagraph_dev` local (schema versão 5).

### Velocidade (TAV-01, migração 004)
- `replay_runs.acceleration` aceita 60 (60 s reais por hora simulada, padrão
  DEC-017) ou 120 (30 s reais por hora simulada). Outro valor viola a constraint
  `replay_runs_acceleration_check`.
- `create_replay(id, preparation_id)` continua criando fator 60. Nova sobrecarga
  `create_replay(id text, preparation_id text, seconds_per_hour integer)`, EXECUTE
  só para `aquagraph_worker`: aceita apenas 30 ou 60 e recusa outro valor ou NULL
  com `Velocidade invalida`.
- `transition` usa o fator da própria reprodução, em aritmética inteira:
  índice devido = tempo_ativo_us / (3.600.000.000 / fator), limitado à última
  amostra. Para fator 60 o resultado é idêntico ao da 001. A 30 s/h, a amostra 1
  vence aos 30 s ativos, a 2 aos 60 s e a última (168) aos 84 minutos.
- `aq_operational.runs` ganha a coluna final `seconds_per_hour` (30 ou 60).
- Clientes: `ReplayWorker.create(..., seconds_per_hour=None)` e
  `tools/replay_db.py create <id> <preparação> --segundos-por-hora {30,60}`.

### Avaliações agendadas de risco (TAV-02/TAV-03, migração 005)
- `aq_private.risk_assessments`: PK (replay_id, sample_index, model_id), FK para
  `replay_releases`, `level` em monitorar/atencao/acionar_equipe/indisponivel,
  `assessed_at` (relógio do servidor) e `payload` jsonb objeto. Append-only:
  trigger bloqueia UPDATE, DELETE e TRUNCATE.
- `record_risk_assessment(replay text, sample integer, model text, risk_level text,
  body jsonb)`, SECURITY DEFINER, EXECUTE só para `aquagraph_worker`. Exige
  `body.model_id`, `body.level` e `body.sample_index` iguais aos argumentos
  (`Avaliacao invalida`) e liberação existente da amostra (`Amostra nao liberada`).
  Repetição não duplica: a primeira avaliação prevalece e o retorno traz
  `already_present` e `divergent`. Marca `analyzed_at` com o `assessed_at` da
  primeira avaliação, sem sobrescrever.
- Views do leitor (security_barrier, juntas às amostras liberadas pelo cursor):
  `aq_operational.risk_assessments` (replay_id, sample_index, simulated_at,
  available_at, model_id, level, assessed_at, payload) e
  `aq_operational.risk_pending` (amostras liberadas com analyzed_at nulo).
- `NetworkQueryService.snapshot(replay, dataset, sample_index=None)`: sem índice,
  última amostra liberada; com índice, a amostra liberada indicada, e índice futuro
  devolve sample null e listas vazias. `risk_pending` e `risk_assessments` leem as
  views acima pelo papel leitor.
- Serviço: `serve(..., risk_monitor=None)` preserva o comportamento anterior; com
  `RiskMonitor`, depois da liberação, cada ciclo avalia 1 amostra pendente (lote
  configurável). Medido no banco de desenvolvimento: 0,53 a 0,87 s por avaliação nesta
  branch e até 1,28 a 2 s sob carga, na revisão. Esse tempo entra no ciclo de 1 s e pode
  atrasar a liberação seguinte nessa medida; nunca a adianta.
  Falha de avaliação é contada em `stats["assessment_errors"]` e registrada em log,
  sem interromper liberações. `serve(..., stats=dict)` preenche o dicionário recebido,
  que o chamador conserva se Ctrl+C interromper o laço. CLI:
  `tools/replay_db.py serve --replay-id <id> --avaliar-riscos [--dataset-id <id>]`;
  `--dataset-id` não visível na reprodução é recusado antes do serviço.
- Sem registros cadastrais visíveis do dataset até a amostra, `priorities_f07` e
  `experiment_rf` são gravados como `indisponivel` com motivo, sem ranking.
- Textos de queda usam 2 casas truncadas (não arredondadas), para não contradizer o
  nível perto dos limiares; sem junção abaixo da média, o motivo diz isso.
- Payload `schema_version` 1, `model_id` `risco-operacional-limiar-v1`:
  amostra/instante simulado, nível, rótulo, motivo, recomendação, limiares (10 e
  20 mca), `pressure_point` (saída de `pressure_attention` com `drop_mca`, nó,
  pressão, média e trechos candidatos), `priorities_f07` (5 primeiras da
  heurística v2), `experiment_rf` (5 primeiras da fila RF sintética, ou
  `indisponivel` com motivo) e `limitations`.
- Nível heurístico declarado, não calibrado: maior queda < 10 mca = monitorar;
  10 a < 20 = atencao; ≥ 20 = acionar_equipe; menos de 2 amostras liberadas =
  indisponivel. Não é detecção F10 nem vazamento confirmado.

### Consultas da Tela 1 ao vivo (TAV-05)
Métodos de `NetworkQueryService`, só pelo papel leitor e só sobre views `aq_operational`:
- `run_status(replay, model_id=None)`: linha de `runs`, `latest_available_at`,
  `since_release_s` (relógio do servidor), `next_release_in_s` (estimativa: última
  liberação + segundos por hora; o agendador pode atrasar cerca de 2 s. É nulo fora de
  `executando` e também quando já passou mais de um período + 5 s desde a última
  liberação, depois de pausa ou atraso, porque a view não expõe o tempo ativo — code
  review de 2026-11-10, `a644030`),
  `latest_assessed` (maior amostra avaliada, do modelo indicado; nulo se a view
  `aq_operational.risk_assessments` não existir, num banco sem a migração 005 — conferido
  por `to_regclass`, e o acompanhamento ao vivo continua), `worker_idle_s` (idade de
  `last_real_at`, que o worker atualiza a cada tick e no resume) e `stalled` (`executando` com
  `worker_idle_s` > 15 s: serviço provavelmente parado). O critério não usa o tempo desde a
  última liberação, que inclui a pausa: pausar e retomar com o serviço rodando não é
  "serviço parado" (revisão r2 da TAV-05, corrigido na TUI-02 parte B). Não avança o relógio.
- `pipe_history(replay, trecho, nós, through_sample, limit=24)`: vazão/velocidade do trecho
  e pressões dos nós nas últimas amostras liberadas até `through_sample`. Índice futuro
  não acrescenta amostra, porque as views limitam ao cursor.
- `risk_overview(replay, model_id, through_sample, history=24)`: avaliação gravada da
  amostra exibida ou a mais recente até ela, mais o histórico compacto dos níveis.
A interface consulta o estado a cada ~2 s com o acompanhamento ligado. Recarrega a
página quando mudam o cursor, o estado, a avaliação mais nova ou o indício de serviço
parado. Nunca escreve nem avança o relógio. Reprodução padrão: `executando` com
`last_real_at` nos últimos 30 s.

### Lançador (TAV-04)
`tools/demo_ao_vivo.py` importa preparação e mocks (idempotente), cria reprodução
nova `net3-ao-vivo-<AAAAMMDD-HHMMSS>` (padrão 30 s/h), inicia, roda `serve` com
avaliação até Ctrl+C e pausa a reprodução ao sair. `--sem-avaliacao` desliga a
avaliação. Restrito ao PostgreSQL local de desenvolvimento.
