# ADR-044: Prevent product artifact ID reuse after purge

## Status

Accepted.

## Context

ADR-033 retains immutable tenant-scoped tombstones for expired Closed-Loop cycles
and Fast-Loop patches. Fast-Loop promotion checked tombstones in application code,
but database writes could bypass that check. Closed-Loop had no no-reuse check, so
a deleted cycle ID could later identify a different artifact under the same
tenant.

## Decision

Reject new Closed-Loop and Fast-Loop rows when a matching tenant/artifact-kind/ID
tombstone exists. Enforce this with PostgreSQL and SQLite `BEFORE INSERT` triggers
in migrated shared databases; standalone SQLite product stores install the same
guard during initialization. Keep the Fast-Loop application check for a clear
operator-facing error, with the database trigger as the integrity boundary.

## Consequences

Purged IDs remain permanently bound to their immutable deletion evidence within a
tenant. A tombstone in another tenant does not block the ID. Existing payloads,
tombstone digests, retention deadlines, and hosted eligibility behavior are
unchanged. Tenant offboarding remains the explicit whole-tenant erasure path.

## Verification

SQLite retention tests attempt direct reinsertion of both purged artifact types.
The PostgreSQL persistence job checks the same rejection under tenant RLS. Existing
Closed-Loop and Fast-Loop unit/integration tests cover store initialization and
normal operation.
