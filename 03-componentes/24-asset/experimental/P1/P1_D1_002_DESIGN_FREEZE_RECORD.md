# ASSET-P1-D1-002 — Design Freeze Record

**ID:** ASSET-P1-D1-002-DF-01  
**Data:** 2026-12-23 (Recife)  
**Status:** DESIGN FROZEN / EXECUTION NOT FROZEN / FORMAL RUN NOT AUTHORIZED  
**Decisão:** aprovação expressa do titular na conversa Asset PRO — “Aprovado”, em resposta ao pedido de aprovação do Design Freeze ao final da Etapa 54 (CP20).  
**Base documental imutável:** commit `9dfc1b5014364d7962167921ad31dc280c1e48da`.

## 1. Artefatos congelados

Os arquivos abaixo são incorporados pelo conteúdo exato dessa revisão; os títulos e marcadores históricos de proposta permanecem intactos. Este registro altera o status de adoção exclusivamente para o experimento 002, não o conteúdo dos artefatos nem a metodologia normativa do projeto.

| Arquivo | Git blob SHA-1 | SHA-256 dos bytes |
|---|---|---|
| `P1_D1_002_EXPERIMENT_DESIGN_PROPOSAL.md` | `ba6b7f806c01e52b25c90b310e71d70d72f018b8` | `5155e106ad02344a150da0a703c59d1303d484e3a24e6cf99c3331b0d701f2d9` |
| `P1_D1_002_OPERATIONAL_CRITERIA_PROPOSAL.md` | `c8822a049b2f88effe3503114675fa56595f6884` | `a86523602fd658bae53285571838c0e3a392a1bd152d0471b1a7a7907746ba1b` |
| `P1_D1_002_SYNTHETIC_FIXTURE_SPEC.json` | `9096866beafdc61b0439e6920880d6b493b27d6c` | `3b7bc44595ebe098d18d4f6c2c66a4bfed68b71365bcb7dc572c065f000d7c49` |
| `P1_D1_002_SOURCE_ELIGIBILITY.json` | `f0aac609fc3a011ed4584251c088882e844c096e` | `fd04e9067ad55e94a8b787b6c0443b4bd68ac71701b826252a2829dd0cfed4ad` |

SHA-256 calculado sobre bytes base64 recuperados do GitHub, conferindo também o SHA-1 do objeto Git. A elegibilidade é evidência de disponibilidade, não regra metodológica nem comprovação de integridade dos preços.

## 2. Escopo e precedência

- As regras concretas do Operational Criteria e a especificação executável das geometrias detalham a proposta geral CP19, que mantém calendário, objetivos, escopo, limites e sequência de gates. Em conflito de detalhe operacional, prevalece a especificação concreta CP20; o JSON rege a geometria e expectativas específicas das fixtures, não altera os critérios gerais. Contradição material não resolvida implica HOLD e revisão explícita antes de execução, nunca escolha silenciosa.
- As especificações preexistentes de métodos, métricas, matching e parâmetros, na mesma revisão base, são referências para as definições reaproveitadas, somente onde não substituídas expressamente pelo novo desenho. Identidades: P1_METHOD_SPECIFICATIONS.md `5e1d73bb7e169e9a88b005f1f87b3f0ff857b0c7`; P1_METRICS_SPECIFICATION.md `62c712fd069ff3c3727e2462a6d0d64ec873ef8e`; P1_MATCHING_SPECIFICATION.md `940a1f80b261605dc7bae7805ea6560dab81f038`; P1_PARAMETER_PROFILE_REGISTRY.md `2529dd6e31ef7afe253e0204baa2c5b5087f497d`. Não transportar locks, valores de bandas, população de candidatos ou decisões de P1-001 para a seleção 002.
- P0 PASS e ASSET-P1-D1-001 CLOSED/P1-REVISE permanecem intocados. Sem M4, score compensatório, retorno econômico, inferência D3 ou modificação normativa.
- Binance Spot 1h nativo, 4h e 1d derivados, BTC/ETH/SOL/XRP. DEV 2021 H1, 2022 Jun–Nov, 2023 H1/H2; VAL 2025 H1/H2; HOLDOUT 2026 Jan–Mai e Jun–Out. Prefixos causais de até 90 dias sem pontuação. 2024 antigo Holdout não é fonte de tuning nem pontuação; Oct–Dec apenas prefixo causal de VAL. Não confundir ausência de saída analítica identificada com total desconhecimento histórico.
- Seleção isolada de 114 detectores e depois até 324 perfis integrados; limites de retenção, critérios de adequação, robustez, interpretação e human review (até 40 casos R1, CSV com separador ponto e vírgula) exatamente conforme documentos congelados. As bandas numéricas empíricas ainda serão calculadas exclusivamente no DEV formal segundo o procedimento congelado; não são valores já homologados.

## 3. Etapa 55 — autorização e limites

Avançar para implementação isolada e validação técnica com dados sintéticos, testes unitários e regressões de causalidade, imutabilidade, reset, matching, semântica de eventos/PS e cálculo de métricas/seleção. Registrar versão e identidade do código, comandos, resultados, limitações e eventuais defeitos. Separar a preparação de dados via Data Feed (verificação de conteúdo, checksum, cobertura, unidade de timestamp, derivação e isolamento de fase) da análise: este registro não é autorização de aquisição de preços ou execução formal. Preparação efetiva de datasets reais e eventual acesso dependem de autorização operacional pertinente e proteção das fases, sem calcular ou revelar resultados D1 VAL/HOLDOUT. Nenhum tuning por resultados futuros.

Design Freeze não certifica implementação, testes sintéticos, integridade dos candles reais ou adequação empírica. Se a implementação revelar ambiguidade de critério com efeito material (por exemplo suporte mínimo de uma métrica ou semântica da fixture), registrar e resolver prospectivamente por revisão explícita do design antes de qualquer fase afetada; não inventar prioridade ou tolerância. Execution Freeze separado deve registrar código, configuração, validação técnica, identidade/integridade dos dados preparáveis sob autorização e controles de acesso, e preceder autorização da execução formal DEV. VAL e HOLDOUT seguem bloqueados até gates específicos.

**Resultado Etapa 54:** DESIGN FREEZE APPROVED.  
**Próximo trabalho:** Etapa 55 — implementação e validação técnica offline.  
