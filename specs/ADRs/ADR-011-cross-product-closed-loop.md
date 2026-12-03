# ADR-011: Cross-Product Closed-Loop Pipeline (CiteDesk -> VaultOps -> ScottyStudio) & Persistent Tenant Isolation

- **Status:** Accepted
- **Date:** 2026-12-02

## Decision
Wire all three newly built platform tracks into **one persistent, tenant-isolated closed-loop execution pipeline** proving the Multi-Product Agent OS thesis end-to-end:
1. **Policy Grounding (CiteDesk):** Resolve the governing policy document as of `case_timestamp` (`as_of`), extracting the exact deterministic cap (`5000` cents in H1 2026 vs. `7500` cents in H2 2026) pinned to its 64-char SHA-256 hash and verbatim source span.
2. **Supervised Idempotent Execution (VaultOps):** Bind that pinned cap into a durable `WriteMandate` on a SQLite-backed `IntentLedger`, execute through `WriteReconciler` + `ChaosRefundProvider` (guaranteeing zero double-refunds on timeout + duplicate ticket), and reconcile via authoritative provider readback.
3. **TITO Capture & Contextual Flywheel (ScottyStudio):** Automatically emit token-exact TITO turns into `TitoGateway` (measuring true `kv_cache_hit_ratio` and `extends_prev_turn`) and feed verified outcomes into `ContextualPolicyLearner` to measure held-out NLL and MCC uplift.
4. **Persistence & Tenant Isolation:** Persist every closed-loop cycle in SQLite keyed by `tenant_id` so records survive restarts with zero cross-tenant leakage.
