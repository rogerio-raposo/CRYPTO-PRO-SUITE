# Asset PRO — P1 HOLDOUT Offline Preflight Record

**Status:** PREFLIGHT OFFLINE PASS / NON-NORMATIVE EXPERIMENTAL RECORD
**Experiment:** ASSET-P1-D1-001
**Date:** 2026-12-23
**Analytical HOLDOUT access:** NOT ACCESSED / operational authorization required

## 1. Freshness and immutable identities

- CP14 main: d3c5c21a6a8aae6bdb3255535fcde11a213bd70f.
- Specification: ASSET-P1-D1-SPEC-REV03; code: ASSET-P1-D1-CODE-0.1.1; data: ASSET-P1-DATA-0.2.0.
- Frozen analytical code commit: 920db7af28d2ec1d1d5791829a7980079525a221.
- DEV lock: `39a664062ffed6414e517ea0146fc2d2e95cf89eecef70bb996306988bb0b01a`; VAL lock: `be676e5a127e68c4f2339b13e7fd52a26ffe94dab8fc2a5c8a13ddb7471fb65d`; metrics-reference: `280dd3554cf567c14dc305c4d6b37be63af4489f168b3763693d2cc3b97cd494`; VAL Human Review: `f22ba91489389f4350fc002fecef95a275d12978fbbd8c3695e809babe863d57`.
- Both locks and completed VAL review recovered from main; blob SHA verified. Chained lock verification returns exactly M1-TF4H-w2-q0.25-b0-m2 and M3-TF1D-MEDIAN_TR-n10-k2.5-q0.25-b0-m2. No candidate pair within a timeframe; no parameter, band, lock or candidate change.

## 2. Approved interpretation of HOLDOUT review sampling

The user explicitly approved on 2026-12-23: “Aprovo preservar o caso mediano cronológico e omitir a discordância”.

Apply P1_HUMAN_REVIEW_PROTOCOL §4 (two HOLDOUT-specific criteria), §7.1/7.4 (causal trailing windows), §8.1 and §8.4 (ineligible criterion explicitly omitted) and §10.2 (only VAL-locked profiles). The four-case selector is DEV/VAL-specific and is not used wholesale for HOLDOUT.

- Highest disagreement: `NO_ELIGIBLE_CASE`, reason `NO_ELIGIBLE_CANDIDATE_PAIR`, in every asset/timeframe cell.
- Chronological median non-extreme: from the remaining eligible causal windows, sorted by focal timestamp; because no extreme window is selected, all eligible windows remain. Select index (N−1)//2 (earlier middle if N is even). If no window exists, mark `NO_ELIGIBLE_CASE` with its reason.
- 120 evaluable bars on 4h, 90 on 1d, existing frozen truncated-island rule, no future bars and no cross-island window. Eight selected cases maximum versus target 16; omissions explicitly counted; no invented comparator or retuning.
- Pairwise metrics and bands are not applicable, not a zero-degradation proof. Keep R01 alias-only serialization, mapping separate. **Effective blinding is limited:** there is one known candidate per timeframe, so identity is inferable; single-reviewer findings remain diagnostic and cannot be the sole rejection or acceptance basis.
- This decision is a pre-access operational interpretation of the HOLDOUT-specific chronological-median criterion, not a change to detector, reference bands, candidate eligibility, data or frozen DEV/VAL semantics.

## 3. Frozen regression reconciliation

All ten frozen analytical implementation files were recovered from the pinned commit and verified by Git blob SHA. Python 3.12.16 synthetic-only runs:

| Check | Result |
|---|---|
| Original 0.1.0 regression A/B | PASS — `6db044c41297d0e9af3c526195cc314c8883ff38244541491ae3eef8662ac63d` |
| Corrected 0.1.1 regression A/B | PASS — `d1c2cee71051e03247e4e5473685886f77588788e431b5f37f3c6a54dcf880ea` |
| Causal checkpoint/restart deterministic result | PASS — `877c157331dd09501c93291c5e427bf8ce4f3798db55a340adcc2ea30d609f6b` |
| Prefix invariance, future timestamp, island reset | PASS |

The full regression summary hash differs after blinding correction because it includes the review package SHA. Original review package SHA: `760f41b4c221b48941bbeffaea8c589251cc8a9119625c245eece0555317c54e`; corrected: `3c0a8da38239c9a66cdfcc0fc174bc7000799a0b5bb535cab61b82dab2b7897f`. All other regression summary fields equal after removing only this field. This reconciles the historical assertion in Execution Freeze Revision 01 that the analytical results remained unchanged; it is not accurate to say the encompassing summary hash itself was unchanged. The archived GitHub regression artifact was unavailable (404), so the evidence is a fresh offline reproduction from the two pinned commits, not a claim of artifact byte reproduction. The causal hash reproduces the frozen value. No frozen code changed.

## 4. New execution-only adapter and orchestrator

Branch: `execution/asset-p1-holdout-preflight` (separate from VAL and main).
Commit: `3540caf3146571c365062de997f52684671020de`.
Parent: `e1e7f3e6ad6dfcfb7d8b6c069a9998c5ddff72e3` (actual formal VAL run head, with unchanged compare_scalar/compare_single and catalog helpers).
Only five new files, no detector or existing workflow modified:

| File | SHA-256 |
|---|---|
| holdout_review.py | `fa2a79ec7bb62db8b3349baa39861c267fe98972e237926418cfc4db014e2b4d` |
| holdout_orchestrator.py | `47f2a3df86b51649e9809a4400dfd7d45797bfa0fecf431df5fae9f22899c64f` |
| holdout_preflight.py | `4a83d181bd36525cc8e8f56e845bcca1662f860475a3c984b189adc82be26984` |
| holdout_orchestration_preflight.py | `d03c12293fbdc65fbd861b8e5f93bc5c2361aa571fade2dddb17e60714e998f6` |
| asset-p1-formal-holdout.yml | `5d56bf3fcdde0271e4d8919de55c0a87f8942a40058724bab017c886df2d307a` |

The new HOLDOUT-only adapter uses the frozen causal diagnostic window generator and the exact permitted serialization and timing filters. The dedicated orchestrator checks exact locks before any read, runs only the locked profile per timeframe in each HOLD-01/HOLD-02 cell, repeats each replay, uses frozen single bands and recurrence definitions, emits pairwise NOT_APPLICABLE and stops at review/adjudication.

## 5. Offline implementation evidence

- Eight sampler fixtures: both timeframes, odd/even candidate windows, truncated context and multiple islands. Median choice, repeated output, exact serializer equivalence to frozen serializer (test-only selector injection), alias integrity, causal bounds, no cross-island/future records all PASS.
- Negative controls: empty windows omitted, unexpected eligible pair rejected, duplicate focal timestamp rejected, unlocked profile rejected.
- Eight-cell synthetic orchestration and aggregation, two fictional segments per cell; identical repeated outputs, 8 median cases, 8 omitted disagreement cases, no pairs; missing lock prevented the analytical-read function from being called. PASS.
- Synthetic data only. No real HOLDOUT dataset, candle, artifact or analytical output read.
- Data Feed producer frozen source supports HOLD-01/HOLD-02 explicitly; eight frozen manifest *paths* confirmed from Git tree metadata without reading their contents. Actual rebuild and manifest verification must occur after authorization.

## 6. Operational workflow boundary

The prepared workflow uses workflow_dispatch only, explicit input ASSET-P1-D1-001/HOLDOUT and downstream dependencies on successful lock verification/synthetic preflight. Static YAML trigger and dependency checks pass; actual GitHub Actions workflow execution has not been validated. The prepared branch had zero workflow runs at verification. The existing VAL push workflow targets only execution/asset-p1-val.

GitHub workflow_dispatch requires registration of the workflow on the default branch; this workflow presently exists only on the preparation branch. After explicit operational authorization, arrange a narrowly scoped trigger using the prepared commit (e.g., deliberate branch-specific trigger activation as in VAL, or register manual workflow with pinned execution source). Do not activate or run in this preflight. No Holdout execution is claimed.

**Conclusion:** Offline preflight PASS; HOLDOUT operational authorization still pending. No methodology retuning, no changes to frozen code, data, bands or identities.
