# ADR-047: TITO Retention Fanout to Provider Responses

**Status:** Accepted (repository implementation)

## Context

The durable TITO turn store links each `(tenant, run_id, turn_index)` to a
completion intent. The intent records `upstream_request_id`, which is the exact
key used by `tito_provider_calls`. TITO turn retention previously scrubbed the
turn and tombstoned the intent but could leave the token-bearing provider
response body until the independently configured provider-cache deadline.

## Decision

When an expired TITO turn is compare-and-scrubbed, the same tenant-scoped
transaction finds its matching completion intent by run and turn, marks linked
successful provider calls `expired`, clears their response payloads, and updates
their timestamps. It then tombstones the completion intent. This uses the
explicit request-ID relationship; it does not infer linkage from equal run IDs
across unrelated product stores. Ambiguous and failed provider-call states are
preserved because they contain no successfully committed response body.

Dry-run remains read-only and reports the number of linked successful provider
calls selected for expiry. Apply reports the same candidate count plus how many
provider calls were updated. No claim is made about upstream provider, backup,
or log deletion.

## Verification

Synthetic SQLite tests verify dry-run leaves the provider response intact and
reports its candidate count, apply scrubs it and marks the provider call expired,
the completion intent
preserves its no-resample identity, malformed timestamps are retained for
review, and tenant isolation remains intact. The owner-command integration test
also verifies that the report names the local provider response cache in scope
and upstream systems in excluded scope.
