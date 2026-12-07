# ADR-188: Validate recovery custody timestamps

- **Status:** Accepted
- **Date:** 2026-12-06
- **Related:** ADR-180, ADR-182

## Context

Recovery custody attestations validated that a retention deadline had a
`tzinfo`, but not that its UTC offset was usable. An optional creation time
could also be malformed or future-dated, weakening the receipt's chronology.

## Decision

Retention and supplied creation timestamps must parse as timezone-aware ISO
8601 values with a defined UTC offset. Retention must be in the future, and a
supplied creation time cannot be future-dated. If omitted, creation time is
captured from the current UTC clock. Owner identifiers containing only
whitespace are rejected.

## Consequences

Malformed or future chronology claims fail before a custody receipt is
written. The timestamp checks do not authenticate the owner or verify external
storage controls; those remain attestation and independent-review boundaries.
