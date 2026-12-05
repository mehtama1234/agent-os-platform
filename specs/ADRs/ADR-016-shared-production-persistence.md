# ADR-016: Shared Production Persistence and Tenant Isolation

- **Status:** Proposed
- **Date:** 2026-12-03
- **Related:** ADR-011, ADR-012, ADR-013, packages/core/database.py

## Context

The shared SQLAlchemy journal coexists with independent SQLite stores for closed-loop cycles, ForgeProof bundles, fast-loop patches, and VaultOps intents. This fragments backups, migrations, tenant controls, transactions, and recovery. Production smoke already expects PostgreSQL while offline work needs SQLite. Application filters alone cannot protect against every omitted predicate, and pooled connections must not retain tenant identity.

## Decision

Use one shared SQLAlchemy persistence layer with Alembic migrations and explicit bounded-context repositories. Support sqlite+aiosqlite for local/CI and postgresql+asyncpg for deployment. Product modules may own table definitions and repositories but may not create private database files or bypass shared engine lifecycle.

Every tenant-owned row has a non-null tenant key. Tenant-scoped uniqueness, foreign keys, idempotency keys, and queries include that tenant. PostgreSQL enables and forces RLS. Authenticated tenant identity is set transaction-locally, policies compare ownership against it, and the application role cannot bypass RLS. Application query filters remain mandatory. SQLite uses the same repositories and explicit cross-tenant tests.

Use a transactional outbox: commit intent, idempotency key, authority snapshot, and event together; dispatch asynchronously; persist receipts; reconcile ambiguous outcomes through authoritative reads. VaultOps initially uses the committed intent row as its durable outbox event, and a configured-tenant worker scans committed or uncertain intents after startup. Recovery reads provider state before retrying with the same idempotency key. Never hold a database transaction across provider network calls.

Cumulative refund caps use a tenant/merchant/charge reservation row. The row lock serializes concurrent reservations, which commit in the same transaction as the intent. Failed intents release their reservation in the same transaction as the status change. External prior totals are retained as a baseline and can only raise the effective reserved total.

Alembic is the only production schema evolution mechanism. Startup does not silently call create_all in production. Deployments apply reviewed migrations before serving, expose readiness/schema state, and maintain tested backup/restore. SQLite and PostgreSQL migration tests are required; RLS, concurrency, and outbox guarantees are tested on PostgreSQL.

Initial consolidated records cover run journal, closed-loop cycles, ForgeProof bundles, fast-loop patches, VaultOps intents/provider events, TITO turns or immutable artifact references, and audit/outbox receipts. External artifacts require a tenant-scoped record binding digest, location, retention, and access policy.

## Consequences

- One deployment owns migrations, pools, backups, and tenant context.
- SQLite remains useful but cannot claim database-enforced isolation.
- RLS supplements rather than replaces authorization and repository filters.
- Existing local files need explicit import or a documented reset when synthetic.
- Begin with a modular monolith schema; extraction is a later operational choice.

## Acceptance gates

1. All four pilot stores use shared repositories and no private database path; trusted TITO turns and their tenant/run ownership also survive process restart in shared persistence.
2. Alembic creates fresh SQLite and PostgreSQL schemas and upgrades the prior release.
3. PostgreSQL cross-tenant reads/writes fail even when a repository predicate is omitted.
4. Pool reuse cannot retain a prior request's tenant context.
5. Duplicate requests and worker restarts retain one idempotency identity and visible reconciliation; trusted inference commits a tenant/run/turn request intent before dispatch and reuses its upstream request ID on retry; concurrent workers must not create duplicate provider effects, and recovery must reconcile provider receipts.
6. Simultaneous refund reservations against one charge cannot exceed the cap; failed intents release their reserved amount.
7. Existing acceptance, API, smoke, web, and E2E checks remain green.
