# Expanded DEV — connected readiness CP168

Owner explicitly authorized verification and adaptation, conditional acquisition
and preparation of the 132 DEV pairs; no real analytical execution, VAL/HOLDOUT,
parameter changes or paid services. No actual archive body obtained in CP168.

## Read-only observed state

Freshness 29/29 references matched CP167. Neon Free organization confirmed
by provider metadata. Existing CPS Control and DEV-real projects in AWS
us-east-1, main branches ready. DEV-real logical size 36,667,392 of
1,073,741,824 bytes; Control 32,235,520 of same limit. Current period started
2027-01-01; reported project transfer DEV-real 43,316,983 bytes and Control
19,811 bytes before catalog checks. Private existing dev-real bucket enabled,
331 objects/13,199,320 bytes from metadata only, candidate prefix
d1-expanded-001/ empty. No object body or analytic record read.
Neon published Free object-storage allowance 5 GB/project
(https://neon.com/docs/storage/overview). This supports preliminary storage
capacity given 128 MiB raw + 256 MiB prepared hard caps (384 MiB total),
not an independent audit of metered egress/compute or future usage.
No plan change, payment, new project, bucket, branch, role or workflow.
Prior CP60/89 headroom and budget contracts retained; Free consumption
endpoint not applicable for full metering. Reuse valid evidence of no paid
spend configuration; verify remaining technical budget before dispatch.

Catalog-only SQL (no row contents) proves actual CP60 preparation constraints:
Control epoch.experiment = ASSET-P1-D1-002; DEV run_scope.prefix =
d1-002-real-dev/<run-id>/; manifest.archive_count = 124 and artifact_count = 81.
These cannot accept the expanded experiment without new isolated schema or
changing old controls. Old CP89 successful workflow 52751767811 bound to exact
old runner branch, attempt 1, pinned scope, protected environments and old
roles; the read-only GitHub environment endpoint was unavailable through the
connector, so no current secret/branch access is inferred. Both source repos
are public; do not upload raw or diagnostic artifacts/logs there.

## Adaptation done offline

- New exact 132-pair plan, SHA-256
  dfc6303cdbca3f0812a6e86c1f6a003293afa2b1a557620be5766162a344eeff;
  combined eligibility metadata registry SHA-256
  0f825be1dc54c5d9579912f705cdae4358f7f3609c9c80ae3316e7bf56f74f99.
- CP86 quarantine parser ported with new scope, preserved native raw checksum,
  row-count conservation, close-before-open and early-close quarantine;
  other malformed data fail closed. No previous CP85 content pin assumed for
  new archive keys. First actual acquisition must pin raw ZIP and checksum;
  subsequent independent verification must use exact persisted bytes.
- Fixed-host CP60/63 transport adapted to 132 pairs; 264 allowed HTTPS URLs,
  checksum/ZIP caps, no redirection, retries, alternate origin, proxy or
  unbounded stream. Offline URL tests only (no TLS/network test of new runner).
- prepare_supplied: exact 264 raw file names, 24 native, 48 audit, 48
  analytical + diagnostics + manifest = 122 prepared objects, 386 total.
  Real candidate identity, private diagnostics, deterministic compressed body,
  per-cell gaps and coverage, exact raw/derived hashes, independent recompute.
  Pure supplied-byte recipe tested on artificial fixtures; not live entry.
- Two CP60-derived SQL migration drafts (new cps_expdev_control and
  cps_expdev_dev schemas/roles, 132/122/24/48, exact plan and eligibility pins,
  NOLOGIN, no seed). These have static scope/roster tests, not PostgreSQL
  execution or ACL proof. Never apply to old schemas, never grant old roles.
  JSON manifest/diagnostics artifact row count 0 in SQL metadata. 
- Seven new tests PASS (4.290 s); previous 49/49 and 64/64 evidence preserved,
  not repeated. No formal result or real data receipt created.

Pinned upstream code references:
- CP60 migration commit 6003fe7bd6fccb53ef8e34039ddb56e47a195221,
  REAL_DEV_CONTROL_MIGRATION.sql SHA-256 a4b16b99a49f975a1e05f24e1599261d0b58f79ef06f25b491442ee9860b2f33,
  REAL_DEV_STORAGE_MIGRATION.sql SHA-256 75814a9dbca6cbbae1358013f6cd71b8b532f2dead6e47fec4fa089b0901d7bf.
- CP86 quarantine source_contract.py from successful CP89 run commit
  fb3cc0277d25c5eae4762beef37819a839941cbf, SHA-256
  5b66eca701be076b8f0dd6c61f0fbd3a6956f0fb59b04c3092443595b680d705.
- Data Feed real_dev_transport.py at 81316bcbfb71a37cd0cfd59bf610df914799af7b,
  SHA-256 c1d04041d51c3c8fc10f242e1b8e56f665c042ffc8fd6e345052e5dd70523395.

## Operational decision, avoid duplicating infrastructure unnecessarily

Capacity appears sufficient for preparation; authorization scoped isolation is
not demonstrated. Existing real preparation interfaces have old hard-coded
identity, counts, prefix and branch/secret restrictions. No body acquisition
until actual preparation authority and private persistence/readback are bound.
Two options:

Route 1. Preserve Neon production preparation architecture exactly: test new
separate metadata schemas and ACLs (not old schemas), bind dedicated
least-privilege new roles/credentials and protected runner with exact
new prefix, authorized seed, one claim and independent verifier; actual
bounded transport and terminal publication. Reuse prior controls, but setup
requires new isolated identities, not new paid services or projects.

Route 2. For this single exploratory round, separately approve a proportional
private staging route using already existing private cps-asset-recovery
repository (metadata confirms PRIVATE). Only isolated preparation branch/
one-shot workflow, no access to existing backup bodies, no new secrets or
modification of main/recovery records; private artifact only, independently
download and recompute, then durable private copy w/hash before expiry.
Do not treat a private artifact as Neon, a signed formal grant, or a
formal dataset freeze; require cap/retention and exact code/scope/one-shot
trigger validation before execution, no raw public logs. GitHub private
artifact egress/readback and capacity must be demonstrated. This would be a
material temporary storage/authority route change; do not adopt without
owner approval. If approved, later formal analytical use still needs
authenticated separate Neon input and freeze. No need to grant old
credentials to a new branch merely to stage public-origin DEV archives.

Recommendation: discuss Route 2 as simpler preparation-only option (one exploratory
round), while Route 1 remains the established path. Neither is activated in CP168.
Owner's conditional acquisition authorization is recorded, unconsumed, not
implicitly extended to alternative governance or new role provision.
