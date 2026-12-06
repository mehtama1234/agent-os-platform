# ADR-092: Bind hosted CiteDesk evaluation to registered source families

## Status

Accepted for local implementation; hosted route gate policy remains unchanged.

## Context

ADR-070/071 bind CiteDesk query, policy resolution, and grounding evaluation
grants to the canonical operation snapshot. The released hosted custom-document
routes did not also prove that the supplied normalized documents belonged to an
active tenant source family. An exact operation grant alone could therefore
authorize an evaluation snapshot whose source lineage had never been registered
or had since been withdrawn.

## Decision

- For hosted custom-document CiteDesk query, policy-resolution, and grounding
  preparation and execution, require a tenant source-family ID.
- Resolve that family through the tenant-scoped registry at preparation and
  execution. Require an active family with one CiteDesk member whose source
  reference matches the request and whose registered source digest matches the
  server-normalized document snapshot.
- Include the family ID, registration digest, and source-document digest in the
  operation snapshot that the evaluation grant authorizes. A changed or
  withdrawn family therefore cannot reuse the prior grant.
- Include the family ID in evaluation responses when custom family-bound
  documents are used. Additive request fields remain optional in the API model
  so the fixed synthetic-corpus workflow stays compatible.
- Do not claim that registry membership proves external source authority. The
  registry remains an owner attestation, and the hosted routes still require
  the other North Star evidence gates.

## Consequences

- Every custom hosted CiteDesk evaluation must start from a registered family
  that includes the exact normalized source snapshot.
- Preparation grants become invalid if the family registration or source
  snapshot changes or the family is withdrawn before execution.
- Existing fixed synthetic-corpus flows remain available under their existing
  exceptions. Persisted evidence routes remain held.
- This improves application lineage only. It does not prove legal authority,
  semantic correctness, external deletion, or customer outcomes.
