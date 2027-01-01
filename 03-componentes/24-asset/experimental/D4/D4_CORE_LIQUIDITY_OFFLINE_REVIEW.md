# Asset PRO — D4-Core conditional structural proxy: offline review
**Status:** WORKING / NON-NORMATIVE / TECHNICAL-SYNTHETIC PASS / CLOSURE APPROVED (CP152).
**Date:** 2027-01-01 (Recife) | Increment 108 | CP151.
**Authority:** owner authorized continuation following CP150: isolated implementation and 20 artificial cases only.

## Scope and reproducibility
Pure candidate geometry unit, single artificial lane, SLPZ references explicitly supplied by fixtures. Python 3.12.16, standard library, original P0 replay/canonical JSON/SHA-256/restore unchanged. No CEX, network, real dataset, database, connected workflow, credentials, D1/D2/D3/D5 executions or modifications. Three local executions (initial, late metadata enrichment, final visible revision/envelope checks): final T01–T20 20/20 PASS, exit 0. No formal P5 or empirical claim.

From this directory's code subdirectory:
```sh
python -I -B -c 'import sys,runpy;sys.path.insert(0,".");sys.path.insert(0,"../../P0/code");runpy.run_path("test_liquidity_core.py",run_name="__main__")'
```

| Artifact | SHA-256 |
|---|---|
| [liquidity_core.py](code/liquidity_core.py) | 5fcc133bf10f62a56ed1b2ccba6dfd12cbf36410e78842c7d95974ce7f0ffd6f |
| [test_liquidity_core.py](code/test_liquidity_core.py) | 87d636f145bb930433a0b71276c5115b29ec135a9fabf61847713ac7ced632b0 |
| [P0 original](../P0/code/replay.py) | 6295f283bfadff81b76d59ab29989c97f46be4b142fa97df9079d78c47fd0c2c |

## Results
| Case | Verification | Result |
|---|---|---|
| T01 | upper penetration, returned close, Derived vs Proxy | PASS |
| T02 | mirrored lower geometry | PASS |
| T03 | no breach vs exact contact | PASS |
| T04 | lower exact contact and tiny nonbreach | PASS |
| T05 | beyond close, no sweep | PASS |
| T06 | outer/proximal/past-proximal return labels | PASS |
| T07 | lower mirrored return and beyond | PASS |
| T08 | start beyond, contiguous jump preserved | PASS |
| T09 | prior beyond and combined reasons | PASS |
| T10 | no predecessor: abstain sweep, body available | PASS |
| T11 | two-sided geometry; intrabar order unknown | PASS |
| T12 | overlapping leaves/evidence preserved; canonical order | PASS |
| T13 | exact open availability, late reference metadata only, no future leak | PASS |
| T14 | expiry, changed/withdrawn vs unchanged visible revision | PASS |
| T15 | no map, empty, partial/unknown distinct | PASS |
| T16 | malformed/duplicate/incompatible references and revision mutation reject | PASS |
| T17 | gap, source/island, new revision, P0 failure/incomplete and volume flag | PASS |
| T18 | body/range, close displacement, jump, zero range | PASS |
| T19 | actual P0 replay restart, canonical equivalence, wrong hash/offset/map/profile/identity/dataset | PASS |
| T20 | price scale, tiny positive exact penetration, contact distinction | PASS |

## Design restrictions
Fixture adapter assumes a single explicitly scoped lane and authoritative supplied complete map revisions, not a production map store or cross-timeframe resolver. Late metadata visible at bar close is reported separately (never admitted as from open); affected previous leaves are withdrawn conservatively when a visible same-map authoritative replacement removes/changes them or coverage/status changes. Same leaf under an otherwise unchanged new map binding does not itself withdraw. The consumer trusts supplied withdrawal metadata and P0 admission; it does not discover actual withdrawal or authenticate evidence. Same ID/revision content conflicts and regression rejected relative to last map; state is not a historical registry of all prior maps. Gap blocks the last map binding pending the explicit compatible new reference; no data repair. Missing malformed shapes may raise ordinary schema exceptions rather than a standardized production response; no state mutation. All geometric labels are candidate observations only; no intrabar order, directional conclusion, D3 acceptance, observed liquidity, modeled liquidation, D5 strength, FVG, Order Blocks, trade, or sufficiency decision. No actual D1/D2 zone generation, tolerance or empirical validity. Current exact arithmetic and conditional single-candle rule remain subject to integrated evaluation.

## Proposed disposition
Close this isolated technical-synthetic stage only after owner review; no formal P5, no data acquisition/thresholds or Advanced. Under CP143 recommend next focused documentary package: cross-cutting output O1–O6 / Data Sufficiency / Asset→CSE interface, limited to existing contracts, provenance/availability and respective validation and market-state statuses with artificial examples, no recalculation, new gate, CSE runtime, normative changes or global sufficiency conclusion. Preserve the sequence of formal pilots and D1 deferred.

## Subsequent disposition — CP152
Owner approved the isolated technical-synthetic closure of CP151 (20/20 PASS), not formal P5 or empirical homologation. Original proposed disposition retained for traceability. No retest, runtime or rule modification. See [CP152](../../../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2027-01-01_CP152.md).
