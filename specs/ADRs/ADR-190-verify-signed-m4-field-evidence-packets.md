# ADR-190: Verify signed M4 field evidence packets

- **Status:** Accepted
- **Date:** 2026-12-06
- **Related:** ADR-038, ADR-039, ADR-138, ADR-182, ADR-188, ADR-189

## Context

The M4 synthetic rehearsal deliberately leaves hosted field readiness
unassessed. Its external-gate list was a checklist, while protected operations
records had no repository verifier for gate completeness, evidence artifact
digests, owner roles, or independent field review.

## Decision

Add a protected packet workflow with three repository tools: create a
fail-closed template, add individual Ed25519 signatures using encrypted
private keys, and verify a packet against an externally supplied trust store
and evidence root. The verifier requires the canonical required and
conditional M4 gates, actual evidence files matching their declared digests,
signatures from the gate's declared owner roles and trusted evidence
custodians, and a separate field-readiness reviewer. Conditional gates can be
excluded only with an explicit signed reason. Packet and evidence files must
remain outside the repository. Public keys must be unique per signer ID;
evidence capture times must predate packet assembly, and a field review time
must follow it.

## Consequences

Operators gain a repeatable evidence-integrity and role-separation check before
making an M4 readiness decision. The trust store itself must be protected and
distributed out of band. Signatures attribute packet statements to trusted
keys; they do not establish factual truth or provider behavior. Independent
review of evidence remains necessary, and M5 partner-study acceptance remains
a separate gate.
