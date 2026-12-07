# ADR-240: Aggregate withdrawal retry status across returned history

- Status: Accepted
- Date: 2026-12-07

## Context

The owner cleanup CLI displayed the status of only the newest attempt. A later
successful local retry could therefore print `complete` while the returned
immutable history still contained interrupted, failed, or integrity-invalid
attempts. The command's exit status could incorrectly suggest the history was
clear.

## Decision

The CLI reports `complete` only when every attempt in the returned history is
complete. Any unresolved status yields `review_required` and a nonzero exit.
The output report still retains the per-attempt statuses for owner review. The
history API is bounded to the most recent 20 attempts; full-ledger restore
reconciliation remains necessary before asserting that every historical event
is clear. The retention audit pins the aggregate rule and the owner runbook
explains the bound.

## Consequences

A successful retry cannot hide another unresolved attempt in the returned
history. Operators must use restore reconciliation to evaluate the complete
append-only ledger, especially when a target has more than 20 attempts. This
status is local cleanup evidence only and does not establish deletion from
external copies or providers.
