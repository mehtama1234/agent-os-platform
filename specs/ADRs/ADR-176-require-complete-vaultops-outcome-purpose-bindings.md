# ADR-176: Require complete VaultOps outcome purpose bindings

- **Status:** Accepted
- **Date:** 2026-12-06
- **Related:** ADR-157, ADR-173, ADR-175

## Context

VaultOps finance outcome receipts are authorized against every enrolled source
snapshot for both evaluation and retention. Receipt issuance already writes
those bindings, but the shared receipt parser accepted a structurally valid
receipt containing only one purpose for a source. Training validation,
trajectory evidence verification, and restore quarantine rely on this parser,
so incomplete receipts could survive downstream checks.

## Decision

The shared parser now requires a unique binding group for each
`(purpose, source_ref, source_sha256)` identity, valid 32-character lowercase
hex grant IDs, and both evaluation and retention bindings for every source
pair present in the receipt. Missing, duplicated, or malformed purpose groups
are unresolved lineage and fail closed in reads, training preparation,
trajectory evidence verification, and restore reconciliation.
Consumers that can read the sealed study also require the receipt's source pairs
to match its exact two source snapshots, rather than accepting any active source
grants attached to the receipt.

## Consequences

All consumers of the shared parser apply the same complete-purpose rule.
Existing malformed receipts require owner review and cannot authorize a
dependent training manifest or trajectory evidence. This validates repository
lineage only; it does not establish external source authority, partner approval,
or hosted readiness.
