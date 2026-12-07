# ADR-035: Scrub Routing Releases During Restore Quarantine

**Status:** Implemented in the restore purge; external provider deletion remains unverified.

## Context

ADR-034 scrubs VaultOps release evaluations and active routing state when a
training job is revoked in the running service. A database restore can reintroduce
the pre-revocation release records along with an ineligible training job. The
owner-run restore purge must therefore reconcile dependent release data before
runtime database access is restored.

## Decision

- During dry run, count release evaluations and active routing references that
  depend on each ineligible training job.
- During apply, tombstone matching candidate/incumbent evaluation payloads, remove
  matching active stack references, append digest-only invalidations, and redact
  matching history targets/reasons in the same restore transaction.
- Include the changed journal keys in the restore fingerprint exclusions, so the
  restore comparison excludes only rows intentionally transformed by quarantine.
- Keep runtime access revoked until the owner separately reviews the sanitized
  restore. Preserve `external_checkpoint_deletion: not_verified`.

## Consequences and limits

The PostgreSQL restore rehearsal verifies that ineligible jobs and their release
artifacts are scrubbed before release. Provider checkpoints, other stores,
backups, logs, and exports are outside this control and require separate
reconciliation and deletion evidence. Synthetic test data is used; hosted
partner data and account-owner restore evidence remain absent.
