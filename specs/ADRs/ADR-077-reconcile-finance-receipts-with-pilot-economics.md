# ADR-077: Reconcile finance receipts with pilot economics

## Status

Accepted

## Context

VaultOps exports immutable finance-outcome receipt references beside its blinded
study results. The M5 economics ledger separately records per-case outcomes,
adjudication references, cost evidence, and reviewer time. Without a join, the
two records can disagree while the calculator still produces a plausible cost
ratio.

## Decision

- Add a local command that verifies the study export's canonical content digest,
  matches study and source snapshot identities, requires complete receipt
  coverage across the export's eligible cases, and performs a one-to-one join
  between exported finance receipt digests and economics ledger rows.
- Require each ledger `case_ref` to equal the export's opaque case ID,
  `adjudication_ref` to equal that case's finance receipt digest, and `outcome`
  to equal the receipt outcome. Run the existing economics validation only
  after this join succeeds.
- Refuse partial cohorts, duplicate or unknown receipt cases, missing active
  receipts, outcome mismatches, and receipt-reference mismatches. Do not emit
  per-case identifiers in the handoff report.
- Label the report as local digest consistency and one-to-one matching. Do not
  describe it as authenticated source evidence, independent outcome verification,
  or proof of complete consecutive sampling.
- Write a requested report file with mode `0600` and refuse to overwrite an
  existing path. Keep raw exports and cost ledgers in the approved protected
  evidence store.

## Consequences

- The cost calculator's outcome labels must reconcile with the persisted
  finance receipts before the local M5 cost report is produced.
- The join improves consistency and auditability but does not establish who
  created either input, source authority, adjudicator independence, cost
  evidence, or partner authorization. These remain independent M5 gates.
- Hosted study routes remain fail-closed; no external evidence gate is cleared
  by this command.
