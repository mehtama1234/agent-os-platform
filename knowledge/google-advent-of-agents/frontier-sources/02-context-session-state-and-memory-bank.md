# Frontier Source 02: Context, Session, State, and Memory Bank Architecture

- **Primary Ingested Anchors:**
  - `knowledge/google-advent-of-agents/raw-digests/s4-day04.md` (SHA-256: `bc586b05fc0572d69218dd2260c141fa05ccf3d95544f86567a8ce603eadd502`, `complete_source_read`)
  - `knowledge/google-advent-of-agents/raw-digests/s4-day01.md` (SHA-256: `48ffea7a00a2a590a38a8cb7cda67e12d324040698fc83ce0ae07291b2d77727`, `complete_source_read`)
  - `knowledge/google-advent-of-agents/raw-digests/s4-day03.md` (SHA-256: `48dd1221af7bbc8d4f83f8d8e28e21a416f24771e2827f524f621c99a3c6ce03`, `complete_source_read`)
  - `knowledge/google-advent-of-agents/seasons/season-1-index.md` (SHA-256: `1b3a8d1c6f9cbb1673461faf8c07089cc2e3ec9779758b82887e7078cc9859aa`, `complete_source_read`) — S1 Day 08 (Context as a Compiled View), S1 Day 09 (Undo/Time Travel), S1 Day 10 (Big Context ≠ Better Memory)
  - `knowledge/google-advent-of-agents/seasons/season-2-index.md` (SHA-256: `3ac762d2d324c5f40e185220bbfb20da3556a3d5a7ec301e78b062f92ee10011`, `complete_source_read`) — S2 Day 05 (GoodmemPlugin), S2 Day 15 (Agentic search-grounded reading with Vector Search 2.0)
  - `knowledge/google-advent-of-agents/seasons/season-3-index.md` (SHA-256: `5269ca6b29c64bc6be9ea95b82fcfe69628bef9e67b45c8f53f5f048674de437`, `complete_source_read`) — S3 Day 15 (Agent Memory: Stop Leaks Across Users, Teams & Regions)
- **Fundamental Limit:** `information`

## 1. Core Thesis from Inspected Sources

Across Seasons 1–4, Advent of Agents converges on a strict architectural separation of agent memory by scope and lifetime rather than dumping everything into a single growing prompt window:
- **Context as a compiled view (S1 Day 08) & Big Context ≠ Better Memory (S1 Day 10):** Long-running sessions suffer from latency and "lost in the middle" degradation; ADK counters this with Context Caching, Context Compaction, and built-in time travel/undo (S1 Day 09).
- **Three-way operational split (S4 Day 04):**
  1. **Session:** Full conversation transcript and tool history (persisted so sessions can resume across surfaces).
  2. **Application State:** Structured key-value scratchpad for active task fields and control flags.
  3. **Long-Term Memory (Memory Bank):** Distilled user preferences and facts retrieved across future conversations via ADK session and memory services.
- **Four-layer memory and Dream Mode (S4 Day 01):** Gemini Enterprise extends this into four memory layers—**session** (multi-day tasks), **semantic** (structured knowledge), **procedural** (reusable skills), and **episodic** (past runs)—paired with **Dream Mode**, which distills conversations and user edits (such as diffs on drafted emails) into durable formatting and style preferences.
- **Multi-tenant memory isolation (S3 Day 15):** Memory Bank scopes combined with Cloud IAM Conditions prevent distilled memories from leaking across customers, departments, and regulatory regions (GDPR).

## 2. Three-Lens Synthesis

### Academia Signal
Cognitive architectures for AI text model agents distinguish working memory (bounded attention window), episodic logs, semantic stores, and procedural routines. Long-context evaluations consistently show attention dilution ("lost in the middle") when raw transcripts accumulate without selective compilation or structured state extraction.

### Industrial Lab Signal
Google Cloud ADK and Gemini Enterprise operationalize this taxonomy in software: ADK separates `Session` transcripts from key-value `State` and cross-session `Memory Bank` (S4 Day 04), supports semantic plugins like `GoodmemPlugin` (S2 Day 05) and agentic search-grounded reading via Vector Search 2.0 (S2 Day 15), and adds automated offline distillation via Dream Mode (S4 Day 01) and scheduled preference learning (S4 Day 03).

### Industry Production Signal
In enterprise deployments, unsegmented memory creates two production failures: (1) stale or noisy conversation history corrupts active task decisions and inflates token latency, and (2) cross-user or cross-region memory retrieval violates tenant isolation and privacy rules (S3 Day 15, S4 Day 04 privacy audit).

## 3. Gap Diagnosis
Labs and demos highlight automatic personalization (Dream Mode, persistent memory across desktop/mobile/CLI), while production security warns that every persisted memory record is a potential **cross-tenant leak vector** or **stale-preference trap**. Without explicit scope keys, IAM conditions, and clear boundaries between ephemeral scratchpad state and durable distilled memory, personalization degrades into data leakage and unpredictable drift.

## 4. Evidence Boundaries
- Grounded in `raw-digests/s4-day04.md`, `raw-digests/s4-day01.md`, `raw-digests/s4-day03.md`, and the ingested Season 1–3 index summaries.
- Exact internal algorithms for Dream Mode distillation and ADK Context Compaction ratios are not published in the ingested markdown digests.
