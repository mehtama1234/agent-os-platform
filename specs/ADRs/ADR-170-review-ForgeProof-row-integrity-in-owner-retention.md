# ADR-170: Review ForgeProof row integrity during owner retention

- **Status:** Accepted
- **Date:** 2026-12-06
- **Related:** ADR-168, ADR-169

## Context

ForgeProof reads and restore quarantine now reject inconsistent proof rows, but
the owner retention inventory previously reported only malformed payload and
source-family/grant lineage. An active row hidden from reads could therefore
appear clean in the owner report.

## Decision

The ForgeProof owner purge applies the shared persisted-row consistency check
to linked bundles. It reports a digest-only `proof_row_integrity_mismatch`
candidate when row and payload identity, current task/test digest, status,
diff-line count, or proof digest is inconsistent. The report remains
`review_required` until the candidate is reconciled or purged under its
approved retention policy. The M4 runbook names the protected owner action.

## Consequences

The ordinary reader, restore quarantine, and owner retention report now agree
on proof-row integrity. They expose no bundle IDs or source content in the
repository report. This remains local application evidence and does not qualify
an external sandbox or authorize partner data.
