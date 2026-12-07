# ADR-131: Verify M5 adjudicator role separation in study exports

- **Status:** Accepted
- **Date:** 2026-12-06
- **Related:** ADR-076, ADR-129, ADR-130

## Context

The VaultOps API prevented finance adjudicators from matching the enrollment,
sealing, routing-review, or current/prior source-coverage owner identities. The
sealed export did not include the source-coverage attester history, and the
local M5 handoff verifier ignored the finance receipt's adjudicator identity.
Consumers therefore could not independently check the software-enforced role
separation from the exported evidence packet.

## Decision

Include the set of source-coverage attester identities in sealed result and
export payloads, within the canonical export digest. At seal time, require the
sealer to be distinct from routing reviewers. In the local handoff verifier,
require source-coverage attesters to be distinct from enrollment, sealing, and
routing-review identities; validate each finance receipt's adjudicator and
require it to be distinct from all of those identities. Validate receipt
source-family and authoritative evidence digests. Report the number of distinct
finance-adjudicator identity strings and explicitly state that this is not
proof of personhood, organizational independence, or blinding.

## Consequences

The evidence packet now supports an offline check of role separation as
represented by configured operator IDs. This remains an application-level
identity check; owner and partner evidence must establish the real people,
organizational independence, and blinding needed for M5.
