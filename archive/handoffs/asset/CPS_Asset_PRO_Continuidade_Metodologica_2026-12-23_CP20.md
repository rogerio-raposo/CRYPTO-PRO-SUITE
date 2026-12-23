# CRYPTO PRO SUITE — Asset PRO
## CP20 — continuidade metodológica
**Data:** 2026-12-23 | **Checkpoint anterior:** CP19 | **Status:** não normativo
**Ponteiro operacional de continuidade:** `archive/handoffs/asset/README.md`

P0 PASS; ASSET-P1-D1-001 CLOSED/P1-REVISE preservado. Etapa 54 avançada: proposta de critérios operacionais, fixture sintética determinística e verificação de disponibilidade. 16 geometrias sintéticas verificadas quanto a OHLC e anchors; não houve replay/execução dos detectores. HEAD-only Data Feed run 51451741922 PASS, 224 pares ZIP/checksum (56 meses × 4 ativos), bytes do artefato e JSON verificados. Períodos CP19 mantidos. Auditoria de metadados não identificou execução D1 nos períodos VAL/HOLDOUT novos nos repositórios (não prova ausência externa). Não houve GET de candles ou resultados analíticos.

Arquivos em `03-componentes/24-asset/experimental/P1/`: P1_D1_002_OPERATIONAL_CRITERIA_PROPOSAL.md, P1_D1_002_SYNTHETIC_FIXTURE_SPEC.json e P1_D1_002_SOURCE_ELIGIBILITY.json. Critérios propostos: requisitos de fixtures claros, prazos causais, banda DEV e envelope leave-one-asset-out + resolução discreta, suporte mínimo, seleção em duas fases e até 40 casos R1. Não são regras normativas nem homologadas.

**Ponto exato de retomada:** revisar e aprovar critérios propostos e Design Freeze de ASSET-P1-D1-002; depois Etapa 55 implementação e validação técnica, Execution Freeze com conteúdo de datasets, integridade e autorização operacional. Nenhum detector, dados, código de análise, regra ou lock do experimento anterior modificado. Não acessar VAL/HOLDOUT antes dos gates. Não atribuir aprovação final à existência de arquivos.

**Fim CP20**
