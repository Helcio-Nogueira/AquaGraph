"""tarefas_artefatos — fila persistente `AnalyticalTask`, eventos, metadados de artefato e heartbeats (TOP-01).

Revisão 0002 (revisa: 0001a), criada em 2026-11-03 01:51:03 por
`python -B -m alembic -c alembic.ini revision -m tarefas_artefatos --rev-id 0002` e escrita à mão.
`down_revision = '0001a'` (conferido: `ScriptDirectory.get_heads() == ['0002']`; PROJECT_STATE §6, "Revisão 0001a").

Fonte: `docs/plano/02-arquitetura.md` §2.2.2, §2.5.6, §2.6.3 (esquema), §2.6.4 (privilégios) e §2.6.5
(append-only); `contracts/README.md` §5.4 e §5.5 (v2 aplicada na TOP-01; DEC-032, grupos m e n); DEC-033;
DEC-041; DEC-042; DEC-044.

- `analytical_tasks`: colunas = campos do contrato §5.4 (v2), mais `limite_execucao_s` (cap. 2 §2.6.3).
  CHECK dos enums `tipo` (com `liberacao_replay`, `controle_replay` e `avaliacao_hipoteses`), `origem` e
  `estado`, e as invariantes de cada estado — as mesmas de `AnalyticalTask.__post_init__`
  (`src/domain/tarefas.py`). UNIQUE `chave_idempotencia` (registro idempotente por
  `INSERT … ON CONFLICT DO NOTHING`). Índices parciais da fila (`prioridade DESC, criada_em` nos estados
  reivindicáveis) e da recuperação (`heartbeat_em` em `executando`). Mutável: máquina de estados.
- `analytical_task_events`: PK `(tarefa_id, seq)`; uma linha por mudança de estado; append-only.
- `analysis_artifacts`: campos do contrato §5.5 (v2); `proveniencia` em `real/simulado/sintetico/ilustrativo`
  (DEC-033); UNIQUE `(sha256, localizacao)`; índice `(execucao_id)`; append-only.
- `process_heartbeats`: PK `(componente, instancia)`; mutável. Usada pela TOP-15 (`HeartbeatRepository`,
  `v_status_sistema`); criada aqui porque o cap. 2 §2.2.2 a põe nesta revisão.
- Gatilhos append-only (`impedir_alteracao`, da 0001) em `analytical_task_events` e `analysis_artifacts`.
- Grants (cap. 2 §2.6.4): `aquagraph_app` — SELECT e INSERT em `analytical_tasks` (pedidos; o `RETURNING` do
  enfileiramento exige SELECT) e INSERT em `analytical_task_events` (o evento de registro), nada nas demais;
  `aquagraph_worker` — SELECT, INSERT, UPDATE em `analytical_tasks` e `process_heartbeats`, SELECT e INSERT em
  `analytical_task_events` e `analysis_artifacts`; `aquagraph_prep` — SELECT e INSERT em `analytical_tasks`,
  `analytical_task_events`, `analysis_artifacts` e `process_heartbeats`. A restrição de quem registra
  `controle_replay` (só o modo operador, DEC-042) é da aplicação, não do banco. As views `v_tarefas` e
  `v_status_sistema` (cap. 2 §2.6.3) ficam para a TOP-15.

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


revision: str = '0002'
down_revision: Union[str, Sequence[str], None] = '0001a'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


TIPOS = ("ingestao", "deteccao", "localizacao", "priorizacao", "simulacao", "treinamento", "backup",
         "liberacao_replay", "controle_replay", "avaliacao_hipoteses")
ORIGENS = ("agendador", "interface", "assistente")
ESTADOS = ("pendente", "executando", "concluida", "falhou", "aguardando_nova_tentativa", "cancelada")
PROVENIENCIAS = ("real", "simulado", "sintetico", "ilustrativo")
TABELAS_APPEND_ONLY = ("analytical_task_events", "analysis_artifacts")


def _lista(valores: tuple[str, ...]) -> str:
    return ", ".join(f"'{valor}'" for valor in valores)


TABELAS = (
    f"""
    CREATE TABLE analytical_tasks (
      id                   text PRIMARY KEY CHECK (id <> ''),
      tipo                 text NOT NULL CHECK (tipo IN ({_lista(TIPOS)})),
      origem               text NOT NULL CHECK (origem IN ({_lista(ORIGENS)})),
      parametros           jsonb NOT NULL CHECK (jsonb_typeof(parametros) = 'object'),
      prioridade           integer NOT NULL,
      janela_id            text,
      chave_idempotencia   text NOT NULL UNIQUE CHECK (chave_idempotencia <> ''),
      estado               text NOT NULL CHECK (estado IN ({_lista(ESTADOS)})),
      criada_em            timestamptz NOT NULL,
      iniciada_em          timestamptz,
      concluida_em         timestamptz,
      tentativas           integer NOT NULL CHECK (tentativas >= 0),
      limite_tentativas    integer NOT NULL CHECK (limite_tentativas >= 1),
      proxima_tentativa_em timestamptz,
      executor_id          text,
      heartbeat_em         timestamptz,
      rede_versao          text,
      modelo_versao        text,
      resultado_ref        text,
      artefato_ref         text,
      erro_resumido        text,
      log_ref              text,
      limite_execucao_s    integer CHECK (limite_execucao_s > 0),
      CHECK (tentativas <= limite_tentativas),
      CHECK (estado <> 'pendente' OR (tentativas = 0 AND iniciada_em IS NULL AND concluida_em IS NULL)),
      CHECK (estado <> 'executando' OR (executor_id IS NOT NULL AND heartbeat_em IS NOT NULL
                                        AND iniciada_em IS NOT NULL AND tentativas >= 1)),
      CHECK ((estado = 'aguardando_nova_tentativa') = (proxima_tentativa_em IS NOT NULL)),
      CHECK (estado <> 'aguardando_nova_tentativa' OR erro_resumido IS NOT NULL),
      CHECK ((estado IN ('concluida', 'falhou', 'cancelada')) = (concluida_em IS NOT NULL)),
      CHECK (estado <> 'falhou' OR erro_resumido IS NOT NULL)
    )""",
    # Fila: só os estados reivindicáveis, na ordem da reivindicação (cap. 2 §2.6.3).
    """
    CREATE INDEX analytical_tasks_fila ON analytical_tasks (prioridade DESC, criada_em)
      WHERE estado IN ('pendente', 'aguardando_nova_tentativa')""",
    # Recuperação de tarefas abandonadas (CA-041).
    """
    CREATE INDEX analytical_tasks_executando ON analytical_tasks (heartbeat_em)
      WHERE estado = 'executando'""",
    f"""
    CREATE TABLE analytical_task_events (
      tarefa_id   text NOT NULL REFERENCES analytical_tasks,
      seq         integer NOT NULL CHECK (seq >= 1),
      de          text CHECK (de IN ({_lista(ESTADOS)})),
      para        text NOT NULL CHECK (para IN ({_lista(ESTADOS)})),
      em          timestamptz NOT NULL,
      executor_id text,
      detalhe     text,
      PRIMARY KEY (tarefa_id, seq)
    )""",
    f"""
    CREATE TABLE analysis_artifacts (
      id                  text PRIMARY KEY CHECK (id <> ''),
      localizacao         text NOT NULL CHECK (localizacao <> ''),
      versao              text NOT NULL,
      sha256              char(64) NOT NULL CHECK (sha256 ~ '^[0-9a-f]{{64}}$'),
      criado_em           timestamptz NOT NULL,
      origem              text NOT NULL,
      proveniencia        text NOT NULL CHECK (proveniencia IN ({_lista(PROVENIENCIAS)})),
      execucao_id         text,
      rede_versao         text,
      modelo_versao       text,
      configuracao_versao text,
      UNIQUE (sha256, localizacao)
    )""",
    "CREATE INDEX analysis_artifacts_execucao ON analysis_artifacts (execucao_id)",
    """
    CREATE TABLE process_heartbeats (
      componente    text NOT NULL,
      instancia     text NOT NULL,
      pid           integer NOT NULL,
      host          text NOT NULL,
      iniciado_em   timestamptz NOT NULL,
      visto_em      timestamptz NOT NULL,
      versao_codigo text,
      PRIMARY KEY (componente, instancia)
    )""",
)

GRANTS = (
    "GRANT SELECT, INSERT ON analytical_tasks TO aquagraph_app, aquagraph_prep",
    "GRANT SELECT, INSERT, UPDATE ON analytical_tasks TO aquagraph_worker",
    "GRANT INSERT ON analytical_task_events TO aquagraph_app",
    "GRANT SELECT, INSERT ON analytical_task_events TO aquagraph_worker, aquagraph_prep",
    "GRANT SELECT, INSERT ON analysis_artifacts TO aquagraph_worker, aquagraph_prep",
    "GRANT SELECT, INSERT, UPDATE ON process_heartbeats TO aquagraph_worker",
    "GRANT SELECT, INSERT ON process_heartbeats TO aquagraph_prep",
)


def gatilhos_append_only(tabela: str) -> tuple[str, str]:
    """Os mesmos gatilhos da 0001 (`impedir_alteracao`), para as tabelas append-only desta revisão."""
    return (
        f"CREATE TRIGGER {tabela}_sem_update_delete BEFORE UPDATE OR DELETE ON {tabela} "
        "FOR EACH ROW EXECUTE FUNCTION impedir_alteracao()",
        f"CREATE TRIGGER {tabela}_sem_truncate BEFORE TRUNCATE ON {tabela} "
        "FOR EACH STATEMENT EXECUTE FUNCTION impedir_alteracao()",
    )


def upgrade() -> None:
    for comando in TABELAS:
        op.execute(comando)
    for tabela in TABELAS_APPEND_ONLY:
        for comando in gatilhos_append_only(tabela):
            op.execute(comando)
    for comando in GRANTS:
        op.execute(comando)


def downgrade() -> None:
    for tabela in ("process_heartbeats", "analysis_artifacts", "analytical_task_events", "analytical_tasks"):
        op.execute(f"DROP TABLE {tabela}")
