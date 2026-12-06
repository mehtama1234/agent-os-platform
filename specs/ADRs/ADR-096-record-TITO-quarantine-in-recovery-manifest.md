# ADR-096: Record TITO restore quarantine in the recovery manifest

## Status

Accepted for local implementation.

## Context

The PostgreSQL restore verifier quarantines TITO turns, completion requests, and
provider response caches, but the protected recovery manifest summarized other
product quarantine outcomes without carrying the TITO report. The operator could
see TITO counters during the command but could not retain them with the archive
and manifest used for the recovery rehearsal record.

## Decision

- Include the minimized TITO quarantine status, checked/candidate/purged counts,
  withdrawn-family candidate count, provider payload count, lineage-review
  count, and candidate/purged identifier digests in the recovery manifest.
- Add TITO payload quarantine to the manifest's list of restore fingerprint
  transformations.
- Keep raw turn, completion, and provider request identifiers out of the
  manifest. Continue marking provider-side and external-copy deletion as
  unverified.

## Consequences

- The retained restore evidence can show which TITO payload controls ran and
  whether any payloads were scrubbed without exposing source or request IDs.
- The manifest remains an application-generated recovery record, not independent
  proof of hosted restore or provider-side deletion.
