# ADR-097: Require complete TITO evidence for recovery custody

## Status

Accepted for local implementation.

## Context

The recovery-manifest custody tool accepted several sections of an owner-
provided JSON manifest without validating their types and accepted older
manifests that did not include the TITO quarantine result. Malformed sections
could escape as an uncaught attribute error, and a new custody attestation
could omit a product lifecycle gate added to the restore verifier.

## Decision

- Version recovery manifests as v2 and require that version when creating new
  custody attestations.
- Validate verification, archive, and TITO quarantine sections before reading
  nested values. Reject malformed RLS counts, archive identity, TITO counts,
  digests, unresolved quarantine status, and lineage-review candidates with a
  clear validation error.
- Bind the TITO quarantine status and canonical summary digest into the v2
  custody attestation.
- Keep the attestation owner-supplied and label external deletion and
  independent custody verification as unverified.

## Consequences

- New custody records cannot be created from stale or structurally incomplete
  recovery manifests.
- A valid v2 manifest still does not authenticate the owner, remote storage,
  custody controls, or external-copy deletion.
