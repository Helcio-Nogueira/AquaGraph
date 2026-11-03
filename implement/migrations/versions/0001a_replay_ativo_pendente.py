"""replay_ativo_pendente — `v_replay_ativo` devolve a execução ativa, inclusive a `pendente` (REV-M1).

Revisão 0001a (revisa: 0001), criada em 2026-11-02 23:54:39 por
`python -B -m alembic -c alembic.ini revision -m replay_ativo_pendente --rev-id 0001a` e escrita à mão.

Achado da revisão independente do M1: na 0001, `v_replay_ativo` priorizava só `executando`/`pausada` e
ordenava por `started_at DESC NULLS LAST`. A execução `pendente` — ativa segundo o índice único parcial
`replay_runs_um_ativo` (`state IN ('pendente', 'executando', 'pausada')`) — tem `started_at` NULL e ficava
atrás de qualquer execução antiga concluída, encerrada ou com falha. Sem `started_at`, o `LIMIT 1` também
não tinha desempate determinístico.

Nova ordem (`docs/plano/02-arquitetura.md` §2.6.2; `contracts/replay-temporal.md` v2, "em andamento ou
pausada primeiro; depois a mais recente" — sem mudança de contrato: o índice único admite uma só ativa,
então a pendente nunca desloca uma em andamento ou pausada):
1. a execução ativa (`pendente`, `executando` ou `pausada`; no máximo uma);
2. depois a mais recente por `COALESCE(started_at, created_at)`;
3. desempate determinístico por `created_at` e `id`.

As colunas são as mesmas da 0001 (as de `v_replay_estado`); `created_at` vem de `replay_runs` pelo
JOIN, sem entrar na saída. `CREATE OR REPLACE VIEW` mantém o dono, os grants (SELECT para os três papéis)
e `security_barrier`.

Por que 0001a e não 0002: a 0002 é a `0002_tarefas_artefatos.py` da TOP-01 (cap. 2 §2.2.2; cap. 5 §5.4.3);
o sufixo segue a convenção da TOP-08 (0003a/b/c). A 0002 da TOP-01 revisa esta (`down_revision = '0001a'`).

Regras (TOP-05; DEC-027, item 1; cap. 2 §2.6.6):
- escrita à mão, sem autogenerate: tabelas, views, gatilhos e grants por `op.execute` com SQL explícito;
- o SQL NÃO qualifica o schema (vem do search_path definido pelo migrations/env.py); os grants do schema
  usam `format('%I', current_schema())`;
- ao criar ou alterar tabela, atualizar src/persistence/postgres/tabelas.py no mesmo commit
  (o test_pg_migracoes compara as duas); esta revisão só troca uma view;
- revisão aplicada nunca é editada: a correção é uma revisão nova. `downgrade` só serve ao desenvolvimento.
"""
from typing import Sequence, Union

from alembic import op


revision: str = '0001a'
down_revision: Union[str, Sequence[str], None] = '0001'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


V_REPLAY_ATIVO = """
    CREATE OR REPLACE VIEW v_replay_ativo WITH (security_barrier) AS
    SELECT e.* FROM v_replay_estado e
    JOIN replay_runs r ON r.id = e.replay_id
    ORDER BY (e.state IN ('pendente', 'executando', 'pausada')) DESC,
             COALESCE(e.started_at, r.created_at) DESC, r.created_at DESC, e.replay_id DESC
    LIMIT 1"""

V_REPLAY_ATIVO_0001 = """
    CREATE OR REPLACE VIEW v_replay_ativo WITH (security_barrier) AS
    SELECT * FROM v_replay_estado
    ORDER BY (state IN ('executando', 'pausada')) DESC, started_at DESC NULLS LAST
    LIMIT 1"""


def upgrade() -> None:
    op.execute(V_REPLAY_ATIVO)


def downgrade() -> None:
    op.execute(V_REPLAY_ATIVO_0001)
