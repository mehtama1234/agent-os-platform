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
source_ref, source_sha256)` source member before it locks the grant and inserts
the receipt. The source-member digest is separate from the grant's operation
snapshot digest. CiteDesk query, policy, grounding, and persisted-evidence paths
identify both digests and the product explicitly. Familyless synthetic local
workflows remain supported without a product binding.

Family withdrawal already locks the registration row before writing the
immutable withdrawal record. In addition, the use writer repeats grant
withdrawal/expiry, active-family, and exact-member checks in the receipt
`INSERT` statement. This
makes the write safe on SQLite, where `FOR UPDATE` is not enforced, and handles
concurrent grant withdrawal as well as family withdrawal. A purpose bundle's
receipts are inserted by one conditional statement, so it cannot leave a partial
evaluation/retention pair. If use wins, its receipt commits before withdrawal
cleanup can enumerate receipts; if withdrawal wins, the use fails without
inserting a receipt.

## Consequences

- Late CiteDesk use receipts cannot appear after source-family withdrawal cleanup
  has completed.
- A family-bound purpose-use receipt cannot be attributed to an unregistered or
  mismatched product/source member.
- A concurrent or expired purpose grant cannot leave a late receipt, and a
  bundled evaluation/retention use is all-or-nothing.
- Persisted CiteDesk evidence records its evaluation and retention use through
  one atomic bundle, using the normalized source digest for member validation.
- This is an application database consistency control. It does not establish
  external source authority, customer permission, or deletion in backups,
  provider systems, logs, or exports. Hosted route gates remain unchanged.

## Acceptance

1. A use receipt for a familyless local synthetic operation remains supported.
2. A family-bound receipt requires a matching active family member and exact
   purpose grant.
3. Use and withdrawal serialize so a withdrawn family cannot gain a late
   purpose-use receipt after cleanup, including when SQLite is used.
4. A bundled use either writes both purpose receipts or neither.
5. Cross-tenant family or grant rows cannot authorize the receipt.
