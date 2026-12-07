# ADR-196: Fail closed on malformed source-family resolution inputs

- **Status:** Accepted
- **Date:** 2026-12-06
- **Related:** ADR-079, ADR-195

## Context

`resolve_verified_records` accepts persisted-record checks from internal
callers. Its product coverage and optional VaultOps source-binding comparison
constructed sets directly from untyped values. An unhashable product or
binding identity could raise `TypeError` rather than return an unresolved
result.

## Decision

Validate the four check objects and string product identities before set
operations. When a registered family includes exact VaultOps sources, require
the resolved binding list to have the expected cardinality and validate each
source reference and lowercase SHA-256 digest before comparing identities.
Malformed evidence returns an `unresolved` status; it never becomes a match.

## Consequences

Untrusted internal resolution inputs now have deterministic fail-closed
behavior. A verified record match still establishes only persisted identity;
it does not verify external source authority or provenance.
