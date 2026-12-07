# ADR-231: Bound cleanup CLI response size

- Status: Accepted
- Date: 2026-12-07

## Context

The withdrawal retry CLI consumes an owner-authenticated API, but its HTTP
response reader previously loaded the complete body before validating JSON.
Attempt history is bounded and small; an unexpectedly large response has no
operational value and can exhaust the CLI process.

## Decision

The CLI reads at most 1 MiB plus one byte and rejects responses exceeding 1 MiB
before JSON parsing. This applies to withdrawal and attempt-history responses.
The retention CI audit pins the cap and bounded read.

## Consequences

Oversized or malformed responses produce a controlled CLI error. Valid bounded
owner history remains available; the cap does not change API-side authorization
or prove any external deletion.
