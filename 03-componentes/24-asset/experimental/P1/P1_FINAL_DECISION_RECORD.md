# Asset PRO — P1 Final Decision Record

**Data:** 2026-12-23  
**Experimento:** ASSET-P1-D1-001  
**Status:** CLOSED — P1-REVISE (experimental, não normativo)  
**Etapa:** 51

## Decisão

P1-REVISE. Nenhum perfil é homologado sob as regras congeladas. P0 permanece PASS. O experimento P1 formal está encerrado; a arquitetura não foi declarada inviável (P1-FAIL não demonstrado).

## Fundamentação

Aplicação de P1_DECISION_RULES.md §§4–6 e 8.3, sem alteração retrospectiva. DEV 18 candidatos → VAL 2 → HOLDOUT 0 aceitos. HOLDOUT run 51432167392 SUCCESS de execução, não de homologação; 0 hard blockers, 4 flags, 2 recorrências materiais, pairwise não aplicável.

| Perfil congelado | Resultado | Recorrência |
|---|---|---|
| M1-TF4H-w2-q0.25-b0-m2 | REVISION REQUIRED | EventDensity.RECLAIM, BTC/SOL 4h |
| M3-TF1D-MEDIAN_TR-n10-k2.5-q0.25-b0-m2 | REVISION REQUIRED | ConfirmationDelayMedian, ETH/XRP 1d |

A revisão humana R1 (8 casos, 56 respostas, 34 favoráveis, 22 indeterminadas, nenhuma desfavorável) sustenta interpretabilidade local, mas não elimina recorrências quantitativas. A decisão é a interpretação estrita do protocolo; especialmente para M1, a pequena magnitude exige investigação de materialidade prática, não uma exceção pós-hoc. Para M3, a latência e regimes indeterminados merecem diagnóstico. Não se estabeleceu a causa mecânica dos desvios.

Evidência detalhada: P1_HOLDOUT_HUMAN_REVIEW_ADJUDICATION.md; P1_HOLDOUT_HUMAN_REVIEW_COMPLETED_R1.json; P1_HOLDOUT_QUANTITATIVE_RECORD.md; P1_DECISION_RULES.md. Human Review hash fb7004095429afcdd539823d6c7b905dfbab63ea34aefd82ac4f0bacc922f59d.

## Consequências e continuidade

Preservar íntegros DEV/VAL locks, referências, código, dados, resultados e CP16. Não retunar, substituir candidatos nem emitir novo lock neste experimento. Não reutilizar o HOLDOUT conhecido como confirmação independente.

Etapa 52: pós-mortem P1 e desenho de eventual novo experimento, com hipóteses explícitas para sensibilidade de M1, responsividade de M3, cobertura de regimes e adequação dos critérios de materialidade. Separar revisão do protocolo de alteração do algoritmo e congelar decisões antes de dados independentes. Sem execução, alteração de critérios ou compromisso de nova arquitetura nesta etapa de encerramento.
