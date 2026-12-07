# ADR-174: Recheck VaultOps outcome on TITO source validation

- **Status:** Accepted for point-in-time source validation
- **Date:** 2026-12-06
- **Related:** ADR-157, ADR-173

## Context

TITO source validation checked persisted turn and family rows in one
transaction, then resolved the VaultOps receipt through a separate database
connection. A change between those reads could make a caller combine an old
source snapshot with a newer outcome snapshot.

## Decision

Allow source validation to receive a transaction-bound outcome verifier. When
provided, PostgreSQL locks the exact capture turns, source-family registration,
and source-family member while validating them, then invokes the VaultOps
resolver on that same connection. The resolver locks the study, receipt, and
outcome grants in its documented order. Failure or an absent current outcome
returns invalid. The API source-invalidation path and idempotent manifest-read
path use this option.

After outcome validation, the point-in-time check locks the manifest's exact
training, retention, and capture grants in grant-ID order and repeats outcome
validation before its final expiry timestamp. This closes expiry during those
grant-lock waits while preserving the product-adapter lock order.

This is a point-in-time lineage check; it does not atomically span a later
external provider call. Hosted TITO/RL routes remain held.

## Consequences

Source, family, and product outcome checks no longer combine separate database
snapshots for these paths. The broader product adapter still must satisfy all
ADR-157 admission, dispatch/checkpoint, retention, and restore requirements.
