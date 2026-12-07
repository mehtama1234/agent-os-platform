# ADR-147: Validate TITO manifest index consistency before purge

- **Status:** Accepted
- **Date:** 2026-12-06
- **Related:** ADR-140, ADR-144, ADR-145

## Context

TITO retention and revocation sweeps parsed the persisted manifest payload, but did not compare its embedded tenant and manifest IDs, authorization digest, training grant, retention grant, and retention deadline to the corresponding indexed database columns. A syntactically valid but internally drifted row could be classified as an ordinary expired or revoked candidate, hiding an integrity discrepancy in the purge report.

## Decision

All manifest purge paths validate the full tenant and immutable row binding before evaluating retention or revocation selectors or writing a tombstone. Rows with malformed payloads or any mismatch count as review-required and remain untouched for owner reconciliation. Only consistent rows are eligible for a digest tombstone and deletion.

## Consequences

Expiry, inactive-grant, explicit grant-withdrawal, and source-family withdrawal share the same fail-closed row validation. The scan preserves evidence for review rather than interpreting corrupt identity as a successful cleanup. External copies and derived job cleanup remain governed by their separate controls.
