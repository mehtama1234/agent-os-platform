# ADR-030: Measure VaultOps import and review-queue freshness

**Status:** Accepted for repository implementation; hosted thresholds and operations remain unqualified  
**Date:** 2026-12-05

## Context

The M4 field-readiness review identified that request latency and errors were observable, while the age of paired support/billing exports and the age/depth of unresolved human review work were not. A successful HTTP response or a fresh service heartbeat cannot establish that an import is current or that a review queue is being worked.

The current VaultOps reconciliation request contains the tenant-bound, normalized exports and produces the unresolved review cases. The hosted route remains fail-closed until exact purpose checks are complete. The local software can still measure these values without retaining source rows in an operational metric table.

## Decision

After successful reconciliation, persist one tenant-scoped `vaultops_operational_health` row with only:

- support and billing export timestamps;
- unresolved review count;
- the oldest source-record update time among unresolved cases; and
- when the measurement was recorded.

After an accepted or idempotently replayed operator decision, recompute this snapshot from the supplied current exports and decision history so the queue metric does not wait for a separate reconcile request.

The table uses PostgreSQL forced RLS and a SQLite-compatible model. The authenticated `/v1/platform/slo` endpoint reports the two source ages, their maximum as `import_age_seconds`, review queue depth, and oldest review age. Configured tenant thresholds can alert on maximum import age, review queue depth, and oldest review age. The existing SLO worker delivers transitions through its signed, tenant-scoped durable outbox.

The source age is measured from the export timestamps in the successfully reconciled request. Queue depth counts cases whose current state is `review`. Oldest review age is measured from the oldest ticket/refund source update timestamp represented by those cases. When no review is pending, age is zero. Before any successful reconciliation, these measurements are `null`; a configured limit treats a missing measurement as a violation.

## Consequences and limits

The persisted operational row contains no source IDs, case IDs, ticket/refund records, free text, or export digest. A later reconciliation replaces the previous tenant snapshot, and the snapshot is removed after 30 days by the service telemetry retention worker. Telemetry enables threshold evaluation and transition alerts, but does not establish that the provider export was complete, authorized, correctly scoped, or consecutive. Timestamps and queue contents are supplied by the import workflow and remain subject to partner and operator review.

Hosted data routes remain disabled until exact-purpose enforcement and revocation controls are complete. Thresholds must be agreed with the tenant before configuration; no generic service objective is invented. The receiver still needs a named owner and an exercised incident response, and webhook delivery does not establish human acknowledgement. Provider scopes, export completeness, historical trends, and actual queue service levels require account-owner operation and authorized partner evidence.

## Verification

Unit tests cover persisted tenant-isolated source ages, review queue depth and oldest age, null-before-first-import behavior, configurable threshold evaluation, and synthetic webhook transitions. PostgreSQL migration tests verify forced RLS and reject a cross-tenant insert. These tests are software evidence only.
