# ADR-058: Serialize source-family withdrawal with receipt creation

- **Status:** Accepted
- **Date:** 2026-12-05
- **Related:** ADR-050, ADR-056

## Context

The trajectory API verified four persisted product records and an active
source-family registration, then inserted an integrity receipt in a separate
transaction. A concurrent owner withdrawal could commit between verification
and receipt insertion, leaving a receipt stored from a family that was already
revoked when creation completed.

## Decision

During receipt persistence, lock the tenant-scoped source-family registration
row, verify its digest still matches the server verification report, and
confirm no withdrawal row exists before inserting the receipt. Source-family
withdrawal locks the same registration row before appending its tombstone. The
database therefore orders receipt commit and family withdrawal: a withdrawal
that wins first prevents the receipt; a receipt that wins first is subsequently
reported non-current by the existing receipt read recheck.

If the registration is missing, has a different digest, or is withdrawn before
receipt commit, return `409` and leave no receipt. External provenance remains
unverified, and the receipt never grants evaluation or training eligibility.

## Consequences

- The active source-family check and receipt insert share one database
  transaction and serialize against owner withdrawal on PostgreSQL.
- A withdrawal committed after receipt creation still invalidates current
  status on subsequent reads; historic receipt bytes remain immutable.
- SQLite integration tests exercise the stale-report rejection path. Hosted
  PostgreSQL serialization still requires deployment verification.

## Verification

Synthetic integration coverage builds a valid report snapshot, withdraws the
family before persistence, and verifies that receipt creation is rejected.
Existing API tests cover successful receipt creation and current-state
invalidation after withdrawal.
