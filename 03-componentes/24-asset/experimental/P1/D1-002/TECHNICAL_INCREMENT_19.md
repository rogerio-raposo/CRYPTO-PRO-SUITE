# Technical increment 19 — dedicated real DEV credentials and SQL checks
Date: 2026-12-29. Stage 55, preparation only.

## Observed
- Freshness: seven refs identical (CP60 main, Suite implementation, real runner, synthetic runner, synthetic terminal anchor, frozen Data Feed, real Data Feed candidate).
- All five existing NOLOGIN principals got internal randomized initial passwords without displaying values. Neon console reset each dedicated role; secret value was transferred directly to the matching GitHub environment and compared before save. Activated only the five named identities after verified save. NOLOGIN capability and owner roles unchanged, no elevated role attributes.
- Environment names and secrets:
  - cps-realdev-authority: REALDEV_AUTHORITY_SQL_PASSWORD, REALDEV_SIGNING_PKCS8_HEX.
  - cps-realdev-executor: REALDEV_CLAIM_SQL_PASSWORD, REALDEV_DEV_INGEST_SQL_PASSWORD, REALDEV_DEV_S3_RW_JSON.
  - cps-realdev-verifier: REALDEV_CONTROL_VERIFY_SQL_PASSWORD, REALDEV_DEV_VERIFY_SQL_PASSWORD, REALDEV_DEV_S3_RO_JSON.
  - 2/3/3 secret counts observed in GitHub. Existing exact branch restrictions preserved. No private values in source, logs, or chat. SQL password secret is password only; runtime must set fixed host, role, database, sslmode=verify-full and direct connection.
- Neon DEV credentials: cps-realdev-storage-rw short ID 646b00fedd72, storage:read + storage:write, expires 2027-01-28T11:36:51Z; cps-realdev-storage-ro short ID 8232bfe03ce9, storage:read only, expires 2027-01-28T11:37:45Z. Both branch br-sweet-star-bmy4pcjp; no AI scopes. S3 JSON keys AWS_ENDPOINT_URL_S3, AWS_ACCESS_KEY_ID, AWS_SECRET_ACCESS_KEY, AWS_REGION. Endpoint https://br-sweet-star-bmy4pcjp.storage.c-18.us-east-1.aws.neon.tech, us-east-1. Snippet reconstructed from visible editor wrapped lines; shape checked and exact value compared at destination. No runtime S3 test yet.
- Ed25519 generated fresh, positive signature verified and modified-message negative rejected; raw public hex pin 47a9429d2777e360b99173e873bd9c1fe60b56ffcd5e70bf3623cabe8437b150. PKCS8 DER hex stored solely in authority environment; public key not yet registered in real epoch/anchor. Secret injection and signature from Actions not yet tested.
- Five authenticated connector role sessions show intended current_user, own schema USAGE=true CREATE=false. Connector reports pg_stat_ssl.ssl=false for its own proxy/internal session: this is not a TLS validation of runtime. Direct TLS verify-full through Actions pending.
- Function ACLs: authority issue/finish yes, claim no; claim claim yes, issue/finish no; verifier all three no. DEV ingest SELECT scope/pairs, INSERT archive/artifact/manifest; no UPDATE/DELETE, no SELECT payload tables. DEV verifier SELECT all 5 tables, no INSERT/UPDATE/DELETE. Control synthetic and real login schema USAGE mutually exclusive (3+3). New DEV no synthetic/hom roles. Four denied read checks plus reverse cross-schema denial SQLSTATE 42501; 4 permitted count reads returned zero. All 8 real SQL tables empty; private dev-real bucket empty. No seed, grant, run or market body.
- CP40 preservation: valid secrets remain; no deletion/revocation or action in OES.

## Pending
Connected direct runner credential injection/TLS, S3 GET/PUT, wrong-role and cross-project failures, verifier RO write denial, signer from vault and pin, real opener/runner, independent verification and authority seed/claim; headroom/free-tier checks and independent backup prior to real market body. No new authorization requested for same scope. No formal D1, VAL/HOLDOUT or Execution Freeze. 
Status CREDENTIALS_PROVISIONED / CONNECTOR_SQL_ACL_PASS / DIRECT_RUNTIME_HOMOLOGATION_PENDING / REAL_ACQUISITION_NOT_RUN.
