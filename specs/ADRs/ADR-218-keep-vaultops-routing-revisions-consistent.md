# ADR-218: Keep VaultOps routing revisions consistent

## Status

Accepted

## Context

VaultOps routing state stores a revision in both the journal row and its JSON
document. Compare-and-swap writes must advance both values together. The change
handler previously saved against the preceding row revision, and prediction
receipt locking compared against `document_revision - 1`. This allowed a
successful operation to leave the row and document one revision apart. Later
withdrawal cleanup treated that state as malformed, while prediction silently
fell back to rules as if the release had changed.

## Decision

Treat the journal row revision as the current state revision. Update existing
state with that exact revision as the compare-and-swap input, and insert a new
state row with the document's initialized revision. Prediction receipt
issuance must lock the row only when its revision equals the observed state
revision. Preserve the invariant that `row.revision == document.revision` after
each committed write.

## Consequences

Release activation and prediction remain available after valid state changes.
Withdrawal and retention cleanup can validate state deterministically, and
stale concurrent writers fail their compare-and-swap rather than corrupting the
revision invariant.

## Validation

The VaultOps release integration module passes all 8 tests, including a new
assertion that the persisted row revision matches its document after a routing
change. The training-purpose withdrawal, pilot-smoke, ForgeProof, and source
family-withdrawal focused checks also pass. Full-suite verification is in
progress; no hosted deployment or external partner evidence is claimed.
