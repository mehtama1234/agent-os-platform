# ADR-192: Bind M4 verification output to signatures and trust store

- **Status:** Accepted
- **Date:** 2026-12-06
- **Related:** ADR-190, ADR-191

## Context

The M4 packet verifier reported the digest of the unsigned payload and only a
signer count. That digest did not identify the complete set of signatures or
the exact external trust store used for key verification.

## Decision

Verification output now reports separate SHA-256 digests for the complete
packet, its canonical unsigned payload, and the exact trust-store file. It also
reports the verified signer IDs and per-gate statuses. The runbook requires
preserving this minimized report alongside the protected evidence packet.

## Consequences

An operator or reviewer can identify precisely which signed packet and trusted
key registry produced a readiness result. The digests provide integrity
references only; trust-store custody and factual evidence review remain
external responsibilities.
