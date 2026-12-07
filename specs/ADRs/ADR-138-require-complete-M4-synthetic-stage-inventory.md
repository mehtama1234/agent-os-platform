# ADR-138: Require the complete M4 synthetic stage inventory

- **Status:** Accepted
- **Date:** 2026-12-06
- **Related:** ADR-104, ADR-134

## Context

The M4 synthetic rehearsal report set `repo_synthetic_status` to `pass` when
all recorded stages passed. The empty list therefore passed by vacuous truth,
and accidentally removing a declared stage could still produce a passing
receipt that overstated rehearsal coverage.

## Decision

An empty stage list is a failure. The normal rehearsal runner must finish with
the exact declared sequence of nine stages: fresh SQLite and PostgreSQL offline
DDL, staging and production route audits, four synthetic test groups, and the
pilot preflight dry-run. If any stage is missing, duplicated, reordered, or
renamed without updating the reviewed expected inventory, stop before writing
the protected receipt. Include the expected stage-name sequence in the
protected receipt and its evidence digest so reviewers can check completeness
directly from the artifact.

## Consequences

A `repo_synthetic_status: pass` receipt proves that the complete declared
repository-only stage inventory ran and passed for the bound commit/head, with
the expected inventory included in the digest-bound receipt. It does not
establish hosted field readiness or any external gate.
