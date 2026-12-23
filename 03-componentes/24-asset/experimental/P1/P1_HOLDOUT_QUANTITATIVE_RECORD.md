# Asset PRO — P1 HOLDOUT Quantitative Record

**Status:** AWAITING HUMAN REVIEW / NON-NORMATIVE EXPERIMENTAL RECORD
**Experiment:** ASSET-P1-D1-001
**Date:** 2026-12-23

## 1. Authorized execution and immutable identities

User expressly authorized formal HOLDOUT execution on 2026-12-23 in the Asset PRO continuity conversation. Freshness Gate confirmed CP15 main a62402634474ab84ea6865ccd52cf73d1b234bf1 and the preparation branch head 3540caf3146571c365062de997f52684671020de. DEV and VAL lock identities rechecked. Since manual dispatch was not available on the preparation branch, a one-time branch/path/commit-message-specific push trigger was activated after authorization. Trigger commit: 9084824bcca52b5d7fcdde93d95c0355145438c5; only the formal HOLDOUT YAML trigger and job condition changed. All execution Python and frozen analytical code unchanged.

- Specification: ASSET-P1-D1-SPEC-REV03
- Code: ASSET-P1-D1-CODE-0.1.1
- Data: ASSET-P1-DATA-0.2.0
- DEV Candidate Lock: `39a664062ffed6414e517ea0146fc2d2e95cf89eecef70bb996306988bb0b01a`
- VAL Provisional Lock: `be676e5a127e68c4f2339b13e7fd52a26ffe94dab8fc2a5c8a13ddb7471fb65d`
- Metrics-reference SHA-256: `280dd3554cf567c14dc305c4d6b37be63af4489f168b3763693d2cc3b97cd494`

## 2. Formal GitHub Actions run

Run ID: 51432167392. Conclusion: SUCCESS. Head: 9084824bcca52b5d7fcdde93d95c0355145438c5.

- Lock verification and synthetic preflight — PASS.
- Rebuild of HOLD-01/HOLD-02 only, eight asset×segment datasets, comparison with frozen manifests — PASS.
- Eight asset×timeframe HOLDOUT analytical cells — PASS, repeated replay checks in orchestration.
- Aggregate and review generation — PASS.
- HOLDOUT quantitative summary SHA-256: `9bf556973ee63bbfc1235e1fc710b839389d7d8b278caf8c5b6a633189ddabb0`.
- Summary state: AWAITING_HUMAN_REVIEW.
- No DEV/VAL band, candidate, parameter or lock was modified. Pairwise comparisons are NOT_APPLICABLE (one profile per timeframe), not a measure of zero degradation.

The detailed candidate-specific flags remain in the immutable quantitative artifact and will be adjudicated after the reviewer submits responses. Withholding their interpretation from the human reviewer reduces a potential anchoring effect. No provisional or final candidate decision was issued in this checkpoint.

## 3. Artifact evidence

- Rebuilt data: artifact 17702474805; digest sha256:f877fdae05923a82d30cf8929935defb6d1cbd67d8d4c2a97fc343ddbfadfd46.
- Quantitative result ZIP: 17705606144; digest sha256:a540561efe6be82c5a025320666595a97dd1121ae4bc588d38f13551cf8ba878 (bytes verified).
- Reviewer-facing ZIP: 17705655318; digest sha256:df8076c0c11690fe6e894c014197a2efd1442127c9469192eeabf947ec1f6753 (bytes verified).
- Separate mapping ZIP: 17705750688; digest sha256:73d96763439859d8bf2be3a624d3fd22a9612fb52ce1d89eeacdf2637fa2e759 (official metadata; not disclosed in reviewer-facing deliverables).

Review manifest SHA-256: `05efe6cc31f091a4edeb8327ee7b3ca59fcfcf1b578c0413792d63d5a0561178`, verified against summary and all eight package hashes. Eight selected chronological median cases; eight NO_ELIGIBLE_CASE for highest candidate disagreement, as pre-approved. Reviewer package renders candles, marked swings and confirmation spans, regimes, structural-event and protected-action occurrence lanes; nine PDF pages including guidance. ZIP with PDF, MD and semicolon CSV validated against local files; reviewer delivery ZIP SHA-256: `1c70331626e2611ae18a55d88cadd31434bb853c57a1e2e3d7ed55c5a9ef44fe`. The PDF stored in Library was transparently reserialized, but all nine rasterized pages were compared and identical to the original. No quantitative degradation interpretation or alias mapping is included in the reviewer package.

Single human reviewer; alias-only presentation, but identity inferable with one candidate per timeframe. Human findings remain diagnostic.

## 4. Mandatory stop

HOLDOUT quantitative: COMPLETE.
HOLDOUT Human Review: PENDING (8 cases × 7 answers).
HOLDOUT adjudication: PENDING.
Final P1 decision: NOT ISSUED.

No parameter tuning, candidate replacement, new lock or modification of frozen reference bands. Complete human review before final adjudication and P1 decision.
