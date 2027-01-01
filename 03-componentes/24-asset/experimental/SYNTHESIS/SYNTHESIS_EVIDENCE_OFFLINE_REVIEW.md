# Asset PRO — Conditional synthesis evidence offline review
**Status:** WORKING / NON-NORMATIVE / TECHNICAL-SYNTHETIC PASS / CLOSURE PROPOSED.
**Date:** 2027-01-01 (Recife) | Increment 112 | CP155.
**Authority:** owner approved CP154 and isolated 16 artificial cases.

## Scope and reproducibility
Pure conditional consistency unit, Python 3.12.16, standard library, original P0 canonical JSON/SHA-256 helpers unchanged, no replay execution necessary for static snapshot. No D1–D5 analytics/runtime, output unit modification, real data, network in tests, acquisition, database, credentials, workflows, CSM calculation, Confidence, lifecycle or formal P6. Two local executions: initial 16/16 PASS, reinforced explicit resolution evidence and lineage availability/causality, final 16/16 PASS, exit 0.

From this directory's code subdirectory:
```sh
python -I -B -c 'import sys,runpy;sys.path.insert(0,".");sys.path.insert(0,"../../P0/code");runpy.run_path("test_synthesis_contract.py",run_name="__main__")'
```

| Artifact | SHA-256 |
|---|---|
| [synthesis_contract.py](code/synthesis_contract.py) | 09e04343d53c05e0980502a6271a03c2f1c4e14da35aeb1491cb61bb21b2b1f9 |
| [test_synthesis_contract.py](code/test_synthesis_contract.py) | 292f2e1e06b4f2819a5ff2e8eb78712c10ed9dceb45989b9db0fe7f28af01360 |
| [P0 original](../P0/code/replay.py) | 6295f283bfadff81b76d59ab29989c97f46be4b142fa97df9079d78c47fd0c2c |

## Results
| Case | Verification | Result |
|---|---|---|
| T01 | supplied role semantics, claims and gate consistency; no score/Confirmed | PASS |
| T02 | scenario-relative shared evidence and common intrinsic reference; duplicate claim rejected | PASS |
| T03 | compatible tension preserved; no automatic downgrade | PASS |
| T04 | nondecisive vs externally decisive material tension, local withholding | PASS |
| T05 | unresolved critical contradiction, independently verified negative preserved, not invalidated | PASS |
| T06 | epistemic conflict affects linked gate/claim, independent claim unaffected | PASS |
| T07 | missing vs explicit negative premise; optional absence not negative | PASS |
| T08 | F1 negative required gate not compensated by many supports or optional D3 | PASS |
| T09 | missing F2 Acceptance and non-D3 basis not substituted | PASS |
| T10 | F4 D3 basis, negative vs all-supplied consistency, no Confirmed | PASS |
| T11 | expiry/simultaneous validity; decisive vs optional degradation | PASS |
| T12 | no scenario/family, Indeterminate distinct from missing/dependencies | PASS |
| T13 | CSM/Confidence do not repair hard gate, C0 withholds substantive claim | PASS |
| T14 | shared lineage retained; unavailable parent, cycle, duplicate and identity mismatch | PASS |
| T15 | prior snapshot selection, future IDs hidden, improper future/foreign source rejected, incomplete/expiry unavailable | PASS |
| T16 | canonical shuffled order, competing F2/F4 retained, later explicit evidenced resolution and old snapshot unchanged | PASS |

## Engineering restrictions
Single synthetic identity/horizon; external fixture supplies predicates, gate states, verification, role/conflict classification, decisiveness and applicability, supplied classifications and confidence only. A separate intrinsic scope contains common Bias by reference; no cross-scenario vote. A required predicate/gate declared SATISFIED may be effectively INDETERMINATE when proof cannot be verified; negative assertion requires verified basis, and when decisive conflict is unresolved an explicitly independently verified negative additionally requires basis outside the declared conflict evidence. Gate checks use required predicate links supplied per gate, no full family eligibility or setup state. All-supplied check is limited to listed gate assertions, not proof of absence of lapse/invalidation, completeness of fixture or confirmation window/event. CFT-3/4 effects are local to declared dependencies; CFT-2 only blocks if external decisive unverifiability is declared. Contextual CSM cannot be intrinsic gate basis. Nondecisive tension preserved, not numerical score or downgrade. Lineage recursively checks availability and clocks but does not authenticate source, compute evidence independence or resolve truth. The adapter selects an already assembled visible snapshot from artificial revisions; no intrabar or historical assembly, no direct market gap detection: caller supplies separate island/source identity and admissibility/complete/expiry flags. No persistent revision ledger or cross-snapshot conflict-resolution adjudicator; earlier snapshot unchanged, later resolution requires explicit eligible reference in that supplied snapshot. Ordinary malformed input may raise schema exceptions, no normal output. No real Bias/Coherence, Confidence, CSM, setup, global data sufficiency, execution or CSE integration. All actual role assignment, verification, materiality and efficacy open.

## Proposed disposition
Close this isolated preparatory consistency stage only after owner review. As next focused CP143 class II package, propose documentary F1–F4 setup identity and lifecycle/event-log invariants with externally supplied artificial predicates/events; preserve CP05 states/transition restrictions and actual eligibility/gate/confirmation dependencies, no new lifecycle or thresholds, no actual confirmation, no P7 formal. Avoid a broad engine on artificial inputs. D1 deferred and original formal order preserved.
