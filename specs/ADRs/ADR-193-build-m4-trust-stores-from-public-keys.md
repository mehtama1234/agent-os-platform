# ADR-193: Build M4 trust stores from public keys

- **Status:** Accepted
- **Date:** 2026-12-06
- **Related:** ADR-190, ADR-191, ADR-192

## Context

The signed M4 packet verifier depended on an externally supplied trust store,
but the repository offered no constrained way to assemble one from signer
public keys and the reviewed role vocabulary. Hand-built trust JSON could
contain duplicate key aliases or unsupported roles.

## Decision

Add a protected trust-store builder that imports PEM Ed25519 public keys,
allows only roles in the canonical M4 owner inventory plus evidence custody
and field review, rejects duplicate signer IDs and public-key fingerprints,
and writes a new mode-0600 trust-store file outside the repository. It never
loads private keys. Account owners must verify signer identity and public-key
fingerprints out of band before assigning trust.

## Consequences

Trust-store structure and role vocabulary are less error-prone. The builder
does not authenticate identities or establish the trust root; owner-controlled
key exchange and trust-store custody remain required.
