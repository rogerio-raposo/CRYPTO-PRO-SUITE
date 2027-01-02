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

## CP166 integration increment

New `expanded_preparation.py`: exact 132-archive fixture matrix, all 24 native
asset/block cells, reconciliation of shared prefix rows and archive provenance,
recomputed derived audit and analytical digests, coverage diagnostics bound to
an in-memory rehearsal receipt. An externally supplied expected digest is
required; gaps block admission, never implicitly adjudicated. No signed real
authority or connected persistence. The full positive fixture generated
95,904 distinct native hours; 48 analytical cells; 2,916 scored 1d and 17,496
scored 4h bars. A single pinned M2 detector per TF was actually replayed
from the admitted fixture to reconcile measured scored exposure.

New `expanded_diagnostics.py`: separate temporal coverage, absent hours, zero
base/quote volume and trades, Type-7 quartiles for hourly and complete daily
volume/trades, longest missing/zero runs, actual prefix/scored bars per island.
Pearson and tied-rank Spearman are descriptive pairwise daily log-return
correlations, one matrix per block, aligned consecutive complete closes, no
prefix returns or bridging, explicit missing/zero-variance statuses. Support
summaries by block, stratum, heuristic economic grouping and leave-one-out
are descriptive only, not candidate filters, weights or new minimums. Liquidity
and dependence statistics computed with artificial data have no market meaning.

New `expanded_review_bundle.py`: real frozen diagnostic/replay code on synthetic
fixtures, R1 sample and alias-only panel renderer, PDF bytes, semicolon answers
with strict case completeness and bundle binding. No actual human answers or
formal review. The old renderer is reused; alias-only panel display, source
and all run hashes bound in outer private rehearsal manifest; no profile fills
when no case qualifies. Test fixture selected at most one original asset per TF.

Full regression: 44/44 cases passed (27.431 s), 64/64 pinned sources. The
three diagnostic tests were also rerun after adding descriptive asset/block
withdrawal summaries and passed. The 13 new cases cover positive admission,
gap and missing archive rejection, content/provenance/receipt tamper,
correlation NA, no-bridge, liquidity, support, reviewed PDF and strict CSV.

### Next: minimal formal adaptation, not a new architecture

Reuse the CP129 preparation/receipt, runtime identity, Control/Output ports,
terminal signing and review contracts; do not copy their old scope constants
or reuse D1-002 RESULT/authorization. Bind new experiment, exact scope plan,
code and manifest pin to a separate authorization, receipt, run identity and
storage namespace; preserve default-denial and no access to VAL/HOLDOUT.
The CP166 receipt is explicitly *not* a signature or an operational grant;
it has no live storage connector. Before real execution, adapt native
adjudication, all-six-group formal selection and metric/recurrence diagnostics
to the admitted real scope, wire the existing governance adapters and run
offline end-to-end negative/positive checks. Confirm private namespace and
capacity with an appropriately scoped approval; do not create services or
new authority without need. A material exposure finding requires explicit
viability reconsideration, not selective substitution. Stop if disproportionate.

Pre-acquisition exposure audit limited to metadata: previous CP142/164
calendar and commit-message checks reused. Recursive tree path inventory at
CP165 CPS main (516 entries) and pinned Data Feed main (59) found no explicit
expanded candidate month or new asset ticker in path names. This is not a
content/history audit, and does not prove independent or unexposed history;
unrecorded analysis and human familiarity remain unknown. No reserved
analytic results or private data opened.

## CP167 analytical executor rehearsal

`expanded_executor.py` adapts the CP129 six-group orchestration and complete
retained-detector structural grid to 48 validated synthetic cells. Preserves
all-detectors-first ordering, scored exposure, per-island accounting, hard
blockers and candidate caps. Retained structural profiles carry per-cell
metrics, 12-fold references, descriptive support and in-sample recurrence
summaries; structural edges preserve applicability and coverage. The
in-sample summary is explicitly not CL02's validation gate.

`expanded_offline_flow.py` uses pinned CP129 FixtureLedger and signature
verification with local ephemeral Ed25519 keys, exact mock one-shot grant
and adjudication, separate namespace, bounded private SQLite evidence package,
independent readback and signed mock terminal. The mock owner record binds
scope/receipt/adjudication/cap/expiry; denied before the loader on bad scope,
signature, expiry or other grant change. No real authority or signed real
approval. A duplicate is denied before loading. Old RESULT is not reused.

The full sparse synthetic path measured all 114 detectors across six
method/timeframe groups (48 cells). Selection remains INCONCLUSIVE, without
candidate lock. A separate retained M2/1d structural rehearsal measured the
18 configurations and 33 edges across 24 cells with reference/diagnostic
evidence; this is a directed technical exercise, not a selected profile.
Actual hosted/SQL/S3 binding, real authenticated metadata and final freeze
remain unverified; see FORMAL_READINESS_CP167.md for explicit remaining work
and authorization sequencing. No workflows, permissions or resources changed.

CP167 final regression: 49/49 unittest cases (50.671 s); 64/64 pinned
source checks. Five new directed cases, including the sparse full flow,
signed adjudication negative cases and retained structural evidence.
The test code-pin is an artificial pin; real runtime identity has not
been measured for a hosted runner.

## CP168 connected readiness and acquisition recipe

See CONNECTED_READINESS_CP168.md. Read-only provider and SQL catalog
verification confirmed Free, private bucket, empty candidate prefix and
material old schema scope restrictions (124/81 and D1-002 identity).
New supplied-byte preparation recipe and fixed-origin transport candidate,
CP60-derived separate SQL drafts, exact 132 pair plan and 122 prepared
object roster. Seven directed tests PASS. No real acquisition, actual
transport, migration, credentials, workflow, or connected output. Capacity
appears sufficient but actual expanded authority/namespace binding is not
established. Existing D1-002 state preserved.
