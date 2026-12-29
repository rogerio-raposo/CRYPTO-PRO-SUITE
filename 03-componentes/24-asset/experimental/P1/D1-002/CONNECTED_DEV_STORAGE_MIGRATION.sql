-- CP55 reviewed synthetic migration. Owner authorized on 2026-12-29.
-- Fixed reserved keyword authorization -> is_authorization.
-- Metadata only; artificial ZIP/checksum bytes in existing private S3 bucket.
BEGIN;
CREATE ROLE cps_int54_dev_owner NOLOGIN NOSUPERUSER NOCREATEROLE NOCREATEDB NOBYPASSRLS;
CREATE ROLE cps_int54_dev_ingest_cap NOLOGIN NOSUPERUSER NOCREATEROLE NOCREATEDB NOBYPASSRLS;
CREATE ROLE cps_int54_dev_verify_cap NOLOGIN NOSUPERUSER NOCREATEROLE NOCREATEDB NOBYPASSRLS;
GRANT cps_int54_dev_owner TO cps_admin;
CREATE SCHEMA cps_int54_dev AUTHORIZATION cps_int54_dev_owner;
SET LOCAL ROLE cps_int54_dev_owner;
REVOKE ALL ON SCHEMA cps_int54_dev FROM PUBLIC;
CREATE DOMAIN cps_int54_dev.hex64 AS text CHECK (VALUE ~ '^[0-9a-f]{64}$');
CREATE TABLE cps_int54_dev.run_scope(
   run_id text PRIMARY KEY CHECK (run_id ~ '^[0-9a-f]{32}$'),
   scope_sha cps_int54_dev.hex64 NOT NULL,
   mode text NOT NULL CHECK(mode='SYNTHETIC_ONLY'),
   phase text NOT NULL CHECK(phase='DEV'),
   is_authorization boolean NOT NULL CHECK(NOT is_authorization),
   prefix text NOT NULL CHECK(prefix='int54-synthetic/'||run_id||'/')
);
-- Administrator seeds exact plan pairs for each synthetic run from the
-- pinned Data Feed DEV manifest; no runtime role can change the allowlist.
CREATE TABLE cps_int54_dev.pair_scope(
   run_id text NOT NULL REFERENCES cps_int54_dev.run_scope,
   asset text NOT NULL CHECK(asset IN ('BTCUSDT','ETHUSDT','SOLUSDT','XRPUSDT')),
   month text NOT NULL CHECK(month ~ '^20(20|21|22|23)-(0[1-9]|1[0-2])$'),
   PRIMARY KEY(run_id,asset,month)
);
CREATE TABLE cps_int54_dev.archive(
   run_id text NOT NULL REFERENCES cps_int54_dev.run_scope,
   asset text NOT NULL CHECK(asset IN ('BTCUSDT','ETHUSDT','SOLUSDT','XRPUSDT')),
   month text NOT NULL CHECK(month ~ '^20(20|21|22|23)-(0[1-9]|1[0-2])$'),
   zip_sha cps_int54_dev.hex64 NOT NULL, checksum_sha cps_int54_dev.hex64 NOT NULL,
   zip_bytes integer NOT NULL CHECK(zip_bytes BETWEEN 1 AND 20971520),
   checksum_bytes integer NOT NULL CHECK(checksum_bytes BETWEEN 1 AND 4096),
   PRIMARY KEY(run_id,asset,month),
   FOREIGN KEY(run_id,asset,month) REFERENCES cps_int54_dev.pair_scope(run_id,asset,month)
);
CREATE TABLE cps_int54_dev.manifest(
   run_id text PRIMARY KEY REFERENCES cps_int54_dev.run_scope,
   claim_head cps_int54_dev.hex64 NOT NULL,
   manifest_sha cps_int54_dev.hex64 NOT NULL,
   archive_count integer NOT NULL CHECK(archive_count=124)
);
REVOKE ALL ON ALL TABLES IN SCHEMA cps_int54_dev FROM PUBLIC;
GRANT USAGE ON SCHEMA cps_int54_dev TO cps_int54_dev_ingest_cap,cps_int54_dev_verify_cap;
-- Executor may insert inert metadata; cannot update/delete or seed scope.
-- Independent verifier must compare exact frozen 124-pair set, S3 inventory,
-- byte hashes, parser results and claim before accepting; these coarse SQL
-- constraints alone do NOT establish plan membership or artifact integrity.
GRANT INSERT ON cps_int54_dev.archive,cps_int54_dev.manifest TO cps_int54_dev_ingest_cap;
GRANT SELECT ON cps_int54_dev.run_scope,cps_int54_dev.pair_scope TO cps_int54_dev_ingest_cap;
GRANT SELECT ON ALL TABLES IN SCHEMA cps_int54_dev TO cps_int54_dev_verify_cap;
RESET ROLE;
COMMIT;
