# ADR-033: Tenant Retention for Closed-Loop and Fast-Loop Artifacts

**Status:** Implemented for application persistence; hosted qualification remains open.

## Context

Closed-Loop cycle payloads and Fast-Loop patch records persist tenant-scoped
product evidence. Before this decision they had no expiry or owner purge path,
so the lifecycle inventory could not account for those stores.

## Decision

- Add an optional `retention_until` deadline to both product stores. New writes
  inherit a deadline only from the explicit `PRODUCT_ARTIFACT_RETENTION_DAYS`
  tenant map. Missing policies do not receive an invented default.
- Expired rows are hidden from product reads. Active Fast-Loop patches past
  expiry are not used for evaluation or pruning.
- Extend `scripts.purge_vaultops_retention.py` with
  `--product-artifact-retention-days TENANT=DAYS`. Dry-run is the default.
  Apply assigns a legacy deadline only when an explicit tenant horizon is
  supplied and the original creation time is valid.
- Purge writes a tenant-scoped immutable tombstone with a digest before deleting
  the expired row. Database guards reject deletion without an elapsed deadline
  and matching tombstone. Tombstones are protected by forced PostgreSQL RLS.
- Retained IDs cannot be reused by Fast-Loop promotion after purge.

## Consequences and limits

This closes the application-side retention path for these two stores. Synthetic
SQLite and PostgreSQL tests can establish software behavior, but no customer
retention policy is configured and no hosted purge, backup deletion, provider
cleanup, or restore exercise is claimed. Tenant offboarding remains the
separate whole-database erasure operation.
