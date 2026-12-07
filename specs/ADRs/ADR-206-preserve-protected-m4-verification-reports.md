# ADR-206: Preserve protected M4 verification reports

## Status

Accepted

## Context

The signed M4 packet verifier returned a minimized report to stdout, while the
field runbook requires operators to preserve that result beside the packet.
Manual redirection can overwrite an earlier report or leave permissions
dependent on the operator's umask.

## Decision

Add optional `--report-out` output. It writes the same minimized report using
the existing create-only mode-0600 manifest writer. The resolved output must
be outside the repository and its parent directory must already exist. Existing
files are never overwritten. Stdout remains the default when this option is
omitted.

## Consequences

Operators can preserve a repeatable, digest-only verification result alongside
the signed packet without placing owner evidence or trust material in the
checkout. The report records verification results, not truth of owner claims,
and does not satisfy M5 partner-study acceptance.

## Validation

Static compilation, the M4 field-evidence contract audit, CLI help, and
`git diff --check` are recorded in the platform goal register. The contract
audit pins the output path outside the repository, requires an existing parent,
and checks the shared writer's exclusive mode-0600 creation. No tests or field
verification were run.
