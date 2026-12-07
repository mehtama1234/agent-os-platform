# ADR-134: Mark M5 evidence assurance in exports and handoff

- **Status:** Accepted
- **Date:** 2026-12-06
- **Related:** ADR-076, ADR-077, ADR-126, ADR-128, ADR-131

## Context

The M5 economics handoff reconciles local export and ledger digests, receipt
identity, and denominator arithmetic. It cannot authenticate export authors,
source authority, consecutive sampling, finance source material, or the evidence
for costs and reviewer time. The report already returned
`external_m5_acceptance: not_established` and limitations text, but a consumer
had to parse prose to distinguish which evidence classes were still
operator-attested. The raw sealed-study export also lacked assurance fields,
so a consumer could skip the local handoff and interpret finance labels as
externally verified.

## Decision

Add a stable `evidence_assurance` object to sealed study results/exports and the
local handoff result. The verifier requires the exact object in the exported
digest before reconciling the study and ledger. It labels
source authority and sampling completeness `owner_attested_unverified`, finance
outcomes `adjudicator_attested_unverified`, cost and reviewer-time evidence
`operator_attested_unverified`, and independent external review `not_run`.
It also includes `external_m5_acceptance: not_established` in the signed export
object; the verifier requires and preserves that status in its output regardless
of local reconciliation success. Only a separate review of protected source
records and account-owner and partner evidence can establish those claims.

## Consequences

Downstream automation can display local consistency and evidence assurance
separately without inferring external qualification from a successful handoff.
The export fields describe the assurance established by this API and the
handoff fields describe assurance established by this command; neither qualifies
a partner or constitutes independent evidence.
