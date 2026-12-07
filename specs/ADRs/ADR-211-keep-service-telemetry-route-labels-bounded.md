# ADR-211: Keep service telemetry route labels bounded

## Status

Accepted

## Context

Service request telemetry is tenant-scoped and aggregates request counts,
errors, and latency by route and minute. Persisting concrete URL paths could
capture record IDs or other request-specific identifiers in an operational
metrics store. The API middleware currently selects Starlette's registered
route template, and the retention worker deletes metrics after 30 days, but
the retention inventory audit did not pin either invariant.

## Decision

Keep the telemetry call site bound to the registered route template and never
pass `request.url.path` as the metric label. Continue limiting labels to 256
characters and running the 30-day tenant-scoped retention worker in staging
and production for configured tenant tokens. Extend the static retention audit
to require the route-template call site, worker wiring, and expiration cutoff
for both request metrics and operational snapshots. Document these behaviors
in the retention inventory.

## Consequences

The inventory audit detects regressions that begin storing concrete request
paths or stop scheduling telemetry cleanup. This check does not prove that the
worker is running in a hosted environment; the field rehearsal must still
record deployed retention evidence.

## Validation

Retention inventory audit and `git diff --check` pass. No tests or hosted
worker rehearsal were run.
