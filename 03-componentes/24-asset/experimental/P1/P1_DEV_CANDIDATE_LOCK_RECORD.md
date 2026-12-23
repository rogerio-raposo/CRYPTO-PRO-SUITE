# Asset PRO — P1 DEV Candidate Lock Record

**Status:** DEV CANDIDATE LOCK CREATED / NON-NORMATIVE EXPERIMENTAL RECORD  
**Experiment:** ASSET-P1-D1-001  
**Phase transition:** DEV → VAL  
**Candidate count:** 18

## Frozen references

- Metrics-reference SHA-256: `280dd3554cf567c14dc305c4d6b37be63af4489f168b3763693d2cc3b97cd494`
- Corrected Human Review Manifest SHA-256: `8f71f73088db2d89583c74554ffa4166d54b0376a0ba4ad25404a60c26fa42f4`
- Human Review SHA-256: `34c7ac9dfb0f31aa30f380d8668983761eb9ecb3ed12d68e42508c5cc39bcc9e`
- DEV Candidate Lock payload SHA-256: `39a664062ffed6414e517ea0146fc2d2e95cf89eecef70bb996306988bb0b01a`

## Result

No candidate was removed during DEV Human Review adjudication.

The lock contains the 18 candidate records from the frozen quantitative proposal, including behavioral labels, plateau membership, pooled DEV Swing Density, single-profile reference bands and the frozen pairwise reference bands.

The payload was generated using the canonical serialization rule implemented by `phase_gate.py` and is structurally valid for `DEV_CANDIDATE_LOCK`.

## Gate consequence

> **VAL AUTHORIZED only after verification of this DEV Candidate Lock.**

Holdout remains locked until a valid VAL Provisional Lock is chained to this DEV lock.
