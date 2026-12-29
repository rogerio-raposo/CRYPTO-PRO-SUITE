-- CP60 real DEV preparation metadata only; private bucket, no raw price bodies in SQL.
BEGIN;
CREATE ROLE cps_realdev_dev_owner NOLOGIN NOSUPERUSER NOCREATEROLE NOCREATEDB NOBYPASSRLS;
CREATE ROLE cps_realdev_dev_ingest_cap NOLOGIN NOSUPERUSER NOCREATEROLE NOCREATEDB NOBYPASSRLS;
CREATE ROLE cps_realdev_dev_verify_cap NOLOGIN NOSUPERUSER NOCREATEROLE NOCREATEDB NOBYPASSRLS;
GRANT cps_realdev_dev_owner TO cps_admin;
CREATE SCHEMA cps_realdev_dev AUTHORIZATION cps_realdev_dev_owner;
SET LOCAL ROLE cps_realdev_dev_owner;
REVOKE ALL ON SCHEMA cps_realdev_dev FROM PUBLIC;
CREATE DOMAIN cps_realdev_dev.hex64 AS text CHECK (VALUE ~ '^[0-9a-f]{64}$');
CREATE TABLE cps_realdev_dev.run_scope(
   run_id text PRIMARY KEY CHECK (run_id ~ '^[0-9a-f]{32}$'),
   scope_sha cps_realdev_dev.hex64 NOT NULL,
   mode text NOT NULL CHECK(mode='REAL_DEV_PREPARATION_ONLY'),
   phase text NOT NULL CHECK(phase='DEV'),
   is_authorization boolean NOT NULL CHECK(is_authorization),
   formal_execution_authorized boolean NOT NULL CHECK(NOT formal_execution_authorized),
   prefix text NOT NULL CHECK(prefix='d1-002-real-dev/'||run_id||'/')
);
-- Administrator seeds exact plan pairs for each real preparation run from the
-- pinned Data Feed DEV manifest; no runtime role can change the allowlist.
CREATE TABLE cps_realdev_dev.pair_scope(
   run_id text NOT NULL REFERENCES cps_realdev_dev.run_scope,
   asset text NOT NULL CHECK(asset IN ('BTCUSDT','ETHUSDT','SOLUSDT','XRPUSDT')),
   month text NOT NULL CHECK(month ~ '^20(20|21|22|23)-(0[1-9]|1[0-2])$'),
   PRIMARY KEY(run_id,asset,month)
);
CREATE TABLE cps_realdev_dev.archive(
   run_id text NOT NULL REFERENCES cps_realdev_dev.run_scope,
   asset text NOT NULL CHECK(asset IN ('BTCUSDT','ETHUSDT','SOLUSDT','XRPUSDT')),
   month text NOT NULL CHECK(month ~ '^20(20|21|22|23)-(0[1-9]|1[0-2])$'),
   zip_sha cps_realdev_dev.hex64 NOT NULL, checksum_sha cps_realdev_dev.hex64 NOT NULL,
   zip_bytes integer NOT NULL CHECK(zip_bytes BETWEEN 1 AND 20971520),
   checksum_bytes integer NOT NULL CHECK(checksum_bytes BETWEEN 1 AND 4096),
   row_count integer NOT NULL CHECK(row_count BETWEEN 1 AND 744),
   PRIMARY KEY(run_id,asset,month),
   FOREIGN KEY(run_id,asset,month) REFERENCES cps_realdev_dev.pair_scope(run_id,asset,month)
);
CREATE TABLE cps_realdev_dev.artifact(
   run_id text NOT NULL REFERENCES cps_realdev_dev.run_scope,
   object_name text NOT NULL CHECK (object_name ~ '^[A-Za-z0-9_.-]{1,128}$'),
   stored_sha cps_realdev_dev.hex64 NOT NULL,
   canonical_sha cps_realdev_dev.hex64 NOT NULL,
   stored_bytes integer NOT NULL CHECK(stored_bytes BETWEEN 1 AND 268435456),
   row_count integer NOT NULL CHECK(row_count BETWEEN 0 AND 104544),
   PRIMARY KEY(run_id,object_name)
);
CREATE TABLE cps_realdev_dev.manifest(
   run_id text PRIMARY KEY REFERENCES cps_realdev_dev.run_scope,
   claim_head cps_realdev_dev.hex64 NOT NULL,
   manifest_sha cps_realdev_dev.hex64 NOT NULL,
   archive_count integer NOT NULL CHECK(archive_count=124),
   artifact_count integer NOT NULL CHECK(artifact_count=81),
   native_count integer NOT NULL CHECK(native_count=16),
   cell_count integer NOT NULL CHECK(cell_count=32),
   raw_bytes bigint NOT NULL CHECK(raw_bytes BETWEEN 1 AND 134217728),
   prepared_bytes bigint NOT NULL CHECK(prepared_bytes BETWEEN 1 AND 270532608)
);
REVOKE ALL ON ALL TABLES IN SCHEMA cps_realdev_dev FROM PUBLIC;
GRANT USAGE ON SCHEMA cps_realdev_dev TO cps_realdev_dev_ingest_cap,cps_realdev_dev_verify_cap;
-- Executor may insert inert metadata; cannot update/delete or seed scope.
-- Independent verifier must compare exact frozen 124-pair set, S3 inventory,
-- byte hashes, parser results and claim before accepting; these coarse SQL
-- constraints alone do NOT establish plan membership or artifact integrity.
GRANT INSERT ON cps_realdev_dev.archive,cps_realdev_dev.artifact,cps_realdev_dev.manifest TO cps_realdev_dev_ingest_cap;
GRANT SELECT ON cps_realdev_dev.run_scope,cps_realdev_dev.pair_scope TO cps_realdev_dev_ingest_cap;
GRANT SELECT ON ALL TABLES IN SCHEMA cps_realdev_dev TO cps_realdev_dev_verify_cap;
RESET ROLE;
CREATE ROLE cps_realdev_dev_ingest_login NOLOGIN NOSUPERUSER NOCREATEROLE NOCREATEDB NOBYPASSRLS;
CREATE ROLE cps_realdev_dev_verify_login NOLOGIN NOSUPERUSER NOCREATEROLE NOCREATEDB NOBYPASSRLS;
GRANT cps_realdev_dev_ingest_cap TO cps_realdev_dev_ingest_login;
GRANT cps_realdev_dev_verify_cap TO cps_realdev_dev_verify_login;
COMMIT;
