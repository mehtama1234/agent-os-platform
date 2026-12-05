# ADR-041: Preserve CiteDesk revocation lineage after payload purge

## Status

Accepted for implementation in the M3 evidence-lineage phase.

## Context

CiteDesk evidence is encrypted and bound to exact evaluation and retention
grants. Grant withdrawal immediately removes the encrypted evidence payload but
retains immutable metadata needed to prevent accidental reuse. A trajectory that
references that evidence previously reported it as merely unavailable, losing
the distinction between missing evidence and evidence invalidated by withdrawal.

## Decision

When a CiteDesk payload is purged, the trajectory verifier may report the record
as revoked only when the evidence reference's receipt digest, schema version,
source family, source reference, and source digest match the retained record
metadata, and at least one of its exact purpose grants is absent or inactive.
Any present grant must still match its exact purpose, source reference, and
source digest. The verifier never reconstructs or restores the purged payload.
Other purge reasons remain unavailable.

## Consequences

Cross-product integrity preserves the reason a source lineage became unusable
after deletion, while evidence content stays purged and evaluation/training
eligibility remains false. This classification relies on the evidence store's
immutable metadata and the tenant-scoped immutable purpose-grant ledger. It does
not turn revoked evidence into valid evidence or establish external deletion.

## Verification

The integration test creates and verifies a CiteDesk record in a four-product
trajectory, withdraws its exact evaluation grant, confirms the artifact payload
is purged through the grant withdrawal path, and asserts the linked CiteDesk
record reports `revoked` while the trajectory remains ineligible. Existing
tamper, retention, tenant-isolation, and receipt checks remain in the focused
evidence suites.
