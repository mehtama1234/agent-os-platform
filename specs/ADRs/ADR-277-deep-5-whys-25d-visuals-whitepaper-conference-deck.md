# ADR-277: Deep 5-Whys Synthesis, 2.5D Isometric Visuals, Conference Whitepaper & 16-Slide Interactive Deck

- **Status:** Accepted (Implemented on `feat/adr-277-deep-5-whys-25d-visuals-whitepaper-deck`)
- **Date:** 2026-12-20
- **Extends:** ADR-276 (CMU 11-768 Full Curriculum & Assignments Sync & Pillar 09), ADR-269 (2026 Frontier Research Map), ADR-268 (Permanent Content-Quality CI Gate), ADR-266 (Single-Writer / Multi-Reader & Dual-Ledger Orchestration), ADR-265 (Anti-Rerun Pivot Guard & Stage-Gate Contract), ADR-250 (`pass^k` & 3-Tier Eval Pyramid)

## Context
Following ADR-276, `agent-os-platform` unified the full CMU 11-768 Fall 2026 schedule (23 technical lectures, Assignments 1–3, Half-Semester Research Project), 47 validated 5-Rung Why-Ladder + 3-Layer MML briefs, and the 9-pillar Frontier Research Map (27 open research problems, 81 solution approaches). However, readers and conference audiences lacked a single end-to-end narrative synthesis and visual keynote deck connecting all four planes of the Agent Operating System, the six fundamental limits, and the durable-laws-versus-temporary-patches strategic filter.

## Decision
1. **End-to-End First-Principles Whitepaper (`knowledge/cmu-11768/WHITEPAPER.md`):**
   - Publishes *"From Prompts to Proof-Carrying Agent Systems: A First-Principles Synthesis of AI Agents (CMU 11-768 & 2026 Frontier)"*.
   - Leads every section with ordinary everyday pictures before attaching formal technical terms, climbing down to the six fundamental limits (`information`, `waiting_or_movement`, `feedback_or_delay`, `sample_support`, `boundary_constraint`, `incentive_or_proxy_gap`).
   - Synthesizes the Four-Plane Agent OS (Plane 1 Execution & 84.6% KV-cache prefix savings / progressive skills / MicroVM sandboxes; Plane 2 Harbor containerized verifiers / Macro-MCC judges / mutation testing / `pass^k`; Plane 3 ScottyRL TITO token-space highway / bounded-staleness async GRPO / GEPA fast loop / Anti-Rerun Pivot Guard; Plane 4 `(Im)Paired Programming` comprehension debt / emergent protocol drift / Single-Writer Dual-Ledger swarm), embeds all five 2.5D isometric illustrations, summarizes all 9 Pillars (27 Open Problems, 81 Solution Approaches), documents Assignments 1–3 and the Research Project, and codifies Durable Laws vs. Temporary Harness Patches.
2. **Five Custom 2.5D Isometric Illustrations (`apps/web/public/illustrations/`):**
   - Anchors the whitepaper and conference deck in five bespoke 2.5D architectural diagrams:
     - `/illustrations/big-picture-4plane-os-25d.jpg`
     - `/illustrations/plane1-harness-sandbox-25d.jpg`
     - `/illustrations/plane2-harbor-evals-25d.jpg`
     - `/illustrations/plane3-scottyrl-flywheel-25d.jpg`
     - `/illustrations/plane4-human-trust-25d.jpg`
3. **16-Slide Structured Conference Deck (`knowledge/cmu-11768/conference-deck.json` & `knowledge/cmu-11768/CONFERENCE_DECK.md`):**
   - Defines `conference-deck/v1` with 16 slides spanning 5 Acts, speaker notes, headline theses, Deep-Why callouts, grounded key statistics, and full coverage of all 11 bespoke visual types (`hero_25d`, `plane1_25d`, `plane2_25d`, `plane3_25d`, `plane4_25d`, `chart_kv_cache`, `chart_pass_k`, `chart_async_rl`, `chart_limits_matrix`, `five_whys_ladder`, `durable_laws_board`).
   - Ships a synchronized printable/exportable Markdown deck (`CONFERENCE_DECK.md`) with 1-to-1 parity to `conference-deck.json`.

## Consequences & Honesty Boundaries
- **Evidence boundary preserved (ADR-238):** All figures trace strictly to repository-local artifacts (`evidence_class: "repository_local_only"`, `external_m5_acceptance: "not_established"`), pinned CMU 11-768 course specs, and deterministic zero-GPU verification labs (`labs/lab01`–`labs/lab08`).
- **Zero new hosted API routes:** All OpenAPI contracts, fail-closed `503` guards, and M4/M5 acceptance boundaries remain untouched.
- **Strict content-quality gate (ADR-268):** All four deliverables (`WHITEPAPER.md`, `conference-deck.json`, `CONFERENCE_DECK.md`, and this ADR) are verified to contain zero marketing clichés and zero circular result-words, and `conference-deck.json` passes strict JSON schema validation.
