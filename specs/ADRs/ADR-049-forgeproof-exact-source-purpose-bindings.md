# ADR-049: ForgeProof Exact-Source Purpose Bindings

- **Status:** Accepted
- **Date:** 2026-12-05
- **Related:** ADR-014, ADR-019, ADR-021, ADR-032, ADR-041

## Context

ForgeProof's v1 bundle digest bound a caller-declared `source_family_id`, but
did not record the exact source digest or purpose grants that authorized a
linked run. The trajectory verifier could establish payload integrity while
having no way to check whether evaluation and retention authority remained
active. The hosted ForgeProof route remains held until sandbox and end-to-end
purpose controls are qualified.

## Decision

Linked ForgeProof API requests must provide an opaque source reference, its
SHA-256 digest, and active evaluation and retention grant IDs. The API resolves
each ID in the tenant's purpose-grant ledger and checks its exact purpose,
source reference, digest, and active status before executing the candidate.
Unlinked local synthetic runs may omit the source binding.

Immediately before persistence, linked runs recheck both exact grants and hold
PostgreSQL row locks on their grant records through the bundle insert. Grant
withdrawal takes an update lock on the same records before writing its
withdrawal and running the purge. This serializes the write against revocation:
the run either fails its final check or commits first and is then visible to
the withdrawal purge.

New bundles use `forgeproof-proof.v2`. The canonical proof digest binds the
source reference, digest, and purpose-grant bindings in addition to the v1
identity fields. The trajectory verifier rechecks each exact grant on every
integrity read. A missing binding leaves purpose authority unavailable; an
inactive or mismatched grant marks the bundle revoked. No client-declared
family ID or grant ID is treated as proof by itself.

The API also requires the exact source reference and digest to be a registered
`forgeproof` member of the supplied source family, both before execution and at
persistence. Retention review and PostgreSQL restore quarantine apply the same
member check; mismatches are reported for owner review and block restore release
rather than being treated as valid lineage. The family mapping does not establish
semantic cross-product causality or external source authenticity. Withdrawing either
bound grant deletes the linked application bundle in the same tenant database
and writes an immutable hash tombstone tagged `purpose_grant_withdrawn`. The
database guard permits early deletion only when grant ID, purpose, source
reference, and source digest match the bundle binding and committed tenant
grant/withdrawal rows. Backups and exports remain a separate open deletion
fanout. Hosted routes remain fail-closed.

The bundle-list API rechecks exact evaluation and retention grants for each
linked bundle before returning it and omits records whose exact source is not a
registered ForgeProof family member. The four-product evidence verifier applies
the same membership check before counting bundle integrity. Unsupported,
malformed, expired, withdrawn, or mismatched linked records are omitted or
reported as mismatches; if the ledger is unavailable while linked records
exist, the read returns 503. Unlinked local synthetic bundles remain readable
under their tenant retention policy.

## Consequences

- The trajectory verifier can distinguish stored identity integrity from
  current exact-source evaluation and retention authority, including a
  tombstone after grant withdrawal.
- The bundle-list API does not expose linked bundle payloads after either exact
  source-purpose grant becomes inactive, even when the bundle remains stored.
- Existing v1 bundles remain stored under their configured retention horizon
  and fail closed as unsupported evidence; no data migration is required.
- Legacy v1 bundles have no exact grant IDs, so a withdrawal cannot associate
  them to a specific grant; they require owner review under the retention path.
- The owner retention command lists linked legacy or unsupported bundles in a
  minimized `lineage_review` report with bundle ID, proof digest, schema version,
  creation time, and a digest of the source-family ID. This report is an inventory
  for protected owner review only: it does not infer grant IDs, validate historical
  authority, or make a bundle eligible. Apply mode does not silently bind legacy
  bundles to grants.
- The `VerifyPatchRequest` OpenAPI contract documents the linked-run fields.
- Overall trajectory eligibility, hosted operation, and deletion completion
  remain disabled.

## Acceptance

1. A linked request without both exact active grants is rejected before sandbox
   execution.
2. A valid synthetic linked request records both bindings in the proof digest.
   A linked request whose exact source is not a registered ForgeProof family
   member is rejected before execution and rechecked before persistence.
3. The trajectory verifier reports active authority for a valid bundle and
   revoked authority after either grant is withdrawn or no longer matches.
4. Unlinked local fixtures remain usable, while authority remains unavailable
   for any bundle without a grant binding.
5. Hosted gates remain held; external authority, deletion, and sandbox
   qualification are not claimed by synthetic evidence.
