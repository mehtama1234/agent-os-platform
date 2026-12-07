# ADR-139: Bind M4 rehearsal evidence to its toolchain

- **Status:** Accepted
- **Date:** 2026-12-06
- **Related:** ADR-138, ADR-156

## Context

The M4 synthetic receipt bound stage outputs to a repository commit and schema
heads but did not identify the Python runtime or dependency environment that
executed those stages. The same commit could therefore produce incomparable
receipts from materially different environments.

## Decision

Version the receipt as `agent-os-m4-synthetic-rehearsal/v3`. Include the Python
implementation and version, SHA-256 digests of `pyproject.toml` and `uv.lock`,
and a digest of installed distribution names and versions in the protected
receipt. Do not include executable paths,
environment variables, package source URLs, or credentials. Capture the
fingerprint before stages and require it to remain unchanged before writing the
receipt. Fail closed when the lockfile is absent or the environment changes.

## Consequences

The receipt can be compared against the reviewed project dependency inputs and
records whether its installed package inventory changed during the rehearsal.
The distribution digest is an integrity identifier, not a dependency
attestation, vulnerability review, or hosted-runtime qualification. External
M4/M5 evidence requirements remain unchanged.
