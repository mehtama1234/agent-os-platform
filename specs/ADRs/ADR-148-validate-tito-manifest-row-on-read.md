# ADR-148: Validate TITO manifest row identity on read

- **Status:** Accepted
- **Date:** 2026-12-06
- **Related:** ADR-143, ADR-147

## Context

The TITO manifest reader selected only the JSON payload and trusted its embedded identity. That bypassed the indexed-column consistency checks added to purge scans. An internally valid payload could be read for admission or owner cleanup even if its manifest ID, digest, grant IDs, or retention deadline disagreed with the immutable row.

## Decision

Read the complete immutable row and validate it with the same storage-row validator used by purge scans. A missing row remains a normal `None` result; a present but inconsistent row raises a dedicated integrity error. Training admission returns a controlled conflict, source invalidation records an integrity-review reason, and the owner retention sweep preserves the dependent job and reports review-required.

## Consequences

Manifest reads and deletes now share one indexed-identity boundary. Corrupt rows are unavailable to new training admission and cannot be mislabeled as ordinary retention expiry. Owner reconciliation remains necessary before repair or deletion.
