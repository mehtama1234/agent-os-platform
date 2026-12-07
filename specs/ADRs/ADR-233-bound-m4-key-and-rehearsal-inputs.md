# ADR-233: Bound M4 key and rehearsal inputs

- Status: Accepted
- Date: 2026-12-07

## Context

The M4 signer and trust-store builder loaded PEM key files wholesale. The M4
synthetic receipt verifier also parsed its entire input without a size limit.
These inputs are local protected artifacts, but their tools should still fail
predictably on oversized or corrupted files.

## Decision

PEM public and private key inputs are capped at 64 KiB. Synthetic receipt JSON
is capped at 8 MiB before parsing. The M4 evidence contract audit checks the
limits and the owner runbook documents them.

## Consequences

Oversized key or receipt files fail before parsing without unbounded
materialization. This supplements the M4 packet/trust-store 2 MiB cap; it does
not attest to key ownership or turn synthetic receipts into hosted evidence.
