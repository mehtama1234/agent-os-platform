# ADR-266: Single-Writer / Multi-Reader Topology Guard, Dual-Ledger Orchestration & 95-Trend Constellation Atlas

- **Status:** Accepted (Implemented on `feat/adr-266-single-writer-dual-ledger`)
- **Date:** 2026-12-11
- **Extends:** ADR-264 (Signal-Desk Constellation OS), ADR-265 (MFL Anti-Rerun Pivot Guard & Stage-Gate Contract)

## Context
Primary 2025–2026 production and research evidence on multi-agent systems (`frontier-signal-atlas` trend `multi-agent-single-writer-dual-ledger-and-in-model-swarms`, pinned to `sources/multi-agent-convergence-2026.md`, `sha256:9bc19ffede75fc1975dc4029d37637427c94dca475f0350e675982d4b989b8a4`) shows a sharp architectural convergence driven by the **`information`** fundamental limit across partial context windows:
1. **Parallel-Writer Collapse vs. Read/Write Separation (Cognition, Jun 2025 & Apr 2026; LangChain, Jun 2025):** Uncoordinated parallel writers editing coupled state make conflicting implicit decisions across isolated context windows. Reliable production deployments pair a **single-threaded writer** with **parallel read-only intelligence scouts** and **zero-shared-context review agents**.
2. **Read-Only Fan-Out Cost & In-Model Swarm Trade-Offs (Anthropic, Jun 2025; xAI, 2026):** External orchestrator-worker research systems pay a `~15×` token multiplier over single-agent chat, while xAI's in-model 4-agent debate (`grok-4.20-multi-agent-0309`) trades `~4×` lower throughput (`9 RPS / 2.5M TPM` vs. `37 RPS / 10M TPM`) and external step-level auditability for opaque single-call synthesis.
3. **Dual-Ledger Control & Typed Stateful Handoffs (Microsoft Research *Magentic-One* `arXiv:2411.04468`; OpenAI *Routines and Handoffs*):** Long-horizon orchestration avoids silent looping by separating an outer-loop **Task Ledger** (`given_facts`, `facts_to_lookup`, `facts_to_derive`, `educated_guesses`, `plan`) from an inner-loop **Progress Ledger** with a stall counter that triggers outer-loop replanning, and by passing scoped instructions, scoped tools, and typed state across agent handoffs.

## Decision
1. **Dual-Ledger Orchestration (`TaskLedger`, `ProgressLedger`):**
   - Separate outer-loop epistemic & plan state (`TaskLedger`: `given_facts`, `facts_to_lookup`, `facts_to_derive`, `educated_guesses`, `plan`) from inner-loop step evaluation and stall tracking (`ProgressLedger` with bounded stall counter triggering outer-loop fact/plan revision instead of blind retries).
2. **Single-Writer / Multi-Reader Context Topology Guard (`SingleWriterTopologyGuard`):**
   - Enforce serialized write ownership (at most one active writer per coupled artifact scope), allow concurrent read-only intelligence fan-out, and enforce zero-shared-context isolation for independent review/verification passes so reviewers do not inherit writer reasoning bias.
3. **Typed Stateful Handoffs (`HandoffRoutine`):**
   - Represent agent transitions as explicit typed routines pairing scoped instructions, least-privilege scoped tool allowlists, and explicit serialized state payloads rather than leaking raw conversational history across boundaries.
4. **Durable Law #10 (`docs/vision/durable-laws-vs-hacks.md`, `apps/web/src/KnowledgeLibrary.tsx`):**
   - Codify **Durable Law #10: Single-Writer / Multi-Reader Context Topology (Intelligence Fan-Out, Serialized Writes)** grounded in Cognition, Anthropic, Microsoft Research (*Magentic-One*), OpenAI (*Routines and Handoffs*), and xAI (*Grok 4.20 Multi-Agent*).
5. **95-Trend Constellation Atlas Refresh (`apps/web/src/generated/constellation-index.json`, `tests/unit/test_constellation_index.py`, `apps/web/e2e/constellation_studio.spec.ts`):**
   - Re-index `frontier-signal-atlas` to 95 SHA-256-pinned Frontier trends (`sha256:3968d8f35463`), surfacing `multi-agent-single-writer-dual-ledger-and-in-model-swarms` in the Signal Desk `/library` Constellation & 3-Lens Atlas tab (`95`).

## Consequences & Honesty Boundaries
- **Zero new API routes:** Hosted 101-op / 69-held / 32-non-held matrix and `503` route holds remain unchanged.
- **Honesty preserved:** `constellation-index.json` remains pinned to `evidence_class: "repository_local_only"` and `external_m5_acceptance: "not_established"`, and the 95th Frontier Signal Atlas trend remains `review_status: "draft_awaiting_meaning_review"` / `claims_allowed: false` pending human Meaning Review.
