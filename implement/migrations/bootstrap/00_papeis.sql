-- AquaGraph — bootstrap, fase (a): papéis NOLOGIN dos processos (TOP-05; DEC-026, item 5; cap. 2 §2.6.4 e §2.6.6).
--
-- Executado como superusuário, conectado ao banco `postgres`, em autocommit:
--   * em desenvolvimento, por `tools/db_bootstrap.py` (como `aquagraph_admin`, pelo pgpass.conf do setup);
--   * na VPS (preparado, não executado; DEC-053), pelo `psql` do `docker-entrypoint-initdb.d`.
-- Idempotente: cada objeto só é criado se faltar no catálogo (blocos DO … IF NOT EXISTS). Uma segunda
-- execução não cria nem altera nada.
--
-- Papéis (sem LOGIN, sem SUPERUSER/CREATEDB/CREATEROLE/REPLICATION/BYPASSRLS):
--   aquagraph_app     Web App (entra pelo login aquagraph_app_login, criado por postgres_dev.ps1 -Action PrepararAcessos)
--   aquagraph_worker  worker, agendador e replay_ctl (SET ROLE no evento connect do engine)
--   aquagraph_prep    ferramentas de importação (SET ROLE)
-- Os GRANTs sobre tabelas e views vêm das revisões Alembic (a partir da 0001, TNET3-07).
--
-- Membership: `aquagraph_dev` (dono dos objetos e usuário das migrações em desenvolvimento) recebe os três
-- papéis com SET TRUE, para o `SET ROLE` do worker, do agendador, das ferramentas e dos testes. Só quando o
-- usuário `aquagraph_dev` existe (na VPS ele não existe; os logins de lá são do M15).

DO $$
DECLARE
  papel text;
BEGIN
  FOREACH papel IN ARRAY ARRAY['aquagraph_app', 'aquagraph_worker', 'aquagraph_prep'] LOOP
    IF NOT EXISTS (SELECT 1 FROM pg_catalog.pg_roles WHERE rolname = papel) THEN
      EXECUTE format('CREATE ROLE %I NOLOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION NOBYPASSRLS', papel);
      RAISE NOTICE 'aquagraph-bootstrap: criado papel %', papel;
    END IF;
  END LOOP;
END
$$;

DO $$
DECLARE
  papel text;
BEGIN
  IF NOT EXISTS (SELECT 1 FROM pg_catalog.pg_roles WHERE rolname = 'aquagraph_dev') THEN
    RAISE NOTICE 'aquagraph-bootstrap: usuário aquagraph_dev ausente; membership não concedida';
    RETURN;
  END IF;
  FOREACH papel IN ARRAY ARRAY['aquagraph_app', 'aquagraph_worker', 'aquagraph_prep'] LOOP
    IF NOT EXISTS (
      SELECT 1
        FROM pg_catalog.pg_auth_members m
        JOIN pg_catalog.pg_roles r ON r.oid = m.roleid
        JOIN pg_catalog.pg_roles u ON u.oid = m.member
       WHERE r.rolname = papel AND u.rolname = 'aquagraph_dev' AND m.set_option
    ) THEN
      EXECUTE format('GRANT %I TO aquagraph_dev WITH SET TRUE', papel);
      RAISE NOTICE 'aquagraph-bootstrap: concedido % a aquagraph_dev (SET TRUE)', papel;
    END IF;
  END LOOP;
END
$$;
