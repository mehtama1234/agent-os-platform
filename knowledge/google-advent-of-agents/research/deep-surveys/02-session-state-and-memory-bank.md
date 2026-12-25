# Deep Survey 02: Session, State, and Memory Bank Architecture

- **Theme ID:** `02-session-state-and-memory-bank`
- **Fundamental Limit:** `information`
- **Primary Ingested Sources:**
  - `knowledge/google-advent-of-agents/raw-digests/s4-day04.md` (SHA-256: `bc586b05fc0572d69218dd2260c141fa05ccf3d95544f86567a8ce603eadd502`, `complete_source_read`)
  - `knowledge/google-advent-of-agents/raw-digests/s4-day01.md` (SHA-256: `48ffea7a00a2a590a38a8cb7cda67e12d324040698fc83ce0ae07291b2d77727`, `complete_source_read`)
  - `knowledge/google-advent-of-agents/raw-digests/s4-day03.md` (SHA-256: `48dd1221af7bbc8d4f83f8d8e28e21a416f24771e2827f524f621c99a3c6ce03`, `complete_source_read`)
  - `knowledge/google-advent-of-agents/seasons/season-1-index.md` (SHA-256: `1b3a8d1c6f9cbb1673461faf8c07089cc2e3ec9779758b82887e7078cc9859aa`, `complete_source_read`) — S1 Days 08–10
  - `knowledge/google-advent-of-agents/seasons/season-2-index.md` (SHA-256: `3ac762d2d324c5f40e185220bbfb20da3556a3d5a7ec301e78b062f92ee10011`, `complete_source_read`) — S2 Days 05 & 15
  - `knowledge/google-advent-of-agents/seasons/season-3-index.md` (SHA-256: `5269ca6b29c64bc6be9ea95b82fcfe69628bef9e67b45c8f53f5f048674de437`, `complete_source_read`) — S3 Day 15

## 1. Problem Statement: Why Big Context Is Not Better Memory
A naive agent stores every message, tool result, and user rule in one growing text buffer. Season 1 Day 10 (*Big Context ≠ Better Memory*) identifies the two immediate enemies of long-running sessions: **latency** and **"lost in the middle" syndrome**. As transcripts lengthen, active control flags get buried in stale logs, prompt costs climb, and cross-session preferences either vanish on reset or leak across users when stored in a shared database.

## 2. The ADK Three-Way Split & Four-Layer Enterprise Memory
Season 1 Day 08 introduces ADK's design thesis: **context is a compiled view**, not a raw append-only log. Season 4 Day 04 (`raw-digests/s4-day04.md`, chapters `01:40`–`02:46`) operationalizes this into three distinct scopes:

1. **Session (Conversation Transcript & Tool History):** Records the chronological sequence of turns and tool calls. Persisting the session lets an agent resume interrupted work across surfaces (desktop, mobile Slack, CLI; S4 Day 01) and supports built-in time travel/undo for editing or regenerating turns without database migrations (S1 Day 09).
2. **Application State (Key-Value Scratchpad):** Holds structured, mutable fields for the *active* task (e.g., current build status, retry count, target branch, approval flags). Keeping active flags in key-value state prevents the model from having to re-parse thousands of lines of chat history to know what step it is on.
3. **Long-Term Memory / Memory Bank (Cross-Session Distilled Preferences):** Stores compact, distilled facts and user preferences retrieved into *future* conversations via ADK memory services (or semantic plugins such as `GoodmemPlugin` in S2 Day 05 and agentic search-grounded reading via Vector Search 2.0 in S2 Day 15).

Season 4 Day 01 (`raw-digests/s4-day01.md`, line 46 & chapter `10:28`) extends this into a **four-layer memory model**—**session** (multi-day tasks), **semantic** (structured knowledge), **procedural** (reusable skills), and **episodic** (past runs)—paired with **Dream Mode**, which reviews conversations and user diffs on drafted emails to distill durable style and formatting preferences automatically.

## 3. Multi-Tenant Isolation & Privacy Boundaries
Persisting memory introduces a direct security and compliance hazard. Season 3 Day 15 (*Agent Memory: Stop Leaks Across Users, Teams & Regions*) and Season 4 Day 04 (`06:54`, *Privacy: where tool output and memory actually go*) address this with two controls:
- **Scoped Memory Bank + Cloud IAM Conditions:** Partition memories by customer, department, and regulatory region (GDPR) so retrieval cannot cross tenant boundaries.
- **Data-Flow Auditing:** Track whether sensitive tool outputs enter hosted model prompts, persisted session logs, or distilled long-term memory, and redact PII before storage (S3 Day 11).

## 4. Mechanism & Fundamental Limit (`information`)
- **What changes:** Instead of stuffing raw transcripts, active variables, and permanent preferences into one flat prompt window, the harness splits them into Session (history), State (structured active fields), and Memory Bank (distilled cross-session facts), then compiles a compact view for each model call using Context Caching and Context Compaction (S1 Day 10).
- **Why it helps:** Active task fields stay directly readable without scanning old turns, repeated static prefixes are cached, and only relevant distilled preferences enter new sessions.
- **Why it bottoms out at `information`:** A model's attention budget is finite; mixing high-signal current state with noisy historical turns lowers the signal-to-noise ratio of the information available at decision time.

## 5. Failure Modes & Boundaries
- **Over-aggressive compaction:** Summarizing away exact error codes, line numbers, or user constraints loses information needed to fix a bug.
- **Stale distilled preferences:** Dream Mode or long-term memory can lock in an outdated formatting rule or project assumption after the user's requirements change.
- **Unscoped memory retrieval:** Missing tenant or region IAM conditions turn Memory Bank into a cross-customer data leak (S3 Day 15).

## 6. Evidence Boundaries
- Grounded in `raw-digests/s4-day04.md` (lines 44, 54–55, 69), `raw-digests/s4-day01.md` (lines 46, 56, 67), `raw-digests/s4-day03.md` (line 46), and Season 1–3 index summaries.
- Exact internal compaction thresholds and Dream Mode distillation prompts are not published in the ingested digests.
