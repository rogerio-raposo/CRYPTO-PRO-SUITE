# Asset PRO — D5: independent price-dynamics primitives
**Status:** WORKING / NON-NORMATIVE / CANDIDATE SPECIFICATION / NOT IMPLEMENTED
**Date:** 2027-01-01 (Recife) | Increment 103 | CP146.
**Scope:** isolated preparatory primitives only; not formal P4, Experiment Manifest, Design Freeze, parameter selection or integrated D5 classification.
Owner approved closure of the D3 Temporal Participation isolated technical-synthetic increment CP145 and preparation of this documentary package. Implementation, test execution, empirical profiling and acquisition require subsequent scope approval.

## 1. Construct and unchanged boundaries

D5 asks how intense, persistent and evolving the directional movement of price is (CP04/05). Existing subcomponents M1 Impulse, M2 Persistence, M3 Efficiency, M4 Evolution and intended outputs Direction, Strength, Persistence, Efficiency and Evolution remain intact. This proposal materializes *only* independent numerical observables for M1/M3 and supporting primitives. A directional displacement is not D1 trend or regime; efficiency is descriptive, duration is not persistence, deceleration is not reversal, and a divergence is not a trigger. No D1 swing or leg detection, no D2/D3 acceptance/reference, no D4 displacement object, no structural event, no Strength/Persistence/Evolution class, no indicator vote, score, confidence update, setup, or recommendation. Structural-leg comparison remains priority in formal D5. Fixed-window observations here are not structural legs. No RSI, MACD, moving-average evidence, or addition of correlated transforms as independent corroboration. No adaptive parameter choice from D1 results.

## 2. Input and continuity

Use the same canonical structural OHLC series ordinarily selected for D1, not a different market chosen for apparent momentum. Canonical Market Policy §20; Market Data Requirements §§5,10,13; Data Sufficiency Gate §§9,12,14,17. Independent of *detector selection*, not of canonical price identity or quality. Existing P0 causal replay and validation contract applies. Finalized complete candles visible only at interval_end_us <= replay timestamp; UTC half-open intervals; validated positive, finite exact decimal OHLC, H >= max(O,C), L <= min(O,C), H >= L; no future candle, no partial bucket, no duplicate, ordering repair or silent fill. Origin, venue, instrument, base/quote price unit, market type, timeframe duration/boundaries, dataset/data version, source-regime/segment, island, evidence reference, quality/admissibility flags and experiment/method/code/profile identity must be explicit. Same identity/lane for the entire observation. Independent timeframe lanes, no synthetic multivenue pooling or fallback. Mark source/regime change and reset; new admissible candle may initialize the lane. Upstream material OHLC invalidity is blocking (fail closed before mutation under P0; after authoritative reconciliation and a new eligible island, start fresh, never bridge). Nonblocking legitimate extreme observations remain, flags preserved. Unresolved material price anomaly must not enter calculation. A volume-only defect does not itself invalidate D5 OHLC: propagate upstream flags and respect P0 blockers, do not consume D3 state or volume. No additional data collection.

Candidate reset semantics:
- gap, explicit analysis-island or compatible sequential identity/source boundary: clear local OHLC/TR window; first valid complete observation starts new warm-up. Do not carry D1/D3 or other lane state.
- incomplete/not-yet-visible observation: no emission or mutation. Duplicate, overlapping, non-monotonic timestamp, ambiguous identity, misalignment or upstream blocker: fail closed; no normal result, no mutation; reconcile upstream. No hidden corrections.
- Prefix can initialize only from earlier permitted same-island data in a future authorized experiment; current tests synthetic. Continuous/restart equal under same identities. P0 original replay, canonical serialization and position/dataset checks reused; consumer verifies exact state/profile identity and chronology. No replacement P0 or new gates.

## 3. Proposed independent observables

Define a fixed trailing movement horizon of N completed candle-to-candle transitions, N >= 2 candidate technical domain. Current end candle index t, anchor a=t-N. Need N+1 contiguous closes for movement. C_a is an *arithmetic anchor*, not a swing or setup anchor; window defined by profile/time only. W >= 3 candidate technical domain is independent volatility window length. Productive N/W or sensitivity grid by timeframe remain open. Synthetic N=3 and W=3, even W=4 only for tests. Never shorten these windows on missing data.

### 3.1 Displacement, direction and rate

D = C_t - C_a (signed displacement, quote units per base unit).
M = |D| (absolute magnitude, price units).
R = D / C_a (signed dimensionless price change); retain exact raw inputs; 100*R percent only for display. No log assumption or compounding across windows.
Rate = R/N (dimensionless per candle, arithmetic average displacement relative to original anchor per bar, not average of successive returns, instantaneous velocity or annualized return). Optional elapsed-time metadata N*duration; no speed comparison across timeframes merely by using per-bar rate. Direction = UP if D>0, DOWN if D<0, FLAT if D=0: fixed-window sign only; FLAT is not market range or neutral market. Direction available independently of volatility.

Magnitude != rate: same displacement over longer horizon means same magnitude but smaller average rate. No persistence inference from consecutive candles or rate alone. No predictive return or directional recommendation.

### 3.2 Volatility primitive and impulse normalization

For each eligible completed observation i with adjacent prior close C_(i-1), use the existing standard True Range:
TR_i = max(H_i-L_i, |H_i-C_(i-1)|, |L_i-C_(i-1)|), nonnegative exact price units.
Reuse formula from P1 Method Specifications §4 (Wilder ATR and Median True Range estimators). At the first candle of any island, **propose no TR** (prior close unavailable); do not substitute H-L as complete TR for this profile or cross a missing boundary. This is an explicit D5 candidate choice, not a D1 rule change. Legitimate price jumps between adjacent candles enter TR; actual data gaps do not become TR observations.

Candidate scale B_a = median(TR_(a-W+1), ..., TR_a), W eligible consecutive observed TRs ending at anchor a. Anchor candle is already finalized before the movement starts. Strictly separate from movement transitions a+1..t. At least W+N+1 contiguous candles required for full anchor baseline using prior close at a-W; exactly W TRs, never current movement TR or future data. Freeze baseline associated with that anchor/window so subsequent bars cannot revise its emitted output. Rolling outputs at new t use their own causal anchor; overlapping windows are dependent. This baseline is *typical single-candle range at the same timeframe*, not expected N-bar return or a statistical standard deviation. Optional contemporaneous TR_t descriptive only (not a substitute for B_a).

Recommendation: Median True Range (MTR) as robust initial candidate against isolated extreme historical ranges, aligned with the existing P1 E2 candidate but **not** selecting M3 D1 estimator, grid, ATR14 or any cross-dimension universal volatility. Wilder ATR is an admitted historical candidate E1; no recursions, warm-up or tuning imported from D1 into this first isolated profile. Compare median with simple arithmetic mean on identical pre-anchor TRs only in diagnostic synthetic case; Wilder may be tested prospectively if evidence justifies it. Median can lag regime changes, be zero in sparse/flat market, and suppress magnitude of isolated historical shocks in the reference. Retain observed shocks for all other applicable measurements. No clipping, epsilon, floor or outlier deletion.

If B_a>0, normalized impulse magnitude I = M/B_a (nonnegative, expressed in units of typical baseline candle range; retain direction separately). B_a/C_a optional dimensionless anchor volatility fraction for transparent relative-scale interpretation. No sqrt(N) adjustment or annualization: not a z-score or realized-volatility estimator; comparison valid descriptively under aligned N, W, timeframe, market definition, estimator and units. Across assets only scale invariance and compatible profile, not empirical comparability or equal risk; across timeframes/windows require separate future evaluation, no pooling. If B_a=0, report valid B_a=0, no I even if M=0; no division by zero, no fallback. If baseline warm-up insufficient, B_a and I unavailable while displacement/efficiency may already be available. TR missing for first island candle is not zero.

### 3.3 Directional efficiency

Path P = sum_(j=a+1..t) |C_j - C_(j-1)|, close-to-close path length in price units. Efficiency E = M/P for P>0, exact range [0,1] (triangle inequality), else null (ZERO_PATH), with P=0 requiring M=0. No tick/intrabar path inference, candle range not a path proxy. Same endpoints with more reversals increases path and may reduce E; monotone nonconstant closes give E=1 irrespective of up or down direction. Net flat with oscillation gives E=0, not missing. Stationary close path gives null efficiency even if intrabar ranges exist. Efficiency does not establish economic quality, persistence, strength, trend, acceptance, or liquidity, and is not probabilistic. Same source inputs mean correlated measures, not independent evidence.

## 4. Output and arithmetic

One finalized observation per usable complete candle, preserving profile, identity, open/end, detection time, island/local segment, anchor/end timestamps if window available, N, W, source quality/provenance, count of available contiguous observations, reset causes. Fields: C_a, C_t, D, M, R, Rate, Direction, TR_t, B_a, B_a/C_a, I, P, E. Distinguish local reasons by field group (MOVEMENT_WARMUP, TR_NO_PREV_CLOSE, BASELINE_WARMUP, ZERO_BASELINE, ZERO_PATH, OK) rather than a single gate: movement can be available without impulse or efficiency; multiple abstentions may coexist; no global Data Sufficiency or D5 output inferred. Direction null before movement warm-up, no neutral default. If movement available but baseline missing, P/E derived independently. No output from P0-blocked observation (upstream failure). On gap/reset emit warm-up from new valid data, no bridging.

Finite decimal input and exact rational arithmetic for addition/subtraction, absolute value, even/odd median, path and ratios. Decimal canonical plain string (no exponent, no binary float, no NaN/Infinity) for exact terminating prices/ranges/path/magnitudes; rational ratios render 12 fractional decimal places nearest half-even with raw numerator/denominator retained or reconstructible from exact fields (R=D/C_a; Rate=D/(C_a*N); B_a/C_a; I=M/B_a; E=M/P). Compare exact numerator/sign, never rounded display zero; valid tiny nonzero difference not flat. Negative zero canonicalized to zero, no forced rounding of raw amounts. Null means unavailable with reason, zero means observed result. Snapshot persists W+N+1 bounded keyed prior candles or equivalent exact TR/close history, lane/profile and P0 envelope position/hash/digest, last finalized observation and detection boundary, quality/reset/provenance. Reproducible immutable emitted outputs and resume at verified next input; identity/profile/dataset mismatch fail closed. Use P0 canonical serializer; no new database or runtime.

## 5. Deterministic synthetic acceptance cases (proposed, not executed)

Notation: N=W=3 unless stated. Default predecessor C0=100, anchor C3=100; C1=C2=100, OHLC prior ranges H=101,L=99,O=C=100 through C3: TR1..3=2,2,2 (first C0 has no TR). Current movement closes after anchor C4,C5,C6; for these valid OHLC may be open=prior close, H=max(O,C)+1, L=min(O,C)-1 unless a test explicitly sets another valid range. Expected numbers mathematical; display rules §4. Data fictional; no thresholds.

| Case | Fixture / predicate | Expected |
|---|---|---|
| T01 | C0 then C1..C2 (fewer than N transitions) | Direction/D/M/R/Rate/P/E/I unavailable; TR0 null, TR1=2; no partial window |
| T02 | C3 anchor of first N-transition movement from C0; all 100 | D=0, FLAT, M=0, R=0, Rate=0, P=0, E null ZERO_PATH; pre-anchor B/I unavailable |
| T03 | movement closes 102,104,106 | D=6, M=6, R=0.06, Rate=0.02, UP, B=2, I=3, P=6, E=1 |
| T04 | 98,96,94 | D=-6, M=6, R=-0.06, Rate=-0.02, DOWN, B=2, I=3, P=6, E=1 |
| T05 | 104,102,106 | D=6, B=2, I=3, P=10, E=0.6; same endpoints and impulse but lower efficiency than T03 |
| T06 | 102,98,100 | D=0, FLAT, P=8, E=0, B=2, I=0; not ZERO_PATH |
| T07 | 100,100,100 (intrabar H/L vary) | D=0, M=0, P=0, B=2, I=0; E null ZERO_PATH; no inference on intrabar path |
| T08 | pre-anchor TR1..3=0,0,0 from valid all-100 OHLC; movement 102,104,106; variant flat movement | B=0, I null ZERO_BASELINE; D/P/E as applicable; B/C_a=0; E=1 or null, not imputed |
| T09 | pre-anchor TR1..3=2,2,20 (H=110,L=90 on C3, close=100); 102,104,106 | B=2, I=3; mean comparator=8, mean scaled magnitude=0.75; flagged extreme preserved |
| T10 | pre-anchor TR1..3=2,2,2; movement 120,140,160 | B=2, D=60, I=30, not normalized by movement itself; latest TR descriptive only |
| T11 | multiply every OHLC in T03 by 10 in separate identity fixture | D=60, B=20, path=60; R=0.06, rate=0.02, B/C_a=0.02, I=3, E=1 |
| T12 | N=6,W=3, same anchor/prehistory, movement 101..106 vs T03 | D=6, R=0.06, I=3, E=1; rate=0.01 vs 0.02; no common classification across N |
| T13 | separate W=4,N=3, pre-anchor TR=2,4,6,8 with C=100 (symmetric H/L); movement 102,104,106 | B=5, I=1.2, P=6, E=1; exact even median |
| T14 | pre-anchor adjacent previous C=100, current O=105,H=107,L=104,C=106 | TR=max(3,7,4)=7; legitimate jump without missing candle; prior close not from a previous island |
| T15 | missing interval/new island/explicit gap then valid OHLC; sequential identity/source/unit change separately | new lane warm-up, baseline/efficiency not bridged; first TR null; all outputs only after new full horizons |
| T16 | incomplete/not-yet-visible candle, then finalized same candle | no mutation/output until final; final expected ratio; no future or partial range |
| T17 | duplicate/overlap/nonaligned/unordered timestamp, ambiguous identity, invalid/nonfinite/nonpositive OHLC, impossible H/L, upstream material anomaly | fail closed before mutation, no new normal result; after upstream reconciled new island reset |
| T18 | volume missing but trusted P0 classification permits price-only; nonblocking price anomaly flag with valid OHLC | D5 calculations unchanged, quality flags/evidence retained; upstream blocker still takes precedence |
| T19 | run T03 onward with P0 original replay, repeated and restart after a+1; add future extreme; wrong dataset/profile/identity/offset | prior outputs immutable and canonical byte/hash equal continuous/repeat/restart; mismatch fail closed |
| T20 | C_a=100, B=2, monotone closes 100.000000000000003, 100.000000000000006, 100.00000000000001. Separate exact monotone variants with D=0.00000000005; D=0.00000000015; D=-0.00000000000001 | first D=0.00000000000001, UP; R and I render 0.000000000000 but exact numerator positive, E=1. R half-even tie variants render 0.000000000000 and 0.000000000002. Negative tiny R renders canonical 0.000000000000 while direction DOWN, E=1 |

All cases must assert reasons per primitive, state/provenance and exact timestamps where relevant, not merely numerical results. Additional variants use same case IDs; no need for separate formal gate. Fixtures only; E invariant [0,1] from exact arithmetic, check both directions, gap/restart; independent pure consumer unit only. T17 requires upstream P0 admission contract, can reject invalid explicit OHLC in fixture without redesigning replay or validating market feeds. No D1 execution. No claims of empirical utility.

## 6. Decisions open and proportional next increment

Owner review of candidate choices: close-to-close anchors and normalized displacement vs speed; anchor-frozen median TR scale (prior-close required, independent N/W, no movement leakage); efficiency path and zero/unavailable treatment; fixed identity/timeframe and no cross-profile classification. Actual N/W per horizon, volatility estimator comparison (including Wilder if justified), seasonality/volatility-regime changes, price-feed quality, empirical range/strength, persistence, evolution, structural-leg boundaries, directional divergence, incremental value and integrated P4 validation remain open. Do not choose from D1 DEV or reserved VAL/HOLDOUT; D1 remains deferred. If approved, implement and execute scoped offline unit with 20 synthetic cases, using P0 and prior D3 local state/identity conventions when suitable without changing approved artifacts. No new environments, credentials, network access for tests, formal P4, D1, D3 modification, real market data or Data Feed changes. A unit PASS is not a methodological homologation. Preserve original pilot order D1→D2→D3→D5→D4.

## 7. Sources
- [CP04](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-10-01_CP04.md), [CP05](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2026-10-02_CP05.md) §§7,11,17,20–21; [CP143 independence plan](../../04-conhecimento/44-licoes-aprendidas/ASSET_PRO_PLANO_CONTINUIDADE_SEM_HOMOLOGACAO_D1_CP143.md); [CP145](../../archive/handoffs/asset/CPS_Asset_PRO_Continuidade_Metodologica_2027-01-01_CP145.md).
- [Market Data Requirements](MARKET_DATA_REQUIREMENTS.md) §§5,10,13; [Canonical Market Policy](CANONICAL_MARKET_POLICY.md) §20; [Data Sufficiency Gate](DATA_SUFFICIENCY_GATE.md) §§9,12,14,17.
- [P1 Method Specifications](experimental/P1/P1_METHOD_SPECIFICATIONS.md) §4 E1/E2, §5 and §12 island rules: conceptual TR/median reuse, not P1 parameter or generator promotion. [P0 Replay Specification](experimental/P0/P0_REPLAY_SPECIFICATION.md), [P0 Validation Controls](experimental/P0/P0_VALIDATION_CONTROLS.md); [D3 offline review](experimental/D3/D3_TEMPORAL_PARTICIPATION_OFFLINE_REVIEW.md).
- No new historical reconstruction entry, market corpus or empirical evidence consulted. All numerical fixtures are candidate synthetic specifications only, not run.
