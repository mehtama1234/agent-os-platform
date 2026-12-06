# ADR-024: TITO Payload Retention with No-Resample Tombstones

- **Status:** Accepted (repo-only implementation)
- **Date:** 2026-12-05
- **Related:** ADR-009, ADR-017, ADR-019, ADR-020, ADR-083, ADR-094, ADR-096, ADR-097

## Context

Token-exact inference turns persist prompt/output token IDs, sampling
log-probabilities, and generated content. The completion-intent table separately
records an idempotency hash and stable upstream request ID so ambiguous retries do
not resample. Before this change, the turn and request tables had no owner-run
retention path. Deleting both rows would make the same logical run/turn eligible
for a fresh provider call, while deleting only the payload without an explicit
state would cause a retry to fail as an unexplained missing record.

## Decision

Add nullable `purged_at` markers to tenant-scoped TITO turns and completion intents.
The existing owner purge accepts an explicit per-tenant retention horizon and
supports dry-run and apply. It selects only expired turns with valid timezone-aware
timestamps, scrubs their payloads to `{}`, stamps the turn tombstone, and stamps a
matching completion intent in the same transaction. Malformed timestamps are
reported for owner review and are not changed. Candidate and changed key lists are
reported only as SHA-256 digests.

Turn reads omit tombstones. An identical completion retry against a tombstoned
intent returns HTTP 410 without contacting the inference provider. A retry with
different input remains a 409 idempotency conflict. Direct turn re-recording stays
blocked by the retained tenant/run/turn primary key. Request hashes and stable
upstream IDs remain available as no-resample operational metadata; their retention
period and provider-side deletion are separate policy decisions.

## Consequences and limits

- This is a tenant-scoped application-store payload purge, not complete data
  erasure. Derived journal jobs/checkpoints, external provider copies, logs,
  backups, and exports remain separate lifecycle gates.
- Owners must set a policy-approved horizon for each tenant and run the purge after
  restore before serving traffic. Restore-time quarantine is outside this ADR's
  scope; ADR-083 adds restore quarantine for TITO payloads, ADR-094 covers
  withdrawn-family TITO payloads, and ADR-096/097 bind the quarantine results to
  recovery custody evidence.
- Hosted data-purpose routes remain fail-closed. The feature does not create
  training consent or qualify an inference provider.
- Timestamps are ingestion/capture times, not the upstream model's time.

## Acceptance

Synthetic SQLite coverage verifies dry-run/apply, payload scrubbing, preserved
no-resample identity, 410-style expired request state, changed-input conflict,
tenant isolation, malformed timestamp review, and Alembic upgrade. The full
acceptance/backend suite, production dry-run smoke, frontend build, and Playwright
suite must remain green. PostgreSQL RLS/migration evidence is run in CI; no live
provider or partner data is used.
