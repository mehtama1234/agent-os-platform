# ADR-223: Durable purpose-withdrawal cleanup reconciliation

## Status

Accepted

## Context

Purpose-grant withdrawal immediately makes the grant inactive and the API fans
out cleanup across local evidence and derived-artifact stores. A cleanup
component failure returns `202` and a minimized component name in the response.
The immutable withdrawal remains recorded, so a caller can repeat the request;
however, the cleanup result itself is not durably recorded. If the response is
lost or the caller cannot retain it, an operator cannot later inspect which
components completed, which need review, or whether a retry resolved the issue.

The same gap exists in source-family withdrawal: its response includes a
`withdrawal_cleanup_retryable` flag and per-store summaries, but those summaries
are not part of a durable owner-readable cleanup history. Immediate authorization
denial and request-time read checks remain the safety boundary while cleanup is
incomplete; they do not prove physical erasure.

## Decision

Add a tenant-scoped, append-only cleanup-attempt ledger for grant and source-
family withdrawal. Each attempt is represented by append-only `started` and
`finished` events. The start event is persisted atomically with the grant or
family withdrawal, before cleanup fanout; a start without a terminal event is
reported as interrupted. Event digests are rechecked when history is read, and
a mismatch is reported as integrity-invalid. The terminal event records
only the target identity, start/end timestamps, schema revision, outcome,
completed component names, unresolved
component names, and canonical digests of minimized candidate/deleted IDs where
the component supplies them. It must never store source content, provider
payloads, agreement text, credentials, raw exception messages, or unbounded
exception details.

An incomplete or interrupted attempt remains visible as unresolved. A subsequent
owner retry may rerun idempotent cleanup and appends a new attempt; it must not
rewrite prior evidence. A `complete` attempt is local application-store
reconciliation only and does not imply deletion from backups, providers, logs,
exports, or other external copies. Malformed lineage or ambiguous component
outcomes remain review-required and keep governed reads/routes fail-closed.

Expose an authenticated, no-store owner read of the minimized attempt history
and a dry-run/apply reconciliation command. The command may retry only the
explicitly enumerated idempotent local cleanup operations, must honor tenant RLS,
must emit protected reports, and must retain compare-and-delete/tombstone
semantics. Define concurrency behavior before implementation; retries must not
lose or overwrite another attempt's result.

## Acceptance criteria

1. SQLite and PostgreSQL migrations create tenant-isolated immutable attempt
   history; PostgreSQL forced RLS and SQLite tenant filters are exercised.
2. Every grant/source-family withdrawal records success, partial failure, and
   interrupted execution with bounded component identifiers and no payload data.
3. Repeating a withdrawal is idempotent, appends a new attempt, and resolves the
   previously failed component when the injected failure is removed.
4. The owner read and reconciliation command expose minimized state with
   `no-store`, protected report files, and race-safe compare-and-delete behavior.
5. Route/OpenAPI, retention-inventory, restore/offboarding, CI audits, and
   operator documentation cover the new ledger and its lifecycle.
6. Synthetic success and injected failure tests pass locally. No external
   deletion, hosted schedule, or partner evidence is claimed from these tests.

## Consequences

Owners gain a durable answer to “what cleanup remains after this withdrawal?”
without weakening immediate denial. The ledger adds sensitive operational
metadata and therefore requires tenant isolation, a reviewed retention period,
and inclusion in offboarding. It is an audit/reconciliation mechanism, not a
distributed transaction and not proof of external deletion.
