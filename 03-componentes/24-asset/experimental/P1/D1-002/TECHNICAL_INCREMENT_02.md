# ASSET-P1-D1-002 — Etapa 55 / technical increment 02

**Date:** 2026-12-24 (Recife). **Status:** PARTIAL VALIDATION; SEMANTIC HOLD for full event lifecycle; no Execution Freeze. Synthetic only; no formal phase or profile selection. DF-01 unchanged. No modification of legacy engine 920db7af28d2ec1d1d5791829a7980079525a221.

## Reproduction

Use the legacy checkout described in TECHNICAL_INCREMENT_01.md, then (Python 3.12.16):

```sh
P=03-componentes/24-asset/experimental/P1
export PYTHONPATH="$L/$P/code:$P/D1-002"
python -m unittest discover -s "$P/D1-002" -v
python "$P/D1-002/structural_units.py" --spec "$P/P1_D1_002_SYNTHETIC_FIXTURE_SPEC.json" --output /tmp/d1-002-units.json
python "$P/D1-002/structural_integration.py" --spec "$P/P1_D1_002_SYNTHETIC_FIXTURE_SPEC.json" --output /tmp/d1-002-integration.json
sha256sum /tmp/d1-002-{units,integration}.json
```

Fix initial test path resolution for actual repository checkout while preserving local scratch path fallback. No design, fixture, legacy file, data or workflow changes.

## Evidence

- 11 unittest cases PASS (6 previous + 5 new). Negative controls detect removed, duplicated and wrong-timestamp event. Exact buffered boundary is not break or reclaim; genuine strict close crosses correctly.
- F1/F2/F3: 108 = 3 fixtures × 2 timeframes × 18 q/b/m configurations, all PASS; causal prefix with injected confirmed swings and ATR=1 only in unit harness. Valid pre-event trend/range-independent initial state, no direct state injection. Exact per-reference events, timestamped promotion and clear, TRANSITION, no direct flip, full prefix replay for fixture tail. A directional PCSB is classified as CONTINUATION_BREAK, not simultaneously duplicated as generic PCSB. The second F1/F3 candle also triggers reclaim of the *continuation* reference by the inherited generic rule; this is explicitly checked separately from the protected reference. No D3 classification. Byte-identical repeat SHA-256 `c62d3f6c5c3567f0f1ef25d78f6d4b1800bfe2c8b4949840c819d5591a4468c9`.
- Integration: 1,728 = fixed six detectors (first in each family/timeframe registry as in increment 01) × 18 q/b/m settings × 16 fixture geometries each. No issues on implemented predicates (clear anchor/deadline gate, directional regime deadlines, S4 promotion and no counter-break, S5 transition and opposite deadline, S7 no directional regime, direct flips, timestamps and cross-island bounds). Four causal prefix checkpoints per run (6,912) and 432 S8 isolated island equality comparisons. Byte-identical repeat SHA-256 `0d33b2b142cd29909c261b8419bd958b71b23bfecb05fbe576ae978b3b211322`. These are technical probes, not the full post-DEV grid or an exhaustive proof of all prefixes/semantics.
- S6: 216 runs, 1,800 exact expected vs observed events in conditional independent reference audit for defined active-reference rules. No missing/extra in that *limited* audit. It conditions on confirmed swings, regime changes and PS logs; does not independently certify regime or PS state. Post-exit reference retention and protected wick-only eligibility are *not* accepted by absence; diagnostics separate from counted expectations. All 216 runs had a post-range-exit price return absent a same-reference RECLAIM. Thus full S6 gate remains INCONCLUSIVE/HOLD, not PASS. Earliest-sufficient-evidence delay and full phase metric adapters remain pending.

## Material finding: lifecycle gaps / interpretation required

Inherited method specification §9 defines Reclaim after PCSB through same frozen reference/buffer and Breach on raw cross without confirmed close. §10 manages primary Protected Swing separately; §12.6 explicitly allows broken generic references pending Reclaim. It does not explicitly specify equivalent history retention for range or PS or whether a wick-only PS crossing emits BREACH. The old engine removes range references upon leaving RANGE; creates a transient PROTECTED reference for counter break; suppresses generic reference while protected, and checks only protected close break. Hence these are reproducible scope gaps, not acceptable merely because old code behaves so. Do not change historical P1-001.

Concrete S6-A, 4h, M1 w=2, q=.25/b=0/m=2: ref RANGE-HIGH-98 price 110.15, buffer 0, PCSB at index 131 close 111.00; regime TRANSITION. Index 136 close 110.00 crosses back, no RECLAIM for RANGE-HIGH-98. 216/216 S6 cases had such returns (not independent market observations). Exact audit reports them as POST_RANGE_EXIT_RETURN.

Additional unit characterization, F1/F3 causal prefixes with b=0,.25,.50 (six cases). F1 protected low=105: wick 104.8 with close 106, no BREACH on this protected ref; then close 104.2 => COUNTER_STRUCTURAL_BREAK / TRANSITION; then close 106 => strict return across frozen buffer, no RECLAIM on this protected ref. Symmetric F3 high=95: wick 95.2, close 94; then close 95.8 => break; return close 94. These tests characterize observed omissions, not approvals. No reliance on actual market prices.

## Prospective recommendation — pending owner approval

Apply the same raw wick/strict close/strict return semantics to active structural reference classes SWING, RANGE, PROTECTED. For a broken Range boundary or Primary Protected Swing, reserve immutable reference ID, price, buffer and break side in non-active pending-reclaim history within the current island until first valid return or island end. Never reactivate as break-eligible, duplicate the break, or infer trend restoration or D3 acceptance solely from reclaim. Wick-only crossing of active Protected Swing produces at most one BREACH for that reference and does not break integrity or trigger transition. A primary break is classified COUNTER_STRUCTURAL_BREAK (not also generic PCSB for the same reference); avoid duplicate generic/primary event for the same promoted underlying swing while protected. Preserve pre-existing independent reference identity rules. Resolve prospectively by explicit design clarification/addendum before changing the engine for 002; add independent tests and rerun. No edits to the original engine or criteria in this increment.

## Remaining

Owner decision on the lifecycle interpretation; then isolated code adaptation and rerun; complete remaining synthetic predicates (including earliest sufficient evidence), scored-window/support/recurrence adapters and selection, human review protocol, phase isolation, data content integrity under separate authorization. Execution Freeze not ready; no DEV/VAL/HOLDOUT data accessed or run.
