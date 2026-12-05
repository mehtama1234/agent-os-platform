# ADR-025: Scrub Derived Training Jobs on Source Revocation

- **Status:** Accepted (repo-only implementation)
- **Date:** 2026-12-05
- **Related:** ADR-018, ADR-019, ADR-022, ADR-023, ADR-024

## Context

Training jobs persist source manifests, rollout traces, scores, holdouts, and
checkpoint material in the tenant journal. Existing grant and trajectory checks
withheld the checkpoint from API responses after source withdrawal, grant expiry,
or source mutation, but the stored job still retained the derived payload. Read
denial alone did not meet the application's own erasure boundary.

## Decision

When a training grant is withdrawn, a trajectory is revoked, or a job read detects
an inactive exact-source binding, find tenant-scoped jobs that reference that
source and append immutable invalidation events for their source bindings. Replace
the journal job document with a minimal tombstone using compare-and-swap. The
tombstone records only the job and tenant IDs, a reason code/time, hashes of the
source bindings and checkpoint reference, and the application-erasure result. It
does not retain source manifests, rollouts, holdouts, scores, or checkpoint payload.
Repeated fanout is idempotent; conflicting revisions are re-read and retried.

The tombstone marks external checkpoint deletion as unverified. This implementation
does not have a provider deletion API for remote Tinker checkpoints, nor does it
erase copies in logs, backups, exports, other derived stores, or provider caches.
Keep hosted data routes fail-closed until those are addressed.

## Consequences and limits

- Revocation now performs application-side fanout when called through the consent
  withdrawal or trajectory revocation routes. Grant expiry and source mutation are
  caught on the next job read; a scheduled scanner is future work.
- Existing immutable `training_invalidations` rows preserve exact audit bindings
  and reason codes; the tombstone keeps only binding/checkpoint digests.
- A compare-and-swap conflict can leave a job for the next scan/read retry. A
  periodic reconciliation worker and restore-time quarantine are not included.
- This is not external or legal erasure. Owners must retain the named provider,
  backup, log, and export deletion tasks and evidence.

## Acceptance

Synthetic tests verify immediate withdrawal fanout, source-revocation fanout,
job payload scrubbing, retained invalidation evidence, idempotent reads, and
continued rejection of reuse. The full application suite, dry-run smoke, frontend
build, Playwright suite, PostgreSQL RLS/migration checks, and CI container build
must remain green. No partner data or external provider access is used.
