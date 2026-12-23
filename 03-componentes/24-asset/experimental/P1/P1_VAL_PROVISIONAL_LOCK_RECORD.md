# Asset PRO — P1 VAL Provisional Lock Record

**Status:** VAL PROVISIONAL LOCK CREATED / NON-NORMATIVE EXPERIMENTAL RECORD
**Experiment:** ASSET-P1-D1-001
**Phase transition:** VAL → HOLDOUT (operational HOLD)
**Date:** 2026-12-23

## Frozen identity

- Specification: ASSET-P1-D1-SPEC-REV03
- Code: ASSET-P1-D1-CODE-0.1.1
- Data: ASSET-P1-DATA-0.2.0
- DEV lock: `39a664062ffed6414e517ea0146fc2d2e95cf89eecef70bb996306988bb0b01a`
- Metrics-reference SHA-256: `280dd3554cf567c14dc305c4d6b37be63af4489f168b3763693d2cc3b97cd494`
- VAL quantitative result: `8b8ab45794efb70d19807ffd155af1e58cf730db88843adf209669e2ceb0c06d`
- VAL review manifest: `6d857eb8c5ca6bf13c6650fb974e840227b148330dc0d7290f4b3dc17f7334f6`
- VAL Human Review SHA-256: `f22ba91489389f4350fc002fecef95a275d12978fbbd8c3695e809babe863d57`
- VAL Provisional Lock payload SHA-256: `be676e5a127e68c4f2339b13e7fd52a26ffe94dab8fc2a5c8a13ddb7471fb65d`

## Retained candidates

- `M1-TF4H-w2-q0.25-b0-m2` — Responsive.
- `M3-TF1D-MEDIAN_TR-n10-k2.5-q0.25-b0-m2` — Balanced.

All 16 other candidates removed under frozen material degradation rules. The two retained records are exact DEV records, with no changed parameters, labels, single-reference bands or plateau metadata. No eligible same-timeframe retained pair exists; pair_reference_bands is empty, not recalculated. The full DEV bands remain immutable in DEV Candidate Lock.

## Verification

The frozen phase_gate implementation, commit 920db7af28d2ec1d1d5791829a7980079525a221, validated both lock payloads and the DEV→VAL chain in an offline metadata-only check. The gate returns the two retained IDs; negative checks reject mutated record, novel candidate, wrong prior hash and wrong payload hash.

The method-level validation remains independent of operational authorization. No Holdout data was accessed. The Holdout sampling design/implementation must be reconciled before execution: one profile per timeframe makes highest candidate disagreement ineligible; the chronological median requirement needs a deterministic implementation consistent with the frozen protocol. Do not modify candidate selection to address a sampling issue.

**VAL: COMPLETE. VAL Provisional Lock: CREATED. HOLDOUT: OPERATIONAL HOLD / NOT EXECUTED.**
