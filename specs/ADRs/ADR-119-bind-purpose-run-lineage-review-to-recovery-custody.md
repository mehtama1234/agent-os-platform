# ADR-119: Bind Purpose-Run Lineage Review to Recovery Custody

## Status

Accepted

## Context

Restore quarantine already refuses to release a restored tenant when a
purpose-bound generic run has invalid lineage. The minimized recovery manifest
recorded only the invalid-lineage count, however, and custody validation did
not require that count to be zero. Malformed JSON could also be skipped before
it reached the review count. That left the protected recovery evidence weaker
than the runtime release gate.

## Decision

Treat malformed purpose-bound run documents and invalid purpose bindings as
owner-review work. Report a count and a digest of minimized run-ID digests;
never put raw run IDs or run payloads in recovery reports. Carry both fields
into the recovery manifest. Custody accepts only a zero count paired with the
canonical empty-set digest and binds this review result into its attestation.
Advance the recovery manifest and custody formats to v6 so older records must
be regenerated against the stricter validation.

## Consequences

- Restore remains blocked when purpose-bound run lineage cannot be validated.
- Custody cannot attest a recovery manifest that reports unresolved run
  lineage, or that omits the review evidence.
- This is application-database evidence only; it does not establish deletion
  from backups, logs, exports, or providers.

## Acceptance

1. Invalid purpose-bound run rows are counted and represented only by a digest
   of minimized IDs.
2. Recovery manifests carry the count and digest, including the canonical
   empty-set digest when the count is zero.
3. Custody rejects nonzero counts and malformed or inconsistent digests.
4. The v6 custody attestation binds the validated run-lineage review summary.
