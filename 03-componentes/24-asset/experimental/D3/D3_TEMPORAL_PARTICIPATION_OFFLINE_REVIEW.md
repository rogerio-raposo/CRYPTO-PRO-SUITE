# D3 Temporal Participation — isolated offline implementation review
**Status:** WORKING / NON-NORMATIVE / SYNTHETIC TECHNICAL PASS / NOT FORMAL P3.
Date: 2027-01-01 (Recife). Increment 102 / CP145. Owner approved CP144 candidate specification and isolated test execution. Base: 38bb0085ea27071b36cc8d7b74ac06ed5c602e2a.

## Scope and execution
Implemented a pure finalized-observation consumer in `code/temporal_participation.py`; tested with standard-library unittest in `code/test_temporal_participation.py`. No external dependencies, acquisition, database, network calls within test, actual candles, D1 corpus, CI dispatch, new environment or formal gates. Reused unmodified P0 `../P0/code/replay.py` (CausalReplay, canonical_json_bytes, sha256_bytes) in test T16; kept P0's prior PASS, did not rerun its formal gate.

Candidate only: explicit profile and single chronological identity lane, exact arithmetic via Fraction of Decimal, median of W prior contiguous values, half-even ratio string at 12 places, exact comparison and raw numerator/baseline, local resets, strict timestamp and quality checks, immutable state and explicit snapshot/restore. Identity and selected-volume reliability, flags and P0-admissibility are supplied by a trusted caller; actual Data Feed adapter, OHLC validation and audit-envelope verification remain P0/upstream integration responsibilities. No parallel cross-timeframe pooling: callers use separate lanes. Supported fixture timeframe durations 1h/4h/1d fixed UTC; W=5/4 synthetic only. Zero vs unavailable remain distinct.

Local command (from repository root; Python 3.12.16):
```sh
cd 03-componentes/24-asset/experimental/D3/code
python -I -B -c 'import sys,runpy; sys.path.insert(0,".");runpy.run_path("test_temporal_participation.py",run_name="__main__")'
```

Final result: Ran 20 tests, OK. All 20 case IDs match CP144 §6:
| Case | Evidence | Result |
|---|---|---|
| T01 | warm-up and next expected ratio | PASS |
| T02–T05 | equal, above, below, genuine zero with flag | PASS x4 |
| T06 | prior legitimate outlier; mean diagnostic 280 vs median 100 | PASS |
| T07 | current outlier excluded from own reference | PASS |
| T08 | zero baseline abstains, both positive and zero current append | PASS |
| T09 | even median incl exact subunit volumes under low decimal context | PASS |
| T10 | scale invariance in separate fixtures | PASS |
| T11 | missing selected volume, other field present, complete rewarm | PASS |
| T12 | invalid/malformed/nonfinite/negative/float/bool and unreliable, valid flagged extreme | PASS |
| T13 | gap, island, explicit gap, combined invalid/gap, full rewarm | PASS |
| T14 | field/unit, venue/source/TF/segment/version boundary, independent lanes and no fallback | PASS |
| T15 | incomplete and not-yet-visible closed record leave unchanged state | PASS |
| T16 | actual P0 replay independent/restart canonical equality; future prefix and mismatch rejection | PASS |
| T17 | order, overlap, alignment, ambiguous identity, absent provenance, P0 blocker; unchanged state | PASS |
| T18 | moving adaptation 3,3,3,1 | PASS |
| T19 | OHLC direction varied in otherwise equivalent admissible fixture | PASS |
| T20 | 1/3, tiny positive ratio rounded to zero, half-even ties | PASS |

Initial run 18 PASS + 2 test-helper argument collision errors (T11/T14, the alternate field name "volume" clashed with the selected-value parameter); fixed by naming the parameter selected_value, preserving the tested no-fallback scenario and expectations. Final rerun 20/20 PASS including additional provenance and snapshot assertions. No production fault or methodology change inferred from helper error.

SHA-256 (UTF-8 bytes tested):
- temporal_participation.py: 508f510a635b9580496539996ecf7a4d2c302f9ebd151393e20f951ce2b5cd04
- test_temporal_participation.py: b1e1d88442562d861171e06c93bbad7a0c92b287b24a3fec5e4f6bd201e4ef3d
- P0 replay.py (unmodified): 6295f283bfadff81b76d59ab29989c97f46be4b142fa97df9079d78c47fd0c2c

## Decision boundary
Isolated technical adequacy against specified synthetic fixtures only; no empirical field reliability, W/horizon, seasonality, classification, incremental predictive value, D3 episode/event participation, acceptance or integrated score evidenced. No promotion, P3 start, gate change, D1 retuning/lock or formal DEV/VAL/HOLDOUT. Next: review this increment and evaluate the next independent preparation under CP143, proposed D5 movement/volatility/efficiency primitives (documentary first), not comparison by D1 legs. D3 empirical/test-data work remains deferred pending formal sequence and specific authorization.
