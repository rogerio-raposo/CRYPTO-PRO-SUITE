# CRYPTO PRO SUITE
## Asset PRO — Registro de Continuidade Metodológica

**Data do checkpoint:** 2026-12-23  
**Checkpoint:** CP13  
**Checkpoint anterior:** CP12  
**Status:** documento de continuidade de conversa; **não normativo**  
**Escopo:** Asset PRO — Metodologia Geral  
**Finalidade:** preservar a execução quantitativa formal de VAL de ASSET-P1-D1-001 e o stop point obrigatório antes da Human Review VAL.  
**Ponteiro operacional de continuidade:** `archive/handoffs/asset/README.md`

---

# 1. Marco do CP13

Estado formal:

> **P0 = PASS**  
> **P1 Design Freeze = COMPLETE — Revision 03**  
> **P1 Execution Freeze = Original + Revision 01**  
> **P1 formal DEV = COMPLETE**  
> **DEV Candidate Lock = CREATED — 18 candidates**  
> **P1 formal VAL quantitative = COMPLETE**  
> **VAL Human Review = PENDING**  
> **VAL Provisional Lock = NOT CREATED**  
> **HOLDOUT = LOCKED**

# 2. Frozen identity

- Specification: `ASSET-P1-D1-SPEC-REV03`
- Code: `ASSET-P1-D1-CODE-0.1.1`
- Data: `ASSET-P1-DATA-0.2.0`
- Metrics-reference SHA-256: `280dd3554cf567c14dc305c4d6b37be63af4489f168b3763693d2cc3b97cd494`
- DEV Candidate Lock payload SHA-256: `39a664062ffed6414e517ea0146fc2d2e95cf89eecef70bb996306988bb0b01a`

# 3. Formal VAL execution

GitHub Actions run:

`51402656821`

Conclusion:

> **SUCCESS**

Completed:
- DEV Candidate Lock verification — PASS;
- VAL-01 / VAL-02 frozen dataset rebuild and manifest verification — PASS;
- 8 asset×timeframe cells — PASS;
- deterministic repeated-run checks — PASS;
- frozen DEV reference-band comparisons — COMPLETE;
- blinded VAL Human Review generation — COMPLETE.

No Holdout data was accessed.

# 4. VAL quantitative findings

Hard blockers:

`0`

Single-profile out-of-band observations:

`210`

Pairwise out-of-band observations:

`282`

Recurrent single-profile degradation signals:

`94`

Candidates with at least one recurrent single-profile signal:

`16 / 18`

Candidates without recurrent single-profile signal:
- `M1-TF4H-w2-q0.25-b0-m2`;
- `M3-TF1D-MEDIAN_TR-n10-k2.5-q0.25-b0-m2`.

These are diagnostic flags under the frozen rules and are not automatic rejection decisions.

Quantitative result SHA-256:

`8b8ab45794efb70d19807ffd155af1e58cf730db88843adf209669e2ceb0c06d`

Formal record:

`03-componentes/24-asset/experimental/P1/P1_VAL_QUANTITATIVE_RECORD.md`

# 5. VAL Human Review

Review sets:

`8`

Cases:

`32`

VAL Human Review Manifest SHA-256:

`6d857eb8c5ca6bf13c6650fb974e840227b148330dc0d7290f4b3dc17f7334f6`

Reviewer-facing GitHub artifact:
- ID: `17693208592`
- digest: `sha256:b5c6c15f2e1d78422a08584e82824a1cd2ca288829c2ccb58cdce4379d1c0cfd`

Alias mapping artifact:
- ID: `17692944154`
- digest: `sha256:5407ac08cfe5155620ccd6421c3a2cc28e84e4a80158e7140873f7d339a274b5`

Human Review must use the seven canonical questions from `P1_HUMAN_REVIEW_PROTOCOL.md`.

Single-human-reviewer mode remains applicable unless another reviewer becomes available:
- findings are diagnostic;
- subjective review cannot be the sole blocker or sole acceptance basis.

# 6. Mandatory stop point

The next step is **not** Holdout.

The required sequence is:

1. complete the 32-case blinded VAL Human Review;
2. create the canonical completed review record and hash;
3. adjudicate recurrent quantitative degradation together with reproducible human findings;
4. remove candidates only if frozen rules justify removal;
5. create `VAL_PROVISIONAL_LOCK`;
6. only then may Holdout be authorized.

# 7. Ponto exato de retomada

## Etapa 47 — Human Review VAL

Use the frozen 32-case VAL reviewer package identified by Manifest SHA-256:

`6d857eb8c5ca6bf13c6650fb974e840227b148330dc0d7290f4b3dc17f7334f6`

Do not expose alias mappings before the Human Review is completed.

Do not create a VAL Provisional Lock before the review and adjudication.

Do not access Holdout.

---

**Fim do CP13**
