# Asset PRO — Setup Hypothesis & Lifecycle conditional working specification
**Status:** WORKING / NON-NORMATIVE / DOCUMENTARY CANDIDATE — CP156, increment 113, 2027-01-01 (Recife).
**Scope:** CP143 class II, conditional artificial input only. Owner instructed continuation after CP155 and progress report; isolated synthesis stage closed, not P6 formal. No implementation or tests executed by this increment.

## 1. Purpose and boundary
Represent the identity and historical consistency of an externally supplied Setup Hypothesis and its lifecycle records, without deciding whether a market actually offers a setup. Reuse P0 canonical serialization/hash and the existing Output O5 and synthesis contracts as references. The future harness must not create a setup detector, select a family, assign events from candles, infer eligibility, compute Confidence, CSM, Technical Room, Timing or data sufficiency, or transition a real setup. An artificial Confirmed record is a fixture label, never a real confirmation. No production or CSE output, new gate, threshold, state, parameter, database, workflow, acquisition, D1 retuning or formal P7.

## 2. Identity and snapshot contract
Minimal candidate representation, not final schema:
- scope: supplied asset/canonical market, Horizon, source/island identity, observation cut, Method Version; references are opaque, visible at the cut and from a compatible scope, not assertions of market validity.
- Setup ID unique, immutable, supplied by fixture; Family (F1–F4), Direction, Horizon fixed. Preserve Structural Premise, Origin Scenario ID, Confirmation Specification, Invalidation Specification, Validity Rule, Resolution Rule as the original referenced hypothesis; do not rewrite it to rescue a failed hypothesis. Method Version recorded, no silent version substitution.
- Snapshot: Setup ID, lifecycle label, Timing, Technical Room, CSM, Confidence, Evidence Links; these are supplied references/metadata, not calculated values. Assessment Suspended is an orthogonal meta-state; Indeterminate describes epistemic availability, never a lifecycle label. Preserve missing/unverifiable vs negative; no default neutral/zero. No Setup means absence of object, not an ID or lifecycle label. No Active Setup and Indeterminate remain legitimate separate output semantics, not an inference from missing input.
- An origin and evidence reference must not be future-visible, foreign or assigned to another incompatible setup/scenario. Shared evidence is not independent merely because it is referenced by two hypotheses. Competing F2/F4 and F1/F3 hypotheses retain distinct identities; no automatic winner.
- Initial historical records may be externally supplied only within the fixture with their declared antecedents. Do not invent a transition graph beyond what CP05 defines; unsupported transition pairs are outside the focused harness, not new methodological prohibitions. A new opportunity/new family/direction/horizon requires a new ID; do not recycle IDs, including terminal ones.

## 3. Existing family requirements (CP05 §§3,16)
| Family | Eligibility (supplied, not detected) | Hard gates (all simultaneous) |
|---|---|---|
| F1 Trend Continuation | D1 Trend, direction, not Broken, plausible D2 region | Trend Integrity Preserved; Valid Continuation Location; Directional Resumption |
| F2 Structural Breakout | Valid containment, boundary, direction | Valid Structure; PCSB; Acceptance Outside Structure (D3) |
| F3 Structural Reversal | Prior directional structure, deterioration/counter-structural evidence | Prior Structure Lost; Transition Resolved; Opposite Structure Established |
| F4 Range Rotation | Valid Range, relevant extreme interaction, rotation direction | Range Remains Valid; Relevant Extreme Interaction; Rejection or Re-Acceptance Inside Range (D3) |

Developing predicates and terminal conditions remain as CP05 §16; do not substitute a generic D1 breach for PCSB or Acceptance; D3/D4 are not universal F1 gates, D5/CSM are not universal hard gates. Gate state is SATISFIED / NOT SATISFIED / INDETERMINATE, distinct from lifecycle. Soft evidence and Confidence cannot substitute. Reuse synthesis evidence admissibility as a supplied reference, not proof of actual gate truth. No universal additional gate. DEGRADED blocks only when decisive evidence is affected; temporal ambiguity may make a gate INDETERMINATE.

## 4. Lifecycle and event record
CP05 §§3–4,15–16 states: Watch, Developing, Confirmed, Extended, Lapsed, Invalidated, Resolved. Terminal: Lapsed, Invalidated, Resolved.
- Developing → Confirmed requires all applicable hard gates SATISFIED simultaneously, still valid, epistemically verifiable, without invalidation, lapse or unresolved critical ambiguity. Confirmation Evidence Window and Confirmation Event (first instant last required gate becomes satisfied while others remain valid) are distinct; supply window/event and causal history in fixtures; no derivation or quantitative window in this package. A list of satisfied gate labels alone does not establish confirmation. Validate consistency only of the supplied artificial record; absent prerequisite/chronology is unavailable or inconsistent, not evidence of actual rejection.
- Lapsed only from Watch/Developing (loss of relevance without explicit falsification); Resolved only after confirmation (technical function fulfilled, not financial success). Invalidated is distinct from lapse/resolution; requires declared evidence of falsification of the specific premise. No terminal state may return to active state or be reused.
- Confirmed → Extended iff supplied evidence says thesis still valid and timing/location/room materially deteriorated. Irreversible for same ID; improved location is a new opportunity/new ID, not Extended → Confirmed. Timing Quality remains Favorable/Acceptable/Degraded/Indeterminate; setup freshness distinct from data freshness. No timing threshold, target, stop, P&L or risk decision.
- Proposed record envelope for test fixtures: event_id, setup_id, previous_event_id, from_state, to_state, event_time, available_at, observation_cut, evidence_refs, reason_ref, method_version, artificial flag. Initial snapshot may reference a supplied origin record. Time ordering: event_time <= available_at <= cut for eligible history; causal antecedents visible, chronological sequence explicit, no implicit tie-breaking when conflicting events share time. Setup and scope binding mandatory; duplicate or disconnected events inconsistent, terminal histories nonextendable. Later evidence cannot mutate prior snapshot or retroactively relabel it; later record appended, prior cut remains identical. Snapshot and transition log complementary, replay supplied events only as a consistency check, no market replay required. Missing event does not imply No Setup. No adjudication of conflict/precedence or new lifecycle transition invented.
- Candidate diagnostics in harness only: consistent supplied record / inconsistent supplied record / insufficient or unverifiable input, not new Asset states. No generated Confirmed, no lifecycle engine, no output promotion. Validate explicit provided event against restrictions; if not specified by CP05, return out-of-scope diagnostic rather than add a rule.

## 5. Focused artificial acceptance cases (proposed, not executed)
All fixture inputs explicitly labelled artificial, no real candle, no hidden input, no database or network. Each assertion is conditional on supplied premises, not empirical validity. One isolated Python stdlib unit + focused tests, reuse existing canonical helper unchanged; no broad regressions if untouched.

| ID | Fixture | Expected diagnostic |
|---|---|---|
| T01 | immutable ID, family/direction/horizon, origin/method refs, visible snapshot | consistent supplied representation, no generated state |
| T02 | reuse ID for changed family, direction or horizon; new ID with separate origin | first inconsistent; new explicit identity separate |
| T03 | No Setup absent object; Indeterminate or Suspended supplied with existing identity | no fictitious lifecycle state/ID; metadata distinct |
| T04 | F1 with hard gates and no optional D3; negative mandatory predicate despite soft evidence | no extra gate; negative blocks supplied confirmation |
| T05 | F2 PCSB, missing/negative D3 Acceptance, or contradictory Breach-only evidence | confirmation record not verified; cannot substitute |
| T06 | F3 prior/lost, transition, opposite structure all supplied vs missing transition | first conditionally consistent if complete; second unavailable |
| T07 | F4 D3 Rejection/Re-Acceptance unavailable vs supplied; F2 and F4 compete | no substitute; preserve competitors, no winner |
| T08 | Developing with all gates simultaneous and valid, supplied confirmation event/window, no invalidation/lapse/ambiguity | artificial record consistency only; no real confirmation generated |
| T09 | expired gate, non-overlapping satisfaction, missing window, future or ambiguous event time | no valid supplied confirmation; retain distinct missing vs inconsistent |
| T10 | decisive degradation vs optional degradation; Confidence/CSM cannot compensate | decisive unavailable blocks; optional alone not automatic block |
| T11 | Watch/Developing → Lapsed vs Confirmed → Lapsed | first candidate consistent with explicit lapse evidence; latter inconsistent |
| T12 | post-confirmation → Resolved vs pre-confirmation → Resolved; no financial outcome | distinguish terminal, reject pre-confirmation |
| T13 | Confirmed → Extended supplied deteriorated timing/thesis valid; reverse same ID; new opportunity | first conditional; reverse inconsistent; separate new ID |
| T14 | Invalidated/Resolved/Lapsed terminal with attempted continuation or reused ID | reject mutation/reuse, preserve prior record |
| T15 | duplicate event, disconnected predecessor, wrong identity, future availability, time collision with ambiguous precedence | reject malformed or mark unverifiable; no inferred order |
| T16 | earlier cut and later appended record, canonical input order variation, missing history | earlier snapshot/hash unchanged, chronological consistency only; missing history not No Setup |

## 6. Exit and dependencies
Documentary review only. Owner approval required before focused offline implementation and T01–T16 execution. No need to repeat P0 or earlier 108 checks without change; verify unchanged shared helper if reused. Actual eligibility, family classification, gate computation, window/persistence and quantitative thresholds, lapse/resolution criteria, invalidation tolerance, opportunity detection, timing/technical room, real event-log assembly and integrated runtime/efficacy remain class III pending D1 and subsequent pilots. P0 PASS; D1-001 CLOSED/P1-REVISE; D1-002 INCONCLUSIVE and deferred; no lock, VAL/HOLDOUT, formal P6/P7, gates/OES, DF-QA-001 and BL-ROT-001 unchanged.

Sources: [CP05 §§3–4,6,15–17,20–21](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-10-02_CP05.md), [CP143 plan](../../04-conhecimento/44-licoes-aprendidas/ASSET_PRO_PLANO_CONTINUIDADE_SEM_HOMOLOGACAO_D1_CP143.md), [CP155](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2027-01-01_CP155.md), [synthesis review](experimental/SYNTHESIS/SYNTHESIS_EVIDENCE_OFFLINE_REVIEW.md), [Output O1–O6](ASSET_OUTPUT_CSE_CONTRACT_WORKING_SPEC.md).
