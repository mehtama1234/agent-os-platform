# ADR-132: Bound VaultOps export role identities

- **Status:** Accepted
- **Date:** 2026-12-06
- **Related:** ADR-125, ADR-131

## Context

The handoff verifier compares configured identity strings to check role
separation, but several response models left enrollment, sealing, review, and
finance-adjudicator identities as unbounded strings. This allowed malformed
exports to use values that the API's normal operator identity fields would
reject.

## Decision

Use the existing bounded `Identifier` type for enrollment/sealing identities,
routing-review actors, and finance adjudicators. Apply the same canonical
non-empty, whitespace-trimmed, 160-character validation to every identity the
handoff verifier compares. Include `StudyEntry` and `FinanceOutcomeReceipt` in
the VaultOps OpenAPI parity audit.

## Consequences

Role checks now operate on consistently bounded operator identifiers in both
the live API and offline handoff. The values remain configured identity labels,
not proof of distinct individuals or independent organizations.
