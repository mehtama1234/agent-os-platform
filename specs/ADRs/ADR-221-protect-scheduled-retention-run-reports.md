# ADR-221: Protect scheduled retention run reports

## Status

Accepted

## Context

The combined tenant-scoped retention purge supports both dry-run and apply,
but its only report path was stdout. That made it difficult to capture a
reviewable result from an external scheduler without sending tenant IDs and
candidate digests into routine service logs. An apply run can perform bounded
deletions before an unexpected exception, so the failure path also needs a
protected record.

## Decision

- Add `--report-out` to the owner retention command. Require a new file outside
  the repository and an existing parent directory.
- Reserve the mode-0600 destination with exclusive creation before starting
  the purge, preventing overwrite and ensuring a report destination exists
  before a destructive apply can begin.
- Write a versioned report envelope that binds the run mode, timestamp,
  aggregate result, and canonical evidence digest. Keep stdout to mode and
  digest when this option is used.
- If the purge raises unexpectedly, preserve a failure envelope with the
  exception class only; do not serialize raw exception text or candidate
  records.
- Leave scheduling and `--apply` approval to the account owner. The repository
  provides a safe one-shot entry point but does not configure a hosted schedule.

## Consequences

An external scheduler can retain a private, digest-bound dry-run or apply
report without echoing its tenant-level contents into standard logs. Operators
must still configure owner-approved per-tenant policies, unique report paths,
encrypted custody, and an explicit apply approval. Local tests do not prove a
hosted scheduler or its custody controls.
