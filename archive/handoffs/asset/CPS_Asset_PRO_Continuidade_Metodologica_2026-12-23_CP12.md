# CRYPTO PRO SUITE
## Asset PRO — Registro de Continuidade Metodológica

**Data do checkpoint:** 2026-12-23  
**Checkpoint:** CP12  
**Checkpoint anterior:** CP11  
**Status:** documento de continuidade de conversa; **não normativo**  
**Escopo:** Asset PRO — Metodologia Geral  
**Finalidade:** preservar o fechamento formal do DEV de ASSET-P1-D1-001, incluindo Human Review, adjudicação e DEV Candidate Lock, e registrar a transição controlada para VAL.  
**Ponteiro operacional de continuidade:** `archive/handoffs/asset/README.md`

---

# 1. Marco do CP12

Estado formal:

> **P0 = PASS**  
> **P1 Design Freeze = COMPLETE — Revision 03**  
> **P1 Execution Freeze = Original + Revision 01**  
> **P1 formal DEV = COMPLETE**  
> **DEV Human Review = COMPLETE — single-human-reviewer mode**  
> **DEV adjudication = COMPLETE**  
> **DEV Candidate Lock = CREATED — 18 candidates**  
> **VAL = AUTHORIZED SUBJECT TO DEV LOCK VERIFICATION**  
> **HOLDOUT = LOCKED**

# 2. Active execution identity

- Specification: `ASSET-P1-D1-SPEC-REV03`
- Code: `ASSET-P1-D1-CODE-0.1.1`
- Data: `ASSET-P1-DATA-0.2.0`
- Execution Freeze: Original + Revision 01
- Metrics-reference SHA-256: `280dd3554cf567c14dc305c4d6b37be63af4489f168b3763693d2cc3b97cd494`
- Corrected DEV Human Review Manifest SHA-256: `8f71f73088db2d89583c74554ffa4166d54b0376a0ba4ad25404a60c26fa42f4`

# 3. DEV execution completed

Formal DEV completed:
- M3 estimator screen: both `WILDER_ATR` and `MEDIAN_TR` survived;
- all method×timeframe grids completed after operational recovery;
- quantitative proposal: 18 candidates;
- DEV reference bands frozen;
- M3 intrabar diagnostic completed without `P1-REVISE`;
- corrected blinded Human Review package used.

# 4. Human Review and adjudication

The canonical corrected review contains 32/32 cases.

Reviewer mode:

> **SINGLE HUMAN REVIEWER**

Frozen protocol consequence:
- review findings are diagnostic;
- subjective review cannot be sole blocker or sole acceptance basis.

Adjudication outcome:

> **NO DEV CANDIDATE REMOVAL**

Human Review SHA-256:

`34c7ac9dfb0f31aa30f380d8668983761eb9ecb3ed12d68e42508c5cc39bcc9e`

Diagnostic scrutiny flags for VAL include high-density M2 Responsive/Balanced behavior and omission behavior in selected Conservative profiles. These are not DEV blockers.

# 5. DEV Candidate Lock

Path:

`03-componentes/24-asset/experimental/P1/P1_DEV_CANDIDATE_LOCK.json`

Locked candidates:

`18`

Payload SHA-256:

`39a664062ffed6414e517ea0146fc2d2e95cf89eecef70bb996306988bb0b01a`

# 6. Gate state

VAL may consume **only** the 18 DEV-locked candidates.

VAL must:
1. verify DEV Candidate Lock identity and payload hash;
2. run only locked candidates;
3. compare against frozen DEV reference bands;
4. generate blinded VAL Human Review using locked candidates only;
5. complete/adjudicate review;
6. create VAL Provisional Lock.

Holdout remains inaccessible until a valid VAL Provisional Lock is chained to the DEV lock.

# 7. Ponto exato de retomada

## Etapa 46 — Execução formal VAL do P1/D1

Begin by verifying `P1_DEV_CANDIDATE_LOCK.json`.

Expected payload SHA-256:

`39a664062ffed6414e517ea0146fc2d2e95cf89eecef70bb996306988bb0b01a`

If valid, execute only the locked 18 candidates on VAL using the frozen DEV reference bands.

No candidate addition, parameter change, relabeling or in-place retuning is permitted.

---

**Fim do CP12**
