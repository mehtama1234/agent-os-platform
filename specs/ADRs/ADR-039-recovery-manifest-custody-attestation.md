# ADR-039: Recovery manifest custody attestation

## Status

Accepted for implementation in the M4 field-readiness kit.

## Context

ADR-037 creates a protected recovery manifest after a successful local restore
rehearsal. The repository cannot inspect the account owner's external storage
service or prove its encryption, ACLs, retention, or deletion behavior. The
owner still needs a reviewable, minimized record binding the archive and
manifest to a chosen storage location and retention declaration.

## Decision

Add an owner-run CLI that verifies the archive SHA-256 and byte count against
the recovery manifest, hashes the complete manifest, and creates an exclusive
mode-0600 custody attestation outside the repository. The record stores the
archive and manifest digests, a SHA-256 digest of the storage locator, owner
identity, timezone-aware retention deadline, and explicit owner attestations
for encryption at rest and access-control review. It stores no raw locator,
credentials, tenant rows, or provider receipt contents.

The output status is `owner_attested`. The tool does not connect to external
storage and always records external-copy deletion as `not_verified` and
independent custody verification as false.

## Consequences

Operators gain a tamper-evident binding record for their custody declaration
and can detect archive/manifest mismatch before recording it. The record is
not proof of actual remote storage controls or deletion. Independent account
owner review and separate evidence for provider, backup, log, and export copies
remain release gates.

## Verification

Unit coverage checks successful digest binding, archive mismatch rejection,
and mandatory owner control attestations. CI and the operational runbook retain
the fail-closed external deletion status.
