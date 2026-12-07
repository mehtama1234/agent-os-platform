# ADR-157: Product verifier adapters for governed TITO training

- **Status:** Proposed implementation contract
- **Date:** 2026-12-06
- **Related:** ADR-116, ADR-118, ADR-140, ADR-144, ADR-149, ADR-155

## Context

The TITO source-family member reference can name VaultOps, ForgeProof, CiteDesk,
or ScottyStudio, but the current preparation, admission, and retention paths
resolve only VaultOps finance-outcome receipts. The current masked-SFT reward
mapping is also VaultOps-specific. The public outcome-reference schema now
advertises only the VaultOps product and exact receipt version; it must not
claim support for a product before its full lifecycle adapter exists.

Adding only a second resolver would be unsafe. TITO outcomes are revalidated
when manifests are registered, a job is admitted, work is dispatched, and owner
retention determines whether source data can be purged. Restore quarantine has
its own verifier path and must independently reconcile the same evidence.

## Decision

Keep local governed TITO training restricted to product outcomes with a complete
adapter. Each adapter must resolve from the authoritative tenant-scoped record
and check, within the caller's transaction:

1. The outcome record identity, canonical digest, schema/verifier version, and
   current verifier-derived result.
2. The active source-family registration and exact product member binding,
   including record digest/version and any source reference/digest.
3. Exact active evaluation and retention grants for the outcome record, with
   timezone-aware expiry and retention deadline checks.
4. The product's deletion tombstone state, returning no trainable result for
   withdrawn, expired, missing, stale, or malformed evidence.

The adapter must be called at manifest registration, atomic job admission,
pre-dispatch/checkpoint publication, owner-retention review, and restore
quarantine. Unsupported product/version pairs remain ineligible. Only an
explicitly verified outcome may produce an SFT episode; other valid adjudicated
outcomes are excluded from training. No adapter may infer a label from caller
metadata or family membership alone.

The first additional adapter candidate is ForgeProof. Its verifier must
recompute the proof digest and derive the sandbox outcome from the stored proof
and current locked-test definition; a stored `verified` boolean alone is not
evidence. ForgeProof hosted routes remain held, and repository-local proof
verification does not qualify an external sandbox provider.

## Acceptance criteria

- One adapter interface dispatches by the exact `(product, verifier_version)`
  pair; unsupported pairs fail closed at request validation and all internal
  revalidation points.
- ForgeProof admission verifies proof digest, current curated test digest,
  derived sandbox result, active family/member identity, exact grants, and
  retention deadline in one transaction.
- Job admission binds the exact outcome receipt digest and grants; retries
  cannot substitute an outcome or source family.
- Withdrawal, expiry, and source deletion invalidate dependent jobs before
  source purge; cleanup failures remain discoverable and block purge.
- Restore quarantine independently verifies the same outcome and leaves
  malformed or unresolved lineage quarantined with digest-only reports.
- Local synthetic contract evidence covers success, stale proof, revoked or
  expired grants, malformed lineage, tombstone, concurrent withdrawal, and
  restore behavior. Hosted TITO/RL gates remain closed.

## Consequences

The current VaultOps adapter remains the only admissible outcome until another
product completes every lifecycle hook above. Manifest schema types alone do
not expand training eligibility. External provider qualification, partner
authorization, and M5 evidence remain separate gates.

The current manifest request also requires the exact active source-family
registration digest and its VaultOps member reference. A familyless manifest or
one without the member that the resolver requires is rejected by Pydantic
before persistence, rather than being stored and later failing admission.
The outcome reference also constrains study/case ID syntax, requires the source
reference to encode that same pair, requires the source/record/verifier digests
to identify one receipt, and binds the family member to the study ID.
