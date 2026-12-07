# ADR-225: Reject orphan withdrawal cleanup events on read

## Status

Accepted

## Context

The owner history reader verified each cleanup event digest, but it treated a
validly digested `finished` event as complete even when the matching `started`
event was missing. Database constraints protect ordinary writes, but restore
or maintenance operations can expose malformed historical rows. ADR-224
already identifies orphan events during restored-target quarantine; the live
owner read must apply the same integrity rule.

## Decision

The owner history reader validates event identity, schema revision, status and
timestamp shape, digest, and uniqueness of each event type within an attempt.
A `finished` event without exactly one matching `started` event is reported as
`integrity_invalid`, never as complete. A valid start without a finish remains
`interrupted`; mismatched attempt identity remains integrity-invalid. The API
does not repair or discard malformed events.

## Acceptance criteria

1. A complete valid start/finish pair remains complete.
2. A valid start without a finish remains interrupted.
3. A validly digested orphan finish is reported as integrity-invalid.
4. Cross-tenant read/insert denial and immutable event behavior remain covered
   by PostgreSQL integration tests.

## Validation

Purpose-consent API integration tests pass, including the orphan-finish
regression. PostgreSQL 17 migration, tenant-isolation, restore, and offboarding
integration tests pass against a fresh scratch database. The repository suite
is run after this change.
