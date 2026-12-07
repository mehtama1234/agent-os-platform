# ADR-168: Revalidate ForgeProof bundles on read

- **Status:** Accepted
- **Date:** 2026-12-06
- **Related:** ADR-117, ADR-157, ADR-160, ADR-167

## Context

ForgeProof bundle listing previously checked family withdrawal and artifact
retention, but did not independently compare the payload with its immutable
database columns, recompute the proof digest, or recheck exact-purpose grants.
A missed purge could therefore leave a stale or corrupted bundle visible to the
ordinary read API.

## Decision

Before returning a persisted bundle, validate its exact payload shape, tenant
and row identity, task and current locked-test digest, row/payload status and
retention parity, derived status consistency, canonical diff line count, and
proof digest. For family-linked bundles, also require the active family member
and both exact evaluation/retention grants to remain current, including
grant-intent integrity and the retention grant covering the artifact deadline.
Any mismatch makes the bundle unavailable to the read API; the owner retention
inventory remains responsible for protected reconciliation.

For PostgreSQL, the final family, member, exact grant, and bundle-row checks
run in one transaction with shared row locks. The lock order follows the
withdrawal/purge writers: family registration, grants in grant-ID order, then
the bundle row. This gives a concurrent listing a consistent authorization
point and prevents withdrawal from being acknowledged while a stale bundle is
being returned. SQLite retains the same fail-closed checks without row locks.

This read check validates stored integrity and current authorization. It does
not execute persisted code or independently reproduce arbitrary candidate
behavior; ADR-167's narrower outcome primitive rechecks only the canonical
curated fix before it can be considered for training. No training or hosted
eligibility changes follow from this read guard.

## Consequences

Failed purge fanout cannot expose a linked ForgeProof bundle through ordinary
listing when its family, grants, deadline, row fields, or digest are stale.
Repository-local proof integrity is stronger, while external sandbox
qualification and partner authority remain separate gates.
