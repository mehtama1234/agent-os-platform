# CMU 11-768: AI Agents (Fall 2026) — Full Lectures, Assignments & MML Curriculum

- **Course URL:** https://www.cmu-agents.com/
- **Instructors:** Graham Neubig, Daniel Fried
- **Source Bundle SHA-256:** `01c6c9ebd7946093762ca2832924ed6e430901a7d4c6f3c90e819f57b4384312`
- **Curriculum Schema:** `cmu-11768-curriculum/v1` (`knowledge/cmu-11768/curriculum.json`)

## Grading Breakdown (100%)

| Component | Weight |
| --- | ---: |
| Assignment 1 · Harness | 10% |
| Assignment 2 · Eval | 15% |
| Assignment 3 · Training (ScottyRL) | 15% |
| Lecture Highlights | 10% |
| Project Hours | 5% |
| Research Project Poster (Dec 1 & Dec 3) | 15% |
| Research Project Report (Dec 4) | 30% |
| **Total** | **100%** |

## Official Assignments & Research Project

| Assignment | Due Date | Weight | Plane | Fundamental Limit | MML Brief | Repo / Local Spec |
| --- | --- | ---: | --- | --- | --- | --- |
| **Assignment 1 · Harness** | Mon, Sep 14, 2026 | 10% | Plane 1 | `waiting_or_movement` | [`assignment-1-harness-compaction-and-chess-ab`](mml/assignment-1-harness-compaction-and-chess-ab.md) | [GitHub](https://github.com/cmu-agents/assignment-1) · [chess-app](https://github.com/cmu-agents/chess-app) · `knowledge/cmu-11768/assignments/assignment-1-harness.md` (`20886a35b3b3…`) |
| **Assignment 2 · Eval** | Thu, Oct 1, 2026 | 15% | Plane 2 | `incentive_or_proxy_gap` | [`assignment-2-vlm-validator-and-harbor-evals`](mml/assignment-2-vlm-validator-and-harbor-evals.md) | [GitHub](https://github.com/cmu-agents/assignment-2) · `knowledge/cmu-11768/assignments/assignment-2-evals-harbor.md` (`e7b30362645f…`) |
| **Assignment 3 · Training (ScottyRL)** | Thu, Oct 29, 2026 | 15% | Plane 3 | `sample_support` | [`assignment-3-scottyrl-sync-async-grpo`](mml/assignment-3-scottyrl-sync-async-grpo.md) | [GitHub](https://github.com/cmu-agents/assignment-3) · `knowledge/cmu-11768/assignments/assignment-3-scottyrl.md` (`4cd525a37999…`) |
| **Half-Semester Research Project** | Fri, Dec 4, 2026 | 50% | Planes 1–4 | `feedback_or_delay` | [`human-ai-collaboration-emergent-protocols-and-reliability`](mml/human-ai-collaboration-emergent-protocols-and-reliability.md) | [GitHub](https://www.cmu-agents.com/#/assignments) · `knowledge/cmu-11768/deep-surveys/human-ai-collaboration-emergent-protocols-and-reliability.md` (`8f438d73bdd4…`) |

### Assignment 1 · Harness (10%, Due Mon, Sep 14, 2026)
- **Summary:** Build the harness infrastructure for a coding agent and chess agent on top of an open-source LLM.
- **Mapped Plane / Limit:** Plane 1 · `waiting_or_movement`
- **MML Brief:** [`knowledge/cmu-11768/mml/assignment-1-harness-compaction-and-chess-ab.md`](mml/assignment-1-harness-compaction-and-chess-ab.md)
- **Deep Survey:** [`knowledge/cmu-11768/deep-surveys/assignment-1-harness-compaction-and-chess-ab.md`](deep-surveys/assignment-1-harness-compaction-and-chess-ab.md)
- **Pinned Spec SHA-256:** `20886a35b3b348aaf6e1e992d38d6d4f3c4ba86bdb3e2fbe7943f0384ee00995`
- **Key Deliverables:**
  - Shared domain-agnostic ReAct loop (Agent.build_prompt, Agent.run, recoverable tool errors, Modal cleanup)
  - Progressive-disclosure Skills via YAML frontmatter discovery and invoke_skill
  - Model-generated prefix context compaction at COMPACT_THRESHOLD=6000 (django__django-15368 vs. baseline)
  - 4-way Chess Observation A/B (board-only vs. board + legal moves across DeepSeek-V4-Flash and GPT-OSS) plus simulate_move and sandboxed run_python

### Assignment 2 · Eval (15%, Due Thu, Oct 1, 2026)
- **Summary:** Design and calibrate a single-run VLM validator and Harbor containerized benchmark suite for data-visualization agents.
- **Mapped Plane / Limit:** Plane 2 · `incentive_or_proxy_gap`
- **MML Brief:** [`knowledge/cmu-11768/mml/assignment-2-vlm-validator-and-harbor-evals.md`](mml/assignment-2-vlm-validator-and-harbor-evals.md)
- **Deep Survey:** [`knowledge/cmu-11768/deep-surveys/assignment-2-vlm-validator-and-harbor-evals.md`](deep-surveys/assignment-2-vlm-validator-and-harbor-evals.md)
- **Pinned Spec SHA-256:** `e7b30362645f95550ec403e2833b48179796208173906aeddf86da7a347e9907`
- **Key Deliverables:**
  - Data-Vis VLM validator calibration on fixed Qwen/Qwen3-VL-30B-A3B-Instruct-FP8 scored by per-family MCC and macro-MCC
  - 5 adversarial out-of-distribution visualization tasks across 2 validator weakness classes and 3 fixed agents (15+ human-labeled runs)
  - 5 Harbor containerized tasks with deterministic verifiers (plot.py, plotted_values.json) and oracle solve.sh (reward 1.0)
  - Mutation tests modeled on forgery/hardcoded/illegible/sum_crates: one rejected mutant (reward 0.0) and one genuinely broken passing mutant (reward 1.0)

### Assignment 3 · Training (ScottyRL) (15%, Due Thu, Oct 29, 2026)
- **Summary:** Implement ScottyRL on the Tinker API to compare synchronous REINFORCE, group-baseline GRPO, and asynchronous staleness-corrected GRPO.
- **Mapped Plane / Limit:** Plane 3 · `sample_support`
- **MML Brief:** [`knowledge/cmu-11768/mml/assignment-3-scottyrl-sync-async-grpo.md`](mml/assignment-3-scottyrl-sync-async-grpo.md)
- **Deep Survey:** [`knowledge/cmu-11768/deep-surveys/assignment-3-scottyrl-sync-async-grpo.md`](deep-surveys/assignment-3-scottyrl-sync-async-grpo.md)
- **Pinned Spec SHA-256:** `4cd525a37999d5e61b926ea5b0caaf29c3ccc81d1a63c2fb6f8d8e0555519920`
- **Key Deliverables:**
  - Token-space sequence stitching, next-token completion loss masking, and Dr.GRPO group advantages
  - Minimal synchronous RL loop comparing REINFORCE (G=1) vs. GRPO (G=2, G=8) on Qwen/Qwen3.5-4B LoRA
  - AsyncGRPOTrainer with bounded asyncio.Queue backpressure and staleness importance-weighting ablation (stale4_iw vs. stale4_noiw)
  - Multi-turn agent training across NumberSearch (CoT off, ablations) and TextCraft-Synth (CoT on, hero run + HF export)

### Half-Semester Research Project (50%, Due Fri, Dec 4, 2026)
- **Summary:** Teams of 2-4 investigate an open problem in LLM agents across execution harnesses, evaluation, training, and human-agent collaboration.
- **Mapped Plane / Limit:** Planes 1–4 · `feedback_or_delay`
- **MML Brief:** [`knowledge/cmu-11768/mml/human-ai-collaboration-emergent-protocols-and-reliability.md`](mml/human-ai-collaboration-emergent-protocols-and-reliability.md)
- **Deep Survey:** [`knowledge/cmu-11768/deep-surveys/human-ai-collaboration-emergent-protocols-and-reliability.md`](deep-surveys/human-ai-collaboration-emergent-protocols-and-reliability.md)
- **Pinned Spec SHA-256:** `8f438d73bdd49eb616a81ccb3f3e526784c2492412a16389daf8e830d8acc912`
- **Key Deliverables:**
  - Project Hours check-ins (5%, Thu Nov 5 milestone)
  - Final Poster Presentation (15%, Tue Dec 1 & Thu Dec 3, 2026)
  - Final Research Report (30%, due Fri Dec 4, 2026 at 11:59 PM)

## Complete Technical Lecture Schedule (23 Lectures)

| # | Code | Date | Lecture Title | Lecturer | Slides | Video | Plane / Limit | MML Brief |
| ---: | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | `1a` | Tue, Aug 25 | **Course Overview: What Is an Agent?** | Graham Neubig & Daniel Fried | [Slides](https://www.cmu-agents.com/slides/lecture-01-agents.pdf) | [YouTube](https://www.youtube.com/watch?v=UwfjzyLnvMg&list=PLSN0qpDfUvTM&index=1) | Plane 1 · `boundary_constraint` | [`harness-loops-and-tool-protocols`](mml/harness-loops-and-tool-protocols.md) |
| 2 | `1b` | Thu, Aug 27 | **Agent Capabilities 1: Tool Use** | Graham Neubig & Daniel Fried | [Slides](https://www.cmu-agents.com/slides/lecture-02-tool-use.pdf) | [YouTube](https://www.youtube.com/watch?v=jXChFB4JSyw&list=PLSN0qpDfUvTM&index=2) | Plane 1 · `boundary_constraint` | [`harness-loops-and-tool-protocols`](mml/harness-loops-and-tool-protocols.md) |
| 3 | `2a` | Tue, Sep 1 | **Agent Capabilities 2: Context Management for Long-Context Agents** | Graham Neubig & Daniel Fried | [Slides](https://www.cmu-agents.com/slides/lecture-03-long-context.pdf) | [YouTube](https://www.youtube.com/watch?v=AiwCCvFW1uE&list=PLSN0qpDfUvTM&index=3) | Plane 1 · `waiting_or_movement` | [`context-economics-and-compaction`](mml/context-economics-and-compaction.md) |
| 4 | `2b` | Thu, Sep 3 | **Agent Capabilities 3: Skills and Memory** | Graham Neubig & Daniel Fried | [Slides](https://www.cmu-agents.com/slides/lecture-04-memory-and-skills.pdf) | [YouTube](https://www.youtube.com/watch?v=6zigF2a-2Pw&list=PLSN0qpDfUvTM&index=4) | Plane 1 · `waiting_or_movement` | [`skills-memory-and-grounded-planning`](mml/skills-memory-and-grounded-planning.md) |
| 5 | `3a` | Tue, Sep 8 | **Agent Capabilities 4: Planning, Task Decomposition, and Multi-Agent Coordination** | Graham Neubig & Daniel Fried | [Slides](https://www.cmu-agents.com/slides/lecture-05-planning.pdf) | [YouTube](https://www.youtube.com/watch?v=S8v-dR4s29M&list=PLSN0qpDfUvTM&index=5) | Plane 1 · `information` | [`skills-memory-and-grounded-planning`](mml/skills-memory-and-grounded-planning.md) |
| 6 | `3b` | Thu, Sep 10 | **Domains 1: Coding Agents** | Graham Neubig & Daniel Fried | [Slides](https://www.cmu-agents.com/slides/lecture-06-coding-agents.pdf) | [YouTube](https://www.youtube.com/watch?v=1BWeH1oOM7k&list=PLSN0qpDfUvTM&index=6) | Plane 1 · `waiting_or_movement` | [`assignment-1-harness-compaction-and-chess-ab`](mml/assignment-1-harness-compaction-and-chess-ab.md) |
| 7 | `4a` | Tue, Sep 15 | **Computer Use Agents** | JY Koh | [Slides](https://www.cmu-agents.com/slides/lecture-07-computer-use-agents.pdf) | [YouTube](https://www.youtube.com/watch?v=jwGluLrrqjQ&list=PLSN0qpDfUvTM&index=7) | Plane 1 · `boundary_constraint` | [`coding-gui-and-deep-research-domains`](mml/coding-gui-and-deep-research-domains.md) |
| 8 | `4b` | Thu, Sep 17 | **Training 1: Supervised Fine-Tuning (SFT)** | Yueqi Song | [Slides](https://www.cmu-agents.com/slides/lecture-08-sft.pdf) | [YouTube](https://www.youtube.com/watch?v=O3HSU0AoILc&list=PLSN0qpDfUvTM&index=8) | Plane 3 · `sample_support` | [`trajectory-sft-and-group-rl`](mml/trajectory-sft-and-group-rl.md) |
| 9 | `5a` | Tue, Sep 22 | **Training 2: Reinforcement Learning Basics** | Graham Neubig & Daniel Fried | [Slides](https://www.cmu-agents.com/slides/lecture-09-rl-basics.pdf) | [YouTube](https://www.youtube.com/watch?v=paAcPaaYZGM&list=PLSN0qpDfUvTM&index=9) | Plane 3 · `sample_support` | [`trajectory-sft-and-group-rl`](mml/trajectory-sft-and-group-rl.md) |
| 10 | `5b` | Thu, Sep 24 | **Domains 3: Deep Research Agents** | Akari Asai | [Slides](https://www.cmu-agents.com/slides/lecture-10-deep-research-agents.pdf) | [YouTube](https://www.youtube.com/watch?v=nKUBrXFQBUM&list=PLSN0qpDfUvTM&index=10) | Plane 2 · `information` | [`coding-gui-and-deep-research-domains`](mml/coding-gui-and-deep-research-domains.md) |
| 11 | `6a` | Tue, Sep 29 | **Training 3: Advanced RL Algorithms** | Graham Neubig & Daniel Fried | [Slides](https://www.cmu-agents.com/slides/lecture-11-rl-advanced.pdf) | [YouTube](https://www.youtube.com/watch?v=jKx7_fOZRzg&list=PLSN0qpDfUvTM&index=11) | Plane 3 · `sample_support` | [`assignment-3-scottyrl-sync-async-grpo`](mml/assignment-3-scottyrl-sync-async-grpo.md) |
| 12 | `6b` | Thu, Oct 1 | **Training 4: RL Systems** | Apurva Gandhi | [Slides](https://www.cmu-agents.com/slides/lecture-12-rl-systems.pdf) | [YouTube](https://www.youtube.com/watch?v=dwR6NP9nI-8&list=PLSN0qpDfUvTM&index=12) | Plane 3 · `waiting_or_movement` | [`tito-sequence-extension-and-async-rl`](mml/tito-sequence-extension-and-async-rl.md) |
| 13 | `7a` | Tue, Oct 6 | **Safety 1: Agent Safety** | Graham Neubig & Daniel Fried | [Slides](https://www.cmu-agents.com/slides/lecture-13-agent-safety.pdf) | [YouTube](https://www.youtube.com/watch?v=Mbonnq-PUGM&list=PLSN0qpDfUvTM&index=13) | Plane 2 · `boundary_constraint` | [`agent-evals-sandboxing-and-monitoring`](mml/agent-evals-sandboxing-and-monitoring.md) |
| 14 | `7b` | Thu, Oct 8 | **Frameworks 1: OpenHands** | Graham Neubig | [Slides](https://www.cmu-agents.com/slides/lecture-14-openhands.pdf) | [YouTube](https://www.youtube.com/watch?v=VAzZkT68h2Q&list=PLSN0qpDfUvTM&index=14) | Plane 1 · `boundary_constraint` | [`harness-loops-and-tool-protocols`](mml/harness-loops-and-tool-protocols.md) |
| 15 | `9a` | Tue, Oct 20 | **Frameworks 2: Orchestration and Monitoring** | Graham Neubig & Daniel Fried | [Slides](https://www.cmu-agents.com/slides/lecture-15-orchestration-and-monitoring.pdf) | [YouTube](https://www.youtube.com/watch?v=qX8_ct9cqC0) | Plane 2 · `incentive_or_proxy_gap` | [`assignment-2-vlm-validator-and-harbor-evals`](mml/assignment-2-vlm-validator-and-harbor-evals.md) |
| 16 | `9b` | Thu, Oct 22 | **Safety 2: Observability and Monitoring** | Eric Wallace | — | — | Plane 2 · `information` | [`agent-evals-sandboxing-and-monitoring`](mml/agent-evals-sandboxing-and-monitoring.md) |
| 17 | `10a` | Tue, Oct 27 | **Agents and the Future of Work** | Zora Wang | [Slides](https://www.cmu-agents.com/slides/2026-10-27-zora-wang.pdf) | [YouTube](https://www.youtube.com/watch?v=rhj9AdsWDYM) | Plane 4 · `incentive_or_proxy_gap` | [`human-ai-collaboration-emergent-protocols-and-reliability`](mml/human-ai-collaboration-emergent-protocols-and-reliability.md) |
| 18 | `10b` | Thu, Oct 29 | **Interaction 1: Multi-Agent Interaction** | Saujas Vaduguru | [Slides](https://www.cmu-agents.com/slides/lecture-18-multi-agent-systems.pdf) | [YouTube](https://www.youtube.com/watch?v=t3zeTlQBt3Y) | Plane 4 · `feedback_or_delay` | [`human-ai-collaboration-emergent-protocols-and-reliability`](mml/human-ai-collaboration-emergent-protocols-and-reliability.md) |
| 19 | `12a` | Tue, Nov 10 | **Interaction 2: Human-Agent Interaction** | Valerie Chen | [Slides](https://www.cmu-agents.com/slides/2026-11-10-valerie-chen.pdf) | [YouTube](https://www.youtube.com/watch?v=BpIVqnbSwuM) | Plane 4 · `feedback_or_delay` | [`human-ai-collaboration-emergent-protocols-and-reliability`](mml/human-ai-collaboration-emergent-protocols-and-reliability.md) |
| 20 | `12b` | Thu, Nov 12 | **Search 1: Reranking and Critic Models** | Graham Neubig & Daniel Fried | [Slides](https://www.cmu-agents.com/slides/lecture-20-search-basics.pdf) | — | Plane 2 · `incentive_or_proxy_gap` | [`trajectory-search-frameworks-and-trust`](mml/trajectory-search-frameworks-and-trust.md) |
| 21 | `13a` | Tue, Nov 17 | **Search 2: Tree Search** | JY Koh | [Slides](https://www.cmu-agents.com/slides/2026-11-17-jy-koh.pdf) | [YouTube](https://www.youtube.com/watch?v=ynZna2zE-Dk) | Plane 2 · `waiting_or_movement` | [`trajectory-search-frameworks-and-trust`](mml/trajectory-search-frameworks-and-trust.md) |
| 22 | `13b` | Thu, Nov 19 | **How to Trust Your AI Agents** | Karthik Narasimhan | [Slides](https://www.cmu-agents.com/slides/2026-11-19-karthik-narasimhan.pdf) | [YouTube](https://www.youtube.com/watch?v=Npwta2MZFEk) | Plane 4 · `feedback_or_delay` | [`human-ai-collaboration-emergent-protocols-and-reliability`](mml/human-ai-collaboration-emergent-protocols-and-reliability.md) |
| 23 | `14a` | Tue, Nov 24 | **Lessons in Building a Coding Agent** | Sasha Rush | — | — | Plane 1 · `boundary_constraint` | [`assignment-1-harness-compaction-and-chess-ab`](mml/assignment-1-harness-compaction-and-chess-ab.md) |

## First-Principles Takeaways & Deep-Why Questions by Lecture

### L01 (`1a`, Tue, Aug 25) — Course Overview: What Is an Agent?
- **Module:** Introduction and Agent Capabilities · **Lecturer:** Graham Neubig & Daniel Fried · **Plane:** Plane 1 · **Limit:** `boundary_constraint`
- **Takeaway:** An agent wraps a frozen text model in an outer observe-act loop so you can fix tool and state errors in code before paying to retrain weights.
- **Deep Why:** Why solve recurring agent failures in the outer harness first instead of jumping straight to retraining model weights?

### L02 (`1b`, Thu, Aug 27) — Agent Capabilities 1: Tool Use
- **Module:** Introduction and Agent Capabilities · **Lecturer:** Graham Neubig & Daniel Fried · **Plane:** Plane 1 · **Limit:** `boundary_constraint`
- **Takeaway:** Grammar masks keep tool calls in valid JSON shape and sandboxed code turns batch several actions together, yet shape checks never prove safety or truth.
- **Deep Why:** Why do strict grammar masks stop syntax crashes without guaranteeing safe or truthful tool actions?

### L03 (`2a`, Tue, Sep 1) — Agent Capabilities 2: Context Management for Long-Context Agents
- **Module:** Introduction and Agent Capabilities · **Lecturer:** Graham Neubig & Daniel Fried · **Plane:** Plane 1 · **Limit:** `waiting_or_movement`
- **Takeaway:** Every extra turn replays the whole prompt prefix, so KV-cache reuse and prefix compaction govern both latency and dollar cost on long tasks.
- **Deep Why:** Why does mutating an early prompt token erase KV-cache savings and multiply latency across a 50-turn trajectory?

### L04 (`2b`, Thu, Sep 3) — Agent Capabilities 3: Skills and Memory
- **Module:** Introduction and Agent Capabilities · **Lecturer:** Graham Neubig & Daniel Fried · **Plane:** Plane 1 · **Limit:** `waiting_or_movement`
- **Takeaway:** Progressive-disclosure skills keep a short catalog in the prompt and load full guides on demand, while workflow memory carries proven steps across tasks.
- **Deep Why:** Why does dumping every skill manual into the system prompt hurt recall compared to loading one skill on demand?

### L05 (`3a`, Tue, Sep 8) — Agent Capabilities 4: Planning, Task Decomposition, and Multi-Agent Coordination
- **Module:** Introduction and Agent Capabilities · **Lecturer:** Graham Neubig & Daniel Fried · **Plane:** Plane 1 · **Limit:** `information`
- **Takeaway:** Upfront planning helps when sub-tasks are independent and observable, while premature rigid plans waste turns when the environment reveals surprises.
- **Deep Why:** When does stopping to write a detailed plan save steps versus when does acting to gather fresh observations beat planning?

### L06 (`3b`, Thu, Sep 10) — Domains 1: Coding Agents
- **Module:** Domains · **Lecturer:** Graham Neubig & Daniel Fried · **Plane:** Plane 1 · **Limit:** `waiting_or_movement`
- **Takeaway:** Coding agents win or lose on repository localization, clean edit formats, and fast test-loop feedback inside isolated sandboxes.
- **Deep Why:** Why do small changes in file-editing tools and terminal observation formatting change coding-agent solve rates even with the same base model?
- **Milestone:** Assignment 1 due Mon, Sep 14: Harness

### L07 (`4a`, Tue, Sep 15) — Computer Use Agents
- **Module:** Domains · **Lecturer:** JY Koh · **Plane:** Plane 1 · **Limit:** `boundary_constraint`
- **Takeaway:** Desktop and browser agents bridge pixels to clicks across brittle UI trees, where one misclicked coordinate can derail a multi-step flow.
- **Deep Why:** Why do structured accessibility trees and grounded visual coordinates fail in opposite ways on real desktop and web apps?

### L08 (`4b`, Thu, Sep 17) — Training 1: Supervised Fine-Tuning (SFT)
- **Module:** Training Methods · **Lecturer:** Yueqi Song · **Plane:** Plane 3 · **Limit:** `sample_support`
- **Takeaway:** Trajectory supervised fine-tuning copies verified multi-turn traces quickly, yet pure imitation cannot easily recover once the agent drifts off the demo path.
- **Deep Why:** Why does cloning successful trajectories teach basic tool format quickly yet still leave agents fragile when a real run goes off-script?

### L09 (`5a`, Tue, Sep 22) — Training 2: Reinforcement Learning Basics
- **Module:** Training Methods · **Lecturer:** Graham Neubig & Daniel Fried · **Plane:** Plane 3 · **Limit:** `sample_support`
- **Takeaway:** Reinforcement learning lets agents learn from their own trials using outcome rewards, while group baselines cut noise from uneven task difficulty.
- **Deep Why:** Why does subtracting a group average reward extract cleaner learning signal from sparse pass-or-fail episodes than raw REINFORCE?

### L10 (`5b`, Thu, Sep 24) — Domains 3: Deep Research Agents
- **Module:** Domains · **Lecturer:** Akari Asai · **Plane:** Plane 2 · **Limit:** `information`
- **Takeaway:** Deep research agents must plan queries, read primary sources, and verify citations so long reports stay grounded instead of stitching plausible guesses.
- **Deep Why:** Why do open-ended research tasks require evolving verification rubrics rather than simple short-answer string matching?

### L11 (`6a`, Tue, Sep 29) — Training 3: Advanced RL Algorithms
- **Module:** Training Methods · **Lecturer:** Graham Neubig & Daniel Fried · **Plane:** Plane 3 · **Limit:** `sample_support`
- **Takeaway:** Advanced policy updates guard against degenerate zero-variance groups, off-policy staleness, and entropy collapse across long multi-turn horizons.
- **Deep Why:** Why can a healthy-looking average importance weight hide a heavy tail that destabilizes multi-turn policy updates?

### L12 (`6b`, Thu, Oct 1) — Training 4: RL Systems
- **Module:** Training Methods · **Lecturer:** Apurva Gandhi · **Plane:** Plane 3 · **Limit:** `waiting_or_movement`
- **Takeaway:** Token-in-token-out sequence stitching and asynchronous rollout queues keep GPUs busy while preserving exact logprob alignment across turns.
- **Deep Why:** Why does re-tokenizing chat transcripts between sampling and training create silent logprob mismatches that corrupt RL updates?
- **Milestone:** Assignment 2 due: Eval

### L13 (`7a`, Tue, Oct 6) — Safety 1: Agent Safety
- **Module:** Agent Safety · **Lecturer:** Graham Neubig & Daniel Fried · **Plane:** Plane 2 · **Limit:** `boundary_constraint`
- **Takeaway:** Prompt instructions alone cannot stop indirect prompt injection, so untrusted data must stay separated from privileged tool execution by hard sandboxes.
- **Deep Why:** Why do system-prompt warnings fail against indirect prompt injection when an agent reads untrusted web or file content?

### L14 (`7b`, Thu, Oct 8) — Frameworks 1: OpenHands
- **Module:** Agent Frameworks · **Lecturer:** Graham Neubig · **Plane:** Plane 1 · **Limit:** `boundary_constraint`
- **Takeaway:** OpenHands separates the event-stream agent loop from containerized runtime sandboxes so teams can inspect, replay, and supervise coding runs cleanly.
- **Deep Why:** Why does recording every agent step as a typed event stream make debugging, replay, and permission checks easier than raw text logs?

### L15 (`9a`, Tue, Oct 20) — Frameworks 2: Orchestration and Monitoring
- **Module:** Agent Frameworks · **Lecturer:** Graham Neubig & Daniel Fried · **Plane:** Plane 2 · **Limit:** `incentive_or_proxy_gap`
- **Takeaway:** Predictable pipelines belong in fixed workflow graphs, open-ended tasks need monitored agent loops, and trace tools catch regressions that aggregate scores hide.
- **Deep Why:** Why can two agent runs share the same aggregate benchmark score while hiding opposite regression bugs inside their execution traces?

### L16 (`9b`, Thu, Oct 22) — Safety 2: Observability and Monitoring
- **Module:** Frameworks and Safety · **Lecturer:** Eric Wallace · **Plane:** Plane 2 · **Limit:** `information`
- **Takeaway:** Production observability logs tool calls, anomalies, and security boundaries continuously so silent misbehavior is caught before it causes irreversible damage.
- **Deep Why:** Why is passive post-hoc logging too slow for high-privilege agents unless paired with live anomaly monitors and hard isolation?
- **Video Note:** Guest lecture recording not posted publicly.

### L17 (`10a`, Tue, Oct 27) — Agents and the Future of Work
- **Module:** Interaction · **Lecturer:** Zora Wang · **Plane:** Plane 4 · **Limit:** `incentive_or_proxy_gap`
- **Takeaway:** Synthetic benchmarks overstate workplace readiness because real jobs mix tacit context, multi-stakeholder handoffs, and judgment calls that one-shot tasks omit.
- **Deep Why:** Why do high scores on isolated coding benchmarks still leave a wide gap on real-world economically valuable work?

### L18 (`10b`, Thu, Oct 29) — Interaction 1: Multi-Agent Interaction
- **Module:** Interaction · **Lecturer:** Saujas Vaduguru · **Plane:** Plane 4 · **Limit:** `feedback_or_delay`
- **Takeaway:** Multi-agent teams help only when agents share grounded state and calibrated uncertainty; ungrounded debate lets persuasive bluffs outvote quiet facts.
- **Deep Why:** Why can adding more debating agents reduce truthfulness unless communication protocols reward calibrated honesty over persuasion?
- **Milestone:** Assignment 3 due: Training

### L19 (`12a`, Tue, Nov 10) — Interaction 2: Human-Agent Interaction
- **Module:** Interaction · **Lecturer:** Valerie Chen · **Plane:** Plane 4 · **Limit:** `feedback_or_delay`
- **Takeaway:** One-shot completion is not collaboration: agents that ask early and keep humans in the loop preserve developer understanding instead of shipping opaque diffs.
- **Deep Why:** Why can full one-shot coding automation speed up a single ticket while slowing down a team's long-term understanding of its codebase?

### L20 (`12b`, Thu, Nov 12) — Search 1: Reranking and Critic Models
- **Module:** Search and Inference · **Lecturer:** Graham Neubig & Daniel Fried · **Plane:** Plane 2 · **Limit:** `incentive_or_proxy_gap`
- **Takeaway:** Sampling many candidate rollouts raises the chance that one succeeds, yet an imperfect verifier caps final pick accuracy unless candidates are distilled and refined.
- **Deep Why:** Why does drawing 64 samples plateau far below oracle Pass@64 whenever the critic model has even a small false-positive rate?
- **Video Note:** Slides hosted on cmu-agents.com; video hosted on Graham Neubig's channel.

### L21 (`13a`, Tue, Nov 17) — Search 2: Tree Search
- **Module:** Search and Inference · **Lecturer:** JY Koh · **Plane:** Plane 2 · **Limit:** `waiting_or_movement`
- **Takeaway:** Tree search and world models save wasted exploration by branching from saved intermediate states, but only when environments support cheap snapshots or simulation.
- **Deep Why:** Why does tree search beat flat retries in reversible sandboxes yet break down on irreversible live web or payment actions?

### L22 (`13b`, Thu, Nov 19) — How to Trust Your AI Agents
- **Module:** Advanced Topics · **Lecturer:** Karthik Narasimhan · **Plane:** Plane 4 · **Limit:** `feedback_or_delay`
- **Takeaway:** Because generation is cheap and human review is slow, trustworthy agents earn calibrated reliance through strict benchmarks, clear limits, and attached proof.
- **Deep Why:** Why does designing for appropriate reliance require making an agent's uncertainty and verification proof visible rather than maximizing polish?

### L23 (`14a`, Tue, Nov 24) — Lessons in Building a Coding Agent
- **Module:** Advanced Topics · **Lecturer:** Sasha Rush · **Plane:** Plane 1 · **Limit:** `boundary_constraint`
- **Takeaway:** Shipping a practical coding agent comes down to disciplined tool boundaries, clean context budgets, fast edit-test loops, and honest failure recovery.
- **Deep Why:** Which simple harness invariants keep a production coding agent dependable after model weights change from month to month?
- **Video Note:** Guest lecture recording not posted publicly.

## Course Calendar Milestones (Non-Lecture Sessions)

| Code | Date | Event |
| --- | --- | --- |
| `8a` | Tue, Oct 13 | Fall Break - No class |
| `8b` | Thu, Oct 15 | Fall Break - No class |
| `11a` | Tue, Nov 3 | University holiday (no class) |
| `11b` | Thu, Nov 5 | Project hours |
| `14b` | Thu, Nov 26 | Thanksgiving - No class |
| `15a` | Tue, Dec 1 | Final presentations (posters) |
| `15b` | Thu, Dec 3 | Final presentations (posters) |
