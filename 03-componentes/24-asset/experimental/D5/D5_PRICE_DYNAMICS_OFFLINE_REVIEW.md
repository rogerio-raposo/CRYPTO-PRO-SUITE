# D5 independent price-dynamics primitives — isolated offline review
**Status:** WORKING / NON-NORMATIVE / SYNTHETIC TECHNICAL PASS / NOT FORMAL P4.
Date: 2027-01-01 (Recife). Increment 104 / CP147. Owner instructed continuation of CP146 implementation and isolated synthetic cases. Base e0bea17a6e1373777acc3ed5003c3f3c80a721d1.

## Scope and implementation
Pure finalized-observation consumer `code/price_dynamics.py` and standard-library `code/test_price_dynamics.py`. No real candles, corpus, network calls during tests, GitHub Actions dispatch, DB, new credentials or environment, no D1/D3 modifications, no formal pilot or classifications. Original P0 replay and canonical serialization/hash helpers imported unchanged. D3 local identity/state conventions used conceptually, not runtime dependency; signed exact arithmetic separately implemented for D5 because D3 volume is nonnegative. D5 state/history immutable, bounded N+W+1 records with explicit identity, chronology, raw OHLC and provenance. Output includes current/anchor evidence, predecessor evidence for TR and constituent movement/baseline evidence and flags. Snapshot binds P0 dataset/position/clock and module state in a canonical hash; restore requires trusted expected hash and offset, expected lane/profile and P0's original restore. No new global gate, persistence or security-signing mechanism.

Engineering scope: one chronological lane at a time (parallel timeframes use separate lanes); fixture timeframes fixed UTC 1h/4h/1d; caller supplies canonical identity, explicit flags and P0 admissibility; local final OHLC invariant validation is defensive and does not replace upstream price-source eligibility or anomaly adjudication. Caller must supply trusted checkpoint hash/offset; integration of the adapter with real dataset and external custody remains unvalidated. Baseline is pre-movement anchor MTR (TR first candle absent), raw exact displacement, signed relative return, mean rate per candle, absolute normalized impulse, exact close path/efficiency. Zero baseline retains valid B=0 but impulse null; zero path retains P=0 but efficiency null. Component-level reason codes only, no global sufficiency; N=3/6 W=3/4 are synthetic fixtures, not parameters endorsed for production.

## Execution evidence
Local Python 3.12.16, original P0 path; run from repository root:
```sh
cd 03-componentes/24-asset/experimental/D5/code
python -I -B -c 'import sys,runpy; sys.path.insert(0,".");sys.path.insert(0,"../../P0/code");runpy.run_path("test_price_dynamics.py",run_name="__main__")'
```
First run 20/20 PASS; final run 20/20 PASS after strengthening input decimal grammar, predecessor provenance and checkpoint position mismatch assertions, without changing expected methodology or cases. Final console: Ran 20 tests in 0.023s; OK. All 20 case IDs CP146 §5:

| Case | Evidence | Result |
|---|---|---|
| T01 | full movement warm-up, first TR null | PASS |
| T02 | movement available independently of baseline, ZERO_PATH | PASS |
| T03–T04 | up/down sign, magnitude 6, MTR 2, I 3, E 1 | PASS x2 |
| T05 | same endpoints, path 10, E 0.6 | PASS |
| T06–T07 | oscillatory net zero vs stationary close path | PASS x2 |
| T08 | zero baseline, positive/flat movement variants | PASS |
| T09 | extreme TR retained, median 2 vs mean 8, flag propagated | PASS |
| T10 | movement shock separate from anchor baseline, I 30 | PASS |
| T11 | scale invariance across independent synthetic identities | PASS |
| T12 | N=6 vs N=3 rate differs, displacement same | PASS |
| T13 | even W=4 exact median 5, Decimal context independent | PASS |
| T14 | TR gap-in-price across adjacent bars 7; new island TR null | PASS |
| T15 | missing interval, explicit gap, island, source, segment, unit and TF reset/rewarm | PASS |
| T16 | incomplete/future cannot mutate; final normal result | PASS |
| T17 | timestamps/order/identity/OHLC/provenance/P0 blocker fail closed, no mutation | PASS |
| T18 | trusted price-only admission with missing volume; flags preserved; blocker priority | PASS |
| T19 | original P0 continuous, repeated, restart canonical byte/hash equal; future prefix immutable, wrong dataset/profile/identity/offset/hash/clock fails | PASS |
| T20 | tiny signed nonzero values keep direction, exact half-even ties, no negative zero | PASS |

Final SHA-256 UTF-8 bytes tested:
- price_dynamics.py: 137f879185b7b7b9a4a69bd3bdfaa14954339483f16578a22c9309b33a410614
- test_price_dynamics.py: b758d77d62120fb3e1930711052ac9b80232bdf17c668d00c4c462f420c27e7f
- P0 replay.py (unmodified): 6295f283bfadff81b76d59ab29989c97f46be4b142fa97df9079d78c47fd0c2c
- D3 temporal_participation.py (unmodified): 508f510a635b9580496539996ecf7a4d2c302f9ebd151393e20f951ce2b5cd04 (hash only, D3 tests not rerun).

## Decision boundary / next increment
Isolated adequacy against CP146 synthetic cases, not empirical validation, no proof of calibrated W/N, stability across regimes, volatility estimator preference in real markets, comparability beyond scale invariant fictional examples, persistence/evolution classifications, value incremental or valid structural legs. No formal P4 or D1 reactivation/lock/VAL/HOLDOUT. Review and close this technical-synthetic increment with owner approval. Proposed next independent/conditional package under CP143: document D2 SRZ and Technical Room *contract with illustrative externally supplied references*, not D1 swing-derived selection, not zone width calibration, real data or formal P2. Separate approval of preparation only; D2 structural priority and pilot sequence remain unchanged.
