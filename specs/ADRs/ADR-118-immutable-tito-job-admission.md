# ADR-118: Preserve immutable TITO job admission identity

## Status

Implemented in repository. Hosted TITO and RL routes remain held pending the
separate provider, account-owner, restore, and partner evidence gates.

## Context

TITO job admission previously stored its binding digest and source markers only
inside the mutable `run_journal` job document. Shared validation could compare
the use marker, admission digest, and source-kind entries, but coordinated loss
or mutation of those fields erased the independent evidence that the job was
admitted from governed TITO sources.

## Decision

Atomically insert a tenant-scoped `tito_training_job_bindings` row with the
initial job and purpose-use receipts. It stores only the job identity, the
admission digest, digests of the immutable use marker and stable TITO source
entries, a source count, and creation time. Mutable `used_for_update` state is
excluded from the source digest. PostgreSQL forced RLS and SQLite tenant
filtering apply; update and delete are blocked while the tenant remains active.

RL job reads, live withdrawal cleanup, owner retention, and restore quarantine
compare the current job with this row. A missing row for a TITO marker, an
orphan row after marker removal, or a digest mismatch is owner-review work.
Restore quarantines the local job payload and keeps runtime access closed.
Owner-confirmed tenant offboarding may disable the immutable-delete trigger
inside its transaction and must restore it before commit.

## Consequences

- Admission evidence remains detectable after mutable job fields are damaged.
- The row contains hashes and bounded identity only; it does not copy source
  text, token payloads, or checkpoints.
- Existing TITO jobs without a registry row fail closed for owner review; this
  migration does not infer authority from a mutable legacy document.
- Restore also reports registry rows without a corresponding job payload as
  owner-review work; an orphaned digest is not evidence of a verified purge.
- The owner retention sweep reports the same orphan condition and keeps the
  immutable registry row for reconciliation.
- The record does not prove external provider deletion or authorization beyond
  the repository's stored grant and outcome evidence.
