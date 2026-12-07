# ADR-153: Hold TITO turn purge on manifest review

- **Status:** Accepted
- **Date:** 2026-12-06
- **Related:** ADR-144, ADR-145, ADR-152

## Context

Live grant/family withdrawal and owner retention scrubbed dependent jobs before source cleanup, but could still delete captured turns after the source-manifest purge found unresolved lineage. Owner retention also deleted capture payloads before checking live manifest-to-capture grant bindings, removing evidence needed to explain a mismatch.

## Decision

Live withdrawal holds matching capture-turn deletion when manifest cleanup reports unresolved rows. Source-family withdrawal follows the same ordering for family-bound turn payloads. In the owner retention sweep, dependent jobs are scrubbed first, training manifests are reconciled and eligible manifests purged while capture payloads are available, then capture payload retention runs. Apply-mode manifest review holds capture deletion; job-cleanup review continues to hold all TITO source and turn deletion.

## Consequences

Withdrawn grants and families remain unusable immediately, while unresolved lineage stays available for idempotent owner reconciliation. The owner report includes the review/hold result instead of a misleading successful cleanup. A review hold is local evidence preservation; it does not authorize use or clear external deletion obligations.
