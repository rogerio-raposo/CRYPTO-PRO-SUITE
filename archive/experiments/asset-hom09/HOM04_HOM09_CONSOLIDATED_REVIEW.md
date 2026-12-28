# Asset PRO — Infrastructure qualification, consolidated review (HOM04–HOM09)

Date: 2026-12-28. **Proposal for owner review; non-normative.** Stage 55 / ASSET-P1-D1-002. No authorization for market data, production, or formal execution. Sources: CP30–CP36, CP40–CP51, Neon Free and Backup policy (CP49), credentials and operational autonomy policies (CP40–CP41). This document does not overwrite any historical result.

## 1. Verified evidence and boundaries

| Qualification | Evidence | Status within tested scope | Explicit limitation |
|---|---|---|---|
| HOM04 | CP42–44: AWS CLI authenticated S3 PUT/GET, SHA-256, anonymous denial; wrong secret and DEV-to-Control read denied; direct SQL TLS verify-full, minimum readers, cross-project credentials denied both ways | PARTIAL overall; S3 and SQL named probes PASS | No reverse S3 or cross-project write probe; management API negative NOT RUN; future roles not proven |
| HOM05 | CP45: independently verified SQL chain, seven negative cases in memory; external expected head and non-force Git CAS | PASS synthetic | Connector masked exact errors; no privileged force/delete protection |
| HOM06 | CP46: persistent Ed25519 authority over two separate runs; signed predecessor and independent verification | PASS synthetic | No operational grant; no atomic coupling with ledger or publication |
| HOM07 | CP47: competing signed Git successors, one winner, stale/rollback non-force rejected; read-only token HTTP 403 | PASS synthetic | Not universal fork protection, privileged force/delete not tested |
| HOM08 | CP48: read-only executor denied HTTP 403, separate publisher accepted HTTP 200 with fixed target, verified signed successor | PASS synthetic | contents:write repo-wide; code target restriction is not platform enforcement; mutable workflows and trusted admin boundary |
| HOM09 | CP49–51: local then connected backup of Neon SQL and S3 to private repo; exact artifact restored in isolated PostgreSQL and filesystem; independent digest, catalog, signed receipt and cursor checks | PASS connected synthetic recovery | No remote S3 restore, ACL/owner or full account disaster recovery; real capacity and cross-system atomicity not established |

Prerequisites: CP35 native synthetic database recovery and authenticated profiles; CP36 synthetic transactional global ledger (one claim winner, atomic rollback, replay denial; Ed25519 checked externally, not by SQL); prior offline baseline 73 Suite and 15 Data Feed tests PASS, not rerun here. HOM09 final successful recovery run 52405116355, job 162103033523, exact private artifact commit 04a3540308c0e95c8b33a67bcd87ff0f2cdedf4b; 7,908-byte ZIP. Earlier TLS and ordering failures remain in CP51; fixes preserved TLS verification and exact canonical equality. SQL and Git signed heads were verified separately, not an atomic operational transaction. No raw market data used.

## 2. Proposed disposition of residual risks

| Risk / gap | Development disposition proposed | Required response |
|---|---|---|
| Trusted owner/admin or authorized workflow maintainer can override settings, force/delete or alter workflows | Accept explicitly for isolated development; NOT qualified against such actors | Trusted owner root, tightly limit maintainers and workflow mutation; re-evaluate enforceable protections before commercialization. No destructive test on operational refs |
| Publisher's repo-wide token, not branch scoped | Accept only for separately scoped publisher running trusted pinned code, not for the data executor | Prove actual executor read-only/no publisher or signing token; fixed target, non-force CAS, verify before/after. Check available ref protections and actual runtime permissions; unresolved ability of executor to change refs is a blocker |
| No connected negative management API test | Keep NOT RUN; propose not a runtime requirement, because no management key belongs in the executor | Confirm absence of management credentials, scope isolation and no administrative path. Do not introduce Editor credential just to test; separately test administration if later required |
| S3 scope by branch and descendants, asymmetric probes | Accept scope of observed synthetic proof only | Actual DEV role, target and minimum scope verified; no VAL/HOLDOUT/OES credentials or descendants, deny unintended writes and access where necessary using synthetic fixture; no writes to foreign live targets |
| Neon/Git independent steps, no atomic cross-system commit | **Blocker for real acquisition until integrated fail-closed rehearsal** | Bind run, grant and head; transactional single claim; independent signer, monotonic non-force publication; reconcile pending/failed publication, mismatched/stale head or restore without reissuing consumed grant; quarantine on interruption, no automatic retry |
| Private independent copy hosted in same GitHub account; remote S3/ACL/owner restore untested | Adequate evidence of isolated synthetic recovery only; account-wide disaster recovery and Full ACL/remote recovery remain pre-commercial work | Before real preparation confirm recovery target/retention, source schema/privilege recreation plan, object digest verification, private destination and available budget; reserve restore capacity; do not treat a branch/snapshot as independent backup |
| Post-run quotas not settled | **Blocker if headroom cannot be demonstrated** | Recheck Neon and GitHub actual usage, reserve compute/storage/egress and recovery capacity, enforce capped acquisition/batches with stop on limits; zero paid overages, no upgrade; no assumption that 7,908 B equals usage |
| Synthetic component tests not integrated into operational DEV path | **Blocker for real acquisition** | One end-to-end synthetic integration with actual roles and pinned code, grant lifecycle, phase restriction, transport, persistence, independent verification and failure/recovery paths |

## 3. Proportionate closure recommendation

Approve closing the *component-level synthetic infrastructure qualification cycle* as SUFFICIENT_FOR_DEV_INTEGRATION_WITH_LIMITS, not universal PASS (HOM04 remains partial historically). Preserve Free plan and two dedicated CPS Neon projects, private recovery repo and existing resources; no new platform, billing or paid tier, no repetitive component testing by default. Retain credentials in vault while needed for approved ongoing tests, apply existing CP40 policy at cycle termination/expiry; no implicit renewal, revocation or deletion in this document. Explicitly accept owner/authorized maintainer trust during development with controls above. No commercial approval or waiver of method/gates. Pre-commercial backlog: strengthen publisher scope/ref controls and administration threat model, independent account-disaster recovery, full target restoration including S3/privileges, measured capacity/retention, production security and cost review.

## 4. Next single technical increment after approval

Resume Stage 55 implementation from Suite commit 796eaa897ca9223e4c9190b28663e42c40bcaec1 and Data Feed commit 10ee2f2e20b01c374968af61f237800ed1c128ae (verify freshness of both). Implement and qualify the integrated synthetic DEV acquisition path, not new candidates or phases:
- Pinned code/dependencies, approved DEV-only manifest and plan (124 asset-month pairs; 248 checksum/ZIP requests, NOT issued), explicit dispatch, no market network route enabled; fake data only, private storage, no secrets/prices in public outputs.
- Actual role boundaries and grant/signature/claim/receipt/head verification as CP31–36/45–48, with interrupted and concurrent states failing closed; no administrative keys.
- HTTPS TLS, allowlist, no redirects, timeout/deadline and bounded streaming, digest/ZIP, timestamp/OHLCV and independent consumer checks; offline/synthetic mode, no phase or formal authorization by default.
- Recheck Free quota/headroom, safeguards and backup/restore evidence; record measured usage and capacity before activating any real route.
- Reuse evidence already established, run regressions and targeted connected synthetic checks only where integration requires them. Demonstrate safe defaults, deny VAL/HOLDOUT, persist failures and quarantine consumed grants.

Result must be a single readiness report; stop on unmet mandatory controls. If PASS, request separate owner authorization for actual **DEV preparation only**, then validate the 16 native inputs / 32 DEV cells, manifests, checksums, gaps and causality without D1 outputs. Execution Freeze and formal DEV remain separate; VAL/HOLDOUT are blocked. Data Feed remains producer, Asset PRO independent consumer. No change to design freeze, criteria, calendar, candidates or OES. No connected test, new resource or authorization issued by this review.

## 5. Decision requested

Approve the scope-limited closure and residual risk dispositions above, and resume the integrated synthetic DEV-only qualification on existing infrastructure under the current Free policy. This decision does not authorize real data access, formal execution, new paid resources or a production release.
