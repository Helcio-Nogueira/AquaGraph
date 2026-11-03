"""${message}

Revisão ${up_revision} (revisa: ${down_revision | comma,n}), criada em ${create_date}.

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
${imports if imports else ""}

revision: str = ${repr(up_revision)}
down_revision: Union[str, Sequence[str], None] = ${repr(down_revision)}
branch_labels: Union[str, Sequence[str], None] = ${repr(branch_labels)}
depends_on: Union[str, Sequence[str], None] = ${repr(depends_on)}


def upgrade() -> None:
    ${upgrades if upgrades else "pass"}


def downgrade() -> None:
    ${downgrades if downgrades else "pass"}
