# ADR-175: Reconcile VaultOps outcome grants on TITO restore

- **Status:** Accepted
- **Date:** 2026-12-06
- **Related:** ADR-149, ADR-157, ADR-173

## Context

PostgreSQL restore quarantine verified TITO manifests against their own exact
grants, capture turns, source-family member, and the VaultOps outcome receipt
digest and sealed study. It did not recheck the outcome receipt's separate
evaluation/retention grant bindings or the study's current retention deadline.
A backup could therefore restore a TITO source and dependent job after the
authority supporting the VaultOps outcome had expired or been withdrawn.

## Decision

Before preserving a restored TITO manifest, restore quarantine validates the
finance receipt's grant-binding shape and digest, checks each exact grant's
intent, purpose, source reference, source digest, withdrawal, and expiry, and
verifies that the retention grant covers the sealed study's retention deadline.
It also requires receipt/study retention parity and a timezone-aware future
study deadline. Expired outcome authorization or retention marks the manifest
ineligible for dependent restored jobs and purges it to a digest-only
tombstone. Missing or inconsistent grant lineage and malformed deadlines
remain unresolved review and keep restore custody closed.

## Consequences

Restore cannot treat the receipt digest alone as current outcome authority.
This is repository verification of restored database state; it does not prove
external provider deletion or authorize hosted TITO/RL operation.
