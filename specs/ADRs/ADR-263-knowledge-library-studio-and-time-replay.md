# ADR-263: Unified `/library` 5-Course First-Principles Studio & Time-Replay Integration

- **Status:** Accepted
- **Date:** 2026-12-07
- **Deciders:** Console, Knowledge & Governance Engineering
- **Supersedes / Extends:** ADR-238 (Evidence Honesty Boundaries), ADR-261 (Signal-Desk Console v2 Shell), ADR-262 (Pinned `signal-desk-ui` `86c6dbc7` Adoption)

## Context
The repository now curates five first-principles agent-engineering courses under `knowledge/` (`cmu-11768`, `stanford-cs146s`, `stanford-cs329a`, `stanford-cs329z`, and `google-advent-of-agents`) totaling **43 validated 5-Rung Why-Ladder + 3-Layer MML concept briefs** and **16 deterministic Zero-GPU verification labs**, alongside the architectural taxonomy in `docs/vision/durable-laws-vs-hacks.md`.

Previously, these artifacts lived only as raw JSON and Markdown files in `knowledge/` and `docs/vision/`. Operators inspecting traces in Decision Replay or governance boards in Workspace had no unified, zero-backend interactive studio to:
1. Traverse all 5 courses by the 4-Plane Agent OS architecture (`Plane 1 Execution & Security`, `Plane 2 Verification & Evals`, `Plane 3 Self-Improving Flywheel`, `Plane 4 Trust & Human Control`) or by the 6 fundamental limits.
2. Read concepts in strict MML order (Layer 1 everyday words → Layer 2 analogy & hidden-until-revealed transfer rubric → Layer 3 anchored formal terms & `source_sha256` → 5-Rung Why-Ladder).
3. Inspect deterministic Zero-GPU lab metrics and distinguish Durable Laws from Active Systems Moats and Temporary Harness Patches.

## Decision
1. **Static Build-Time Knowledge Index (`scripts/build_knowledge_index.py` → `apps/web/src/generated/knowledge-index.json`):**
   - Compiles all 5 courses, 43 MML packets, 16 Zero-GPU labs, and Durable Laws metadata into a single static JSON bundle with a canonical, deterministic `index_sha256`.
   - Embeds mandatory ADR-238 honesty labels at the root (`evidence_class: "repository_local_only"`, `external_m5_acceptance: "not_established"`) and preserves per-packet `review_status` (`draft_awaiting_meaning_review`) and `claims_allowed: false` flags.
2. **Unified `/library` Studio (`apps/web/src/KnowledgeLibrary.tsx`):**
   - Renders using vendored `signal-desk-ui` primitives (`Button`, `StatusTag`) and Signal Desk CSS tokens (`--bg`, `--paper`, `--tint`, `--line`, `--text`, `--sub`, `--accent`) with mobile-safe wrapping (`max-width: 100%`, `overflow-x: hidden`, `min-width: 0` on all grid/flex children for zero horizontal overflow at 390px).
   - Provides:
     - **Interactive 4-Plane Architecture Filter** + `"All Planes"` reset.
     - **Studio Section Tabs** (`MML Briefs (43)`, `Zero-GPU Labs (16)`, `Durable Laws vs. Hacks`).
     - **MML Briefs Split-Pane Reader** with course pills, 6-limit filter, keyword search, 4 concept layer tabs (`Layer 1: Plain Words`, `Layer 2: Analogy & Transfer Quiz`, `Layer 3: Formal Terms & Proof`, `5-Rung Why-Ladder`), and an explicit **"Reveal Transfer Rubric"** toggle for `Strong / Partial / Misconception` anchors.
     - **Zero-GPU Labs View** with course filter, `fundamental_limit` `StatusTag`, takeaways, and formatted metrics.
     - **Durable Laws vs. Hacks 3-Column Matrix** (`Durable Laws`, `Active Systems Moats`, `Temporary Harness Patches`).
3. **Deterministic Unit Verification (`tests/unit/test_knowledge_index.py`):**
   - Verifies `build_index()` produces all 5 courses, 43 MML packets, 16 Zero-GPU labs, non-empty `durable_laws` structure, deterministic `index_sha256`, and ADR-238 honesty labels.
4. **Time-Replay Alignment:**
   - Designed so Decision Replay traces and `/library` share the same 4-Plane vocabulary and fundamental-limit tags, enabling operators to move directly between runtime trace inspection and first-principles failure-mode proofs.

## Consequences
- **Positive:** Zero runtime backend coupling for `/library`; every brief remains source-pinned (`source_sha256`) and strictly bounded by ADR-238 honesty labels (`repository_local_only`, `external_m5_acceptance: not_established`, `claims_allowed: false`).
- **Honesty boundary:** No synthetic or external M5 acceptance claims are implied; all packets display their exact `review_status` and `claims_allowed` gate state.
- **Maintenance:** Whenever new MML packets or Zero-GPU labs are added under `knowledge/`, re-running `python3 scripts/build_knowledge_index.py` deterministically updates `knowledge-index.json` and its `index_sha256`.
