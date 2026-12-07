# ADR-128: Bind VaultOps source coverage to the study snapshot

- **Status:** Accepted
- **Date:** 2026-12-06
- **Related:** ADR-123, ADR-126, ADR-127

## Context

A VaultOps source-coverage attestation bound the partner query and manifest
digests, window, counts, and omission reasons, but did not include the immutable
study snapshot digest. The API stored the attestation inside one study document,
yet the attestation's own digest could be replayed into another cohort with the
same counts and source-window metadata without changing its signature fields.

## Decision

Include the enrolled study's `snapshot_sha256` in the source-coverage attestation
and in the signed submission digest. Validate this binding when accepting an
idempotent owner retry, sealing, producing results, and exporting a study. The
local handoff verifier requires the attestation snapshot to equal the study
export snapshot and includes it in both digest checks. CI schema parity now
covers source-coverage submission and attestation models.

Legacy stored attestations without a snapshot binding fail closed and require
source-coverage owner review and re-attestation before the study can be sealed
or exported. The verifier still treats query completeness and partner source
authority as owner claims.

## Consequences

A coverage packet is cryptographically bound to the exact normalized cohort
snapshot used for enrollment. This prevents cross-study replay at the software
lineage boundary but does not prove the query ran, the manifest is complete, or
the account owner had authority to supply the records.
