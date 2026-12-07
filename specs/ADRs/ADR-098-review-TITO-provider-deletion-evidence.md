# ADR-098: Review TITO provider deletion evidence

## Status

Accepted for local implementation; external deletion remains unverified until
actual provider evidence is reviewed.

## Context

ADR-095 makes unresolved TITO provider calls available in a protected
source-family worklist, but the append-only provider-deletion evidence ledger
accepts only training-checkpoint worklists. TITO provider retention and
deletion therefore have no corresponding digest-bound intake and independent
review record.

## Decision

- Extend provider-deletion evidence with a target type and target digest while
  retaining the legacy checkpoint digest field for existing callers.
- For a TITO provider-call submission, require a source-family selector,
  request-ID digest, evidence digest, provider/outcome labels, and the current
  family worklist digest. Recompute the current worklist and require the request
  digest to be present with exact family lineage.
- After family withdrawal, the v3 protected worklist includes all retained
  family-linked completion requests, including settled or independently
  reconciled calls, so evidence can be submitted after local recovery closes.
- Store only digests, bounded labels, actor identity, and timestamps. Keep the
  existing distinct named reviewer flow and append-only tenant RLS controls.
- Accepted or rejected review records continue to return
  `external_deletion_status: not_verified`; the provider's evidence remains in
  approved custody.

## Consequences

- The M4 operator process can submit and independently review provider evidence
  for an unresolved family-linked TITO request without copying the raw request
  ID or receipt into the database.
- This does not establish provider-side deletion, cover provider backups/logs,
  or release hosted TITO routes.
