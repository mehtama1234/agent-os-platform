# ADR-179: Validate persisted purpose grant IDs

- **Status:** Accepted
- **Date:** 2026-12-06
- **Related:** ADR-117, ADR-166

## Context

Purpose grant request models require 32-character lowercase hexadecimal IDs,
but the database constraint only enforces the stored string length. A restored
or otherwise malformed row could therefore keep a valid intent digest and be
reported active by ledger reads because the ID itself is not part of the
intent digest.

## Decision

The shared purpose-grant validator now checks the canonical ID format whenever
the row includes its grant ID. `PurposeConsentLedger` reads full rows and
therefore reports malformed IDs as `invalid`; direct SQL readers using complete
rows also fail closed. Internal checks that select only intent columns must
continue to validate their externally supplied typed grant ID at the call site.

## Consequences

Malformed persisted grant IDs cannot authorize ordinary ledger reads and
fail-closed readers. Existing rows require owner review and must be replaced
with a fresh immutable grant ID after authority is reconciled. This is a
repository integrity check, not evidence of external consent or provider
deletion.
