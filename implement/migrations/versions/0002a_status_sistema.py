"""status_sistema — view `v_status_sistema` sobre `process_heartbeats` (TOP-15).

Revisão 0002a (revisa: 0002), criada em 2026-11-03 04:29:06 por
`python -B -m alembic -c alembic.ini revision -m status_sistema --rev-id 0002a` e escrita à mão.

Fonte: `docs/plano/02-arquitetura.md` §2.6.3 (views do app: "`v_tarefas` e `v_status_sistema`: heartbeats, fila e
falhas recentes"), §2.6.4 (privilégios: `process_heartbeats` — Web App "leitura por `v_status_sistema`") e §2.7.3
(sinais vitais; CA-042); `docs/plano/05-marcos.md` §5.4.3, linha TOP-15.

- `v_status_sistema`: um registro por processo que já deu sinal (`componente`, `instancia`, `pid`, `host`,
  `iniciado_em`, `visto_em`, `versao_codigo`), as mesmas colunas de `process_heartbeats`. É por ela que o
  `HeartbeatRepository` PostgreSQL lê os sinais (`HeartbeatsPostgres.status`), e assim o
  `ReplayService.estado_operacional()` funciona também com o login do Web App, que não lê a tabela-base. O limiar
  "sem sinal" (`[operacao] worker_sem_sinal_s`) fica no serviço, não na view (cap. 2 §2.7.3).
- A parte "fila e falhas recentes" é a `v_tarefas` (cap. 2 §2.6.3), fora da linha TOP-15 (§5.4.3): o Web App já lê
  `analytical_tasks` diretamente (SELECT da 0002, para o `RETURNING` do pedido).
- Sem filtro de linhas: `security_barrier` não se aplica (nada é ocultado; a view só troca o privilégio).
- Grants: SELECT para `aquagraph_app`, `aquagraph_worker` e `aquagraph_prep`. A tabela-base continua só com os grants
  da 0002 (o Web App não a lê).

Por que 0002a e não 0003: a 0003 é da TOP-08 (`entity_*`, `network_elements`…, cap. 2 §2.6.3); o sufixo segue a
convenção da 0001a (REV-M1). Revisão aplicada nunca é editada.

Regras (TOP-05; DEC-027, item 1; cap. 2 §2.6.6):
- escrita à mão, sem autogenerate: tabelas, views, gatilhos e grants por `op.execute` com SQL explícito;
- o SQL NÃO qualifica o schema (vem do search_path definido pelo migrations/env.py); os grants do schema
  usam `format('%I', current_schema())`;
- ao criar ou alterar tabela, atualizar src/persistence/postgres/tabelas.py no mesmo commit
  (o test_pg_migracoes compara as duas); esta revisão só cria uma view;
- revisão aplicada nunca é editada: a correção é uma revisão nova. `downgrade` só serve ao desenvolvimento.
"""
from typing import Sequence, Union

from alembic import op


revision: str = '0002a'
down_revision: Union[str, Sequence[str], None] = '0002'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


V_STATUS_SISTEMA = """
    CREATE VIEW v_status_sistema AS
    SELECT componente, instancia, pid, host, iniciado_em, visto_em, versao_codigo
    FROM process_heartbeats"""

GRANTS = (
    "GRANT SELECT ON v_status_sistema TO aquagraph_app, aquagraph_worker, aquagraph_prep",
)


def upgrade() -> None:
    op.execute(V_STATUS_SISTEMA)
    for comando in GRANTS:
        op.execute(comando)


def downgrade() -> None:
    op.execute("DROP VIEW v_status_sistema")
