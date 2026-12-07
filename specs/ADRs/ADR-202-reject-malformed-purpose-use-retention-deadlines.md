# ADR-202: Reject malformed purpose-use retention deadlines

## Status

Accepted

## Context

Purpose-use receipts are immutable until their retention deadline and are then
deleted with a digest-only tombstone. The owner purge command parses deadlines
and reports malformed values for review. PostgreSQL's delete guard also casts
the stored value to `timestamptz`, which rejects malformed values. SQLite's
guard compared `julianday(retention_until)` with the current time. For malformed
non-null values, SQLite returns `NULL`; the trigger condition could then be
treated as false and allow a direct delete that bypassed the owner purge's
review behavior.

## Decision

Replace the SQLite purpose-use delete guard so it rejects a null deadline, an
unparseable deadline, or a deadline that is still in the future. An expired,
parseable deadline remains eligible, and the existing tombstone trigger still
records the receipt digest. PostgreSQL behavior does not change.

## Consequences

Malformed purpose-use deadlines fail closed at both the owner command and the
SQLite storage boundary. They remain available for owner review and cannot be
mistaken for retention-eligible data by a direct delete. No hosted gate is
released and no external deletion evidence is implied.

## Validation

Static compilation, migration-head verification, and `git diff --check` are
recorded in the platform goal register. Tests were not run.
