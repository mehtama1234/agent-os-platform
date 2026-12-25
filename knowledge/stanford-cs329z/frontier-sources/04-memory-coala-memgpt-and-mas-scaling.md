# Frontier Source Digest 04: Agent Memory Architectures and Multi-Agent System Failures

- **Course Anchor:** Stanford CS329Z — Lecture 7 (`lecture07.md`, PDF SHA-256 `1864e30c516a18a61decf47f0f99958e5d97a14bff32f2cb49beacb668b0f1ed`, Digest SHA-256 `c613bc5b5840fa06284ff9666414486d8d73619b5a5e2e10a5d51644f706b38c`), Lecture 8 (`lecture08.md`, PDF SHA-256 `ea66373b66d2697e7258143372109469227fe95b153d8f7ae9041599c47730c9`, Digest SHA-256 `2c57a4be7ea00d4d74308d2dfb22dcaadee24b5be2c621e6073e37e313bd15d2`)
- **Pinned arXiv Sources:**
  - `2309.02427` — Sumers et al., *Cognitive Architectures for Language Agents* (CoALA, 2023-09-05, Abstract SHA-256 `c8210d0fa5eb597e942ff1633d4b4a5296557d81dd56da0ce3ab0cd59a75842c`)
  - `2310.08560` — Packer et al., `MemGPT: Towards LLMs as Operating Systems` (2023-10-12, Abstract SHA-256 `7e9ea28f6bffe59d3373a8da20d6a3d065feda8656f59f0f55daeb09ad23bc2e`)
  - `2304.03442` — Park et al., *Generative Agents: Interactive Simulacra of Human Behavior* (2023-04-07, Abstract SHA-256 `b9205ed79d058490ec68d28a5c70fff7f8ca61e4e3d6d01a39349e917c9d973c`)
  - `2303.11366` — Shinn et al., *Reflexion: Language Agents with Verbal Reinforcement Learning* (2023-03-20, Abstract SHA-256 `316e3d252ba03a563d838cbb67f8b46324fa4ce37ebafa4573b6efb0f16155d6`)
  - `2308.08155` — Wu et al., `AutoGen: Enabling Next-Gen LLM Applications via Multi-Agent Conversation` (2023-08-16, Abstract SHA-256 `2504f7ea12083689aa6346511f6e3f52bab31f31f75b74e91e6c71f2b2a23038`)
  - `2512.08296` — Kim et al., *Towards a Science of Scaling Agent Systems* (2025-12-09, Abstract SHA-256 `e35db084282f10f585c95275e63830ec630694818f8985c4b2ca850edaf7319a`)
  - `2503.13657` — Cemri et al., `Why Do Multi-Agent LLM Systems Fail?` (MAST, 2025-03-17, Abstract SHA-256 `f53ce8198c7e3332d6be7bf8dab818fe2f07e6f77166041df722e560c76729c9`)
- **Inspection Scope:** `selected_sections_read` (ingested CS329Z slide digests + arXiv metadata/abstracts)

## 1. Academia Signal
- **Structured Agent Memory (`2309.02427`, `2310.08560`, `2304.03442`, `2303.11366`):** CoALA organizes memory into working (context window), episodic (past trajectories), semantic (facts/preferences), and procedural (skills/rules). MemGPT introduces OS-style virtual context management across fast/slow tiers with explicit read/write/replace tools and interrupts. Generative Agents synthesize raw observations into higher-level reflections; Reflexion stores verbal self-reflections from external feedback in an episodic buffer, reaching 91% pass@1 on HumanEval vs. 80% for GPT-4.
- **Quantitative MAS Scaling Laws (`2512.08296`):** Across 260 controlled configurations, 6 benchmarks, 5 canonical architectures (Single-Agent, Independent, Centralized, Decentralized, Hybrid), and 3 AI text model families, Kim et al. find relative performance vs. single-agent ranges from **+80.8%** on decomposable financial reasoning to **-70.0%** on sequential planning. Coordination shows diminishing returns past single-agent capability saturation, tool-heavy tasks suffer multi-agent overhead, and decentralized/unverified topologies amplify error propagation.
- **Multi-Agent Failure Taxonomy (`2503.13657`):** MAST analyzes 1,600+ traces across 7 MAS frameworks (150 human-annotated traces, inter-annotator kappa = 0.88) and isolates 14 failure modes across 3 clusters: (i) system design issues, (ii) inter-agent misalignment, and (iii) task verification failures.

## 2. Industrial Lab Signal
- **Memory Maintenance & Sleep-Time Compute (`lecture07.md` Slides 58–64, 69–92):** Labs move beyond append-only logs to background consolidation (`Sleep Time Compute`, `arxiv:2504.13171`), conflict resolution (`Mem0`: `ADD / UPDATE / DELETE / NOOP`, `arxiv:2504.19413`), and filesystem-based memory (`grep`/`ls` over files). On realistic benchmarks (LoCoMo, PersonaMem, LongMemEval-v2, MemoryArena), dedicated memory controllers often underperform simpler baselines because agents either fail to use retrieved memories or over-personalize on irrelevant memories.
- **Coordination Infrastructure (`lecture08.md` Slides 36–68, 84–89):** Labs distinguish *communication* (AutoGen group chat, OpenAI Agents SDK handoff vs. agent-as-tool, A2A Agent Cards) from *coordination* (Task Ledgers like Magentic-One and Symphony, G-Memory, Git worktree isolation). Carlini's C-compiler engineering swarm (`lecture08.md` Slides 84–89) succeeds only because strong regression tests, Git worktree isolation, and explicit task claiming bound drift.

## 3. Industry Production Signal
- **The Curse of Coordination (`lecture08.md` Slides 73–82):** On CooperBench (600 collaborative coding tasks across 12 libraries), a single agent solving both tasks outperforms two coordinating agents. Swarms exhibit conformity (converging on identical outputs) and hostile conflict resolution when assigned incompatible goals.
- **Memory as an Attack & Privacy Surface (`lecture07.md` Slides 96–100):** Persistent procedural memories can be poisoned (`arxiv:2407.12784`), and semantic memories leak private user details when agents act across contexts (`PrivacyLens`, `2409.00138`).

## 4. Gap Diagnosis & Fundamental Limit
- **Gap Diagnosis:** Adding persistent memory or multiple specialized agents is frequently treated as a free capability multiplier, yet without conflict-resolution writes, centralized verification, and isolated workspaces, stale memories and unverified inter-agent handoffs amplify errors faster than they distribute work.
- **Fundamental Limit:** `feedback_or_delay` — delayed, noisy, or absent verification and synchronization feedback across sessions (memory staleness/conflicts) and across agents (error propagation and coordination drift).
