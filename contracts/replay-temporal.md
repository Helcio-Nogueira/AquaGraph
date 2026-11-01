# Preparação hidráulica e reprodução temporal — versão 1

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

## Esquema PostgreSQL registrado (PND-017; implementação/validação pendentes)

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

Esse registro não aplica DDL, não configura usuários, não instala dependências e
não afirma que a PND-017 esteja resolvida operacionalmente. A integração PostgreSQL,
o agendador, a liberação transacional e o teste de acesso futuro permanecem tarefa
posterior, após disponibilidade do ambiente.

## Aceite desta fatia

TNET3-03: séries completas, unidades verificadas, checksum preservado, número de
linhas por tipo/amostra consistente, provenance simulado explícita e falha segura.
TNET3-04: núcleo isolado testado com relógio injetado para limites 59/60 s, atraso,
duplicação, pausa/retomada, conclusão e proibição de consulta futura. Não comprova
CA-019 integral enquanto não houver persistência e processamento no servidor.
