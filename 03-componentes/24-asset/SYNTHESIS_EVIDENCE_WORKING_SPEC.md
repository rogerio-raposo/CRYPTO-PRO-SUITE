# Asset PRO — Conditional D1–D5 synthesis: semantic evidence and non-compensation contract

**Status:** WORKING / NON-NORMATIVE / CANDIDATE SPECIFICATION / IMPLEMENTED AND TESTED OFFLINE (CP155), CLOSURE PROPOSED.
**Date:** 2027-01-01 (Recife) | Increment 111 | CP154.
**Authority:** owner approved CP153 technical-synthetic output closure and preparation of this documentary package. CP143 class II, preparation for P6, neither P6 formal nor substantive synthesis.
**Scope:** scenario-relative evidence roles, declared conflicts, non-compensation and local abstention with explicitly artificial classifications and premises. No detector, actual Bias/Coherence/Confidence calculation, setup eligibility/confirmation, state machine, CSM calculation, outcomes, implementation, execution, new gate or real data.

## 1. Canonical construct and boundaries

CP04 §7 and CP05 §13: synthesis is hierarchical, scenario-relative and based on semantic evidence roles; no weighted average, majority vote, mandatory score or indicator count. D1 has structural primacy, not unconditional veto. D2 situates the asset, D3 addresses participation/acceptance, D5 describes movement and D4 liquidity/proxies/displacement. Complementary constructs, not interchangeable votes. Technical State, Scenario and Setup Hypothesis are distinct; regime direction, Bias and setup direction not interchangeable. Range tends toward Balanced but may sustain a directional scenario; no automatic implication. Technical Bias horizon-specific (Bullish/Bearish/Balanced/Indeterminate); Scenario Coherence hypothesis-relative (High/Moderate/Low/Indeterminate). CSM contextualizes after Intrinsic Technical State; no reclassification or compensation. Classification precedes Confidence; Confidence is claim-specific, not expected return or multiplier of Bias/Timing/CSM.

CP05 §§3,15–16 retain family-specific Hard Confirmation Gates, simultaneous validity and verifiability, no critical ambiguity, lapse or invalidation. D3 Acceptance mandatory F2, Rejection/Re-Acceptance mandatory F4; D3/D4/D5/CSM not universal hard gates. No new gate, eligibility or lifecycle transition. CP152/153 output contract provides logical O2/O4/O5/O6 semantics; no change to code or final schema. D1-002 formal INCONCLUSIVE, new round deferred and no lock; D2/D3/D5/D4 80/80 isolated synthetic cases, output representation 12/12, no empirical validation or real asset evidence. P0 PASS is not analytic validity. Formal order preserved D1→D2→D3→D5→D4 then synthesis; P7–P11 pending. Here P6 is the synthesis pilot, not the homonymous D1 Regime Evidence parameter group in CP05.

## 2. Conditional input envelope

One expressly synthetic snapshot, one instrument/canonical market, units, venue/type, timeframe/horizon, source-regime, dataset/data version, island, operation, as_of and assessment time, method/profile and immutable evidence references. Finalized observations by cutoff, detection/availability <= assessment; provenance and quality explicit. No future/incomplete evidence, source/timeframe pooling; first profile one lane/horizon, no cross-timeframe equivalence. Separate data sufficiency per dimension/class and method validation (CP152); trusted fixture status declarations, not computed. Unknown, unavailable or contested evidence cannot be treated as supportive, hostile or neutral by default; Indeterminate distinct from not evaluated; optional absence not a missing hard prerequisite unless required for that claim/family.

Evidence: immutable evidence_id/revision, dimension D1/D2/D3/D5/D4 or CSM_CONTEXT, meaning/predicate, scope, evidence class Observed/Derived/Proxy/Model-Estimated where applicable, source/parent lineage, provenance, observation/detection, validity_from/until, availability, admissibility/verification, sufficiency, explicit synthetic marker. No threshold, confidence, probability or inferred independence. Same evidence may have different roles across scenarios. Reject duplicate/conflicting revisions in same as-of scope. Adapter hides future fixtures before consumer; improperly admitted future input rejected. Expiry/gap/source or scope change invalidates affected proof, no repair or retroactive state change. Per-snapshot unit, no lifecycle/persistence or actual replay needed; original P0 canonical JSON/hash for deterministic test if approved.

Scenario supplied: immutable scenario_id, direction UP/DOWN or explicitly TWO_SIDED as fixture scenario type (not Bias), horizon, premise IDs, role bindings, competing scenario IDs, explicitly required evidence/applicability, supplied claim classifications and dependencies, optional family/gates. No scenario generation or inference from dimension/sign/proximity. Distinguish absent collection and evaluated empty as CP152, never emit No Active Setup here. Intrinsic claim, scenario claim and setup different; one may be unavailable while other evaluable. No consensus default. Intrinsic horizon Bias may be represented as common supplied claim referenced by scenarios, reject inconsistent definitions; never aggregate scenario directions.

## 3. Role semantics and lineage

| Role (CP05) | Candidate meaning and consequence |
|---|---|
| Premise-Defining | identifies specific structural premise; unverifiable premise not supplied by supporting evidence |
| Gate Evidence | linked to named gate in this scenario/family and verification; only mapped admissible basis supports supplied gate assertion |
| Supporting | enriches hypothesis; cannot establish missing premise or satisfy hard gate by quantity |
| Opposing | evidence contrary to hypothesis; preserve, not automatic invalidation |
| Contextual | interpretive context; cannot replace intrinsic prerequisite or override state |

Role explicit per (scenario, evidence revision, claim/predicate/gate reference as applicable); no ranking by dimension. Multiple distinct roles for separate claims/gates allowed; exact duplicate bindings rejected. D1 structural primacy does not allow it to replace mandatory D3 Acceptance in F2 or Rejection/Re-Acceptance in F4. D3/D4/D5 primitives do not themselves prove acceptance, structural shift or strength. CSM_CONTEXT only Contextual for intrinsic synthesis. Supporting/Opposing/Contextual cannot act as Gate Evidence without explicit mapped role. Shared raw observation, derivations, overlapping proxies preserve lineage; no independent corroboration by count. Parent IDs explicit; require supplied parent references and reject cycles/mismatches in simple fixture unit, not a generalized evidence graph. Unknown independence remains unknown.

## 4. Conflict declarations and local non-compensation

CP05 classes remain; operational meanings below are candidate illustrations, not new calibrated classifiers. Fixtures declare conflicts, not detected from prices.

- CFT-1 Compatible Tension: evidence with different compatible functions (e.g. broader directional structure and temporarily opposing movement). Preserve both; no automatic downgrade.
- CFT-2 Material Tension: potentially important opposing evidence (e.g. limited room despite supportive movement); record affected claims and declared disposition. No automatic Low. If decisive predicate externally unverifiable, withhold affected claim, not blanket all dimensions.
- CFT-3 Critical Contradiction: supplied contradiction of necessary premise or gate in identified scope. Unresolved decisive contradiction blocks dependent substantive classification. Valid supplied NOT SATISFIED retained as negative predicate, not market Invalidated; otherwise unresolved verification -> indeterminate. No winner by count or hierarchy.
- CFT-4 Epistemic Conflict: incompatibility, ambiguity, source, time or quality uncertainty affecting claim/gate. Unresolved decisive conflict prevents admission of affected claim/gate, not market direction or false premise. No automatic conflict from missing optional data.

Record conflict_id/type, scenario, known evidence/role references, affected predicate/gate/claim IDs, declared decisive scope, RESOLVED/UNRESOLVED and reason/evidence supporting supplied resolution. No autonomous adjudication. Reject unknown/duplicate conflicting references, no inference from count. Unresolved decisive CFT-3/CFT-4 prevent positive admissibility of dependent claim/gate. Supplied authoritative verified NOT SATISFIED may remain negative if its basis is independently verifiable despite conflict; otherwise indeterminate. For CFT-2 block only when external fixture explicitly declares decisive unverifiability; not by type alone. Resolution requires supplied new snapshot/evidence, not later favorable direction. Competitors can conflict without deciding winner.

## 5. Local consistency check, not confirmation

### 5.1 Premises and claims

Fixture supplies premise predicate status SATISFIED / NOT SATISFIED / INDETERMINATE (artificial values, not new D1 or lifecycle categories), scenario, required flag, linked evidence roles, as_of/validity, verification. Required declaration explicit; absent declaration not vacuous success. Missing/expired/unverified decisive evidence => local unavailable; valid explicit NOT SATISFIED => negative observation, not market invalidation. No cross-role substitution.

Each supplied Bias/Coherence/Intrinsic claim has original CP05 labels where applicable, horizon, declared dependencies (required predicates/evidence and conflicts), availability and supplied confidence separately. No category generated. Candidate local check dispositions: SUPPLIED_CLASSIFICATION_RETAINED; WITHHELD_DEPENDENCY_UNAVAILABLE; WITHHELD_DECISIVE_CONTRADICTION; WITHHELD_PREMISE_NOT_SATISFIED; NOT_EVALUATED. These are candidate representation diagnostics, not market or Data Sufficiency states. Raw supplied value always preserved in synthetic diagnostic; admitted value null when blocked. Explicit supplied Indeterminate may be retained as epistemic assessment with limitations even when dependent evidence missing, not positive result. Any substantive label including Balanced/Low withheld when necessary evidence absent; no absence-to-neutral. A substantive claim without declared required dependencies not admitted. Ordinary nondecisive tension does not mechanically lower coherence. Bias common intrinsic claim referenced by scenario, not substitute setup direction. If both missing dependencies and decisive contradiction/negative predicate, preserve all reasons; candidate deterministic display priority contradiction, valid negative predicate, unavailable proof, without discarding other reasons or deciding market truth.

### 5.2 Existing Hard Gates (reference only)

If supplied, bind to CP05 §§3,16 names, no new family/threshold or eligibility. Candidate identifiers preserve those existing gates:

| Family | Required gate names |
|---|---|
| F1 Trend Continuation | Trend Integrity Preserved; Valid Continuation Location; Directional Resumption |
| F2 Structural Breakout | Valid Structure; PCSB; Acceptance Outside Structure (D3 Acceptance) |
| F3 Structural Reversal | Prior Structure Lost; Transition Resolved; Opposite Structure Established |
| F4 Range Rotation | Range Remains Valid; Relevant Extreme Interaction; Rejection or Re-Acceptance Inside Range (D3) |

Records carry declared SATISFIED, NOT SATISFIED or INDETERMINATE, State/Event/Persistence type, evidence IDs, applicable validity and verification, explicit decisive dependencies. Missing expected gate unresolved; scenario-only no family -> NOT_EVALUATED, no vacuous PASS. Unexpected hard gate name rejected pending explicitly approved change, not extra gate. Supplied SATISFIED only admitted as conditional assertion when required Gate Evidence exists, mapped and verified. F2/F4 specific required D3 basis explicitly linked, not inferred from D4 sweep, D5 displacement, D1 breach. This does not prove actual D3 event. Expiry/unavailable/critical ambiguity -> effective check INDETERMINATE while retaining declared assertion; verified NOT SATISFIED preserved, unverifiable negative unresolved. Optional DEGRADED does not automatically block; decisive degraded verification depends on explicit verifier declaration. Simultaneous validity at assessment, inclusive start/exclusive end candidate convention; no union of past windows or derivation of confirmation time. No new confirmation, hidden applicability or invalidation rule.

Gate-set diagnostic:
- HAS_NOT_SATISFIED: at least one verified supplied NOT SATISFIED; retain unresolved others.
- HAS_INDETERMINATE: no verified negative but missing/expired/unverified/unresolved required gate.
- ALL_SUPPLIED_REQUIRED_GATES_SATISFIED: all names supplied, verified and applicable simultaneously; conditional representation consistency only, not proof of actual eligibility, absence of invalidation/lapse/unknown ambiguity, confirmation or valid market evidence. Do not create Setup ID or Confirmed state/event.
- NOT_EVALUATED: scenario-only.
No hard condition repaired by soft evidence, CSM, Confidence, D1 primacy, D5 strength or count. A negative gate or premise is not by itself Invalidated. No compensation across competitors.

## 6. Output and integration

Preserve snapshot scope/profile/fixture marker, evidence registry/roles/lineage, conflict records/targets, scenarios/competitor refs, declared premise/gate states versus local verified availability, gate-set diagnostic, supplied/admitted claim value and reasons, limitations/confidence references. Keep intrinsic vs context separate. Claim-specific supplied C0 cannot support substantive admitted claim per CP05/CP152 (no calculated scale or threshold). Confidence otherwise not a gate modifier. No vote/score/probability, no new intrinsic Bias/Coherence/CSM alignment/Relative Strength or setup/lifecycle calculation; absent optional data not negative. No actual global SUFFICIENT or CSE runtime. O2/O4/O6 future synthetic representation aligned CP152; do not change existing output unit. Canonical unordered sorting, no future IDs/hashes, immutable previous snapshots, fail closed malformed inputs, no silent correction; no production storage or new platform.

## 7. Original CP154 planned synthetic cases

Sixteen focused artificial checks, variants under same IDs, no actual price dataset. Test conditional consistency only, not classification efficacy.

| Case | Fixture / contrast | Expected |
|---|---|---|
| T01 | explicit premise/gate/support/opposition/context roles, supplied Bias/Coherence | preserve roles/IDs and supplied labels; no inferred classification/score |
| T02 | same evidence revision Supporting A/Opposing B, common intrinsic claim ref | preserve both scenarios, reject conflicting definitions, no winner |
| T03 | D1 directional premise vs opposing D5, CFT-1 | both retained, no automatic veto/coherence downgrade |
| T04 | CFT-2 limited room vs participation; variant decisive predicate externally unverifiable | preserve tension, withhold affected claim only if unverifiable, not automatic Low |
| T05 | unresolved decisive CFT-3 necessary premise, supplied substantive coherence; valid explicit negative variant | withhold affected claim, retain supplied value/reasons, no invalidation |
| T06 | decisive unresolved CFT-4 on one gate/claim, independent other | affected indeterminate/withheld; independent retained, no direction inference |
| T07 | missing required premise vs verified negative; optional VP/Observed absent | unavailable vs negative distinct, optional not opposition, no Balanced/No Setup |
| T08 | F1 verified NOT SATISFIED with many soft supports/context; D3 absent optional | non-compensation, D3 not universal, negative preserved |
| T09 | F2 PCSB/Valid Structure supplied, missing Acceptance; D4 sweep/D5 displacement/D1 strength; satisfied label lacks D3 variant | HAS_INDETERMINATE, no substitution |
| T10 | F4 Rejection/Re-Acceptance with D3, other verified negative vs all aligned verified | negative retained or all-supplied diagnostic; never Confirmed/setup |
| T11 | F3 expiry/disjoint windows; decisive DEGRADED unverified vs optional degrade | indeterminate only where necessary, no historical union |
| T12 | no family/scenario, explicit Indeterminate vs no classification/dependencies | not evaluated, no vacuous pass or assumed label |
| T13 | favorable/adverse CSM and high Confidence vs failed intrinsic gate, supplied C0 variant | no reclassification/compensation; C0 no substantive claim |
| T14 | two derivatives of same source/proxy, lineage cycle/duplicate/foreign scope | preserve lineage, reject invalid references, no independent vote |
| T15 | future/incomplete/expired evidence, gap/source/horizon mismatch, future conflict references | future hidden/reject improper input, relevant unavailable; no bridging |
| T16 | shuffled/repeated canonical snapshot, competing F2/F4 or F1/F3, later supplied resolution | deterministic, previous unchanged; resolution externally declared, no election |

## 8. Decisions for review and remaining dependencies

New engineering proposals: explicit scenario/claim/gate dependencies and supplied conflict targets/decisiveness, local check dispositions, validity at assessment and declared/admitted distinction. They do not settle actual role assignment, conflict detection/materiality, real intrinsic state/Bias/Coherence, Confidence, empirically valid gates, CSM, lifecycle or actual sufficiency. No new gate, score, family amendment or outcome inference. CP143 and D1 deferred preserved. If approved, implement only minimal offline conditional checks T01–T16, no real synthesis engine or P6 formal. Avoid elaborate inference engine on artificial classifications; preserve scope. No resources, workflow, acquisition, API, cost or production output.

## 9. Sources

- [CP04](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-10-01_CP04.md) §7, [CP05](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-10-02_CP05.md) §§3–6,13–17, [CP143](../../04-conhecimento/44-licoes-aprendidas/ASSET_PRO_PLANO_CONTINUIDADE_SEM_HOMOLOGACAO_D1_CP143.md), [CP153](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2027-01-01_CP153.md).
- [Data Sufficiency Gate](DATA_SUFFICIENCY_GATE.md) §§4,15–18, [Output candidate](ASSET_OUTPUT_CSE_CONTRACT_WORKING_SPEC.md), [P0 replay](experimental/P0/P0_REPLAY_SPECIFICATION.md).

## 10. Implementation record — CP155
Owner approved isolated implementation and execution. [Offline review](experimental/SYNTHESIS/SYNTHESIS_EVIDENCE_OFFLINE_REVIEW.md): 16/16 PASS final source, P0 canonical JSON/hash unchanged. Earlier proposed cases retained; only synthetic semantic consistency, not actual synthesis, P6 formal, gate evaluation or empirical validation. Technical-synthetic closure proposed and dependencies remain.
