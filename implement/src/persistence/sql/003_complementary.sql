-- Integração complementar F01: referência mock separada, sem alterar hidráulica.
CREATE TABLE aq_private.complementary_datasets (
 id text PRIMARY KEY, preparation_id text NOT NULL REFERENCES aq_private.hydraulic_preparations(id),
 manifest_sha256 text NOT NULL CHECK(manifest_sha256 ~ '^[0-9a-f]{64}$'),
 payload_sha256 text NOT NULL CHECK(payload_sha256 ~ '^[0-9a-f]{64}$'),
 manifest jsonb NOT NULL CHECK(manifest->>'fonte'='mock' AND manifest->>'dataset_version'='1'),
 report jsonb NOT NULL, imported_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 UNIQUE(preparation_id,manifest_sha256)
);
CREATE TABLE aq_private.complementary_records (
 dataset_id text NOT NULL REFERENCES aq_private.complementary_datasets(id),
 ordinal integer NOT NULL, kind text NOT NULL CHECK(kind IN ('atributos','eventos','inspecoes','intervencoes','sensores_acusticos')),
 record_id text NOT NULL CHECK(length(record_id)>0), trecho_id text NOT NULL CHECK(length(trecho_id)>0),
 known_at timestamptz NOT NULL, data jsonb NOT NULL CHECK(data->>'fonte'='mock'),
 sem_vinculo boolean NOT NULL, conflito boolean NOT NULL, PRIMARY KEY(dataset_id,ordinal)
);
CREATE TRIGGER immutable_complementary_datasets BEFORE UPDATE OR DELETE OR TRUNCATE ON aq_private.complementary_datasets
 FOR EACH STATEMENT EXECUTE FUNCTION aq_private.immutable_reference();
CREATE TRIGGER immutable_complementary_records BEFORE UPDATE OR DELETE OR TRUNCATE ON aq_private.complementary_records
 FOR EACH STATEMENT EXECUTE FUNCTION aq_private.immutable_reference();

CREATE FUNCTION aq_api.import_complementary(payload jsonb) RETURNS jsonb LANGUAGE plpgsql
SECURITY DEFINER SET search_path=pg_catalog AS $$
DECLARE ident text := payload->>'id'; preparation text := payload->>'preparation_id'; old_row aq_private.complementary_datasets;
 r jsonb; position integer := 0; network_hash text; orphan boolean;
BEGIN
 IF ident IS NULL OR length(ident)=0 OR payload->'manifest'->>'fonte' IS DISTINCT FROM 'mock'
 OR payload->'manifest'->>'dataset_version' IS DISTINCT FROM '1'
 OR payload->'manifest'->>'sector_id' IS DISTINCT FROM 'net3'
 OR jsonb_typeof(payload->'records') IS DISTINCT FROM 'array' THEN RAISE EXCEPTION 'Dataset invalido'; END IF;
 PERFORM pg_advisory_xact_lock(hashtextextended(preparation||':'||(payload->>'manifest_sha256'),0));
 SELECT * INTO old_row FROM aq_private.complementary_datasets WHERE preparation_id=preparation AND manifest_sha256=payload->>'manifest_sha256';
 IF FOUND THEN
  IF old_row.id IS DISTINCT FROM ident OR old_row.payload_sha256 IS DISTINCT FROM payload->>'payload_sha256' THEN
   RAISE EXCEPTION 'Dataset existente divergente'; END IF;
  RETURN jsonb_build_object('id',ident,'already_present',true,'report',old_row.report);
 END IF;
 SELECT network_sha256 INTO network_hash FROM aq_private.hydraulic_preparations WHERE id=preparation;
 IF network_hash IS NULL OR network_hash IS DISTINCT FROM payload->'manifest'->>'network_sha256' THEN
  RAISE EXCEPTION 'Preparacao/rede divergente'; END IF;
 INSERT INTO aq_private.complementary_datasets(id,preparation_id,manifest_sha256,payload_sha256,manifest,report)
 VALUES(ident,preparation,payload->>'manifest_sha256',payload->>'payload_sha256',payload->'manifest',payload->'report');
 FOR r IN SELECT value FROM jsonb_array_elements(payload->'records') LOOP
  IF r->'data'->>'fonte' IS DISTINCT FROM 'mock' OR r->>'trecho_id' IS DISTINCT FROM r->'data'->>'trecho_id'
  OR (r->>'known_at')::timestamptz IS DISTINCT FROM (r->'data'->>'atualizado_em')::timestamptz
  OR (r->>'known_at')::timestamptz > (payload->'manifest'->>'reference_time')::timestamptz THEN
   RAISE EXCEPTION 'Registro complementar invalido'; END IF;
  SELECT NOT EXISTS(SELECT 1 FROM aq_private.hydraulic_link_results WHERE preparation_id=preparation
   AND sample_index=0 AND link_type='Pipe' AND link_id=r->>'trecho_id') INTO orphan;
  INSERT INTO aq_private.complementary_records VALUES(ident,position,r->>'kind',r->>'record_id',r->>'trecho_id',
    (r->>'known_at')::timestamptz,r->'data',orphan OR (r->>'sem_vinculo')::boolean,(r->>'conflito')::boolean);
  position := position+1;
 END LOOP;
 RETURN jsonb_build_object('id',ident,'already_present',false,'report',payload->'report');
END $$;
REVOKE ALL ON FUNCTION aq_api.import_complementary(jsonb) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION aq_api.import_complementary(jsonb) TO aquagraph_preparer;

CREATE VIEW aq_operational.complementary_records WITH (security_barrier=true) AS
 SELECT s.replay_id,s.sample_index,s.simulated_at,d.id AS dataset_id,r.ordinal,r.kind,r.record_id,
 r.trecho_id,r.known_at,r.data,r.sem_vinculo,r.conflito,d.imported_at,
 d.manifest->>'generator_version' AS generator_version,d.manifest->>'seed' AS seed
 FROM aq_operational.samples s
 JOIN aq_private.complementary_datasets d ON d.preparation_id=s.preparation_id
 JOIN aq_private.complementary_records r ON r.dataset_id=d.id AND r.known_at<=s.simulated_at;
GRANT SELECT ON aq_operational.complementary_records TO aquagraph_reader;
