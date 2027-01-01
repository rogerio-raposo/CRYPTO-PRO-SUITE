# D1 expanded — prospective execution readiness proposal (CP167)

Status: PROPOSED / NOT AUTHORIZED / NOT A FREEZE

The approved CP164 design is unchanged. The CP165–167 synthetic run identity
remains ASSET-P1-D1-EXPANDED-OFFLINE-CP165; propose formal experimental identity
ASSET-P1-D1-EXPANDED-001, DEV only, with isolated namespace
d1-expanded-001/<authorization-id>/ (candidate naming, not provisioned).
No formal identity, resource, grant or workflow is activated by this document.

## Fixed design and questions

Binance Spot USDT, exact 12 assets and two UTC score blocks in CP164; 90-day
prefix, 132 monthly 1h archives + matching checksums, 48 potential derived
cells. No substitutes, retries that change scope, market-data lookups outside
the archive plan, VAL/HOLDOUT, tuning or changes to old D1-002.
Retain frozen DF-01/CL01–03 parameters, selection stages, support, reference
folds and caps; diagnostics by assets, time and economic groups are explanatory.
R1 max eight under approved sampling; no REVIEW or ANSWERS if no candidate.

The 44 CP166 cases and CP167 directed cases are technical evidence only.
The all-six-group synthetic execution is deliberately sparse and has no
market inference. The synthetic adjudication in CP167 demonstrates exact
gap binding and complete buckets only, not approval of any real gap.
In-sample recurrence summaries are descriptive; CL02's VAL/HOLDOUT recurrence
gate is not applied to DEV nor treated as validation evidence.

## Reuse mapping / minimal integration still needed

| Existing CP129 component | Expanded counterpart / remaining work |
|---|---|
| Data Feed source contract, gap policy | expanded_source and expanded_preparation, 132 exact keys. Adapt authorized transport, bounded bytes and receipts; no actual source fetched. |
| dev_analytical_candidate / CP90 pins | Expanded 48-cell roster and signed exact gap adjudication contract. Real manifests, signatures, provenance, compressed objects and coverage pins do not exist yet. |
| dev_selection_candidate._groups/_structure | expanded_executor: all six groups before retained structural replay, complete grid and metric evidence, reference and support. Synthetic admission only. Pair evidence on structural neighbors preserved as in original, not a new selection rule. |
| FixtureLedger / verify_signed_receipt | Reused for local one-shot, signature and independent output readback. MockOutput is SQLite, not PostgreSQL or global authority. |
| dev_runtime_identity / ControlPortCandidate / FormalOutputCandidate | Reuse existing CP129 role interfaces and DDL after checking whether separate identity/namespace is supported without privilege changes to old scopes. No new Control/DEV project, no production credential or role activated. Must adapt old hard-coded EXPERIMENT/manifest/CP90 roster/paths to explicit expanded scope, with separate pins; reject old experiment and unapproved roles. |
| dev_formal_terminal_candidate | Preserve independent readback, signed terminal record, exact predecessor/non-force publication. Local signature/terminal tested; hosted/DB/anchor binding not established for new experiment. |
| dev_review_candidate / review_package | Reuse frozen causal replay, alias and renderer with expanded R1. Bind actual selected result and verified receipt before review; CP166 test is synthetic only. |

## Authorization sequencing

The final **analytical Execution Freeze** cannot be issued with invented
dataset, adjudication, signer or runtime pins. Ready the immutable design
and source roster first. Proposed next bounded authorization (not granted):
read-only capacity/namespace check for existing infrastructure only and
acquisition/preparation of the exact DEV archive pairs (ZIP and CHECKSUM).
No new plan, cost, resources or automatic fallback; if connection, capacity
or scope cannot be demonstrated, stop before acquiring. No analytic replay
on real data at that stage. Authorize actual dispatch and storage plan only
after independent checks of exact allowed actions and least privilege.
Report actual archive byte sizes, checksum/QA, gaps, coverage and liquidity,
without accessing reserved data. Obtain owner adjudication if needed. 
Once real preparation is proven, bind immutable signed preparation manifest
and adjudication to the new separate scope, run identity, measured code,
configuration, dependency, data and operation caps, private output and
runtime signer. Freeze and separately authorize the single DEV analytical
execution only then. No second run by default. If no feasible isolated
binding within existing infrastructure or the design is disproportionately
costly/inconclusive, apply the previously approved A stopping rule.

This sequencing is a clarification of the CP165 roadmap: prospective design
before acquisition; final data-bound analytical freeze *after* prepared
dataset and adjudication, before selection. It avoids a freeze with unknown
data pins. No acquisition or formal execution has been authorized here.
