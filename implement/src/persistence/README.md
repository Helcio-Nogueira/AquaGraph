# Persistência

## Portas e repositórios em memória — T00-18

- `ports.py`: portas (Protocolos) que serviços e tarefas usam; só biblioteca padrão. Hoje:
  `EntityRepository` (entidades contratuais com histórico append-only: `add` registra a versão 1,
  `append_version` acrescenta versões, `get`/`list_entities` devolvem a vigente, `history` lista
  todas), `VersaoEntidade`, `PreparationRepository` (TNET3-08, abaixo), `ReplayRepository` (TNET3-09, abaixo) e o agregado
  `Repositorios` com `transacao()`. As demais portas do cap. 2 §2.5.1 entram com a fatia que cria
  os tipos delas (tabela no topo de `ports.py`).
- O parâmetro `ate` de `get`/`list_entities` é o instante simulado do cursor (não-futuro), aplicado
  ao instante de referência do evento de cada tipo (`instante_referencia`, cap. 2 §2.5.1 e §2.6.3),
  e não ao instante de registro. Ele entra na TOP-08.b; até lá, `ate` diferente de None levanta
  `NotImplementedError`.
- `memory.py`: `RepositoriosMemoria`, a implementação do perfil `memoria` (testes e AppTest; não é
  persistência operacional — DEC-040). Usa o `DataStore` abaixo para a versão 1 (unicidade global
  de IDs), um log append-only para as versões, um `threading.RLock` no lugar do `FOR UPDATE` e um
  instantâneo restaurado quando o bloco de `transacao()` levanta exceção.
- A semântica é verificada pelo mixin `ContratoRepositorios` de `tests/test_repositorios_memoria.py`,
  que a TOP-08 também executa contra o PostgreSQL (`postgres/`); a da porta `PreparationRepository`, pelo
  mixin `ContratoPreparacoes` de `tests/test_replay_preparacao.py`, que roda contra a memória e, no
  `tests/test_pg_repositorios.py`, contra o PostgreSQL (TNET3-08).
- Quem escolhe a implementação é `src/bootstrap.py` (`criar_contexto`). Desde a TOP-06.d, o perfil `postgres`
  monta `RepositoriosPostgres` (preparações, replay, leitura do replay, fila e artefatos sobre um engine do
  processo, com o papel e o `application_name` dele); `entidades` e `transacao()` levantam `NotImplementedError`
  até a TOP-08.

```powershell
python -B -m unittest discover -s tests -p test_repositorios_memoria.py -v
```

## Conexão PostgreSQL — TOP-04

- `postgres/engine.py`: `criar_engine(banco)` monta o engine SQLAlchemy **Core** (`postgresql+psycopg`,
  sem ORM; DEC-027) a partir da `ConfiguracaoBanco` de `src/config.py`. A URL não tem senha: a libpq
  lê o arquivo de senhas dos processos (`pgpassfile`; `pgpass-processos.conf`), e o `pgpass.conf` do
  setup, com a senha do superusuário, é recusado (DEC-026, item 4).
- Com pool: `pool_size`/`max_overflow` da configuração, `pool_pre_ping=True` e `pool_recycle=1800`;
  com `sem_pool` (perfil `teste`, ferramentas): `NullPool`, e quem cria chama `engine.dispose()`.
  Orçamento de conexões em `implement/tools/POSTGRES-DEV.md` (DEC-026, item 6).
- Sessão com `search_path` = schema configurado e `TimeZone=UTC`; `papel` configurado vira
  `SET ROLE` no evento `connect`, confirmado com COMMIT (cap. 2 §2.6.4).
- `pg_disponivel(banco)` / `diagnosticar_conexao(banco)`: uma tentativa com timeout curto; nunca
  liga o servidor (DEC-026, item 3).
- Desde a TOP-05 há papéis NOLOGIN e `aquagraph_test` (abaixo), mas ainda não há repositórios
  PostgreSQL: o perfil `postgres` do `bootstrap.py` ficou recusado até a TOP-06.d (ver acima).

```powershell
$env:AQUAGRAPH_EXIGIR_PG = "1"; python -B -m unittest discover -s tests -p test_pg_conexao.py -v
```

## Migrações e espelho das tabelas — TOP-05

- Migrações Alembic 1.20.1 em `implement/migrations/` (`alembic.ini` na raiz de `implement/`), escritas
  à mão com SQL explícito (`op.execute`), sem `autogenerate` (DEC-027, item 1; cap. 2 §2.6.6). O
  `env.py` conecta pelo `criar_engine` como o dono (`AQUAGRAPH_DB_USUARIO` do ambiente ou do `.env`;
  `aquagraph_dev` só quando nenhum dos dois o define — REV-M1), sem `SET ROLE`, cria o schema antes da
  tabela de versão e aceita `-x schema=<nome>`.
- `postgres/tabelas.py`: `metadata` com as `sa.Table` que espelham as revisões, sem `schema=` (o
  schema vem do `search_path`). Vazio na TOP-05; desde a TNET3-07, as 7 tabelas da 0001; cada revisão que cria ou altera tabela o atualiza
  no mesmo commit, e o `test_pg_migracoes` compara colunas e chave primária com o banco.
- Papéis NOLOGIN (`aquagraph_app`, `aquagraph_worker`, `aquagraph_prep`) e o banco `aquagraph_test`
  vêm de `tools/db_bootstrap.py`; o login `aquagraph_app_login` e o `pgpass-processos.conf`, de
  `tools/postgres_dev.ps1 -Action PrepararAcessos` (`implement/tools/POSTGRES-DEV.md`).
- Testes de banco herdam `CasoPostgres` (`tests/apoio.py`): banco `aquagraph_test`, schema temporário
  por classe criado por `alembic upgrade head` e removido no fim, `NullPool` e `dispose()`.

```powershell
$env:AQUAGRAPH_EXIGIR_PG = "1"; python -B -m unittest discover -s tests -p test_pg_migracoes.py -v
```

## Esquema do replay — TNET3-07

- Revisão `migrations/versions/0001_replay_temporal.py` (DDL de `docs/plano/02-arquitetura.md` §2.6.2;
  `contracts/replay-temporal.md` v2; DEC-041): 7 tabelas (`hydraulic_preparations`, `hydraulic_samples`,
  `hydraulic_node_results`, `hydraulic_link_results`, `replay_runs`, `replay_releases`,
  `replay_transitions`), espelhadas em `postgres/tabelas.py`.
- Função imutável `id_canonico(tipo, nativo)` (DEC-030) e 5 views com `security_barrier`
  (`v_replay_estado`, `v_replay_ativo`, `v_amostras_liberadas`, `v_resultados_nos_liberados`,
  `v_resultados_ligacoes_liberados`); as de resultados filtram `sample_index <= cursor` e expõem o ID
  canônico ao lado do nativo.
- Gatilhos append-only (`impedir_alteracao`) nas `hydraulic_*` e em `replay_transitions`.
- Grants (cap. 2 §2.6.4): `aquagraph_app` só lê as views; `aquagraph_worker` lê as `hydraulic_*` e
  escreve o replay (em `replay_releases`, UPDATE só de `ingested_at`/`analyzed_at`); `aquagraph_prep`
  lê e insere nas `hydraulic_*`.
- Revisão `migrations/versions/0001a_replay_ativo_pendente.py` (REV-M1): `v_replay_ativo` devolve a
  execução ativa (`pendente`, `executando` ou `pausada`; no máximo uma, pelo índice `replay_runs_um_ativo`)
  e, sem ativa, a mais recente por `COALESCE(started_at, created_at)`, com desempate por `created_at` e
  ID. Na 0001, a `pendente` (sem `started_at`) ficava atrás de execuções antigas já terminadas. O nome
  0001a preserva a 0002 da TOP-01, que passa a revisar a 0001a.
- A importação das `hydraulic_*` é da TNET3-08 (abaixo); a escrita do replay, da TNET3-09 (abaixo); as
  consultas restritas ao cursor, da TNET3-10.

```powershell
$env:AQUAGRAPH_EXIGIR_PG = "1"; python -B -m unittest discover -s tests -p test_pg_replay_views.py -v
```

## Importação da preparação — TNET3-08

- `ports.py`: `PreparationRepository` (`importar`, `obter`) e o atributo `preparacoes` de `Repositorios`.
  A entrada é a `PreparacaoValidada` de `src/replay/preparacao.py` (`carregar_preparacao`: status
  `passed`, SHA-256 de cada arquivo do manifesto, hash da rede, contagens e índices contíguos;
  `manifest_sha256` = SHA-256 dos bytes LF do manifesto, calculado em memória — DEC-041, item 5).
- `postgres/replay.py`: `PreparacoesPostgres(engine)` — INSERT do cabeçalho e `COPY … FROM STDIN` das
  amostras, dos nós e das ligações numa **única transação**, com conferência das contagens antes do
  COMMIT. Reimportação (mesmo `id` ou mesmo `manifest_sha256`) → `PreparacaoJaRegistrada`, sem nenhum
  efeito (CA-040); outra restrição do banco (classe 23) ou valor recusado pelo tipo da coluna (classe 22,
  ex.: `estado_codigo` fora de `smallint`, `NaN` no `jsonb`; REV-M1) → `PreparacaoInvalida`. Só os
  comandos da importação passam por essa conversão: a abertura da conexão, com o `SET ROLE` do engine
  (papel inexistente → 22023, também classe 22), fica fora dela. Os demais erros do banco (permissão,
  conexão, `SET ROLE` que falha) sobem como estão; qualquer erro → rollback total.
  Duas importações concorrentes da mesma preparação produzem um único efeito (a segunda espera a chave e
  é recusada). Papel `aquagraph_prep`; `obter` devolve as linhas em ordem (índice, ID `COLLATE "C"`).
- `memory.py`: `PreparacoesMemoria` — mesma semântica, conferindo as restrições que a 0001 impõe às
  `hydraulic_*` antes de registrar (desde a REV-M1, também a faixa de `integer`/`smallint`, texto sem NUL
  e `manifest` representável em `jsonb`, como a validação de `carregar_preparacao`); desfeita pelo
  `transacao()`. O mixin `ContratoPreparacoes` cobre esses casos nas duas implementações.
- Ferramenta: `tools/importar_preparacao.py --preparacao data/prepared/net3/reference-v1` (usuário
  `aquagraph_dev` com `SET ROLE aquagraph_prep`, `NullPool`, padrões que não encobrem o `.env`; saída 0
  importada, 1 recusada, 2 erro de uso, configuração, banco indisponível, schema sem migração ou outro erro
  do banco — permissão negada, `SET ROLE` que falha, queda da conexão —, sempre com o JSON na última
  linha; REV-M1). Exige antes `python -B -m alembic -c alembic.ini upgrade head`
  no schema configurado.

```powershell
$env:AQUAGRAPH_EXIGIR_PG = "1"; python -B -m unittest discover -s tests -p "test_*preparacao*.py" -v
$env:AQUAGRAPH_EXIGIR_PG = "1"; python -B -m unittest discover -s tests -p test_pg_repositorios.py -v
```

## Escrita transacional do replay — TNET3-09

- `ports.py`: `ReplayRepository` (`criar`, `aplicar`, `obter`, `liberacoes`, `transicoes`, `em_execucao`), o tipo
  `Transicao` (transição pura do `ReplayClock`), as regras comuns `conferir_transicao` (liberações exatamente
  `cursor+1 … novo cursor`; o cursor nunca recua) e `tem_efeito` (só se grava o que libera amostras ou muda o
  estado) e o atributo `replay` de `Repositorios`. Os tipos ficam em `src/domain/replay.py` (`EstadoReproducao`,
  `AmostraLiberada`, `TransicaoReproducao` e as exceções). `marcar_ingerida`/`marcar_analisada` entram com a
  TNET3-12 e a F10; a leitura do Web App (`ReplayReadRepository`, views ≤ cursor), com a TNET3-10.
- `postgres/replay.py`: `ReplayPostgres(engine)`, papel `aquagraph_worker`. `aplicar` numa **única transação**:
  `SELECT … FOR UPDATE OF replay_runs`; `agora=None` → `clock_timestamp()` lido depois do bloqueio (relógio
  único, DEC-041, item 2); `ReplayClock.reidratar`; transição; INSERT das liberações (`available_at`), UPDATE
  de `replay_runs` condicionado à `revision` lida (`revision + 1`; senão `ConflitoRevisao`) e, se o estado
  mudou, INSERT em `replay_transitions`. Sem efeito, nada é gravado (tick repetido não duplica; a segunda de
  duas conexões concorrentes espera o bloqueio e não acrescenta nada). `criar`: `pendente` + transição de
  criação; ID repetido → `ReproducaoJaRegistrada` (CA-052), segunda ativa → `ReproducaoAtivaExistente`
  (índice `replay_runs_um_ativo`), preparação ausente → `PreparacaoNaoRegistrada`.
- `memory.py`: `ReplayMemoria` — mesma semântica; a trava única faz o papel do `FOR UPDATE`, tudo é montado
  antes da primeira escrita (nada fica pela metade) e o `transacao()` desfaz criação e liberações.
- Quem usa: `src/services/replay_service.py` (`ReplayService`: `criar`, `aplicar_controle`, `liberar`,
  `falhar`). O mixin `ContratoReplayService` de `tests/test_replay_service.py` roda contra a memória e, em
  `tests/test_pg_repositorios.py`, contra o PostgreSQL.

```powershell
python -B -m unittest discover -s tests -p test_replay_service.py -v
$env:AQUAGRAPH_EXIGIR_PG = "1"; python -B -m unittest discover -s tests -p test_pg_repositorios.py -k ReplayService -v
```

## Leitura restrita ao cursor — TNET3-10

A porta `ReplayReadRepository` (`ports.py`; cap. 2 §2.5.1 e §2.6.1, item 5; DEC-041, item 7; RNF-014) é a
leitura do replay para a UI e os serviços: **nada além do cursor é visível**, em três camadas.

1. **API:** não há método que alcance amostra não liberada. `ativo()`, `estado(id)`, `amostras_liberadas(id)`,
   `resultados_nos(id, indices=, nos=)` e `resultados_ligacoes(id, indices=, ligacoes=)` devolvem só índices
   `<= cursor`; um índice além do cursor pedido em `indices` simplesmente não aparece. `nos`/`ligacoes` filtram
   pelo **ID canônico** (DEC-030); `None` = sem filtro, sequência vazia = nada, texto solto = TypeError
   (`filtros_leitura`). Tipos de resultado: `ResultadoNoLiberado` e `ResultadoLigacaoLiberado`
   (`src/domain/replay.py`, as colunas das views).
2. **Views `security_barrier`:** `ReplayLeituraPostgres` (`postgres/replay.py`) consulta **só** `v_replay_estado`,
   `v_replay_ativo`, `v_amostras_liberadas`, `v_resultados_nos_liberados` e `v_resultados_ligacoes_liberados`
   (0001/0001a, sem revisão nova), que filtram `sample_index <= cursor` pelo JOIN com `replay_runs`.
3. **Privilégios:** o Web App lê pelo login `aquagraph_app_login`, sem nenhum privilégio nas tabelas-base; a
   porta funciona com ele porque só toca as views.

`ReplayLeituraMemoria` (`memory.py`) tem a mesma semântica (filtro do cursor também sobre as liberações, ID
canônico espelhando `id_canonico`, `ativo` na ordem de `v_replay_ativo`). `RepositoriosMemoria.replay_leitura`
a expõe; `Repositorios` (porta) ganhou o atributo `replay_leitura`.

`ReplayService.estado_ativo()` lê pela porta (`repos.replay_leitura.ativo()`): estado, cursor/`sample_count`,
`instante_simulado_cursor` (None antes do início) e a última atualização, `last_real_at` (instante real da
última gravação — liberação ou mudança de estado). Só consulta: não libera nem grava (refresh inerte, DEC-015).
O serviço aceita um `repos` só com `replay_leitura` (quem só consulta, como o Web App).

Testes: o mixin `ContratoReplayLeitura` (`tests/test_replay_service.py`) roda contra a memória e, em
`tests/test_pg_replay_views.py` (`ReplayLeituraPostgresTests`), contra o PostgreSQL — o worker escreve com
`aquagraph_worker` e a porta lê pelo login do Web App; `ReplayEsquemaTests` confere, sobre uma liberação plantada
além do cursor, que nem o repositório nem o serviço a devolvem.

```powershell
python -B -m unittest discover -s tests -p test_replay_service.py -v
$env:AQUAGRAPH_EXIGIR_PG = "1"; python -B -m unittest discover -s tests -p test_pg_replay_views.py -v
```

## Fila persistente e artefatos — TOP-01

`contracts/README.md` §5.4 (`AnalyticalTask`) e §5.5 (`AnalysisArtifact`) estão em **v2 aplicada (TOP-01)**
(DEC-032, grupos m e n): tipos `liberacao_replay`, `controle_replay` e `avaliacao_hipoteses`; proveniência dos
artefatos `real | simulado | sintetico | ilustrativo`. As dataclasses ficam em `src/domain/tarefas.py`, com a
máquina de estados em funções puras (`reivindicar`, `concluir`, `falhar`, `recuperar`, `cancelar`) que as duas
implementações aplicam sob bloqueio, gravando a tarefa e o evento juntos.

- **Esquema:** revisão `0002_tarefas_artefatos` (`down_revision = '0001a'`): `analytical_tasks` (campos do
  contrato + `limite_execucao_s`; CHECK dos enums e das invariantes de estado; UNIQUE `chave_idempotencia`;
  índices parciais da fila e da recuperação), `analytical_task_events` e `analysis_artifacts` (append-only por
  gatilho) e `process_heartbeats` (sinais de vida, TOP-15: abaixo). Espelho em `postgres/tabelas.py`.
- **`TaskRepository`** (`ports.py`): `enqueue` idempotente pela chave (`(existente, False)` sem efeito);
  `claim` atômico na ordem da fila (prioridade, antiguidade, ID; filtro de tipos; backoff respeitado);
  `heartbeat` só do dono; `complete`; `fail` (nova tentativa com backoff ou `falhou`); `recover_abandoned`
  (sem heartbeat há `prazo`: volta à fila ou, sem tentativas, `falhou`; CA-041); `cancel`; `get`;
  `list_recent`; `eventos`; `limite_execucao_s`. Entrega pelo menos uma vez: os efeitos são idempotentes.
- **`postgres/tarefas.py`:** `TarefasPostgres` — `INSERT … ON CONFLICT (chave_idempotencia) DO NOTHING
  RETURNING`; `SELECT … FOR UPDATE SKIP LOCKED` na reivindicação e na reconciliação (uma tarefa bloqueada por
  outra transação é pulada, sem espera); `FOR UPDATE` nas demais transições; uma transação curta por operação.
  `ArtefatosPostgres` — INSERT append-only; PK ou (`sha256`, `localizacao`) repetidos → `ArtefatoJaRegistrado`.
- **Privilégios (0002):** `aquagraph_app` registra e consulta tarefas (SELECT, INSERT; INSERT no evento) e não
  reivindica; `aquagraph_worker` opera a fila (SELECT, INSERT, UPDATE) e registra artefatos e heartbeats;
  `aquagraph_prep` registra (SELECT, INSERT).
- **`memory.py`:** `TarefasMemoria` e `ArtefatosMemoria` — mesma semântica; a trava única faz o papel do
  `FOR UPDATE [SKIP LOCKED]` e o `transacao()` desfaz tarefas, eventos e artefatos.
- Quem usa: `src/services/task_service.py` (`TaskService.enqueue`/`registrar`/`status`/`recent`/`eventos`),
  `src/services/replay_service.py` (`pedir` → `controle_replay`, chave `controle:{id}:{acao}:{revision}`;
  `registrar_liberacoes_devidas` → `liberacao_replay`, chave `replay:{id}:{indice_devido}`) e
  `tools/tarefa.py` (`enfileirar`, `estado`, `listar`). Worker e agendador: TOP-06.

Testes: os mixins `ContratoFilaTarefas`, `ContratoArtefatos` e `ContratoPonteReplay`
(`tests/test_task_queue.py`) rodam contra a memória e, em `tests/test_pg_task_queue.py`, contra o PostgreSQL,
que confere também `SKIP LOCKED`, registros simultâneos com a mesma chave, CHECKs, append-only, privilégios e a
ferramenta.

```powershell
python -B -m unittest discover -s tests -p test_task_queue.py -v
$env:AQUAGRAPH_EXIGIR_PG = "1"; python -B -m unittest discover -s tests -p test_pg_task_queue.py -v
```

## Sinais de vida dos processos — TOP-15

- **Porta `HeartbeatRepository`** (`ports.py`, atributo `heartbeats` de `Repositorios`): `beat(componente,
  instancia, agora, pid=, host=, iniciado_em=, versao_codigo=None)` registra ou atualiza o sinal do processo
  (`visto_em = agora`, relógio do processo que envia); `status()` devolve os `SinalProcesso` por
  `(componente, instancia)`. Valores inválidos (texto vazio, pid não positivo, instante sem timezone) → `ValueError`.
- **Esquema:** a tabela `process_heartbeats` é da `0002`; a revisão `0002a_status_sistema` cria a view
  `v_status_sistema` (as mesmas colunas, sem filtro) com SELECT para os três papéis. O Web App lê os sinais só por
  ela; a tabela-base continua só com os grants da 0002 (worker: SELECT, INSERT, UPDATE).
- **`postgres/tarefas.py`:** `HeartbeatsPostgres` — `beat` = `INSERT … ON CONFLICT (componente, instancia) DO
  UPDATE`; `status` lê `v_status_sistema`. **`memory.py`:** `HeartbeatsMemoria`, uma linha por chave, desfeita
  pelo `transacao()`. **`bootstrap.py`:** `RepositoriosPostgres.heartbeats`.
- Quem usa: o worker (passo 1 do `run_once`, a cada `heartbeat_s` = 5 s), o agendador (rotina `sinal_de_vida`,
  5 s) e `ReplayService.estado_operacional()` (limiar `[operacao] worker_sem_sinal_s` no serviço; CA-042).

Testes: o mixin `ContratoSinaisDeVida` (`tests/test_observabilidade.py`) roda contra a memória e contra o
PostgreSQL, que confere também a revisão `0002a`, os privilégios da view e o login do Web App lendo o estado
operacional sem acesso à tabela-base.

# DataStore — T01-09

Implementação in-memory em `data_store.py`, dependente somente dos modelos
da T01-01 e da biblioteca padrão. Os 13 tipos de entidade do contrato 2.1–2.13
são suportados; subestruturas são armazenadas dentro das entidades.

```python
from src.domain.models import Setor
from src.persistence.data_store import DataStore

store = DataStore()
# setor é uma instância Setor já validada pela integração:
# store.add(setor)
setor = store.get(Setor, "setor-alpha")  # None se ausente
setores = store.list_entities(Setor)    # [] quando vazio
```

## Semântica da API

- `add(entity) -> None`: insere cópia profunda e revalida invariantes locais
  do modelo. IDs duplicados, inclusive entre tipos ou reenvios idênticos,
  geram `ValueError` sem sobrescrever o registro existente.
- `get(tipo, id)`: retorna uma cópia da entidade ou `None`. ID não textual
  gera `TypeError`.
- `list_entities(tipo)`: retorna cópias em ordem de inserção.
- Tipos não suportados geram `TypeError`. Cada instância é independente.
- Cópias preservam desconhecidos como `None`, unidades, fonte, timestamps,
  dimensões de qualidade e valores sentinela. Não há preenchimento automático.
- Alterar uma entrada, uma consulta ou um cenário não altera registros internos.

## Limites e validação

A integração deverá validar referências, compatibilidade entre unidade de leitura
e sensor, metadados de importação e registros sem vínculo antes de publicar dados
no repositório. O DataStore não certifica essas condições contextuais.
Não há importação, resolução de conflitos, normalização, execução de cenários,
atualização/exclusão, gravação em disco, transações ou garantia de concorrência.
A rejeição de duplicatas não implementa o reprocessamento completo da F01.
Não foram alterados os contratos de entidades ou adicionadas dependências.

Verificação direcionada, a partir de `implement`:

```powershell
python -B -m unittest discover -s tests -p test_data_store.py -v
```

Os dados dos testes são sintéticos e não substituem mocks concretos nem validação
operacional. T01-02 a T01-05 e T01-10 não são implementadas nesta entrega.
