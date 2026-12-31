-- DRAFT ONLY. Existing Control project; no application, login, grant seed or
-- privilege expansion authorized. Separate from cps_realdev_control preparation.
BEGIN;
CREATE ROLE cps_asset_analytics_owner NOLOGIN NOSUPERUSER NOCREATEROLE NOCREATEDB NOBYPASSRLS;
CREATE ROLE cps_asset_analytics_claim_cap NOLOGIN NOSUPERUSER NOCREATEROLE NOCREATEDB NOBYPASSRLS;
CREATE ROLE cps_asset_analytics_finalize_cap NOLOGIN NOSUPERUSER NOCREATEROLE NOCREATEDB NOBYPASSRLS;
CREATE ROLE cps_asset_analytics_verify_cap NOLOGIN NOSUPERUSER NOCREATEROLE NOCREATEDB NOBYPASSRLS;
GRANT cps_asset_analytics_owner TO cps_admin;
CREATE SCHEMA cps_asset_analytics AUTHORIZATION cps_asset_analytics_owner;
SET LOCAL ROLE cps_asset_analytics_owner;
REVOKE ALL ON SCHEMA cps_asset_analytics FROM PUBLIC;
CREATE DOMAIN cps_asset_analytics.hex64 AS text CHECK(VALUE ~ '^[0-9a-f]{64}$' AND VALUE<>repeat('0',64));
CREATE TABLE cps_asset_analytics.authorization (
    authorization_id text PRIMARY KEY CHECK(authorization_id ~ '^[0-9a-f]{32}$'),
    experiment text NOT NULL CHECK(experiment='ASSET-P1-D1-002'),
    phase text NOT NULL CHECK(phase='DEV'),
    purpose text NOT NULL CHECK(purpose IN ('FORMAL_DEV_ANALYSIS','SYNTHETIC_ANALYTICAL_REHEARSAL')),
    dataset_manifest cps_asset_analytics.hex64 NOT NULL,
    adjudication cps_asset_analytics.hex64 NOT NULL,
    runner_sha text NOT NULL CHECK(runner_sha ~ '^[0-9a-f]{40}$' AND runner_sha<>repeat('0',40)),
    code_sha cps_asset_analytics.hex64 NOT NULL,
    config_sha cps_asset_analytics.hex64 NOT NULL,
    dependencies_sha cps_asset_analytics.hex64 NOT NULL,
    freeze_sha cps_asset_analytics.hex64,
    -- Technical rehearsal is a distinct scope, never a formal authorization.
    CHECK((purpose='FORMAL_DEV_ANALYSIS' AND freeze_sha IS NOT NULL
        AND dataset_manifest='faae1e38fa02c05956da6aaa8b20b1c0bd90a95b8f8aa82e5546a8afcbb14050'
        AND adjudication='33f0a3e5c8655e57232e32f3a18514706a1a8f668d771cf5b4723695d319c0c1')
      OR (purpose='SYNTHETIC_ANALYTICAL_REHEARSAL' AND freeze_sha IS NULL
        AND dataset_manifest<>'faae1e38fa02c05956da6aaa8b20b1c0bd90a95b8f8aa82e5546a8afcbb14050'
        AND adjudication<>'33f0a3e5c8655e57232e32f3a18514706a1a8f668d771cf5b4723695d319c0c1')),
    scope_sha cps_asset_analytics.hex64 NOT NULL UNIQUE,
    approval_sha cps_asset_analytics.hex64 NOT NULL UNIQUE,
    claim_login name NOT NULL,
    finalize_login name NOT NULL,
    CHECK(claim_login<>finalize_login),
    not_before bigint NOT NULL,
    expires bigint NOT NULL CHECK(expires>not_before AND expires-not_before<=86400)
);
-- Owner/admin seed only after separate formal decision/Freeze OR explicit
-- artificial technical-validation authorization. Never promote a rehearsal row.
-- This draft deliberately provides no seed or issue function to runtime roles.
CREATE TABLE cps_asset_analytics.state (
    authorization_id text PRIMARY KEY REFERENCES cps_asset_analytics.authorization,
    status text NOT NULL CHECK(status IN ('CLAIMED','COMPLETE')),
    github_run_id bigint NOT NULL CHECK(github_run_id>0),
    attempt integer NOT NULL CHECK(attempt=1),
    claim_head cps_asset_analytics.hex64 NOT NULL,
    result_package_sha cps_asset_analytics.hex64,
    CHECK((status='CLAIMED' AND result_package_sha IS NULL) OR
          (status='COMPLETE' AND result_package_sha IS NOT NULL))
);
CREATE FUNCTION cps_asset_analytics.claim(
    p_id text,p_scope cps_asset_analytics.hex64,p_approval cps_asset_analytics.hex64,
    p_run bigint,p_attempt integer
) RETURNS cps_asset_analytics.hex64 LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog AS $$
DECLARE a cps_asset_analytics.authorization%ROWTYPE; h cps_asset_analytics.hex64; now_s bigint;
BEGIN
  SELECT * INTO STRICT a FROM cps_asset_analytics.authorization WHERE authorization_id=p_id FOR UPDATE;
  now_s := floor(extract(epoch FROM clock_timestamp()))::bigint;
  IF session_user IS DISTINCT FROM a.claim_login OR
     p_scope IS DISTINCT FROM a.scope_sha OR p_approval IS DISTINCT FROM a.approval_sha OR
     p_run IS NULL OR p_run<=0 OR p_attempt IS DISTINCT FROM 1 OR
     NOT(a.not_before<=now_s AND now_s<a.expires)
     THEN RAISE EXCEPTION 'analytical claim rejected'; END IF;
  h := encode(sha256(convert_to('ANALYTICAL-CLAIM|'||p_id||'|'||p_scope||'|'||p_approval||'|'||p_run||'|'||p_attempt,'UTF8')),'hex');
  -- PK and serialized authorization prevent another dispatch using same logical ID.
  INSERT INTO cps_asset_analytics.state(authorization_id,status,github_run_id,attempt,claim_head)
    VALUES(p_id,'CLAIMED',p_run,p_attempt,h);
  RETURN h;
END $$;
CREATE FUNCTION cps_asset_analytics.complete(
    p_id text,p_scope cps_asset_analytics.hex64,p_approval cps_asset_analytics.hex64,
    p_run bigint,p_attempt integer,p_claim cps_asset_analytics.hex64,p_package cps_asset_analytics.hex64
) RETURNS cps_asset_analytics.hex64 LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog AS $$
DECLARE a cps_asset_analytics.authorization%ROWTYPE; now_s bigint;
BEGIN
  SELECT * INTO STRICT a FROM cps_asset_analytics.authorization WHERE authorization_id=p_id FOR UPDATE;
  now_s := floor(extract(epoch FROM clock_timestamp()))::bigint;
  IF session_user IS DISTINCT FROM a.finalize_login OR
     p_scope IS DISTINCT FROM a.scope_sha OR p_approval IS DISTINCT FROM a.approval_sha OR
     p_package IS NULL OR NOT(a.not_before<=now_s AND now_s<a.expires)
     THEN RAISE EXCEPTION 'analytical completion rejected'; END IF;
  UPDATE cps_asset_analytics.state SET status='COMPLETE',result_package_sha=p_package
    WHERE authorization_id=p_id AND status='CLAIMED' AND github_run_id=p_run AND
    attempt=p_attempt AND claim_head=p_claim;
  IF NOT FOUND THEN RAISE EXCEPTION 'analytical completion rejected'; END IF;
  -- COMPLETE is only a verified result publication, not human adjudication/lock.
  RETURN p_package;
END $$;
REVOKE ALL ON ALL TABLES IN SCHEMA cps_asset_analytics FROM PUBLIC;
REVOKE ALL ON ALL FUNCTIONS IN SCHEMA cps_asset_analytics FROM PUBLIC;
GRANT USAGE ON SCHEMA cps_asset_analytics TO cps_asset_analytics_claim_cap,cps_asset_analytics_finalize_cap,cps_asset_analytics_verify_cap;
GRANT EXECUTE ON FUNCTION cps_asset_analytics.claim(text,cps_asset_analytics.hex64,cps_asset_analytics.hex64,bigint,integer) TO cps_asset_analytics_claim_cap;
GRANT EXECUTE ON FUNCTION cps_asset_analytics.complete(text,cps_asset_analytics.hex64,cps_asset_analytics.hex64,bigint,integer,cps_asset_analytics.hex64,cps_asset_analytics.hex64) TO cps_asset_analytics_finalize_cap;
GRANT SELECT ON cps_asset_analytics.authorization,cps_asset_analytics.state TO cps_asset_analytics_verify_cap;
-- No RESET/DELETE/automatic retry. No tables/functions/roles modified in preparation schema.
RESET ROLE;
COMMIT;
