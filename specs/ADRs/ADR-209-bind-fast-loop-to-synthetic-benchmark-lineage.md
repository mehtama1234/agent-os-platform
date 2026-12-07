# ADR-209: Bind Fast-Loop patches to synthetic benchmark lineage

## Status

Accepted

## Context

Fast-Loop currently accepts only a product, a catalogued failure-family ID,
and a supported model ID. Its evaluator reads a fixed repository-owned
synthetic benchmark; it does not accept partner cases, source documents, or
customer payloads. Treating those catalog identifiers as governed source
identity would overstate authorization. Persisted patch rows also lacked a
fingerprint of the cases and scoring contract that produced their promotion.

## Decision

Define the current Fast-Loop source boundary as
`platform:fast-loop-heldout-benchmark:v1`. Compute a canonical SHA-256 over
the held-out cases, patch catalog, supported models, and scoring/promotion
contract, including a manually versioned evaluator identity that must be
bumped when prediction or scoring logic changes. Persist this source reference and digest with every promoted patch
and expose it in proposal, prune, and list results. Fast-Loop request schemas
reject unmodeled fields, so source records cannot be supplied through ignored
request properties.

Patch listing marks rows with missing lineage as
`unbound_review_required`, and rows whose fingerprint differs from current
code as `stale_review_required`. Model-upgrade pruning aborts if any active
patch has either condition. Existing legacy rows remain visible but are not
silently treated as evaluations against the current benchmark.

This scope does not create an owner purpose grant or authorize real
source-derived cases. New partner/customer evidence requires a separate design
that binds exact governed cases and authorized purpose. Hosted Fast-Loop stays
held until that design and the hosted evidence gates are satisfied.

## Consequences

Synthetic Fast-Loop runs now have reproducible case/scoring lineage. A change
to the benchmark or promotion contract makes prior patches stale for pruning
until reviewed and re-evaluated. Synthetic benchmark use remains repository
evidence only and does not establish external provenance, partner authority,
or production quality.

## Validation

Static compilation, retention inventory audit, schema-head verification, and
`git diff --check` are recorded in the platform goal register. No tests or
hosted database migration were run.
