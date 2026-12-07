# ADR-034: Scrub Routing Releases on Training Revocation

**Status:** Implemented in application persistence; provider deletion remains unverified.

## Context

Revoking a training grant already tombstones the derived training job. A VaultOps
routing release can still retain the corresponding stack reference, evaluation
suite, decisions, evidence identifiers, and operator history. Read-time filtering
alone could allow a stale release to become eligible again if a matching grant
were later restored.

## Decision

- When a source-bound training job is tombstoned, find every tenant release
  evaluation whose candidate or incumbent references that job and replace its
  payload with a digest-only tombstone.
- Remove matching references from the persisted active stack with compare-and-swap,
  increment the logical revision, and append an invalidation containing only the
  evaluation ID, a reference digest, a bounded reason, and timestamp.
- Redact matching release history target identifiers and operator reasons.
- Return HTTP 410 when an operator requests an evaluation whose payload was purged.
- Preserve `external_checkpoint_deletion: not_verified`; this mechanism proves only
  application-side cleanup.

## Consequences and limits

Grant withdrawal, expiry, source mutation, and trajectory revocation that trigger
the existing job scrub path also scrub dependent release evaluations. Synthetic
tests cover withdrawal, state stack removal, history redaction, and evaluation
read denial. This does not delete provider checkpoints, backups, logs, or exports.
