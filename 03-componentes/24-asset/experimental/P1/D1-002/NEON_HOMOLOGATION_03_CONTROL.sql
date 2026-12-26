-- Synthetic homologation only; one-time setup on dedicated control project.
-- SQL checks state/scope/hash/signature shape, NOT Ed25519. External verification mandatory.
BEGIN;
CREATE SCHEMA cps_hom3;

REVOKE ALL ON SCHEMA cps_hom3 FROM PUBLIC;

GRANT USAGE ON SCHEMA cps_hom3 TO cps_hom_issuer,cps_hom_executor,cps_hom_verifier;

CREATE TABLE cps_hom3.cursor (singleton boolean PRIMARY KEY CHECK(singleton), seq bigint NOT NULL CHECK(seq>=0), head text NOT NULL CHECK(head ~ '^[0-9a-f]{64}$'));

CREATE TABLE cps_hom3.runs (run_id text PRIMARY KEY CHECK(run_id ~ '^HOM3-[A-Z0-9-]+$'), state text NOT NULL CHECK(state IN ('READY','CLAIMED','COMPLETE')), expires_epoch bigint NOT NULL, manifest_sha text CHECK(manifest_sha ~ '^[0-9a-f]{64}$'));

CREATE TABLE cps_hom3.journal (seq bigint PRIMARY KEY, previous_head text NOT NULL, head text NOT NULL UNIQUE, raw_envelope text NOT NULL, run_id text NOT NULL REFERENCES cps_hom3.runs(run_id), action text NOT NULL, UNIQUE(run_id,action));

INSERT INTO cps_hom3.cursor VALUES (true,0,'fda385a36635deec017023e1ee7bc6a94399bf283f39be751c67b3f69e468d3d');

CREATE FUNCTION cps_hom3.append_event(p_envelope text,p_expected text) RETURNS text LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog AS $$
DECLARE current_seq bigint; current_head text; j jsonb; b jsonb; r text; a text; expiry bigint; m text; n text;
BEGIN
 SELECT seq,head INTO STRICT current_seq,current_head FROM cps_hom3.cursor WHERE singleton FOR UPDATE;
 IF current_head IS DISTINCT FROM p_expected THEN RETURN NULL; END IF;
 IF p_envelope IS NULL OR octet_length(p_envelope)>8192 THEN RAISE EXCEPTION 'envelope length'; END IF;
 j:=p_envelope::jsonb; b:=j->'body';
 IF jsonb_typeof(j) IS DISTINCT FROM 'object' OR jsonb_typeof(b) IS DISTINCT FROM 'object' OR
    (SELECT count(*) FROM jsonb_object_keys(j))<>2 OR NOT(j ? 'body' AND j ? 'signature') OR
    (j->>'signature') IS NULL OR (j->>'signature') !~ '^[0-9a-f]{128}$' OR
    (SELECT count(*) FROM jsonb_object_keys(b))<>9 OR
    NOT (b ?& array['experiment','mode','phase','seq','previous_head','run_id','action','expires_epoch','manifest_sha256']) THEN
    RAISE EXCEPTION 'envelope shape'; END IF;
 IF b->>'experiment' IS DISTINCT FROM 'ASSET-P1-D1-002' OR b->>'mode' IS DISTINCT FROM 'SYNTHETIC_ONLY' OR b->>'phase' IS DISTINCT FROM 'DEV' OR
    b->>'previous_head' IS DISTINCT FROM current_head OR jsonb_typeof(b->'seq') IS DISTINCT FROM 'number' OR
    (b->>'seq')::bigint IS DISTINCT FROM current_seq+1 OR jsonb_typeof(b->'expires_epoch') IS DISTINCT FROM 'number' THEN
    RAISE EXCEPTION 'scope or sequence'; END IF;
 r:=b->>'run_id'; a:=b->>'action'; expiry:=(b->>'expires_epoch')::bigint; m:=b->>'manifest_sha256';
 IF r IS NULL OR r !~ '^HOM3-[A-Z0-9-]+$' OR expiry IS NULL OR expiry <= extract(epoch from clock_timestamp()) OR expiry>extract(epoch from clock_timestamp())+3600 THEN RAISE EXCEPTION 'identity/expiry'; END IF;
 IF a='ISSUE' AND m IS NULL THEN
   INSERT INTO cps_hom3.runs VALUES(r,'READY',expiry,NULL);
 ELSIF a='CLAIM' AND m IS NULL THEN
   UPDATE cps_hom3.runs SET state='CLAIMED' WHERE run_id=r AND state='READY' AND expires_epoch=expiry;
   IF NOT FOUND THEN RAISE EXCEPTION 'claim state'; END IF;
 ELSIF a='COMPLETE' AND m ~ '^[0-9a-f]{64}$' THEN
   UPDATE cps_hom3.runs SET state='COMPLETE',manifest_sha=m WHERE run_id=r AND state='CLAIMED' AND expires_epoch=expiry;
   IF NOT FOUND THEN RAISE EXCEPTION 'complete state'; END IF;
 ELSE RAISE EXCEPTION 'action/manifest'; END IF;
 n:=encode(sha256(convert_to(p_envelope,'UTF8')),'hex');
 INSERT INTO cps_hom3.journal VALUES(current_seq+1,current_head,n,p_envelope,r,a);
 UPDATE cps_hom3.cursor SET seq=current_seq+1,head=n WHERE singleton;
 RETURN n;
END $$;

REVOKE ALL ON FUNCTION cps_hom3.append_event(text,text) FROM PUBLIC;

GRANT EXECUTE ON FUNCTION cps_hom3.append_event(text,text) TO cps_hom_issuer;

GRANT SELECT ON cps_hom3.cursor,cps_hom3.runs,cps_hom3.journal TO cps_hom_verifier;
COMMIT;
