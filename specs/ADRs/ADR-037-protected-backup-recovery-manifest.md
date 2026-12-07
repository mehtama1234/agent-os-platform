# ADR-037: Write a Protected Backup Recovery Manifest

**Status:** Implemented as an optional operator artifact; hosted backup custody remains unverified.

## Context

The PostgreSQL rehearsal already produces an archive, restores it to a scratch
database, checks tenant fingerprints and restricted-role behavior, quarantines
ineligible training/release artifacts, and removes the scratch database. Its
results were only printed to stdout, leaving operators without one compact
artifact that binds the archive to the restore evidence.

## Decision

- Add an optional `--manifest-out` destination to the backup verifier. Create the
  manifest only after restore verification and scratch cleanup succeed.
- Require the destination to be a new file outside the repository and create it
  exclusively with mode `0600`.
- Record archive name, byte length and SHA-256; source database name, runtime role
  name and schema revision; tenant IDs with per-tenant fingerprint digests and
  row counts; forced-RLS table count; invariant and quarantine counts; and explicit
  external deletion/backup-custody states.
- Record only digests, counts and bounded metadata. Never include URLs, passwords,
  source rows, provider checkpoint IDs, or exception text.
- Mark provider checkpoint deletion and external-copy verification as unverified;
  the manifest is a software rehearsal receipt, not hosted backup evidence.

## Consequences and limits

The optional manifest makes a successful rehearsal reviewable and binds it to the
exact archive bytes. It does not establish encryption or custody of the archive,
PITR/region recovery, a hosted rehearsal, or provider/backups/log/export deletion.
