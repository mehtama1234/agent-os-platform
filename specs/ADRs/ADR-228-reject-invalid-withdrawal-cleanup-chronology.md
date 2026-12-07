# ADR-228: Reject invalid withdrawal cleanup chronology

- Status: Accepted
- Date: 2026-12-07

## Context

Withdrawal cleanup start and finish events are immutable and digest-checked.
Pairing currently guarantees that a finish refers to the same start identity,
but event rows can still contain malformed timestamps or a completion time
earlier than the recorded start. A valid digest does not establish a plausible
timeline, especially for restored or legacy rows.

## Decision

Live owner history and PostgreSQL restore reconciliation both require
timezone-aware ISO timestamps. A finished event must not precede its start.
Chronology failures are integrity-invalid/review-required and do not permit
cleanup history to be treated as complete. Start events must have no completion
time. This check supplements the immutable digest and database event-pairing
guards; it does not establish a retention horizon or external deletion.

## Consequences

Malformed legacy or restored timestamps remain quarantined for owner review.
Valid complete, interrupted, and failed attempts retain their existing status
semantics. No automatic purge duration is inferred.

The retention inventory CI audit pins the shared chronology validator and its
use by both live owner history and restore reconciliation.
