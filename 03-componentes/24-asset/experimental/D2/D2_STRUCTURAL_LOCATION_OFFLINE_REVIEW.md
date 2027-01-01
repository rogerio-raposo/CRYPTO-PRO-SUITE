# Asset PRO — D2 conditional Structural Location: offline review
**Status:** WORKING / NON-NORMATIVE / TECHNICAL-SYNTHETIC PASS / CLOSURE APPROVED (CP150).
**Date:** 2027-01-01 (Recife) | Increment 106 | CP149.
**Authority:** owner approval following CP148 authorizing the isolated implementation and execution of the 20 planned artificial cases only.

## Scope and execution
Implemented [candidate contract](../../D2_STRUCTURAL_LOCATION_WORKING_SPEC.md) as a pure, non-production unit with immutable state, artificial price/map/scenario envelopes and exact rational arithmetic. Reused original P0 CausalReplay, canonical JSON, SHA-256 and restore position/dataset checks without modification. Python 3.12.16; standard library only. No network, CEX, database, workflow dispatch, credentials, real datasets or D1/D3/D5 executions; no P2 formal or new gate. Two local executions including added revision regression/conflict assertions, 20/20 PASS on final source, exit 0.

Reproduce from this directory's code subdirectory:
```sh
python -I -B -c 'import sys,runpy;sys.path.insert(0,".");sys.path.insert(0,"../../P0/code");runpy.run_path("test_structural_location.py",run_name="__main__")'
```

| Artifact | SHA-256 |
|---|---|
| [structural_location.py](code/structural_location.py) | 2bed1d820610bf900c05a40ea219c858889050001fd5122329f11dee878fa8c7 |
| [test_structural_location.py](code/test_structural_location.py) | 672ae3b431d4cb275efa1a5e726f69e261250f3bf78f6ff5d8f21fadf9ba9910 |
| [unchanged P0 replay](../P0/code/replay.py) | 6295f283bfadff81b76d59ab29989c97f46be4b142fa97df9079d78c47fd0c2c |

## Result
| Case | Verified | Result |
|---|---|---|
| T01 | anchor ≠ edge, width, BELOW | PASS |
| T02 | closed bounds, signed anchor distance and edge | PASS |
| T03 | invalid bounds/prices, no mutation | PASS |
| T04 | supplied range coordinate incl. outside, null absence | PASS |
| T05 | UP near boundary not anchor | PASS |
| T06 | DOWN near boundary | PASS |
| T07 | zero inside or touch, either direction | PASS |
| T08 | behind or empty complete map: no reference, not infinity | PASS |
| T09 | supportive/nonmaterial preserved, not blockers | PASS |
| T10 | incomplete/unresolved coverage, known distances separated | PASS |
| T11 | missing map vs scenario, incompatible identity reject | PASS |
| T12 | transitive overlap/touch, positive gap separate, mixed leaves | PASS |
| T13 | room uses leaf, not overlay envelope | PASS |
| T14 | ties and protected priority retained, nearest distance separate | PASS |
| T15 | R4 contextual, missing VP, volume-only flag preserved | PASS |
| T16 | frozen initial 10, current 7/delta -3; revised map current 12/null delta | PASS |
| T17 | missing/late/initial incomplete confirmation, no backfill; temporary scenario omission preserves snapshot | PASS |
| T18 | causal visible map, future IDs withheld, expiry, cross-TF binding, incomplete/P0 blocker, gap/new revision, source mismatch and revision conflict/regression | PASS |
| T19 | deterministic order/prefix, P0 checkpoint restore, wrong hash/offset/identity/profile/scenario/map/dataset and duplicate rejection | PASS |
| T20 | scale invariance (independent artificial state), exact tiny positive raw distance despite rounded fraction | PASS |

## Design restrictions and limitations
Map coverage, roles, materiality, validity, source bindings, P0 admission and confirmation are trusted synthetic assertions; implementation checks geometry/envelope, not truth or actual completeness. Only one active scenario/lane state is maintained (temporary omission retains the same scenario snapshot; no multi-scenario history store); new scenario needs its own observation. Confirmation freezes only at the exact replay observation, otherwise no retrospective backfill. Adapter passes only visible zone revisions; a later visibility/content change under the same map revision is rejected, requiring a new immutable revision; validity expiry does not rewrite the original map and the effective active-role digest prevents comparison across changed active membership. Gap invalidates old binding; new compatible revision required. R4 context only. Strict candidate restrictions do not settle real selection, lifecycle, cross-TF semantics, widths, materiality, completeness, or evidence authenticity. Invalid/missing required shapes may raise InputError or an ordinary input/schema exception rather than a standardized production error envelope; no state change. P0 admission flags are supplied fixture assertions, not a new validator. No hosted tests or empirical inference, no claim of production readiness or standalone D2 methodology.

## Proposed disposition
Technical-synthetic contract PASS (20/20); close this isolated preparatory increment only upon owner review. Preserve D3/D5 approved isolated closures, D1 formal DEV INCONCLUSIVE and deferred, and original formal pilot sequence. Proposed next package: D4-Core conditional documentary specification, limited to supplied artificial antecedent SLPZ references and geometric sweep/displacement, proxy vs observed; exclude Advanced, Derivatives, Flow, real data, thresholds/calibration and P5 formal. No automatic implementation or execution approval.

## Subsequent disposition — CP150
Owner approved the technical-synthetic closure of CP149 by authorizing continuation. This closes only the isolated preparatory scope with the recorded 20/20 PASS, not formal P2, integration or empirical homologation. No retest or runtime modification; all restrictions and dependencies remain. The previous proposed disposition is retained for traceability. See [CP150](../../../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2027-01-01_CP150.md).
