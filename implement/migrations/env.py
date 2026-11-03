"""Ambiente do Alembic do AquaGraph (TOP-05; DEC-027, item 1; cap. 2 §2.6.6). Escrito à mão.

- Conexão: pelo `src.config` (`prepend_sys_path = .` no `alembic.ini`) e pelo engine da TOP-04
  (`src.persistence.postgres.engine.criar_engine`), com `NullPool` e sem senha no código: a libpq lê o
  `pgpass-processos.conf`. As migrações rodam como o **dono** dos objetos, `aquagraph_dev` em
  desenvolvimento (padrão de `AQUAGRAPH_DB_USUARIO` aqui, só quando nem o ambiente nem o `.env` o
  definem — REV-M1), e **sem** `SET ROLE` (`AQUAGRAPH_DB_PAPEL` é ignorado). Quem chama por código
  (testes, `CasoPostgres`) pode passar a `ConfiguracaoBanco` pronta em `config.attributes["banco"]`, ou
  outro `.env` em `config.attributes["arquivo_env"]`; a configuração usada fica em
  `config.attributes["banco_efetivo"]` (diagnóstico e testes).
- Schema: `-x schema=<nome>` > `config.attributes["schema"]` > `AQUAGRAPH_DB_SCHEMA` (padrão `aquagraph`).
  O SQL das revisões não qualifica o schema (cap. 2 §2.6.1, item 2): ele vem do `search_path`.
- `CREATE SCHEMA IF NOT EXISTS` é executado **antes** de configurar o contexto, e a tabela de versão fica
  no próprio schema (`version_table_schema`); no modo offline (`--sql`), o mesmo comando sai antes do
  `CREATE TABLE alembic_version` (no E4, o Alembic criava a tabela de versão antes do schema).
- `transaction_per_migration=True`: cada revisão na sua transação.
- `config.attributes["configurar_log"] = False` evita reconfigurar o logging do processo (testes).
"""

import dataclasses
from logging.config import fileConfig
import os
from pathlib import Path
import re

from alembic import context
import sqlalchemy as sa

from src.config import ARQUIVO_ENV_PADRAO, carregar_configuracao, ler_arquivo_env
from src.persistence.postgres.engine import criar_engine, url_conexao


DONO_PADRAO = "aquagraph_dev"
IDENTIFICADOR = re.compile(r"[a-z_][a-z0-9_]{0,62}")

config = context.config
if config.config_file_name is not None and config.attributes.get("configurar_log", True):
    fileConfig(config.config_file_name, disable_existing_loggers=False)


def configuracao_banco():
    """`ConfiguracaoBanco` das migrações: a do chamador ou a do `src.config`, como o dono e sem papel."""
    banco = config.attributes.get("banco")
    if banco is None:
        ambiente = dict(os.environ)
        ambiente["AQUAGRAPH_PERSISTENCIA"] = "postgres"
        arquivo_env = Path(config.attributes.get("arquivo_env", ARQUIVO_ENV_PADRAO))
        do_arquivo = ler_arquivo_env(arquivo_env) if arquivo_env.is_file() else {}
        if not ((ambiente.get("AQUAGRAPH_DB_USUARIO") or "").strip()
                or (do_arquivo.get("AQUAGRAPH_DB_USUARIO") or "").strip()):
            ambiente["AQUAGRAPH_DB_USUARIO"] = DONO_PADRAO      # padrão só quando nenhum dos dois define
        banco = carregar_configuracao(ambiente, arquivo_env).banco
    banco = dataclasses.replace(banco, papel=None, sem_pool=True)
    config.attributes["banco_efetivo"] = banco
    return banco


def nome_do_schema(banco) -> str:
    schema = (context.get_x_argument(as_dictionary=True).get("schema")
              or config.attributes.get("schema") or banco.schema)
    if not isinstance(schema, str) or not IDENTIFICADOR.fullmatch(schema):
        raise ValueError(f"schema inválido: {schema!r} (esperado [a-z_][a-z0-9_]*, até 63 caracteres)")
    return schema


def executar_offline() -> None:
    """`upgrade --sql`: gera o DDL para revisão, sem conectar."""
    banco = configuracao_banco()
    schema = nome_do_schema(banco)
    context.configure(url=url_conexao(banco), literal_binds=True, version_table_schema=schema,
                      transaction_per_migration=True, dialect_opts={"paramstyle": "named"})
    context.execute(f'CREATE SCHEMA IF NOT EXISTS "{schema}"')
    context.execute(f'SET search_path TO "{schema}"')
    with context.begin_transaction():
        context.run_migrations()


def executar_online() -> None:
    banco = configuracao_banco()
    schema = nome_do_schema(banco)
    engine = criar_engine(dataclasses.replace(banco, schema=schema), aplicacao="aquagraph-migracoes")
    try:
        with engine.connect() as conexao:
            conexao.execute(sa.text(f'CREATE SCHEMA IF NOT EXISTS "{schema}"'))
            conexao.execute(sa.text(f'SET search_path TO "{schema}"'))
            conexao.commit()
            context.configure(connection=conexao, version_table_schema=schema, transaction_per_migration=True)
            with context.begin_transaction():
                context.run_migrations()
            conexao.commit()
    finally:
        engine.dispose()


if context.is_offline_mode():
    executar_offline()
else:
    executar_online()
