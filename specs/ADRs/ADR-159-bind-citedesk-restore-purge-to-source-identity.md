# ADR-159: Bind CiteDesk restore purge to source identity

- **Status:** Accepted
- **Date:** 2026-12-06
- **Decision owners:** Platform engineering

## Context

PostgreSQL restore quarantine inspected CiteDesk evidence rows and selected
expired, unbound, withdrawn, or otherwise invalid ciphertext for scrubbing. Its
conditional update compared the family, receipt, authorization, schema, grant,
and deadline fields, but did not compare `source_ref` or `source_sha256`. A row
whose source identity changed after inspection could therefore still match the
scrub update.

## Decision

Carry the inspected source reference and source digest in every CiteDesk
quarantine candidate. Require both values to match in the conditional update
that clears ciphertext and records the purge reason. If any inspected identity
field changed, quarantine fails the transaction and keeps restore release
blocked for review.

## Consequences

Restore-time CiteDesk scrubbing is now bound to the complete indexed source
identity as well as its authorization and retention state. The change is a
repository-side compare-and-scrub control; it does not establish deletion from
external copies or hosted restore qualification.
