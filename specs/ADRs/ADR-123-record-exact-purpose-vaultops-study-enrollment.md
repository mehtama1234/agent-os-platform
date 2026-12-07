# ADR-123: Record exact-purpose authorization for VaultOps study enrollment

- **Status:** Accepted
- **Date:** 2026-12-06
- **Related:** ADR-043, ADR-065, ADR-079, ADR-117

## Context

Hosted VaultOps study enrollment checked that evaluation and retention grants
were active, then wrote the study in a separate transaction. The read-only
check was not serialized with grant withdrawal and created no purpose-use
receipt. This weakened authorization lineage even though subsequent study reads
rechecked consent and purged invalid studies.

## Decision

For each immutable source export in an enrollment, resolve its exact evaluation
and retention grants, then call the consent ledger's atomic bundle authorization
and use-receipt operation. Bind the receipt to the VaultOps source family, the
`vaultops_study_enrollment` operation, the export identity, and the complete
snapshot digest. The ledger rechecks grant, family, and member state while
creating the receipt. Missing or withdrawn grants fail closed. Existing study
reads continue to recheck current consent and purge studies after withdrawal.

Local development behavior remains unchanged; the additional persisted receipt
is required when hosted consent enforcement is active.

## Consequences

The purpose-use ledger now records which exact grants authorized a hosted study
enrollment and when. This is repository-owned lineage evidence only; it does
not establish partner approval, legal authority, field readiness, or M5 study
completion. Those external gates remain held until actual evidence is supplied.
