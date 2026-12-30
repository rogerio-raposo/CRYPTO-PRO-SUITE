# Asset PRO — Continuidade Metodológica — CP81
Data: 2026-12-30 (Recife). Artefato operacional não normativo, imutável.
Ponteiro operacional de continuidade: archive/handoffs/asset/README.md
Checkpoint anterior: CP80 — archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-30_CP80.md

## Diagnóstico de continuidade
Etapa 55, ASSET-P1-D1-002. Onze refs CP80 idênticas antes do incremento; doze refs ao fechamento. P0 PASS, D1-001 CLOSED/P1-REVISE, Design Freeze DF-01/CL01/CL02/CL03 intactos. CP58 integração sintética conectada, CP62 credenciais, CP63/64 pipeline/adapters, CP65 âncora/storage, CP66 backup e recuperação lógica, CP67–71 runtime/locks, CP77 admissão e prova concorrência preservados. CP40 retenção, CP41 autonomia, CP49 Free, CP52 risco residual, CP76/77 proporcionalidade e simplificação preservados. Autoridade independente adiada. Sem Execution Freeze, DEV formal, VAL/HOLDOUT, OES, Data Feed ou alteração de metodologia/locks/gates.

## Continuity and isolation
All 11 CP80 refs matched prior to work. Diagnostic-only branch experiment/asset-p1-d1-002-cp81-timestamp-diagnostic at 6a1664117f7273f8a25e590f5513e60290b37f5e, derived from pinned CP80 runner d71ee7a5f454cb717edb6222e7367f460a5ee6e0. Exactly three changed files (two diagnostic/test files added and workflow replaced on diagnostic branch only). Four original producer/verifier/transport/source files compared byte-identical with CP80 runner; no contract changes and active runner unchanged. Workflow guarded exact commit, branch, owner, run attempt 1, manual-only, contents read, checkout without persisted credentials, no operational environment, no database/object storage access, no artifact upload, no new secrets and no paid expenditure enabled. Authenticated GitHub budget Actions $0/$0 with usage blocked observed before dispatch. Four synthetic tests PASS locally and hosted. Existing two consumed claims are not reused.
 
## Observed source evidence
GitHub Actions run 52678225670, job 163025682067, 2026-12-30T04:21:29.6263411Z, conclusion SUCCESS (diagnosis executed; not data validation PASS). Only two GETs: fixed BTCUSDT 1h 2020-12 archive and published checksum. No raw prices retained or printed.
https://github.com/rogerio-raposo/CRYPTO-PRO-SUITE/actions/runs/52678225670
 
Exact bounded diagnostic log:
```json
{"asset":"BTCUSDT","checksum_bytes":88,"checksum_sha256":"4667acdb39e22fec2b2ab09f4760ecd427818724a79a945471f313dc3ee967e1","close_delta_counts":{"3599999":739,"-759479":1},"close_digits":{"13":740},"distinct_close_deltas":2,"expected_ms_close_delta":3599999,"failures_by_type":{"CLOSE_OFFSET":1},"independent_verifier":{"reason":"source ordering/unit/bounds","result":"DENIED"},"month":"2020-12","open_digits":{"13":740},"producer":{"reason":"timestamp month/unit/boundary mismatch","result":"DENIED"},"rows":740,"sample_failures":[{"flags":["CLOSE_OFFSET"],"row":495,"source_close":1608558440521,"source_open":1608559200000}],"zip_bytes":44596,"zip_sha256":"c880c8e76e2dbcbed04bc1ddd549949a94a4314520dc1f1becbd881453aa5ede"}
```
Checksum and filename match, exact single ZIP member and bounded decompressed size. All 740 open/close integers are 13 digits (ms); no UTC month, open-hour alignment or chronology anomaly detected by probe. 739 rows have expected close delta +3,599,999ms, one row (495) delta -759,479ms. UTC open 2020-12-21T14:00:00.000, source close 2020-12-21T13:47:20.521, expected close 2020-12-21T14:59:59.999. Source close precedes open by 12m39.479s. Current producer and independent verifier both independently reject same bytes. 740 observed rows vs 744 hourly slots; 4 absent slots inferred from count, not exact missing-slot enumeration. One anomalous row would yield 739 temporally valid rows under proposed explicit quarantine, not yet authorized. No evidence concerning provider root cause or CP78 identity; CP80 ARCHIVE_TIMESTAMP explained by observed reproduction against current matching-published-checksum archive. No evidence of transport/framing error in this diagnostic.
 
## Recommended prospective decision (not adopted)
Reject the impossible candle as analytical input; preserve original ZIP/checksum and exact abnormal row as immutable source evidence; propose explicit quality reason SOURCE_CLOSE_BEFORE_OPEN and treat its slot as missing for derivation, no synthetic repair, carry forward or price interpolation. Existing complete-bucket and gap/island rules should suppress affected 4h/1d analytical buckets. Do not silently reinterpret timestamps or allow malformed checksum/ZIP/ordering/unexpected units. Scope the proposed policy narrowly to objectively impossible temporal rows after integrity succeeds, apply symmetrically in producer and independent verifier, record count/reason/timestamp and provenance, test positives/negatives offline before new live attempt. Alternative strict whole-archive rejection would keep this frozen DEV dataset unpreparable; correction by source would require provider-confirmed revised archive. Owner prospective clarification required before any semantics change or full retry. No proposed change implemented in this increment.
Status DIAGNOSIS_PASS / SOURCE_ANOMALY_CONFIRMED / PREPARATION_STILL_DENIED / POLICY_DECISION_PENDING.


Incremento técnico: 03-componentes/24-asset/experimental/P1/D1-002/TECHNICAL_INCREMENT_39.md, commit f8483800e7860ccdb7886ec0c94719facd3ae48a.

## Ponto exato de retomada
Freshness Gate doze refs:
- CRYPTO-PRO-SUITE / main: CP81 (commit de publicação; parent fb7190ef2199747e84b1e70a043292009aef7449).
- CRYPTO-PRO-SUITE / experiment/asset-p1-d1-002-implementation: f8483800e7860ccdb7886ec0c94719facd3ae48a.
- CRYPTO-PRO-SUITE / experiment/asset-p1-d1-002-real-dev-runner: d71ee7a5f454cb717edb6222e7367f460a5ee6e0.
- CRYPTO-PRO-SUITE / experiment/asset-p1-d1-002-realdev-anchor: bd33025b4fe291b03bd9ea39cedc41e4a0774d98.
- CRYPTO-PRO-SUITE / experiment/asset-p1-d1-002-connected-int54-runner: 1445f477b56309bbe7c1269e6eebdbd487de3657.
- CRYPTO-PRO-SUITE / experiment/asset-p1-d1-002-int54-anchor: 49f4feddbb47561096fc87d183f8330033372c5f.
- crypto-pro-datafeed / experiment/asset-p1-d1-002-preparation: 10ee2f2e20b01c374968af61f237800ed1c128ae.
- crypto-pro-datafeed / experiment/asset-p1-d1-002-real-dev-preparation: 81316bcbfb71a37cd0cfd59bf610df914799af7b.
- cps-asset-recovery / main: d1a5187a0d946c2b9102579abde0cc126a728379.
- cps-asset-governance / main: f54df4042aeab87e900164ad3c2534f06cda2c90.
- CRYPTO-PRO-SUITE / experiment/asset-p1-d1-002-realdev-anchor-02: d12ce4df3db4ae451720863ab65556505da969e9.
- CRYPTO-PRO-SUITE / experiment/asset-p1-d1-002-cp81-timestamp-diagnostic: 6a1664117f7273f8a25e590f5513e60290b37f5e.

Próximo: decisão prospectiva sobre tratamento estrito da anomalia comprovada (candle BTCUSDT 1h 2020-12-21 14:00 UTC com close anterior ao open). Recomendação ainda não adotada: preservar evidência bruta e colocar a barra objetivamente inválida em quarentena, tratar slot como ausente sem interpolação, excluir buckets 4h/1d incompletos da análise, testar produtor/verificador independente e rastreabilidade. Nenhuma alteração nas regras antes da aprovação. Epochs 01/02 permanecem consumidos, sem reset ou reuso; CP80 registrou zero objetos/manifests/recibos. Sem terceiro disparo até decisão separada. Control polished-cherry-87414922/br-misty-river-blkalshl, real DEV mute-paper-13705620/br-sweet-star-bmy4pcjp, bucket privado dev-real; cps-realdev-authority/executor/verifier, S3 RW/RO expiram 2027-01-28. Plano f3aa6cc60aef887b949babbced7ac737b02bdaf8576b36b029edc9e8007a6c57, eligibility fd04e9067ad55e94a8b787b6c0443b4bd68ac71701b826252a2829dd0cfed4ad; 124 pares. Limites CP80 preservados. Sem Execution Freeze, DEV formal, VAL/HOLDOUT, alterações OES, Data Feed ou governança. 
