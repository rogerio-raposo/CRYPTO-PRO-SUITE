# Asset PRO — Setup hypothesis and lifecycle offline review
**Status:** WORKING / NON-NORMATIVE / TECHNICAL-SYNTHETIC PASS / CLOSURE PROPOSED.
**Date:** 2027-01-01 (Recife) | Increment 114 | CP157.
**Authority:** owner approved CP156 and its 16 isolated offline test groups.

## Scope and reproducibility
Python 3.12.16, standard library, original P0 canonical serializer/hash reused byte-identically. Two executions: first 16/16 PASS; reinforced T10 intrinsic predicate provenance (CSM/Confidence not gate proof) and T14 prior terminal-history ID reuse, final 16/16 PASS, exit 0. No network, real data, replay execution, database, workflow, credentials, actual transition/confirmation engine, P7 or other formal pilot. Run from code directory:
```sh
python -I -B -c 'import sys,runpy;sys.path.insert(0,".");sys.path.insert(0,"../../P0/code");runpy.run_path("test_setup_lifecycle_contract.py",run_name="__main__")'
```

| Artifact | SHA-256 |
|---|---|
| [setup_lifecycle_contract.py](code/setup_lifecycle_contract.py) | 58ba62f7faa74f258d2a57b5b3d8b03cbc4a985061dedd647a9b2cd3a088bfaf |
| [test_setup_lifecycle_contract.py](code/test_setup_lifecycle_contract.py) | 535b97b10b55e85172484911d68ab79ff3bc4740a64a9251aadd14a82d643a03 |
| [P0 original](../P0/code/replay.py) | 6295f283bfadff81b76d59ab29989c97f46be4b142fa97df9079d78c47fd0c2c |

## Results
| Case | Verification | Result |
|---|---|---|
| T01 | identity, scope, causal references, snapshot not mutated | PASS |
| T02 | fixed family/direction/horizon/premise/version; distinct supplied ID | PASS |
| T03 | explicit absence vs metadata; no fake lifecycle label | PASS |
| T04 | F1 no universal D3; verified negative not compensated | PASS |
| T05 | F2 PCSB and specific D3 Acceptance, missing/negative/breach substitute | PASS |
| T06 | F3 required transition predicate | PASS |
| T07 | F4 specific D3 evidence and distinct competing F2 | PASS |
| T08 | supplied simultaneous confirmation record; invalidation/lapse/ambiguity | PASS |
| T09 | expiry, non-overlap, missing window, future, ambiguity, first instant | PASS |
| T10 | decisive vs optional degradation; Confidence/CSM not intrinsic gate proof | PASS |
| T11 | pre-only lapse, positive and post-confirmation negative | PASS |
| T12 | resolution post-confirmation only | PASS |
| T13 | supplied extension with valid thesis; reverse same ID rejected | PASS |
| T14 | all terminal states nonextendable; changed identity or rewritten terminal history rejected | PASS |
| T15 | duplicate, missing predecessor, foreign identity/island, future, collision and branch ambiguity | PASS |
| T16 | earlier supplied cut immutable across appended event and reordered input; missing history not absence | PASS |

## Engineering boundaries
The unit checks explicit artificial snapshots and declared visible logs; no state is generated, no family or market eligibility is inferred, and no real confirmation is returned. Initial supplied Watch/Developing roots are a fixture support boundary; other initial labels require supplied antecedents and are out of scope. Only explicitly supported transition pairs are tested, other pairs out of scope, not a new normative lifecycle graph. Reason predicates, directions, metadata, source/island, origin scenario binding, gate truth and intervals are supplied externally. Verified required gate evidence must visibly reference a specific intrinsic predicate (D3 mandatory F2/F4), and gate intervals must overlap at the supplied first instant (max start of supplied intervals); no proof of full historical evidence coverage, true earliest opportunity, real classification, gate validity or source authentication. Gate references are checked for clocks/scope and supplied binding, not real independence or verification. State/event consistency does not compute eligibility, threshold, timing, Confidence, CSM, or data sufficiency. Watch/developing fixture origin and supplied development event are not proof of eligibility or interaction. Chronological chain follows explicit predecessors, with ambiguity withheld and no tie adjudication. Compare two supplied histories checks prefix, identity, earlier visibility and canonical digest; no durable cross-snapshot identity registry, earlier evidence archive or global uniqueness guarantee. Digest covers supplied snapshot and ordered events, not referenced payloads; no source hash/authentication claim. Missing/malformed inputs may be diagnostic or schema errors outside supported fixture shape. No integration with synthesis runtime, Output/CSE, or market replay, no new state/gate/threshold. Existing 108 tests and pilots not rerun; cumulative 124/124 is sum of separately approved preparatory groups, not integrated validation.

## Proposed disposition
Close the isolated technical-synthetic stage upon owner review. Next CP143 class I/II preparation: a documentary focal Confidence contract (claim-specific scope, dimensions/scale existing, missing/conflicting evidence, provenance, ceiling restrictions if already defined), without formula/new thresholds, actual Confidence calculation or formal P8. Preserve D1 deferral, formal sequence and all existing gates.
