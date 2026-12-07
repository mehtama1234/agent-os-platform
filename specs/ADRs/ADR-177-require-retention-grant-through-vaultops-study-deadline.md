# ADR-177: Require retention grant through the VaultOps study deadline

- **Status:** Accepted
- **Date:** 2026-12-06
- **Related:** ADR-123, ADR-133, ADR-173, ADR-175, ADR-176

## Context

VaultOps study enrollment required active exact-source evaluation and retention
grants, but it did not require the retention grants to last through the study's
declared retention deadline. Finance outcome receipt issuance and read checks
also checked grant activity without consistently enforcing that coverage.
This could leave a study or receipt claiming a retention window unsupported by
its exact-purpose authority.

## Decision

Enrollment computes the study retention deadline once and selects an active
exact-source retention grant whose timezone-aware expiry covers it. If no such
grant exists, enrollment fails closed. Receipt issuance selects and rechecks a
qualifying grant while locking it. Receipt currentness checks also treat a short
retention grant as unresolved lineage instead of serving it as current.
Evaluation grants still need to be active at the point of use; they do not need
to cover the retention interval. The hosted study loader and owner retention
dry-run use the same coverage check for existing studies. Consent-invalid
studies are compare-and-deleted on read or reported for owner cleanup; invalid
or missing study deadlines remain review items rather than being interpreted as
expired.

## Consequences

Every newly enrolled hosted study binds exact retention authority through its
declared deadline, and outcomes cannot be issued or read as current if that
authority is insufficient. This is a software gate; it does not establish that
an external provider, backup, or export actually deletes data at the deadline.
