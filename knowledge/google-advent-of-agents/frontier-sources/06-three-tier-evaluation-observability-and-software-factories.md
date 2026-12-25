# Frontier Source 06: Three-Tier Evaluation, Unified Observability, and Software Factories Without AI Slop

- **Primary Ingested Anchors:**
  - `knowledge/google-advent-of-agents/raw-digests/s4-day04.md` (SHA-256: `bc586b05fc0572d69218dd2260c141fa05ccf3d95544f86567a8ce603eadd502`, `complete_source_read`)
  - `knowledge/google-advent-of-agents/raw-digests/s4-day02.md` (SHA-256: `a0dd18dbac6e3fbdcd0f6d18e7fc9971cbd474cf326c9c3a49d6bc9b9abcc887`, `complete_source_read`)
  - `knowledge/google-advent-of-agents/raw-digests/mcp.json` (SHA-256: `c56a0e6f7d391c23c858f4a5228bcf4a0ef1d5adf0343f7899504536e034f374`, `selected_sections_read`)
  - `knowledge/google-advent-of-agents/seasons/season-2-index.md` (SHA-256: `3ac762d2d324c5f40e185220bbfb20da3556a3d5a7ec301e78b062f92ee10011`, `complete_source_read`) — S2 Day 22 (ADK Evaluation), S2 Day 30 (Hierarchical Tracing)
  - `knowledge/google-advent-of-agents/seasons/season-3-index.md` (SHA-256: `5269ca6b29c64bc6be9ea95b82fcfe69628bef9e67b45c8f53f5f048674de437`, `complete_source_read`) — S3 Days 22–26, 30
- **Fundamental Limit:** `incentive_or_proxy_gap`

## 1. Core Thesis from Inspected Sources

Season 4 Day 04 (`raw-digests/s4-day04.md`) and Seasons 2–3 establish that shipping reliable agents—and building "software factories" that do not generate AI slop—requires **layered verification tied to immutable execution traces**:
- **Three-part evaluation / 3-Tier Testing Pyramid (S4 Day 04, chapters `07:25`–`08:37`, plus companion video *How to Evaluate Agents in Practice (3-Tier Testing Pyramid)*):**
  1. **Deterministic code checks** first for objective, machine-checkable requirements (e.g., verifying CSV export correctness, trajectory assertions in S2 Day 22).
  2. **Evidence-grounded model-as-a-judge** for subjective qualities such as explanation clarity and rubric adherence.
  3. **Human review** for real-world UX gaps and edge cases that automated checks miss.
- **Traces turned into automated evals & blast-radius maps (S2 Day 30, S3 Days 22–24):** Normalize OpenTelemetry text-and-image AI and OpenInference spans into an immutable, PII-scrubbed BigQuery audit trail (S3 Day 22); use App Topology to inspect MCP blast radius before deleting or changing tools (S3 Day 23); catch off-scope sessions with Agent Anomaly Detection (S3 Day 24). In S3 Day 22's companion AI Agent Clinic episode (`raw-digests/mcp.json`, lines 597–620), turning traces into an eval pipeline caught a **0.33 documentation quality score** that manual trace eyeballing had missed.
- **Gated self-improvement and Software Factories (S3 Days 25–26, 30; S4 Days 02 & 04):** Pair spec-first planning (`/grill-me`, parallel `/swarm` in S4 Day 02) and harness discipline (*Build a "Software Factory" That Doesn't Produce AI Slop*, Rody Davis, S4 Day 04) with **CodeMender** (proving PR security findings with sandboxed exploits before merging, S3 Day 25), **five governance gates + Day 0 kill-switch rollback** for self-evolving agents (S3 Day 26), and **Continuous Alignment** with golden-dataset policy rubrics and live AQuA audits (S3 Day 30).

## 2. Three-Lens Synthesis

### Academia Signal
Evaluation theory warns of proxy collapse (Goodhart's Law): relying solely on "vibe checks" or ungrounded model-judge scores misses silent execution failures, trajectory drift, and non-deterministic variance across repeated runs. Grounding judges in deterministic execution artifacts and separating trajectory correctness from final-text fluency closes part of this proxy gap.

### Industrial Lab Signal
Google Cloud combines OpenTelemetry text-and-image AI tracing, ADK trajectory tests (S2 Day 22), Gemini platform Agent Evaluation docs (S4 Day 04), AQuA live session auditing (S3 Day 30), and sandboxed exploit proof (CodeMender, S3 Day 25) to move agent testing from ad-hoc demos into CI/CD release gates.

### Industry Production Signal
High-velocity coding agents and multi-agent swarms (S4 Day 02) can flood repositories with plausible-looking but broken "AI slop" if generation speed outpaces verification. Production teams need fast deterministic checks on every push, evidence-grounded rubrics, and instant rollback kill-switches before enabling autonomous self-evolution.

## 3. Gap Diagnosis
There is a sharp gap between **generation velocity** (parallel swarms producing code, docs, and microsites in minutes) and **verification rigor**. Eyeballing traces misses systematic quality regressions (like the 0.33 score caught in S3 Day 22), while pure model-as-a-judge without deterministic checks or human UX sampling rewards fluent wrong answers.

## 4. Evidence Boundaries
- Grounded in `raw-digests/s4-day04.md` (lines 47, 61–63, 70, 77, 87, 90), `raw-digests/s4-day02.md`, `seasons/season-2-index.md`, `seasons/season-3-index.md`, and `raw-digests/mcp.json` (lines 585–678, 722–735).
- The 0.33 documentation quality score is cited directly from the ingested companion metadata in `raw-digests/mcp.json` (line 611).
