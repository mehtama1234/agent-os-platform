# ADR-109: Register the VaultOps source pair in its source family

- Status: Accepted
- Date: 2026-12-06

## Context

Closed-Loop requires exact source-family members for both its support and
billing exports. The shared family registry originally accepted exactly one
member for each of four products. The database key already allowed additional
VaultOps member rows, but the registration API rejected them. As a result, the
Closed-Loop intent writer, read path, retention review, and restore quarantine
could never observe the two required registered sources through the supported
owner workflow.

## Decision

Keep the four-member registration as the default. Permit a six-member
registration with one base record for each product plus exactly three VaultOps
records: one cohort record without a source binding and two distinct
source-bound records. Closed-Loop requires those two source-bound records to
match exactly its support and billing snapshots. Evaluation and retention
grants remain independently required for each snapshot.

The four server-verified product records continue to match the base family
records. When a family has the extended VaultOps form, the verifier also checks
the VaultOps receipt's two source bindings against the additional registered
source members. Registry and API contracts must preserve both shapes.

## Consequences

New Closed-Loop families can represent their two exact source snapshots without
overloading the single VaultOps cohort record. Existing four-member families
remain valid for workflows that do not require a source pair. The owner
registration remains an attestation and does not prove source completeness,
provider authority, or partner authorization. Hosted Closed-Loop routes remain
held pending the separate operational and external evidence gates.
