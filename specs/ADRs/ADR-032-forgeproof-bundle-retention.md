# ADR-032: ForgeProof Bundle Retention

- **Status:** Accepted (repo-only lifecycle controls)
- **Date:** 2026-12-05
- **Related:** ADR-014, ADR-023, ADR-029, ADR-031

## Context

ForgeProof stores the candidate diff, verifier outcome, and locked-test digest in
tenant-scoped bundles. The record is useful for evidence verification, but before
this change it had no expiry or owner-run deletion path. A global default would
invent a retention promise for every tenant, while inferring a deadline from a
source-family label would not establish that the source policy applies to this
derived artifact.

## Decision

An operator configures `FORGEPROOF_RETENTION_DAYS` as a JSON mapping from tenant
ID to an approved integer day count (1–36500). There is no default. Each new
bundle stores the resulting absolute `retention_until` in both its immutable row
and returned proof document. Missing or malformed legacy deadlines are never
deleted automatically. After the owner records the retention decision, the purge
command can assign missing legacy deadlines from the original `created_at` plus
the explicit tenant policy; it never extends or rewrites an existing deadline.

ForgeProof bundle listing and verifier checks reject missing, malformed, expired,
or payload/row-mismatched deadlines. The tenant-scoped daily retention command supports dry-run
and apply. Apply assigns missing deadlines only from the explicit tenant map,
then deletes expired rows using compare-and-delete on tenant, bundle ID, digest,
and deadline. Database triggers permit only this one-time legacy deadline
assignment, prevent other updates and premature deletion, and append immutable tombstones containing only the tenant,
bundle ID, proof digest, and purge time. Forced PostgreSQL RLS applies to the
tombstone table. Tenant offboarding remains a separately guarded erasure path.

## Operational boundary

The approved horizon, purge schedule, and deletion review belong to the account
owner. An application tombstone does not prove erasure from backups, logs,
operator exports, or other external copies. Hosted ForgeProof execution and
evidence routes remain disabled by their existing gates; this ADR does not
qualify a sandbox or authorize partner data.

## Acceptance

Migration tests cover SQLite parity and the new schema. Synthetic lifecycle
tests cover configured deadlines, expiry rejection, dry-run/apply behavior,
cross-tenant isolation, database-enforced expiry, and immutable tombstones.
