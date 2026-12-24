# ASSET-P1-D1-002 — Design Freeze clarification 01

**Identity:** ASSET-P1-D1-002-DF-01-CL01  
**Date:** 2026-12-24 (Recife)  
**Status:** APPROVED / experimental scope only; execution not authorized.

Owner responded "Aprovado" to CP23 request: uniformize Breach and Reclaim rules for SWING, RANGE and PROTECTED classes exclusively in ASSET-P1-D1-002. The CP23 technical record and observed counterexamples precede this approval. DF-01 original artifacts and hashes, P0, and unchanged historical ASSET-P1-D1-001 CLOSED/P1-REVISE remain preserved. No actual market output was accessed or used in this clarification.

## Binding interpretation for 002

1. For an already active structural reference, compare raw wick with its price and use strict closed-candle buffered PCSB. Equality at price +/− buffer is not a break. A raw wick crossing without confirmed close crossing produces BREACH at most once per active reference; Protected Swing BREACH by itself changes neither regime nor integrity.
2. Generic PCSB, continuation and primary counter-structural break are their classified single confirmed break event for the relevant reference, not duplicate generic PCSB plus specialized event. Range break keeps its existing transition semantics; a Protected Swing close break keeps COUNTER_STRUCTURAL_BREAK and its existing clear/transition semantics.
3. Every broken structural reference retains its own frozen ID, price, original buffer, direction and break time in a non-active pending-reclaim lifecycle within its own analysis island. Subsequent strictly buffered close crossing back to its prior side emits one RECLAIM, then closes that lifecycle. No same-candle reclaim, no reactivation, no repeated breach or break on that retired reference, no transfer across gaps/islands. Non-broken references retired or replaced do not earn a pending reclaim. Keep independent reference identities; suppress duplicate underlying generic event while protected. A previously completed generic break is not rewritten into a primary break.
4. No trend restoration, D3 Acceptance/Re-Acceptance or other regime action is inferred solely from RECLAIM. No changes to detector parameters, thresholds, synthetic fixture definitions, selection, calendars, reference-band criteria, human review limits or P1-001.

## Implementation and gate boundary

Adopt an isolated 002 version of the structural module, with explicit identity guard; verify the lifecycle against causal fixtures for both directions and all q/b/m settings, negative controls, gap resets and prior output differences. Only the intended new events may be added for the tested synthetic examples, with old event order and all other outputs preserved apart from derived event IDs/hashes. Record evidence; if other discrepancies appear, HOLD until disposition. New event counts/metrics must be recomputed prospectively from the corrected 002 engine; no retrospective reinterpretation of P1-001. Unit and synthetic evidence is not proof of market effectiveness. This is not Execution Freeze or permission for acquisition/DEV/VAL/HOLDOUT execution.
