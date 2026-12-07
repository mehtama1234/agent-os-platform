# ADR-141: Check TITO grants at registration time

- **Status:** Accepted
- **Date:** 2026-12-06
- **Related:** ADR-116, ADR-140

## Context

TITO manifest registration accepts a caller-provided `created_at` value for
the immutable record. It also repeated grant checks under transaction locks,
but compared expiry against that supplied timestamp. A stale timestamp could
therefore make an expired grant appear valid in the final persistence check.

## Decision

Keep `created_at` as record metadata. After locking all exact grant rows and
reading withdrawal state, capture the current UTC wall clock and compare every
grant expiry and the manifest retention deadline to it. This prevents time
spent in preparation or lock waits from making an expired authorization appear
current. The preparation check remains an early validation; the final locked
transaction check is authoritative for persistence.

## Consequences

Grant expiry cannot be extended by backdating a manifest's creation timestamp
or by waiting on row locks. Manifest retention cannot expire during those waits
and still be treated as current. These checks do not change the stored timestamp
or grant terms. Hosted TITO and RL routes remain held.
