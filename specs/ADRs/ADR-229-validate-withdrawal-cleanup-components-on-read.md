# ADR-229: Validate withdrawal cleanup components on read

- Status: Accepted
- Date: 2026-12-07

## Context

Cleanup writers persist sorted, deduplicated component names with a 64-character
bound. Live history and restore reconciliation previously accepted any nonempty
strings, allowing malformed restored rows to appear structurally valid when
their digest matched.

## Decision

Readers require completed and failed component lists to contain only nonempty
strings no longer than 64 characters. Each list must be sorted and unique, and
the lists must be disjoint. Violations are integrity-invalid/review-required;
readers do not normalize immutable history. The retention CI audit pins this
validator in both live history and restore reconciliation and checks that the
retention inventory and M4 owner rehearsal retain the corresponding operator
guidance.

## Consequences

Valid writer-produced records retain their existing behavior. Malformed legacy
or restored rows remain quarantined for owner review. No retention period or
external deletion claim is inferred.
