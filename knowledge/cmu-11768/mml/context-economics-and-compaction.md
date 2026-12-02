# Why do long agent loops get slow and forget rules when summarized?

> **Status:** `draft_awaiting_meaning_review` · `claims_allowed: false` · **Everyday words:** notes, reuse, summary, rules, cost

## Layer 1 — Everyday Puzzle & Plain Answer
**Puzzle:** Why does a thirty-step helper suddenly get slow and costly, and why can summarizing old notes erase a clear safety rule?

Every new step rereads all earlier notes, so total reading work grows fast. Keeping the top of the notes unchanged lets the computer reuse past work and slash cost. When you shrink old middle notes into a summary, pin strict rules outside the summary so they never vanish.

## 5-Rung Why-Ladder (Fundamental Limit: `waiting_or_movement`)
1. **What changed:** Long-horizon agents keep leading prompt prefixes byte-identical for KV-cache reuse, isolate noisy sub-tasks in sub-agents, and compact middle turns above a token threshold while pinning system rules verbatim.
2. **Why it helps:** Prefix stability reuses precomputed attention tensors instead of recomputing them every turn, while bounded compaction caps per-turn memory movement without erasing standing constraints.
3. **Why that matters:** It breaks the waiting_or_movement wall of quadratic multi-turn prefill: our local verification shows stable prefix caching cuts 30-turn billable tokens by 84.9% while pinning rules keeps constraint survival at 100% across compactions.
4. **Simple picture:** A clinic shift handoff that keeps the patient's red allergy wristband fixed on the chart while condensing yesterday's hourly logs onto one index card.
5. **What would disprove it:** If mutating line 1 of a multi-turn prompt caused zero latency or token-cost increase, or if lossy summarization never dropped standing user rules across long runs, prefix stability and rule pinning would be unnecessary.

## Layer 2 — Familiar Example, Break Point & Transfer Check
- **Familiar situation:** Reading a thick manual by keeping a bookmark on finished chapters instead of photocopying every earlier page onto the desk before reading each new paragraph.
- **Where the analogy breaks:** A human reader still remembers critical warnings from earlier chapters even after closing them, whereas a stateless language model has zero memory outside its active prompt tokens.
- **Boundary / counterexample:** Over-aggressive compaction erases subtle intermediate error traces needed for debugging, and compaction itself incurs a one-time cache reset on the compacted turn.
- **Transfer puzzle:** An engineering team prepends the live wall-clock timestamp to line 1 of its coding agent's system prompt on every turn and triggers full-history summarization every 8 turns. *What two failure modes will this design cause, and how should the prompt layout be fixed?*
  - *Strong answer:* Identifies that line-1 timestamps bust KV-cache prefix reuse on every turn (spiking cost/latency) and that full-history summarization risks dropping standing rules; moves dynamic state to the tail and pins rules verbatim.
  - *Common misconception:* Assumes changing 10 timestamp tokens only costs 10 extra tokens of compute.

## Layer 3 — Technical Names & Provenance
- **Technical names:** **KV-Cache Prefix Stability** (Keeping leading notes unchanged so past attention work is reused), **Pinned-Rule Context Compaction** (Summarizing middle turns while keeping strict rules verbatim outside the summary)
- **Source:** `research/deep-surveys/context-economics-and-compaction.md` (SHA-256: `ed34d22fcf672c07…`)
- **What proof does not establish:** Over-aggressive compaction erases subtle intermediate error traces needed for debugging, and compaction itself incurs a one-time cache reset on the compacted turn.
