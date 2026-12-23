# Asset PRO — P1 HOLDOUT Human Review / Adjudication

**Data:** 2026-12-23  
**Experimento:** ASSET-P1-D1-001  
**Status:** COMPLETE / experimental, não normativo  
**Revisor:** R1 — único revisor humano, diagnóstico; não constitui ground truth independente.

## 1. Integridade e escopo

Run formal 51432167392 SUCCESS; oito células ativo×timeframe, dois segmentos cada. Foram verificados os SHA-256 dos onze ZIPs dos artefatos, os hashes canônicos das células, dos locks DEV/VAL, do agregado, do manifesto e dos pacotes e mapeamentos de revisão. Os dois registros VAL são idênticos aos respectivos registros DEV. Identidades:

- DEV lock: 39a664062ffed6414e517ea0146fc2d2e95cf89eecef70bb996306988bb0b01a
- VAL lock: be676e5a127e68c4f2339b13e7fd52a26ffe94dab8fc2a5c8a13ddb7471fb65d
- HOLDOUT result: 9bf556973ee63bbfc1235e1fc710b839389d7d8b278caf8c5b6a633189ddabb0
- Review manifest: 05efe6cc31f091a4edeb8327ee7b3ca59fcfcf1b578c0413792d63d5a0561178
- Human Review R1: fb7004095429afcdd539823d6c7b905dfbab63ea34aefd82ac4f0bacc922f59d

Verificação independente dos comparativos armazenados: Decimal, aplicação estrita das bandas DEV em 208 comparações, 180 IN_BAND, 24 NOT_FLAGGED (sem comparação válida, não equivalem a PASS), 4 OUT_OF_BAND. Flags e recorrências reproduzidas exatamente. Não foi reexecutado o detector ou o replay de candles.

## 2. Revisão humana

Oito C02 cronológicos medianos, um por ativo/timeframe, oito C01 omitidos como NO_ELIGIBLE_CASE (discordância sem par), conforme autorização anterior ao acesso a Holdout. Alias R01 com identidade inferível por existir somente um candidato por timeframe. Comparações pairwise NOT_APPLICABLE, não PASS. Todas as 56 respostas válidas, notas preservadas literalmente no JSON canônico associado.

| Q | YES | NO | INDETERMINATE |
|---|---:|---:|---:|
| Q1 | 8 | 0 | 0 |
| Q2 | 0 | 8 | 0 |
| Q3 | 0 | 8 | 0 |
| Q4 | 2 | 0 | 6 |
| Q5 | 2 | 0 | 6 |
| Q6 | 6 | 0 | 2 |
| Q7 | 0 | 0 | 8 |

34 respostas favoráveis, 22 indeterminadas, zero desfavoráveis. Q2/Q3 têm NO favorável. Os oito casos e as contagens de swings, eventos e ações PS informadas nas notas são compatíveis com os pacotes de revisão. M3 1d: cinco swings em cada caso, todos os regimes exibidos INDETERMINATE, eventos 3/1/3/0 (BTC/ETH/SOL/XRP). M1 4h: swings 27/21/26/22, eventos 26/20/28/21 e ações PS 3/0/1/0 na mesma ordem. A revisão não identifica defeito estrutural reproduzível. Q1 favorável não demonstra responsividade; Q4/Q5/Q6/Q7 indeterminadas não são aprovação nem rejeição. Revisão única, amostra reduzida, ausência de contraste entre perfis e identidade inferível limitam a força inferencial.

## 3. Confronto quantitativo

Nenhum hard blocker registrado. As quatro flags são:

| Perfil | Ativo / segmento | Métrica | Valor | Fence superior DEV | Excesso |
|---|---|---|---:|---:|---:|
| M1-TF4H-w2-q0.25-b0-m2 | BTCUSDT HOLD-02 | EventDensity.RECLAIM | 81.52173913043478260869565217 | 81.36096044227615998168405672 | 0.198% |
| M1-TF4H-w2-q0.25-b0-m2 | SOLUSDT HOLD-01 | EventDensity.RECLAIM | 81.50183150183150183150183150 | 81.36096044227615998168405672 | 0.173% |
| M3-TF1D-MEDIAN_TR-n10-k2.5-q0.25-b0-m2 | ETHUSDT HOLD-01 | ConfirmationDelayMedian | 12.50 | 6.75000 | 85.185% |
| M3-TF1D-MEDIAN_TR-n10-k2.5-q0.25-b0-m2 | XRPUSDT HOLD-01 | ConfirmationDelayMedian | 7.00 | 6.75000 | 3.704% |

RECLAIM density em eventos por 1000 barras avaliáveis; delay em barras. Cada perfil satisfaz a recorrência SAME_METRIC_2PLUS_ASSETS_SAME_TIMEFRAME prevista no §5 de P1_DECISION_RULES.md. O excesso M1 é pequeno na prática, mas não existe tolerância pré-congelada para ignorá-lo. M3 demonstra demora relevante especialmente em ETH. A taxa Indeterminate de M3 é 100% em seis dos oito segmentos 1d e 68,478% nos outros dois; isto é diagnóstico complementar, não nova flag. Não se infere defeito de regra específico sem investigação.

## 4. Adjudicação

- M1 4h: REVISION REQUIRED; recorrência quantitativa material segundo o protocolo, sem falha estrutural dura ou defeito visual reproduzível. Investigar sensibilidade da banda e significado prático da densidade.
- M3 1d: REVISION REQUIRED; recorrência de latência, coerência visual insuficiente para demonstrar responsividade. Investigar latência e cobertura de regimes.
- Não se altera identidade, parâmetros, referências ou locks. Aceitar os resultados apesar das recorrências exigiria flexibilização retrospectiva do critério, vedada.
- Resultado: P1-REVISE, não P1-FAIL. A causa e a necessidade de eventual alteração do detector ainda são hipóteses a investigar; não há homologação de perfil.
