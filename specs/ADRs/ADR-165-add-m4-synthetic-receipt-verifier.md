# ADR-165: Add an M4 synthetic receipt verifier

- **Status:** Accepted
- **Date:** 2026-12-06
- **Decision owners:** Platform engineering

## Context

The M4 rehearsal writes a protected JSON receipt with an evidence digest, but
the repository had no consumer that recomputed the digest or validated the
receipt schema. Reviewers had to trust a printed digest and manually inspect
stage and external-gate fields.

## Decision

Add a read-only verifier for M4 receipt v3. It checks the canonical stage and
external-gate inventories, stage result/exit-code consistency, timestamps,
toolchain fingerprint shape, hosted-readiness boundary, and canonical evidence
digest. It rejects unknown or missing top-level and stage fields. The command
succeeds only when the receipt is valid and all synthetic
stages passed; a valid failed receipt remains distinguishable and returns a
failure exit status.

## Consequences

Operators can verify integrity and acceptance status before archiving a
synthetic receipt. The verifier does not prove that the receipt came from a
trusted machine, qualify a hosted environment, or satisfy external owner,
provider, or partner gates.
