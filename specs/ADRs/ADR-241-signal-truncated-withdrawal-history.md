# ADR-241: Signal truncated withdrawal history

- Status: Accepted
- Date: 2026-12-07

## Context

The owner cleanup-history endpoint returns a bounded page of 20 attempts. The
CLI aggregated statuses in that page, but could not distinguish a complete
history from an all-complete page with older entries omitted.

## Decision

Both grant and source-family history endpoints include `history_truncated`,
computed by comparing the total distinct attempt count with the actual page
length. Comparing with the page length fails closed if a new attempt arrives
between the page read and count query. The retry CLI requires this boolean and
reports `review_required` whenever it is true. Missing metadata is malformed
history and fails closed. Runbook instructions retain full-ledger restore
reconciliation for complete audit claims.

## Consequences

The owner history response remains bounded. Operators can distinguish a complete
page from an incomplete one without reading the entire ledger through the API.
A truncated response cannot produce a successful CLI status; restore
reconciliation is required to assess older immutable events.
