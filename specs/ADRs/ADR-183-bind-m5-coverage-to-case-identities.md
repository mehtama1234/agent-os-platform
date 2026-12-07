# ADR-183: Bind M5 coverage to case identities

- **Status:** Accepted
- **Date:** 2026-12-06
- **Related:** ADR-076, ADR-156, ADR-181

## Context

The source-coverage attestation reconciled an eligible denominator and omission
counts, but did not bind those counts to individual cases. The economics handoff
therefore could not check whether enrolled cases were the declared consecutive
cohort or whether the cost ledger's omitted identities were the cases the
source owner said were excluded.

## Decision

Source coverage now carries an ordered list of opaque SHA-256 eligible case
identities and groups the omitted identities by predeclared reason. The API
requires the enrolled identities to be the eligible list's prefix and omission
identities to exactly partition the remainder. The economics handoff repeats
these checks against the exported cohort, hashes identity inventories in its
minimized report, and verifies that source-eligible ledger rows reconcile to
that population. An intact legacy count-only attestation can be replaced by a
new identity-bound attestation; malformed legacy evidence remains held for
owner review. Once the identity-bound attestation is stored, it is immutable
for that study. Changing cohort identities or order requires a new study so
prior reviews and finance outcomes cannot carry across cohorts. Initial
identity-bound coverage, including a legacy upgrade, must be recorded before
any routing-review judgment exists.

## Consequences

Count-only and non-consecutive cohort claims fail closed at the software
boundary. The source owner still attests the eligible order and omission
reasons; the code does not authenticate provider exports, prove eligibility, or
establish consecutive source coverage. Independent M5 review remains required.
