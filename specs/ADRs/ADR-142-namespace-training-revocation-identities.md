# ADR-142: Namespace training revocation identities by source kind

- **Status:** Accepted
- **Date:** 2026-12-06
- **Related:** ADR-116

## Context

TITO training jobs use a manifest ID in the legacy `run_id` slot for shared
checkpoint code. Job reads and revocation helpers compared that value directly
with revoked journal trajectory IDs. Equal strings from separate namespaces
could therefore invalidate an unrelated job.

## Decision

Interpret `source_run_id` and `source_run_ids` as journal-run selectors only.
Require `source_kind` to be `journal_run` (defaulting only for legacy
journal-backed rows) before matching those selectors or looking up journal
revocations. TITO manifests continue to match through their typed identity,
exact grant IDs, or source-family ID.

## Consequences

Revocation follows the typed source identity and cannot cross-match a journal
run ID against a TITO manifest ID. This only narrows ambiguous ID matching;
all exact TITO grant and family invalidation paths remain in force. Hosted
training stays held.
