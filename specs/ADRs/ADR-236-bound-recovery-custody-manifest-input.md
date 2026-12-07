# ADR-236: Bound recovery custody manifest input

- Status: Accepted
- Date: 2026-12-07

## Context

The recovery-custody attestation tool parsed a PostgreSQL restore manifest
after reading the entire file into memory. Duplicate keys, non-finite number
constants, and deeply nested JSON were also accepted or could escape as parser
errors, despite this manifest being a critical M4 recovery artifact.

## Decision

Custody registration reads at most 16 MiB plus one byte before parsing and
rejects duplicate keys, non-finite constants, and excessive nesting. The
retention inventory CI audit pins these checks and the M4 runbook documents the
input contract.

## Consequences

Malformed manifests cannot produce a custody attestation through ambiguous or
unbounded parsing. Owner custody remains an attestation, not independent proof
of remote storage controls or external-copy deletion.
