# Analytical DEV output persistence — owner decision
Date: 2026-12-31 (Recife). Scope: ASSET-P1-D1-002, stage 55, technical implementation.
Status: APPROVED (owner response “Aprovado” to CP102 recommendation).

The owner approves the use of a private output schema in the existing DEV PostgreSQL database instead of analytical writes to the Neon Object Storage branch. Source/prepared corpus remains immutable and read-only to the analytical executor; no generic S3 RW credential is to be injected. The existing Control database remains the logical authorization, claim and terminal receipt authority, without analytical payloads. See CP102 and the exact proposal at implementation commit a4848247562dad55e3c366405b243bff6833cc0e, `03-componentes/24-asset/experimental/P1/D1-002/ANALYTICAL_OUTPUT_ISOLATION_OPTIONS.md`.

Preserve canonical bytes and hashes, atomic insert-only per authorization/stage, independent result readback/finalization, scope-bound private blinded review and one answer submission, no automatic adjudication or lock. No new project/service/repository required by this decision. Verify effective permissions and capacity before formal enablement; no truncation, paid upgrade or silent fallback. No change to Design Freeze, analytical criteria or CP90 adjudication. CP40/41/49/52/76/77 remain applicable. Authority independence remains deferred. Preserve applicable signer/receipt and publication controls.

This decision authorizes technical preparation of the candidate, not application of migrations, creation of logins/secrets, connected tests, formal DEV execution, VAL/HOLDOUT, new acquisition, or source write. These remain subject to the existing agreements and specific authorization where required. Execution Freeze and formal DEV authorization remain separate.
