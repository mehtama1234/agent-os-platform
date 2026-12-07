# ADR-145: Scrub training before live TITO withdrawal purge

- **Status:** Accepted
- **Date:** 2026-12-06
- **Related:** ADR-116, ADR-144

## Context

Purpose-grant withdrawal and source-family withdrawal immediately removed
matching TITO manifests or captured turns before the training-job fan-out
tombstoned dependent jobs and local release artifacts. A cleanup failure could
therefore leave derived state after its source rows had already been erased.

## Decision

Run both purpose-grant training-job revocation passes immediately after the
grant is withdrawn and before the remaining source-store cleanup. On
source-family withdrawal, run the family/job scrub before purging purpose-bound
runs and the family-bound TITO manifest and turn rows. A failed trajectory-to-
family inventory also means the dependency set is incomplete. If job cleanup or
that inventory needs review, return the normal incomplete cleanup status and
hold related TITO source deletion for an idempotent retry. Grant/family
withdrawal itself remains immediate, so request-time authorization fails closed
while cleanup is pending.

## Consequences

Successful withdrawal tombstones dependent application jobs and scrubs local
release artifacts before their TITO sources disappear. Failed cleanup preserves
the TITO source material for retry while the withdrawn grant or family remains
unusable. This is local application cleanup only; external provider, checkpoint,
backup, and log deletion remain unverified.
