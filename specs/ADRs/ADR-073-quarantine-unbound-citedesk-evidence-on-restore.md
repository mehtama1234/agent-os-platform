# ADR-073: Quarantine unbound CiteDesk evidence on restore

## Status

Accepted

## Context

ADR-072 advances encrypted CiteDesk evidence to schema v2 with a persisted
operation-binding digest. Existing v1 rows migrate with a null digest and are
purged on normal reads, but restore verification runs before runtime access is
released. Its source-family-only scan did not classify these legacy ciphertexts,
so they could survive the pre-access restore boundary.

## Decision

Extend PostgreSQL restore quarantine to inventory CiteDesk evidence schema and
authorization digest. Dry-run reports digest-only candidate IDs. Apply mode
compares the current ciphertext, receipt digest, source-family identity,
schema version, and operation-binding digest before tombstoning the row. Rows
without an operation binding receive reason `legacy_snapshot_unbound`; rows
bound to withdrawn source families retain `source_family_withdrawn`.

Malformed non-null digests and schema/version conflicts require owner review and
block runtime release; quarantine does not guess or rewrite them. The restore
report separates legacy-unbound candidate counts and ID digests from the broader
withdrawn-family candidates, without source content.

## Consequences

- A restore cannot expose legacy v1 CiteDesk ciphertext before the quarantine
  pass tombstones it.
- Synthetic restore tests establish software behavior only. No live PostgreSQL
  restore was performed in this workspace.
- External backups, provider logs, exports, and other copies remain outside this
  database quarantine and require separate evidence.
