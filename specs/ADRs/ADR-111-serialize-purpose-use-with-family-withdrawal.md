# ADR-111: Serialize family-bound purpose use with withdrawal

- **Status:** Accepted (repo-only lifecycle control)
- **Date:** 2026-12-06
- **Related:** ADR-050, ADR-058, ADR-070, ADR-072, ADR-099

## Context

CiteDesk resolved an active source-family registration before executing a
custom-document operation, then recorded the purpose-use receipt in a separate
transaction. A concurrent family withdrawal could commit between those steps,
complete its receipt cleanup, and leave a late use receipt attributed to an
already withdrawn family. The receipt writer also did not verify the exact
family member inside the transaction that inserted the receipt.

## Decision

When a purpose-use receipt names a source family, the ledger writer requires the
product identity, locks that tenant's registration row, and checks that the
family is registered, not withdrawn, and contains the exact `(product,
source_ref, source_sha256)` member before it locks the grant and inserts the
receipt. CiteDesk query, policy, grounding, and persisted-evidence paths identify
their product explicitly. Familyless synthetic local workflows remain supported
without a product binding.

Family withdrawal already locks the registration row before writing the
immutable withdrawal record. These operations now serialize: if use wins, its
receipt commits before withdrawal cleanup can enumerate receipts; if withdrawal
wins, the use sees the withdrawn family and fails without inserting a receipt.

## Consequences

- Late CiteDesk use receipts cannot appear after source-family withdrawal cleanup
  has completed.
- A family-bound purpose-use receipt cannot be attributed to an unregistered or
  mismatched product/source member.
- This is an application database consistency control. It does not establish
  external source authority, customer permission, or deletion in backups,
  provider systems, logs, or exports. Hosted route gates remain unchanged.

## Acceptance

1. A use receipt for a familyless local synthetic operation remains supported.
2. A family-bound receipt requires a matching active family member and exact
   purpose grant.
3. Use and withdrawal serialize so a withdrawn family cannot gain a late
   purpose-use receipt after cleanup.
4. Cross-tenant family or grant rows cannot authorize the receipt.
