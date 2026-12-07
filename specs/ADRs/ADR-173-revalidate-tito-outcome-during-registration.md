# ADR-173: Revalidate TITO outcomes during registration

- **Status:** Accepted for the VaultOps adapter
- **Date:** 2026-12-06
- **Related:** ADR-118, ADR-141, ADR-157, ADR-171

## Context

TITO registration checked its outcome before opening the persistence
transaction. The transaction then rechecked family membership, capture rows,
and exact TITO grants, but did not resolve the product receipt again. A receipt
or parent study could therefore be withdrawn, changed, or have its authority
expire between preparation and manifest persistence.

## Decision

Require a transaction-bound outcome verifier for manifest registration. After
locking the source-family registration and member and revalidating exact turn
payloads, registration resolves the current VaultOps receipt and sealed parent
study using the same database connection. The resolver locks the study before
the receipt, then locks outcome grants in ID order and validates current
digests, role separation, grant expiry, and the study's retention deadline.
Only then may registration lock and validate the manifest's own exact
purpose grants and persist it. A missing transaction-bound verifier fails
closed.

## Consequences

The VaultOps outcome cannot change between its final transactional
verification and manifest persistence. The route's earlier preparation check
remains useful for fast feedback but is not the persistence authorization.
This closes only the registration hook for the VaultOps adapter; admission,
dispatch/checkpoint, owner-retention, and restore criteria in ADR-157 remain
required. Hosted TITO and RL routes remain held.
