# ADR-178: Linearize hosted VaultOps study reads

- **Status:** Accepted
- **Date:** 2026-12-06
- **Related:** ADR-109, ADR-123, ADR-133, ADR-177

## Context

Hosted VaultOps study reads loaded the study and then checked source-family
withdrawal and purpose grants through separate reads. They did not revalidate
the exact VaultOps source-family members against the study's support and billing
snapshots. A concurrent withdrawal or stale lineage could therefore race the
authorization decision.

## Decision

Hosted study reads now validate within one database transaction. PostgreSQL
locks the source-family registration and exact source members first, then the
matching evaluation and retention grants in grant-ID order, and locks the study
row last. The transaction rejects family withdrawal, missing or changed source
members, invalid or withdrawn grants, retention grants that do not cover the
study deadline, and an expired deadline. It also compares the final study row
with the originally loaded revision and document. Changed rows return `409` for
retry; withdrawn or consent-invalid studies are compare-and-deleted and return
`410`; malformed deadlines remain owner-review holds.

## Consequences

The hosted read decision is ordered against family/grant withdrawal and study
updates. The tenant study list skips individually unavailable, changed, or
review-held rows while advancing from the last scanned row, so one held study
does not block the rest of a page. Local synthetic study behavior is unchanged.
This is repository-side authorization; it does not establish provider export
completeness, external retention, or deletion from backups and exports.
