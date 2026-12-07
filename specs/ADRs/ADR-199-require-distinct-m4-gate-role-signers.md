# ADR-199: Require distinct signers for M4 gate roles

- **Status:** Accepted
- **Date:** 2026-12-06
- **Related:** ADR-190, ADR-194

## Context

The M4 verifier checked that every declared gate role had a trusted signature,
but allowed one signer ID with multiple trusted roles to fill multiple actor
positions in a passing gate. This contradicted the runbook's distinct-signer
workflow and weakened separation between account owner, operator, provider,
on-call, custodian, and reviewer attestations.

## Decision

For every passing gate, require the role-to-signer IDs in its actor map
to be pairwise distinct. Keep the existing independent-reviewer and evidence
custody checks as separate constraints. Extend the M4 contract audit and
runbook so this policy remains visible and enforced.

## Consequences

A gate cannot pass by assigning one key to several accountable actor roles.
Distinct identities do not establish that a person actually controls the key;
owners must still authenticate identities and fingerprints out of band.
