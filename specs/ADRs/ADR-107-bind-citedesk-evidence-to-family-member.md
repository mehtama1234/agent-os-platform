# ADR-107: Bind persisted CiteDesk evidence to its family member

- Status: Accepted
- Date: 2026-12-06

## Context

Persisted CiteDesk evidence required an active source-family registration, but
the storage boundary did not verify that the registered CiteDesk member named
the evidence's exact source reference and normalized document digest. This left
the operation grant bound to one snapshot while family lineage could refer to
another.

## Decision

Evidence writes require an active tenant source family with a CiteDesk member
whose `source_ref` and `source_sha256` match the normalized document snapshot.
Evidence reads recheck the same member binding before returning decrypted
payloads and first require the decrypted payload's tenant, evidence ID, schema,
source reference, family ID, and source digest to match the indexed metadata. A
legacy or malformed row with an active family but no matching member remains
stored for protected investigation and is returned without ciphertext or
plaintext.
Restore quarantine includes active-family member mismatches in its minimized
CiteDesk candidate report and tombstones their ciphertext before runtime access
is released.

## Consequences

The family registry now anchors the persisted document snapshot as well as the
operation authorization digest. It remains an owner attestation and does not
prove source authority, provider export completeness, or independent review.
Hosted CiteDesk persistence remains held, and evaluation/training eligibility
remains false.
