# ADR-086: Record source denominator attestation in VaultOps studies

## Status

Accepted

## Context

VaultOps results reported service-enrolled and paired-score counts, but had no
structured record of the partner's upstream eligible denominator or cases
omitted after eligibility. The M5 report template required these counts and a
consecutive sampling method, yet that reconciliation lived only in protected
operator notes. A coordinator could seal a hosted study without it.

## Decision

Add a pre-seal source-coverage attestation for an explicitly configured
`VAULTOPS_COHORT_SOURCE_OWNERS` identity. It records only aggregate counts,
reason-coded omission totals, a source query digest, protected evidence-manifest
digest, source window, cutoff, and the declared consecutive method. The API
requires omitted counts to equal eligible cases minus service-enrolled cases,
binds the attestation to the study revision and actor, and exposes the record in
sealed results and exports. Hosted sealing requires the attestation and a
different coordinator identity. Repeating the same submission is idempotent;
revisions are append-audited by attestation digest.

The stored record is accepted for sealing, reporting, and export only when its
submission digest recomputes from the submitted coverage fields and its
attestation digest recomputes from the complete attested record. This verifies
internal digest consistency; it does not make the owner's assertion
independently verifiable.

The owner mapping must use a distinct named credential from reviewers and
finance adjudicators. The owner cannot attest a study they enrolled, and the
attesting owner cannot seal it.

## Consequences

The service now preserves a useful reconciliation record and rejects arithmetic
gaps before a hosted study is sealed. It labels the actor as `attested_by`; it
does not authenticate the evidence manifest, query execution, source-system
completeness, or the truth of the consecutive-sampling claim. Independent
partner evidence and adjudication remain required for M5 acceptance. Hosted
study routes remain subject to the existing fail-closed release gate.
