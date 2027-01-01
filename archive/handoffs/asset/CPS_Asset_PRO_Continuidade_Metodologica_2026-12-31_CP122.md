# Asset PRO — Continuidade Metodológica — CP122
Data: 2026-12-31 (Recife). Artefato operacional não normativo e imutável.
Ponteiro operacional de continuidade: archive/handoffs/asset/README.md
Checkpoint anterior: CP121 — archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-12-31_CP121.md

## Diagnóstico de continuidade
Etapa 55, ASSET-P1-D1-002. Freshness inicial CP120 24/24; CP121 publicada e run #2 reconciliado no mesmo ciclo. RH-0001–0166/SRC-0001–0020 e RPD-0008/0009 resolvidos preservados; exclusão Microcaps mantida. P0 PASS; D1-001 CLOSED/P1-REVISE; DF-01/CL01/CL02/CL03 intactos. CP89 preparação DEV-only COMPLETE (124 pares, 329 objetos, 81 artefatos, 90.556 linhas válidas, 68 gaps); CP90 adjudicação 32 células, buckets completos/reset por ilha sem bridging/imputação, NA/INCONCLUSIVE/HOLD; CP99 preflight PASS; CP101 recuperação integral PASS; CP103 saída PostgreSQL privada, CP109 139/139 regressões e CA pinado; CP120 141/141 regressões, 15/15 Data Feed, diagnóstico offline candidato; CP108 Control DDL e ACL 98/98 PASS, CP110 DEV DDL e ACL 100/100 PASS, não repetir. CP40/41/49/52/76/77 preservados, autoridade independente adiada, DF-QA-001 aberto/adiado. OES, metodologia e gates intactos.

## Incremento 79 — ensaio artificial #2 terminal HOLD; causa material localizada
Run #2 53060908626, workflow 476165146, runner 22f3a62730173c5f173f2495bec5ca36ae64b73a, 14 jobs: admit 164305418825 SUCCESS, claim 164305516065 FAILURE somente no Execute single role stage, demais 12 SKIPPED. Logs: 2027-01-01T00:17:09.5524133Z PASS precheck claim; 00:17:11.6011362Z ARTIFICIAL TECHNICAL STAGE FAILED stage=claim operation=WRONG_SCOPE_NEGATIVE phase=SQL_TLS_EVIDENCE sqlstate=NONE negative=UNEXPECTED_REJECTION. O marcador CP120 só é emitido após factory connect verify-full, autocommit false, execução do SELECT IDENTITY, e retorno exato (login, login, database, False). Logo conexão/autenticação e identidade SQL observadas no escopo do claim, sem envio da instrução CLAIM nem comprovação dos negativos SQL. O flag servidor false (ou ausência de linha coalescida para false) não demonstra falha TLS cliente. Fonte oficial [Neon Connect securely — Check that a connection is encrypted](https://neon.com/docs/connect/connect-securely#check-that-a-connection-is-encrypted): o proxy termina TLS em conexões diretas e pooled; compute vê o hop proxy, portanto pg_stat_ssl pode informar false. A verificação deve ser no cliente, preservando verify-full. A inspeção do tag [psycopg 3.3.11 C wrapper](https://github.com/psycopg/psycopg/blob/3.3.11/psycopg_c/psycopg_c/pq/pgconn.pyx) confirma PGconn.ssl_in_use retorna bool de PQsslInUse; [libpq 17](https://www.postgresql.org/docs/17/libpq-status.html) documenta o status cliente. Candidato futuro: substituir somente a evidência incorreta do hop servidor pela verificação fail-closed de conn.pgconn.ssl_in_use is True na conexão exata usada, preservar verify-full, CA pin, hostname, gssencmode=disable, identidade SQL e demais controles; negar ausência/False/erro, fechar conexão, sem executar SQL protegido. Não usar ssl_attribute (versão 3.4). Revisar e testar offline antes de novo despacho; não afirmar que #1 teve a mesma causa, pois seu log foi genérico. Não confundir correção de evidência com redução de segurança. Não alterar política, DDL, ACL ou segredos.
Reconciliado via conector admin: novo ID 0813a6b2b6224b2abcb9810b2e1bdaad, scope 38d52ffba5cac21f4b9eefbe802f43334e4cf0ff5cd16bbc23137a1a09bc5ce0, owner e184d0fcc7e9500be39f2c0c863d7854e7cb1337d783ade01bc9bfacee6209cb, seed bb9c0c44ba832baef043321303c5f436703afcb46a51a4bd632783a7b5eb1cc1. Control autorização 1 para novo ID, state 0 total; DEV 1 scope novo ativo, packages 0 total; âncora 347c12b57de60aa212b1b304efdb9e87541310d1 idêntica, nenhum receipt. Encerramento limitado ao novo ID/purpose/pins/ausência state/package: Control expires=1798762678 expired=true; DEV active=false. Registros anteriores preservados, sem novo despacho, resets, DDL, acesso corpus, S3, VAL/HOLDOUT ou OES. Main entrada temporária retirada nesta publicação; oito segredos válidos retidos CP40. LL-054 atualizada; causa #2 comprovada, correção ainda candidata a implementar/testar. Autorização de despacho consumida.

## Ponto exato de retomada
Freshness Gate 26 refs:
- CRYPTO-PRO-SUITE / main: CP122 (publicação snapshot, ponteiro, LL-054 e retirada entrada temporária; base CP121 3338c23e9309203697e93f40f0bf5e9aa4720b60).
- CRYPTO-PRO-SUITE / experiment/asset-p1-d1-002-implementation: 8b2387f31a4a5ca0859c30762246135709437477.
- CRYPTO-PRO-SUITE / experiment/asset-p1-d1-002-real-dev-runner: 978e429d0a35df7bf0eac883a2033e77c0753599.
- CRYPTO-PRO-SUITE / experiment/asset-p1-d1-002-realdev-anchor: bd33025b4fe291b03bd9ea39cedc41e4a0774d98.
- CRYPTO-PRO-SUITE / experiment/asset-p1-d1-002-connected-int54-runner: 1445f477b56309bbe7c1269e6eebdbd487de3657.
- CRYPTO-PRO-SUITE / experiment/asset-p1-d1-002-int54-anchor: 49f4feddbb47561096fc87d183f8330033372c5f.
- crypto-pro-datafeed / experiment/asset-p1-d1-002-preparation: 10ee2f2e20b01c374968af61f237800ed1c128ae.
- crypto-pro-datafeed / experiment/asset-p1-d1-002-real-dev-preparation: 81316bcbfb71a37cd0cfd59bf610df914799af7b.
- cps-asset-recovery / main: 7247f1e79f5b0d767f03be8d777c3f7911e8bf1e.
- cps-asset-governance / main: f54df4042aeab87e900164ad3c2534f06cda2c90.
- CRYPTO-PRO-SUITE / experiment/asset-p1-d1-002-realdev-anchor-02: d12ce4df3db4ae451720863ab65556505da969e9.
- CRYPTO-PRO-SUITE / experiment/asset-p1-d1-002-cp81-timestamp-diagnostic: 6a1664117f7273f8a25e590f5513e60290b37f5e.
- crypto-pro-datafeed / main: f3e05d4640b4d97969aafffbf9ce06b2a2e16f97.
- CRYPTO-PRO-SUITE / experiment/asset-p1-d1-002-realdev-anchor-03: bd5fd41201c6ab235a717a5124a5c3623943a5ad.
- CRYPTO-PRO-SUITE / experiment/asset-p1-d1-002-cp84-timestamp-diagnostic: 6954d7e8fbc04c26cfbaf080f4d2851f8c267a45.
- CRYPTO-PRO-SUITE / experiment/asset-p1-d1-002-cp85-dev-inventory: d8c0323e0d60443a20544d25c0aa4d0d88c18776.
- CRYPTO-PRO-SUITE / experiment/asset-p1-d1-002-cp86-quarantine-candidate: 8e6079db22b7cc2d20f770e9c6b04c40e485d83d.
- CRYPTO-PRO-SUITE / experiment/asset-p1-d1-002-realdev-anchor-04: 730eec8c925d1ae70e9de9de38a44bfcb9cdc54c.
- CRYPTO-PRO-SUITE / experiment/asset-p1-d1-002-cp87-owner-record: da6e56939d228662538cc6f4c25d48cd14e7ee00.
- CRYPTO-PRO-SUITE / experiment/asset-p1-d1-002-realdev-anchor-05: ed194aea0ded51f483b994c284b9367969b87b8d.
- CRYPTO-PRO-SUITE / experiment/asset-p1-d1-002-cp88-owner-record: d6589a7bcf5b1fd67fb0631044283549e09001f2.
- CRYPTO-PRO-SUITE / experiment/asset-p1-d1-002-analytical-preflight-runner: 7f1c37d4a6cb62ed4f7c60e65e0d9e7bafe7864c.
- CRYPTO-PRO-SUITE / experiment/asset-p1-d1-002-analytical-technical-runner: 22f3a62730173c5f173f2495bec5ca36ae64b73a.
- CRYPTO-PRO-SUITE / experiment/asset-p1-d1-002-analytical-receipts: 347c12b57de60aa212b1b304efdb9e87541310d1.
- CRYPTO-PRO-SUITE / experiment/asset-p1-d1-002-cp118-technical-runner-archive: 7d30b9b423ecc4ea5b82afe344f102f7a7d710e4.
- CRYPTO-PRO-SUITE / experiment/asset-p1-d1-002-cp120-technical-owner-seed: 13b8c1719b01a95387a0ca77573ae433d026d292.

Próximo: implementar a correção de evidência TLS do cliente exclusivamente offline, preservar os invariantes e a classificação sanitizada. Confirmar código real psycopg 3.3.11 e testar true/false/ausente/exceção do pgconn e sessão SQL incompatível, conexão fechada antes de qualquer claim quando TLS não comprovado, caminho positivo e negativos esperados via mocks. Nova medição bundle e regressões proporcionais; preparar novo candidato e solicitar autorização específica antes de novo ensaio conectado. Não repetir DDL/ACL/credentials ou reativar IDs anteriores. Gates/OES intactos, formal DEV/Freeze/VAL/HOLDOUT não autorizados, DF-QA-001 aberto/adiado.
