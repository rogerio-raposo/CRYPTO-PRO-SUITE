-- Connected Neon homologation 01. SYNTHETIC ONLY; never run on OES, formal phases or arbitrary DB.
-- Executed in one transaction on the dedicated new cps_asset database, as migration administrator.
-- Role groups NOLOGIN, no actual runtime credentials. Not an operational migration. Do not replay on an existing schema.
CREATE SCHEMA cps_hom;

REVOKE ALL ON SCHEMA cps_hom FROM PUBLIC;

CREATE ROLE cps_hom_issuer NOLOGIN NOINHERIT;

CREATE ROLE cps_hom_executor NOLOGIN NOINHERIT;

CREATE ROLE cps_hom_verifier NOLOGIN NOINHERIT;

GRANT cps_hom_issuer, cps_hom_executor, cps_hom_verifier TO cps_admin;

GRANT USAGE ON SCHEMA cps_hom TO cps_hom_issuer,cps_hom_executor,cps_hom_verifier;

CREATE TABLE cps_hom.runs (run_id text PRIMARY KEY, phase text NOT NULL CHECK(phase='DEV'), mode text NOT NULL CHECK(mode='SYNTHETIC_ONLY'), state text NOT NULL CHECK(state IN ('READY','CLAIMED','COMPLETE')), head text NOT NULL CHECK(head ~ '^[0-9a-f]{64}$'), expires_at timestamptz NOT NULL, manifest_sha text CHECK(manifest_sha ~ '^[0-9a-f]{64}$'));

CREATE TABLE cps_hom.journal (run_id text NOT NULL REFERENCES cps_hom.runs(run_id), action text NOT NULL CHECK(action IN ('ISSUE','CLAIM','COMPLETE')), previous_head text, head text NOT NULL CHECK(head ~ '^[0-9a-f]{64}$'), occurred_at timestamptz NOT NULL DEFAULT clock_timestamp(), PRIMARY KEY(run_id,action), UNIQUE(head));

CREATE FUNCTION cps_hom.issue(p_run text,p_phase text,p_head text,p_expires timestamptz) RETURNS text LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog AS $$ BEGIN IF p_phase IS DISTINCT FROM 'DEV' OR p_expires IS NULL OR p_expires<=clock_timestamp() OR p_expires>clock_timestamp()+interval '1 hour' THEN RAISE EXCEPTION 'scope or expiry'; END IF; INSERT INTO cps_hom.runs VALUES(p_run,p_phase,'SYNTHETIC_ONLY','READY',p_head,p_expires,NULL); INSERT INTO cps_hom.journal(run_id,action,previous_head,head) VALUES(p_run,'ISSUE',NULL,p_head); RETURN p_head; END $$;

CREATE FUNCTION cps_hom.claim(p_run text,p_phase text,p_expected text) RETURNS text LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog AS $$ DECLARE n text; BEGIN IF p_phase IS DISTINCT FROM 'DEV' THEN RETURN NULL; END IF; UPDATE cps_hom.runs SET state='CLAIMED',head=encode(sha256(convert_to(head||':'||run_id||':CLAIM','UTF8')),'hex') WHERE run_id=p_run AND phase=p_phase AND state='READY' AND head=p_expected AND expires_at>clock_timestamp() RETURNING head INTO n; IF n IS NOT NULL THEN INSERT INTO cps_hom.journal(run_id,action,previous_head,head) VALUES(p_run,'CLAIM',p_expected,n); END IF; RETURN n; END $$;

CREATE FUNCTION cps_hom.finish(p_run text,p_expected text,p_manifest text) RETURNS text LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog AS $$ DECLARE n text; BEGIN IF p_manifest IS NULL OR p_manifest !~ '^[0-9a-f]{64}$' THEN RAISE EXCEPTION 'manifest'; END IF; UPDATE cps_hom.runs SET state='COMPLETE',manifest_sha=p_manifest,head=encode(sha256(convert_to(head||':'||p_manifest||':COMPLETE','UTF8')),'hex') WHERE run_id=p_run AND state='CLAIMED' AND head=p_expected AND expires_at>clock_timestamp() RETURNING head INTO n; IF n IS NOT NULL THEN INSERT INTO cps_hom.journal(run_id,action,previous_head,head) VALUES(p_run,'COMPLETE',p_expected,n); END IF; RETURN n; END $$;

REVOKE ALL ON FUNCTION cps_hom.issue(text,text,text,timestamptz),cps_hom.claim(text,text,text),cps_hom.finish(text,text,text) FROM PUBLIC;

GRANT EXECUTE ON FUNCTION cps_hom.issue(text,text,text,timestamptz),cps_hom.finish(text,text,text) TO cps_hom_issuer;

GRANT EXECUTE ON FUNCTION cps_hom.claim(text,text,text) TO cps_hom_executor;

GRANT SELECT ON cps_hom.runs,cps_hom.journal TO cps_hom_verifier;
