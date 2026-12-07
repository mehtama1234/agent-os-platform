# ADR-114: Allow keyless CiteDesk local purge

- **Status:** Accepted (repo-only deletion resilience)
- **Date:** 2026-12-06
- **Related:** ADR-072, ADR-073, ADR-113

## Context

CiteDesk local evidence cleanup reused the encrypted evidence store constructor,
which required a valid AES-256-GCM key even though single-record deletion,
expiry cleanup, inactive-grant cleanup, and source-family withdrawal only null
ciphertext and write tombstones. An absent key therefore made local deletion
unavailable at exactly the point when an operator might need to remove retained
ciphertext. Encryption readiness and cleanup capability are separate needs.

## Decision

Allow the evidence store to initialize without an encryption key for metadata
and cleanup operations. Guard encrypted writes and reads with explicit
encryption-readiness checks and return 503 when the key is unavailable. Keep
single-record deletion, expiry/inactive-grant cleanup, grant withdrawal, and
family-withdrawal cleanup available without decrypting the stored payload.
The owner retention report includes `encryption_available` for each CiteDesk
purge result so keyless cleanup is visible to the operator.

## Consequences

- A missing key no longer blocks tenant-local deletion or withdrawal fanout.
- Evidence creation and reads remain fail-closed until a valid key is supplied.
- The keyless path does not prove or perform deletion from backups, provider
  systems, logs, or exports.
- A malformed non-empty key remains a configuration error and is not silently
  replaced with keyless operation. An unset or empty value means encryption is
  unavailable but cleanup remains available.

## Acceptance

1. The app and owner retention command can initialize CiteDesk cleanup without
   `CITEDESK_ARTIFACT_KEY`.
2. Keyless `put` and `load` fail closed; keyless purge and tombstone operations
   remain available.
3. The retention report explicitly says encryption is unavailable during
   keyless cleanup.
4. Hosted data reads and writes remain held by their existing route and purpose
   gates.
