# Asset PRO — D1 expanded DEV — isolated offline candidate (CP165)

Status: partial technical rehearsal, SYNTHETIC_ONLY, not an Execution Freeze.
Owner approved CP164 universe/calendar and R1 design plus isolated adaptation.
No formal data, acquisition, storage, authority, authorization or RESULT operation.

## Scope

12 assets × C1/C2 × 1d/4h; 24 potential cells/TF; 48 total.
C1 [2021-07-01, 2021-11-01), C2 [2021-11-01, 2022-03-01); UTC, 90-day prefix.
The historical formal D1-002, its frozen grid and results remain unchanged.

- expanded_scope: distinct identity, matrix, manifest, cell-bound synthetic digest.
- expanded_source: injected ZIP/checksum bytes only, inherited native QA and
  gap-aware derivation; reconcile 132 HEAD pairs (not integrity evidence).
- expanded_selection/reference: isolated scope adaptation; original thresholds,
  grid, graph, robust reference and 8-cell/3-asset minimum retained.
- expanded_pipeline: synthetic detector and structure evidence, references,
  composition. No formal selection, lock or VAL/HOLDOUT entry.
- expanded_review: R1 stratified sample manifest and answer template; up to two
  distinct assets per stratum per TF, no filling from another stratum.
- M3: no detector code change; directed synthetic ambiguity and release tests.

## Reproduction

Use Python 3.12, already materialized verified source (no automated fetch).
The pinned_sources.json lists 63 Python dependencies and the fixture
specification bound to CP129 runner 48f0da14fd9f84856b07ab60f94bd3800158c407.
Use its source_layout pins for remapped legacy/ and feed/ sources; copy the
remaining paths verbatim from the pinned runner. Do not materialize private data.
The metadata directory contains exact public-in-repository JSON bytes:

- original.json: 03-componentes/24-asset/experimental/P1/P1_D1_002_SOURCE_ELIGIBILITY.json (pinned source);
- cp142.json: 04-conhecimento/44-licoes-aprendidas/ASSET_PRO_CP141_ELIGIBILITY_METADATA.json (CP142);
- cp164.json: 04-conhecimento/44-licoes-aprendidas/ASSET_PRO_CP164_ELIGIBILITY_METADATA.json (CP164).

All metadata hashes verified in the source contract. Run:
```sh
python verify_and_test.py --runner /path/to/pinned-source --metadata /path/to/metadata
```

CP165 local result: 64/64 source hashes; 31/31 unittest cases passed.
M3: 65 consecutive ambiguous bootstrap candles (indices 14–78);
first confirmation at index 79, both estimators/directions/TFs;
prefix invariance, alternation and gap reset tested.
Real algorithm replay on artificial M2 candles executed over 24 cells per TF;
one detector per TF, 18 structural configurations, 33 edges each, every cell.
Synthetic structural selection INCONCLUSIVE in both TFs: not a market result.
Synthetic shapes repeat across assets; no inference of effective sample size.

## Remaining before requesting a real-data authorization

Finish isolated preparation/receipt and exposure/QA contracts, admissibility
and coverage for actual cell manifests; liquidity and dependence diagnostics
without revised weights or criteria; review renderer/parser and traceability;
formal authority/storage/runner interface isolation and negative tests.
Confirm exposure limitations and viability, and obtain specific approval of
any formal execution design. No acquisition or formal execution authorized.
Do not reuse old RESULT namespace, access VAL/HOLDOUT or infer validation from
synthetic fixtures. No new workflows or remote storage provisioned.
