# Asset PRO — P1 VAL Quantitative Record

**Status:** AWAITING HUMAN REVIEW / NON-NORMATIVE  
**Experiment:** ASSET-P1-D1-001  
**Phase:** VAL  
**Date:** 2026-12-23  
**DEV Candidate Lock:** VERIFIED  
**VAL Provisional Lock:** NOT CREATED  
**HOLDOUT:** LOCKED

---

## 1. Execution baseline

Formal VAL consumed only the 18 candidates frozen by:

`P1_DEV_CANDIDATE_LOCK.json`

DEV Candidate Lock payload SHA-256:

`39a664062ffed6414e517ea0146fc2d2e95cf89eecef70bb996306988bb0b01a`

Active identities:

- Specification: `ASSET-P1-D1-SPEC-REV03`
- Code: `ASSET-P1-D1-CODE-0.1.1`
- Data: `ASSET-P1-DATA-0.2.0`
- Metrics-reference SHA-256: `280dd3554cf567c14dc305c4d6b37be63af4489f168b3763693d2cc3b97cd494`

No Holdout data was accessed.

## 2. Formal VAL run

GitHub Actions run:

`51402656821`

Conclusion:

> **SUCCESS**

Sequence completed:

1. DEV Candidate Lock verification — PASS;
2. reconstruction of VAL-01 / VAL-02 only — PASS;
3. verification against frozen Data Feed manifests — PASS;
4. eight asset×timeframe VAL cells — PASS;
5. deterministic repeated-run checks — PASS;
6. comparison against frozen DEV reference bands — COMPLETE;
7. blinded VAL Human Review generation — COMPLETE.

Reconstructed VAL data artifact:

- ID: `17691798954`
- digest: `sha256:2cc145ff417b1a27afaa413128f78993512d78f6b25b53bd7e2689a37da251fa`

## 3. Quantitative result

Hard blockers:

> **0**

No nondeterministic replay, direct-trend-flip blocker or execution failure was recorded.

Single-profile out-of-band observations:

`210`

Pairwise out-of-band observations:

`282`

The quantitative summary identified:

- `94` recurrent single-profile degradation signals under the frozen adjudication rules;
- `16 / 18` candidates with at least one recurrent single-profile signal;
- the two candidates without a recurrent single-profile signal were:
  - `M1-TF4H-w2-q0.25-b0-m2`;
  - `M3-TF1D-MEDIAN_TR-n10-k2.5-q0.25-b0-m2`.

These observations are **diagnostic flags, not automatic rejection decisions**.

Quantitative result SHA-256:

`8b8ab45794efb70d19807ffd155af1e58cf730db88843adf209669e2ceb0c06d`

Quantitative artifact:

- ID: `17693902560`
- digest: `sha256:c96d9251fc1143795e46a8de7359ac035dcb2b2a53313a6a2722114c5458ac46`

## 4. Blinded VAL Human Review

Review sets:

`8`

Selected cases:

`32`

VAL Human Review Manifest SHA-256:

`6d857eb8c5ca6bf13c6650fb974e840227b148330dc0d7290f4b3dc17f7334f6`

Reviewer-facing package artifact:

- ID: `17693208592`
- digest: `sha256:b5c6c15f2e1d78422a08584e82824a1cd2ca288829c2ccb58cdce4379d1c0cfd`

Separate alias mapping artifact:

- ID: `17692944154`
- digest: `sha256:5407ac08cfe5155620ccd6421c3a2cc28e84e4a80158e7140873f7d339a274b5`

The reviewer-facing packages expose only blinded aliases R01–R09 and use the corrected canonical blinding implementation.

## 5. Mandatory stop point

Revision 03 requires:

> VAL execution → frozen-band comparison → blinded VAL Human Review → adjudication → VAL Provisional Lock.

The first three steps are complete.

Human Review has not yet been completed for VAL.

Therefore:

> **VAL PROVISIONAL LOCK CANNOT YET BE CREATED.**

HOLDOUT remains locked.

---

**End of P1 VAL Quantitative Record**
