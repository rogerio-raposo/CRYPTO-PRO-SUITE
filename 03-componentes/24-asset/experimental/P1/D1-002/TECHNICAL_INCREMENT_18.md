# Technical increment 18 — isolated real DEV provisioning (partial)

Date: 2026-12-29. Stage 55; no Execution Freeze, formal D1, VAL or HOLDOUT.

## Observed evidence
- CP59 resource proposal explicitly approved by owner. Prior real DEV acquisition authorization remains valid; not executed.
- Neon org org-twilight-mouse-81161574 remained Free; fifth active project cps-asset-dev-real (mute-paper-13705620), AWS us-east-1, PG17, branch br-sweet-star-bmy4pcjp, database cps_asset, fixed 0.25 CU, history 21600 seconds. Private bucket dev-real; list empty. Default AI gateway and default object storage credential metadata were generated automatically; neither used or exported. No paid resource requested.
- Existing Control polished-cherry-87414922 / br-misty-river-blkalshl / cps_asset: dedicated cps_realdev_control migration applied in transaction (28 statements). New real DEV cps_realdev_dev migration applied in transaction (23 statements). Migration source commit 6003fe7bd6fccb53ef8e34039ddb56e47a195221; exact source readback. Catalog: 3 Control and 2 DEV identities, plus distinct NOLOGIN capability/owner roles, no elevated attributes; each identity has exactly its designated capability. All identities NOLOGIN. Control synthetic and real schema cross-privileges false; new DEV has no synthetic identities. Control and DEV tables empty. No grant, epoch or scope seed.
- GitHub branch experiment/asset-p1-d1-002-real-dev-runner created from CP59 main 98196af1b80919facf2a07f5ee0bf226c75e1cef; no workflow. Environments cps-realdev-authority (32497315914), cps-realdev-executor (32518435416), cps-realdev-verifier (32518475627) each confirmed one exact Branch rule for that branch, no tag rules, no secrets. Existing environments unchanged.
- No real market body fetched, no real credential activation, no new signer, no real receipt/anchor, no execution against OES. Synthetic terminal evidence preserved.

## Pending, not PASS
Five login credential transfers, two scoped S3 credentials, new Ed25519 preparation-only signer, connected positive and negative auth tests, independent verifier, real opener and runner, grant/claim/seed and anchor, egress/storage/compute headroom preflight, budget and independent backup/restore preparation. CP59 frozen scope/caps unchanged. All real acquisition must remain fail-closed until these technical prerequisites pass; no new methodological gate. The existing authorization does not need to be repeated for the same scope.

Status: REAL_DEV_AUTHORIZED / ISOLATED_STORAGE_PROVISIONED / SQL_PROVISIONED_NOLOGIN / GITHUB_ENVIRONMENTS_RESTRICTED_EMPTY / REAL_ACQUISITION_NOT_RUN.
