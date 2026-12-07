# ADR-230: Fail closed on malformed cleanup CLI history

- Status: Accepted
- Date: 2026-12-07

## Context

The owner retry CLI validates that the history response contains an `attempts`
array, but it later assumes every array item is an object with a usable status.
A malformed or incompatible response can otherwise raise an unhandled
exception or appear to have no attempts.

## Decision

Before creating a report or summarizing status, the CLI requires every attempt
entry to be an object whose status belongs to the explicit cleanup status
contract: complete, review_required, failed, interrupted, or
integrity_invalid. Status values must be strings before set membership is
checked. Response JSON rejects duplicate keys, non-finite constants, and
excessive nesting. Invalid entries make the command return a controlled error.
The retention CI audit pins this validation.

## Consequences

Malformed server responses cannot be reported as successful or silently
ignored. The CLI still preserves integrity-invalid records for owner review and
does not infer provider, backup, log, or export deletion.
