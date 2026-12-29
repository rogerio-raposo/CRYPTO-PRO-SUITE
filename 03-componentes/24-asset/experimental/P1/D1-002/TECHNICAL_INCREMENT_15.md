# ASSET-P1-D1-002 — Technical Increment 15
Date: 2026-12-29. Stage 55. Synthetic connected qualification preparation only.

## Freshness and scope
CP56 main a4018104476ffa247f8fbcca10716a55f06ff6ba, implementation 323712bf5fc5def1c43692a0a8caf461f089077c and runner 2b187a696f4fe45eba0ba90e10211c9a7ad3996e verified before writes. Data Feed preparation ref verified at 10ee2f2e20b01c374968af61f237800ed1c128ae. Five dedicated non-admin SQL logins still valid through 2027-01-27T00:00:00Z; S3 RW/RO scoped to DEV branch br-bitter-wind-bldazqgn, expiry 2027-01-28T06:16:36Z and 06:18:08Z respectively. Control branch br-misty-river-blkalshl. No OES, market data, actual DEV, VAL/HOLDOUT, formal execution or gate change.

## Signer
New synthetic-only Ed25519 key generated in browser WebCrypto; signature verification accepted original and rejected tampered message. PKCS8 hex transferred directly to restricted authority environment INT54_SIGNING_PKCS8_HEX; secret row confirmed, private value not emitted or committed. Public raw key 7e43661b7ad2b4286d286f4182c824ef1d101ef3d5b45f9ca3a18107c0c84edc. Authority and verifier environment branch restrictions checked; eight dedicated secrets now provisioned, no existing secret modified/removed. Hosted signer authentication still untested.

## Candidate
Runner branch experiment/asset-p1-d1-002-connected-int54-runner HEAD 950d9d38461cff924223b3d6e47ba9f931b85a74; exactly six added files in connected_int54/, each read back byte-identical, no active workflow added.
- plan.json: 124 synthetic pairs; file SHA256 8f52ddba178e5fffb217af6fb2015aed90e96fb0353b229ce86578da690ea82a; canonical plan SHA256 f3aa6cc60aef887b949babbced7ac737b02bdaf8576b36b029edc9e8007a6c57; pinned eligibility fd04e9067ad55e94a8b787b6c0443b4bd68ac71701b826252a2829dd0cfed4ad.
- protocol.py: canonical scope/grant, Ed25519, deterministic artificial archive/checksums, manifest and terminal receipt.
- runner.py: staged issue, concurrent claim, synthetic ingest, independent RO verification and negative PUT, terminal, dedicated ephemeral publisher CAS, independent reconciliation.
- workflow_candidate.yml: inactive six-job manual-only candidate, exact synthetic branch and SHA, attempt 1, isolated environments, publisher-only contents:write and no Neon secrets, pinned checkout, timeout <=10 min/job; no paid runner requested.
- test_protocol.py and test_runner.py: 11 unittest methods PASS (local/mocked), py_compile and YAML static inspection PASS; 124 artificial pairs, 249 objects, 65,705 bytes, below 1 MiB cap.
- Candidate code bundle SHA256 0b42cf9ebefbd06521a4e1ab222286ec08a4e1603ed796d392c88e0d1ecfc140.

## Limitations and next action
No scope.json, external anchor/genesis ref, SQL seed/epoch, active workflow or dispatch yet. No object operations or runner authentication in this increment. Local psql and AWS CLI unavailable; hosted image label is not immutable. Runtime versions/dependencies, negative behavior, frozen plan provenance, exact scope/seed binding and Free quotas/budget must be checked before dispatch. Static/mocked PASS is not connected qualification. Preserve existing credentials under CP40 through completion; do not repeat CP54 authorization for identical scope. No real grant; separate authorization required for actual DEV preparation.
