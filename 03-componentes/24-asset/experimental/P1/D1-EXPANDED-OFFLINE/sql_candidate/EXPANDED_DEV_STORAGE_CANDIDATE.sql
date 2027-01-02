-- CP168 CANDIDATE, NOT APPLIED. Adapted CP60 expanded DEV metadata. Private bucket only, no prices in SQL. Row counts for JSON metadata: 0.
BEGIN;
CREATE ROLE cps_expdev_dev_owner NOLOGIN NOSUPERUSER NOCREATEROLE NOCREATEDB NOBYPASSRLS;
CREATE ROLE cps_expdev_dev_ingest_cap NOLOGIN NOSUPERUSER NOCREATEROLE NOCREATEDB NOBYPASSRLS;
CREATE ROLE cps_expdev_dev_verify_cap NOLOGIN NOSUPERUSER NOCREATEROLE NOCREATEDB NOBYPASSRLS;
GRANT cps_expdev_dev_owner TO cps_admin;
CREATE SCHEMA cps_expdev_dev AUTHORIZATION cps_expdev_dev_owner;
SET LOCAL ROLE cps_expdev_dev_owner;
REVOKE ALL ON SCHEMA cps_expdev_dev FROM PUBLIC;
CREATE DOMAIN cps_expdev_dev.hex64 AS text CHECK (VALUE ~ '^[0-9a-f]{64}$');
CREATE TABLE cps_expdev_dev.run_scope(
   run_id text PRIMARY KEY CHECK (run_id ~ '^[0-9a-f]{32}$'),
   scope_sha cps_expdev_dev.hex64 NOT NULL,
   mode text NOT NULL CHECK(mode='REAL_DEV_PREPARATION_ONLY'),
   phase text NOT NULL CHECK(phase='DEV'),
   is_authorization boolean NOT NULL CHECK(is_authorization),
   formal_execution_authorized boolean NOT NULL CHECK(NOT formal_execution_authorized),
   prefix text NOT NULL CHECK(prefix='d1-expanded-001/'||run_id||'/')
);
-- Administrator seeds exact plan pairs for each real preparation run from the
-- pinned Data Feed DEV manifest; no runtime role can change the allowlist.
CREATE TABLE cps_expdev_dev.pair_scope(
   run_id text NOT NULL REFERENCES cps_expdev_dev.run_scope,
   asset text NOT NULL CHECK(asset IN ('BTCUSDT','ETHUSDT','SOLUSDT','XRPUSDT','BNBUSDT','ADAUSDT','DOTUSDT','UNIUSDT','THETAUSDT','LTCUSDT','LINKUSDT','BCHUSDT')),
   month text NOT NULL CHECK(month ~ '^(2021-(0[4-9]|1[0-2])|2022-0[12])),
   PRIMARY KEY(run_id,asset,month)
);
CREATE TABLE cps_expdev_dev.archive(
   run_id text NOT NULL REFERENCES cps_expdev_dev.run_scope,
   asset text NOT NULL CHECK(asset IN ('BTCUSDT','ETHUSDT','SOLUSDT','XRPUSDT','BNBUSDT','ADAUSDT','DOTUSDT','UNIUSDT','THETAUSDT','LTCUSDT','LINKUSDT','BCHUSDT')),
   month text NOT NULL CHECK(month ~ '^20(20|21|22|23)-(0[1-9]|1[0-2])$'),
   zip_sha cps_expdev_dev.hex64 NOT NULL, checksum_sha cps_expdev_dev.hex64 NOT NULL,
   zip_bytes integer NOT NULL CHECK(zip_bytes BETWEEN 1 AND 20971520),
   checksum_bytes integer NOT NULL CHECK(checksum_bytes BETWEEN 1 AND 4096),
   row_count integer NOT NULL CHECK(row_count BETWEEN 1 AND 744),
   PRIMARY KEY(run_id,asset,month),
   FOREIGN KEY(run_id,asset,month) REFERENCES cps_expdev_dev.pair_scope(run_id,asset,month)
);
CREATE TABLE cps_expdev_dev.artifact(
   run_id text NOT NULL REFERENCES cps_expdev_dev.run_scope,
   object_name text NOT NULL CHECK (object_name ~ '^[A-Za-z0-9_.-]{1,128}$'),
   stored_sha cps_expdev_dev.hex64 NOT NULL,
   canonical_sha cps_expdev_dev.hex64 NOT NULL,
   stored_bytes integer NOT NULL CHECK(stored_bytes BETWEEN 1 AND 268435456),
   row_count integer NOT NULL CHECK(row_count BETWEEN 0 AND 95904),
   PRIMARY KEY(run_id,object_name)
);
CREATE TABLE cps_expdev_dev.manifest(
   run_id text PRIMARY KEY REFERENCES cps_expdev_dev.run_scope,
   claim_head cps_expdev_dev.hex64 NOT NULL,
   manifest_sha cps_expdev_dev.hex64 NOT NULL,
   archive_count integer NOT NULL CHECK(archive_count=132),
   artifact_count integer NOT NULL CHECK(artifact_count=122),
   native_count integer NOT NULL CHECK(native_count=24),
   cell_count integer NOT NULL CHECK(cell_count=48),
   raw_bytes bigint NOT NULL CHECK(raw_bytes BETWEEN 1 AND 134217728),
   prepared_bytes bigint NOT NULL CHECK(prepared_bytes BETWEEN 1 AND 268435456)
);
REVOKE ALL ON ALL TABLES IN SCHEMA cps_expdev_dev FROM PUBLIC;
GRANT USAGE ON SCHEMA cps_expdev_dev TO cps_expdev_dev_ingest_cap,cps_expdev_dev_verify_cap;
-- Executor may insert inert metadata; cannot update/delete or seed scope.
-- Independent verifier must compare exact frozen 132-pair set, S3 inventory,
-- byte hashes, parser results and claim before accepting; these coarse SQL
-- constraints alone do NOT establish plan membership or artifact integrity.
GRANT INSERT ON cps_expdev_dev.archive,cps_expdev_dev.artifact,cps_expdev_dev.manifest TO cps_expdev_dev_ingest_cap;
GRANT SELECT ON cps_expdev_dev.run_scope,cps_expdev_dev.pair_scope TO cps_expdev_dev_ingest_cap;
GRANT SELECT ON ALL TABLES IN SCHEMA cps_expdev_dev TO cps_expdev_dev_verify_cap;
RESET ROLE;
CREATE ROLE cps_expdev_dev_ingest_login NOLOGIN NOSUPERUSER NOCREATEROLE NOCREATEDB NOBYPASSRLS;
CREATE ROLE cps_expdev_dev_verify_login NOLOGIN NOSUPERUSER NOCREATEROLE NOCREATEDB NOBYPASSRLS;
GRANT cps_expdev_dev_ingest_cap TO cps_expdev_dev_ingest_login;
GRANT cps_expdev_dev_verify_cap TO cps_expdev_dev_verify_login;
COMMIT;
),
   PRIMARY KEY(run_id,asset,month)
);
CREATE TABLE cps_expdev_dev.archive(
   run_id text NOT NULL REFERENCES cps_expdev_dev.run_scope,
   asset text NOT NULL CHECK(asset IN ('BTCUSDT','ETHUSDT','SOLUSDT','XRPUSDT','BNBUSDT','ADAUSDT','DOTUSDT','UNIUSDT','THETAUSDT','LTCUSDT','LINKUSDT','BCHUSDT')),
   month text NOT NULL CHECK(month ~ '^(2021-(0[4-9]|1[0-2])|2022-0[12])),
   zip_sha cps_expdev_dev.hex64 NOT NULL, checksum_sha cps_expdev_dev.hex64 NOT NULL,
   zip_bytes integer NOT NULL CHECK(zip_bytes BETWEEN 1 AND 20971520),
   checksum_bytes integer NOT NULL CHECK(checksum_bytes BETWEEN 1 AND 4096),
   row_count integer NOT NULL CHECK(row_count BETWEEN 1 AND 744),
   PRIMARY KEY(run_id,asset,month),
   FOREIGN KEY(run_id,asset,month) REFERENCES cps_expdev_dev.pair_scope(run_id,asset,month)
);
CREATE TABLE cps_expdev_dev.artifact(
   run_id text NOT NULL REFERENCES cps_expdev_dev.run_scope,
   object_name text NOT NULL CHECK (object_name ~ '^[A-Za-z0-9_.-]{1,128}$'),
   stored_sha cps_expdev_dev.hex64 NOT NULL,
   canonical_sha cps_expdev_dev.hex64 NOT NULL,
   stored_bytes integer NOT NULL CHECK(stored_bytes BETWEEN 1 AND 268435456),
   row_count integer NOT NULL CHECK(row_count BETWEEN 0 AND 104544),
   PRIMARY KEY(run_id,object_name)
);
CREATE TABLE cps_expdev_dev.manifest(
   run_id text PRIMARY KEY REFERENCES cps_expdev_dev.run_scope,
   claim_head cps_expdev_dev.hex64 NOT NULL,
   manifest_sha cps_expdev_dev.hex64 NOT NULL,
   archive_count integer NOT NULL CHECK(archive_count=124),
   artifact_count integer NOT NULL CHECK(artifact_count=81),
   native_count integer NOT NULL CHECK(native_count=16),
   cell_count integer NOT NULL CHECK(cell_count=32),
   raw_bytes bigint NOT NULL CHECK(raw_bytes BETWEEN 1 AND 134217728),
   prepared_bytes bigint NOT NULL CHECK(prepared_bytes BETWEEN 1 AND 270532608)
);
REVOKE ALL ON ALL TABLES IN SCHEMA cps_expdev_dev FROM PUBLIC;
GRANT USAGE ON SCHEMA cps_expdev_dev TO cps_expdev_dev_ingest_cap,cps_expdev_dev_verify_cap;
-- Executor may insert inert metadata; cannot update/delete or seed scope.
-- Independent verifier must compare exact frozen 124-pair set, S3 inventory,
-- byte hashes, parser results and claim before accepting; these coarse SQL
-- constraints alone do NOT establish plan membership or artifact integrity.
GRANT INSERT ON cps_expdev_dev.archive,cps_expdev_dev.artifact,cps_expdev_dev.manifest TO cps_expdev_dev_ingest_cap;
GRANT SELECT ON cps_expdev_dev.run_scope,cps_expdev_dev.pair_scope TO cps_expdev_dev_ingest_cap;
GRANT SELECT ON ALL TABLES IN SCHEMA cps_expdev_dev TO cps_expdev_dev_verify_cap;
RESET ROLE;
CREATE ROLE cps_expdev_dev_ingest_login NOLOGIN NOSUPERUSER NOCREATEROLE NOCREATEDB NOBYPASSRLS;
CREATE ROLE cps_expdev_dev_verify_login NOLOGIN NOSUPERUSER NOCREATEROLE NOCREATEDB NOBYPASSRLS;
GRANT cps_expdev_dev_ingest_cap TO cps_expdev_dev_ingest_login;
GRANT cps_expdev_dev_verify_cap TO cps_expdev_dev_verify_login;
COMMIT;
),
   zip_sha cps_expdev_dev.hex64 NOT NULL, checksum_sha cps_expdev_dev.hex64 NOT NULL,
   zip_bytes integer NOT NULL CHECK(zip_bytes BETWEEN 1 AND 20971520),
   checksum_bytes integer NOT NULL CHECK(checksum_bytes BETWEEN 1 AND 4096),
   row_count integer NOT NULL CHECK(row_count BETWEEN 1 AND 744),
   PRIMARY KEY(run_id,asset,month),
   FOREIGN KEY(run_id,asset,month) REFERENCES cps_expdev_dev.pair_scope(run_id,asset,month)
);
CREATE TABLE cps_expdev_dev.artifact(
   run_id text NOT NULL REFERENCES cps_expdev_dev.run_scope,
   object_name text NOT NULL CHECK (object_name ~ '^[A-Za-z0-9_.-]{1,128}$'),
   stored_sha cps_expdev_dev.hex64 NOT NULL,
   canonical_sha cps_expdev_dev.hex64 NOT NULL,
   stored_bytes integer NOT NULL CHECK(stored_bytes BETWEEN 1 AND 268435456),
   row_count integer NOT NULL CHECK(row_count BETWEEN 0 AND 104544),
   PRIMARY KEY(run_id,object_name)
);
CREATE TABLE cps_expdev_dev.manifest(
   run_id text PRIMARY KEY REFERENCES cps_expdev_dev.run_scope,
   claim_head cps_expdev_dev.hex64 NOT NULL,
   manifest_sha cps_expdev_dev.hex64 NOT NULL,
   archive_count integer NOT NULL CHECK(archive_count=124),
   artifact_count integer NOT NULL CHECK(artifact_count=81),
   native_count integer NOT NULL CHECK(native_count=16),
   cell_count integer NOT NULL CHECK(cell_count=32),
   raw_bytes bigint NOT NULL CHECK(raw_bytes BETWEEN 1 AND 134217728),
   prepared_bytes bigint NOT NULL CHECK(prepared_bytes BETWEEN 1 AND 270532608)
);
REVOKE ALL ON ALL TABLES IN SCHEMA cps_expdev_dev FROM PUBLIC;
GRANT USAGE ON SCHEMA cps_expdev_dev TO cps_expdev_dev_ingest_cap,cps_expdev_dev_verify_cap;
-- Executor may insert inert metadata; cannot update/delete or seed scope.
-- Independent verifier must compare exact frozen 124-pair set, S3 inventory,
-- byte hashes, parser results and claim before accepting; these coarse SQL
-- constraints alone do NOT establish plan membership or artifact integrity.
GRANT INSERT ON cps_expdev_dev.archive,cps_expdev_dev.artifact,cps_expdev_dev.manifest TO cps_expdev_dev_ingest_cap;
GRANT SELECT ON cps_expdev_dev.run_scope,cps_expdev_dev.pair_scope TO cps_expdev_dev_ingest_cap;
GRANT SELECT ON ALL TABLES IN SCHEMA cps_expdev_dev TO cps_expdev_dev_verify_cap;
RESET ROLE;
CREATE ROLE cps_expdev_dev_ingest_login NOLOGIN NOSUPERUSER NOCREATEROLE NOCREATEDB NOBYPASSRLS;
CREATE ROLE cps_expdev_dev_verify_login NOLOGIN NOSUPERUSER NOCREATEROLE NOCREATEDB NOBYPASSRLS;
GRANT cps_expdev_dev_ingest_cap TO cps_expdev_dev_ingest_login;
GRANT cps_expdev_dev_verify_cap TO cps_expdev_dev_verify_login;
COMMIT;

