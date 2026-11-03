-- AquaGraph — bootstrap da VPS, fase (b): banco da aplicação (TOP-05; DEC-026, item 5; cap. 2 §2.6.6).
--
-- PREPARADO, NÃO EXECUTADO: a implantação em VPS não está autorizada (DEC-053; PND-012). Em desenvolvimento,
-- o banco `aquagraph_test` é criado por `tools/db_bootstrap.py`, que não usa este arquivo.
--
-- Roda pelo `psql` (meta-comandos `\if` e `\gexec`), depois de `00_papeis.sql`, no `docker-entrypoint-initdb.d`
-- ou à mão, conectado ao banco `postgres` como superusuário:
--   psql -v ON_ERROR_STOP=1 [-v banco=<nome>] [-v dono=<login>] -d postgres -f vps_01_banco.sql
-- `CREATE DATABASE` não roda em bloco DO, função ou transação; por isso o comando é montado por um SELECT
-- e executado pelo `\gexec`, só quando o banco falta em `pg_database` (idempotente). O dono precisa existir
-- (na VPS, o login de migrações `aquagraph_owner`, cap. 2 §2.6.4); se faltar, o CREATE DATABASE falha.

\if :{?banco}
\else
  \set banco aquagraph
\endif
\if :{?dono}
\else
  \set dono aquagraph_owner
\endif

SELECT format('CREATE DATABASE %I OWNER %I ENCODING %L', :'banco', :'dono', 'UTF8')
 WHERE NOT EXISTS (SELECT 1 FROM pg_catalog.pg_database WHERE datname = :'banco')
\gexec
