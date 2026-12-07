# ADR-160: Bind ForgeProof restore deletion to inspected payload

- **Status:** Accepted
- **Date:** 2026-12-06
- **Decision owners:** Platform engineering

## Context

Restore quarantine identifies ForgeProof bundles for deletion after checking
their source-family and exact-purpose lineage. The delete compared the bundle
ID, proof digest, and family ID, but not the inspected payload containing the
source reference, source digest, and grant bindings. A concurrent row change
could leave those checks matching while changing the lineage that justified
deletion.

## Decision

Carry the exact inspected `payload_json` with every ForgeProof quarantine
candidate. Require an exact payload match in the conditional delete, in
addition to the bundle ID, proof digest, and family ID. A mismatch fails the
transaction and keeps restore release blocked.

## Consequences

Restore-time ForgeProof deletion is bound to the payload whose lineage was
reviewed. This is a repository-side race control; it does not establish
external sandbox qualification, provider-copy deletion, or hosted restore
readiness.
