# ADR-062: Purge verified ScottyStudio runs on family withdrawal

- **Status:** Accepted
- **Date:** 2026-12-05
- **Related:** ADR-050, ADR-058, ADR-061

## Context

Source-family withdrawal already invalidated trajectory receipts and purged the
CiteDesk, ForgeProof, and VaultOps payloads linked to a family. The fourth
product reference, a ScottyStudio run stored in `run_journal`, remained in the
tenant store. Deleting a generic run by a caller-supplied family label would
risk erasing an unrelated record.

## Decision

For the registered `scottystudio` member only, compare the tenant run's product,
run ID, canonical document digest, and journal revision with the immutable
registered member. If they still match exactly, delete the run and append an
immutable tenant tombstone containing its family, digest, version, purge reason,
and time. Identity mismatches are retained for owner review and do not authorize
deletion. The withdrawal response reports the count of verified runs purged.

When a verifier cannot find a run, it checks the tombstone and reports the exact
matching identity as revoked. The database rejects reinsertion of tombstoned
tenant/run IDs. The PostgreSQL migration enables forced RLS for tombstones and
installs the same reuse guard as the SQLite path.

## Consequences

- A withdrawn family can no longer leave an exactly matched ScottyStudio run
  payload in the tenant journal or recreate the same run ID.
- Stale member claims and changed run snapshots remain untouched and cannot be
  mistaken for a verified family purge.
- This is repository-side deletion evidence only; it says nothing about
  backups, logs, or external copies.

## Verification

Synthetic four-product coverage withdraws a registered family, checks the run
row is erased, confirms the trajectory verifier returns the digest-bound
revocation tombstone, and verifies the database rejects reuse of that ID.
