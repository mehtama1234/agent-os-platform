# ADR-031: Expire trajectory integrity receipts with immutable purge evidence

**Status:** Accepted for repository implementation; hosted retention operation remains unverified  
**Date:** 2026-12-05

## Context

ADR-023 stores an immutable tenant-scoped snapshot of current four-product record-integrity checks. The receipt contains no source text, but it does retain tenant and trajectory identity, product record references and digests, source-family metadata, verifier outcomes, and check time. Before this decision it had no expiry or purge path, even though its parent trajectory carries a retention deadline.

## Decision

Each newly issued receipt stores the verified manifest's `retention_until` as its immutable database expiry. The canonical receipt payload and digest remain unchanged; the database expiry is separate retention metadata. Receipts without a parseable timezone-aware deadline are not eligible for automatic deletion and are reported as review-required.

Receipt retrieval fails closed when the deadline is missing, invalid, or expired. The owner-run `scripts.purge_vaultops_retention` command includes integrity receipts in its default dry-run and `--apply` path. The database trigger rejects update and pre-expiry delete. After expiry it allows deletion and atomically writes an immutable tenant-scoped tombstone containing only the random receipt ID, original receipt digest, and purge time. The tombstone omits trajectory ID, manifest digest, product references, and receipt payload. PostgreSQL forced RLS applies to both tables. Tenant database offboarding can remove receipts and tombstones only through its separate guarded operator procedure.

## Consequences and limits

This is application database retention only. It does not erase backups, logs, exports, or external copies, and a tombstone is not proof of deletion outside the selected database. Existing receipt rows are backfilled from their trajectory manifest when possible; any remaining null or malformed expiry is retained and causes review-required purge status until the owner resolves it. The release/hosted route gate remains unchanged.

## Verification

SQLite tests cover dry-run/apply, expired read denial, eligible deletion, hash-only tombstone creation, and tombstone immutability. The PostgreSQL migration test checks tenant RLS, cross-tenant insert denial, and immutable tombstones; hosted CI exercises the migration. No hosted tenant receipt purge has been performed.
