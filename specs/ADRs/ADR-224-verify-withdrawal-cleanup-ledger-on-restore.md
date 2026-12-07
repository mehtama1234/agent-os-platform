# ADR-224: Verify withdrawal cleanup history during restore

## Status

Accepted

## Context

ADR-223 made purpose-grant and source-family cleanup attempts tenant-scoped,
append-only, and digest-bound. The PostgreSQL restore rehearsal already
quarantined derived artifacts, but it did not validate these new events. A
backup can therefore restore an interrupted attempt, an orphan terminal event,
or altered event fields without the owner report surfacing that state.

## Decision

Before returning a restored-target quarantine report, read the cleanup ledger
for the selected tenants and validate each event digest, event shape, schema
revision, and attempt pairing. A terminal event must agree with its start on
tenant, attempt, target, revision, and start time. A missing start, duplicate or
orphan event, digest mismatch, interrupted attempt, failed attempt, or
review-required attempt yields `review_required`. Report only aggregate counts
and a digest of review identities; do not expose tenant or attempt IDs. The
restore path keeps runtime access revoked regardless of this result, and its
overall status cannot be clean while ledger review remains.

The verifier does not rewrite, delete, or claim completion of any ledger event.
This is reconciliation evidence for the restored database only; it does not
verify external copies or establish physical deletion.

## Acceptance criteria

1. Valid complete start/finish pairs verify as clean.
2. Interrupted, failed, malformed, mismatched, and tampered events require
   owner review and are represented without raw identifiers.
3. Restore quarantine propagates ledger review into its overall status and
   does not release runtime access.
4. PostgreSQL restore integration runs against an isolated database and leaves
   no scratch database behind.

## Validation

The focused restore and ledger unit tests pass. The PostgreSQL migration,
tenant-isolation, backup/restore, and offboarding rehearsal passes on a fresh
local PostgreSQL 17 database. These are synthetic repository checks only.
