# ASSET-P1-D1-002 — Technical increment 42 (CP84)
Date: 2026-12-30 (Recife). Stage 55. Scope: isolated source diagnostic only, owner approved after CP83. No production or formal preparation, claim, dataset publication, policy change, VAL/HOLDOUT access, new service or credentials.

## Procedure
All 14 CP83 refs identical before execution. Dedicated branch experiment/asset-p1-d1-002-cp84-timestamp-diagnostic, commit 6954d7e8fbc04c26cfbaf080f4d2851f8c267a45, based on exact CP83 runner; workflow replaced only on that isolated branch, three diagnostic files added. Exact inventory and readback verified. Diagnostic acquires only the checksum and ZIP for frozen DEV pair 5 (BTCUSDT spot 1h 2021-02), no operational credentials, contents read-only, no SQL/S3 or publication. Local and hosted 7 synthetic tests PASS. Authenticated GitHub Actions account budget USD0/0, paid usage blocked before dispatch. One run https://github.com/rogerio-raposo/CRYPTO-PRO-SUITE/actions/runs/52682993849, job 163041362276 SUCCESS. Result is diagnostic PASS, not preparation PASS.

## Observed evidence
```json
{
  "asset": "BTCUSDT",
  "checksum_bytes": 88,
  "checksum_sha256": "693c580d904b704c293e257c5c82ee49264b70a07a40f5173167b0d5f04d0388",
  "close_delta_counts": {
    "2454773": 1,
    "3599999": 670
  },
  "close_digits": {
    "13": 671
  },
  "distinct_close_deltas": 2,
  "expected_hourly_slots": 672,
  "expected_ms_close_delta": 3599999,
  "failures_by_type": {
    "CLOSE_OFFSET": 1,
    "EARLY_CLOSE": 1
  },
  "independent_verifier": {
    "reason": "source ordering/unit/bounds",
    "result": "DENIED"
  },
  "missing_aligned_open_slots": 1,
  "month": "2021-02",
  "open_digits": {
    "13": 671
  },
  "producer": {
    "reason": "timestamp month/unit/boundary mismatch",
    "result": "DENIED"
  },
  "rows": 671,
  "sample_failures": [
    {
      "flags": [
        "CLOSE_OFFSET",
        "EARLY_CLOSE"
      ],
      "row": 244,
      "source_close": 1613014854773,
      "source_open": 1613012400000,
      "source_row_sha256": "e88a2f1ed2e8a7797c19434aff6dc67bdb38d834fa9f4d45d3ce2ffbfa7fef07",
      "timestamp_quarantinable": false
    }
  ],
  "timestamp_fatal_rows": 1,
  "timestamp_quarantinable_rows": 0,
  "zip_bytes": 41575,
  "zip_sha256": "8cd20f5058dc7585cfa874a3ab0e5fd0096f369c182d8fda80dc16495050e018"
}
```
Archive checksum matches bytes. 671 source rows vs 672 expected hourly open slots: one missing aligned open slot, not located by this probe. 670 rows have standard close offset; row 244 opens 2021-02-11 03:00:00.000 UTC and closes 03:40:54.773 UTC instead of 03:59:59.999 UTC (1,145,226 ms early). Unlike CP81 close-before-open, it closes after open but earlier than expected. All opens and close fields 13 digits, open alignment/month/order flags not observed. Both exact CP82 overlay producer and independent verifier DENIED; CP82 policy excludes early close. 0 timestamp-quarantinable rows, 1 timestamp-fatal row, per diagnostic timestamp classification; does not establish that every other non-timestamp field is valid because both parsers stop at first fatal row. No raw archive or OHLCV persisted, only safe diagnostic output. No data correction, fill or gap bridging.

## Recommendation, not authorization
Repeated run/diagnose/patch cycles may discover additional defects one by one. Before proposing any further quarantine change or fourth preparation, recommend a single non-publishing forensic inventory of the existing 124 frozen DEV pairs (248 exact ZIP/checksum requests; same bounded transport, no Neon/operational secrets, no claim, no formal evaluation; no VAL/HOLDOUT). Continue diagnostics across source contract failures without accepting any invalid row into an analytical dataset; halt on systemic scope/budget violations. Produce aggregate counts and per-archive hash-bound anomaly classes, gaps, fatal vs currently quarantinable, with complete coverage or explicit incomplete status. Only then propose a prospective bounded policy, with integrity/schema/OHLC/order checks still fatal, preserve original source and exclude invalid bars without interpolation. No policy change authorized at CP84. DF-QA-001 open/deferred remains relevant. Three previous consumed claims and anchors unchanged in refs; diagnostic has no write ports. No re-run or fourth preparation.
