# ADR-087: Reconcile the VaultOps source denominator with economics

## Status

Accepted

## Context

VaultOps exposes finance outcomes only for enrolled cases. The M5 denominator,
however, begins with all source-eligible cases, including records omitted after
eligibility. The economics handoff previously equated its enrolled case list
with the eligible denominator and expected a coverage shape that did not match
the API export. This could either reject valid exports or undercount source
eligible attempts and their costs.

## Decision

The handoff now requires a source-coverage attestation, verifies its submission
and attestation digests, and reconciles its eligible/enrolled/omitted arithmetic
with the exported case count. Source eligibility is bounded to 128, matching
the study and economics-ledger limits.

The economics ledger must contain one row per source-eligible case. Every
service-enrolled case must have exactly one finance receipt, and its ledger
outcome and adjudication digest must match that receipt. Rows beyond the
service-enrolled case set must equal the attested omission count and use the
`not_verified` label. Those rows contribute their costs to the source-wide
denominator; they do not claim finance adjudication. The report labels source
coverage as attested and reports enrolled and omitted counts separately.

## Consequences

- Full-denominator costs can now include eligible cases omitted before service
  enrollment.
- The verifier reconciles omission row count, but does not identify or
  independently match omitted ledger rows to source records.
- Attestation hashes and export digests prove internal consistency only. They
  do not authenticate source data, consecutive selection, partner authority,
  adjudicator independence, or cost/time evidence.
- Hosted VaultOps routes remain held. This local handoff does not satisfy M5.
