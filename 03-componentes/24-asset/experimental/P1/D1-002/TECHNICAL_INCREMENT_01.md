# ASSET-P1-D1-002 — Etapa 55 / technical increment 01

**Status:** PARTIAL TECHNICAL VALIDATION / EXECUTION FREEZE NOT READY. Synthetic only. No phase acquisition, execution or selection. Design Freeze ASSET-P1-D1-002-DF-01 remains unchanged.

## Reproduction

From a checkout of this isolated branch, with the legacy commit available (fetch the original correction branch if necessary):

```sh
P=03-componentes/24-asset/experimental/P1
L=$(mktemp -d)
git archive 920db7af28d2ec1d1d5791829a7980079525a221 "$P/code" | tar -x -C "$L"
export PYTHONPATH="$L/$P/code:$P/D1-002"
python "$L/$P/code/implementation_regression.py"
python "$L/$P/code/causal_validation.py"
python -m unittest discover -s "$P/D1-002" -v
python "$P/D1-002/synthetic_gate.py" --spec "$P/P1_D1_002_SYNTHETIC_FIXTURE_SPEC.json" --output /tmp/d1-002-detector.json
python "$P/D1-002/integrated_probe.py" --spec "$P/P1_D1_002_SYNTHETIC_FIXTURE_SPEC.json" --output /tmp/d1-002-integrated.json
sha256sum /tmp/d1-002-{detector,integrated}.json
```

Python 3.12.16. All ten legacy files verified identical by Git blob SHA to pinned commit 920db7af28d2ec1d1d5791829a7980079525a221. No copy or modification to frozen legacy code. No workflow added or triggered deliberately. The branch contains no data acquisition or formal phase runner.

## Evidence (2026-12-23)

- Historical implementation regression PASS, deterministic hash d1c2cee71051e03247e4e5473685886f77588788e431b5f37f3c6a54dcf880ea; causal regression PASS, hash 877c157331dd09501c93291c5e427bf8ce4f3798db55a340adcc2ea30d609f6b. Both reproduce CP15 evidence.
- 6 new unittest cases PASS: static geometry/counts, detector registry, deadline and one-to-one matching, full/LOO fences, exact resolution boundary and insufficient support.
- All 114 detector configurations, 16 applicable geometries per detector/timeframe = 1,824 evaluations. 112 PASS under implemented clear anchor/deadline/forbidden-extremum gate, 2 FAIL (4h M2 p=.09 matched 66/132, 1d M2 p=.18 matched 8/132; 132 clear anchor opportunities per configuration). M1 12/12, M2 4/6, M3 96/96. Neither density nor market adequacy inferred. No detector selected or locked. S6/S7 detector diagnostic only, S8 island bounds only. Report SHA256 6d4c2e53e9f05190bbf282f81898ca691cb3cf77b2f6da5453a8c8f70dd843ce, byte-identical repeat.
- Limited integrated probe: first registry detector per method/timeframe (6, selected by registry ordering, not performance), q=.25,b=0,m=2, 16 fixtures each =96 runs. No reported probe issue on implemented deadline, trend direct flip, promotion-existence and reset assertions; not a complete integrated gate. Report SHA256 982e0ee556077242d41492365237ae3db909b2e5b52f399ed0b3ddb0c66201c6, byte-identical repeat. This sampled configuration is an implementation choice, NOT a candidate preference or structural grid expansion.
- Reference primitives implement full and fold minimum support, outer envelope, strict > resolution comparison and NA/INCONCLUSIVE. They do not calculate real phase metrics, recurrence, support adapter or selection.

## Remaining before Execution Freeze

1. Complete fixture acceptance oracle: timing/first sufficient evidence, integrated S4 internal correction constraints, full S5 reversal and S6 reference lifecycle opportunity audit, unit F1–F3 causal prefix or unit harness (all b/q/m), full S8 state reset, and independent negative tests of gates. The existing engine classifies a PCSB action as CONTINUATION_BREAK / COUNTER_STRUCTURAL_BREAK when applicable: verify against frozen method semantics; F1/F3 wording is not evidence that duplicate event rows are expected. If a material ambiguity persists, seek explicit prospective design resolution rather than change code to achieve PASS. No automatic approval.
2. Implement scored-window slicing/boundary accounting with causal initial state, eligible-support metric adapter, recurrence, DEV adjacency/selection and phase locks. Confirm interpretation of ProtectedTurnover minimum denominator (trend bars versus completed opportunities) before formal execution if ambiguous; don't silently pick a threshold. Complete independent tests and review sampling/blinding, staged manifests and gates.
3. Data Feed actual content/checksum preparation separately under authorization; no real input access in this increment. Execution Freeze only after required technical evidence and dataset identities, and formal DEV only after separate authorization.

No P1-001 lock, code, record, methodology or result changed. No actual market data used.
