-- PND-017 / TNET3-05. Aplicar atomicamente como aquagraph_replay_owner (NOLOGIN).
CREATE SCHEMA aq_private AUTHORIZATION aquagraph_replay_owner;
CREATE SCHEMA aq_api AUTHORIZATION aquagraph_replay_owner;
CREATE SCHEMA aq_operational AUTHORIZATION aquagraph_replay_owner;
REVOKE ALL ON SCHEMA aq_private, aq_api, aq_operational FROM PUBLIC;

CREATE TABLE aq_private.schema_migrations (
 version integer PRIMARY KEY, sha256 text NOT NULL, applied_at timestamptz NOT NULL DEFAULT clock_timestamp()
);
CREATE FUNCTION aq_private.finite(v double precision) RETURNS boolean
LANGUAGE sql IMMUTABLE SET search_path=pg_catalog AS $$
 SELECT v > '-Infinity'::float8 AND v < 'Infinity'::float8
$$;
CREATE TABLE aq_private.hydraulic_preparations (
 id text PRIMARY KEY CHECK(length(id)>0), scenario_id text NOT NULL,
 network_sha256 text NOT NULL CHECK(network_sha256 ~ '^[0-9a-f]{64}$'),
 manifest_sha256 text NOT NULL CHECK(manifest_sha256 ~ '^[0-9a-f]{64}$'),
 simulated_start timestamptz NOT NULL, sample_step_s integer NOT NULL CHECK(sample_step_s=3600),
 sample_count integer NOT NULL CHECK(sample_count>0), node_count integer NOT NULL CHECK(node_count>0),
 link_count integer NOT NULL CHECK(link_count>0), source text NOT NULL CHECK(source='simulado'),
 created_at timestamptz NOT NULL, imported_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 manifest jsonb NOT NULL CHECK(manifest->>'status'='passed')
);
CREATE TABLE aq_private.hydraulic_samples (
 preparation_id text NOT NULL REFERENCES aq_private.hydraulic_preparations(id),
 sample_index integer NOT NULL CHECK(sample_index>=0), elapsed_s integer NOT NULL CHECK(elapsed_s>=0),
 simulated_at timestamptz NOT NULL, PRIMARY KEY(preparation_id,sample_index), UNIQUE(preparation_id,elapsed_s)
);
CREATE TABLE aq_private.hydraulic_node_results (
 preparation_id text NOT NULL, sample_index integer NOT NULL, node_id text NOT NULL,
 node_type text NOT NULL CHECK(node_type IN ('Junction','Reservoir','Tank')),
 pressure_mca float8 NOT NULL CHECK(aq_private.finite(pressure_mca)),
 head_m float8 NOT NULL CHECK(aq_private.finite(head_m)),
 demand_ls float8 NOT NULL CHECK(aq_private.finite(demand_ls)),
 quality_pct float8 NOT NULL CHECK(aq_private.finite(quality_pct)),
 PRIMARY KEY(preparation_id,sample_index,node_id),
 FOREIGN KEY(preparation_id,sample_index) REFERENCES aq_private.hydraulic_samples
);
CREATE TABLE aq_private.hydraulic_link_results (
 preparation_id text NOT NULL, sample_index integer NOT NULL, link_id text NOT NULL,
 link_type text NOT NULL CHECK(link_type IN ('Pipe','Pump','Valve')),
 start_node_id text NOT NULL, end_node_id text NOT NULL CHECK(start_node_id<>end_node_id),
 flow_ls float8 NOT NULL CHECK(aq_private.finite(flow_ls)),
 velocity_ms float8 CHECK(aq_private.finite(velocity_ms)),
 headloss_m float8 NOT NULL CHECK(aq_private.finite(headloss_m)), status_code integer NOT NULL,
 PRIMARY KEY(preparation_id,sample_index,link_id),
 FOREIGN KEY(preparation_id,sample_index) REFERENCES aq_private.hydraulic_samples,
 FOREIGN KEY(preparation_id,sample_index,start_node_id) REFERENCES aq_private.hydraulic_node_results,
 FOREIGN KEY(preparation_id,sample_index,end_node_id) REFERENCES aq_private.hydraulic_node_results
);
CREATE TABLE aq_private.replay_runs (
 id text PRIMARY KEY CHECK(length(id)>0), preparation_id text NOT NULL REFERENCES aq_private.hydraulic_preparations,
 state text NOT NULL DEFAULT 'pendente' CHECK(state IN ('pendente','executando','pausada','concluida','falhou')),
 started_at timestamptz, last_real_at timestamptz, active_elapsed_us bigint NOT NULL DEFAULT 0 CHECK(active_elapsed_us>=0),
 cursor integer NOT NULL DEFAULT -1 CHECK(cursor>=-1), acceleration integer NOT NULL DEFAULT 60 CHECK(acceleration=60),
 poll_interval_s integer NOT NULL DEFAULT 1 CHECK(poll_interval_s=1), revision bigint NOT NULL DEFAULT 0,
 error text, UNIQUE(id,preparation_id)
);
CREATE TABLE aq_private.replay_releases (
 replay_id text NOT NULL, sample_index integer NOT NULL, preparation_id text NOT NULL,
 available_at timestamptz NOT NULL, ingested_at timestamptz, analyzed_at timestamptz,
 PRIMARY KEY(replay_id,sample_index),
 FOREIGN KEY(replay_id,preparation_id) REFERENCES aq_private.replay_runs(id,preparation_id),
 FOREIGN KEY(preparation_id,sample_index) REFERENCES aq_private.hydraulic_samples
);
CREATE TABLE aq_private.replay_jobs (
 id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY, replay_id text NOT NULL REFERENCES aq_private.replay_runs,
 slot timestamptz NOT NULL, state text NOT NULL DEFAULT 'pendente' CHECK(state IN ('pendente','concluida','falhou')),
 attempts integer NOT NULL DEFAULT 0, finished_at timestamptz, error text, UNIQUE(replay_id,slot)
);
CREATE INDEX replay_jobs_pending ON aq_private.replay_jobs(id) WHERE state='pendente';

CREATE FUNCTION aq_private.immutable_reference() RETURNS trigger LANGUAGE plpgsql
SET search_path=pg_catalog AS $$ BEGIN RAISE EXCEPTION 'Referencia imutavel'; END $$;
CREATE TRIGGER immutable_preparation BEFORE UPDATE OR DELETE OR TRUNCATE ON aq_private.hydraulic_preparations
FOR EACH STATEMENT EXECUTE FUNCTION aq_private.immutable_reference();
CREATE TRIGGER immutable_samples BEFORE UPDATE OR DELETE OR TRUNCATE ON aq_private.hydraulic_samples
FOR EACH STATEMENT EXECUTE FUNCTION aq_private.immutable_reference();
CREATE TRIGGER immutable_nodes BEFORE UPDATE OR DELETE OR TRUNCATE ON aq_private.hydraulic_node_results
FOR EACH STATEMENT EXECUTE FUNCTION aq_private.immutable_reference();
CREATE TRIGGER immutable_links BEFORE UPDATE OR DELETE OR TRUNCATE ON aq_private.hydraulic_link_results
FOR EACH STATEMENT EXECUTE FUNCTION aq_private.immutable_reference();

CREATE FUNCTION aq_api.import_preparation(payload jsonb) RETURNS jsonb LANGUAGE plpgsql
SECURITY DEFINER SET search_path=pg_catalog AS $$
DECLARE p jsonb := payload->'preparation'; ident text := p->>'id'; old_hash text; n integer; nodes integer; links integer;
BEGIN
 IF ident IS NULL OR length(ident)=0 OR p->'manifest'->>'status' IS DISTINCT FROM 'passed' THEN
  RAISE EXCEPTION 'Preparacao invalida'; END IF;
 PERFORM pg_advisory_xact_lock(hashtextextended(ident,0));
 SELECT manifest_sha256 INTO old_hash FROM aq_private.hydraulic_preparations WHERE id=ident;
 IF FOUND THEN
  IF old_hash IS DISTINCT FROM p->>'manifest_sha256' THEN RAISE EXCEPTION 'ID existente divergente'; END IF;
  RETURN jsonb_build_object('id',ident,'already_present',true);
 END IF;
 n := (p->>'sample_count')::integer; nodes := (p->>'node_count')::integer; links := (p->>'link_count')::integer;
 IF jsonb_array_length(payload->'samples') IS DISTINCT FROM n
 OR jsonb_array_length(payload->'nodes') IS DISTINCT FROM n::bigint*nodes
 OR jsonb_array_length(payload->'links') IS DISTINCT FROM n::bigint*links THEN
  RAISE EXCEPTION 'Contagens incompletas'; END IF;
 INSERT INTO aq_private.hydraulic_preparations
 (id,scenario_id,network_sha256,manifest_sha256,simulated_start,sample_step_s,sample_count,node_count,link_count,source,created_at,manifest)
 VALUES(ident,p->>'scenario_id',p->>'network_sha256',p->>'manifest_sha256',(p->>'simulated_start')::timestamptz,
 (p->>'sample_step_s')::integer,n,nodes,links,p->>'source',(p->>'created_at')::timestamptz,p->'manifest');
 INSERT INTO aq_private.hydraulic_samples SELECT ident,x.* FROM jsonb_to_recordset(payload->'samples')
 AS x(sample_index integer,elapsed_s integer,simulated_at timestamptz);
 IF EXISTS(SELECT 1 FROM aq_private.hydraulic_samples WHERE preparation_id=ident AND
  (sample_index>=n OR elapsed_s<>sample_index*3600 OR simulated_at<>(p->>'simulated_start')::timestamptz + elapsed_s*interval '1 second')) THEN
  RAISE EXCEPTION 'Sequencia temporal inconsistente'; END IF;
 INSERT INTO aq_private.hydraulic_node_results SELECT ident,x.* FROM jsonb_to_recordset(payload->'nodes')
 AS x(sample_index integer,node_id text,node_type text,pressure_mca float8,head_m float8,demand_ls float8,quality_pct float8);
 INSERT INTO aq_private.hydraulic_link_results SELECT ident,x.* FROM jsonb_to_recordset(payload->'links')
 AS x(sample_index integer,link_id text,link_type text,start_node_id text,end_node_id text,flow_ls float8,velocity_ms float8,headloss_m float8,status_code integer);
 IF EXISTS(SELECT 1 FROM aq_private.hydraulic_node_results WHERE preparation_id=ident GROUP BY sample_index HAVING count(*)<>nodes)
 OR EXISTS(SELECT 1 FROM aq_private.hydraulic_link_results WHERE preparation_id=ident GROUP BY sample_index HAVING count(*)<>links)
 OR (SELECT count(DISTINCT node_id) FROM aq_private.hydraulic_node_results WHERE preparation_id=ident)<>nodes
 OR (SELECT count(DISTINCT link_id) FROM aq_private.hydraulic_link_results WHERE preparation_id=ident)<>links
 OR EXISTS(SELECT 1 FROM aq_private.hydraulic_link_results WHERE preparation_id=ident GROUP BY link_id
           HAVING count(DISTINCT (link_type,start_node_id,end_node_id))<>1) THEN
  RAISE EXCEPTION 'Elementos variam ou contagens por amostra invalidas'; END IF;
 RETURN jsonb_build_object('id',ident,'already_present',false,'samples',n,'node_rows',n*nodes,'link_rows',n*links);
END $$;

CREATE FUNCTION aq_api.create_replay(ident text, preparation text) RETURNS jsonb LANGUAGE plpgsql
SECURITY DEFINER SET search_path=pg_catalog AS $$
BEGIN
 INSERT INTO aq_private.replay_runs(id,preparation_id) VALUES(ident,preparation);
 RETURN jsonb_build_object('id',ident,'state','pendente','cursor',-1,'revision',0);
END $$;

CREATE FUNCTION aq_api.transition(ident text, action text, requested_at timestamptz DEFAULT NULL, expected_revision bigint DEFAULT NULL)
RETURNS jsonb LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog AS $$
DECLARE r aq_private.replay_runs%ROWTYPE; t timestamptz; samples integer; due integer; elapsed bigint; released integer[] := '{}'; old_cursor integer;
BEGIN
 SELECT * INTO STRICT r FROM aq_private.replay_runs WHERE id=ident FOR UPDATE;
 t := COALESCE(requested_at,clock_timestamp());
 IF expected_revision IS NOT NULL AND expected_revision<>r.revision THEN RAISE EXCEPTION 'Revisao desatualizada'; END IF;
 IF r.last_real_at IS NOT NULL AND t<r.last_real_at THEN RAISE EXCEPTION 'Relogio real retrocedeu'; END IF;
 SELECT sample_count INTO STRICT samples FROM aq_private.hydraulic_preparations WHERE id=r.preparation_id;
 old_cursor := r.cursor;
 IF action='start' THEN
  IF r.state<>'pendente' THEN RAISE EXCEPTION 'Novo inicio exige novo ID'; END IF;
  r.started_at:=t; r.last_real_at:=t; r.cursor:=0; r.state:=CASE WHEN samples=1 THEN 'concluida' ELSE 'executando' END;
 ELSIF action='resume' THEN
  IF r.state<>'pausada' THEN RAISE EXCEPTION 'Reproducao nao esta pausada'; END IF;
  r.state:='executando'; r.last_real_at:=t;
 ELSIF action IN ('tick','pause') THEN
  IF action='pause' AND r.state<>'executando' THEN RAISE EXCEPTION 'Reproducao nao esta executando'; END IF;
  IF r.state<>'executando' OR (action='tick' AND t=r.last_real_at) THEN
   RETURN jsonb_build_object('id',ident,'state',r.state,'cursor',r.cursor,'revision',r.revision,'released','[]'::jsonb);
  END IF;
  elapsed := r.active_elapsed_us + (extract(epoch FROM t-r.last_real_at)*1000000)::bigint;
  due := least(samples-1, floor(elapsed/60000000.0)::integer);
  r.active_elapsed_us:=elapsed; r.cursor:=due; r.last_real_at:=t;
  r.state:=CASE WHEN due=samples-1 THEN 'concluida' WHEN action='pause' THEN 'pausada' ELSE 'executando' END;
 ELSIF action='fail' THEN
  IF r.state='concluida' THEN RAISE EXCEPTION 'Reproducao concluida'; END IF;
  r.state:='falhou'; r.last_real_at:=t; r.error:='Falha explicitamente registrada pelo operador/worker';
 ELSE RAISE EXCEPTION 'Acao invalida'; END IF;
 IF r.cursor>old_cursor THEN
  SELECT array_agg(i ORDER BY i) INTO released FROM generate_series(old_cursor+1,r.cursor) AS i;
  INSERT INTO aq_private.replay_releases(replay_id,sample_index,preparation_id,available_at,ingested_at)
  SELECT ident,i,r.preparation_id,t,t FROM unnest(released) AS i;
 END IF;
 UPDATE aq_private.replay_runs SET state=r.state,started_at=r.started_at,last_real_at=r.last_real_at,
  active_elapsed_us=r.active_elapsed_us,cursor=r.cursor,revision=r.revision+1,error=r.error WHERE id=ident;
 RETURN jsonb_build_object('id',ident,'state',r.state,'cursor',r.cursor,'revision',r.revision+1,'released',to_jsonb(released));
END $$;

CREATE FUNCTION aq_api.schedule(only_replay text DEFAULT NULL) RETURNS integer LANGUAGE plpgsql
SECURITY DEFINER SET search_path=pg_catalog AS $$
DECLARE inserted integer;
BEGIN
 INSERT INTO aq_private.replay_jobs(replay_id,slot)
 SELECT id,date_trunc('second',clock_timestamp()) FROM aq_private.replay_runs
 WHERE state='executando' AND (only_replay IS NULL OR id=only_replay)
 AND last_real_at<=clock_timestamp()-interval '1 second'
 ON CONFLICT(replay_id,slot) DO NOTHING;
 GET DIAGNOSTICS inserted = ROW_COUNT; RETURN inserted;
END $$;

CREATE FUNCTION aq_api.work_once(only_replay text DEFAULT NULL) RETURNS jsonb LANGUAGE plpgsql
SECURITY DEFINER SET search_path=pg_catalog AS $$
DECLARE job aq_private.replay_jobs%ROWTYPE; result jsonb; failure text;
BEGIN
 SELECT * INTO job FROM aq_private.replay_jobs WHERE state='pendente'
 AND (only_replay IS NULL OR replay_id=only_replay) ORDER BY id FOR UPDATE SKIP LOCKED LIMIT 1;
 IF NOT FOUND THEN RETURN jsonb_build_object('processed',false); END IF;
 BEGIN
  result := aq_api.transition(job.replay_id,'tick');
  UPDATE aq_private.replay_jobs SET state='concluida',attempts=attempts+1,finished_at=clock_timestamp() WHERE id=job.id;
 EXCEPTION WHEN OTHERS THEN
  GET STACKED DIAGNOSTICS failure=MESSAGE_TEXT;
  UPDATE aq_private.replay_jobs SET state='falhou',attempts=attempts+1,error=failure,finished_at=clock_timestamp() WHERE id=job.id;
  UPDATE aq_private.replay_runs SET state='falhou',error=failure,revision=revision+1 WHERE id=job.replay_id;
  RETURN jsonb_build_object('processed',true,'job_id',job.id,'state','falhou','error',failure);
 END;
 RETURN jsonb_build_object('processed',true,'job_id',job.id,'result',result);
END $$;

CREATE VIEW aq_operational.runs WITH (security_barrier=true) AS
 SELECT id AS replay_id,preparation_id,state,cursor,revision,started_at,last_real_at,error FROM aq_private.replay_runs;
CREATE VIEW aq_operational.samples WITH (security_barrier=true) AS
 SELECT r.id AS replay_id,r.preparation_id,s.sample_index,s.elapsed_s,s.simulated_at,
 p.scenario_id,p.network_sha256,p.source,x.available_at,x.ingested_at,x.analyzed_at
 FROM aq_private.replay_runs r JOIN aq_private.replay_releases x ON x.replay_id=r.id AND x.preparation_id=r.preparation_id
 JOIN aq_private.hydraulic_samples s ON (s.preparation_id,s.sample_index)=(x.preparation_id,x.sample_index)
 JOIN aq_private.hydraulic_preparations p ON p.id=r.preparation_id WHERE s.sample_index<=r.cursor;
CREATE VIEW aq_operational.nodes WITH (security_barrier=true) AS
 SELECT s.*,n.node_id,n.node_type,n.pressure_mca,n.head_m,n.demand_ls,n.quality_pct
 FROM aq_operational.samples s JOIN aq_private.hydraulic_node_results n USING(preparation_id,sample_index);
CREATE VIEW aq_operational.links WITH (security_barrier=true) AS
 SELECT s.*,l.link_id,l.link_type,l.start_node_id,l.end_node_id,l.flow_ls,l.velocity_ms,l.headloss_m,l.status_code
 FROM aq_operational.samples s JOIN aq_private.hydraulic_link_results l USING(preparation_id,sample_index);

REVOKE ALL ON ALL TABLES IN SCHEMA aq_private FROM PUBLIC;
REVOKE ALL ON ALL FUNCTIONS IN SCHEMA aq_private,aq_api FROM PUBLIC;
GRANT USAGE ON SCHEMA aq_api TO aquagraph_preparer,aquagraph_worker,aquagraph_scheduler;
GRANT EXECUTE ON FUNCTION aq_api.import_preparation(jsonb) TO aquagraph_preparer;
GRANT EXECUTE ON FUNCTION aq_api.create_replay(text,text),aq_api.transition(text,text,timestamptz,bigint),aq_api.work_once(text) TO aquagraph_worker;
GRANT EXECUTE ON FUNCTION aq_api.schedule(text) TO aquagraph_scheduler;
GRANT USAGE ON SCHEMA aq_operational TO aquagraph_reader;
GRANT SELECT ON ALL TABLES IN SCHEMA aq_operational TO aquagraph_reader;
