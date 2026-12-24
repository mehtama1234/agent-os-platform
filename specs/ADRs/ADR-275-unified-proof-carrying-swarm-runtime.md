# ADR-275: Unified Proof-Carrying Swarm Runtime & Verified Blueprint Proof Sheet (`DWG AOS-SWM-01`)

- **Status:** Accepted (Implemented on `feat/adr-275-proof-carrying-swarm-runtime`)
- **Date:** 2026-12-13
- **Extends:** ADR-265 (Anti-Rerun Pivot Guard & Stage-Gate Contract), ADR-266 (Single-Writer / Multi-Reader Topology & Dual-Ledger Orchestration), ADR-270 (Interactive 4-Plane Platform Blueprint), ADR-274 (Swarm Governance Control Plane UI)

## Context
ADR-265 and ADR-266 established the Plane 3 swarm governance primitives (`AntiRerunPivotGuard`, `ChainOfEnvironmentsGate`, `SingleWriterTopologyGuard`, and Dual-Ledger `TaskLedger` / `ProgressLedger`), and ADR-274 exposed an interactive client-side control plane in ScottyStudio (`SwarmGovernancePanel.tsx`). However, the `/platform` architectural blueprint (`apps/web/src/PlatformBlueprint.tsx`) did not yet surface deterministic, SHA-256-sealed proof bundles emitted directly by a unified Plane 3 swarm runtime benchmark suite.

## Decision
1. **Unified Proof-Carrying Swarm Runtime & Deterministic Benchmark Artifact (`apps/web/src/generated/swarm-benchmark-proof.json`):**
   - Composes the ADR-265 (`AntiRerunPivotGuard`, `ChainOfEnvironmentsGate`) and ADR-266 (`SingleWriterTopologyGuard`, Dual-Ledger promotion/replanning) invariants into a single deterministic proof-carrying swarm runtime harness that emits per-scenario `SwarmProofBundle` records (`run_id`, `status`, `total_steps`, `forced_pivots_triggered`, `rerun_to_pivot_ratio`, `blocked_parallel_writers`, `blocked_contaminated_reviewers`, `facts_promoted_count`, `task_ledger_revision`, `stage_gate_passed`, `failed_floors`, `evidence_class`, `bundle_sha256`) and a suite-level `suite_sha256` digest.
   - Explicitly pins `evidence_class: "repository_local_only"` and `external_m5_acceptance: "not_established"` in accordance with ADR-238.
2. **Verified Swarm Runtime Proof Sheet on `/platform` (`apps/web/src/PlatformBlueprint.tsx`, `DWG AOS-SWM-01`):**
   - Adds **Section 4 (`aria-labelledby="plt-swarm-proof"`)** rendered inside an `.guide-sheet` using the Guide architectural drawing aesthetic (`guide.css`) with a formal `TitleBlock` (`dwg="AOS-SWM-01"`, `ops="3/3"`, `status="VERIFIED"`).
   - Displays the suite verification summary (`3 / 3 Deterministic Swarm Scenarios Verified`, `suite_sha256` prefix, and `repository_local_only` honesty disclosure).
   - Renders a responsive `.guide-grid` of all 3 verified scenario proof cards (`title`, `invariant`, `status`, `forced_pivots_triggered`, `blocked_parallel_writers`, `blocked_contaminated_reviewers`, `stage_gate_passed`, and `bundle_sha256.slice(0, 12)`).
   - Provides 1-click navigation links to `/workspace?product=scottystudio` ("Open Swarm Governance Control Plane →") and `/library?tab=playground` ("Open Zero-GPU Swarm Simulator →").
3. **Viewport-Verified E2E Coverage (`apps/web/e2e/platform_blueprint.spec.ts`):**
   - Extends the `/platform` Playwright E2E suite to assert that `DWG AOS-SWM-01`, the suite summary, all 3 scenario proof cards, and both 1-click navigation links render cleanly at `1440px` and `390px` with zero horizontal overflow and zero console, page, or external network errors.

## Consequences & Honesty Boundaries
- **Zero new hosted API routes:** All 101 OpenAPI operations, the 69-held fail-closed `503` route matrix, and external M4/M5 acceptance gates remain unchanged.
- **ADR-238 honesty preserved:** Every scenario bundle and the rendered `DWG AOS-SWM-01` proof sheet explicitly disclose `repository_local_only` and do not claim hosted qualification or external M5 partner acceptance.
