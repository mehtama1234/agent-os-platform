# ADR-019 — Fail closed on hosted data purposes without scoped consent

**Status: Accepted**

## Context

Tenant ownership proves who may access a run. It does not prove that the tenant approved an operation for inference, evaluation, training, or retention. The API records tenant-scoped source-bound purpose grants and immutable withdrawal events. VaultOps study handlers bind normalized export identities/digests and check active evaluation and retention grants at enrollment, listing, and load; a consent-invalid study row is deleted when next accessed. The learning path now binds each selected run to a canonical training-source digest, requires an active exact-source `training` grant before fitting, and stores the grant lineage beside the resulting checkpoint. Job reads, checkpoint evaluation, and routing recheck expiry, withdrawal, and source identity; inactive checkpoints are withheld from application responses and new releases. A tenant-scoped append-only invalidation table records grant expiry/withdrawal, source mutation, or checkpoint-lineage mismatch when detected. These handlers remain behind the global hosted 503 guard because the owner-run purge is not scheduled in a hosted account, and provider-side deletion, immediate revocation fanout to external artifacts, and downstream deletion evidence are incomplete. The legacy VaultOps shadow routes are also gated because they bypass the grant-bound study workflow. Other hosted route families do not yet resolve each request's exact source identity and digest against the ledger. Trajectory proposals carry consent claims, but those submissions are unverified and are not consulted by learning or pilot routes; hosted proposal, split, and generic run routes remain behind the same hold.

## Decision

Keep returning `503` in staging and production for RL jobs, VaultOps studies and all routing/release state, generic agent runs and proxy execution, legacy VaultOps shadow reconciliation/adjudication, trajectory proposals/splits (with the explicit source-revocation action left available), every TITO operation (completion, token-turn capture, upstream ingestion, run reads, and contextual evaluation), supplied-case scoring and ablation, all CiteDesk pilot routes, all ForgeProof pilot routes, Closed-Loop, and Fast-Loop. The broad route-family hold protects persisted evidence reads as well as writes and model calls while exact purpose checks are incomplete. The staging and production route matrix exercises every TITO OpenAPI operation, including `/v1/tito/turns` and `/v1/tito/ingest`, so these cannot become available solely because the trusted provider proxy configuration changes. Keep these routes available in local development/test for synthetic fixtures. Do not treat a ledger entry, API-supplied consent ID, manifest claim, or a `matched` record-integrity result as proof that the external agreement is valid or that the exact data request has been authorized.

The grant ledger binds separate purposes to tenant-scoped source identifiers and immutable digests, records the configured named grantor, external agreement reference, grant time and expiry, and appends immutable withdrawal events. Each route family must check the relevant grant before a source is read, data leaves the API, fitting/scoring starts, or results are published. Application checks invalidate dependent jobs and checkpoints; external providers and exported copies still need separately recorded deletion actions. A grantor entry is an operator attestation; neither it nor an agreement reference independently establishes legal validity.

In local/test CiteDesk workflows, caller-supplied documents on `/query`, `/policy/resolve`, and `/verify` require an active `evaluation` grant bound to the tenant, exact source reference, and canonical server-normalized source digest. Supplied evaluation data on `/v1/evals/score`, `/v1/skills/ablate`, and `/v1/tito/contextual-learner/evaluate` likewise requires an active exact-payload evaluation grant. Responses identify the source binding and are marked `no-store`. Built-in synthetic default-corpus, no-body ablation, and explicit TITO demo fixtures remain available locally without a grant. These request-time software checks do not qualify external consent, provide retention authorization, or remove these routes from the hosted `503` hold.

The production route matrix also requires every registered API operation to be
classified. Data-bearing routes must match a held route family or explicit held
operation; only the enumerated session, SLO, consent-ledger, provider-evidence,
kill-switch, source-revocation, and training-interrupt operations remain
available. Adding an API route outside those groups fails the matrix until its
hosted disposition is reviewed.

## Consequences

- The hosted partner pilot workflow is not enabled; its study/import routes are blocked along with hosted training and checkpoint scoring. This avoids accepting partner records before the service can enforce purpose-specific grants and withdrawal.
- Local test/development behavior does not establish consent for customer data.
- The ledger and VaultOps study checks are an audit foundation, not an enabled hosted consent gate. Exact source classification for remaining products/routes, immediate revocation, downstream invalidation, provider propagation, and deletion evidence remain required before re-enabling hosted learning or pilot imports.
- Local synthetic tests prove exact-digest learning authorization and application-side checkpoint invalidation. They do not erase training artifacts from external storage, qualify legal authority, or satisfy owner-run retention and restore procedures.

## Verification

Tests verify tenant-scoped grant creation, idempotency, expiry, withdrawal, database immutability/RLS, hosted `503` responses, exact-source VaultOps enrollment/list/load checks, study deletion on next access after withdrawal, exact-digest training grants, CiteDesk, scoring/ablation, and TITO contextual supplied-data binding and no-store responses, and downstream job/checkpoint/release invalidation. The OpenAPI matrix checks every registered operation for a held or explicitly unheld classification and exercises held routes in hosted mode. This demonstrates software behavior only; it is not partner consent or deployment evidence.
