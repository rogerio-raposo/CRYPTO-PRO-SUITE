# CSM interface — offline implementation review
**WORKING / NON-NORMATIVE — CP161, 2027-01-01 (Recife).**
Owner authorized the CP160 ten artificial transport consistency groups only. No connected execution, new gates, empirical validation, or P9 formal.
## Reproducibility
From `experimental/CSM/code`: `PYTHONPATH=../../P0/code python -B -m unittest -v test_csm_interface`. Python 3.12.16; two actual local runs, second with PYTHONHASHSEED=31; both 10/10 PASS (subcases internal to groups, not additional counted tests).
- csm_interface.py SHA-256 e7dfc827ecd2df829e7e675f303b84fb616780d95019b1ffced5ef7df3895377
- test_csm_interface.py SHA-256 59f6189d4f6499a8814ec85a74d73b7daaf0e88892d48c04853f7a8394179479
- unchanged P0 replay.py SHA-256 6295f283bfadff81b76d59ab29989c97f46be4b142fa97df9079d78c47fd0c2c
## Results
| Group | Result | Artificial evidence |
|---|---|---|
| T01 | PASS | All seven supplied fields, alignment, RS, opaque core and raw record preserved |
| T02 | PASS | Missing, not evaluated, evaluated zero/empty distinct; no Neutral fallback; inconsistent absent value rejected locally |
| T03 | PASS | BTC/ETH proxy and mismatched Full/Lite withheld; no fallback |
| T04 | PASS | Causal clocks, expiry, scope, applicability and provenance; local field withholding |
| T05 | PASS | Four supplied labels; missing/wrong intrinsic/context/revision/horizon/dependencies withheld |
| T06 | PASS | WITHHELD gate and Confirmed lifecycle unchanged with aligned/conflicting context |
| T07 | PASS | Distinct confidence scopes; missing upstream confidence not a downgrade |
| T08 | PASS | Supplied zero RS preserved; benchmark identity/market/horizon/window/comparability/future invalid cases withheld |
| T09 | PASS | Dependent alignment and RS locally withheld; unrelated context/core preserved; independently supplied RS without declared context dependency retained |
| T10 | PASS | Canonical hash ordering for declared unordered references and map keys, revision distinction, prior cut and no mutation |
## Limits
Fixture dictionary layout and integer clocks are implementation choices only, not approved production schemas. Scope mapping, provenance, evidence refs, benchmark comparability and validity are supplied declarations, not authenticated or semantically verified; no upstream algorithm, real data, ranking, RS calculation, Lite engine, alignment classifier, confidence formula, production hardening or arbitrary malformed-input handling. Independent RS has no implicit benchmark or context dependency; the fixture must explicitly supply compatible benchmark metadata and an intrinsic link. Hash reflects normalized raw artificial message only, not truth/admission or an audit ledger. No change to P0, prior units or cross-module contracts; no integrated suite execution. 136 previous isolated groups + 10 = 146 preparatory groups, distinct from earlier P0/D1 counts. D1 remains deferred/INCONCLUSIVE, no lock/VAL/HOLDOUT; BL-ROT-001 and DF-QA-001 remain open/deferred. Closure of this isolated CSM stage proposed; subsequent progress review and D1 viability/stop rule per CP143, subject to owner review.
