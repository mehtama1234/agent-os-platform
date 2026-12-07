# ADR-099: Bind purpose-use receipts to source families

## Status

Accepted for local implementation. Existing receipts remain unattributed; no
historic family linkage is inferred.

## Context

Exact CiteDesk grants retain an operation digest and grant identity, but the
append-only purpose-use receipt did not retain the registered source-family
identity already checked by custom hosted CiteDesk operations. After an
operation, operators therefore could not enumerate retained use receipts for a
family during withdrawal review without the original request payload.

## Decision

- Add nullable `source_family_id` to purpose-use receipts and index it with the
  tenant identity.
- Query, policy-resolution, and grounding routes populate the field only after
  validating active family registration and exact member lineage. Persisted
  evidence binds the family ID into its exact grant digest and checks active
  registration before storage.
- Keep legacy and fixed synthetic receipts nullable; do not infer their family
  from opaque digests.
- On family withdrawal, report attributed receipt count and an identifier
  digest, plus the tenant-wide count of older unattributed CiteDesk receipts.
  Do not return raw receipt IDs or operation snapshots.
- Keep existing receipt retention and digest-only expiration tombstones. Family
  attribution is available only for the receipt's configured retention period.

## Consequences

Operators can review retained purpose-use activity for a withdrawn family
without retaining source content or reconstructing operation payloads. This
does not retroactively bind old receipts, prove external authority, record
provider-side uses, or establish external deletion. Hosted data routes remain
fail-closed except for the previously approved exact CiteDesk operations.
