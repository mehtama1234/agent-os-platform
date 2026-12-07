# ADR-089: Retain VaultOps no-replay identities after intent retention

## Status

Accepted; implementation is owner-operated and has not been exercised against a
hosted PostgreSQL account.

## Context

VaultOps currently keeps complete intent payloads indefinitely because claim
and idempotency uniqueness prevents a repeated refund after the original row is
removed. The same payload stores ticket identifiers, provider results, event
history, and mandate details. Charge-cap reservations are maintained in a
separate row and must survive intent payload removal. A recovery lease or
operator-review state must never be erased as if it were terminal.

## Decision

Add tenant-scoped `vaultops_intent_tombstones`, retaining the intent ID,
idempotency key, serialized claim key, SHA-256 of the deleted payload, and purge
timestamp. The claim and idempotency identities remain so a repeated claim
cannot generate a fresh provider write after its detailed payload expires.
PostgreSQL enforces RLS and immutable tombstones. A database insert trigger
serializes writers and rejects identities represented by tombstones. SQLite
uses the same scoped lookup in the ledger's transaction.

The owner purge accepts `--vaultops-intent-retention-days TENANT=DAYS`, is
dry-run by default, and only considers `confirmed`, `failed`, `blocked_expired`,
and `blocked_cap_exceeded` payloads older than the approved horizon. It checks
tenant, row identity, claim serialization, idempotency key, timestamps, and any
recovery lease/outcome. Confirmed writes additionally require a consistent
charge-cap row. It atomically writes the tombstone and deletes the intent and
recovery-attempt payload; it never deletes or decrements `vaultops_charge_caps`.
Malformed, pending, leased, inconsistent, or already tombstoned rows remain for
review. A repeated write for a purged identity returns HTTP 409.

## Consequences

- Detailed terminal payloads can be purged while no-replay identity and the
  cumulative refund reservation survive.
- Tombstones intentionally retain merchant/charge/claim identifiers through
  the serialized claim key. This is the minimum current mechanism that also
  supports a database-level concurrent-writer guard; the account owner must
  approve its retention horizon.
- Existing data and deployments are not automatically purged. No tenant policy
  is inferred, and the CLI does not schedule itself.
- Provider, backup, log, and export deletion are outside this local purge and
  remain unverified. Hosted write qualification remains a separate gate.
- Do not claim the retention rehearsal complete until a restored staging run
  proves isolation, tombstone persistence, charge-cap preservation, and replay
  rejection. Automated tests were not run for this change.
