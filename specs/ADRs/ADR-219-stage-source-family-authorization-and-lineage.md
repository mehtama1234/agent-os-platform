# ADR-219: Stage source-family authorization and lineage

## Status

Accepted

## Context

VaultOps receipt issuance and partner-product execution need an active source
family with exact VaultOps source bindings. The complete cross-product family,
however, includes the sealed VaultOps receipt and records produced by
ForgeProof, CiteDesk, and ScottyStudio. Those records cannot all exist before
the family is first used: VaultOps needs the family before it can issue its
receipt, and ForgeProof/CiteDesk need it before producing their records. The
current single immutable registration requires every product record up front,
so the end-to-end lifecycle is circular.

## Decision

Separate source authorization from completion of cross-product lineage while
retaining one family identity and fail-closed verification:

1. A named owner creates an immutable family authorization anchor before
   governed use. It binds the authority reference and digest, one VaultOps
   cohort claim, and exactly two distinct VaultOps source references and
   digests.
2. Product record claims may be added in append-only extensions after their
   records exist. An extension binds the family, prior membership digest,
   added members, named owner, and timestamp. It cannot replace, remove, or
   rebind an existing member. Duplicate product records and conflicting
   bindings are rejected.
3. Active exact-purpose study authorization may use the anchor only when both
   exact VaultOps source members and their grants are current. This does not
   establish external provenance or cross-product verification.
4. Cross-product integrity resolution remains unavailable until the family
   has exactly one verified record for each product and the required exact
   VaultOps source members. Evaluation and training eligibility continue to
   require the complete current resolution and all existing gates.
5. Withdrawal binds the current membership digest and prevents any later
   extension. Purge and restore reconciliation preserve the withdrawal and
   member-claim chain; malformed or incomplete histories require owner review.
6. Existing one-step complete registration remains supported as an anchor
   followed by its initial membership claim. Legacy incomplete records do not
   gain authorization through migration.

## Consequences

The VaultOps receipt can be issued after exact source authorization, and other
products can then contribute immutable record claims as their artifacts are
created. A source-family ID never needs to be reused or replaced to resolve the
ordering cycle. Incomplete membership stays distinguishable from verified
cross-product lineage, and synthetic owner claims continue to report external
provenance as unverified.

The implementation requires an append-only member-extension record, a
membership-chain digest, withdrawal binding to that chain, migration coverage,
restore validation, and tests for retries, races, incomplete families,
withdrawal, and no-reuse.

## Validation

Implementation is in progress. The repository now has the staged authorization
API, append-only source claims and membership extensions, a withdrawal digest
over final membership, SQLite/PostgreSQL migration guards, and restore-time
validation of registration, authorization, extension, membership, and
withdrawal digests. Focused synthetic tests pass through VaultOps enrollment,
CiteDesk evidence persistence, ForgeProof execution, full-family resolution,
grant withdrawal, and family withdrawal. Unit tests cover restore-chain tamper
detection. Live PostgreSQL migration and backup/restore rehearsals remain
outstanding. Hosted gates remain fail-closed; no partner evidence or M5
qualification is claimed.
