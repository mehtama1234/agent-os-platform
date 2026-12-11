# ADR-265: Mini-Frontier-Lab (arXiv:2612.17333v1) Anti-Rerun Pivot Guard, Chain-of-Environments Stage-Gate & Interactive 5× Rerun Trap Simulator

- **Status:** Accepted (Implemented on `feat/adr-265-mfl-pivot-guard`)
- **Date:** 2026-12-11
- **Extends:** ADR-258 (GEPA Pareto Prompt Evolver), ADR-264 (Signal-Desk Constellation OS)

## Context
*Mini-Frontier-Lab: Can Agents Automate AI Research and Train Language Models from Scratch?* (`arXiv:2612.17333v1`, Dec 10, 2026; Meta FAIR / Meta TBD, Stanford, UC Berkeley, Princeton, UW) evaluated 8+ frontier agents across 29 long-horizon 8-GPU LLM R&D tasks and a 54-hour 5-stage `full-loop` chain-of-environments. Two empirical findings directly impact Plane 3 self-improvement and multi-stage agent pipelines:
1. **The 5× Rerun Trap:** Even the best frontier agents reach the human-expert Frontier bar at only **3.4% pass@1** and close less than half the gap to Frontier. Behavior logs reveal that after reading a result, agents rerun a variant of the same idea **~5× as often** as they pivot to a new idea, burning 46M–184M tokens with minimal gain.
2. **Silent Multi-Stage Collapse:** In the 5-stage `full-loop` chain-of-environments (`Pretrain → Midtrain → SFT → RL → RLHF`), top agent-trained models achieve competitive aggregate scores (`37.4` vs. `38.8` mini-AA index) while solving **0 of 2,349 terminal attempts (`TB-Lite`)** across every model.

## Decision
1. **Plane 3 Anti-Rerun Pivot Guard (`packages/plane3_flywheel/pivot_guard.py`, `gepa_evolver.py`):**
   - Add `AntiRerunPivotGuard(patience_cap=2, min_delta=0.005)` tracking per-family attempts, consecutive stalled reruns, `rerun_to_pivot_ratio`, and token burn. Once a hypothesis family hits `patience_cap` stalled reruns, `record_attempt()` returns `PivotDecision(action="force_structural_pivot", fresh_context_required=True)` and `can_run_family()` blocks further micro-tweaks on that family.
   - Integrate an optional, 100% backward-compatible `pivot_guard` hook into `gepa_evolver.evolve_and_gate_candidate(...)`.
2. **Chain-of-Environments Stage-Gate Contract (`packages/plane3_flywheel/pivot_guard.py`):**
   - Add `StageHandoffArtifact` + `ChainOfEnvironmentsGate` requiring a 64-hex SHA-256 `checkpoint_digest`, non-empty structured `notes`, and per-capability minimum floors (`capability_floors`), failing closed on silent-zero capabilities.
3. **Interactive Zero-GPU Simulator #5 & Durable Law #9 (`apps/web/src/ZeroGpuPlayground.tsx`, `docs/vision/durable-laws-vs-hacks.md`, `apps/web/src/KnowledgeLibrary.tsx`):**
   - Add `"5× Rerun Trap vs. Forced-Pivot (MFL)"` SVG trajectory simulator with live sliders (`Rerun:Pivot Ratio`, `Forced-Pivot Patience Cap`, `Experiment Budget`) and document Durable Law #9 (`Local-Optima Context Anchoring`).
4. **Constellation Atlas Update (`apps/web/src/generated/constellation-index.json`):**
   - Re-index `frontier-signal-atlas` to include the SHA-256-pinned 94th trend (`recursive-self-improvement-mfl-pivot-gap`).

## Consequences & Honesty Boundaries
- **Zero new API routes:** Hosted 101-op / 69-held / 32-non-held matrix remains unchanged.
- **Honesty preserved:** All simulator curves and unit-test telemetry explicitly pin `evidence_class: "repository_local_only"`, and the new Frontier Signal Atlas trend remains `review_status: "draft_awaiting_meaning_review"` / `claims_allowed: false`.
