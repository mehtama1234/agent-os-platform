# ADR-276: CMU 11-768 Full Curriculum & Assignments Sync, 4 New MML Briefs & SOTA Research Map Pillar 09

- **Status:** Accepted (Implemented on `feat/adr-276-cmu-11768-full-curriculum-assignments`)
- **Date:** 2026-12-15
- **Extends:** ADR-264 (Constellation Atlas & Interactive Labs), ADR-268 (Permanent Content-Quality CI Gate), ADR-269 (2026 SOTA Research Map), ADR-250 (Pass^k & 3-Tier Eval Pyramid), ADR-266 (Single-Writer / Multi-Reader Topology & Dual-Ledger Orchestration)

## Context
CMU 11-768 ("AI Agents") completed its Fall 2026 technical schedule and published all four hands-on course repositories (`assignment-1`, `assignment-2`, `assignment-3`, `chess-app`) along with late-semester lectures (Lectures 17–22) covering human-agent collaboration, comprehension debt, emergent multi-agent protocol drift, production reliability (`pass^k` vs `pass@1`), and benchmark hygiene. Previously, `agent-os-platform` tracked 43 validated MML briefs and an 8-pillar SOTA Research Map (24 subtopics, 72 approaches) without dedicated curriculum/assignment navigation or a Plane 4 pillar capturing human-agent collaboration, emergent protocols, and appropriate reliance.

## Decision
1. **Full Sync of CMU 11-768 Repositories & Live Schedule (`knowledge/cmu-11768/`):**
   - Synchronizes all 4 `cmu-agents` GitHub repositories (`assignment-1` agent harness & chess tools, `assignment-2` Harbor evaluation & validator harness, `assignment-3` ScottyRL / async RLVR rollout stack, and `chess-app`) alongside structured assignment study guides (`assignment-1-harness.md`, `assignment-2-evals-harbor.md`, `assignment-3-scottyrl.md`).
   - Pins the complete `cmu-agents.com` technical schedule: all 22 technical lectures, 20 published YouTube lecture recordings (including the December 12 late-semester releases), and 21 slide PDFs.
2. **4 New Validated 5-Rung Why-Ladder + 3-Layer MML Briefs (43 → 47 Total Briefs):**
   - Adds 4 source-pinned, CI-validated MML concept packets covering the CMU 11-768 late-semester and assignment core mechanisms (Harbor container-isolated evaluation, ScottyRL / AReaL-DTA async rollouts, human-AI collaboration & comprehension debt, and `pass^k` reliability & appropriate reliance), bringing the platform total from 43 to 47 briefs.
   - Enforces the ADR-268 plain-language gate: zero marketing clichés, zero circular result-words, all 5 Why-Ladder rungs grounded in the 6 fundamental limits, and `claims_allowed: false` until human Meaning Review.
3. **SOTA Research Map Pillar 09 Expansion (`apps/web/src/generated/sota-research-map.json`, `apps/web/src/SotaResearchMap.tsx`):**
   - Extends the 2026 SOTA Research Map from **8 → 9 Pillars**, **24 → 27 Subtopics**, **24 → 27 Open Research Problems**, and **72 → 81 Solution Approaches**.
   - Adds **Pillar 09 (`human-agent-collaboration-and-reliability`, Plane 4)**: *"Human-Agent Collaboration, Emergent Protocols & Reliability"* with 3 subtopics:
     1. `reliability-pass-k-and-appropriate-reliance` (`incentive_or_proxy_gap`, `inflecting`) — Karthik Narasimhan's Lecture 22 (`pass^k` consistency vs `pass@1`, Agentic Benchmark Checklist, calibrated human reliance).
     2. `human-ai-collaboration-and-comprehension-debt` (`feedback_or_delay`, `open_bottleneck`) — Valerie Chen's Lecture 19 (`(Im)Paired Programming`, Completion ≠ Collaboration) and Zora Wang's Lecture 17 (`GDPval`, `CollabSkill`, personalized comprehension checks).
     3. `emergent-multi-agent-protocol-drift` (`information`, `open_bottleneck`) — Lecture 18 ("Multi-Agent Interaction"): private shorthand drift under tight turn budgets vs. typed handoff contracts, `SWEET-RL`, and grounded debate.
   - Lightly enriches cross-references in Pillars 04, 05, 06, and 08 to `Harbor`, `WebDreamer`, `ScottyRL`, `AReaL-DTA`, and `Meta-Harness` without altering any existing pillar or subtopic IDs.
   - Updates `SotaResearchMap.tsx` so all KPI counters (`9 Pillars · 27 Subtopics · 27 Open Research Problems · 81 Solution Approaches · 6 Fundamental Limits`) and overview headers render dynamically from the JSON payload in a balanced 3×3 desktop pillar grid.
4. **New `/library` CMU 11-768 Lectures & Assignments Hub (`apps/web/src/KnowledgeLibrary.tsx`):**
   - Surfaces a dedicated CMU 11-768 Lectures & Assignments Hub inside `/library`, connecting all 22 lectures, 20 YouTube links, 21 slide PDFs, and Assignments 1–3 (`assignment-1`, `assignment-2` / Harbor, `assignment-3` / ScottyRL) directly to the platform's MML briefs, Zero-GPU playgrounds, and SOTA Research Map Pillar 09.

## Consequences & Honesty Boundaries
- **Evidence boundary preserved (ADR-238):** `sota-research-map.json` retains `evidence_class: "repository_local_only"` and `external_m5_acceptance: "not_established"`; all 47 MML briefs maintain explicit provenance hashes and review gates.
- **Zero new hosted API routes:** All OpenAPI operations, fail-closed `503` route guards, and external M4/M5 acceptance boundaries remain untouched.
- **Content-quality CI contract:** All 9 pillars, 27 subtopics, and 81 solution approaches pass the ADR-268 zero-cliché and zero-circular-word checks.
