# ADR-167: Derive ForgeProof outcomes from current locked tests

- **Status:** Accepted for verifier primitive; adapter remains incomplete
- **Date:** 2026-12-06
- **Related:** ADR-116, ADR-157, ADR-160

## Context

ADR-157 identifies ForgeProof as the next product outcome adapter for governed
TITO training. A persisted `verified` flag and proof digest are insufficient to
admit training after a task's locked tests or verifier definition changes.

## Decision

Add a repository-local outcome derivation primitive that accepts only the
current canonical clean fix for a curated task. It checks the persisted bundle
shape, tenant and row digest, current task/test digest, canonical diff and line
count, row bundle ID and verified flag, current unexpired retention deadline,
exact grant-binding shape, and recomputed proof digest. It reruns the current
locked tests against the trusted repository baseline and clean fix;
it never executes candidate content recovered from a persisted bundle. Any
unknown, changed, malformed, or unverified bundle returns no outcome.

This is a verifier primitive only. It does not expand the TITO manifest schema,
register ForgeProof outcomes, assign training rewards, or change hosted gates.
ADR-157's complete lifecycle requirements remain mandatory before eligibility
can expand: transactional registration/admission/dispatch checks, dependency
first withdrawal and retention, and independent restore quarantine verification.
The transaction-bound resolver composes this verifier with the current bundle
row and tombstone, active source-family registration/member, exact evaluation
and retention grants, grant-intent integrity, and grant deadlines. It returns
no outcome if any dependency is absent, withdrawn, expired, or mismatched. The
caller must provide the expected family ID, registration digest, and complete
member reference; the resolver compares all of them before returning an
outcome, preventing a current proof from being substituted across manifests.
The resolver first reads a candidate without locking, then locks family,
member, and grant rows before locking and rechecking the bundle and tombstone.
This preserves the authority-first lock order used by withdrawal and purge
writers and avoids a bundle-to-grant/family deadlock. Resolver callers must
keep the whole operation in one transaction. Grant expiry and artifact
retention deadlines are checked again after all locks are acquired, immediately
before returning, so verifier or lock-wait time cannot make an expired source
appear currently authorized.

## Consequences

The repository now has a bounded way to derive one ForgeProof outcome from
current locked tests without trusting the stored boolean. The accepted scope is
limited to the exact curated clean fix; broader candidate equivalence is not
claimed. No external sandbox qualification or partner authority is established.
