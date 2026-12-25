# Deep Survey: Quadratic Context Growth, Saved Prefix-Math Stability & Compaction (CMU 11-768 L1, L3, A1 Part 2)

## Verified Local Sources
- `raw-material/slides/text/lecture-03-long-context.txt` (54 pages — Quadratic input growth from linear history, cached prefix-math pricing, context compaction, sub-agent context isolation)
- `raw-material/slides/text/lecture-01-agents.txt` (OpenClaw unapproved inbox-deletion failure after context compaction dropped a standing user rule)
- `raw-material/assignments/assignment-1/ASSIGNMENT.md` (Part 2.1 — `compact_context` triggered at 6,000 tokens on SWE-bench `django__django-15368`, keeping system/task and latest tool step verbatim)
- `analysis/why-ladder/kv_cache_prefix_and_context_compaction.json`
- `experiments/results/summary.json` (`kv_prefix_and_compaction`)

## Core Technical Findings (Grounded in Local Files)
1. **Quadratic Prefill Economics (L3):** Appending linear per-turn tool outputs across `T` turns forces the model to re-read `O(T^2)` total input word pieces unless earlier attention states for the unchanged opening text are saved and reused.
2. **Saved Prefix-Math Stability (L3):** Provider prompt caching discounts repeated leading prefixes sharply (~90% read discount in standard pricing) because the server reuses stored attention calculations from earlier turns. Editing even a single word piece near the top of the prompt (such as live timestamps or dynamic system-prompt edits) invalidates the entire saved prefix and forces full recomputation.
3. **Compaction & Constraint Survival (L1, A1 Part 2):** Summarizing old middle turns once context crosses a threshold (6,000 tokens in A1) bounds prompt length, yet lossy summarization risks dropping standing user instructions (the OpenClaw inbox-deletion incident). Pinned system rules, task specs, and the latest tool step must remain verbatim outside the summarized prefix.
4. **Sub-Agent Context Isolation (L1, L3):** Delegating noisy exploration sub-tasks to a sub-agent lets the sub-agent hold bulky intermediate traces and return only a compact summary to the parent context.

## Evidence Boundaries
- Exact dollar savings depend on provider prefix-cache expiration times (TTL) and discount schedules; aggressive compaction too early can drop subtle debugging clues needed later in the run.
<!-- DEEP-ENRICHMENT -->
## Code-Level Walkthrough (`raw-material/assignments/code/assignment-1/src/assignment/agent/base.py`)
- **`rough_message_tokens(messages)` & `estimate_active_prompt_tokens(self)`:** Calibrates local prompt-size estimates against the provider's latest reported token `usage` without requiring a provider-specific tokenizer.
- **`maybe_compact_context(self)` → `compact_context(self)`:** Triggered right before the next action request once estimated tokens exceed `compact_threshold_tokens` (6,000 tokens in A1 Part 2 on `django__django-15368`). Preserves the system prompt, task specification, and `compaction_keep_recent_steps` verbatim while summarizing the older prefix within `compaction_max_tokens`.

## Primary arXiv Literature (Pinned from `raw-material/readings/arxiv-papers-digest.json`)
- **`[2310.08560]` (2023-10-12) MemGPT** — *MemGPT: Towards AI Text Models as Operating Systems* (Charles Packer, Sarah Wooders, Kevin Lin): Large language models handle broad text tasks, but are constrained by limited context windows, hindering their utility in extended conversations and document analysis.
- **`[2503.09572]` (2025-03-12) Plan-and-Act** — *Plan-and-Act: Improving Planning of Agents for Long-Horizon Tasks* (Lutfi Eren Erdogan, Nicholas Lee, Sehoon Kim): Language models handle simple single-step tasks well, but applying them to complex, multi-step, long-horizon tasks remains difficult without separating high-level planning from execution.
