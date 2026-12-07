# ADR-136: Align VaultOps receipt issuance with read validation

- **Status:** Accepted
- **Date:** 2026-12-06
- **Related:** ADR-123, ADR-125, ADR-127, ADR-133

## Context

VaultOps receipt reads reject malformed revision types, digests, lineage, and
timestamps. Receipt writers did not enforce all of those invariants before
inserting. In particular, Python equality treats `True` as equal to integer
revision `1`, so a malformed routing receipt could be stored successfully and
then fail its own currentness check when read. Corrupt study `protocol` or
`cases` shapes could also escape as attribute errors during issuance.

## Decision

Validate routing receipt object/version, exact integer study revision, digest
fields, and bounded source-family identity before persistence. Require finance
adjudication timestamps to be parseable and timezone-aware before persistence.
Use controlled validation failures for non-canonical receipt JSON. Guard study
protocol/case lookup by expected object shapes and bind routing receipt seal and
judgment timestamps to timezone-aware values. Keep all existing sealed-revision,
snapshot, latest-judgment, role-separation, retention, family, and exact-grant
checks.

## Consequences

Newly stored receipts satisfy the same key type and timestamp invariants as
receipt reads, so issuance cannot succeed with a row that immediately conflicts
on retrieval. This is local data integrity, not external authority or finance
evidence verification.
