# ADR-061: Purge VaultOps studies on source-family withdrawal

- **Status:** Accepted
- **Date:** 2026-12-05
- **Related:** ADR-050, ADR-060

## Context

VaultOps sealed studies and adjudication receipts bind to a source-family ID,
but the family registry withdrawal path previously invalidated trajectory
verification without removing the underlying study case material or receipt
payloads.

## Decision

When a registered family is withdrawn, find VaultOps study records whose
`protocol.cohort_ref` matches that family, tombstone their routing and finance
outcome receipts with `source_family_withdrawn`, and compare-and-delete each
study record in the same transaction as its receipt purge. Receipt-only orphan
rows are also tombstoned. The API reports study and receipt purge counts.

Enrollment and receipt issuance lock the registered family row and reject a
withdrawn family. Study reads check the withdrawal ledger and purge matching
records before returning them, closing the interval before the withdrawal
handler finishes fanout. Existing hosted VaultOps routes remain fail-closed.

Restore quarantine also compares each study's two exact source bindings with
the restored evaluation/retention grant ledger. A withdrawn or expired/missing
grant purges the study when no active replacement grant exists; receipts bound
to an inactive grant are purged with `consent_invalid` even if the study remains
valid under a replacement. Expired study retention purges the study with
`retention_expired`. Malformed source lineage or retention deadlines enter the
minimized review inventory and keep restore status at `review_required`.

## Consequences

- Source-family withdrawal removes local VaultOps study payloads and sealed
  receipt data while preserving minimal digest, version, and family tombstones.
- Current trajectory verification reports the matching VaultOps receipt as
  revoked with reason `vaultops_source_family_withdrawn`.
- The control does not prove deletion from external exports, backups, logs, or
  other provider copies.
- Restore quarantine applies this decision before runtime access; a clean
  source-family withdrawal scan alone is insufficient when study grants or
  retention are no longer valid.

## Verification

Synthetic API coverage creates and seals a study, withdraws its registered
family, checks study/receipt purge counts and tombstone lineage, and confirms
that the study cannot be re-enrolled or its receipt reissued under that family.
