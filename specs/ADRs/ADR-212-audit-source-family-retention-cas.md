# ADR-212: Audit source-family retention compare-and-delete

## Status

Accepted

## Context

The lifecycle inventory covers several stores whose deletion depends on exact
source-family lineage: integrity receipts, ScottyStudio journal rows, VaultOps
study evidence, TITO training manifests, VaultOps intent payloads, and held-out
case exposure reservations. Their cleanup paths
use immutable receipt identities, source-family withdrawals, row revisions,
or creation timestamps to avoid deleting a changed row or preserving a
withdrawn derived artifact. Those contracts were not all required by the
static retention audit.

## Decision

Extend the retention audit to require the following repository-owned
compare-and-delete behavior:

- Integrity-receipt expiry matches tenant, receipt ID, digest, and deadline,
  and reports changed rows or missing tombstones. Family withdrawal requires
  a durable withdrawal marker, matches the receipt digest, and verifies every
  trigger-created tombstone.
- ScottyStudio source-family withdrawal locks the journal row, verifies the
  registered record digest and revision, writes a no-reuse tombstone, then
  deletes only that revision.
- VaultOps study deletion locks and matches the requested revision, tombstones
  adjudication and finance evidence in the same transaction, and confirms the
  study delete result.
- Case-exposure expiry matches the original `created_at` and reports rows
  changed since candidate selection.
- TITO manifest expiry validates the immutable storage-row identity, writes
  its authorization digest tombstone, compares the manifest digest at delete,
  and reports delete races.
- VaultOps intent expiry rereads and locks the candidate, checks its payload
  and recovery-attempt state, writes the no-replay identity tombstone, and
  compares intent, idempotency, claim, and payload values at deletion.
- Closed-Loop outcome expiry or grant withdrawal binds tombstone digests to
  event IDs and checks recorded timestamps before deletion. ForgeProof expiry
  compares the reviewed proof digest and deadline and verifies trigger-created
  tombstones.

The audit complements ADR-210's checks for purpose-use receipts and
product-artifact expiry. It remains a static check; it does not replace live
database concurrency rehearsals or external-copy deletion evidence.

## Consequences

Changes that remove these lineage checks, race reports, or tombstone
verification fail the retention inventory audit. The data inventory names the
expanded scope. Hosted releases remain held until field evidence is recorded.

## Validation

Retention inventory audit and `git diff --check` pass. No tests or database
race rehearsals were run.
