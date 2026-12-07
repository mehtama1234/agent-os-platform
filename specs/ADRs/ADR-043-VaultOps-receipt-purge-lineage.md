# ADR-043: Preserve VaultOps receipt lineage through study purge

## Status

Accepted.

## Context

VaultOps study retention and source-consent cleanup remove blinded study payloads
and their adjudication receipts. Without a receipt tombstone, a trajectory verifier
cannot distinguish a correctly purged receipt from a missing or mismatched
reference. Deleting the journal row and receipt in separate transactions also
allows revision races to leave inconsistent evidence.

## Decision

Add immutable tenant-scoped tombstones containing only receipt digest, source
family, receipt version, purge disposition, and timestamp. The owner purge path
compare-and-deletes the exact study revision and tombstones/deletes its receipts
in one transaction. Consent-invalid and retention-expired deletions retain distinct
dispositions; database delete triggers provide a generic `study_deleted` tombstone
for cascade or direct deletion paths. Tombstoned receipt identities cannot be
reissued. The verifier recognizes exact lineage as revoked or expired according
to disposition, reports mismatches, and leaves generic deletions unavailable.
During grant withdrawal, unresolved study-grant checks and compare-and-delete
revision races are surfaced as cleanup review rather than a success response.
The response separately reports receipt-lineage review and study-purge review;
the withdrawn grant remains durable and receipt reads continue to require active
exact grants.

## Consequences

Receipt payloads and study payloads are deleted while minimized identity and
deletion disposition remain available for auditing. Legacy receipts deleted before
this migration cannot be reconstructed. Tombstones remain tenant-isolated and
immutable during runtime; the existing explicit database-offboarding procedure
temporarily disables and restores the delete guard inside its owner-controlled
transaction. These records do not prove deletion from backups, provider systems,
logs, or operator exports. Multi-product evaluation and training remain disabled.

## Verification

SQLite tests cover migration-trigger tombstone creation, immutability, exact
verifier matching, no receipt ID reuse, and compare-and-delete race behavior. The
PostgreSQL persistence job covers the same operation under forced tenant RLS.
