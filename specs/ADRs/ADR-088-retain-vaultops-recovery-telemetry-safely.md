# ADR-088: Retain VaultOps recovery telemetry without erasing write safety

## Status

Accepted

## Context

The shared `vaultops_recovery_attempts` table retained worker identity, lease,
attempt times, outcome, and bounded error class indefinitely. It is operational
metadata and is not required after the associated intent is terminal and its
recovery lease has expired. The related `vaultops_intents` and
`vaultops_charge_caps` tables carry idempotency and cumulative refund safety
state; deleting them under the same policy could permit replay or weaken charge
limits.

## Decision

Add `--vaultops-recovery-retention-days TENANT=DAYS` to the owner-run VaultOps
purge. It defaults to dry-run, requires an explicit per-tenant horizon from 1 to
36500 days, and reports candidate count and intent-ID digest. Apply removes a
row only when its lease is expired, its completed-attempt timestamp is valid
and older than the cutoff, its current intent has a known terminal status, and
the recorded outcome matches that status. Pending, leased, malformed,
inconsistent, and orphan rows remain and make the report require review.

The purge does not touch intent payloads, idempotency keys, charge-cap counters,
or external/provider copies. It runs under the tenant RLS context and uses
compare predicates plus row locks where PostgreSQL supports them.

## Consequences

- Operators can bound recovery-attempt metadata after an owner-approved
  retention horizon without changing refund replay or cap behavior.
- A missing tenant horizon is reported as `not_configured`; the combined purge
  cannot report complete.
- Standalone retention/deletion for the refund intent ledger and charge-cap
  counters remains open until accounting/legal policy and provider readback
  requirements are established.
- This local control does not prove provider, backup, log, or export deletion,
  and does not qualify hosted writes.
