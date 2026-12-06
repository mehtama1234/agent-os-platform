# ADR-085: Require a registered source family for hosted VaultOps studies

## Status

Accepted

## Context

VaultOps study enrollment persisted a `cohort_ref` and exact source export
bindings, but only checked whether that family had been withdrawn. In staging
or production, enrollment could therefore create a study whose family had never
been registered. Later receipt issuance required registration, leaving a study
that was enrolled and potentially sealed but could not produce its expected
family-bound evidence.

## Decision

When purpose enforcement is active in staging or production, require the
`cohort_ref` to resolve to a registered source family while locking the
registration row. Continue to reject a withdrawn family before inserting the
study. Local synthetic development may enroll without registration so fixtures
remain isolated from external authority claims.

## Consequences

Hosted VaultOps study records now start with a registered family identity and
can participate in the existing withdrawal and receipt checks. A registration
is still an owner claim: this gate does not prove that the source family members
are complete, that the cohort is consecutive, or that the owner had external
authority. Those require independent M5 evidence.
