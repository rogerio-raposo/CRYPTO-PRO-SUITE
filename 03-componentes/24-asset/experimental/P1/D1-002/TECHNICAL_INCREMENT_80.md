# Technical increment 80 — client-side TLS evidence (CP123)

Status: PASS offline; connected validation HOLD. Date: 2026-12-31 (Recife).

## Diagnosis and narrow correction

CP122 exposed a false rejection in run #2 (53060908626), WRONG_SCOPE_NEGATIVE / SQL_TLS_EVIDENCE / NONE / UNEXPECTED_REJECTION. The successful verify-full connection and exact SQL identity preceded the server-side flag false. Neon terminates TLS at its proxy, so compute pg_stat_ssl does not attest the external client connection. The first run's generic failure is not retrospectively assigned this cause.

- [Neon: check that a connection is encrypted](https://neon.com/docs/connect/connect-securely#check-that-a-connection-is-encrypted)
- [Psycopg 3.3.11 C wrapper](https://github.com/psycopg/psycopg/blob/3.3.11/psycopg_c/psycopg_c/pq/pgconn.pyx): PGconn.ssl_in_use wraps PQsslInUse and returns bool.
- [PostgreSQL 17 libpq connection status](https://www.postgresql.org/docs/17/libpq-status.html).

FixedRoleSql checks db.pgconn.ssl_in_use is True on the exact connection before any cursor/SQL; no fallback and no truthiness coercion. False, missing, non-bool and getter errors fail closed, rollback and close; getter error cannot masquerade as an expected SQL denial. SQL independently verifies session_user, current_user and current_database with exact single-row identity. Preserve explicit transaction, read-only control, fixed SQL, result contract, rollback/commit, diagnostic allowlist, direct endpoint, pinned CA, hostname/certificate verify-full, gssencmode=disable. No DDL, ACL, role/secret, workflow or dependency modification. Wrapper selects the CP123 measured bundle. Five measured files changed; 106 unchanged.

## Offline evidence

- 17/17 directed tests PASS (ports, terminal, hosted wrapper; subset of regression).
- 142/142 Asset regression PASS; 15/15 Data Feed regression PASS.
- Exact bundle inventory 111/111 files, 89 Python; code SHA-256 6b0289ea8def0025dd56222338b3108ae2857d46c8dec72cfc073e86e744dd65; manifest SHA-256 b5a23f76323f6be534894ee2fdc6a64cfbe6423ec1771a96f435dae469433dfd; config 94d15f18533b87eaca0f7ab98b54771c0c47c0c65ceff85bffc4e82e5e0bcf78; lock 02ef2e89809b3ae1d6a8a69a0afb3a19938de62bd18ad047f5045c43776c5e94.
- Measurement checked four installed dependency versions; psycopg and psycopg-binary 3.3.11 absent locally and supplied as synthetic version values for measurement only. Driver API inspected in locked source, not executed locally. TLS and SQL behavior tested via mocks; no claim of connected proof.
- Previous two scopes remain closed, no new seed, dispatch, credential reset, connected access or formal execution. Prior runner, receipt anchor, environments and privileges preserved; no reopening of methodological or governance decisions.

## Next

Specific owner authorization for exactly one new artificial connected validation cycle, then new isolated scope/pins and runner using CP123; reconcile Free plan and existing protections, preserve historical runs and prior scopes, one dispatch and terminal reconciliation/closure. No formal DEV, Execution Freeze, VAL, HOLDOUT or OES authorization. No repeated DDL/ACL/credential provisioning absent material evidence.
