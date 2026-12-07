# ADR-207: Guard purpose-use receipt inserts

## Status

Accepted

## Context

The purpose-use ledger stored immutable receipts, and its application insert
statement conditionally checked grant activity. The tables did not repeat that
check at the persistence boundary, so a future write path or direct application
database insert could create a receipt for a withdrawn or expired grant, or
with malformed snapshot and retention fields.

## Decision

Add SQLite and PostgreSQL `BEFORE INSERT` guards for purpose-use receipts. Both
engines require a lowercase 32-character use ID, a lowercase 64-character
snapshot digest, parseable authorization and retention timestamps, a retention
deadline after authorization, and a matching grant active at the receipt's
authorization time. The authorization time must be at or after grant issuance
and no later than the current database time. PostgreSQL locks the grant row and
separately checks for a withdrawal so a concurrent withdrawal serializes with
receipt creation. The operation is also restricted to its permitted grant
purposes: CiteDesk evaluation and evidence persistence, VaultOps study
enrollment, supervised runs, and TITO training manifests. When a receipt names
a source family, the guard requires an active registration and an
operation-appropriate member: CiteDesk and VaultOps enrollment receipts match
the grant source reference to their product member; supervised runs match that
reference to a member in one of the four supported product families; TITO
manifest receipts require a VaultOps source member because their grant
references the manifest ID rather than the underlying family member. The
supervised-run read path validates the same grants without creating a receipt.
PostgreSQL locks the registration against concurrent
withdrawal. The application continues to check exact member digests because
the minimized receipt does not store them. Existing conditional insert and
full family-membership checks remain in place.

The application ledger helper and restore verifier use the same canonical
operation-to-purpose registry. CI scans API and Plane 3 receipt call sites,
compares them with the reviewed operation set, and requires the persistence
migration to retain the matching guard clauses.

## Consequences

Receipt rows now have a database-enforced minimum integrity contract even when
inserted outside the ledger helper. The trigger does not prove that a stored
snapshot digest describes a caller's request or that the family member's source
digest matches the request; application request binding remains necessary.
Legacy rows are unchanged, hosted routes remain subject to their existing
gates, and no external authority evidence is implied.

## Validation

Migration-head, retention-inventory contract audit, static compilation, and
`git diff --check` are recorded in the platform goal register. No database
migration was applied and no tests were run.
