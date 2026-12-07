# ADR-194: Enforce the M4 trust-store role vocabulary

- **Status:** Accepted
- **Date:** 2026-12-06
- **Related:** ADR-190, ADR-193

## Context

The M4 trust-store builder restricts roles to the canonical gate and review
vocabulary, but the packet verifier also accepts externally supplied trust
stores. The verifier checked role shape and duplicates without rejecting an
unknown role or a noncanonical signer ID with surrounding whitespace.

## Decision

The verifier independently enforces the canonical M4 owner, evidence-custody,
and field-readiness-reviewer role set and requires signer IDs to be trimmed.
Verification must not depend on the trust store having been produced by the
repository builder.

## Consequences

Malformed or hand-authored trust stores fail closed at the verification
boundary. This validates structure only; the account owner must still
authenticate identities, authorize roles, and protect the trust-store bytes.
