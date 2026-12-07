# ADR-182: State the M4 receipt integrity boundary

- **Status:** Accepted
- **Date:** 2026-12-06
- **Related:** ADR-163, ADR-164, ADR-165

## Context

The M4 receipt verifier recomputes the receipt's canonical content digest and
checks its schema and stage inventory. A self-contained digest detects
accidental or uncoordinated edits only when the expected digest is trusted; it
does not authenticate the creator or prove independent review.

## Decision

The verifier reports that receipt integrity was verified, not that the receipt
was authenticated. The M4 runbook states that the digest is not a signature and
requires access-controlled owner custody and separately recorded evidence for
external readiness decisions.

## Consequences

Repo-synthetic receipts remain useful for local software evidence while their
provenance is described accurately. Hosted readiness continues to require the
account owner's protected records, actual external evidence, and independent
review where specified.
