# stanford-cs329z — Why does giving an AI assistant every past note make it miss the right answer?

# Deep Survey 01: Compound AI Systems and Context Engineering

- **Course Anchor:** Stanford CS329Z (Fall 2026) — Lecture 1 (`knowledge/stanford-cs329z/slides-digests/lecture01.md`, Digest SHA-256 `0600c1c9f64a663b8a2f4604bd6abd6d2fe5cbc0b71ba8dbbf6abb1068c6851b`), Lecture 2 (`lecture02.md`, Digest SHA-256 `aa03149f6d859ae4455556fe6c4815e684228fae0a7f13461e461c0b8ca91226`), Lecture 4 (`lecture04.md`, Slides 4–13, Digest SHA-256 `df0ae74c91fcc86d30ea207f09a5f3bdf23629eff0982d6436dd5616d824c62b`), Lecture 6 (`lecture06.md`, Slides 9–25, 55–75, Digest SHA-256 `1b3c270673075443ff20dd12735be8f7976cd0dc76d66517da57a3cffbaa74d4`).
- **Pinned arXiv Papers:**
  - `2210.03629` — Yao et al., *ReAct: Synergizing Reasoning and Acting in Language Models* (Abstract SHA-256 `d54d4d76519ed21b2bfeedd94901a9bb559802e0c0bde7e09fb1e0a8bcdb3679`)
  - `1706.03762` — Vaswani et al., *Attention Is All You Need* (Abstract SHA-256 `062c384a940b00416e76c513973d595aeb1fbc6e0e09a433c18fddc5bdf529eb`)
  - `2006.16236` — Katharopoulos et al., *Transformers are RNNs: Fast Autoregressive Transformers with Linear Attention* (Abstract SHA-256 `d3138d1a8695ab6225227336211ea6f997c0531628f460d08cc60e7d5e41cdcf`)
  - `2407.16741` — Wang et al., *OpenHands: An Open Platform for AI Software Developers as Generalist Agents* (Abstract SHA-256 `cb94bd5d52d4abf7ff8511a64ac49d4699c795baa0446cd47e2b79616cc10408`)
  - `2310.08560` — Packer et al., *MemGPT: Towards LLMs as Operating Systems* (Abstract SHA-256 `7e9ea28f6bffe59d3373a8da20d6a3d065feda8656f59f0f55daeb09ad23bc2e`)
- **Fundamental Limit:** `information`
- **Inspection Scope:** `selected_sections_read`

---

## 1. From Monolithic Models to Compound AI Systems

CS329Z opens by framing modern agent engineering as the intersection of **modeling** (pretraining, post-training, prompting, evaluation) and **systems engineering** (tools, APIs, environments, infrastructure) (`lecture01.md` Slide 5). Rather than treating a single forward pass of a Large Language Model (LLM) as the entire application, frontier systems are **compound AI systems** (Zaharia et al., BAIR 2024; `lecture01.md` Slide 56): an LLM coupled with deterministic software components such as retrievers, code interpreters, verifiers, and state stores.

### 1.1 The Agency Spectrum: Workflows vs. Agents
A central design boundary in CS329Z (`lecture01.md` Slide 56; `lecture06.md` Slides 9–12) is **who owns control flow**:
- **Workflows:** Program code fixes the sequence of steps, branches, and loops (e.g., Agentless, AlphaCode 2 generating up to 1 million candidate programs then filtering and scoring them). Workflows are reproducible, predictable, and best for tasks with repeatable structure.
- **Agents:** The LLM dynamically chooses the next step based on environment observations (e.g., SWE-agent, coding agents, customer-support investigators). Agents handle open-ended exploration but introduce compounding errors and non-determinism.

Lecture 6 (`lecture06.md` Slides 14–25) maps Anthropic's five canonical workflow patterns—**Prompt Chaining**, **Routing**, **Parallelization** (sectioning and voting), **Orchestrator-Workers**, and **Evaluator-Optimizer**—and shows how real systems like STORM (`arxiv:2402.14207`) compose these primitives rather than defaulting to unconstrained agent loops.

### 1.2 Interleaving Reasoning and Acting (ReAct)
When an LLM reasons purely in its own text (Chain-of-Thought), early factual errors propagate unchecked (`lecture01.md` Slides 35–37). **ReAct** (`2210.03629`) interleaves internal reasoning traces (`Think[...]`) with external environment actions (`Act:`) and observations (`Obs:`).
- On HotpotQA and FEVER, querying a Wikipedia API mid-trajectory grounds intermediate claims and cuts hallucination.
- On interactive benchmarks (ALFWorld and WebShop), ReAct beats imitation and reinforcement learning baselines by **+34%** and **+10%** absolute success rate with only 1–2 in-context examples.

---

## 2. Why Long Contexts Still Fail: Attention, Saturation, and Inference Physics

A common engineering misconception is that larger advertised context windows eliminate the need for context curation. CS329Z grounds why raw context expansion runs into hard computational and informational limits:

1. **Quadratic Attention Complexity (`1706.03762`, `2006.16236`):** Standard Transformer self-attention scales as O(N^2) in sequence length N. While kernelized linear attention (`2006.16236`) reduces complexity to O(N) and exposes the Transformer-to-RNN equivalence (up to 4000x faster on very long autoregressive sequences), mainstream frontier models still rely on attention over growing key-value (KV) caches.
2. **Prefill vs. Decode Roofline (`lecture02.md` Slides 120–137):** During inference, **prefill** processes prompt tokens in parallel (compute-bound), whereas **decode** generates one token at a time while repeatedly streaming model weights and the entire KV cache from GPU memory (memory-bandwidth-bound). Mutating earlier parts of a prompt invalidates the cached prefix, forcing expensive recomputation.
3. **Attention Dilution & Saturation (`lecture04.md` Slides 6–7, `lecture06.md` Slides 58–59):** Empirical evaluations (Liu et al., 2023) show LLMs cannot attend uniformly across long contexts ("lost in the middle"). On multi-document QA, GPT-3.5-Turbo reaches ~88.5% with a single oracle document versus ~56% closed-book, yet end-to-end RAG performance saturates after **10–20 documents** even as retriever recall continues rising toward 90%.

---

## 3. Context Engineering: Two Invariants and Five Composable Patterns

Lecture 6 (`lecture06.md` Slides 57–75) distills context engineering into two governing invariants:
1. **Focus the Context:** Keep only what is needed for the immediate step; excess history becomes *context bloat* that distracts attention.
2. **Preserve Continuity:** Maintain task goals, constraints, and progress while keeping the prompt prefix stable to preserve GPU KV-cache reuse.

Five composable patterns enforce these invariants in production agents:
- **Persistent Event Log (`OpenHands`, `2407.16741`; `lecture06.md` Slides 62–63):** Record every step immutably as an append-only event on disk, and reconstruct a clean, tailored LLM input window from that log before each call.
- **Memory Offloading (`MemGPT`, `2310.08560`; `lecture06.md` Slide 64):** Externalize durable facts or files to storage so working context can be pruned without permanent loss.
- **Compaction (`lecture06.md` Slide 65):** Summarize older reasoning-action-observation turns into fewer tokens (often agentically).
- **Observation Masking (`arxiv:2508.21433`; `lecture06.md` Slides 66–68):** Truncate or hide bulky historical tool outputs (such as long terminal logs in coding agents) instead of paying an LLM call to summarize them.
- **Context Isolation & Progressive Disclosure (`lecture06.md` Slides 69–70):** Delegate bounded sub-tasks to isolated subagents or load specialized instructions on demand via skill files rather than stuffing every tool and rule into the initial system prompt.

---

## 4. Production Reliability & Evidence Boundaries

CS329Z emphasizes that single-run task success is not production reliability (`lecture01.md` Slides 61–64):
- **Compounding Horizon Error:** Small per-step failure probabilities multiply across long trajectories.
- **Capability–Reliability Gap:** HAL Reliability Dashboard highlights variance across runs and sensitivity to minor perturbations, while HarnessAudit Bench demonstrates that task completion does not imply safety compliance.
- **Human Skill Erosion:** Shen & Tamkin (Anthropic, 2026; `lecture01.md` Slide 15) report in an RCT of 52 engineers that AI assistance caused a **17% decrease** in follow-up quiz mastery, most pronounced in debugging.

### What the Inspected Evidence Does Not Establish
- The inspected slide digests and arXiv abstracts do not provide a universal optimal context-token threshold across all model families, nor do they measure exact KV-cache hit-rate cost savings on proprietary inference stacks.
- Context pruning strategies (compaction vs. observation masking) carry task-dependent tradeoffs: aggressive truncation can discard a rare error detail needed dozens of turns later.

---

# Why does giving an AI assistant every past note make it miss the right answer?

> **Status:** `draft_awaiting_meaning_review` · `claims_allowed: false` · **Everyday words:** desk, clutter, check, steps, limit

## Layer 1 — Everyday Puzzle & Plain Answer
**Puzzle:** Why does stuffing every past note and log into a helper's workspace make it miss key facts instead of getting smarter?

A small desk can only hold so many open pages before clutter hides the one fact you need. When a helper reads too many old notes at once, it loses track of details in the middle and burns time rereading changed pages. Checking outside facts between steps and clearing old clutter keeps the right clues in view. The answer changes if the task only needs a tiny handful of short, stable notes that fit cleanly within the desk limit.

## 5-Rung Why-Ladder (Fundamental Limit: `information`)
1. **What changed:** Compound AI systems pair a language model with fixed software workflows, external action checks (ReAct), and active context curation—append-only event logs, memory offloading, compaction, observation masking, and progressive skill loading—rather than dumping raw history into one growing prompt.
2. **Why it helps:** Separating immutable event storage from the active prompt removes irrelevant middle tokens that dilute attention, anchors intermediate claims against real tool outputs before errors compound, and keeps the leading prompt prefix unchanged so cached key-value states can be reused during memory-bandwidth-bound decoding.
3. **Why that matters:** Even when a model advertises a large token window, attention weight spreads thin across distractors (saturation after 10 to 20 documents) and mutating early prompt text forces full prefix recomputation, placing a hard ceiling on usable signal inside working context.
4. **Simple picture:** A mechanic repairing an engine keeps only the current wiring diagram and active wrench on the bench while filing old inspection sheets in a binder, instead of piling ten years of repair manuals on top of the hood.
5. **What would disprove it:** Feed a model 100 noisy historical tool logs alongside one buried requirement in the middle of the prompt and compare its accuracy and decode latency against a pruned prompt keeping only the stable goal and active evidence; if full raw history matches or beats curated context in both accuracy and latency across long horizons, the explanation is false.

## Layer 2 — Familiar Example, Break Point & Transfer Check
- **Familiar situation:** Cooking a multi-course dinner using one small counter: if you leave every dirty bowl, empty wrapper, and old recipe page on the counter, you misread measurements and knock over ingredients; clearing finished scraps into the sink while keeping the active recipe pinned on a stand prevents mistakes.
- **Where the analogy breaks:** Clearing a kitchen counter permanently removes physical scraps from sight, whereas an agent's persistent event log keeps every raw event on disk for auditing or later retrieval, and changing the first line of a recipe on a stand does not force a human cook to re-read every word from scratch the way a prefix edit invalidates a GPU KV cache.
- **Boundary / counterexample:** Aggressive observation masking or compaction fails when a rare detail from an early tool output (such as a specific line number or error code) is needed dozens of turns later and cannot be recovered without re-reading the event log.
- **Transfer puzzle:** A hospital triage software team builds an AI assistant that reads a patient's entire 10-year raw billing and lab dump on every chat turn, prepending a fresh live timestamp at line 1 of the prompt each time. *Predict two failures this design will trigger, and name the two guards needed to fix it.*
  - *Strong answer:* Predicts both attention dilution (missing a critical allergy buried in old billing clutter) and broken prefix caching from the changing line-1 timestamp (driving up latency/cost); prescribes an append-only record with pruned active summary/masking plus moving volatile timestamps out of the static prefix.
  - *Common misconception:* Assumes buying a model with a larger advertised context window will automatically let the assistant read all 10 years of raw records at full accuracy and speed.

## Layer 3 — Technical Names & Provenance
- **Technical names:** **Compound AI System** (pairing a language model with fixed software steps, tools, and verifiers), **ReAct (Reason + Act)** (alternating short thinking notes with outside fact checks between steps), **Context Engineering** (keeping the active desk focused on useful clues while keeping the starting instructions stable), **KV Cache Prefix Stability** (not rewriting earlier pages so the computer does not have to reread them from scratch), **Observation Masking** (hiding bulky old tool printouts instead of paying to summarize them)
- **Source:** `knowledge/stanford-cs329z/research/deep-surveys/01-compound-ai-and-context-engineering.md` (SHA-256: `6bade407db676a33…`)
- **What proof does not establish:** The inspected CS329Z slide digests and arXiv abstracts do not establish a single universal token cutoff across all model families, nor do they report proprietary production KV-cache dollar savings.
