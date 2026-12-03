# ADR-008: VaultOps Live Write-Recovery, Idempotent Intent Ledger & Chaos Verification

- **Status:** Proposed (Parallel Track 1)
- **Date:** 2026-12-02
- **Disjoint Owned Paths:**
  - `packages/products/vaultops/intents.py`
  - `packages/products/vaultops/reconciler.py`
  - `packages/products/vaultops/chaos_provider.py`
  - `apps/api/vaultops_writes.py`
  - `apps/web/src/WriteRecovery.tsx`
  - `specs/acceptance/test_goal1_vaultops_writes.py`

## Decision
Transition VaultOps from read-only shadow reconciliation to **safe supervised write execution** with deterministic fault recovery:
1. **Durable Authority Mandate & Intent Ledger (`intents.py`):** Every write binds `(tenant_id, merchant_id, charge_id, claim_id, amount_cents, currency, cumulative_prior_refunds_cents, cap_cents, expires_at, approver)` and commits ONE durable `idempotency_key` before any external provider call.
2. **Cumulative Cap & Duplicate-Ticket Guard:** Two tickets referencing the same `(merchant_id, charge_id, claim_id)` share one durable intent; cumulative refunds across related tickets must never exceed `cap_cents` or the charge amount.
3. **Uncertain-Write State Machine (`reconciler.py`):** Provider timeout / 5xx transitions intent to `pending_reconciliation` (never blindly issuing a new key). Recovery requires reconciling **signed provider webhooks** against a **fresh authoritative provider `GET` readback**. Contradictory or stale readbacks keep the case open for operator resolution.
4. **Chaos Provider Harness (`chaos_provider.py`):** Deterministic fault injector simulating `timeout_after_commit`, `duplicate_ticket_race`, `out_of_order_webhook`, and `stale_readback` with **zero double-refunds** and **zero unauthorized writes**.
