# ADR-210: Pin retention compare-and-delete contracts

## Status

Accepted

## Context

Retention expiry must not delete a receipt or product artifact that changed
after the owner reviewed its dry-run candidate. Immutable tombstones must bind
the row that was actually deleted. The implementations already use conditional
deletion, but the static inventory audit did not require those compare-and-
delete clauses to remain present.

## Decision

Extend the retention inventory audit to pin the purpose-use receipt purge's
tenant/use identity, snapshot digest, exact deadline, and database cutoff in
its DELETE predicate, and require the code to report row races and verify
trigger-created tombstones. Also pin the product-artifact purge's row lock,
payload digest recheck, transaction-bound tombstone insertion, and
RETURNING-based delete confirmation. Fast-Loop's evaluation source reference
and digest remain in the product-artifact payload hash.

The audit covers these specific repository-owned purge paths. It does not
assert that provider, backup, log, export, or every other store has complete
deletion evidence; those release gates remain as recorded in the goal register.

## Consequences

Future changes that weaken either compare-and-delete path fail the retention
inventory audit. This is static contract evidence and does not replace a live
database race rehearsal or account-owner deletion evidence.

## Validation

Retention inventory audit and `git diff --check` pass. No tests or database
purge rehearsal were run.
