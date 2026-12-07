# ADR-238: Pin the external M5 acceptance boundary

- Status: Accepted
- Date: 2026-12-07

## Context

VaultOps economics and the local finance-receipt handoff reconcile operator
reports and source attestations, but they do not authenticate the partner,
prove source authority or sampling completeness, establish adjudicator
independence, or constitute external review. Accidentally promoting these local
artifacts to M5 acceptance would bypass the defining real-partner gate.

## Decision

Keep `external_m5_acceptance` fixed at `not_established` in both local outputs.
Keep source authority, sampling, outcomes, costs, and reviewer time explicitly
unverified, and independent external review at `not_run`. Add a backend CI audit
that pins these output fields and the M5 report/runbook limitations.

## Consequences

Local reconciliation can support an M5 evidence packet but cannot complete the
goal. Only real partner-authorized evidence and a separate independent review
can clear the external acceptance gate.
