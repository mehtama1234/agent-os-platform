# ADR-214: Require withdrawal before TITO family scrub

## Status

Accepted

## Context

The source-family withdrawal coordinator calls TITO cleanup after writing the
family's immutable withdrawal event. The cleanup helper also accepts direct
calls, however, and did not verify that durable marker itself before scrubbing
family-bound turns, completion requests, and provider response payloads. The
coordinator's call order alone was not a sufficient safety boundary.

## Decision

Require `purge_tito_turns_for_source_family` to find the tenant-scoped
`source_family_withdrawals` row in the same database transaction before
selecting or locking TITO turns, completion requests, or provider calls. Reject
the purge if the withdrawal marker is absent. Keep the existing row locks and
single-transaction payload/request/provider scrub behavior. Pin this guard and
the inventory statement in the static retention audit.

## Consequences

Direct or future callers cannot use a source-family cleanup helper to delete
active-family TITO data. The purge still reports unresolved provider calls as
review-required; the local scrub does not prove provider-side deletion.

## Validation

Compilation, retention inventory audit, and `git diff --check` pass. No tests or
database rehearsal were run.
