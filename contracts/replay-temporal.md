# Preparação hidráulica e reprodução temporal — versão 2

Escopo autorizado pelo Product Owner em 2026-11-01: preparar séries completas
da Net3 e registrar o esquema de persistência antes da liberação temporal.
Configuração aprovada: 1 hora simulada equivale a 60 segundos reais, consulta a
cada segundo, pausa/retomada explícitas e término sem reinício automático.

## Versões

| Versão | Data | Mudança | Decisão |
|---|---|---|---|
| v1 | 2026-11-01 | Artefato de preparação (TNET3-03), relógio determinístico (TNET3-04) e esquema PostgreSQL registrado, sem DDL aplicado | PND-017 |
| v2 | 2026-11-02 | Documenta, **sem alterar o comportamento aprovado**: glossário de `docs/implantacao.md` §5.2; estado terminal `encerrada` e condições de `falhou`; `replay_transitions`; tipos de tarefa `liberacao_replay`/`controle_replay` (sem tabela de pedidos); índice "uma reprodução ativa"; hash LF do manifesto; views com `security_barrier` e função `id_canonico`; `clock_timestamp()` como relógio único. Esquema aplicado pela revisão Alembic `0001_replay_temporal` (TNET3-07) | DEC-041 (provisória — aguarda ratificação do PO); DEC-030, DEC-042 |

As seções marcadas **(v2)** são acréscimos desta versão; o texto da v1 foi mantido.

## Glossário (v2; DEC-041, item 1)

Os nomes de tabelas e colunas deste contrato, em inglês, são o **vocabulário único**. Os termos de
`docs/implantacao.md` §5.2 correspondem a:

| `docs/implantacao.md` §5.2 | Este contrato |
|---|---|
| `reproducao_id` | `replay_runs.id` |
| `cenario_id`, `rede_versao` | `hydraulic_preparations.scenario_id`, `hydraulic_preparations.network_sha256` (exposto como `rede_versao` em `v_replay_estado`) |
| `instante_inicial_simulado` | `hydraulic_preparations.simulated_start` |
| `instante_inicio_real` | `replay_runs.started_at` |
| `passo_amostra` | `hydraulic_preparations.sample_step_s` |
| `frequencia_consulta` | `replay_runs.poll_interval_s` |
| `fator_aceleracao` | `replay_runs.acceleration` |
| `ultima_posicao_processada` | `replay_runs.cursor` |
| `estado` | `replay_runs.state` |
| `instante_relativo_cenario` | `hydraulic_samples.elapsed_s` |
| `data_hora_simulada` | `hydraulic_samples.simulated_at` |
| `disponibilizada_em` / `ingerida_em` / `analisada_em` | `replay_releases.available_at` / `ingested_at` / `analyzed_at` |

"Consulta: 1 s real" é o intervalo de varredura do agendador, não uma consulta da UI.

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

### Hash estável do manifesto (v2; DEC-041, item 5)

- `manifest_sha256` = SHA-256 dos **bytes LF versionados** do `manifest.json`, calculado sobre os bytes
  lidos com normalização CRLF→LF **em memória**: o mesmo valor em qualquer checkout (`331762ce…` para
  `reference-v1`, inclusive numa cópia de trabalho CRLF, cujo arquivo em disco dá `3e1df4b8…`).
- A cópia de trabalho nunca é regravada para isso, e os manifestos já versionados não recebem `-text`.
  Artefatos novos nascem com LF; o importador confere o SHA-256 de cada CSV e do cenário listados no
  manifesto (esses arquivos já têm `-text`).

## Relógio determinístico (TNET3-04)

- Passo amostral: 3600 s simulados; fator: 60; consulta: 1 s real.
- Estados: pendente, executando, pausada, concluida ou falhou; na v2, também
  encerrada (abaixo).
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

### Estados terminais, relógio único e tick como tarefa (v2; DEC-041, itens 2–4; DEC-042)

| Estado | Entra por | Sai para |
|---|---|---|
| `pendente` | criação (novo ID; cursor −1) | `executando`, `encerrada`, `falhou` |
| `executando` | `iniciar` (libera a amostra 0) ou `retomar` | `pausada`, `concluida`, `encerrada`, `falhou` |
| `pausada` | `pausar` | `executando`, `encerrada`, `falhou` |
| `concluida` | liberação da última amostra | terminal |
| `encerrada` | comando `encerrar` do operador (DEC-042); não é falha | terminal |
| `falhou` | (a) na partida: preparação com status ≠ `passed` ou hash da rede/manifesto divergente (a execução já nasce em `falhou`); (b) 3 ticks seguidos com falha na mesma execução (exceção com rollback ou falha de dados persistente); (c) amostra liberada com linhas incompletas (falha de dados, não ausência de anomalia — CA-042) | terminal; guarda `erro` |

- O relógio real que retrocede **não** conta como falha para (b): o worker registra o evento e pula o
  tick até `agora >= last_real_at`.
- O cursor nunca recua. Não há retomada de execução terminal: recuperar ou recomeçar é abrir uma
  **nova execução com novo ID** sobre a mesma preparação. Execuções terminais ficam guardadas.
- Uma única execução ativa (`pendente`, `executando` ou `pausada`) por vez: índice único parcial
  `replay_runs_um_ativo`.
- Cada transição gera uma linha append-only em `replay_transitions` (`revision`, `de`, `para`, `em`,
  `motivo`).
- **Relógio único:** `clock_timestamp()` do PostgreSQL, lido dentro da transação do tick, é a fonte de
  tempo das transições e das liberações para todos os processos.
- **Tick como tarefa:** o agendador (ciclo de 1 s) registra uma tarefa `liberacao_replay` com
  `chave_idempotencia = "replay:{id}:{indice_devido}"` quando o índice devido passa do cursor; o worker,
  numa única transação, faz `SELECT … FOR UPDATE` em `replay_runs`, recalcula o índice devido, insere as
  liberações contíguas e atualiza `cursor`, `active_elapsed_us`, `last_real_at` e `revision`.
- **Comandos do operador** (`iniciar`, `pausar`, `retomar`, `encerrar`) são tarefas `controle_replay` na
  fila (`analytical_tasks`, `contracts/README.md` §5.4, a partir da TOP-01); **não há tabela própria de
  pedidos**.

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

### Esquema aplicado (v2; TNET3-07)

A revisão Alembic `implement/migrations/versions/0001_replay_temporal.py` aplica o esquema acima, com o
DDL de `docs/plano/02-arquitetura.md` §2.6.2; o espelho em SQLAlchemy Core é
`implement/src/persistence/postgres/tabelas.py`. Acréscimos e precisões em relação à lista da v1:

- `hydraulic_preparations`: também `contract_version` e `manifest jsonb`; `manifest_sha256` UNIQUE
  (hash LF, acima); CHECK `sample_step_s = 3600`, `sample_count > 0` e `source = 'simulado'`.
- `hydraulic_node_results`/`hydraulic_link_results` guardam os **IDs nativos** do `.inp` (`node_type`
  em `Junction`/`Reservoir`/`Tank`; `link_type` em `Pipe`/`Pump`/`Valve`); bomba com `velocidade_ms`
  diferente de NULL é recusada (CHECK).
- `replay_runs.state` aceita os 6 estados (com `encerrada`); `cursor >= -1`, `acceleration = 60`,
  `poll_interval_s = 1`; índice único parcial `replay_runs_um_ativo`.
- `replay_transitions` (replay_id FK, revision) PK, `de`, `para`, `em`, `motivo`.
- **Append-only por gatilho** (`impedir_alteracao`): UPDATE, DELETE e TRUNCATE são rejeitados nas quatro
  `hydraulic_*` e em `replay_transitions`, inclusive para o dono.
- Função SQL `id_canonico(tipo, nativo)` `IMMUTABLE STRICT PARALLEL SAFE` (DEC-030): prefixo do tipo
  WNTR (`Junction` → `N-`, `Tank` → `TQ-`, `Reservoir` → `RSV-`, `Pipe` → `T-`, `Pump` → `B-`,
  `Valve` → `V-`) + ID nativo; tipo desconhecido → NULL. Não depende da `network_elements`.
- **Views operacionais**, todas com `security_barrier` (um predicado do usuário não é avaliado antes do
  filtro de liberação):

  | View | Conteúdo |
  |---|---|
  | `v_replay_estado` | Execuções com cenário, `rede_versao`, estado, cursor, `sample_count`, `started_at`, `last_real_at`, `revision`, `erro` e `instante_simulado_cursor` (NULL antes do início) |
  | `v_replay_ativo` | A execução de referência (em andamento ou pausada primeiro; depois a mais recente) |
  | `v_amostras_liberadas` | Amostras de `replay_releases` com `sample_index <= cursor`: `elapsed_s`, `simulated_at`, `available_at`, `ingested_at`, `analyzed_at` |
  | `v_resultados_nos_liberados` | Resultados de nós liberados, com `no_id` canônico e `no_id_nativo` |
  | `v_resultados_ligacoes_liberados` | Resultados de ligações liberados, com `ligacao_id` canônico, `ligacao_id_nativo` e extremidades nativas (`no_montante_id_nativo`, `no_jusante_id_nativo`) |

- **Privilégios** (`docs/plano/02-arquitetura.md` §2.6.4):

  | Objeto | `aquagraph_app` (Web App) | `aquagraph_worker` | `aquagraph_prep` |
  |---|---|---|---|
  | `hydraulic_*` | — | SELECT | SELECT, INSERT |
  | `replay_runs` | — | SELECT, INSERT, UPDATE | — |
  | `replay_releases` | — | SELECT, INSERT, UPDATE só de `ingested_at`/`analyzed_at` | — |
  | `replay_transitions` | — | SELECT, INSERT | — |
  | as 5 views | SELECT | SELECT | SELECT |
  | `id_canonico` | EXECUTE | EXECUTE | EXECUTE |

  O papel de aplicação não tem nenhum privilégio nas tabelas-base. Em desenvolvimento, o Web App entra
  pelo login `aquagraph_app_login` (fronteira real); worker e ferramentas entram como o dono com
  `SET ROLE`, o que valida os GRANTs mas não é fronteira.

A PND-017 continua aberta até a importação (TNET3-08), o serviço transacional (TNET3-09) e as consultas
restritas ao cursor (TNET3-10) estarem implementados e verificados.

## Aceite desta fatia

TNET3-03: séries completas, unidades verificadas, checksum preservado, número de
linhas por tipo/amostra consistente, provenance simulado explícita e falha segura.
TNET3-04: núcleo isolado testado com relógio injetado para limites 59/60 s, atraso,
duplicação, pausa/retomada, conclusão e proibição de consulta futura. Não comprova
CA-019 integral enquanto não houver persistência e processamento no servidor.
TNET3-07 (v2): revisão `0001_replay_temporal` aplicada do zero e reaplicada sem efeito
(`test_pg_migracoes`); `test_pg_replay_views` prova que o papel de aplicação não lê as
tabelas-base, que as views não expõem amostra além do cursor e que `id_canonico` segue a
DEC-030 nos 216 elementos da Net3. Não comprova CA-019 nem CA-021.
