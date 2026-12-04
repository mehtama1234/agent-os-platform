# ADR-019 — Fail closed on hosted data purposes without scoped consent

**Status: Accepted**

## Context

Tenant ownership proves who may access a run. It does not prove that the tenant approved an operation for inference, evaluation, training, or retention. The API now records tenant-scoped source-bound purpose grants and immutable withdrawal events. VaultOps study handlers additionally bind normalized export identities/digests and check active evaluation and retention grants at enrollment, listing, and load; a consent-invalid study row is deleted when next accessed. These handlers remain behind the global hosted 503 guard because the owner-run purge is not scheduled in a hosted account, and immediate revocation fanout and downstream deletion are not complete. The legacy VaultOps shadow routes are also gated because they bypass the grant-bound study workflow. Other hosted route families do not yet resolve each request's exact source identity and digest against the ledger. Trajectory proposals carry consent claims, but those submissions are unverified and are not consulted by learning or pilot routes; hosted proposal, split, and generic run routes now remain behind the same hold.

## Decision

Keep returning `503` in staging and production for RL jobs, VaultOps studies and all routing/release state, generic agent runs and proxy execution, legacy VaultOps shadow reconciliation/adjudication, trajectory proposals/splits (with the explicit source-revocation action left available), TITO completion/contextual evaluation, supplied-case scoring and ablation, all CiteDesk pilot routes, all ForgeProof pilot routes, Closed-Loop, and Fast-Loop. The broad route-family hold protects persisted evidence reads as well as writes and model calls while exact purpose checks are incomplete. Keep these routes available in local development/test for synthetic fixtures. Do not treat a ledger entry, API-supplied consent ID, manifest claim, or a `matched` record-integrity result as proof that the external agreement is valid or that the exact data request has been authorized.

The grant ledger binds separate purposes to tenant-scoped source identifiers and immutable digests, records the configured named grantor, external agreement reference, grant time and expiry, and appends immutable withdrawal events. Remaining route integration must check the relevant grant before a source is read, data leaves the API, fitting/scoring starts, or results are published. Withdrawal must block reuse immediately and revoke derived jobs/checkpoints; external providers and exported copies need separately recorded deletion actions. A grantor entry is an operator attestation; neither it nor an agreement reference independently establishes legal validity.

## Consequences

- The hosted partner pilot workflow is not enabled; its study/import routes are blocked along with hosted training and checkpoint scoring. This avoids accepting partner records before the service can enforce purpose-specific grants and withdrawal.
- Local test/development behavior does not establish consent for customer data.
- The ledger and VaultOps study checks are an audit foundation, not an enabled hosted consent gate. Exact source classification for remaining products/routes, immediate revocation, downstream invalidation, provider propagation, and deletion evidence remain required before re-enabling hosted learning or pilot imports.

## Verification

Tests verify tenant-scoped grant creation, idempotency, expiry, withdrawal, database immutability/RLS, hosted `503` responses, OpenAPI coverage, exact-source VaultOps enrollment/list/load checks, and study deletion on next access after withdrawal. This demonstrates software behavior only; it is not partner consent or deployment evidence.
