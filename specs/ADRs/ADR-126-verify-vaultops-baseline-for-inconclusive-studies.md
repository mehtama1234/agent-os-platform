# ADR-126: Verify VaultOps baseline lineage for inconclusive studies

- **Status:** Accepted
- **Date:** 2026-12-06
- **Related:** ADR-123, ADR-125

## Context

The local M5 handoff verifier recomputed the frozen baseline rule and per-case
receipts only when the common three-track denominator was nonzero. An export
with no scorable rows could therefore skip validation of its protocol baseline
identity and all enrolled-case baseline receipts. The verifier also treated
unknown routing labels as negative predictions in the score helper, which could
silently distort a recomputed result.

## Decision

When a three-track report is present, require the repository's frozen
`vaultops-baseline/review-all.v1` reference and exact rule digest regardless of
denominator. Recompute the decision and case-bound reference for every enrolled
case, including cases that are pending, uncertain, or excluded from scoring.
Validate judgment and routing values against the wire-model domains before
recomputation. Empty or incomplete denominators remain reportable, but no longer
skip integrity validation.

## Consequences

The handoff verifier now distinguishes a valid but inconclusive study from a
malformed or tampered baseline export. This validates repository-side records
only; it does not authenticate partner source coverage, independent labels,
finance outcomes, or external authority.
