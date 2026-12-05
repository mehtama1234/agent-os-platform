# ADR-038: Provider deletion evidence intake and independent review

## Status

Accepted for implementation in the M4 field-readiness kit.

## Context

Training consent revocation scrubs application artifacts, and ADR-036 exports a
protected owner worklist for provider-side checkpoint cleanup. The repository
does not control provider accounts and cannot claim that cleanup occurred. A
durable intake is needed to bind an owner's report to the exact worklist and
artifact without copying receipt contents, followed by a review from a second
operator.

## Decision

Add `provider_deletion_evidence`, an append-only tenant ledger containing
SHA-256 digests of the checkpoint identifier, worklist, and external evidence;
bounded provider/outcome/reason codes; actor identity; event time; and an
optional submission reference. It stores no raw receipt, source row, external
locator, or credential. PostgreSQL enforces forced RLS and immutable rows;
SQLite enforces the same mutation boundary for local development.

The stable `worklist_sha256` excludes the generation timestamp but covers the
canonical tenant-scoped entries. Before accepting a report, the service
recomputes that digest from current invalidations and verifies that the
submitted checkpoint digest appears in those entries. A regenerated or
cross-tenant worklist therefore cannot be substituted silently. GitHub Actions
run #89 exercises the binding and tenant persistence paths.

Evidence submissions accept only a fixed outcome vocabulary through
tenant-authenticated operator endpoints. A review must refer to a submission
in the same tenant, is limited to one review event, and must be recorded by an
actor different from the submitter. Both accepted and rejected reviews are
retained as new events. The API result is `evidence_reviewed` after acceptance, while
`external_deletion_status` stays `not_verified`; a repository-side review is
not provider confirmation or partner authorization.

## Consequences

Account owners can retain a minimized, auditable record of reported provider
cleanup and independent review. They must keep the original evidence in their
approved external custody system and provide its digest. Actual provider
authority, account identity, deletion result, backup/log/export cleanup, and
partner authorization remain external gates until independently verified.

## Verification

SQLite tests cover digest validation, distinct reviewer enforcement, immutable
events, and the persistent `not_verified` status. PostgreSQL CI covers forced
RLS, cross-tenant rejection, and immutable rows.
