# ADR-082: Bind generic supervised runs to source purpose

## Status

Accepted

## Context

Generic supervised runs persist task requests, events, and derived proof in the
tenant run journal. The hosted run family remains held, but local source-linked
runs had no exact evaluation/retention grant binding and reads did not recheck
source authority. A caller-provided family ID or grant ID alone is not an
authorization decision.

## Decision

- A source-linked run must name a registered source family, the exact source
  reference and digest, and one evaluation plus one retention grant.
- Before creating the run, resolve an active product member from the registered
  family, require both grants to match that exact source, require an owner-set
  retention horizon, and atomically write minimized purpose-use receipts for the
  complete canonical request digest.
- Persist the source, family, request digest, grant IDs, and retention deadline
  alongside the run document. Recheck the request digest, active family member,
  both grants, and retention deadline before every generic run load.
- Purge linked run payloads to immutable digest tombstones after source-family
  withdrawal, evaluation/retention grant withdrawal or expiry, or the recorded
  retention deadline. The owner-run retention command supports dry-run and apply.
- Guard database deletion and ID reuse so a purpose-bound run requires both a
  tombstone and currently provable withdrawal or expiry.
- Revalidate restored purpose-bound run lineage in the isolated restore
  quarantine before restricted runtime access is released; fail the rehearsal
  when lineage is invalid or a tombstoned run ID is resurrected.
- Revalidate the same run purpose binding when a generic run is consumed as a
  training source, so a still-active training grant cannot outlive the source
  run's own evaluation/retention authority.
- Leave unlinked local synthetic runs available. Keep generic run and proxy
  routes held in staging and production.

## Consequences

- A linked run cannot be created or read after its source family or either
  purpose grant becomes inactive, and request mutation invalidates the binding.
- Grant-use receipts are committed together or not at all.
- External-copy deletion remains separate lifecycle work. This decision does
  not release hosted routes or verify external authority.
