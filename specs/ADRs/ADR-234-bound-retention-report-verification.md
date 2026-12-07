# ADR-234: Bound retention report verification

- Status: Accepted
- Date: 2026-12-07

## Context

The protected retention report verifier previously read the report through a
path after checking its mode separately, and materialized the whole JSON file
before validating its size. This weakened the permission check across a path
replacement and allowed unbounded input allocation.

## Decision

Open the report once, require the opened file to be regular and mode 0600 or
stricter, then read at most 8 MiB plus one byte before parsing. The retention
inventory audit pins the implementation and the M4 runbook guidance.

## Consequences

Oversized, non-regular, or overly permissive reports fail before content is
accepted. The report digest still proves integrity only; it is not an owner
signature or proof that retention/deletion occurred.
