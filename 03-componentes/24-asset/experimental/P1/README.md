# Asset PRO — P1 / D1 Structural Validation

**Status:** VAL QUANTITATIVE COMPLETE / AWAITING HUMAN REVIEW / NON-NORMATIVE  
**Experiment:** ASSET-P1-D1-001  
**P0 dependency:** SATISFIED — ASSET-P0-001 PASS  
**Implementation status:** VALIDATED  
**Execution Freeze:** Original + Revision 01  
**Formal DEV execution:** COMPLETE  
**DEV Human Review:** COMPLETE — single-human-reviewer mode  
**DEV Candidate Lock:** CREATED — 18 candidates  
**Formal VAL quantitative execution:** COMPLETE  
**VAL Human Review:** PENDING  
**VAL Provisional Lock:** NOT CREATED  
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

Formal DEV completed the frozen sequence and locked **18** candidates.

DEV Candidate Lock:

`P1_DEV_CANDIDATE_LOCK.json`

Payload SHA-256:

`39a664062ffed6414e517ea0146fc2d2e95cf89eecef70bb996306988bb0b01a`

Metrics-reference SHA-256:

`280dd3554cf567c14dc305c4d6b37be63af4489f168b3763693d2cc3b97cd494`

DEV Human Review SHA-256:

`34c7ac9dfb0f31aa30f380d8668983761eb9ecb3ed12d68e42508c5cc39bcc9e`

## VAL quantitative execution

Formal VAL run `51402656821` completed successfully.

- DEV Candidate Lock verification: PASS;
- VAL-01 / VAL-02 frozen data verification: PASS;
- 8 asset×timeframe cells: PASS;
- hard blockers: **0**;
- single-profile out-of-band observations: **210**;
- pairwise out-of-band observations: **282**;
- recurrent single-profile degradation signals: **94**, affecting **16/18** candidates;
- blinded Human Review sets: **8**;
- Human Review cases: **32**.

Quantitative result SHA-256:

`8b8ab45794efb70d19807ffd155af1e58cf730db88843adf209669e2ceb0c06d`

VAL Human Review Manifest SHA-256:

`6d857eb8c5ca6bf13c6650fb974e840227b148330dc0d7290f4b3dc17f7334f6`

These degradation observations are diagnostic and do not remove candidates automatically.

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
- `P1_VAL_QUANTITATIVE_RECORD.md`

## Next gate

Complete the blinded **VAL Human Review** using only the 32 frozen review cases.

Then adjudicate reproducible rule-level defects against the frozen quantitative diagnostics.

Only after that may a `VAL_PROVISIONAL_LOCK` be created.

No candidate addition, parameter change, replacement or in-place retuning is permitted.

HOLDOUT remains locked.
