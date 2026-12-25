# Neon — Connected homologation 01 (synthetic only)
2026-12-25. CP33 architecture candidate authorized to begin homologation. No OES changes, no market data acquired and no formal workflow enabled.

## Provisioning evidence
Organization plan Free confirmed before/after; active projects count 2 → 4. Created dedicated `cps-asset-control` and `cps-asset-dev` projects, aws-us-east-1 (N. Virginia), PostgreSQL 17.12, 0.25 CU min/max, separate main branches/databases named cps_asset. Both database logical limits 1073741824 bytes and restore history 21600 seconds. DB sizes post test: control 7757824 bytes, DEV 7659520 bytes. Provider consumption metadata showed zero-rounded compute and transfer at inspection, not a guarantee of no future consumption or charges. No paid plan or future VAL/HOLDOUT project created. Project IDs deliberately excluded from public code; resolve by exact name and verify region/identity before using. All connected SQL targeted only these new projects. OES untouched.

## Control project — connected tests
DDL in NEON_HOMOLOGATION_01_CONTROL.sql, transaction committed. Role groups NOLOGIN/NOINHERIT, tested with SET LOCAL ROLE from admin; separate actual runtime login credentials and external authority not yet provisioned. Schema cps_hom, synthetic-only DEV check, separate issue/claim/finish procedures, scope/expiry, expected-head state CAS and journal. SECURITY DEFINER routines with fixed search_path, no public execute. Homologation hashes are synthetic; no real Ed25519 signature service, grant identity binding or protected external head yet; no real authorization.

- Issue synthetic HOM-DEV-001 as issuer → ready head aaaa…; VAL and stale-head claims return NULL; executor issue/read raw/finish denied SQLSTATE 42501.
- Two concurrent MCP transaction requests under executor role → one claim ac21a2b3e10be7489300b36417252a29d68f04ea230119a40b5c507a84104442 and one NULL. Issuer finish → terminal cf63e138f8dd7ebf53fa40b04436e7d36fea755480dae38791b4786befcd5119. Verifier reads exactly ISSUE/CLAIM/COMPLETE journal. Replay NULL. This establishes single winner under tested request overlap, not a production load/stress test.
- HOM-ROLLBACK-001: claim followed by division by zero SQLSTATE 22012 in same transaction; afterwards state READY, original eeee… head, 0 claims. Issuer HOLDOUT grant denied P0001. Verifier direct INSERT denied 42501. Synthetic rollback fixture remains ready until expiry (30 min), not real.
- Roles verified in actual Postgres session after SET LOCAL ROLE; not proof of independent login, network/credential-level isolation or admin-proof immutability. Authority process and external head anchor still required.

## DEV project — connected tests
DDL and five artificial 1h rows in NEON_HOMOLOGATION_01_DEV.sql. Asset FIXTURE_NOT_MARKET, timestamp 2000-01-01, scope DEV/SYNTHETIC_ONLY. Exact 4h aggregation gives open 100/high 106/low 99/close 105/volume 11.4/native_count 4. Fifth row alone excluded: 5 native rows, 1 complete bucket. Reader INSERT and writer SELECT denied 42501; HOLDOUT insert denied 23514; duplicate insert denied 23505; control table absent on DEV 42P01. No formal market-derived data.

## Object Storage (partial PASS)
Actual private bucket dev-homologation created in DEV and independently listed; no bucket in control. Successful short-lived presigned PUT URL issuance (no URL exposed/stored). Object listing empty: no payload transfer tested. Environment network allowlist does not include Neon storage endpoint, and connector has no upload/download body operation (presign only). No secret, key, or presigned URL committed. Actual PUT/GET hash verification, anonymous/incorrect credential denial, cross-project isolation, backup and recovery remain pending; need approved secure runner with permitted network and controlled secret injection, without adding unrelated services. Do not use public GitHub artifacts for price bodies.

## Retomada
Continue homologation with object payload roundtrip synthetic, distinct scoped runtime credentials and negative cross-project API/SQL/storage access, isolated runner/authority plus Ed25519 and external monotonic head, private backup/restore/rollback checks and measure quotas. Do not broaden privileges or activate formal path. No market GET, no VAL/HOLDOUT, no Execution Freeze. Prior Suite 64 + Data Feed 15 offline tests preserved, not re-run here.
