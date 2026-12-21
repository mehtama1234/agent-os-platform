# Why do long agent loops get slow and forget rules when summarized?

> **Status:** Draft awaiting human meaning review · Claims not yet approved · **Everyday words:** notes, reuse, summary, rules, cost

## Layer 1 — Everyday Puzzle & Plain Answer
**Puzzle:** Why does a thirty-step helper suddenly get slow and costly, and why can summarizing old notes erase a clear safety rule?

Every new step rereads all earlier notes, so total reading work grows fast. Keeping the top of the notes unchanged lets the computer reuse past reading work and slash cost. When you shrink old middle notes into a summary, pin strict rules outside the summary so they never vanish.

**Answer-changing condition:** If an agent completes its job in two or three short turns, total reading cost stays tiny and history summarization adds unnecessary complexity.

## 5-Rung Why-Ladder (Fundamental Limit: **Rework & Waiting**)
1. **What changed:** Long-running agents keep the leading prompt prefix byte-identical so the model can reuse saved past reading work (stored attention memory), isolate noisy sub-tasks in helper sub-agents, and compact middle turns above a token threshold while pinning system rules verbatim.
2. **Why it helps:** Keeping the top of the prompt unchanged lets the hardware reuse precomputed reading tensors instead of recalculating them on every turn, while bounded compaction caps per-turn memory movement without erasing standing rules.
3. **Why that matters:** It breaks the **Rework & Waiting** wall of quadratic multi-turn rereading: our local verification shows stable prefix reuse cuts 30-turn billable tokens by 84.9% while pinning rules keeps rule survival at 100% across compactions.
4. **Simple picture:** A clinic shift handoff keeps the patient's red allergy wristband fixed on the chart while condensing yesterday's hourly logs onto one index card.
5. **What would disprove it:** If mutating line 1 of a multi-turn prompt caused zero latency or token-cost increase, or if lossy summarization never dropped standing user rules across long runs, prefix stability and rule pinning would be unnecessary.

## Layer 2 — Real-World Example, Break Point & Transfer Check
- **Real-world example:** Reading a thick technical manual by keeping a bookmark on finished chapters instead of photocopying every earlier page onto the desk before reading each new paragraph.
- **Where a Simple Mental Model Breaks Down:** A human reader still remembers critical warnings from earlier chapters even after closing them, whereas a stateless language model has zero memory outside its active prompt tokens.
- **Boundary / counterexample:** Over-aggressive compaction erases subtle intermediate error traces needed for debugging, and compaction itself triggers a one-time reset of saved reading memory on the compacted turn.
- **Transfer puzzle:** An engineering team prepends the live wall-clock timestamp to line 1 of its coding agent's system prompt on every turn and triggers full-history summarization every 8 turns. *What two failure modes will this design cause, and how should the prompt layout be fixed?*
  - *Strong answer:* Identifies that line-1 timestamps break saved reading-work reuse on every turn (spiking cost and wait time) and that full-history summarization risks dropping standing rules; moves changing state to the end of the prompt and pins rules verbatim outside the summary.
  - *Common misconception:* Assumes changing 10 timestamp tokens only costs 10 extra tokens of compute.

## Layer 3 — Plain Technical Map & Provenance
- **Core mechanisms:** **Saved Prefix Reading Reuse** (Keeping leading notes byte-identical so the computer reuses stored attention memory instead of rereading from scratch), **Pinned-Rule History Compaction** (Summarizing middle turns while keeping strict rules verbatim outside the summary)
- **Source:** `research/deep-surveys/context-economics-and-compaction.md` (SHA-256: `ed34d22fcf672c07…`)
- **What proof does not establish:** Over-aggressive compaction erases subtle intermediate error traces needed for debugging, and compaction itself incurs a one-time reset of saved reading memory on the compacted turn.
