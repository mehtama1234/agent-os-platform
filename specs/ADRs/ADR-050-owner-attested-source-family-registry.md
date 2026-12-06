# ADR-050: Owner-Attested Source-Family Registry

- **Status:** Accepted
- **Date:** 2026-12-05
- **Related:** ADR-018, ADR-023, ADR-031, ADR-038, ADR-039, ADR-049, ADR-057, ADR-058

## Context

The trajectory manifest requires all four product evidence references to carry
the same `source_family_id`. Product verifiers compare that label with the
stored product record. This catches inconsistent labels, but does not establish
that the records came from the same authorized cohort: callers can declare the
family label, and the purpose-grant ledger binds grants to source references and
digests without a durable family membership record. VaultOps currently derives
its family label from the study cohort reference; this is still a label rather
than a verified cross-product join.

Stable identifiers are required for grouped splits and revocation fanout, as
ADR-018 specifies. Their meaning and origin must therefore be recorded rather
than inferred from equal strings or free-text similarity.

## Decision

Add a tenant-scoped, owner-operated source-family registry as the canonical
record of membership. A family registration binds an opaque tenant family ID
to explicit product record IDs, immutable record digests and versions, exact
source references and digests where the product record has them, and an
owner-attested authority reference. Every member must resolve to a persisted
tenant-owned product record and its values must match the server-loaded record.
Evidence submission must not create or silently change registry membership.

Each family contains one base record for each product. VaultOps may additionally
include exactly two source-member records, one for the support export and one for
the billing export, alongside its base cohort record. Those two records anchor
the exact inputs used by Closed-Loop; purpose grants still authorize evaluation
and retention separately for each source.

The registration and membership rows are append-only. A changed source
snapshot, product record, or cohort definition requires a new registration
revision or family ID. Revocation invalidates dependent trajectory receipts and
split assignments; it does not rewrite history or confer external deletion.
Cross-tenant references and duplicate product-record memberships are rejected.

Verifier output separates these claims:

1. `record_integrity`: a persisted record matches its digest/version.
2. `owner_attested_family`: every member resolves to the same registered family
   and the registration has an authority reference.
3. `external_provenance_verified`: an independently reviewed source or partner
   record supports the family membership.

The registry can establish the first two only. The third remains false until the
account owner supplies actual authority evidence and an independent reviewer
checks it. Registration, equal IDs, agreement references, and synthetic tests
must never mark the external claim verified or enable evaluation/training by
themselves. Legacy trajectories without a registry resolution remain
ineligible and are reported for owner review.

## Consequences

- Source-family grouping becomes auditable and can be compared against exact
  persisted records, rather than relying on matching caller-declared strings.
- Family membership and authority references become tenant-scoped governed
  records with retention, revocation, restore, and tombstone requirements.
- The implementation provides tenant-isolated registration, member, and
  withdrawal persistence with append-only guards and authenticated owner
  operations. The trajectory verifier resolves the claim against all four
  server-loaded product record identities and reports `verified_records_match`
  only when every product, record ID, digest, version, and available exact
  source identity matches. For the extended VaultOps family, its base record
  must match the verified receipt and the two source-member records must match
  that receipt's support and billing snapshots. This proves persisted record
  identity only; it does not establish outside authority or affect
  evaluation/training eligibility.
- ADR-057 makes concurrent exact retries of immutable registration and
  withdrawal intents idempotent after a uniqueness race; conflicting claims and
  duplicate cross-family member assignments still fail.
- ADR-058 locks the family registration during integrity-receipt persistence and
  during withdrawal, rejecting stale verifier reports if withdrawal commits
  first. Later withdrawal still makes current receipt reads invalid.
- Integrity receipts bind the verified registration hash and reject insertion
  if the family was withdrawn before receipt commit. Current-state reads
  recheck the resolution; withdrawal invalidates receipts, marks affected
  grouped splits, and prevents new splits from including the withdrawn family.
  The PostgreSQL restore rehearsal validates active split records against the
  restored withdrawal ledger before releasing the runtime role. The broader
  exact-purpose and revocation route matrix remains open.
- Repository tests prove software behavior only. Account-owner authority,
  external provenance, partner approval, and M5 outcomes remain external gates.

## Acceptance

1. Current slice: an authenticated configured purpose grantor can persist and
   withdraw an owner-attested family claim. Full acceptance requires the
   authority reference and all declared member records to resolve under the
   same tenant before an integrity receipt can be created or revalidated.
2. Product, record ID, digest, version, source reference, or source digest
   mismatch fails family resolution and keeps the trajectory ineligible.
3. Updates and deletes cannot mutate a committed registration or membership;
   a revision creates a new immutable identity and preserves the prior audit.
4. A tenant cannot read or link another tenant's family or members under both
   SQLite filtering and PostgreSQL forced RLS.
5. Family withdrawal invalidates receipts and grouped splits; a restored copy
   remains quarantined until it is reconciled against the current registry.
6. Missing registration and legacy caller-declared IDs remain unavailable;
   the verifier never reports external provenance from registry data alone.
