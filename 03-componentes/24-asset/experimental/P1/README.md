# Asset PRO — P1 / D1 Structural Validation

**Status:** DEV CANDIDATE LOCK CREATED / NON-NORMATIVE  
**Experiment:** ASSET-P1-D1-001  
**P0 dependency:** SATISFIED — ASSET-P0-001 PASS  
**Implementation status:** VALIDATED  
**Execution Freeze:** Original + Revision 01  
**Formal DEV execution:** COMPLETE  
**DEV Human Review:** COMPLETE — single-human-reviewer mode  
**DEV Candidate Lock:** CREATED — 18 candidates  
**VAL:** AUTHORIZED SUBJECT TO DEV LOCK VERIFICATION  
**HOLDOUT:** LOCKED

---

## Purpose

P1 evaluates candidate causal swing-detection architectures and their ability to support a stable, interpretable D1 structural state.

P1 does not evaluate trading returns or predictive profitability.

## Phase Model

`DEV → candidate lock → VAL → provisional candidate lock → Structural Holdout → P1 Decision`

Holdout results may not be used for parameter retuning.

## Active Design Baseline

> **Original Design Freeze + Revision 01 + Revision 02 + Revision 03**

Active execution identity:

- Specification: `ASSET-P1-D1-SPEC-REV03`
- Code: `ASSET-P1-D1-CODE-0.1.1`
- Data: `ASSET-P1-DATA-0.2.0`
- Execution Freeze: Original + Revision 01

## DEV closeout

Formal DEV completed the frozen sequence:

1. Execution Freeze verification;
2. M3 estimator screen;
3. full DEV grids;
4. metrics/plateau computation;
5. quantitative candidate proposal;
6. DEV reference-band freeze;
7. corrected blinded Human Review;
8. adjudication;
9. final DEV Candidate Lock.

No candidate was removed during Human Review adjudication.

Locked candidates: **18**

DEV Candidate Lock:

`P1_DEV_CANDIDATE_LOCK.json`

Payload SHA-256:

`39a664062ffed6414e517ea0146fc2d2e95cf89eecef70bb996306988bb0b01a`

Metrics-reference SHA-256:

`280dd3554cf567c14dc305c4d6b37be63af4489f168b3763693d2cc3b97cd494`

Human Review SHA-256:

`34c7ac9dfb0f31aa30f380d8668983761eb9ecb3ed12d68e42508c5cc39bcc9e`

## Package

- `P1_EXPERIMENT_MANIFEST.md`
- `P1_SEGMENT_REGISTRY.md`
- `P1_METHOD_SPECIFICATIONS.md`
- `P1_PARAMETER_PROFILE_REGISTRY.md`
- `P1_MATCHING_SPECIFICATION.md`
- `P1_METRICS_SPECIFICATION.md`
- `P1_HUMAN_REVIEW_PROTOCOL.md`
- `P1_DECISION_RULES.md`
- `P1_FREEZE_CHECKLIST.md`
- `P1_DESIGN_FREEZE_RECORD.md`
- `P1_DESIGN_FREEZE_REVISION_01.md`
- `P1_DESIGN_FREEZE_REVISION_02.md`
- `P1_DESIGN_FREEZE_REVISION_03.md`
- `P1_IMPLEMENTATION_REVIEW.md`
- `P1_EXECUTION_FREEZE_RECORD.md`
- `P1_EXECUTION_FREEZE_REVISION_01.md`
- `P1_DEV_QUANTITATIVE_RECORD.md`
- `P1_DEV_HUMAN_REVIEW_PREPARATION.md`
- `P1_DEV_HUMAN_REVIEW_COMPLETED_R1.json`
- `P1_DEV_HUMAN_REVIEW_ADJUDICATION.md`
- `P1_DEV_CANDIDATE_LOCK.json`
- `P1_DEV_CANDIDATE_LOCK_RECORD.md`

## Next gate

Formal VAL may start only after verifying the DEV Candidate Lock payload and may consume only the 18 locked candidate identities and frozen DEV reference bands.

No candidate addition, parameter change, replacement or in-place retuning is permitted.

HOLDOUT remains locked until a valid VAL Provisional Lock is chained to the DEV lock.
