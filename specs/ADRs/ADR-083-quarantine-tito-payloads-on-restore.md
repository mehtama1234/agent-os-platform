# ADR-083: Quarantine TITO payloads during restore

## Status

Accepted

## Context

The PostgreSQL restore quarantine already rechecks source lineage and purpose
grant state for multiple product artifacts. TITO turn payloads and successful
provider responses also contain sensitive request and completion data, but the
restore path did not reconcile them before the restored database could be
considered ready. A restored snapshot can contain a grant that has since expired
or been withdrawn, and an orphan provider response may not have a matching
durable turn.

## Decision

Before restore access release, scan TITO turns and their durable completion
requests for the exact inference, provider-processing, and retention grants.
Require the turn and request bindings to match, require one distinct grant for
each purpose over the same source identity, and compare every grant to the
tenant grant ledger. Expired or withdrawn bindings are scrubbed with a stable
turn/request identity retained to prevent resampling; successful provider
response payloads are cleared and marked expired in the same transaction.

Unbound, malformed, mismatched, missing-grant, and pending completion records
require owner review and keep restore access closed. Provider response payloads
without a successful, unpurged request and active turn are also review cases.
The owner report contains only counts and keyed digests for the TITO artifact
set. Tenant scope is explicit. Dry-run mode reports candidates without writes;
apply mode verifies payload removal and leaves runtime access revoked.

## Consequences

This closes a repository-owned restore gap for locally persisted TITO turns and
provider outputs. It does not establish provider-side deletion, remote model
retention, backup/export deletion, or live inference-provider qualification.
Those remain separate M3/M4 evidence gates.
