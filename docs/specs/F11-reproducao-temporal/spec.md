# Feature F11: Reprodução Temporal Persistente da Net3

| Campo | Valor |
|---|---|
| **Identificador** | F11 (trilha transversal; prefixo de tarefa **TNET3**, mantido — DEC-041, item 8) |
| **Nome** | Preparação, persistência e reprodução temporal determinística da Net3 |
| **Status** | Especificada (TNET3-05, 2026-11-02). Feitas: TNET3-01 (registro retroativo), TNET3-03, TNET3-04 (M2), TNET3-06, TNET3-07, TNET3-08, TNET3-09 e TNET3-10 (M2). Parcial: TNET3-02. Planejadas: TNET3-11 e TNET3-12 (`tasks.md`) |
| **Responsável** | Simulação e Análise + Dados e Integração (por tarefa, em `tasks.md`) |
| **Requisitos Relacionados** | **RF-016** (reprodução no tempo simulado), **RF-012** (preparação e experimentos Net3 sem alterar a referência); também RF-014 (CA-040, CA-041), RNF-007, RNF-009, RNF-010, RNF-013, RNF-014 |
| **Critérios Canônicos** | **CA-019**, **CA-021**; também CA-017 (parte TNET3-02), CA-040 (preparação), CA-041 (parte do replay), CA-051, CA-052 |
| **Decisões** | DEC-015, DEC-016, DEC-017 (aceitas); DEC-030, DEC-035, DEC-040, DEC-041, DEC-042, DEC-043 (provisórias — aguardam ratificação do PO, PND-020); DEC-026 (PostgreSQL local) |
| **Fonte normativa** | `contracts/replay-temporal.md` (v2, 2026-11-02, TNET3-07, DEC-041; v1 de 2026-11-01) e `docs/implantacao.md` §5.1–§5.2; desenho em `docs/plano/02-arquitetura.md` §2.5.3, §2.5.6 e §2.6 |

> Os caminhos `src/…`, `tests/…` e `tools/…` desta spec são relativos a `implement/` (DEC-024).

---

## 1. Objetivo e valor

Demonstrar um monitoramento operacional que evolui no tempo **sem telemetria real e sem recalcular
a hidráulica a cada atualização**. A Net3 inteira (setor único `net3`, DEC-016) é simulada uma vez,
com período estendido, numa **base fixa versionada** (`reference-v1`). Essa base é importada no
PostgreSQL de forma transacional e append-only, e uma **reprodução compartilhada no servidor** libera
as amostras em ordem, uma hora simulada por minuto real (DEC-017). Tudo o que a Tela 1, os alertas
e as análises enxergam é limitado ao **cursor** da reprodução: nenhuma amostra futura fica visível
(RNF-014), e abrir, fechar ou atualizar o navegador não avança o relógio (DEC-015).

## 2. Usuários e consumidores

| Quem | Papel na reprodução | Acesso |
|---|---|---|
| Avaliador | Acompanha a Tela 1 e a faixa de reprodução | Somente leitura (DEC-042, item 3) |
| Operador da demonstração (o colaborador, no ambiente local) | Inicia, pausa, retoma e encerra a reprodução | Registra tarefas `controle_replay` pela CLI `tools/replay_ctl.py` ou pelo painel "Controle da demonstração" (só com `AQUAGRAPH_MODO_OPERADOR=1`) (DEC-042) |
| Serviços internos (F02, F03, F04, F06, F10, Tela 2) | Consomem o estado e as amostras liberadas | Só pelas views operacionais e pelo `ReplayService`/`ReplayReadRepository`; nunca pelas tabelas completas |
| Worker e agendador | Únicos processos que liberam amostras | Papel `aquagraph_worker` |
| Ferramenta de importação | Registra a preparação | Papel `aquagraph_prep` |

## 3. Escopo da trilha

| Etapa | Tarefa | Situação em 2026-11-02 |
|---|---|---|
| Obter, inspecionar e validar o `.inp` Net3 | TNET3-01 | **Feita** (trabalho equivalente, commit `49cd26f`; registro retroativo em `tasks.md` §2) |
| Manifesto reprodutível e execução experimental controlada | TNET3-02 | **Parcial**: a referência sem alterações está coberta; a execução com alterações vem com o adaptador WNTR (T05-02, M8) |
| Preparação completa `reference-v1` | TNET3-03 | **Feita** (commit `0e6d380`; `test_hydraulic_preparation.py`, 6 testes) |
| Núcleo determinístico do relógio | TNET3-04 | Concluída (M2; `src/replay/clock.py` com `reidratar`, `falhar`, `encerrar` e os parâmetros 60/3600 explícitos; `test_replay_clock.py`, 6 testes, e `test_replay_clock_persistencia.py`, 19) |
| Esta spec, plano e tarefas | TNET3-05 | Esta tarefa (M1) |
| Padrões seguros dos utilitários Net3 | TNET3-06 | Concluída (M1) |
| Esquema PostgreSQL do replay | TNET3-07 | Concluída (M1; revisão `0001_replay_temporal`) |
| Importação transacional e append-only | TNET3-08 | Concluída (M1; `src/replay/preparacao.py`, `src/persistence/postgres/replay.py`, `tools/importar_preparacao.py`) |
| Serviço transacional do replay | TNET3-09 | Concluída (M2; `src/services/replay_service.py`, `src/domain/replay.py` e `ReplayRepository` em memória e no PostgreSQL; `test_replay_service.py`, 21 testes, e `test_pg_repositorios.py`, 20 novos) |
| Consultas restritas ao cursor | TNET3-10 | Concluída (M2; `ReplayReadRepository` em memória e no PostgreSQL — só as 5 views, pelo login do Web App — e `ReplayService.estado_ativo`; mixin `ContratoReplayLeitura` em `test_replay_service.py` e `test_pg_replay_views.py`) |
| Topologia exportada pelo adaptador WNTR | TNET3-11 | Planejada (M3) |
| Ingestão da liberação: leituras e eventos derivados | TNET3-12 | Planejada (M4) |

Ficam em outras trilhas, consumindo esta spec: fila `AnalyticalTask` (TOP-01), worker e agendador
(TOP-06), CLI de controle (TOP-07), observabilidade (TOP-15), faixa de reprodução (TUI-02, TUI-04) e
E2E (TVAL-01…TVAL-03).

## 4. Pré-condições

- `implement/data/reference/net3/Net3.inp` versionado, com SHA-256
  `ea3e825c4fef0b5cba47fb06301bc85253f18b6364dc96c44d9fb492c40faa52` conferido com `provenance.json`.
- WNTR 1.5.0 (EPANET 2.2) no venv aprovado (DEC-003, DEC-025); sem ele, a preparação e os
  experimentos ficam bloqueados e não são declarados executados (CA-017, CA-021).
- Preparação `implement/data/prepared/net3/reference-v1/` com `status = "passed"`.
- Para as etapas persistentes: PostgreSQL 17.11 local em `127.0.0.1:55432` (DEC-026), migrações
  aplicadas (TOP-05) e papéis `aquagraph_app`, `aquagraph_worker` e `aquagraph_prep` criados.

## 5. Vocabulário

Os nomes de tabelas e colunas de `contracts/replay-temporal.md`, em inglês, são o **vocabulário
único** (DEC-041, item 1). Correspondência com `docs/implantacao.md` §5.2:

| Termo de `implantacao.md` §5.2 | Termo canônico |
|---|---|
| `reproducao_id` | `replay_runs.id` |
| `ultima_posicao_processada` | `replay_runs.cursor` |
| `fator_aceleracao` | `acceleration` (60) |
| `frequencia_consulta` | `poll_interval_s` (1 s; intervalo de varredura do agendador, não consulta da UI) |
| `instante_inicio_real` | `started_at` |
| `passo_amostra` | `sample_step_s` (3.600) |
| `instante_inicial_simulado` | `simulated_start` |
| `data_hora_simulada` | `hydraulic_samples.simulated_at` |
| `disponibilizada_em` / `ingerida_em` / `analisada_em` | `available_at` / `ingested_at` / `analyzed_at` |

- **Preparação:** conjunto imutável de séries completas (`samples.csv`, `nodes.csv`, `links.csv`,
  `scenario.json`, `manifest.json`), identificado por `manifest.id`.
- **Execução (reprodução):** uma linha de `replay_runs`, com ID próprio, sobre uma preparação.
- **Cursor:** maior índice de amostra já liberado; −1 antes do início.
- **"Agora":** `simulated_at` da amostra `cursor` da execução ativa (DEC-035; cap. 3 §3.7.2).

## 6. Comportamento

### 6.1 Preparação e registro (TNET3-01, TNET3-03, TNET3-08)

1. A referência `.inp` nunca é alterada; cada preparação ou validação grava num **diretório novo**
   (desde a TNET3-06, obrigatório também no `validate_net3.py`: `--output` sem padrão, recusado se já
   existir, antes de qualquer ação, inclusive `--acquire`).
2. A preparação usa as opções originais da referência (169 amostras horárias, 0 a 604.800 s), sem
   aleatoriedade (semente `null`), e grava séries completas em SI com a proveniência `simulado`.
3. A importação (`tools/importar_preparacao.py --preparacao <dir>`) lê o manifesto de preparação,
   exige `status = "passed"`, confere o SHA-256 de cada arquivo listado e as contagens (169 amostras,
   16.393 linhas de nó, 20.111 de ligação em `reference-v1`) e grava tudo numa única transação.
4. `manifest_sha256` é o SHA-256 dos **bytes LF versionados**, calculado com normalização CRLF→LF
   em memória (`331762ce…` em qualquer checkout; a cópia CRLF desta máquina tem `3e1df4b8…` no disco).
   A cópia de trabalho nunca é regravada e os manifestos já versionados não recebem `-text` (DEC-041, item 5).
5. A preparação é **append-only**: reimportar o mesmo ID (ou o mesmo `manifest_sha256`) é recusado sem
   efeito (CA-040), com "recusada: preparação já registrada (append-only)" e saída 1 no utilitário; a
   recusa é explícita, e não um no-op silencioso (o comentário "mesmo hash -> no-op" do cap. 2 §2.5.1 cede a
   esta spec, ao M1 e à DEC-041, item 6).

### 6.2 Ciclo de vida da execução (TNET3-04, TNET3-09)

| Estado | Entra por | Sai para |
|---|---|---|
| `pendente` | `criar` (novo ID; cursor −1) | `executando` (`iniciar`), `encerrada`, `falhou` |
| `executando` | `iniciar` (libera a amostra 0) ou `retomar` | `pausada`, `concluida`, `encerrada`, `falhou` |
| `pausada` | `pausar` (processa o tick devido e congela o tempo ativo) | `executando` (`retomar`, conserva a fração do minuto), `encerrada`, `falhou` |
| `concluida` | liberação da última amostra (índice 168, aos 168 min ativos) | — (terminal; sem reinício automático) |
| `encerrada` (v2) | comando `encerrar` do operador | — (terminal; não é falha) |
| `falhou` | (a) na partida, preparação ≠ `passed` ou hash divergente; (b) 3 ticks seguidos com falha; (c) amostra liberada com linhas incompletas (falha de dados, CA-042) | — (terminal; guarda `erro`) |

- Há **uma única execução ativa** (`pendente`, `executando` ou `pausada`) por vez (DEC-042, item 4).
- O cursor nunca recua. Não há "reiniciar", mudança de velocidade nem salto no tempo: recomeçar é
  criar **nova execução com novo ID** sobre a mesma preparação (DEC-017; CA-052). Execuções
  terminais ficam guardadas para auditoria, e cada transição gera uma linha append-only em
  `replay_transitions`.
- O relógio real que **retrocede** não conta como falha: o worker registra o evento e pula o tick até
  `agora >= last_real_at` (DEC-041, item 4b).

### 6.3 Liberação (tick como tarefa — DEC-041, item 3)

1. O agendador, a cada 1 s, verifica as execuções em `executando`; se o índice devido
   (`floor(segundos_ativos / 60)`, limitado à última amostra) é maior que o cursor, registra uma
   `AnalyticalTask` `liberacao_replay` com `chave_idempotencia = "replay:{id}:{indice_devido}"`.
2. O worker executa, numa **única transação**: `SELECT … FOR UPDATE` em `replay_runs`; recálculo do
   índice devido com `clock_timestamp()` do PostgreSQL (relógio único); inserção das liberações
   contíguas com `available_at`; atualização de `cursor`, `active_elapsed_us`, `last_real_at` e
   `revision`.
3. Tick atrasado libera o intervalo contíguo devido; tick repetido não duplica nada (PK
   `(replay_id, sample_index)`).
4. Somente o worker libera amostras. A UI e os serviços de consulta nunca liberam, nunca avançam o
   relógio e nunca executam WNTR (DEC-015; CA-019).

### 6.4 Consultas restritas ao cursor (TNET3-07, TNET3-10)

- O papel do Web App (`aquagraph_app`) lê **só** as views `v_replay_estado`, `v_replay_ativo`,
  `v_amostras_liberadas`, `v_resultados_nos_liberados` e `v_resultados_ligacoes_liberados`, todas
  com `security_barrier` e com junção em `replay_releases` filtrada pelo cursor.
- As views expõem o ID canônico (`N-`, `TQ-`, `RSV-`, `T-`, `B-`, `V-`) pela função imutável
  `id_canonico(tipo, nativo)`; as tabelas guardam o ID nativo (DEC-030).
- O `ReplayReadRepository` e o `ReplayService.estado_ativo` também não devolvem índice maior que o
  cursor (defesa em profundidade, cap. 2 §2.6.1, item 5). No PostgreSQL, o repositório consulta só as views e
  funciona com o login do Web App; os filtros `nos`/`ligacoes` usam o ID canônico, e um índice pedido além do
  cursor simplesmente não aparece (TNET3-10).
- Estado exposto para a UI (`EstadoReproducao`): estado, cursor e total de amostras, instante simulado do
  cursor (nulo antes do início) e última atualização (`last_real_at`, instante real da última gravação).
- A Tela 2 usa as mesmas regras: referência visível de 0 até o cursor da execução de contexto (DEC-043).

### 6.5 Controle (DEC-042)

- Comandos: `iniciar`, `pausar`, `retomar` e `encerrar`, mais `status` e `listar` (só leitura) na
  CLI. Os dois canais apenas **registram tarefas `controle_replay`**; o worker as aplica dentro da
  transação do replay.
- Avaliadores não têm nenhum controle. O painel do operador só aparece com `AQUAGRAPH_MODO_OPERADOR=1`
  na partida do servidor.

### 6.6 Ingestão da liberação (TNET3-12)

- Para cada amostra liberada, o worker gera as leituras dos sensores do catálogo a partir da série
  da preparação (sem ruído; `origem = "simulada"`, classe `simulado`, `fonte = replay_net3`) e os
  eventos derivados das mudanças de `estado_codigo` de B-10, B-335 e T-330 (`informativo`), e
  preenche `ingested_at` (DEC-035; cap. 3 §3.8.6).
- Ao fim da reprodução: 1.014 leituras (821 disponíveis; 193 indisponíveis — S-002: 169, S-003: 24)
  e 42 eventos derivados. Lacuna do perfil vira leitura indisponível, sem valor inventado.
- `analyzed_at` permanece `null` enquanto não houver análise (F10, M13); nunca recebe data inventada.

## 7. Regras e invariantes

1. **Não-futuro:** nenhum registro com índice ou instante posterior ao cursor é visível em consulta
   operacional, na Tela 1 ou na Tela 2 (RNF-014).
2. **Refresh inerte:** reexecutar a página não altera `replay_runs.cursor` (DEC-015; CA-019).
3. **Determinismo:** a mesma preparação e os mesmos instantes reais produzem as mesmas liberações;
   o relógio é injetado nos testes.
4. **Append-only:** preparações, séries e transições não são editadas nem apagadas (gatilhos nas
   tabelas `hydraulic_*` e `replay_transitions`, cap. 2 §2.6.5). Uma liberação registrada só recebe
   depois `ingested_at` e `analyzed_at` (o `aquagraph_worker` só tem UPDATE nessas colunas), e uma
   execução terminal não volta a mudar de estado.
5. **Instantes distintos:** `simulated_at`, `available_at`, `ingested_at` e `analyzed_at` nunca se
   confundem; ausência de processamento fica `null`.
6. **Proveniência:** toda a série é `simulado` (motor WNTR/EPANET, ancorada no hash da Net3); datas
   simuladas são demonstrativas (`temporal_origin = demonstracao_sintetica`) e nunca são apresentadas
   como medição real.
7. **Sem coerção:** pressões e vazões negativas são preservadas; velocidade de bomba fica vazia, nunca zero.
8. **Repetição não é observação nova:** uma segunda execução sobre a mesma preparação tem ID próprio
   e não é contada como observação independente (CA-052).

## 8. Estados de erro

| Situação | Tratamento |
|---|---|
| `.inp` ausente ou WNTR incompatível | Validação e preparação falham explicitamente e gravam manifesto de erro; nada é declarado executado (CA-017, CA-021) |
| Diretório de saída já existente | Utilitário recusa com saída 2, sem escrever nada e sem executar `--acquire`; nenhuma evidência é sobrescrita (TNET3-06) |
| Preparação com `status ≠ passed`, hash ou contagem divergente | Importação recusada, rollback total |
| Reimportação do mesmo ID | Recusada: "preparação já registrada (append-only)", sem efeito (CA-040) |
| Partida com preparação inválida | A execução nasce em `falhou`, com `erro` |
| Três ticks seguidos com falha | `falhou`; recuperação por nova execução com novo ID |
| Amostra liberada incompleta | `falhou` por falha de dados — distinta de ausência de anomalia (CA-042) |
| Relógio real que recua | Evento registrado e tick pulado; não leva a `falhou` |
| Worker parado | Cursor não avança; ao religar, alcança o índice devido de forma contígua (`count(releases) = cursor + 1`); a faixa mostra processamento indisponível (CA-041, CA-042) |
| Segundo `iniciar` com execução ativa | Recusado pelo índice único parcial de `replay_runs` |

## 9. Critérios de aceite

| ID | Dado / Quando / Então (resumo de `docs/validacao.md`) | Verificação prevista | Tarefas | Marco |
|---|---|---|---|---|
| **CA-019** | Dada uma sequência fixa com ID de reprodução, cenário, versão, instante e cursor, quando agendador e worker processam as janelas devidas, as amostras são liberadas em ordem e sem duplicação, a Tela 1 mostra só a posição liberada e nenhum refresh executa simulação | `test_replay_clock.py` (existente), `test_replay_service.py`, `test_pg_replay_views.py`, `test_e2e_replay_pg.py`, `test_ui_replay_bar.py`, `test_ui_tela1.py` | TNET3-04, TNET3-07…TNET3-10, TOP-06, TOP-07, TUI-04 → TVAL-01, TVAL-02 | M2 (backend), M5 (completo) |
| **CA-021** | Dado o `.inp` Net3, quando a preparação é executada, origem, versão/commit, data, hash, licença, unidades, elementos, padrões, controles, duração, passos, parâmetros e falhas são registrados; sem arquivo ou WNTR compatível, a execução fica bloqueada | `test_hydraulic_preparation.py` (existente), `test_replay_preparacao.py` (preparação registrada com hash da rede, hash do manifesto, contagens e proveniência) | TNET3-01, TNET3-03, TNET3-08 → TNET3-08 | M1 |
| CA-017 | Experimento Net3 registra origem/hash, unidades, contagens, condições, parâmetros, semente, versão do motor, alterações e falhas; sem o arquivo, fica bloqueado | `test_net3_experiment_manifest.py`, `test_simulation_task.py` | TNET3-01, T05-02, T05-10 → TNET3-02 | M8 |
| CA-040 (preparação) | Reimportar a mesma preparação não duplica nada | `test_replay_preparacao.py` | TNET3-08 | M1 |
| CA-041 (replay) | Reiniciar o worker preserva o cursor e alcança o devido sem lacuna nem duplicação | `test_e2e_replay_pg.py` | TNET3-09, TOP-06 → TVAL-01 | M2 |
| CA-051 | Fonte simulada opera no servidor sem o notebook e sinaliza o esgotamento (`concluida`, sem reinício automático) | `test_ui_replay_bar.py`, `test_e2e_replay_pg.py` | TNET3-10, TUI-04 | M2, M5 |
| CA-052 | Nova reprodução exige novo ID e não conta como observação independente | `test_replay_service.py`, `test_simulation_isolation.py` | TNET3-09, T05-09 → TVAL-03 | M2, M10 |

Todo teste que verifica um desses CAs é anotado com `@rastreia` (`tests/apoio.py`); testes de banco
rodam no `aquagraph_test` e, no fechamento de marco, com `AQUAGRAPH_EXIGIR_PG=1`, sem pulos (DEC-026).

## 10. Fora do escopo

- Telemetria real, sensores acústicos e dados de concessionária (Etapa C; PND-004, PND-007).
- Recalcular a hidráulica por consulta da UI ou por tick; injetar eventos de vazamento na fonte da
  Tela 1 (os eventos da F10 ficam fora do replay — DEC-049).
- Mudança de velocidade, salto no tempo, reinício automático ou "reiniciar" a mesma execução.
- Mais de uma reprodução ativa ao mesmo tempo.
- Implantação na VPS (DEC-053): só a execução local com o PostgreSQL de desenvolvimento.

## 11. Pendências e questões abertas

- **PND-017**: com a TNET3-10, a persistência e a validação do replay no PostgreSQL (TNET3-07…TNET3-10) estão
  implementadas e verificadas; o registro formal do fechamento em `docs/pendencias.md` e no contrato do replay
  fica para um passo documental autorizado (`PROJECT_STATE.md` §6).
- DEC-041, DEC-042 e DEC-043 são provisórias (PND-020); uma rejeição do PO é tratada pelo mapa de
  reversão do `PROJECT_STATE.md` §9.
- O painel do operador do cap. 4 §4.6.7 lista `Iniciar`, `Pausar` e `Retomar`; o `encerrar` da
  DEC-042 fica garantido pela CLI e a presença do botão é decidida na TUI-04.
- O tipo de tarefa `liberacao_replay`/`controle_replay` entra no contrato §5.4 só na TOP-01 (DEC-032, grupo m).
  Aplicado na TOP-01: §5.4/§5.5 em "v2 aplicada (TOP-01)", fila `analytical_tasks` (revisão
  `0002_tarefas_artefatos`) e a ponte no `ReplayService` — `pedir` registra o `controle_replay` (chave
  `controle:{id}:{acao}:{revision}`) e `registrar_liberacoes_devidas` registra a `liberacao_replay` devida (chave
  `replay:{id}:{indice_devido}`), sem gravar nada no replay. Quem executa as tarefas é o worker (TOP-06).
