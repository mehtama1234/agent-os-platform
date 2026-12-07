# ADR-217: Allow bounded clock skew for purpose-use receipts

**Status:** Accepted  
**Date:** 2026-12-07

## Context

Purpose-use receipts are timestamped by the application and checked by the
database insert guard. SQLite's millisecond clock can round behind the
application clock by a few milliseconds, causing a valid receipt for an active
grant to fail intermittently. PostgreSQL can see the same small difference
between application and server clocks.

## Decision

Allow the receipt timestamp to be at most one second ahead of the database
clock. Keep the exact grant start and expiry comparisons, receipt retention
ordering, source-family checks, and operation-to-purpose checks unchanged. The
application still generates the authorization timestamp; the database rejects
timestamps more than one second in the future.

## Consequences

Valid requests no longer fail because of subsecond clock rounding. A request
with application/database clock skew above one second remains fail closed and
requires operators to correct clock synchronization. No external authorization
evidence is inferred from this allowance.
