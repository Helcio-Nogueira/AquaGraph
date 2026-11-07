# Preparação hidráulica e reprodução temporal — versão 1.1

Escopo autorizado pelo Product Owner em 2026-11-01: preparar séries completas
da Net3 e registrar o esquema de persistência antes da liberação temporal.
Configuração aprovada: 1 hora simulada equivale a 60 segundos reais, consulta a
cada segundo, pausa/retomada explícitas e término sem reinício automático.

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

- Passo amostral: 3600 s simulados; fator: 60; consulta: 1 s real.
- Estados: pendente, executando, pausada, concluida ou falhou.
- Cursor inicial -1: nenhuma amostra liberada. Ao iniciar, amostra 0 é liberada.
- Tempo ativo exclui pausas. Índice devido = floor(segundos_ativos / 60), limitado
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
   active_elapsed_us, cursor, acceleration=60, poll_interval_s=1,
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
- aquagraph_worker: EXECUTE em create_replay, transition e work_once.
- aquagraph_reader: SELECT somente em aq_operational.runs/samples/nodes/links.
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
  permanece NULL porque as análises F07/F10 não foram executadas.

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
