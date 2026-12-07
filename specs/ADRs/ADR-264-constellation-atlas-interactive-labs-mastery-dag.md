# ADR-264: Signal-Desk Constellation OS — 3-Lens Frontier Atlas, Interactive Zero-GPU Lab Playground, Active Mastery Studio & Visual Trace DAG

- **Status:** Accepted (Implemented on `feat/adr-264-constellation-labs-mastery`)
- **Date:** 2026-12-07
- **Supersedes / Extends:** ADR-262 (`signal-desk-ui` adoption), ADR-263 (`/library` 5-Course MML Studio & Time-Travel Decision Replay)

## Context
ADR-263 launched the `/library` 5-course MML Studio (43 briefs, 16 Zero-GPU labs) and the linear `DecisionReplay` scrubber. Across the broader research constellation (`frontier-signal-atlas` and 28 first-principles course repositories), 93 3-Lens Frontier trends and 461 validated Why-Ladder briefs exist, while the Zero-GPU labs were read-only cards and `DecisionReplay` lacked a clickable trace graph linking runtime events back to first-principles explanations.

## Decision
1. **Wave 1 — Constellation Indexer & 3-Lens Frontier Atlas (`scripts/build_constellation_index.py`, `apps/web/src/ConstellationAtlas.tsx`):**
   - Compile a deterministic, self-contained static index (`apps/web/src/generated/constellation-index.json`, ~201 KB, SHA-256 sealed) covering all **93 Frontier Signal Atlas 3-Lens trends** across 20 themes and **28 courses / 461 briefs** mapped across the 6 Fundamental Limits.
   - Render an interactive 6-Fundamental-Limit Constellation Graph SVG and filterable 3-Lens Triangulation Board (`Academia`, `Industrial Lab`, `Industry`, `Gap Diagnosis`) using vendored `signal-desk-ui` primitives.
2. **Wave 2 — Interactive Browser-Native Zero-GPU Lab Playground (`apps/web/src/ZeroGpuPlayground.tsx`):**
   - Provide 4 deterministic client-side SVG visual simulators mirroring the Python Zero-GPU labs 1:1 (Quadratic Prefill & KV-Cache, Pass@k vs. Pass^k Reliability, Bayes Verifier False-Positive Ceiling, Bounded-Staleness Async RL Utilization) with zero server latency and ADR-238 `repository_local_only` honesty disclosures.
3. **Wave 3 — Active Mastery & Transfer Quiz Studio (`apps/web/src/MasteryWorkbench.tsx`):**
   - Persist Layer 2 transfer answers and `Strong / Partial / Misconception` self-grades in `localStorage`, render a live Course × 6-Fundamental-Limit Mastery Heatmap with Due-for-Review count, and support JSON study-portfolio export.
4. **Wave 4 — Visual Trace DAG & Runtime-to-First-Principles Deep-Links (`apps/web/src/DecisionReplay.tsx`, `apps/web/src/KnowledgeLibrary.tsx`):**
   - Upgrade `DecisionReplay` with a clickable 5-node `Interactive Execution Trace DAG` SVG, synthetic local TITO token/logprob telemetry strip, and per-turn `/library?tab=...&limit=...` deep-links hydrated by `KnowledgeLibrary`.
5. **Wave 5 — `frontier-signal-atlas/site/` Signal-Desk Theme & `Cmd+K` Palette:**
   - Port `signal-desk-ui/src/tokens.css` (`signal-desk-theme.css`) and zero-dependency `cmd-palette.js` into `frontier-signal-atlas/scripts/build_site.py` across all 102 generated site pages.

## Consequences & Honesty Boundaries
- **Zero new API routes:** Hosted 101-operation / 69-held / 32-non-held matrix remains untouched.
- **Zero external npm dependencies:** All new views are lazy-loaded Vite chunks using vendored `signal-desk-ui` primitives and native SVG.
- **Honesty preserved:** All simulated telemetry, client-side mathematical curves, and draft trend/MML packets explicitly declare `evidence_class: "repository_local_only"` and `external_m5_acceptance: "not_established"`.
