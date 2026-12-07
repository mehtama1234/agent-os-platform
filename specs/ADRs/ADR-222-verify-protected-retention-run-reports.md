# ADR-222: Verify protected retention run reports

## Status

Accepted

## Context

ADR-221 added a mode-0600, hash-bound report for each retention purge run and
kept tenant detail out of stdout. Operators still needed a repeatable check
that a report stayed private, conformed to its versioned envelope, and had not
changed between collection and review. A digest check alone must not imply that
the purge completed or that an owner approved its findings.

## Decision

- Add a verifier for the report format, protected file permissions, timezone-
  aware creation timestamp, mode/result agreement, bounded failure reports,
  and canonical SHA-256.
- Reject report files inside the repository.
- Print only report status, mode, and evidence digest; never print the report
  body or tenant IDs.
- Include report creation and verification tests in the M4 synthetic retention
  and restore stage.

## Consequences

Operators can independently check the protected artifact before examining its
contents in approved custody. Verification proves internal format and digest
consistency only. It does not authenticate the producer, approve a retention
horizon, establish scheduler execution, or prove application/provider deletion.
