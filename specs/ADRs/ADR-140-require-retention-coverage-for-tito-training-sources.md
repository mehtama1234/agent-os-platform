# ADR-140: Require retention coverage for TITO training sources

- **Status:** Accepted
- **Date:** 2026-12-06
- **Related:** ADR-116

## Context

TITO job admission already requires each retention grant to cover the manifest's
declared retention deadline. The earlier preparation and manifest registration
paths only checked that capture retention grants were currently active. They
could persist a manifest whose captured turns were authorized for a shorter
period than the derived training source claimed.

## Decision

Preparation validation and the transactional manifest registration check must
require every capture retention grant and the manifest retention grant to be
timezone-aware and expire no earlier than the manifest retention deadline.
Registration repeats the condition while grants are locked so grant
withdrawal, expiry, and manifest persistence cannot produce divergent results.
Job admission keeps its existing independent check.

## Consequences

An inconsistent source is rejected before it becomes a persisted training
manifest. Equality at the deadline is allowed; the source is no longer eligible
at that deadline. This does not extend retention authority or authorize
training. Hosted TITO and RL routes remain held.
