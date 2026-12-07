# ADR-235: Reject ambiguous or deeply nested evidence JSON

- Status: Accepted
- Date: 2026-12-07

## Context

Bounded JSON reports can still exploit parser edge cases: Python's decoder
accepts duplicate object keys and non-standard NaN/Infinity constants by
default, while deeply nested input can raise `RecursionError`. These conditions
must not escape as an unhandled verifier failure or create ambiguous evidence.

## Decision

M3 retention-run and M4 signed-packet/synthetic-receipt verifiers reject
duplicate keys, non-finite constants, and excessive nesting as invalid JSON.
The retention and M4 contract audits pin these behaviors and their runbook
guidance.

## Consequences

Malformed or ambiguous evidence fails closed through controlled verifier
errors. Valid report hashes and signatures retain their existing contracts.
No verifier result independently establishes the truth of external evidence.
