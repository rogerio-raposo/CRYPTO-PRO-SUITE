# ASSET-P1-D1-002 — Etapa 55 / technical increment 03

**Date:** 2026-12-24 (Recife). **Status:** lifecycle clarification implemented and tested; CP23 semantic HOLD resolved on covered predicates. Overall technical validation remains partial, Execution Freeze not ready. Synthetic only. Owner approval recorded in P1_D1_002_DESIGN_FREEZE_CLARIFICATION_01.md (DF-01-CL01). No changes to P1-001.

## Implementation

Isolated module `engine/d1_structure.py`, ENGINE_ID `ASSET-P1-D1-002-STRUCTURE-DF01-LIFECYCLE-R01`. Derived from old pinned structural module (commit 920db7af28d2ec1d1d5791829a7980079525a221; Git blob 1778b5cdd6b3408cfd0228c71ce4b7346146b2d2; SHA-256 9cfa86679849e2bb830d5f2d9eaeb1b311ee939944a235a830993183e3040a46 verified against the exact GitHub bytes). New module SHA-256 27e5c0afe31d249afcfbacb906a458bd2e98d34fc61a46bafdd7a1e68995b8f6. Engine path must precede legacy imports; test harness rejects absent/mismatched identity. No old module or workflow overwritten. Special broken references are retained only in pending reclaim state until reclaim/island end; protected wick flag is persisted per activation; unbroken underlying generic reference retired without synthetic generic break on protected break; prior generic break state not rewritten. No modifications to regime logic except already existing break consequences.

## Reproduction (Python 3.12.16)

From branch checkout with old pinned commit fetched, as in increment 01:
```sh
P=03-componentes/24-asset/experimental/P1
L=$(mktemp -d)
git archive 920db7af28d2ec1d1d5791829a7980079525a221 "$P/code" | tar -x -C "$L"
# Old regression independently, using the pinned module:
python "$L/$P/code/implementation_regression.py"
python "$L/$P/code/causal_validation.py"
# New tests, explicitly load isolated engine before legacy dependencies:
export PYTHONPATH="$P/D1-002/engine:$L/$P/code:$P/D1-002"
python -m unittest discover -s "$P/D1-002" -v
python "$P/D1-002/structural_units.py" --spec "$P/P1_D1_002_SYNTHETIC_FIXTURE_SPEC.json" --output /tmp/d1-002-units.json
python "$P/D1-002/structural_integration.py" --spec "$P/P1_D1_002_SYNTHETIC_FIXTURE_SPEC.json" --output /tmp/d1-002-integration.json
python "$P/D1-002/compare_lifecycle.py" --spec "$P/P1_D1_002_SYNTHETIC_FIXTURE_SPEC.json" --legacy "$L/$P/code/d1_structure.py" --output /tmp/d1-002-comparison.json
sha256sum /tmp/d1-002-{units,integration,comparison}.json
```
Previous increment commands reproduce at previous immutable commit 004e100abd10c396d322b6c66a18edf675168f5d; for current branch use commands above.

## Evidence

- P1-001 legacy regressions reproduce hash d1c2cee71051e03247e4e5473685886f77588788e431b5f37f3c6a54dcf880ea and causal hash 877c157331dd09501c93291c5e427bf8ce4f3798db55a340adcc2ea30d609f6b.
- 14 unittest methods PASS (three additional methods): 72 range and 72 protected lifecycle case combinations (2 directions × 2 TF × 18 q/b/m each class), raw wick repeated, exact boundary, strict close break, exact return boundary, strict return, repeat crossing without duplicate, frozen buffer under ATR change, correct transition/no automatic restoration, underlying generic suppression for protected. Separate gap counterexample ensures no pending range reclaim transfer; 6 earlier protected examples now assert positive behavior; negative audit mutations still caught.
- 108 F1–F3 units PASS; output hash byte-identical to CP23 for the original fixtures, SHA-256 c62d3f6c5c3567f0f1ef25d78f6d4b1800bfe2c8b4949840c819d5591a4468c9.
- 1,728 technical integration runs, 6,912 sampled causal prefixes, 432 separate-island comparisons, zero issues on implemented predicates. Audit expanded from S6 to all 1,944 island runs: 17,736 expected and 17,736 actual per-reference event tokens; no missing, extra or wrong timestamp and lifecycle return/wick counts 216/72. Conditional on confirmed swings, observed regime changes and protected snapshots; not independent certification of each upstream state. Integrated S6 216/216 post-range returns match same frozen reference; protected reclaim exercised in extended unit cases (not necessarily present in the integrated fixture set). No data/market claims. Report SHA-256 1340c1f280e1824a1b8142e49b9d575b14f96b38dd5dcbab3d00660985010594.
- Independently compare exact original vs corrected results on the same 1,728 profiles/fixture runs: 0 changes outside events and derived hashes, 0 old event removals or semantic changes, 0 order changes after projection ignoring sequence event IDs. Exactly 288 additional events (216 RANGE/RECLAIM, 72 PROTECTED/BREACH). Old event IDs after insertion can renumber; reference identities remain preserved. Protected Reclaim covered separately in unit cases. Comparison SHA-256 3e90ecff5a319a3468134d21b08d333aa9730a547d8fc876ffb56b3f7fa426ed.
- All three report byte identities reproduced on second runs. No actual price acquired or analyzed, no DEV selection or lock; technical probes still use same fixed six detectors ×18 structural settings, not full post-DEV selection.

## Remaining

Earliest sufficient evidence delay and any outstanding synthetic acceptance predicates; phase-scored prefix/boundary metric adapter, support and robust recurrence, deterministic selection, review sampler, phase isolation and dataset integrity under separate authorization. Full Execution Freeze still pending. Future runner must verify isolated engine identity and code hash, not reuse historical D1-001 outputs/bands. The reference audit is conditional, and sample prefix checks are not exhaustive proof for every input.
