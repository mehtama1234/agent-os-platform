# ADR-015: Plane 3 Fast-Loop Automated Harness Optimizer & Model-Upgrade Auto-Pruning

- **Status:** Accepted
- **Date:** 2026-12-03

## Context
In Plane 3 (the learning flywheel), prompt and `SKILL.md` harness rules accumulate quickly to patch recurring failure families on a given base model (e.g., `model-v1`). Two operational failure modes emerge without automated gating and pruning:
1. **Unverified or harmful harness patches** can fix one symptom while silently regressing clean cases or other failure families.
2. **Harness bloat across base-model upgrades** ("stale scaffolding"): when the platform upgrades from `model-v1` to `model-v2`, capabilities that `model-v2` now solves natively (such as explicit-zero falsy coercion) no longer benefit from prompt rules, while domain-specific grounding rules (such as `as_of` temporal policy caps) still carry essential lift.

## Decision
Implement a persistent, tenant-isolated **Fast-Loop Automated Harness Optimizer** in `packages/plane3_flywheel/fast_loop.py` exposed via `apps/api/fast_loop.py`:

1. **Frozen Held-Out Evaluation & Terminal-Excluded Macro-MCC Gate (`propose_and_gate`):**
   - Evaluates baseline vs. candidate `SKILL.md` rules across a deterministic held-out benchmark spanning three cross-product failure families (`falsy_zero_coercion` on `forgeproof`, `stale_policy_cap` on `vaultops`, `rubber_stamp_bypass` on `citedesk`), clean negative controls, and terminal-failure cases (`terminal_crash`).
   - A failure-family proposal must name its catalogued product, and every evaluation/pruning model ID must exist in the frozen benchmark. Unknown models are rejected rather than scored against `model-v1` defaults.
   - Computes `baseline_mcc` and `candidate_mcc` via `packages.plane2_verification.macro_mcc.score_macro_mcc` with terminal exclusion on `terminal_crash`.
   - Promotes a candidate patch **only** when `candidate_pass_rate > baseline_pass_rate`, `candidate_mcc >= baseline_mcc`, and `regressions == 0`. Harmful patches (e.g., `rubber_stamp_bypass`) are rejected (`promoted=False`, `regressions > 0`) and never written to active patches.

2. **Leave-One-Out Model-Upgrade Auto-Pruning (`prune_for_model_upgrade`):**
   - On a base-model upgrade (e.g., `model-v2`), iterates all `status="active"` patches for `tenant_id` and runs leave-one-out ablation (`with_patch_pass_rate` vs. `without_patch_pass_rate`, `marginal_lift = with - without`).
   - Any patch with `marginal_lift < min_marginal_lift` (default `0.02`) is marked `status="pruned"` with `pruned_on_model=upgraded_model` (e.g., `falsy_zero_coercion` drops to `0.0` lift on `model-v2` and is pruned).
   - Patches that retain lift above the threshold (e.g., `stale_policy_cap` retaining `>= 0.15` marginal lift on `model-v2`) remain `status="active"` (`action="kept"`).

3. **SQLite Persistence & ADR-012 Multi-Tenant Isolation:**
   - Stores patches in SQLite (`FAST_LOOP_DB`, default `agent-os-fast-loop.sqlite3`) keyed by `(tenant_id, patch_id)` for idempotent promotion and restart durability.
   - Exposes `/v1/flywheel/fast-loop/propose`, `/v1/flywheel/fast-loop/prune`, and `/v1/flywheel/fast-loop/patches` via `make_router(tenant_dep)` enforcing ADR-012 `401` / `403` tenant boundaries when `app.state.auth_enforced` is enabled, defaulting omitted `tenant_id` to the authenticated tenant owner.
