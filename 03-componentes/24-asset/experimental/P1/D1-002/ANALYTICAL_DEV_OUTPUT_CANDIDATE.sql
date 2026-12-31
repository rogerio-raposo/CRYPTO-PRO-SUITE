-- DRAFT / NOT APPLIED. Existing DEV PostgreSQL only, no Control or preparation schema change.
-- No login, seed, runtime credentials, workflow or formal access authorized.
BEGIN;
CREATE ROLE cps_asset_output_owner NOLOGIN NOSUPERUSER NOCREATEROLE NOCREATEDB NOBYPASSRLS;
CREATE ROLE cps_asset_output_publish_cap NOLOGIN NOSUPERUSER NOCREATEROLE NOCREATEDB NOBYPASSRLS;
CREATE ROLE cps_asset_output_verify_cap NOLOGIN NOSUPERUSER NOCREATEROLE NOCREATEDB NOBYPASSRLS;
CREATE ROLE cps_asset_output_delivery_cap NOLOGIN NOSUPERUSER NOCREATEROLE NOCREATEDB NOBYPASSRLS;
CREATE ROLE cps_asset_output_answer_cap NOLOGIN NOSUPERUSER NOCREATEROLE NOCREATEDB NOBYPASSRLS;
GRANT cps_asset_output_owner TO cps_admin;
CREATE SCHEMA cps_asset_output AUTHORIZATION cps_asset_output_owner;
SET LOCAL ROLE cps_asset_output_owner;
REVOKE ALL ON SCHEMA cps_asset_output FROM PUBLIC;
CREATE DOMAIN cps_asset_output.hex64 AS text CHECK(VALUE ~ '^[0-9a-f]{64}$' AND VALUE<>repeat('0',64));
-- Admin-only seed, bound to same approved Control scope; actual aggregate cap
-- defined at readiness/Freeze, never inferred from this hard ceiling.
CREATE TABLE cps_asset_output.scope (
    authorization_id text PRIMARY KEY CHECK(authorization_id ~ '^[0-9a-f]{32}$'),
    experiment text NOT NULL CHECK(experiment='ASSET-P1-D1-002'),
    phase text NOT NULL CHECK(phase='DEV'),
    purpose text NOT NULL CHECK(purpose IN ('FORMAL_DEV_ANALYSIS','SYNTHETIC_ANALYTICAL_REHEARSAL')),
    scope_sha cps_asset_output.hex64 NOT NULL UNIQUE,
    publish_login name NOT NULL, verify_login name NOT NULL,
    delivery_login name NOT NULL, answer_login name NOT NULL,
    active boolean NOT NULL DEFAULT true,
    max_total_bytes bigint NOT NULL CHECK(max_total_bytes BETWEEN 1 AND 268435456),
    CHECK(purpose<>'SYNTHETIC_ANALYTICAL_REHEARSAL' OR max_total_bytes<=8388608),
    CHECK(publish_login<>verify_login AND publish_login<>delivery_login AND publish_login<>answer_login
      AND verify_login<>delivery_login AND verify_login<>answer_login AND delivery_login<>answer_login)
);
-- One active formal output scope at a time. Admin closes the prior scope after
-- terminal reconciliation; rows/packages retained. No runtime enable/reset.
CREATE UNIQUE INDEX one_active_output_scope ON cps_asset_output.scope(active) WHERE active;
CREATE TABLE cps_asset_output.package (
    authorization_id text NOT NULL REFERENCES cps_asset_output.scope,
    stage text NOT NULL CHECK(stage IN ('RESULT','REVIEW','ANSWERS')),
    result_sha cps_asset_output.hex64 NOT NULL,
    prior_sha cps_asset_output.hex64,
    package_sha cps_asset_output.hex64 NOT NULL UNIQUE,
    manifest bytea NOT NULL CHECK(octet_length(manifest) BETWEEN 1 AND 65536),
    doc1 bytea NOT NULL CHECK(octet_length(doc1)>0),
    doc2 bytea,
    PRIMARY KEY(authorization_id,stage),
    CHECK((stage='RESULT' AND prior_sha IS NULL AND doc2 IS NULL) OR
          (stage='REVIEW' AND prior_sha IS NOT NULL AND doc2 IS NOT NULL AND octet_length(doc2)>0) OR
          (stage='ANSWERS' AND prior_sha IS NOT NULL AND doc2 IS NULL))
);
-- Internal function, never executable by a runtime role. Serializes aggregate
-- byte accounting and previous-stage identity on the one authorization row.
CREATE FUNCTION cps_asset_output.publish_impl(
    p_id text,p_scope cps_asset_output.hex64,p_stage text,p_result cps_asset_output.hex64,
    p_prior cps_asset_output.hex64,p_manifest bytea,p_doc1 bytea,p_doc2 bytea
) RETURNS cps_asset_output.hex64 LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog AS $$
DECLARE a cps_asset_output.scope%ROWTYPE; parent cps_asset_output.package%ROWTYPE;
    h cps_asset_output.hex64; objs jsonb; expected jsonb; used_bytes bigint; new_bytes bigint;
    prior_stage text; name1 text;
BEGIN
    SELECT * INTO STRICT a FROM cps_asset_output.scope WHERE authorization_id=p_id FOR UPDATE;
    IF NOT a.active OR p_scope IS DISTINCT FROM a.scope_sha
       OR session_user IS DISTINCT FROM (CASE WHEN p_stage='ANSWERS' THEN a.answer_login ELSE a.publish_login END)
       OR p_stage IS NULL OR p_stage NOT IN ('RESULT','REVIEW','ANSWERS')
       OR p_result IS NULL OR p_manifest IS NULL OR p_doc1 IS NULL
       OR octet_length(p_manifest) NOT BETWEEN 1 AND 65536 OR octet_length(p_doc1)=0
       OR (p_stage='REVIEW' AND (p_doc2 IS NULL OR octet_length(p_doc2)=0))
       OR (p_stage<>'REVIEW' AND p_doc2 IS NOT NULL)
       THEN RAISE EXCEPTION 'analytical output scope rejected'; END IF;
    IF p_stage='RESULT' THEN
        IF p_prior IS NOT NULL THEN RAISE EXCEPTION 'analytical output predecessor rejected'; END IF;
        name1 := 'result.json';
    ELSE
        prior_stage := CASE WHEN p_stage='REVIEW' THEN 'RESULT' ELSE 'REVIEW' END;
        SELECT * INTO STRICT parent FROM cps_asset_output.package
          WHERE authorization_id=p_id AND stage=prior_stage;
        IF p_prior IS DISTINCT FROM parent.package_sha OR p_result IS DISTINCT FROM parent.result_sha
           THEN RAISE EXCEPTION 'analytical output predecessor rejected'; END IF;
        name1 := CASE WHEN p_stage='REVIEW' THEN 'binding.json' ELSE 'answers.json' END;
    END IF;
    new_bytes := octet_length(p_manifest)::bigint+octet_length(p_doc1)::bigint+coalesce(octet_length(p_doc2),0)::bigint;
    SELECT coalesce(sum(octet_length(manifest)::bigint+octet_length(doc1)::bigint+coalesce(octet_length(doc2),0)::bigint),0)
      INTO used_bytes FROM cps_asset_output.package WHERE authorization_id=p_id;
    IF new_bytes>a.max_total_bytes-used_bytes THEN RAISE EXCEPTION 'analytical output cap exceeded'; END IF;
    objs := jsonb_build_array(jsonb_build_object('name',name1,'bytes',octet_length(p_doc1),'sha256',encode(sha256(p_doc1),'hex')));
    IF p_stage='REVIEW' THEN
      objs := objs||jsonb_build_array(jsonb_build_object('name','packet.json','bytes',octet_length(p_doc2),'sha256',encode(sha256(p_doc2),'hex')));
    END IF;
    expected := jsonb_build_object('experiment',a.experiment,'phase','DEV','mode',CASE WHEN a.purpose='FORMAL_DEV_ANALYSIS' THEN 'REAL_DEV_ANALYTICAL_CANDIDATE' ELSE 'SYNTHETIC_ONLY' END,
        'stage',p_stage,'scope_sha',p_scope,'result_sha256',p_result,'prior_sha256',p_prior,'objects',objs);
    -- JSONB equality checks content/roster; canonical bytes and semantic linkage
    -- are independently checked by finalizer (JSONB cannot prove canonicalization).
    IF convert_from(p_manifest,'UTF8')::jsonb IS DISTINCT FROM expected
       THEN RAISE EXCEPTION 'analytical output manifest rejected'; END IF;
    h := encode(sha256(p_manifest),'hex');
    INSERT INTO cps_asset_output.package(authorization_id,stage,result_sha,prior_sha,package_sha,manifest,doc1,doc2)
      VALUES(p_id,p_stage,p_result,p_prior,h,p_manifest,p_doc1,p_doc2);
    RETURN h;
END $$;
CREATE FUNCTION cps_asset_output.publish_result_review(
    p_id text,p_scope cps_asset_output.hex64,p_stage text,p_result cps_asset_output.hex64,
    p_prior cps_asset_output.hex64,p_manifest bytea,p_doc1 bytea,p_doc2 bytea
) RETURNS cps_asset_output.hex64 LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog AS $$
BEGIN
    IF p_stage IS NULL OR p_stage NOT IN ('RESULT','REVIEW') THEN RAISE EXCEPTION 'stage rejected'; END IF;
    RETURN cps_asset_output.publish_impl(p_id,p_scope,p_stage,p_result,p_prior,p_manifest,p_doc1,p_doc2);
END $$;
CREATE FUNCTION cps_asset_output.publish_answers(
    p_id text,p_scope cps_asset_output.hex64,p_result cps_asset_output.hex64,
    p_prior cps_asset_output.hex64,p_manifest bytea,p_doc1 bytea
) RETURNS cps_asset_output.hex64 LANGUAGE sql SECURITY DEFINER SET search_path=pg_catalog AS $$
    SELECT cps_asset_output.publish_impl(p_id,p_scope,'ANSWERS',p_result,p_prior,p_manifest,p_doc1,NULL);
$$;
CREATE FUNCTION cps_asset_output.read_package(p_id text,p_scope cps_asset_output.hex64,p_stage text)
RETURNS TABLE(package_sha cps_asset_output.hex64,manifest bytea,doc1 bytea,doc2 bytea)
LANGUAGE sql SECURITY DEFINER SET search_path=pg_catalog AS $$
    SELECT p.package_sha,p.manifest,p.doc1,p.doc2 FROM cps_asset_output.package p
      JOIN cps_asset_output.scope a USING(authorization_id)
      WHERE p.authorization_id=p_id AND a.scope_sha=p_scope AND a.active AND a.verify_login=session_user AND p.stage=p_stage;
$$;
-- Delivery role receives ONLY the already verified packet identity and bytes.
-- Trusted orchestrator supplies verified package pin; owner identity checked
-- by delivery service outside this database, never broad credentials to owner.
CREATE FUNCTION cps_asset_output.read_packet(p_id text,p_scope cps_asset_output.hex64,p_package cps_asset_output.hex64)
RETURNS TABLE(packet_sha text,packet bytea)
LANGUAGE sql SECURITY DEFINER SET search_path=pg_catalog AS $$
    SELECT encode(sha256(p.doc2),'hex'),p.doc2 FROM cps_asset_output.package p
      JOIN cps_asset_output.scope a USING(authorization_id)
      WHERE p.authorization_id=p_id AND a.scope_sha=p_scope AND a.active AND a.delivery_login=session_user AND p.stage='REVIEW' AND p.package_sha=p_package;
$$;
REVOKE ALL ON ALL TABLES IN SCHEMA cps_asset_output FROM PUBLIC;
REVOKE ALL ON ALL FUNCTIONS IN SCHEMA cps_asset_output FROM PUBLIC;
GRANT USAGE ON SCHEMA cps_asset_output TO cps_asset_output_publish_cap,cps_asset_output_verify_cap,cps_asset_output_delivery_cap,cps_asset_output_answer_cap;
GRANT EXECUTE ON FUNCTION cps_asset_output.publish_result_review(text,cps_asset_output.hex64,text,cps_asset_output.hex64,cps_asset_output.hex64,bytea,bytea,bytea) TO cps_asset_output_publish_cap;
GRANT EXECUTE ON FUNCTION cps_asset_output.publish_answers(text,cps_asset_output.hex64,cps_asset_output.hex64,cps_asset_output.hex64,bytea,bytea) TO cps_asset_output_answer_cap;
GRANT EXECUTE ON FUNCTION cps_asset_output.read_package(text,cps_asset_output.hex64,text) TO cps_asset_output_verify_cap;
GRANT EXECUTE ON FUNCTION cps_asset_output.read_packet(text,cps_asset_output.hex64,cps_asset_output.hex64) TO cps_asset_output_delivery_cap;
-- No direct runtime table grant, seed/reset/delete/update, no prep grants.
RESET ROLE;
COMMIT;
