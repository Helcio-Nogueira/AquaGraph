-- TAV-02/TAV-03 / DEC-029: avaliacao agendada de riscos operacionais por amostra liberada.
-- Resultado heuristico declarado (nao modelo treinado, nao deteccao F10, nao vazamento confirmado).
-- Append-only: uma avaliacao por (reproducao, amostra, modelo); a referencia hidraulica nao muda.
CREATE TABLE aq_private.risk_assessments (
 replay_id text NOT NULL, sample_index integer NOT NULL,
 model_id text NOT NULL CHECK(length(model_id)>0),
 level text NOT NULL CHECK(level IN ('monitorar','atencao','acionar_equipe','indisponivel')),
 assessed_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 payload jsonb NOT NULL CHECK(jsonb_typeof(payload)='object'),
 PRIMARY KEY(replay_id,sample_index,model_id),
 FOREIGN KEY(replay_id,sample_index) REFERENCES aq_private.replay_releases(replay_id,sample_index)
);
CREATE TRIGGER immutable_risk_assessments BEFORE UPDATE OR DELETE OR TRUNCATE ON aq_private.risk_assessments
 FOR EACH STATEMENT EXECUTE FUNCTION aq_private.immutable_reference();

-- So aceita amostra ja liberada (linha em replay_releases). Repetir a gravacao nao duplica:
-- a primeira avaliacao prevalece e o retorno informa already_present/divergent.
-- analyzed_at recebe o instante da primeira avaliacao registrada e nao e sobrescrito.
CREATE FUNCTION aq_api.record_risk_assessment(replay text, sample integer, model text, risk_level text, body jsonb)
RETURNS jsonb LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog AS $$
DECLARE inserted integer; stored aq_private.risk_assessments%ROWTYPE;
BEGIN
 IF replay IS NULL OR sample IS NULL OR model IS NULL OR length(model)=0 OR risk_level IS NULL
 OR jsonb_typeof(body) IS DISTINCT FROM 'object' OR body->>'model_id' IS DISTINCT FROM model
 OR body->>'level' IS DISTINCT FROM risk_level OR body->>'sample_index' IS DISTINCT FROM sample::text THEN
  RAISE EXCEPTION 'Avaliacao invalida'; END IF;
 PERFORM 1 FROM aq_private.replay_releases WHERE replay_id=replay AND sample_index=sample FOR UPDATE;
 IF NOT FOUND THEN RAISE EXCEPTION 'Amostra nao liberada'; END IF;
 INSERT INTO aq_private.risk_assessments(replay_id,sample_index,model_id,level,payload)
 VALUES(replay,sample,model,risk_level,body) ON CONFLICT (replay_id,sample_index,model_id) DO NOTHING;
 GET DIAGNOSTICS inserted = ROW_COUNT;
 SELECT * INTO STRICT stored FROM aq_private.risk_assessments WHERE replay_id=replay AND sample_index=sample AND model_id=model;
 UPDATE aq_private.replay_releases SET analyzed_at=stored.assessed_at
  WHERE replay_id=replay AND sample_index=sample AND analyzed_at IS NULL;
 RETURN jsonb_build_object('replay_id',replay,'sample_index',sample,'model_id',model,'level',stored.level,
  'assessed_at',stored.assessed_at,'already_present',inserted=0,
  'divergent',inserted=0 AND (stored.level IS DISTINCT FROM risk_level OR stored.payload IS DISTINCT FROM body));
END $$;
REVOKE ALL ON FUNCTION aq_api.record_risk_assessment(text,integer,text,text,jsonb) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION aq_api.record_risk_assessment(text,integer,text,text,jsonb) TO aquagraph_worker;

-- Leitura: somente avaliacoes de amostras liberadas (juncao obrigatoria com samples/cursor).
CREATE VIEW aq_operational.risk_assessments WITH (security_barrier=true) AS
 SELECT s.replay_id,s.sample_index,s.simulated_at,s.available_at,a.model_id,a.level,a.assessed_at,a.payload
 FROM aq_operational.samples s
 JOIN aq_private.risk_assessments a ON a.replay_id=s.replay_id AND a.sample_index=s.sample_index;
-- Amostras liberadas ainda sem avaliacao registrada (analyzed_at nulo), para o servico agendado.
CREATE VIEW aq_operational.risk_pending WITH (security_barrier=true) AS
 SELECT replay_id,sample_index,simulated_at,available_at FROM aq_operational.samples WHERE analyzed_at IS NULL;
GRANT SELECT ON aq_operational.risk_assessments, aq_operational.risk_pending TO aquagraph_reader;
