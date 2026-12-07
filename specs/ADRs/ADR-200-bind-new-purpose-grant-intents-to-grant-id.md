# ADR-200: Bind new purpose-grant intents to their grant ID

- **Status:** Accepted
- **Date:** 2026-12-06
- **Related:** ADR-166, ADR-198

## Context

The immutable purpose-grant digest covered purpose, source identity, agreement
reference, grantor, and expiry, but omitted the row's grant ID. A persisted ID
rewrite could therefore retain a matching digest. Existing grant rows use the
legacy digest, and multiple readers revalidate grants from compact SQL
projections.

## Decision

New grants include grant ID in the immutable intent digest. Revalidation
accepts either the new ID-bound digest or the exact legacy digest for
backward-compatible rows. An ID-bound digest cannot validate without the grant
ID; compact internal queries now include that field. Idempotent retries accept
the matching legacy digest only after the stored row itself passes revalidation.

## Consequences

New grant intents detect ID changes without rewriting immutable legacy rows or
requiring a table migration. Legacy rows remain compatible but retain their
historical digest limitation until they expire or are withdrawn.
