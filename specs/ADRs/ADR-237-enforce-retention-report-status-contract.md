# ADR-237: Enforce retention report status contract

- Status: Accepted
- Date: 2026-12-07

## Context

The retention report writer emits a small fixed set of top-level statuses, but
the verifier accepted any nonempty string. An internally consistent digest
could therefore make an unknown status appear to be a verified run result.

## Decision

The verifier accepts only `complete`, `review_required`, `partial_failure`, or
the exact bounded `failed` report form. The retention inventory audit pins the
status set, and the M4 owner runbook documents it.

## Consequences

Unknown report statuses fail closed, including reports with valid digests. A
verified digest still proves only report integrity and does not approve the
retention outcome.
