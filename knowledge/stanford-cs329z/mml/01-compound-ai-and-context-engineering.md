# Why does giving an AI assistant every past note make it miss the right answer?

> **Status:** `draft_awaiting_meaning_review` · `claims_allowed: false` · **Everyday words:** desk, clutter, check, steps, limit

## Layer 1 — Everyday Puzzle & Plain Answer
**Puzzle:** Why does stuffing every past note and log into a helper's workspace make it miss key facts instead of getting smarter?

A small desk can only hold so many open pages before clutter hides the one fact you need. When a helper reads too many old notes at once, it loses track of details in the middle and burns time rereading changed pages. Checking outside facts between steps and clearing old clutter keeps the right clues in view. The answer changes if the task only needs a tiny handful of short, stable notes that fit cleanly within the desk limit.

## 5-Rung Why-Ladder (Fundamental Limit: **Missing Facts**)
1. **What changed:** Compound AI systems pair a language model with fixed software steps, external action checks (ReAct), and active context curation. Instead of dumping raw history into one growing prompt, they use append-only event logs, memory offloading, compaction, observation masking, and progressive skill loading.
2. **Why it helps:** Keeping permanent event storage separate from the active prompt strips out irrelevant middle text that dilutes attention. Checking real tool outputs between steps anchors claims before small errors compound. Keeping the leading prompt prefix unchanged also lets the hardware reuse saved prefix math during decoding.
3. **Why that matters:** Even when a model advertises a large token window, attention spreads thin across distractors and saturates after 10 to 20 documents. Editing early prompt text also forces the hardware to recompute the whole prefix from scratch. Together, these limits put a hard ceiling on usable signal inside working context.
4. **Simple picture:** A mechanic repairing an engine keeps only the current wiring diagram and active wrench on the bench. Old inspection sheets stay filed in a binder instead of piling ten years of manuals on the hood.
5. **What would disprove it:** Feed a model 100 noisy historical tool logs with one buried requirement in the middle of the prompt. Compare its accuracy and decode latency against a pruned prompt keeping only the stable goal and active evidence. If full raw history matches or beats curated context in both accuracy and latency across long runs, this explanation is false.

## Layer 2 — Real-World Example, Break Point & Transfer Check
- **Real-world example:** A support agent debugging a live outage keeps only the current error trace and active runbook open on screen. Finished diagnostic logs go into an archive file so old alerts do not hide the active failure.
- **Where a Simple Mental Model Breaks Down:** Filing paper notes removes them from view, while an agent's append-only log keeps every raw event on disk for later lookup. Also, editing the first line of a paper checklist does not force a human reader to re-read every page from scratch. In a language model, changing the first line of the prompt invalidates all saved prefix math and forces full recomputation.
- **Boundary / counterexample:** Aggressive observation masking or compaction fails when a rare detail from an early tool output is needed dozens of turns later. For example, a specific line number or error code cannot be recovered without re-reading the saved event log.
- **Transfer puzzle:** A hospital triage team builds an AI assistant that reads a patient's entire 10-year raw billing and lab dump on every chat turn. The system also prepends a fresh live timestamp at line 1 of the prompt each time. *Predict two failures this design will trigger, and name the two guards needed to fix it.*
  - *Strong answer:* Predicts attention dilution (missing a critical allergy buried in old billing clutter) and broken prefix reuse from the changing line-1 timestamp, which drives up latency and cost. Prescribes an append-only record with a pruned active summary or masking, plus moving changing timestamps out of the static prefix.
  - *Common misconception:* Assumes buying a model with a larger advertised context window will let the assistant read all 10 years of raw records at full accuracy and speed.

## Layer 3 — Technical Names & Provenance
- **Technical names:** **Compound AI System** (pairing a language model with fixed software steps, tools, and checks). **ReAct (Reason + Act)** (alternating short thinking notes with outside fact checks between steps). **Context Engineering** (keeping the active workspace focused on useful clues while keeping starting instructions stable). **Saved Prefix Math Reuse** (keeping earlier prompt pages unchanged so the computer does not recompute them from scratch). **Observation Masking** (hiding bulky old tool printouts instead of paying to summarize them).
- **Source:** `knowledge/stanford-cs329z/research/deep-surveys/01-compound-ai-and-context-engineering.md` (SHA-256: `6bade407db676a33…`)
- **What proof does not establish:** The inspected CS329Z slide digests and arXiv abstracts do not establish a single universal token cutoff across all model families. They also do not report private production dollar savings from saved prefix math reuse.
