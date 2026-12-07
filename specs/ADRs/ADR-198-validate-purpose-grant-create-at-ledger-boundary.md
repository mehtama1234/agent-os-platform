# ADR-198: Validate purpose-grant creation at the ledger boundary

- **Status:** Accepted
- **Date:** 2026-12-06
- **Related:** ADR-185, ADR-197

## Context

The purpose-grant API validates request bodies with `PurposeGrantInput`, but
the ledger can also be called directly by internal code. `create` previously
indexed and persisted the supplied mapping without checking its exact field
set, canonical grant ID, purpose, source digest, actor, or aware expiry.

## Decision

Validate the full grant input at the ledger boundary before hashing or opening
a transaction. Require the exact six-field shape, supported purpose, canonical
lowercase tenant and grant identifiers, digest, nonblank bounded actor/source/agreement
references, and timezone-aware expiry. Trim actor and reference values before
binding the immutable grant intent.

## Consequences

Internal callers get deterministic `InvalidGrant` failures instead of
unhandled key/type errors or malformed persisted consent. Expiry is still
checked after idempotent replay lookup, preserving retries for existing grant
intents.
