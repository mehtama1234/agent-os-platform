# ADR-191: Integrate the M4 field-evidence contract audit

- **Status:** Accepted
- **Date:** 2026-12-06
- **Related:** ADR-138, ADR-139, ADR-165, ADR-187, ADR-190

## Context

The signed M4 field-evidence packet workflow introduced canonical gates, role
requirements, artifact verification, and external trust keys. Without a
repository audit, those contracts could drift from the owner checklist or
disappear from normal CI and the synthetic readiness inventory.

## Decision

Add a static audit that checks the five required and two conditional gates,
owner roles, evidence requirements, cryptography dependency, tool wiring, and
runbook boundaries. Run it in CI and as a stage in the repo-owned M4 synthetic
rehearsal. Bump the synthetic receipt format to v4 because its canonical stage
inventory and scopes changed.

## Consequences

Changes to the M4 evidence packet contract now fail the CI audit when they
drift from the reviewed gate inventory or runbook. Synthetic receipt v3 is no
longer accepted by the current verifier; the new v4 format remains software
evidence only and cannot establish hosted field readiness.
