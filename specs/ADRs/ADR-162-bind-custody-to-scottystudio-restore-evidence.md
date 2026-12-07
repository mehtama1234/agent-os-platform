# ADR-162: Bind recovery custody to ScottyStudio restore evidence

- **Status:** Accepted
- **Date:** 2026-12-06
- **Decision owners:** Platform engineering

## Context

ADR-161 added ScottyStudio withdrawal reconciliation to restore quarantine and
excluded the exact transformed run IDs from source/restore fingerprint
comparison. The recovery-manifest custody registrar still accepted the prior
format without checking that fingerprint exclusion or the ScottyStudio
candidate, purge, and review counts. It also did not validate the aggregate
source-family quarantine status, including Closed-Loop intent and outcome
review gates.

## Decision

Advance the PostgreSQL recovery manifest and custody attestation formats to
v7. Require the recovery manifest to name the ScottyStudio fingerprint
exclusion. Require custody registration to validate candidate, purged, and
review counts and their minimized identity digests; require source-family
quarantine to be clean or purged with no unresolved generic lineage,
Closed-Loop intent, or outcome review. Bind the source-family quarantine
summary and the ScottyStudio fields into SHA-256 evidence in the custody
attestation. Require candidate and purge counts to agree for every registered
product restore-quarantine path, and hash the full set of count pairs into the
attestation. This prevents a v7 manifest from receiving owner custody when an
adapter reports candidates it did not purge (or purges without matching
candidates). The manifest builder must require these source counts rather
than defaulting missing adapter fields to zero.

## Consequences

Recovery custody now records and validates the source-family restore controls
and candidate/purge parity across registered product paths as part of its
acceptance boundary, and the manifest builder now fails if an adapter omits any
paired count. Older manifests are no longer accepted by the current registrar;
a fresh v7 recovery rehearsal is required. The format change does not establish
hosted restore qualification or external-copy deletion.
