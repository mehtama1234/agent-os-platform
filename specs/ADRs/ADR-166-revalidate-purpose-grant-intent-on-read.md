# ADR-166: Revalidate purpose-grant intent on read

- **Status:** Accepted
- **Date:** 2026-12-06
- **Decision owners:** Platform engineering

## Context

Purpose grants persist an `intent_sha256` over the exact purpose, source
reference and digest, agreement reference, grantor, and expiry. Grant lookup and
authorization paths, restore quarantine, owner-retention readers, and
transactional capture/publication guards previously trusted row fields without
recomputing that digest. A restored or otherwise
corrupted row could therefore appear active or escape lineage review with
fields different from the original authorized intent.

## Decision

Recompute the canonical intent digest in the shared grant record constructor.
Any digest mismatch, malformed field encoding, or malformed expiry yields
`status: invalid`, which makes all authorization helpers reject the grant.
Direct SQL readers in restore
quarantine, owner retention, Closed-Loop, TITO, VaultOps receipts, and ForgeProof
capture use the same shared validator and preserve mismatches as review-required
lineage. When an owner withdraws an invalid grant,
persist the withdrawal and run cleanup fanout for every purpose family by the
immutable grant ID. Return `202` with a `grant_integrity` review marker until
the original authority and lineage are reconciled.

## Consequences

Grant reads, active-grant lookup, use-receipt creation, bundled authorization,
restore quarantine, and owner-retention lineage checks share one
intent-integrity decision. Invalid grants cannot gain access by changing their
persisted fields, and a corrupted purpose value does not suppress cleanup
fanout. No external authority or hosted behavior is established by this local
change.
