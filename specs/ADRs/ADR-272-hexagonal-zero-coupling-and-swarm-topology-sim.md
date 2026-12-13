# ADR-272: Hexagonal Zero-Coupling Boundary Completion & Zero-GPU Simulator #6 (Single-Writer vs. Parallel-Writer Swarm)

- **Status:** Accepted (Implemented on `feat/adr-272-hexagonal-zero-coupling-swarm`)
- **Date:** 2026-12-13
- **Extends:** ADR-266 (Single-Writer / Multi-Reader & Dual-Ledger Orchestration), ADR-271 (Modular 4-Plane AST Boundary Gate & Scalability Controls)

## Context
1. **Hexagonal Zero-Coupling Completion:** ADR-271 established the permanent AST boundary gate (`tests/unit/test_architecture_boundaries.py`) with a frozen legacy ratchet covering 7 remaining `packages/* -> apps.*` imports. Eliminating that legacy coupling via shared contracts/ports in `packages/core` completes true hexagonal isolation so Planes 1–4 and vertical products depend strictly inward with zero `packages/* -> apps.*` references.
2. **Interactive Swarm Topology Intuition (Simulator #6):** ADR-266 formalized Durable Law #10 (`Single-Writer / Multi-Reader Context Topology`), grounded in Cognition (*Don't Build Multi-Agents* / *What's Actually Working*) and Anthropic (*Multi-Agent Research System*). The Knowledge Library's Zero-GPU Interactive Playground (`apps/web/src/ZeroGpuPlayground.tsx`) covered 5 laws (KV-Cache Prefill, Pass@k vs. Pass^k, Bayes Verifier Ceiling, Async Bounded-Staleness RL, and 5× Rerun Trap), leaving swarm write-coupling vs. read-only fan-out without an interactive browser-native simulator.

## Decision
1. **Hexagonal Zero-Coupling (`packages/` & `apps/api/`):**
   - Extract shared contracts/ports so `packages/*` carries zero imports from `apps.*`, shrinking the ADR-271 legacy allowlist to empty and enforcing strict inward hexagonal dependencies in CI.
2. **Zero-GPU Simulator #6 — Single-Writer vs. Parallel Swarm (`apps/web/src/ZeroGpuPlayground.tsx`):**
   - Add 6th simulator tab (`id="sim-swarm-topology"`, label `"Single-Writer vs. Parallel Swarm (ADR-266)"`, fundamental limit `information`).
   - Expose three interactive controls:
     - `Parallel Agents (N)` (`2..12`, default `6`, step `1`)
     - `Shared-State Coupling` (`0.10..0.90`, default `0.35`, step `0.05`)
     - `Read-Only Research Fan-Out Bonus` (`0.05..0.40`, default `0.20`, step `0.05`)
   - Compute deterministic client-side trajectories across `N = 1..maxAgents`:
     - **Parallel-Writer Swarm:** `(1 - coupling)^((N - 1) * 0.65) * 100`, modeling coherent delivery decay under conflicting implicit write assumptions.
     - **Single-Writer + Parallel Read-Only Intelligence (ADR-266):** `min(96, 62 + bonus * 100 * ln(N))`, modeling diminishing-returns read-only fan-out intelligence with `0%` write-conflict corruption.
   - Render a zero-dependency responsive SVG chart (`role="img"`, `aria-label="Single-Writer vs Parallel-Writer Swarm Reliability Chart"`) with four live metric cards (`Parallel-Writer Coherent Delivery (%)`, `Single-Writer + Multi-Reader Delivery (%)`, `Write-Conflict Failure Rate (%)`, `Net Topology Advantage (+pp)`).
   - Update the ADR-238 honesty footer note to cover all six client-side curves (`repository_local_only`).
3. **Knowledge Library & E2E Coverage:**
   - Update `apps/web/src/KnowledgeLibrary.tsx` tab badge from `Interactive Lab Playground (5)` to `Interactive Lab Playground (6)`.
   - Extend `apps/web/e2e/constellation_studio.spec.ts` to click `Single-Writer vs. Parallel Swarm` and assert visibility of `Single-Writer vs Parallel-Writer Swarm Reliability Chart`.

## Consequences & Honesty Boundaries
- **Zero new hosted API routes:** The hosted 101-op / 69-held / 32-non-held route matrix and external M4/M5 acceptance gates remain unchanged.
- **ADR-238 honesty preserved:** Simulator #6 is explicitly tagged `repository_local_only` as a deterministic client-side mathematical model, not an external production benchmark.
