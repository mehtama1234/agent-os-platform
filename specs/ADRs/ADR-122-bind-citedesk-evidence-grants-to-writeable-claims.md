# ADR-122: Bind CiteDesk evidence grants to writeable claims

- **Status:** Accepted
- **Date:** 2026-12-06
- **Related:** ADR-070, ADR-072, ADR-120

## Context

CiteDesk evidence preparation computed the authorization digest without applying
the claim validation enforced later by encrypted evidence storage. A preparation
could therefore issue a digest for more than 2 MB of claims, oversized claim
text, or an oversized citation list, while the subsequent write rejected that
same input. The existing evidence endpoints also accept an arbitrary JSON map
for each claim, so field-level request schema constraints do not capture the
full canonical claim limit.

## Decision

Use one `normalize_evidence_claims` validation function from both
`evidence_authorization_digest` and the evidence store write path. It enforces
the 1,000-claim limit, 16,000-byte per-claim text limit, 50-citation limit, and
2,000,000-byte canonical UTF-8 aggregate limit. Canonical serialization rejects
non-finite JSON numbers. Publish the claim limits on both prepare and write
request schemas and compare those generated schemas to checked-in OpenAPI in CI.

## Consequences

- Preparation cannot produce an authorization digest for claims the write path
  will reject.
- Evaluation and retention grants bind only the same canonical claims accepted
  for encrypted storage.
- This is local API/storage consistency evidence; it does not establish
  customer authority, hosted release, or external deletion.
