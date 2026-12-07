# ADR-057: Idempotent source-family concurrency

- **Status:** Accepted
- **Date:** 2026-12-05
- **Related:** ADR-050

## Context

Source-family registrations and withdrawals are immutable tenant records. The
registry checked for an existing row before inserting, but concurrent retries
could both observe absence and race on the primary key. The losing request
reported a conflict even when it carried the exact same registration or
withdrawal intent.

## Decision

After a registration insert hits a uniqueness violation, reload the family
under the same tenant scope. Treat the retry as idempotent only if the committed
registration digest exactly matches the attempted intent; otherwise preserve
the conflict. After a withdrawal insert races, reload the family and return the
committed withdrawal only when the family is now withdrawn. Other integrity
errors remain errors. The first committed withdrawal remains authoritative when
concurrent callers provide different reasons.

## Consequences

- Concurrent identical owner retries converge on one immutable registration or
  withdrawal record.
- A different registration reusing the family ID remains a conflict; duplicate
  member assignments across families remain conflicts.
- This is database idempotency only. It does not prove the external authority
  referenced by the owner or establish partner approval.

## Verification

Synthetic SQLite integration tests issue concurrent duplicate registration and
withdrawal calls and verify both callers receive the same committed identity.
PostgreSQL uniqueness constraints provide the same arbitration mechanism; hosted
database and owner operations still require deployment evidence.
