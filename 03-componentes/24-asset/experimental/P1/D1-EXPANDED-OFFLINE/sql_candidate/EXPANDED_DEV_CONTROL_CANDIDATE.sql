-- CP168 CANDIDATE, NOT APPLIED. Adapted CP60 separate expanded DEV scope. No seed, grants, LOGIN or formal authorization.
BEGIN;
CREATE ROLE cps_expdev_control_owner NOLOGIN NOSUPERUSER NOCREATEROLE NOCREATEDB NOBYPASSRLS;
CREATE ROLE cps_expdev_authority_cap NOLOGIN NOSUPERUSER NOCREATEROLE NOCREATEDB NOBYPASSRLS;
CREATE ROLE cps_expdev_claim_cap NOLOGIN NOSUPERUSER NOCREATEROLE NOCREATEDB NOBYPASSRLS;
CREATE ROLE cps_expdev_control_verify_cap NOLOGIN NOSUPERUSER NOCREATEROLE NOCREATEDB NOBYPASSRLS;
GRANT cps_expdev_control_owner TO cps_admin;
CREATE SCHEMA cps_expdev_control AUTHORIZATION cps_expdev_control_owner;
SET LOCAL ROLE cps_expdev_control_owner;
REVOKE ALL ON SCHEMA cps_expdev_control FROM PUBLIC;
CREATE DOMAIN cps_expdev_control.hex64 AS text CHECK (VALUE ~ '^[0-9a-f]{64}$');
CREATE TABLE cps_expdev_control.epoch (
    epoch_id text PRIMARY KEY CHECK (epoch_id ~ '^EXP-DEV-[A-Z0-9-]{1,48}$'),
    run_id text NOT NULL UNIQUE CHECK (run_id ~ '^[0-9a-f]{32}$'),
    experiment text NOT NULL CHECK (experiment = 'ASSET-P1-D1-EXPANDED-001'),
    mode text NOT NULL CHECK (mode = 'REAL_DEV_PREPARATION_ONLY'),
    phase text NOT NULL CHECK (phase = 'DEV'),
    is_authorization boolean NOT NULL CHECK (is_authorization = true),
    formal_execution_authorized boolean NOT NULL CHECK (NOT formal_execution_authorized),
    plan_sha cps_expdev_control.hex64 NOT NULL CHECK (plan_sha = 'dfc6303cdbca3f0812a6e86c1f6a003293afa2b1a557620be5766162a344eeff'),
    eligibility_sha cps_expdev_control.hex64 NOT NULL CHECK
      (eligibility_sha = '0f825be1dc54c5d9579912f705cdae4358f7f3609c9c80ae3316e7bf56f74f99'),
    code_sha cps_expdev_control.hex64 NOT NULL,
    scope_sha cps_expdev_control.hex64 NOT NULL UNIQUE,
    seed_head cps_expdev_control.hex64 NOT NULL,
    seed_git_sha text NOT NULL CHECK (seed_git_sha ~ '^[0-9a-f]{40}$'),
    signing_pub cps_expdev_control.hex64 NOT NULL,
    audience text NOT NULL CHECK (audience = 'DEV_PREPARATION_ONLY')
);
-- Seed only enumerated real preparation epochs via administrator; no runtime INSERT
-- on epoch. State is separate and mutated only by fixed functions.
CREATE TABLE cps_expdev_control.state (
    epoch_id text PRIMARY KEY REFERENCES cps_expdev_control.epoch,
    status text NOT NULL CHECK (status IN ('ISSUED','CLAIMED','COMPLETE')),
    grant_sha cps_expdev_control.hex64 NOT NULL,
    not_before bigint NOT NULL,
    expires bigint NOT NULL CHECK (expires > not_before AND expires-not_before <= 3600),
    claim_head cps_expdev_control.hex64,
    manifest_sha cps_expdev_control.hex64,
    receipt_sha cps_expdev_control.hex64,
    CHECK (
      (status='ISSUED' AND claim_head IS NULL AND manifest_sha IS NULL AND receipt_sha IS NULL) OR
      (status='CLAIMED' AND claim_head IS NOT NULL AND manifest_sha IS NULL AND receipt_sha IS NULL) OR
      (status='COMPLETE' AND claim_head IS NOT NULL AND manifest_sha IS NOT NULL AND receipt_sha IS NOT NULL)
    )
);
CREATE TABLE cps_expdev_control.event (
    epoch_id text NOT NULL REFERENCES cps_expdev_control.epoch,
    seq smallint NOT NULL CHECK (seq BETWEEN 1 AND 3),
    action text NOT NULL CHECK ((seq=1 AND action='ISSUE') OR
                                 (seq=2 AND action='CLAIM') OR (seq=3 AND action='COMPLETE')),
    event_head cps_expdev_control.hex64 NOT NULL,
    recorded_at timestamptz NOT NULL DEFAULT pg_catalog.clock_timestamp(),
    PRIMARY KEY(epoch_id,seq)
);

CREATE FUNCTION cps_expdev_control.issue(
  p_epoch text, p_run text, p_scope cps_expdev_control.hex64,
  p_seed cps_expdev_control.hex64, p_git text, p_grant cps_expdev_control.hex64,
  p_not_before bigint, p_expires bigint
) RETURNS void LANGUAGE plpgsql SECURITY DEFINER SET search_path = pg_catalog AS $$
DECLARE e cps_expdev_control.epoch%ROWTYPE; now_s bigint;
BEGIN
  SELECT * INTO STRICT e FROM cps_expdev_control.epoch WHERE epoch_id=p_epoch FOR UPDATE;
  now_s := floor(extract(epoch FROM clock_timestamp()))::bigint;
  IF p_run IS DISTINCT FROM e.run_id OR p_scope IS DISTINCT FROM e.scope_sha
    OR p_seed IS DISTINCT FROM e.seed_head OR p_git IS DISTINCT FROM e.seed_git_sha
    OR p_grant IS NULL OR p_not_before IS NULL OR p_expires IS NULL
    OR NOT (p_not_before <= now_s AND now_s < p_expires AND p_expires-p_not_before BETWEEN 1 AND 3600)
    THEN RAISE EXCEPTION 'scope or validity rejected'; END IF;
  -- Only authority role can issue. Unique epoch prevents second issue.
  INSERT INTO cps_expdev_control.state(epoch_id,status,grant_sha,not_before,expires)
    VALUES(p_epoch,'ISSUED',p_grant,p_not_before,p_expires);
  INSERT INTO cps_expdev_control.event(epoch_id,seq,action,event_head) VALUES(p_epoch,1,'ISSUE',p_grant);
END $$;

CREATE FUNCTION cps_expdev_control.claim(
  p_epoch text, p_run text, p_scope cps_expdev_control.hex64,
  p_seed cps_expdev_control.hex64, p_git text, p_grant cps_expdev_control.hex64
) RETURNS cps_expdev_control.hex64 LANGUAGE plpgsql SECURITY DEFINER SET search_path = pg_catalog AS $$
DECLARE e cps_expdev_control.epoch%ROWTYPE; s cps_expdev_control.state%ROWTYPE;
        now_s bigint; h cps_expdev_control.hex64;
BEGIN
  SELECT * INTO STRICT e FROM cps_expdev_control.epoch WHERE epoch_id=p_epoch;
  SELECT * INTO STRICT s FROM cps_expdev_control.state WHERE epoch_id=p_epoch FOR UPDATE;
  now_s := floor(extract(epoch FROM clock_timestamp()))::bigint;
  IF s.status <> 'ISSUED' OR p_run IS DISTINCT FROM e.run_id
    OR p_scope IS DISTINCT FROM e.scope_sha OR p_seed IS DISTINCT FROM e.seed_head
    OR p_git IS DISTINCT FROM e.seed_git_sha OR p_grant IS DISTINCT FROM s.grant_sha
    OR NOT (s.not_before <= now_s AND now_s < s.expires)
    THEN RAISE EXCEPTION 'claim rejected'; END IF;
  h := encode(sha256(convert_to('EXP-DEV-CLAIM|'||p_epoch||'|'||p_run||'|'||
       p_scope||'|'||p_seed||'|'||p_git||'|'||p_grant,'UTF8')),'hex');
  UPDATE cps_expdev_control.state SET status='CLAIMED', claim_head=h WHERE epoch_id=p_epoch;
  INSERT INTO cps_expdev_control.event(epoch_id,seq,action,event_head) VALUES(p_epoch,2,'CLAIM',h);
  RETURN h;
END $$;

CREATE FUNCTION cps_expdev_control.finish(
  p_epoch text, p_run text, p_scope cps_expdev_control.hex64,
  p_grant cps_expdev_control.hex64, p_claim cps_expdev_control.hex64,
  p_manifest cps_expdev_control.hex64, p_receipt cps_expdev_control.hex64
) RETURNS void LANGUAGE plpgsql SECURITY DEFINER SET search_path = pg_catalog AS $$
DECLARE e cps_expdev_control.epoch%ROWTYPE; s cps_expdev_control.state%ROWTYPE; now_s bigint;
BEGIN
  SELECT * INTO STRICT e FROM cps_expdev_control.epoch WHERE epoch_id=p_epoch;
  SELECT * INTO STRICT s FROM cps_expdev_control.state WHERE epoch_id=p_epoch FOR UPDATE;
  now_s := floor(extract(epoch FROM clock_timestamp()))::bigint;
  IF s.status <> 'CLAIMED' OR p_run IS DISTINCT FROM e.run_id
    OR p_scope IS DISTINCT FROM e.scope_sha OR p_grant IS DISTINCT FROM s.grant_sha
    OR p_claim IS DISTINCT FROM s.claim_head OR p_manifest IS NULL OR p_receipt IS NULL
    OR NOT (s.not_before <= now_s AND now_s < s.expires)
    THEN RAISE EXCEPTION 'terminal rejected'; END IF;
  -- Only terminal authority. Signature/independent object verification outside SQL.
  -- COMPLETE is NOT published/eligible. No recovery/reset or automatic retry path.
  UPDATE cps_expdev_control.state SET status='COMPLETE',manifest_sha=p_manifest,
    receipt_sha=p_receipt WHERE epoch_id=p_epoch;
  INSERT INTO cps_expdev_control.event(epoch_id,seq,action,event_head) VALUES(p_epoch,3,'COMPLETE',p_receipt);
END $$;

REVOKE ALL ON ALL TABLES IN SCHEMA cps_expdev_control FROM PUBLIC;
REVOKE ALL ON ALL FUNCTIONS IN SCHEMA cps_expdev_control FROM PUBLIC;
GRANT USAGE ON SCHEMA cps_expdev_control TO cps_expdev_authority_cap,cps_expdev_claim_cap,cps_expdev_control_verify_cap;
GRANT EXECUTE ON FUNCTION cps_expdev_control.issue(text,text,cps_expdev_control.hex64,cps_expdev_control.hex64,text,cps_expdev_control.hex64,bigint,bigint),
  cps_expdev_control.finish(text,text,cps_expdev_control.hex64,cps_expdev_control.hex64,cps_expdev_control.hex64,cps_expdev_control.hex64,cps_expdev_control.hex64)
  TO cps_expdev_authority_cap;
GRANT EXECUTE ON FUNCTION cps_expdev_control.claim(text,text,cps_expdev_control.hex64,cps_expdev_control.hex64,text,cps_expdev_control.hex64) TO cps_expdev_claim_cap;
GRANT SELECT ON cps_expdev_control.epoch,cps_expdev_control.state,cps_expdev_control.event TO cps_expdev_control_verify_cap;
-- No LOGIN, passwords or live grant in this migration. Explicit separate
-- credential provisioning only, with membership in exactly one capability.
RESET ROLE;
CREATE ROLE cps_expdev_authority_login NOLOGIN NOSUPERUSER NOCREATEROLE NOCREATEDB NOBYPASSRLS;
CREATE ROLE cps_expdev_claim_login NOLOGIN NOSUPERUSER NOCREATEROLE NOCREATEDB NOBYPASSRLS;
CREATE ROLE cps_expdev_control_verify_login NOLOGIN NOSUPERUSER NOCREATEROLE NOCREATEDB NOBYPASSRLS;
GRANT cps_expdev_authority_cap TO cps_expdev_authority_login;
GRANT cps_expdev_claim_cap TO cps_expdev_claim_login;
GRANT cps_expdev_control_verify_cap TO cps_expdev_control_verify_login;
COMMIT;

