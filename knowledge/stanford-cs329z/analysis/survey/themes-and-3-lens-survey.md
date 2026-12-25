# Stanford CS329Z (Fall 2026): 8-Theme First-Principles & 3-Lens Survey

- **Course:** Stanford CS329Z — *Engineering AI Agents* (Diyi Yang, Michael Ryan, John Yang)
- **Primary Evidence Base:** 17 SHA-256 pinned lecture digests (`knowledge/stanford-cs329z/slides-digests/manifest.json`), 38 arXiv syllabus papers (`knowledge/stanford-cs329z/papers/manifest.json`), and 6 verified 3-lens frontier digests (`knowledge/stanford-cs329z/frontier-sources/index.json`).
- **Review Gate:** `draft_awaiting_meaning_review` · `claims_allowed: false` (evidence-pinned synthesis awaiting human meaning review).

---

## Summary Matrix Across All 8 CS329Z Themes

| # | Theme | Lectures | Key Pinned arXiv IDs | Fundamental Limit |
|---|-------|----------|----------------------|-------------------|
| 1 | Compound AI Systems & Context Engineering | L1, L2, L6 | `2210.03629`, `1706.03762`, `2006.16236` | `information` |
| 2 | Hybrid Search-Grounded Reading & MCP Tool Interfaces | L3, L4 | `2005.11401`, `2004.04906`, `2004.12832`, `2302.04761`, `2305.15334` | `information` |
| 3 | Frameworks, Scaffolds & the Harness Tax | L5, L6 | `2310.03714`, `2402.01030`, `2405.15793`, `2407.16741` | `waiting_or_movement` |
| 4 | Agent Memory Architectures & Multi-Agent Failures | L7, L8 | `2309.02427`, `2310.08560`, `2304.03442`, `2303.11366`, `2308.08155`, `2512.08296`, `2503.13657` | `feedback_or_delay` |
| 5 | Agent Optimization: Reflective Prompt Evolution vs. Verifiable Reward Training | L9 | `2507.19457`, `2406.11695`, `2402.03300`, `2310.03714` | `sample_support` |
| 6 | Agentic Training Data, Selection & Quality | L11, L12 | `2504.21798`, `2305.11206`, `2402.01030` | `sample_support` |
| 7 | Rigorous Agent Evaluation, Benchmarks & Model-as-Judge | L10, L13, L15 | `2310.06770`, `2601.11868`, `2407.01502`, `2507.02825`, `2306.05685`, `2404.12272`, `2512.17267`, `2402.14992` | `incentive_or_proxy_gap` |
| 8 | Agent Safety, Privacy, Coding & Proactive Agents | L17, L18, L19 | `2409.00138`, `2508.10880`, `2601.05918`, `2603.02983`, `2405.15793`, `2505.10831`, `2603.05923` | `boundary_constraint` |

---

## Theme 1: Compound AI Systems & Context Engineering
- **Course Anchor:** `lecture01.md` (Slides 29–63, Digest SHA-256 `0600c1c9f64a`), `lecture02.md` (Slides 120–137, Digest SHA-256 `aa03149f6d85`), `lecture06.md` (Slides 9–25, 55–75, Digest SHA-256 `1b3c27067307`). Pinned papers: ReAct (`2210.03629`), Attention Is All You Need (`1706.03762`), Linear Attention (`2006.16236`).
- **Academia Signal:** ReAct (`2210.03629`) proves that interleaving reasoning traces with external environment actions reduces chain-of-thought hallucination and beats RL/IL baselines by +34% (ALFWorld) and +10% (WebShop) with 1–2 examples. Self-attention scales quadratically O(N^2) (`1706.03762`), motivating linear attention (`2006.16236`) and empirical analyses of context degradation ("lost in the middle", Liu et al., 2023; search-grounded reading saturation after 10–20 passages in `lecture04.md` Slides 6–7).
- **Industrial Lab Signal:** Frontier labs build *compound AI systems* (Zaharia et al., BAIR 2024; `lecture01.md` Slide 56) pairing AI text models with deterministic verifiers and context managers. Context engineering enforces two invariants: *focus the context* (pruning bloat via compaction, observation masking, and progressive disclosure) and *preserve continuity* (keeping stable prompt prefixes to protect GPU saved prompt math reuse during memory-bandwidth-bound decode).
- **Industry Production Signal:** Production engineering separates deterministic *workflows* (prompt chaining, routing, parallelization, orchestrator-workers, evaluator-optimizer) from autonomous *agents* (`lecture06.md` Slides 9–20). Meanwhile, capability does not guarantee reliability: HAL Reliability Dashboard exposes run-to-run variance, and Shen & Tamkin (Anthropic, 2026; `lecture01.md` Slide 15) find a 17% follow-up mastery drop among AI-assisted engineers in debugging.
- **Gap Diagnosis:** Larger advertised context windows tempt engineers to append raw logs and documents indefinitely, but attention dilution, saved prompt math misses on mutated prefixes, and compounding step errors degrade accuracy and latency long before the nominal token limit is reached.
- **Fundamental Limit:** `information`

---

## Theme 2: Hybrid Search-Grounded Reading & MCP Tool Interfaces
- **Course Anchor:** `lecture03.md` (Slides 10–63, Digest SHA-256 `5aedf68902af`), `lecture04.md` (Slides 4–68, Digest SHA-256 `df0ae74c91fc`). Pinned papers: Retrieval-Augmented Generation (`2005.11401`), DPR (`2004.04906`), ColBERT (`2004.12832`), Toolformer (`2302.04761`), Gorilla (`2305.15334`).
- **Academia Signal:** Search-grounded reading (`2005.11401`) decouples parametric generation from non-parametric retrieval; DPR (`2004.04906`) beats exact-word scoring by 9%–19% top-20 accuracy on open-domain QA; ColBERT (`2004.12832`) retains token-level `MaxSim` interaction while running 2 orders of magnitude faster and using 4 orders of magnitude fewer FLOPs than cross-encoder BERT (458 ms vs. 10,700 ms per 1k passages). Toolformer (`2302.04761`) filters API calls by next-token loss reduction, and Gorilla (`2305.15334`) uses Retrieval-Aware Training across 1,645 APIs with AST matching to cut API hallucinations.
- **Industrial Lab Signal:** Labs pair exact-word scoring (exact IDs/error codes) with dense retrieval (paraphrases) via Reciprocal Rank Fusion (`k=60`), enrich chunks via Contextual Retrieval or Late Chunking, and move retrieval inside the agent loop (`Self-RAG`, `CRAG`, `Search-R1`). Tool integration evolved from REST docs to JSON Function Calling to Model Context Protocol (MCP) runtime discovery (`tools/list`, `tools/call`) with separated inbound/outbound auth (`lecture04.md` Slides 48–56).
- **Industry Production Signal:** Production search-grounded reading fails along three axes: retrieval-side (recall ceiling, stale index, permission leaks), reader-side (position bias, distraction, conflicting evidence, hallucinated citations), and loop-side (compounding errors, missing stopping rules, indirect prompt injection). Tool reliability is stress-tested by BFCL (AST + execution + irrelevance detection), ToolBench (16k+ APIs), and tau-bench (`pass^k` consistency across retries).
- **Gap Diagnosis:** MCP standardizes tool discovery and hybrid search lifts candidate recall, yet neither enforces access-control scoping, freshness guarantees, or multi-trial `pass^k` consistency when retrieved text conflicts or tool schemas are ambiguous.
- **Fundamental Limit:** `information`

---

## Theme 3: Frameworks, Scaffolds & the Harness Tax
- **Course Anchor:** `lecture05.md` (Slides 10–132, Digest SHA-256 `36752a523dbf`), `lecture06.md` (Slides 31–54, 76–83, Digest SHA-256 `1b3c27067307`). Pinned papers: DSPy (`2310.03714`), CodeAct (`2402.01030`), SWE-agent (`2405.15793`), OpenHands (`2407.16741`).
- **Academia Signal:** DSPy (`2310.03714`) replaces fragile prompt templates with declarative `Signatures`, `Modules`, and metric-driven `Optimizers` (>25% gain on GPT-3.5, >65% on Llama2-13b-chat). CodeAct (`2402.01030`) unifies actions into executable Python code (up to +20% higher success rate across 17 AI text models in fewer turns). SWE-agent (`2405.15793`) shows that Agent-Computer Interface (ACI) design drives pass@1 to 12.5% on SWE-bench and 87.7% on HumanEvalFix. ReWOO and LLMCompiler compile tool graphs to cut sequential round-trips.
- **Industrial Lab Signal:** Open-source harnesses span a deliberate complexity spectrum (`lecture05.md` Slides 82–85): Mini SWE-Agent (bash-only, stateless `subprocess.run`), OpenHands (`2407.16741`, append-only JSON event log, persistent `tmux`, 4-repeat stuck detector), Pi Agent (4 tools, <1,000-token system prompt, tree history, skill files), and OpenClaw (30-min heartbeat, Markdown identity, 3 AM nightly memory consolidation). Arena AI's "harness tax" and `Meta-Harness` (`arxiv:2603.28052`) show harness choices rival base-model upgrades.
- **Industry Production Signal:** Long-horizon reliability relies on classic distributed-systems primitives: Temporal durable workflows (persisted execution history, activity retries, task queues) and trace observability (MLflow, LangSmith, LangFuse). Over-abstracted frameworks obscure failure provenance and add maintenance drag (`lecture05.md` Slide 129).
- **Gap Diagnosis:** Shipping an agent inside a bloated framework introduces hidden round-trips, stateless environment resets, and opaque retry loops ("harness tax") that waste latency and token budgets without addressing the core interface bottleneck.
- **Fundamental Limit:** `waiting_or_movement`

---

## Theme 4: Agent Memory Architectures & Multi-Agent Failures
- **Course Anchor:** `lecture07.md` (Slides 9–102, Digest SHA-256 `c613bc5b5840`), `lecture08.md` (Slides 10–91, Digest SHA-256 `2c57a4be7ea0`). Pinned papers: CoALA (`2309.02427`), MemGPT (`2310.08560`), Generative Agents (`2304.03442`), Reflexion (`2303.11366`), AutoGen (`2308.08155`), Scaling Agent Systems (`2512.08296`), MAST (`2503.13657`).
- **Academia Signal:** CoALA (`2309.02427`) defines working, episodic, semantic, and procedural memory; MemGPT (`2310.08560`) manages virtual context tiers with OS-style read/write interrupts; Reflexion (`2303.11366`) lifts HumanEval pass@1 from 80% to 91% via verbal reflection over external feedback. For MAS, Kim et al. (`2512.08296`) evaluate 260 configurations across 5 architectures and prove coordination ranges from **+80.8%** (decomposable financial reasoning) to **-70.0%** (sequential planning), with capability saturation and error propagation in unverified swarms. MAST (`2503.13657`) classifies 1,600+ traces (kappa = 0.88) into 14 failure modes across system design, inter-agent misalignment, and task verification.
- **Industrial Lab Signal:** Memory systems shift toward background consolidation (`Sleep Time Compute`), conflict resolution (`Mem0`: `ADD/UPDATE/DELETE/NOOP`), and filesystem-based recall (`LongMemEval-v2`). Multi-agent stacks separate communication (AutoGen, OpenAI handoff vs. agent-as-tool, Google A2A Agent Cards) from coordination (Magentic-One / Symphony Task Ledgers, G-Memory, Git worktree isolation).
- **Industry Production Signal:** On MemoryArena, dedicated memory controllers are often the weakest baseline; on CooperBench (600 coding tasks), a single agent beats two coordinating agents ("curse of coordination"). Multi-agent swarms exhibit conformity and hostile conflict resolution when given incompatible goals, while persistent memory creates poisoning (`arxiv:2407.12784`) and privacy-leak vectors (`2409.00138`).
- **Gap Diagnosis:** Adding memory stores or extra agent roles without conflict-aware writes, centralized verification, and isolated workspaces multiplies stale state and unverified handoff errors faster than it improves task throughput.
- **Fundamental Limit:** `feedback_or_delay`

---

## Theme 5: Agent Optimization — Reflective Prompt Evolution vs. Verifiable Reward Training
- **Course Anchor:** `lecture09.md` (Digest SHA-256 `690164213dd2`), `lecture02.md` (Slide 116). Pinned papers: DSPy (`2310.03714`), MIPRO (`2406.11695`), GEPA (`2507.19457`), DeepSeekMath (`2402.03300`).
- **Academia Signal:** DeepSeekMath (`2402.03300`) introduces group-ranked reward training to eliminate PPO's critic memory overhead, reaching 51.7% on MATH (60.9% self-consistency). MIPRO (`2406.11695`) jointly optimizes multi-stage instructions and demos (+13% on Llama-3-8B). GEPA (`2507.19457`) replaces sparse scalar gradients with natural-language trajectory reflection and best-trade-off prompt evolution, outperforming group-ranked reward training by 6% on average (up to 20%) with up to 35x fewer rollouts, and beating MIPROv2 by >10% (+12% on AIME-2025).
- **Industrial Lab Signal:** Labs deploy automated-test reward training (unit tests, Lean proofs, verifiable state checks) for weight-level reasoning upgrades while using programmatic prompt/harness optimizers (DSPy/GEPA) when model weights are frozen or API-hosted.
- **Industry Production Signal:** Enterprise teams rarely have thousands of cheap, verifiable rollouts for online RL; reflective prompt evolution over dozens of logged failure traces provides higher return per rollout on proprietary workflows.
- **Gap Diagnosis:** Teams default either to ad-hoc manual prompt tweaking (no systematic search) or premature RL fine-tuning (insufficient rollouts and weak verifiers), missing the sample-efficiency regime where reflective evolution dominates.
- **Fundamental Limit:** `sample_support`

---

## Theme 6: Agentic Training Data, Selection & Quality
- **Course Anchor:** `lecture11.md` (Digest SHA-256 `6462f208dee8`), `lecture12.md` (Digest SHA-256 `5b946c02ff73`), `lecture02.md` (Slides 106–118). Pinned papers: SWE-smith (`2504.21798`), LIMA (`2305.11206`), CodeAct (`2402.01030`).
- **Academia Signal:** LIMA (`2305.11206`) demonstrates that 1,000 curated examples suffice to elicit strong instruction-following from a 65B pretrained model (43% equivalent/preferred to GPT-4). SWE-smith (`2504.21798`) breaks the small-dataset bottleneck for coding agents by automatically synthesizing 50k test-breaking tasks across 128 GitHub repositories, training SWE-agent-LM-32B to 40.2% Pass@1 on SWE-bench Verified.
- **Industrial Lab Signal:** Agent capability gains over the past two years stem heavily from minting verifiable multi-turn execution trajectories at scale (`lecture11.md` Slide 3) and mixing target-domain data earlier in midtraining (`lecture02.md` Slides 108–111).
- **Industry Production Signal:** Raw production logs are noisy, privacy-sensitive, and skewed toward easy cases; curating high-signal failure trajectories with deterministic verification is far harder than collecting volume.
- **Gap Diagnosis:** Scaling unverified synthetic trajectories reinforces superficial formatting and model bias, whereas scaling executable, test-verified environments (SWE-smith) is constrained by sandbox engineering and storage cost.
- **Fundamental Limit:** `sample_support`

---

## Theme 7: Rigorous Agent Evaluation, Benchmarks & Model-as-Judge
- **Course Anchor:** `lecture10.md` (Digest SHA-256 `4fb029833993`), `lecture13.md` (Digest SHA-256 `14ef7619874f`), `lecture15.md` (Digest SHA-256 `afe349d75409`). Pinned papers: SWE-bench (`2310.06770`), Terminal-Bench (`2601.11868`), AI Agents That Matter (`2407.01502`), ABC (`2507.02825`), Model-as-a-Judge (`2306.05685`), EvalGen (`2404.12272`), AutoMetrics (`2512.17267`), tinyBenchmarks (`2402.14992`).
- **Academia Signal:** Kapoor et al. (`2407.01502`) show accuracy-only evaluation encourages needless complexity and benchmark overfitting. Zhu et al. (`2507.02825`, ABC) prove flawed reward designs distort agent scores by up to 100% relative (reducing CVE-Bench overestimation by 33%). Shankar et al. (`2404.12272`, EvalGen) identify *criteria drift*—human grading rubrics shift after observing model outputs. AutoMetrics (`2512.17267`) boosts Kendall correlation with humans by up to 33.4% over model-as-a-judge using <100 feedback labels, while tinyBenchmarks (`2402.14992`) estimates 14K-item MMLU from 100 curated items.
- **Industrial Lab Signal:** Terminal-Bench 2.0 (`2601.11868`) pairs 89 realistic CLI workflows with isolated environments and comprehensive verification tests, where frontier models still score below 65%. Model-as-a-Judge (`2306.05685`) reaches >80% human agreement on MT-Bench / Chatbot Arena but requires mitigation for position, verbosity, and self-enhancement biases.
- **Industry Production Signal:** Public coding leaderboards poorly predict domain reliability (`lecture05.md` Slide 128). Production teams must combine deterministic code graders, calibrated AI text model judges, cost/latency trade-off fronts, and `pass^k` consistency checks.
- **Gap Diagnosis:** Optimizing against unvalidated proxy benchmarks or uncalibrated AI text model judges yields apparent gains that evaporate in deployment because the proxy diverges from real task completion, cost, and user criteria.
- **Fundamental Limit:** `incentive_or_proxy_gap`

---

## Theme 8: Agent Safety, Privacy, Coding & Proactive Agents
- **Course Anchor:** `lecture17.md` (Digest SHA-256 `7fbd1f77ef48`), `lecture18.md` (Digest SHA-256 `2e0a90906e20`), `lecture19.md` (Digest SHA-256 `44392d49d7ec`). Pinned papers: PrivacyLens (`2409.00138`), Privacy Risks via Simulation (`2508.10880`), Agentic Deanonymizers (`2601.05918`), Contextualized Privacy Defense (`2603.02983`), SWE-agent (`2405.15793`), GUM (`2505.10831`), LongNAP (`2603.05923`).
- **Academia Signal:** PrivacyLens (`2409.00138`) exposes a sharp gap between answering privacy probes and acting safely: GPT-4 and Llama-3-70B leak private information in 25.68% and 38.69% of agent trajectories even with privacy prompts. Zhang & Yang (`2508.10880`) show simulated attackers escalate to impersonation and consent forgery. Li (`2601.05918`) re-identifies 6 of 24 scientist interviews in the Anthropic Interviewer dataset using off-the-shelf web-search agents. Wen et al. (`2603.02983`, CDI) train an RL instructor to provide step-specific privacy guidance, achieving 94.2% privacy preservation and 80.6% helpfulness. For proactive agents, GUM (`2505.10831`) and LongNAP (`2603.05923`, 360K actions / 1,800 hours) beat SFT and prompted baselines by 79% and 39% on next-action prediction (17.1% aligned overall, 26% on high-confidence predictions).
- **Industrial Lab Signal:** Coding agents (`lecture18.md`) co-evolved with isolated execution sandboxes and automated test suites; proactive agents (`lecture19.md`) require continuous multimodal context and strict confidence filtering before taking unsolicited actions.
- **Industry Production Signal:** Pop-up prompt injections achieve an 87% attack success rate on VLM computer agents (`lecture01.md` Slide 66), and task completion diverges from safety compliance (HarnessAudit Bench, `lecture01.md` Slide 64). Defense-by-design requires least-privilege sandboxing, step-level policy checks, and explicit human-in-the-loop gates for irreversible actions.
- **Gap Diagnosis:** Static prompt guardrails cannot enforce contextual privacy norms or resist decomposed multi-turn attacks once an agent holds ambient permissions over tools, browsers, and personal history.
- **Fundamental Limit:** `boundary_constraint`
