# ADR-125: Audit the VaultOps study OpenAPI contract

- **Status:** Accepted
- **Date:** 2026-12-06
- **Related:** ADR-120, ADR-121, ADR-123, ADR-124

## Context

VaultOps study models gained a frozen deterministic baseline reference and
specification digest, plus a three-track result summary. The checked-in OpenAPI
already documented those fields, but the live Protocol and StudyPlan models did
not explain the baseline identifiers in their generated schemas. The changed
study response shape also had no dedicated schema-parity CI guard.

## Decision

Document the frozen baseline reference and digest on both the enrollment
Protocol and returned StudyPlan models. Add a CI audit comparing the checked-in
and live Protocol, StudyPlan, and StudyStats schemas, including constraints,
field descriptions, and required fields. Normalize only generated titles,
equivalent nullable notation, and required-field ordering.

## Consequences

Clients inspecting either live OpenAPI or the checked-in contract can identify
which deterministic rule is frozen into a study. CI detects future drift in the
study enrollment and result contracts. This establishes contract consistency,
not study validity or external partner evidence.
