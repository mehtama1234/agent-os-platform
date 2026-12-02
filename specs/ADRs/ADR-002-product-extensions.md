# ADR-002 — Proposed products 5 and 6

Accepted as portfolio proposals. Delivery depends on a buyer pilot with measurable verified outcomes.

| Product | Buyer and repeated task | Scoped action adapter and clarification | Immutable verifier and review surface |
|---|---|---|---|
| 5 · SchemaShift | Data platform owner reviewing warehouse migrations | Read a catalog snapshot, propose one migration on a disposable clone. Ask for compatibility window and permitted affected tables. | Replay against pinned before/after schemas, old readers and rollback tests. Show affected rows, drift and locked consumer failures. A live warehouse grant is outside the pilot. |
| 6 · LedgerMatch | Controller reconciling settlement batches | Read tenant-local ledger and settlement snapshots, propose matches with source spans. Ask for accounting period and allowable rounding. | Independently enforce double-entry balance, currency, exact totals and one-use-per-line. Surface ambiguous matches for review. The pilot exports a proposal for the controller. |

Each follows the two-file adapter and cage interface in the [extension guide](../EXTENSION-GUIDE.md). Register each slug and version the external product enum when launched. Both reuse the credential proxy, approval interrupt, TITO store, MCC scorer and proof viewer. SchemaShift benefits from reversible replay, while LedgerMatch has inexpensive deterministic labels and high review volume. Reject either pilot if a held-out month fails a critical safety check or reviewer seconds per verified item increase.
