# ADR-208: Quarantine invalid purpose-use receipts on restore

## Status

Accepted

## Context

ADR-207 prevents new malformed receipts in migrated databases, but older
restored backups can contain rows written before the database guard. Restore
quarantine already reconciles expired receipts and their retained training-job
dependencies; it did not review grant/source lineage for every surviving
receipt before runtime access could be released.

## Decision

Before any receipt purge during restore, scan the full tenant-scoped
purpose-use ledger. Validate receipt ID and digest formats, parseable time
bounds, authorization within the grant's issuance/expiry interval and no later
than the quarantine clock, operation-to-purpose binding, grant intent
integrity, withdrawal ordering, and family registration/member
source-reference linkage using the receipt operation, including supervised-run write
families and grant/family withdrawal timestamps. Preserve receipts with
invalid lineage for owner review. Dry-run reports only a count and SHA-256 of
candidate tenant/use identities; apply aborts before purging any receipt if an
invalid-lineage candidate exists. The restore CLI can create an optional
exclusive mode-0600 review manifest outside the repository containing only
tenant/use identities and reason codes; it creates this file only when invalid
rows are found. The scanner does not reject a valid historical
receipt merely because its grant or family was withdrawn after authorization.
The standalone restored-training-job purge exposes the same optional protected
review output, so this quarantine entry point also preserves actionable review
identities before failing closed.

## Consequences

Restore can no longer release a database containing malformed purpose-use
lineage without review. Existing expired-receipt deletion, tombstones, and
TITO dependency holds remain in force. The source member digest is not stored
in the minimized receipt, so the scanner verifies operation-specific
family/source-reference lineage while the application continues to enforce
exact digest binding. Operators can identify review candidates through the
protected review manifest without exposing identifiers in normal logs.

## Validation

Static compilation, schema-head verification, retention inventory audit, and
`git diff --check` are recorded in the platform goal register. No restore was
run and no tests were run.
