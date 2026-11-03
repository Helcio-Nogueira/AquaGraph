"""TOP-05 (cap. 2 §2.6.6, item 8; DEC-027, itens 1 e 2): espelho das migrações em `sa.Table` (SQLAlchemy Core).

As revisões Alembic (`implement/migrations/versions/`) são a fonte do esquema; este módulo só as
espelha, para os repositórios montarem consultas com o SQLAlchemy Core (sem ORM). O `test_pg_migracoes`
aplica as migrações num schema temporário do `aquagraph_test` e compara, tabela a tabela, as colunas
(nome, tipo, nulabilidade) e a chave primária do banco com as `sa.Table` daqui: uma revisão que cria
ou altera tabela atualiza este arquivo no mesmo commit.

As tabelas não levam `schema=`: o schema vem do `search_path` da sessão (cap. 2 §2.6.1, item 2), o que
permite o schema temporário por classe de teste. A tabela de versão do Alembic (`alembic_version`) não
faz parte do espelho.

Estado na TOP-05: nenhuma revisão ainda (a primeira, `0001_replay_temporal`, vem na TNET3-07); o
espelho está vazio.
"""

import sqlalchemy as sa


TABELA_VERSAO_ALEMBIC = "alembic_version"

metadata = sa.MetaData()
