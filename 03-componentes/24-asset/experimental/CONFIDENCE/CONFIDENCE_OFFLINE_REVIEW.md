# Asset PRO — Claim-specific Confidence offline review
**Status:** WORKING / NON-NORMATIVE / TECHNICAL-SYNTHETIC PASS / CLOSURE PROPOSED.
**Date:** 2027-01-01 (Recife) | Increment 116 | CP159.
**Authority:** owner approved CP158 and T01–T12 only.

## Scope and reproducibility
Python 3.12.16 stdlib; original P0 canonical serializer/hash unchanged. Two runs: initial 12/12 PASS; reinforced T06 explicit dependency evidence-class consistency and T10 contextual parent rejection, final 12/12 PASS, exit 0. Artificial fixtures only; no data acquisition, connected execution, real Confidence computation, integrated output, new state/gate/threshold, formal P8 or market replay. From code directory:
```sh
python -I -B -c 'import sys,runpy;sys.path.insert(0,".");sys.path.insert(0,"../../P0/code");runpy.run_path("test_confidence_contract.py",run_name="__main__")'
```

| Artifact | SHA-256 |
|---|---|
| [confidence_contract.py](code/confidence_contract.py) | 8777d1f20a35ebbf97a1aeeaad974c72538825e24b8aa4e901d12420243f11a6 |
| [test_confidence_contract.py](code/test_confidence_contract.py) | fad695c7801192407b0abcb5a2164ab76d1972cf2723d1c1c33ee783353625ea |
| [P0 original](../P0/code/replay.py) | 6295f283bfadff81b76d59ab29989c97f46be4b142fa97df9079d78c47fd0c2c |

## Results
| Case | Verification | Result |
|---|---|---|
| T01 | distinct claim identities/levels, no aggregate | PASS |
| T02 | conceptual component codes distinct from candidate levels, missing metadata not default | PASS |
| T03 | not assessed/null vs supplied C0, substantive withheld, explicit epistemic retained | PASS |
| T04 | declared provenance/scope, future/expired/missing/parent-cycle and parent availability | PASS |
| T05 | local sufficiency distinct from supplied level and unrelated global status | PASS |
| T06 | observed price/proxy transport and declared predicate/class incompatibility | PASS |
| T07 | shared lineage contradicts explicit independence, distinct roots not proof | PASS |
| T08 | supplied targeted conflicts, nondecisive tension, missing resolution and unaffected claim | PASS |
| T09 | optional vs decisive unavailable references, declared bottleneck | PASS |
| T10 | supplied prior withheld/hard gate failure, separate CSM/Setup levels, contextual dependencies/parent rejection, no lifecycle change | PASS |
| T11 | C6 stability limitation with only P0/replay; supplied classification-scope metadata | PASS |
| T12 | canonical order variation, earlier supplied cut unchanged, raw vs admitted value | PASS |

## Engineering boundaries
Adapter checks explicit supplied artificial claim envelopes, component availability, levels, evidence links/lineage, conflict links and local admission consistency only. Upstream context compatible only as explicitly supplied, cannot satisfy intrinsic decisive dependency or intrinsic parent. Source, predicate, evidence class, independence, verification, coverage, decisive flags, conflict materiality, resolution and C6 classification-scope labels are supplied, not independently authenticated or computed. Component metadata absent/optional is retained as limitation, not automatic confidence penalty. Diagnostics are per claim, not production sufficiency statuses or confidence ratings. A supplied negative/withheld premise/hard gate remains unavailable for substantive output; no new classification, score, level, threshold, confidence multiplier or lifecycle transition. Unknown confidence kept null or raw supplied level unverified; explicit C0 prevents substantive value; explicit Indeterminate is retained separately, not directional. No persistence/cross-cut ledger: canonical digest covers normalized raw supplied fixture (including malformed/future reference metadata if provided, **not** admissibility, not authenticated evidence and not production visibility); future/expired proof not accepted for claims. Earlier cut immutability means input not mutated; no automatic replay/historical revision. Schema errors may be raised on malformed fixture shapes; tests do not replace formal empirical validation. No runtime integration with O6/CSM/Setup/Synthesis, no real C6 stability evidence. Existing 124 preparatory groups not rerun; total 136/136 separately executed groups, not integrated validation.

## Proposed disposition
Owner review of isolated technical-synthetic closure. Next CP143 class I/II documentary focal CSM interface boundary and missingness using upstream contract CP05 §14/BL-ROT-001; no CSM actual acquisition, calculation, Capital Rotation substitution or P9 formal. D1 deferral and formal sequence preserved. No new microgates.
