# ADR-203: Reject null purpose-bound run retention deadlines

## Status

Accepted

## Context

Deleting a purpose-bound run requires an immutable tombstone and an independent
cleanup basis: source-family withdrawal, an inactive purpose grant, or expiry of
the run's retention deadline. In PostgreSQL and SQLite, a missing deadline
made the final eligibility comparison evaluate to `NULL`. A conditional built
with `NOT (withdrawn OR grant_inactive OR retention_expired)` could then also
evaluate to `NULL`; database trigger conditions do not treat that result as a
rejection. This allowed a tombstoned run with no other cleanup basis and a
missing deadline to pass the storage guard.

## Decision

Require a non-null retention deadline before it can qualify as expired in both
database trigger implementations. SQLite additionally requires `julianday()`
to parse the value before comparing it. Family withdrawal or an inactive grant
continues to authorize cleanup independently, subject to the existing
tombstone requirement. PostgreSQL's timestamp cast continues to reject
malformed non-null values.

## Consequences

Missing or malformed run deadlines cannot be interpreted as expired. The
owner review path remains required for unresolved bindings, while valid
revocation-driven cleanup remains available. Hosted routes remain held.

## Validation

Static compilation, migration-head verification, and `git diff --check` are
recorded in the platform goal register. Tests were not run.
