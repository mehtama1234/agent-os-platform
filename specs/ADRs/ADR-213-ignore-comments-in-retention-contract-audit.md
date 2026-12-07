# ADR-213: Ignore comments in retention contract checks

## Status

Accepted

## Context

The retention inventory audit checked several migration and cleanup invariants
by searching raw Python source text. A comment could therefore preserve a
required phrase after the executable guard had been removed, leaving CI green
while the implementation changed.

## Decision

Before checking Python source contracts, parse the file and blank tokenized
comments while preserving executable code and embedded SQL strings. Report
syntax/tokenization failures as audit findings. Keep AST inspection for
purpose-use writer discovery and telemetry call arguments. Continue checking
Markdown runbooks and inventory prose as text.

## Consequences

Python `#` comments cannot satisfy migration, retention, compare-and-delete,
restore-review, Fast-Loop lineage, or telemetry lifecycle source checks. The
audit still does not prove runtime behavior or replace database tests and
operator rehearsals.

## Validation

Compilation, retention inventory audit, schema-head verification, and
`git diff --check` pass. No tests were run.
