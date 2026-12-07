# ADR-180: Bind recovery custody status to quarantine results

- **Status:** Accepted
- **Date:** 2026-12-06
- **Related:** ADR-163, ADR-165, ADR-175

## Context

Recovery custody registration validates the v7 restore report before producing
an owner-attested custody record. It already checked individual purge counts,
candidate/purge parity, and review counts, but accepted the nested
`source_family_split_quarantine` aggregate status independently of its purge
totals. A contradictory `clean` or `purged` label could therefore pass custody
registration despite an inconsistent report.

## Decision

Custody registration requires every source-family restore purge total to be a
nonnegative integer and derives whether any purge occurred from those totals. A
`clean` status is valid only when all totals are zero; `purged` is valid only
when at least one total is positive. Missing, malformed, or contradictory
totals keep custody registration blocked.

## Consequences

The aggregate status is now bound to the report's trajectory, product artifact,
VaultOps, Closed-Loop, and split cleanup counts. This validates report
consistency only; it does not independently verify archive custody, deletion of
external copies, or owner authorization.
