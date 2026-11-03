"""replay_temporal — referência hidráulica, reprodução temporal, views não-futuro e grants (TNET3-07).

Revisão 0001 (revisa: nenhuma), criada em 2026-11-02 22:52:42 por
`python -B -m alembic -c alembic.ini revision -m replay_temporal --rev-id 0001` e escrita à mão.

Fonte: `docs/plano/02-arquitetura.md` §2.6.2 (DDL), §2.6.4 (privilégios por papel), §2.6.5 (gatilhos
append-only) e §2.6.6 (estratégia); `contracts/replay-temporal.md` v2; DEC-041 (itens 1, 4 e 7) e
DEC-030 (item 5: `id_canonico`).

- 7 tabelas: `hydraulic_preparations`, `hydraulic_samples`, `hydraulic_node_results`,
  `hydraulic_link_results` (append-only, IDs nativos), `replay_runs` (6 estados, com `encerrada` da v2;
  índice único parcial "uma reprodução ativa"), `replay_releases` e `replay_transitions` (append-only).
- Função imutável `id_canonico(tipo, nativo)` (DEC-030): prefixo do tipo WNTR + ID nativo; tipo
  desconhecido → NULL. As views expõem o ID canônico sem depender da `network_elements` (0003).
- Views operacionais com `security_barrier` (`v_replay_estado`, `v_replay_ativo`, `v_amostras_liberadas`,
  `v_resultados_nos_liberados`, `v_resultados_ligacoes_liberados`): as de resultados atravessam
  `replay_releases` e filtram `sample_index <= cursor` (defesa redundante). Rodam com os direitos do dono.
- Gatilhos append-only (`impedir_alteracao`) nas `hydraulic_*` e em `replay_transitions`: UPDATE, DELETE
  e TRUNCATE rejeitados.
- Grants (cap. 2 §2.6.4): `aquagraph_app` só lê as views (nenhum privilégio nas tabelas-base);
  `aquagraph_worker` lê `hydraulic_*`, escreve `replay_runs`/`replay_transitions` e só atualiza
  `ingested_at`/`analyzed_at` em `replay_releases`; `aquagraph_prep` lê e insere em `hydraulic_*`.
  USAGE no schema corrente por `format('%I', current_schema())`.

Regras (TOP-05; DEC-027, item 1; cap. 2 §2.6.6):
- escrita à mão, sem autogenerate: tabelas, views, gatilhos e grants por `op.execute` com SQL explícito;
- o SQL NÃO qualifica o schema (vem do search_path definido pelo migrations/env.py); os grants do schema
  usam `format('%I', current_schema())`;
- ao criar ou alterar tabela, atualizar src/persistence/postgres/tabelas.py no mesmo commit
  (o test_pg_migracoes compara as duas);
- revisão aplicada nunca é editada: a correção é uma revisão nova. `downgrade` só serve ao desenvolvimento.
"""
from typing import Sequence, Union

from alembic import op


revision: str = '0001'
down_revision: Union[str, Sequence[str], None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


PAPEIS = "aquagraph_app, aquagraph_worker, aquagraph_prep"
TABELAS_APPEND_ONLY = (
    "hydraulic_preparations", "hydraulic_samples", "hydraulic_node_results", "hydraulic_link_results",
    "replay_transitions",
)
VIEWS = (
    "v_replay_estado", "v_replay_ativo", "v_amostras_liberadas", "v_resultados_nos_liberados",
    "v_resultados_ligacoes_liberados",
)

# Observação: `op.execute` recebe texto que o SQLAlchemy trata como `text()`; por isso nenhum comando
# abaixo tem dois-pontos seguidos de letra (seria lido como parâmetro). Os casts usam CAST(... AS ...).

TABELAS = (
    """
    CREATE TABLE hydraulic_preparations (
      id               text PRIMARY KEY,
      scenario_id      text NOT NULL,
      network_sha256   char(64) NOT NULL,
      manifest_sha256  char(64) NOT NULL UNIQUE,
      simulated_start  timestamptz NOT NULL,
      sample_step_s    integer NOT NULL CHECK (sample_step_s = 3600),
      sample_count     integer NOT NULL CHECK (sample_count > 0),
      source           text NOT NULL CHECK (source = 'simulado'),
      contract_version integer NOT NULL,
      manifest         jsonb NOT NULL,
      created_at       timestamptz NOT NULL DEFAULT now()
    )""",
    """
    CREATE TABLE hydraulic_samples (
      preparation_id text NOT NULL REFERENCES hydraulic_preparations,
      sample_index   integer NOT NULL CHECK (sample_index >= 0),
      elapsed_s      integer NOT NULL CHECK (elapsed_s >= 0),
      simulated_at   timestamptz NOT NULL,
      PRIMARY KEY (preparation_id, sample_index)
    )""",
    """
    CREATE TABLE hydraulic_node_results (
      preparation_id      text NOT NULL,
      sample_index        integer NOT NULL,
      node_id             text NOT NULL,
      node_type           text NOT NULL CHECK (node_type IN ('Junction', 'Reservoir', 'Tank')),
      pressao_mca         double precision NOT NULL,
      carga_hidraulica_m  double precision NOT NULL,
      demanda_ls          double precision NOT NULL,
      qualidade_trace_pct double precision NOT NULL,
      PRIMARY KEY (preparation_id, sample_index, node_id),
      FOREIGN KEY (preparation_id, sample_index) REFERENCES hydraulic_samples
    )""",
    "CREATE INDEX hydraulic_node_results_no ON hydraulic_node_results (preparation_id, node_id, sample_index)",
    """
    CREATE TABLE hydraulic_link_results (
      preparation_id text NOT NULL,
      sample_index   integer NOT NULL,
      link_id        text NOT NULL,
      link_type      text NOT NULL CHECK (link_type IN ('Pipe', 'Pump', 'Valve')),
      no_montante_id text NOT NULL,
      no_jusante_id  text NOT NULL,
      vazao_ls       double precision NOT NULL,
      velocidade_ms  double precision,
      perda_carga_m  double precision NOT NULL,
      estado_codigo  smallint NOT NULL,
      CHECK (link_type <> 'Pump' OR velocidade_ms IS NULL),
      PRIMARY KEY (preparation_id, sample_index, link_id),
      FOREIGN KEY (preparation_id, sample_index) REFERENCES hydraulic_samples
    )""",
    "CREATE INDEX hydraulic_link_results_lig ON hydraulic_link_results (preparation_id, link_id, sample_index)",
    """
    CREATE TABLE replay_runs (
      id                text PRIMARY KEY,
      preparation_id    text NOT NULL REFERENCES hydraulic_preparations,
      state             text NOT NULL
                        CHECK (state IN ('pendente', 'executando', 'pausada', 'concluida', 'encerrada', 'falhou')),
      started_at        timestamptz,
      last_real_at      timestamptz,
      active_elapsed_us bigint NOT NULL DEFAULT 0 CHECK (active_elapsed_us >= 0),
      cursor            integer NOT NULL DEFAULT -1 CHECK (cursor >= -1),
      acceleration      integer NOT NULL DEFAULT 60 CHECK (acceleration = 60),
      poll_interval_s   integer NOT NULL DEFAULT 1 CHECK (poll_interval_s = 1),
      revision          bigint NOT NULL DEFAULT 0,
      erro              text,
      created_at        timestamptz NOT NULL DEFAULT now(),
      UNIQUE (id, preparation_id)
    )""",
    # Uma reprodução compartilhada ativa por vez (v2; DEC-042, item 4).
    """
    CREATE UNIQUE INDEX replay_runs_um_ativo ON replay_runs ((true))
      WHERE state IN ('pendente', 'executando', 'pausada')""",
    """
    CREATE TABLE replay_releases (
      replay_id      text NOT NULL,
      sample_index   integer NOT NULL,
      preparation_id text NOT NULL,
      available_at   timestamptz NOT NULL,
      ingested_at    timestamptz,
      analyzed_at    timestamptz,
      PRIMARY KEY (replay_id, sample_index),
      FOREIGN KEY (replay_id, preparation_id) REFERENCES replay_runs (id, preparation_id),
      FOREIGN KEY (preparation_id, sample_index) REFERENCES hydraulic_samples
    )""",
    # Comandos do operador: tarefas 'controle_replay' em analytical_tasks (0002; DEC-042); sem tabela própria.
    """
    CREATE TABLE replay_transitions (
      replay_id text NOT NULL REFERENCES replay_runs,
      revision  bigint NOT NULL,
      de        text,
      para      text NOT NULL,
      em        timestamptz NOT NULL,
      motivo    text NOT NULL,
      PRIMARY KEY (replay_id, revision)
    )""",
)

FUNCOES = (
    # DEC-030: ID canônico = prefixo do tipo WNTR + '-' + ID nativo; tipo desconhecido → NULL (falha visível).
    """
    CREATE FUNCTION id_canonico(tipo text, nativo text) RETURNS text
    LANGUAGE sql IMMUTABLE STRICT PARALLEL SAFE AS $$
      SELECT CASE tipo
        WHEN 'Junction' THEN 'N-' WHEN 'Tank' THEN 'TQ-' WHEN 'Reservoir' THEN 'RSV-'
        WHEN 'Pipe' THEN 'T-' WHEN 'Pump' THEN 'B-' WHEN 'Valve' THEN 'V-' END || nativo
    $$""",
    # cap. 2 §2.6.5: reutilizada pelas tabelas append-only das revisões seguintes.
    """
    CREATE FUNCTION impedir_alteracao() RETURNS trigger LANGUAGE plpgsql AS $$
    BEGIN
      RAISE EXCEPTION 'tabela % é append-only: % não permitido', TG_TABLE_NAME, TG_OP;
    END $$""",
)

VIEWS_SQL = (
    """
    CREATE VIEW v_replay_estado WITH (security_barrier) AS
    SELECT r.id AS replay_id, r.preparation_id, p.scenario_id, p.network_sha256 AS rede_versao,
           r.state, r.cursor, p.sample_count, r.started_at, r.last_real_at, r.revision, r.erro,
           s.simulated_at AS instante_simulado_cursor
    FROM replay_runs r
    JOIN hydraulic_preparations p ON p.id = r.preparation_id
    LEFT JOIN hydraulic_samples s ON s.preparation_id = r.preparation_id AND s.sample_index = r.cursor""",
    """
    CREATE VIEW v_replay_ativo WITH (security_barrier) AS
    SELECT * FROM v_replay_estado
    ORDER BY (state IN ('executando', 'pausada')) DESC, started_at DESC NULLS LAST
    LIMIT 1""",
    """
    CREATE VIEW v_amostras_liberadas WITH (security_barrier) AS
    SELECT l.replay_id, l.sample_index, s.elapsed_s, s.simulated_at, l.available_at, l.ingested_at, l.analyzed_at
    FROM replay_releases l
    JOIN replay_runs r ON r.id = l.replay_id AND l.sample_index <= r.cursor
    JOIN hydraulic_samples s ON s.preparation_id = l.preparation_id AND s.sample_index = l.sample_index""",
    """
    CREATE VIEW v_resultados_nos_liberados WITH (security_barrier) AS
    SELECT l.replay_id, l.sample_index, s.simulated_at,
           id_canonico(n.node_type, n.node_id) AS no_id, n.node_id AS no_id_nativo, n.node_type,
           n.pressao_mca, n.carga_hidraulica_m, n.demanda_ls, n.qualidade_trace_pct
    FROM replay_releases l
    JOIN replay_runs r ON r.id = l.replay_id AND l.sample_index <= r.cursor
    JOIN hydraulic_samples s ON s.preparation_id = l.preparation_id AND s.sample_index = l.sample_index
    JOIN hydraulic_node_results n ON n.preparation_id = l.preparation_id AND n.sample_index = l.sample_index""",
    """
    CREATE VIEW v_resultados_ligacoes_liberados WITH (security_barrier) AS
    SELECT l.replay_id, l.sample_index, s.simulated_at,
           id_canonico(k.link_type, k.link_id) AS ligacao_id, k.link_id AS ligacao_id_nativo, k.link_type,
           k.no_montante_id AS no_montante_id_nativo, k.no_jusante_id AS no_jusante_id_nativo,
           k.vazao_ls, k.velocidade_ms, k.perda_carga_m, k.estado_codigo
    FROM replay_releases l
    JOIN replay_runs r ON r.id = l.replay_id AND l.sample_index <= r.cursor
    JOIN hydraulic_samples s ON s.preparation_id = l.preparation_id AND s.sample_index = l.sample_index
    JOIN hydraulic_link_results k ON k.preparation_id = l.preparation_id AND k.sample_index = l.sample_index""",
)

GRANTS = (
    """
    DO $$
    BEGIN
      EXECUTE format('GRANT USAGE ON SCHEMA %I TO aquagraph_app, aquagraph_worker, aquagraph_prep',
                     current_schema());
    END $$""",
    "GRANT SELECT ON hydraulic_preparations, hydraulic_samples, hydraulic_node_results, hydraulic_link_results "
    "TO aquagraph_worker",
    "GRANT SELECT, INSERT ON hydraulic_preparations, hydraulic_samples, hydraulic_node_results, "
    "hydraulic_link_results TO aquagraph_prep",
    "GRANT SELECT, INSERT, UPDATE ON replay_runs TO aquagraph_worker",
    "GRANT SELECT, INSERT, UPDATE (ingested_at, analyzed_at) ON replay_releases TO aquagraph_worker",
    "GRANT SELECT, INSERT ON replay_transitions TO aquagraph_worker",
    f"GRANT SELECT ON {', '.join(VIEWS)} TO {PAPEIS}",
    f"GRANT EXECUTE ON FUNCTION id_canonico(text, text) TO {PAPEIS}",
)


def gatilhos_append_only(tabela: str) -> tuple[str, str]:
    return (
        f"CREATE TRIGGER {tabela}_sem_update_delete BEFORE UPDATE OR DELETE ON {tabela} "
        "FOR EACH ROW EXECUTE FUNCTION impedir_alteracao()",
        f"CREATE TRIGGER {tabela}_sem_truncate BEFORE TRUNCATE ON {tabela} "
        "FOR EACH STATEMENT EXECUTE FUNCTION impedir_alteracao()",
    )


def upgrade() -> None:
    for comando in TABELAS + FUNCOES:
        op.execute(comando)
    for tabela in TABELAS_APPEND_ONLY:
        for comando in gatilhos_append_only(tabela):
            op.execute(comando)
    for comando in VIEWS_SQL + GRANTS:
        op.execute(comando)


def downgrade() -> None:
    for view in reversed(VIEWS):
        op.execute(f"DROP VIEW {view}")
    for tabela in ("replay_transitions", "replay_releases", "replay_runs", "hydraulic_link_results",
                   "hydraulic_node_results", "hydraulic_samples", "hydraulic_preparations"):
        op.execute(f"DROP TABLE {tabela}")
    op.execute("DROP FUNCTION impedir_alteracao()")
    op.execute("DROP FUNCTION id_canonico(text, text)")
    op.execute("""
    DO $$
    BEGIN
      EXECUTE format('REVOKE USAGE ON SCHEMA %I FROM aquagraph_app, aquagraph_worker, aquagraph_prep',
                     current_schema());
    END $$""")
