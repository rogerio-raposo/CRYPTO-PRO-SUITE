# 24 — Asset

Documentação dos componentes de análise por ativo.

## Documentos de trabalho

- [MARKET_DATA_REQUIREMENTS.md](MARKET_DATA_REQUIREMENTS.md) — requisitos de dados de mercado do Asset PRO.
- [CANONICAL_MARKET_POLICY.md](CANONICAL_MARKET_POLICY.md) — política conceitual de mercado canônico.
- [DATA_SUFFICIENCY_GATE.md](DATA_SUFFICIENCY_GATE.md) — estados e regras de suficiência de dados.
- [D3_TEMPORAL_PARTICIPATION_WORKING_SPEC.md](D3_TEMPORAL_PARTICIPATION_WORKING_SPEC.md) — especificação candidata não normativa de participação temporal; preparação isolada, não piloto P3.

- [D5_PRICE_DYNAMICS_WORKING_SPEC.md](D5_PRICE_DYNAMICS_WORKING_SPEC.md) — especificação candidata de primitivas de preço D5, não piloto P4.

- [D2_STRUCTURAL_LOCATION_WORKING_SPEC.md](D2_STRUCTURAL_LOCATION_WORKING_SPEC.md) — especificação candidata condicional SRZ/posição/Technical Room com referências exógenas, não piloto P2.

- [D4_CORE_LIQUIDITY_WORKING_SPEC.md](D4_CORE_LIQUIDITY_WORKING_SPEC.md) — especificação candidata condicional SLPZ/sweep/displacement com referência artificial antecedente, não piloto P5.

- [ASSET_OUTPUT_CSE_CONTRACT_WORKING_SPEC.md](ASSET_OUTPUT_CSE_CONTRACT_WORKING_SPEC.md) — contrato candidato transversal O1–O6, Data Sufficiency e interface Asset→CSE, sem cálculo, execução ou homologação.

- [SYNTHESIS_EVIDENCE_WORKING_SPEC.md](SYNTHESIS_EVIDENCE_WORKING_SPEC.md) — contrato candidato condicional de síntese D1–D5, papéis/conflitos/não compensação com inputs artificiais; não P6 formal.

- [SETUP_HYPOTHESIS_LIFECYCLE_WORKING_SPEC.md](SETUP_HYPOTHESIS_LIFECYCLE_WORKING_SPEC.md) — contrato candidato condicional de identidade e lifecycle/event-log com registros artificiais; não P7 formal.

- [CONFIDENCE_WORKING_SPEC.md](CONFIDENCE_WORKING_SPEC.md) — contrato candidato por afirmação, componentes e escala conceituais, evidência e limitações artificiais; não P8 formal.

- [CSM_INTERFACE_WORKING_SPEC.md](CSM_INTERFACE_WORKING_SPEC.md) — contrato contextual candidato Capital Rotation PRO, com verificação sintética isolada. Cálculo real e P9 formal pendentes.

## Área experimental

- [CSM — implementação e review offline](experimental/CSM/CSM_OFFLINE_REVIEW.md) — 10/10 PASS de consistência artificial contextual, etapa técnico-sintética encerrada no CP162. CSM real e P9 formal pendentes.

- [Confidence — implementação e review offline](experimental/CONFIDENCE/CONFIDENCE_OFFLINE_REVIEW.md) — 12/12 PASS de consistência artificial claim-specific, etapa técnico-sintética encerrada por aprovação CP160; não cálculo real nem P8 formal.

- [Setup Hypothesis/Lifecycle — implementação e review offline](experimental/SETUP/SETUP_LIFECYCLE_OFFLINE_REVIEW.md) — 16/16 PASS de consistência artificial, etapa técnico-sintética encerrada por aprovação CP158; não P7 formal nem confirmação real.

- [experimental/README.md](experimental/README.md) — workspace experimental do Asset PRO.
- [experimental/P0/README.md](experimental/P0/README.md) — P0: Data & Causal Replay Integrity.
- [Síntese — implementação e review offline](experimental/SYNTHESIS/SYNTHESIS_EVIDENCE_OFFLINE_REVIEW.md) — consistência artificial de papéis/conflitos/não compensação 16/16 PASS, etapa técnico-sintética encerrada por continuidade CP156; não P6 formal nem classificação real.
- [Output O1–O6/CSE — implementação e review offline](experimental/OUTPUT/ASSET_OUTPUT_CSE_OFFLINE_REVIEW.md) — representação mínima artificial 12/12 PASS, etapa técnico-sintética encerrada por aprovação CP154; não schema definitivo nem CSE runtime.
- [D4-Core — implementação e review offline](experimental/D4/D4_CORE_LIQUIDITY_OFFLINE_REVIEW.md) — candidato condicional com SLPZ artificial, 20/20 PASS, etapa técnico-sintética encerrada por aprovação CP152, não P5 formal.
- [D2 — implementação e review offline](experimental/D2/D2_STRUCTURAL_LOCATION_OFFLINE_REVIEW.md) — candidato condicional com mapa artificial, 20/20 PASS; etapa técnico-sintética encerrada por aprovação CP150, não P2 formal nem homologação empírica.
- [D5 — implementação e review offline](experimental/D5/D5_PRICE_DYNAMICS_OFFLINE_REVIEW.md) — candidato isolado, 20/20 casos sintéticos PASS, etapa técnico-sintética encerrada por aprovação CP148; não P4 formal nem homologação empírica.
- [D3 — implementação e review offline](experimental/D3/D3_TEMPORAL_PARTICIPATION_OFFLINE_REVIEW.md) — candidato isolado, casos sintéticos 20/20 PASS, etapa técnico-sintética encerrada por aprovação CP146; não P3 formal nem homologação empírica.

Os artefatos em `experimental/` são **WORKING / NON-NORMATIVE** e não alteram automaticamente a metodologia do módulo.

## Conhecimento operacional

- [Asset PRO — Registro vivo de lições aprendidas](../../04-conhecimento/44-licoes-aprendidas/ASSET_PRO_LICOES_APRENDIDAS.md) — consultar antes de repetir um diagnóstico ou procedimento; não substitui os documentos canônicos e checkpoints.
