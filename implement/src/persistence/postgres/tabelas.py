"""TOP-05 (cap. 2 §2.6.6, item 8; DEC-027, itens 1 e 2): espelho das migrações em `sa.Table` (SQLAlchemy Core).

As revisões Alembic (`implement/migrations/versions/`) são a fonte do esquema; este módulo só as
espelha, para os repositórios montarem consultas com o SQLAlchemy Core (sem ORM). O `test_pg_migracoes`
aplica as migrações num schema temporário do `aquagraph_test` e compara, tabela a tabela, as colunas
(nome, tipo, nulabilidade) e a chave primária do banco com as `sa.Table` daqui: uma revisão que cria
ou altera tabela atualiza este arquivo no mesmo commit.

As tabelas não levam `schema=`: o schema vem do `search_path` da sessão (cap. 2 §2.6.1, item 2), o que
permite o schema temporário por classe de teste. A tabela de versão do Alembic (`alembic_version`) não
faz parte do espelho.

Espelhadas: as 7 tabelas da `0001_replay_temporal` (TNET3-07; cap. 2 §2.6.2; `contracts/replay-temporal.md`
v2) e as 4 da `0002_tarefas_artefatos` (TOP-01; cap. 2 §2.6.3; `contracts/README.md` §5.4/§5.5 v2). As
restrições CHECK, os índices, as views, a função `id_canonico`, os gatilhos append-only e os grants ficam só
nas revisões: o espelho cobre colunas, nulabilidade, padrões do servidor e chaves.
"""

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


TABELA_VERSAO_ALEMBIC = "alembic_version"

metadata = sa.MetaData()

_AGORA = sa.text("now()")


# --------------------------------------------------------------------------------------------------
# 0001_replay_temporal (TNET3-07): referência hidráulica (append-only; IDs nativos — DEC-030, item 5)

hydraulic_preparations = sa.Table(
    "hydraulic_preparations", metadata,
    sa.Column("id", sa.Text, primary_key=True),                       # manifest.id (net3-preparation-<uuid>)
    sa.Column("scenario_id", sa.Text, nullable=False),
    sa.Column("network_sha256", sa.CHAR(64), nullable=False),
    sa.Column("manifest_sha256", sa.CHAR(64), nullable=False, unique=True),   # bytes LF versionados (DEC-041)
    sa.Column("simulated_start", sa.DateTime(timezone=True), nullable=False),
    sa.Column("sample_step_s", sa.Integer, nullable=False),
    sa.Column("sample_count", sa.Integer, nullable=False),
    sa.Column("source", sa.Text, nullable=False),
    sa.Column("contract_version", sa.Integer, nullable=False),
    sa.Column("manifest", postgresql.JSONB, nullable=False),
    sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=_AGORA),
)

hydraulic_samples = sa.Table(
    "hydraulic_samples", metadata,
    sa.Column("preparation_id", sa.Text, sa.ForeignKey("hydraulic_preparations.id"), primary_key=True),
    sa.Column("sample_index", sa.Integer, primary_key=True),
    sa.Column("elapsed_s", sa.Integer, nullable=False),
    sa.Column("simulated_at", sa.DateTime(timezone=True), nullable=False),
)

hydraulic_node_results = sa.Table(
    "hydraulic_node_results", metadata,
    sa.Column("preparation_id", sa.Text, primary_key=True),
    sa.Column("sample_index", sa.Integer, primary_key=True),
    sa.Column("node_id", sa.Text, primary_key=True),
    sa.Column("node_type", sa.Text, nullable=False),
    sa.Column("pressao_mca", sa.Double, nullable=False),               # negativas preservadas
    sa.Column("carga_hidraulica_m", sa.Double, nullable=False),
    sa.Column("demanda_ls", sa.Double, nullable=False),
    sa.Column("qualidade_trace_pct", sa.Double, nullable=False),
    sa.ForeignKeyConstraint(["preparation_id", "sample_index"],
                            ["hydraulic_samples.preparation_id", "hydraulic_samples.sample_index"]),
)

hydraulic_link_results = sa.Table(
    "hydraulic_link_results", metadata,
    sa.Column("preparation_id", sa.Text, primary_key=True),
    sa.Column("sample_index", sa.Integer, primary_key=True),
    sa.Column("link_id", sa.Text, primary_key=True),
    sa.Column("link_type", sa.Text, nullable=False),
    sa.Column("no_montante_id", sa.Text, nullable=False),
    sa.Column("no_jusante_id", sa.Text, nullable=False),
    sa.Column("vazao_ls", sa.Double, nullable=False),
    sa.Column("velocidade_ms", sa.Double),                             # bomba: NULL, nunca zero
    sa.Column("perda_carga_m", sa.Double, nullable=False),
    sa.Column("estado_codigo", sa.SmallInteger, nullable=False),
    sa.ForeignKeyConstraint(["preparation_id", "sample_index"],
                            ["hydraulic_samples.preparation_id", "hydraulic_samples.sample_index"]),
)


# --------------------------------------------------------------------------------------------------
# 0001_replay_temporal (TNET3-07): reprodução temporal

replay_runs = sa.Table(
    "replay_runs", metadata,
    sa.Column("id", sa.Text, primary_key=True),
    sa.Column("preparation_id", sa.Text, sa.ForeignKey("hydraulic_preparations.id"), nullable=False),
    sa.Column("state", sa.Text, nullable=False),                      # 6 estados (v2: + 'encerrada')
    sa.Column("started_at", sa.DateTime(timezone=True)),
    sa.Column("last_real_at", sa.DateTime(timezone=True)),
    sa.Column("active_elapsed_us", sa.BigInteger, nullable=False, server_default=sa.text("0")),
    sa.Column("cursor", sa.Integer, nullable=False, server_default=sa.text("-1")),
    sa.Column("acceleration", sa.Integer, nullable=False, server_default=sa.text("60")),
    sa.Column("poll_interval_s", sa.Integer, nullable=False, server_default=sa.text("1")),
    sa.Column("revision", sa.BigInteger, nullable=False, server_default=sa.text("0")),
    sa.Column("erro", sa.Text),
    sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=_AGORA),
    sa.UniqueConstraint("id", "preparation_id"),
)

replay_releases = sa.Table(
    "replay_releases", metadata,
    sa.Column("replay_id", sa.Text, primary_key=True),
    sa.Column("sample_index", sa.Integer, primary_key=True),
    sa.Column("preparation_id", sa.Text, nullable=False),
    sa.Column("available_at", sa.DateTime(timezone=True), nullable=False),
    sa.Column("ingested_at", sa.DateTime(timezone=True)),
    sa.Column("analyzed_at", sa.DateTime(timezone=True)),
    sa.ForeignKeyConstraint(["replay_id", "preparation_id"], ["replay_runs.id", "replay_runs.preparation_id"]),
    sa.ForeignKeyConstraint(["preparation_id", "sample_index"],
                            ["hydraulic_samples.preparation_id", "hydraulic_samples.sample_index"]),
)

replay_transitions = sa.Table(
    "replay_transitions", metadata,
    sa.Column("replay_id", sa.Text, sa.ForeignKey("replay_runs.id"), primary_key=True),
    sa.Column("revision", sa.BigInteger, primary_key=True),
    sa.Column("de", sa.Text),
    sa.Column("para", sa.Text, nullable=False),
    sa.Column("em", sa.DateTime(timezone=True), nullable=False),
    sa.Column("motivo", sa.Text, nullable=False),
)


# --------------------------------------------------------------------------------------------------
# 0002_tarefas_artefatos (TOP-01): fila persistente, eventos, artefatos e heartbeats (cap. 2 §2.6.3)

analytical_tasks = sa.Table(
    "analytical_tasks", metadata,
    sa.Column("id", sa.Text, primary_key=True),
    sa.Column("tipo", sa.Text, nullable=False),                        # contrato §5.4 v2 (10 tipos)
    sa.Column("origem", sa.Text, nullable=False),
    sa.Column("parametros", postgresql.JSONB, nullable=False),
    sa.Column("prioridade", sa.Integer, nullable=False),
    sa.Column("janela_id", sa.Text),
    sa.Column("chave_idempotencia", sa.Text, nullable=False, unique=True),
    sa.Column("estado", sa.Text, nullable=False),
    sa.Column("criada_em", sa.DateTime(timezone=True), nullable=False),
    sa.Column("iniciada_em", sa.DateTime(timezone=True)),
    sa.Column("concluida_em", sa.DateTime(timezone=True)),
    sa.Column("tentativas", sa.Integer, nullable=False),
    sa.Column("limite_tentativas", sa.Integer, nullable=False),
    sa.Column("proxima_tentativa_em", sa.DateTime(timezone=True)),
    sa.Column("executor_id", sa.Text),
    sa.Column("heartbeat_em", sa.DateTime(timezone=True)),
    sa.Column("rede_versao", sa.Text),
    sa.Column("modelo_versao", sa.Text),
    sa.Column("resultado_ref", sa.Text),
    sa.Column("artefato_ref", sa.Text),
    sa.Column("erro_resumido", sa.Text),
    sa.Column("log_ref", sa.Text),
    sa.Column("limite_execucao_s", sa.Integer),                        # fora do contrato (cap. 2 §2.6.3)
)

analytical_task_events = sa.Table(
    "analytical_task_events", metadata,
    sa.Column("tarefa_id", sa.Text, sa.ForeignKey("analytical_tasks.id"), primary_key=True),
    sa.Column("seq", sa.Integer, primary_key=True),
    sa.Column("de", sa.Text),
    sa.Column("para", sa.Text, nullable=False),
    sa.Column("em", sa.DateTime(timezone=True), nullable=False),
    sa.Column("executor_id", sa.Text),
    sa.Column("detalhe", sa.Text),
)

analysis_artifacts = sa.Table(
    "analysis_artifacts", metadata,
    sa.Column("id", sa.Text, primary_key=True),
    sa.Column("localizacao", sa.Text, nullable=False),
    sa.Column("versao", sa.Text, nullable=False),
    sa.Column("sha256", sa.CHAR(64), nullable=False),
    sa.Column("criado_em", sa.DateTime(timezone=True), nullable=False),
    sa.Column("origem", sa.Text, nullable=False),
    sa.Column("proveniencia", sa.Text, nullable=False),                # real | simulado | sintetico | ilustrativo
    sa.Column("execucao_id", sa.Text),
    sa.Column("rede_versao", sa.Text),
    sa.Column("modelo_versao", sa.Text),
    sa.Column("configuracao_versao", sa.Text),
    sa.UniqueConstraint("sha256", "localizacao"),
)

process_heartbeats = sa.Table(
    "process_heartbeats", metadata,
    sa.Column("componente", sa.Text, primary_key=True),
    sa.Column("instancia", sa.Text, primary_key=True),
    sa.Column("pid", sa.Integer, nullable=False),
    sa.Column("host", sa.Text, nullable=False),
    sa.Column("iniciado_em", sa.DateTime(timezone=True), nullable=False),
    sa.Column("visto_em", sa.DateTime(timezone=True), nullable=False),
    sa.Column("versao_codigo", sa.Text),
)
