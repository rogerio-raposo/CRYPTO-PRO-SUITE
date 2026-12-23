# Asset PRO — P1 pós-mortem e proposta de revisão metodológica

**Data:** 2026-12-23
**Escopo:** ASSET-P1-D1-001 encerrado; preparação de possível novo experimento.
**Status:** WORKING / NON-NORMATIVE. Etapa 52: direção de revisão aprovada pelo usuário. Etapa 53: proposta para avaliação; não é Design Freeze, não autoriza execução.

## 1. Evidência e diagnóstico

Base: P1_FINAL_DECISION_RECORD.md, P1_HOLDOUT_HUMAN_REVIEW_ADJUDICATION.md, P1_VAL_HUMAN_REVIEW_ADJUDICATION.md, P1_VAL_PROVISIONAL_LOCK.json, P1_METRICS_SPECIFICATION.md, P1_METHOD_SPECIFICATIONS.md, P1_PARAMETER_PROFILE_REGISTRY.md, P1_HUMAN_REVIEW_PROTOCOL.md e DATA_SUFFICIENCY_GATE.md. CP17 confirmado, main a277290b23be0714ca0b4b0ae5ee0e3a4212a1c6 antes desta publicação. P0 PASS; P1-REVISE permanece irrevogado.

- M1 4h: RECLAIM por 1000 barras excedeu 81,36096044227615998168405672 em BTC (0,198%) e SOL (0,173%); a recorrência satisfez o critério congelado. Não demonstrou defeito mecânico.
- M3 Daily: ConfirmationDelayMedian 12,5 e 7 barras (ETH/XRP) versus fence 6,75. IndeterminateRate de 100% em seis segmentos Holdout e 68,478% em dois; DEV fence superior = 1. O critério de estabilidade não discriminava esta baixa cobertura. Indeterminate por si não é erro; há necessidade de distinguir abstinência legítima de falta de utilidade.
- Os 18 representantes DEV tinham q=0,25, b=0, m=2. Seleção por densidade de swings com desempate lexicográfico não discrimina parâmetros estruturais quando detector e densidade coincidem. A configuração pode ser legítima; sua escolha precisa de justificativa estrutural.
- M2: 36 perfis 4h em p=1% ou 1,5% hard-blocked no DEV; representantes bloqueados não foram promovidos. Todos os seis representantes M2 foram removidos em VAL. Não extrapolar para toda a família.
- R1, amostragem diagnóstica reduzida e pares não aplicáveis no Holdout: ausência de defeito visual reproduzível não implica responsividade ou homologação.

## 2. Proposta — quatro dimensões não compensatórias

1. Integridade estrutural: manter todos os hard blockers, invariantes P0/D1, causalidade e replays; falha impede aceitação.
2. Adequação funcional: responsividade, cobertura de legs, fragmentação, cobertura de regime sob evidência, eventos e Protected Swing. Validar requisitos em trajetórias sintéticas de verdade conhecida pela construção, não em retorno futuro. Cenários claros (ascendente, descendente, range, quebra/transição), ambíguos, ruído, regimes voláteis e gaps; registrar expectativas causais e condições verificáveis sem assumir uma única granularidade correta em mercado real.
3. Robustez: preservar vetores, fences DEV e estratificação; distinguir flag estatística, magnitude/resolução de medida, recorrência e consequência funcional. Contagem original, denominador, direção, distância absoluta/relativa, efeito de um incremento de contagem e tamanho amostral devem acompanhar densidades; não usar o incremento como isenção automática. Fences não são p-valores. Assets e segmentos podem ser correlacionados.
4. Interpretabilidade: R1 diagnóstico, sem transformar indeterminados em PASS ou criar ground truth subjetivo.

## 3. Adequação funcional operacional

Medir delay mediano/p90 e distribuições em barras e tempo; reportar oportunidades de confirmação e não confirmados no final de janela sem atribuir atraso retrospectivo inexistente. Explicitar instante do extremum e confirmação. Métricas de correspondência em reais continuam relativas, não erro de verdade absoluta.
Separar indisponibilidade dos dados (Data Sufficiency Gate) de abstinência estrutural. Diagnosticar causas: inicialização/ilha, histórico de swings/ciclos insuficiente, comparador indisponível, evidências contraditórias, sem regime defensável. Registrar cobertura e duração de cada causa; segmentar warm-up de condições de operação quando houver contexto causal disponível. Não forçar direção; avaliar capacidade de reconhecer regime quando a trajetória de teste estabelece evidência prevista. Em real, cobertura, duração e tempo para primeiro regime são diagnósticos condicionais, não rótulos verdadeiros. Investigar M3 atraso/requisitos de m e volatilidade de extremum sem ajustar simultaneamente vários fatores.

## 4. Seleção separada, validação integrada

A. Selecionar detector por timeframe (M1/M2/M3) a partir de integridade, adequação funcional, granularidade e robustez, sem usar q/b/m para desempatar. Responsivo/Balanced/Conservador são rótulos de comportamento, não ranking. Usar regiões estáveis e conservar representantes comportamentalmente distintos quando defensáveis; não repetir grade exaustiva sem evidência de necessidade.
B. Para detectores que sobrevivam, avaliar q/b/m com métricas de regime, eventos, PS e relações. Aplicar admissibilidade não compensatória e dominância por critérios de mesma direção previamente especificados; não minimizar INDETERMINATE isoladamente nem escolher frequência de eventos máxima/mínima como qualidade. Manter alternativas não dominadas defensáveis. Lexicografia apenas se alternativas forem equivalentes pelos critérios congelados, jamais substituir evidência. Usar interações detector-estrutura em validação integrada antes do lock; seleção separada não pressupõe independência.
C. M1 e M3 antigos são referências diagnósticas, não candidatos automaticamente homologados. M2 baseline comparativo proporcional, sem exclusão automática por família nem nova grade completa automática. Não introduzir M4 por ora.

## 5. Materialidade e decisão

Proposta: níveis FLAG estatístico, DIAGNÓSTICO de relevância prática, DEGRADAÇÃO MATERIAL conforme regra prospectiva. Hard blockers continuam absolutos. Definir por métrica a unidade, suporte mínimo, direção, relevância funcional e tolerância justificada por requisito operacional e cenários de referência. Não estabelecer epsilon com base em ultrapassagens conhecidas de M1. Recorrência em dados correlacionados não prova probabilidade de erro; distinguir por ativo e por segmento. NA/insuficiente não equivale a aprovação. Nenhuma métrica pode ser flexibilizada após VAL/Holdout. Se critérios não forem justificáveis, declarar pendência antes de freeze. Não fixar thresholds absolutos por conveniência nem compensar por score.

## 6. Revisão humana proporcional

Separar roteiro de swings completos, latência, regimes, PS/eventos; expor ocorrências versus extremum, confirmação e focal. Para cada grupo incluir caso mediano e caso diagnóstico importante elegível pré-definido, distinto quando viável; não repetir caso para completar quantidade. Q1 considerar coerência e cobertura; Q4/Q5 somente se oportunidade verificável, senão INDETERMINATE. Q7 avaliar prefix-invariance por teste automatizado; humano identifica suspeita, não certifica ausência. R1 mantém notas e respostas originais; segundo revisor não é requisito operacional obrigatório, e não se utiliza IA como revisor humano independente. Não inferir prevalência populacional de amostra diagnóstica.

## 7. Etapa 54 — proposta de desenho experimental

Nova identidade, dados de desenvolvimento históricos conhecidos explicitamente exploratórios, VAL/Holdout novos e segregados do acesso analítico; manter 4 ativos e 2 TFs como proposta baseline e fonte P0/Binance Spot. Nenhuma escolha de datas feita nesta etapa; avaliar integridade, elegibilidade e cobertura sem olhar saídas. Preservar o Holdout de 2024 como histórico já conhecido, nunca reapresentar como teste independente. Registrar critérios concretos e valores após justificar em requisitos/cenários e DEV permitido, antes da avaliação correspondente; definir limites de latência/adequação funcional antes de seleção final; regras de materialidade, seleção e amostragem antes de VAL. Nenhuma nova aquisição, replay, alteração de parâmetros ou execução foi efetuada. Revisão desta proposta primeiro, depois Design/Execution Freeze próprio com autorização aplicável.
