# ADR-106: Revalidate persisted flywheel artifact digests

- Status: Accepted
- Date: 2026-12-06

## Context

Trajectory and grouped-split records carried immutable digests, but their read
and idempotent retry paths trusted the stored JSON without recomputing those
digests. A corrupted or directly modified row could therefore be returned even
though the persisted identity no longer matched its payload.

## Decision

Trajectory single and batch reads recompute the canonical manifest digest and
return only records matching the stored digest. Idempotent trajectory retries
reject mismatched stored content. Split writes validate the submitted frozen
assignment digest against persisted, digest-verified trajectory manifests,
require exact train/holdout family membership, and lock those manifests while
checking revocations. The revocation writer takes the same trajectory-row
lock. Split reads and idempotent retries validate the persisted split shape,
tenant and ID, and recompute that digest before returning or accepting the
existing artifact. Malformed or mismatched records fail closed.

## Consequences

Corrupted persisted payloads are unavailable through these store APIs and
require protected owner review or restore from trusted evidence. This provides
record-integrity checking, not independent verification, source authority,
partner authorization, or evaluation/training eligibility. Hosted routes
remain governed by their existing purpose holds.
