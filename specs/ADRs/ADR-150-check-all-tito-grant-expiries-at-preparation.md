# ADR-150: Check all TITO grant expiries during preparation

- **Status:** Accepted
- **Date:** 2026-12-06
- **Related:** ADR-140, ADR-141, ADR-147, ADR-148

## Context

The point-in-time TITO preparation validator checked grant status and source binding, but did not consistently compare current expiry across training and capture grants. Atomic job admission repeats stronger checks, so it remained fail-closed, but preparation could report an expired authorization as valid and could accept a manifest after its retention deadline.

## Decision

Capture one UTC instant for preparation validation. Reject an expired manifest, and require every capture, training, and retention grant to have a parseable timezone-aware expiry later than that instant. Retention grants must also cover the manifest's retention deadline.

## Consequences

The early preparation result now agrees with the later admission gate on expiry without replacing its transaction-bound rechecks. Missing, malformed, naive, and expired deadlines fail closed.
