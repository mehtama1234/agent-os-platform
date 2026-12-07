# ADR-124: Advance VaultOps study cursors after consent filtering

- **Status:** Accepted
- **Date:** 2026-12-06
- **Related:** ADR-061, ADR-123

## Context

The hosted VaultOps study list scans a bounded database page and then hides
studies whose current consent check fails. Its continuation cursor was computed
from the filtered results. If the entire scanned page was hidden, the response
contained no cursor even when more rows remained, preventing clients from
reaching later studies.

## Decision

Compute the continuation cursor from the last database row scanned, before
consent filtering. The cursor therefore advances across hidden rows while the
response continues to expose only studies that pass current authorization and
retention checks.

## Consequences

Authorized clients can continue through the collection when pages contain only
unavailable studies. The cursor exposes only the existing opaque study ID; it
does not change visibility or consent policy.
