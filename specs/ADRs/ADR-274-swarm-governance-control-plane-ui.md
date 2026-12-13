# ADR-273: Router Decomposition Wave 2, Interactive Swarm Governance Control Plane & Live Blueprint Telemetry

- **Status:** Accepted (Implemented on `feat/adr-273-swarm-control-plane-and-live-blueprint`)
- **Date:** 2026-12-13
- **Extends:** ADR-265 (Anti-Rerun Pivot Guard), ADR-266 (Single-Writer / Dual-Ledger Orchestration), ADR-270 (Interactive 4-Plane Platform Blueprint), ADR-271 (Modular Boundary Gate), ADR-272 (Hexagonal Zero-Coupling, Live Bulkhead Middleware, Modular Routers & Worker Split)

## Context
ADR-265 and ADR-266 implemented the Plane 3 backend contracts (`packages/plane3_flywheel/pivot_guard.py` and `packages/plane3_flywheel/dual_ledger.py`), and ADR-271/272 delivered modular API routers (`apps/api/routers/*`), live `TenantConcurrencyBulkhead` middleware, the dedicated worker process split (`scripts/run_worker.py`), and a 0-violation hexagonal AST modularity gate (`tests/unit/test_architecture_boundaries.py`). Operators inside ScottyStudio lacked an interactive control-plane workbench to exercise the pivot guard, single-writer lease board, and dual-ledger promotion/replan loop, and `/platform` (`PlatformBlueprint.tsx`) did not yet surface the new modular router / worker split / zero-coupling telemetry.

## Decision
1. **Interactive Swarm Governance Workbench (`apps/web/src/SwarmGovernancePanel.tsx`):**
   - Zero external npm dependencies; uses vendored Signal Desk UI `Button` and `StatusTag` primitives with responsive light/dark CSS tokens (`--bg`, `--paper`, `--text`, `--sub`, `--line`, `--accent`) and mobile-safe layout at `390px` (`overflow-x: hidden`, `min-width: 0`).
   - Exposes a 3-tab control plane (`role="tablist"`, `aria-label="Swarm Governance Controls"`):
     - **Anti-Rerun Pivot Guard (ADR-265):** Interactive sandbox where logging stalled reruns on `Recipe A` triggers `FORCE_STRUCTURAL_PIVOT` + `fresh_context_required: true` + family block on the 3rd click (after 2 stalled reruns), while `Execute Structural Pivot (Recipe B)` clears the stall and lowers the rerun:pivot ratio.
     - **Single-Writer Topology Guard (ADR-266):** Interactive lease board supporting `Acquire Writer Lease (Agent-1)`, `Attempt 2nd Writer (Agent-2)` (`BLOCKED: Parallel-Writer Swarm Forbidden`), `Add Read-Only Researcher`, `Test Contaminated Reviewer` (`BLOCKED: Clean-Context Reviewer Required`), and `Reset Leases`.
     - **Dual-Ledger Orchestrator (ADR-266):** Displays `TaskLedger` (`given_facts` vs. `educated_guesses`) and `ProgressLedger` (`stall_count`, `replan_required`), with `Promote Guess with SHA-256 Proof` and `Trigger Outer-Loop Replan` controls.
   - Pins an explicit ADR-238 honesty strip: `repository_local_only · deterministic client-side mirror of packages/plane3_flywheel/{pivot_guard,dual_ledger}.py`.
2. **ScottyStudio Lazy Mounting (`apps/web/src/main.tsx`):**
   - Lazily mounts `SwarmGovernancePanel` inside a `<details>` block titled `"Swarm Governance Control Plane (ADR-265/266)"` alongside `SignalDeskBoards` and `DecisionReplay`, wrapped in `<PanelBoundary>` and `<Suspense>`.
3. **Live Architecture Blueprint Update (`apps/web/src/PlatformBlueprint.tsx`):**
   - Updates Plane 4, ScottyStudio, and the Platform Breadth & Honesty Matrix to reflect modular API routers (`apps/api/routers/*`), the dedicated background worker split (`scripts/run_worker.py`), live `TenantConcurrencyBulkhead` middleware (`apps/api/production_middleware.py`), `SwarmGovernancePanel.tsx`, and the `0`-violation hexagonal AST modularity gate (`ADR-271/272`).
4. **4-Project Playwright E2E Coverage (`apps/web/e2e/swarm_governance.spec.ts`):**
   - Exercises all 3 Swarm Governance tabs inside ScottyStudio across all 4 viewport/theme projects (`desktop-light`, `desktop-dark`, `mobile-light`, `mobile-dark`) with zero horizontal overflow and zero console, page, or external network errors.

## Consequences & Honesty Boundaries
- **Zero new hosted API routes:** All 101 OpenAPI operations, the 69-held fail-closed `503` route matrix, and external M4/M5 acceptance gates remain unchanged.
- **ADR-238 honesty preserved:** `SwarmGovernancePanel` is explicitly labeled `repository_local_only` and `external_m5_acceptance: not_established`.
