-- TAV-01 / DEC-028: velocidade escolhida na criacao da reproducao.
-- 60 = 60 s reais por hora simulada (padrao, DEC-017); 120 = 30 s reais por hora simulada.
-- Preserva os arquivos/hashes 001-003. Reproducoes existentes (todas fator 60) continuam validas.
ALTER TABLE aq_private.replay_runs DROP CONSTRAINT replay_runs_acceleration_check;
ALTER TABLE aq_private.replay_runs ADD CONSTRAINT replay_runs_acceleration_check CHECK (acceleration IN (60,120));

-- Mesma semantica da 001; o periodo vem da propria reproducao, em aritmetica inteira:
-- 3600 s * 1e6 / fator = 60.000.000 us (fator 60, identico a floor(elapsed/60000000.0)) ou 30.000.000 us (fator 120).
CREATE OR REPLACE FUNCTION aq_api.transition(ident text, action text, requested_at timestamptz DEFAULT NULL, expected_revision bigint DEFAULT NULL)
RETURNS jsonb LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog AS $$
DECLARE r aq_private.replay_runs%ROWTYPE; t timestamptz; samples integer; due integer; elapsed bigint; period_us bigint;
 released integer[] := '{}'; old_cursor integer;
BEGIN
 SELECT * INTO STRICT r FROM aq_private.replay_runs WHERE id=ident FOR UPDATE;
 t := COALESCE(requested_at,clock_timestamp());
 IF expected_revision IS NOT NULL AND expected_revision<>r.revision THEN RAISE EXCEPTION 'Revisao desatualizada'; END IF;
 IF r.last_real_at IS NOT NULL AND t<r.last_real_at THEN RAISE EXCEPTION 'Relogio real retrocedeu'; END IF;
 SELECT sample_count INTO STRICT samples FROM aq_private.hydraulic_preparations WHERE id=r.preparation_id;
 period_us := 3600000000::bigint / r.acceleration;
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
  due := least((samples-1)::bigint, elapsed/period_us)::integer;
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

-- Sobrecarga: a assinatura de dois argumentos (fator 60) permanece inalterada.
CREATE FUNCTION aq_api.create_replay(ident text, preparation text, seconds_per_hour integer) RETURNS jsonb LANGUAGE plpgsql
SECURITY DEFINER SET search_path=pg_catalog AS $$
BEGIN
 IF seconds_per_hour IS NULL OR seconds_per_hour NOT IN (30,60) THEN
  RAISE EXCEPTION 'Velocidade invalida: use 30 ou 60 segundos reais por hora simulada'; END IF;
 INSERT INTO aq_private.replay_runs(id,preparation_id,acceleration) VALUES(ident,preparation,3600/seconds_per_hour);
 RETURN jsonb_build_object('id',ident,'state','pendente','cursor',-1,'revision',0,'seconds_per_hour',seconds_per_hour);
END $$;
REVOKE ALL ON FUNCTION aq_api.create_replay(text,text,integer) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION aq_api.create_replay(text,text,integer) TO aquagraph_worker;

-- Nova coluna ao final (CREATE OR REPLACE preserva colunas, opcoes e GRANT ao leitor).
CREATE OR REPLACE VIEW aq_operational.runs WITH (security_barrier=true) AS
 SELECT id AS replay_id,preparation_id,state,cursor,revision,started_at,last_real_at,error,
 3600/acceleration AS seconds_per_hour FROM aq_private.replay_runs;
