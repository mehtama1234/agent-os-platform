# ADR-197: Validate purpose-grant withdrawal audit inputs at the ledger boundary

- **Status:** Accepted
- **Date:** 2026-12-06
- **Related:** ADR-185, ADR-186

## Context

The consent API validates grant IDs and its request model bounds withdrawal
reasons, but `PurposeConsentLedger.withdraw` is also callable directly. It
previously persisted actor and reason values without equivalent validation,
allowing malformed internal calls to create weak revocation audit records.

## Decision

Validate tenant, actor, grant ID, and reason before opening the write
transaction. Require nonblank tenant, actor, and reason values, enforce their
storage limits, require a canonical unpadded tenant ID and grant ID, and
persist trimmed actor and reason values.

## Consequences

The persistence boundary enforces the same audit shape regardless of caller.
Withdrawal remains possible for a grant whose immutable intent is corrupt, as
revocation must not depend on the grant being usable.
The HTTP route translates ledger validation failures into a structured 422
response rather than an internal server error.
