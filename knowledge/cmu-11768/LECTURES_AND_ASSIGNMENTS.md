# CMU 11-768: AI Agents (Fall 2026) — Full Lectures, Assignments & Plain-Language Study Guide

- **Course URL:** https://www.cmu-agents.com/
- **Instructors:** Graham Neubig, Daniel Fried
- **Reference Checksum (Source Bundle SHA-256):** `01c6c9ebd7946093762ca2832924ed6e430901a7d4c6f3c90e819f57b4384312` · Schema: `knowledge/cmu-11768/curriculum.json`

> **How to Read This Map (Zero Prior AI Background Needed):** Every AI agent system has four practical layers: **Plane 1 (Action Loop)** controls how a text-prediction model reads results and uses tools; **Plane 2 (Checking & Safety)** grades outputs and blocks unsafe actions; **Plane 3 (Model Training)** updates the model's internal numbers from verified runs; and **Plane 4 (Human Teamwork)** keeps people in control when review time is scarce. Every lecture and assignment below is tagged with the exact root limit it addresses: **Rework & Waiting**, **No Hard Wall**, **Bad Grader Score**, **Missing Facts**, **Narrow Tries**, or **Late Signal**.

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

| Assignment | Due Date | Weight | System Layer | Root Limit | Study Brief | Official Links & Local Spec |
| --- | --- | ---: | --- | --- | --- | --- |
| **Assignment 1 · Harness** | Mon, Sep 14, 2026 | 10% | Plane 1 (Action Loop) | **Rework & Waiting** | [Harness, Compaction & Chess A/B](mml/assignment-1-harness-compaction-and-chess-ab.md) | [GitHub](https://github.com/cmu-agents/assignment-1) · [chess-app](https://github.com/cmu-agents/chess-app) · `knowledge/cmu-11768/assignments/assignment-1-harness.md` (`20886a35b3b3…`) |
| **Assignment 2 · Eval** | Thu, Oct 1, 2026 | 15% | Plane 2 (Checking & Safety) | **Bad Grader Score** | [Chart Grader & Harbor Evals](mml/assignment-2-vlm-validator-and-harbor-evals.md) | [GitHub](https://github.com/cmu-agents/assignment-2) · `knowledge/cmu-11768/assignments/assignment-2-evals-harbor.md` (`e7b30362645f…`) |
| **Assignment 3 · Training (ScottyRL)** | Thu, Oct 29, 2026 | 15% | Plane 3 (Model Training) | **Narrow Tries** | ScottyRL Synchronous & Parallel Training (`mml/assignment-3-scottyrl-sync-async-grpo.md`) | [GitHub](https://github.com/cmu-agents/assignment-3) · `knowledge/cmu-11768/assignments/assignment-3-scottyrl.md` (`4cd525a37999…`) |
| **Half-Semester Research Project** | Fri, Dec 4, 2026 | 50% | Planes 1–4 (All Layers) | **Late Signal** | [Human-AI Teamwork & Reliability](mml/human-ai-collaboration-emergent-protocols-and-reliability.md) | [Course Assignments](https://www.cmu-agents.com/#/assignments) · `knowledge/cmu-11768/deep-surveys/human-ai-collaboration-emergent-protocols-and-reliability.md` (`8f438d73bdd4…`) |

### Assignment 1 · Harness (10%, Due Mon, Sep 14, 2026)
- **What You Build:** The outer software loop that lets an open-source language model edit real code repositories and play chess without changing the model's internal weights.
- **Layer & Root Limit:** Plane 1 (Action Loop) · **Rework & Waiting**
- **Study Brief & Deep Survey:** [Plain-Language Brief](mml/assignment-1-harness-compaction-and-chess-ab.md) · [Deep Survey](deep-surveys/assignment-1-harness-compaction-and-chess-ab.md)
- **Reference:** [GitHub Repo](https://github.com/cmu-agents/assignment-1) · [Chess App](https://github.com/cmu-agents/chess-app) · Spec SHA-256: `20886a35b3b348aaf6e1e992d38d6d4f3c4ba86bdb3e2fbe7943f0384ee00995`
- **Key Deliverables:**
  - One shared read-think-act loop that works across both coding and chess, builds prompts cleanly, catches tool errors so the model can recover, and tears down cloud containers after each run.
  - On-demand skill loading: read a short header block from each skill file to list a compact menu at startup, and load a full guide only when the model asks for it.
  - Automatic conversation shortening: once a coding transcript passes 6,000 word pieces, ask the model to summarize earlier turns and compare solve rate and cost against an unshortened baseline on a real Django bug (`django__django-15368`).
  - Four-way chess observation experiment: compare showing only the board against showing the board plus every legal move across two open-source models (DeepSeek-V4-Flash and GPT-OSS), adding a move-preview tool and an isolated Python runner.

### Assignment 2 · Eval (15%, Due Thu, Oct 1, 2026)
- **What You Build:** A calibrated image-and-text grader and a container-based benchmark suite for agents that generate data charts.
- **Layer & Root Limit:** Plane 2 (Checking & Safety) · **Bad Grader Score**
- **Study Brief & Deep Survey:** [Plain-Language Brief](mml/assignment-2-vlm-validator-and-harbor-evals.md) · [Deep Survey](deep-surveys/assignment-2-vlm-validator-and-harbor-evals.md)
- **Reference:** [GitHub Repo](https://github.com/cmu-agents/assignment-2) · Spec SHA-256: `e7b30362645f95550ec403e2833b48179796208173906aeddf86da7a347e9907`
- **Key Deliverables:**
  - Automated chart-grader calibration on a fixed image-and-text model (`Qwen/Qwen3-VL-30B-A3B-Instruct-FP8`), scored by balanced agreement (Matthews correlation coefficient) inside each error category and averaged equally across all categories so guessing the common label cannot game the score.
  - Five unfamiliar test tasks outside the training set targeting two known grader weakness categories, run across three fixed agents with at least 15 human-verified labels.
  - Five isolated container tasks in Harbor with deterministic checking scripts (inspecting the chart code and plotted numbers) and a verified reference solution that scores 1.0.
  - Grader stress tests modeled on fake charts, hardcoded values, unreadable labels, and wrong totals: build one broken submission the grader correctly rejects (score 0.0) and one genuinely broken submission that still passes the grader (score 1.0).

### Assignment 3 · Training (ScottyRL) (15%, Due Thu, Oct 29, 2026)
- **What You Build:** A trial-and-error training system on the Tinker API that compares single-try learning, group-compared learning, and parallel training with age-weighted updates.
- **Layer & Root Limit:** Plane 3 (Model Training) · **Narrow Tries**
- **Study Brief & Deep Survey:** Plain-Language Brief (`mml/assignment-3-scottyrl-sync-async-grpo.md`) · Deep Survey (`deep-surveys/assignment-3-scottyrl-sync-async-grpo.md`)
- **Reference:** [GitHub Repo](https://github.com/cmu-agents/assignment-3) · Spec SHA-256: `4cd525a37999d5e61b926ea5b0caaf29c3ccc81d1a63c2fb6f8d8e0555519920`
- **Key Deliverables:**
  - Exact word-piece sequence stitching across turns, loss masks so the model learns only from its own replies (never from environment messages), and group-averaged advantage scoring.
  - A synchronous training loop comparing single-try updates (1 try per task) against group-compared updates (2 and 8 tries per task) using small add-on weights on `Qwen/Qwen3.5-4B`.
  - A parallel training loop where workers generate multi-step attempts while the trainer updates weights at the same time—pausing via a fixed-size waiting queue so examples stay fresh—plus a controlled test comparing age-weighted updates against unweighted updates at a 4-step lag.
  - Multi-turn agent training across NumberSearch (written reasoning turned off for controlled tests) and TextCraft-Synth (written reasoning turned on, followed by exporting the trained weights to Hugging Face).

### Half-Semester Research Project (50%, Due Fri, Dec 4, 2026)
- **What You Build:** Teams of 2–4 investigate an open problem in AI agents across action loops, testing, model training, and human-agent teamwork.
- **Layer & Root Limit:** Planes 1–4 (All Layers) · **Late Signal**
- **Study Brief & Deep Survey:** [Plain-Language Brief](mml/human-ai-collaboration-emergent-protocols-and-reliability.md) · [Deep Survey](deep-surveys/human-ai-collaboration-emergent-protocols-and-reliability.md)
- **Reference:** [Course Assignments](https://www.cmu-agents.com/#/assignments) · Spec SHA-256: `8f438d73bdd49eb616a81ccb3f3e526784c2492412a16389daf8e830d8acc912`
- **Key Deliverables:**
  - Project Hours check-ins (5%, Thu, Nov 5 milestone)
  - Final Poster Presentation (15%, Tue, Dec 1 & Thu, Dec 3, 2026)
  - Final Research Report (30%, due Fri, Dec 4, 2026 at 11:59 PM)

## Complete Technical Lecture Schedule (23 Lectures)

| # | Code | Date | Lecture Title | Lecturer | Slides | Video | System Layer & Root Limit | Study Brief |
| ---: | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | `1a` | Tue, Aug 25 | **Course Overview: What Is an Agent?** | Graham Neubig & Daniel Fried | [Slides](https://www.cmu-agents.com/slides/lecture-01-agents.pdf) | [YouTube](https://www.youtube.com/watch?v=UwfjzyLnvMg&list=PLSN0qpDfUvTM&index=1) | Plane 1 · **No Hard Wall** | [Action Loops & Tool Protocols](mml/harness-loops-and-tool-protocols.md) |
| 2 | `1b` | Thu, Aug 27 | **Agent Capabilities 1: Tool Use** | Graham Neubig & Daniel Fried | [Slides](https://www.cmu-agents.com/slides/lecture-02-tool-use.pdf) | [YouTube](https://www.youtube.com/watch?v=jXChFB4JSyw&list=PLSN0qpDfUvTM&index=2) | Plane 1 · **No Hard Wall** | [Action Loops & Tool Protocols](mml/harness-loops-and-tool-protocols.md) |
| 3 | `2a` | Tue, Sep 1 | **Agent Capabilities 2: Context Management for Long-Context Agents** | Graham Neubig & Daniel Fried | [Slides](https://www.cmu-agents.com/slides/lecture-03-long-context.pdf) | [YouTube](https://www.youtube.com/watch?v=AiwCCvFW1uE&list=PLSN0qpDfUvTM&index=3) | Plane 1 · **Rework & Waiting** | [Context Economics & Compaction](mml/context-economics-and-compaction.md) |
| 4 | `2b` | Thu, Sep 3 | **Agent Capabilities 3: Skills and Memory** | Graham Neubig & Daniel Fried | [Slides](https://www.cmu-agents.com/slides/lecture-04-memory-and-skills.pdf) | [YouTube](https://www.youtube.com/watch?v=6zigF2a-2Pw&list=PLSN0qpDfUvTM&index=4) | Plane 1 · **Rework & Waiting** | [Skills, Memory & Grounded Planning](mml/skills-memory-and-grounded-planning.md) |
| 5 | `3a` | Tue, Sep 8 | **Agent Capabilities 4: Planning, Task Decomposition, and Multi-Agent Coordination** | Graham Neubig & Daniel Fried | [Slides](https://www.cmu-agents.com/slides/lecture-05-planning.pdf) | [YouTube](https://www.youtube.com/watch?v=S8v-dR4s29M&list=PLSN0qpDfUvTM&index=5) | Plane 1 · **Missing Facts** | [Skills, Memory & Grounded Planning](mml/skills-memory-and-grounded-planning.md) |
| 6 | `3b` | Thu, Sep 10 | **Domains 1: Coding Agents** | Graham Neubig & Daniel Fried | [Slides](https://www.cmu-agents.com/slides/lecture-06-coding-agents.pdf) | [YouTube](https://www.youtube.com/watch?v=1BWeH1oOM7k&list=PLSN0qpDfUvTM&index=6) | Plane 1 · **Rework & Waiting** | [Harness, Compaction & Chess A/B](mml/assignment-1-harness-compaction-and-chess-ab.md) |
| 7 | `4a` | Tue, Sep 15 | **Computer Use Agents** | JY Koh | [Slides](https://www.cmu-agents.com/slides/lecture-07-computer-use-agents.pdf) | [YouTube](https://www.youtube.com/watch?v=jwGluLrrqjQ&list=PLSN0qpDfUvTM&index=7) | Plane 1 · **No Hard Wall** | [Coding, Screen & Research Domains](mml/coding-gui-and-deep-research-domains.md) |
| 8 | `4b` | Thu, Sep 17 | **Training 1: Supervised Fine-Tuning (SFT)** | Yueqi Song | [Slides](https://www.cmu-agents.com/slides/lecture-08-sft.pdf) | [YouTube](https://www.youtube.com/watch?v=O3HSU0AoILc&list=PLSN0qpDfUvTM&index=8) | Plane 3 · **Narrow Tries** | [Imitation & Group Trial-and-Error](mml/trajectory-sft-and-group-rl.md) |
| 9 | `5a` | Tue, Sep 22 | **Training 2: Reinforcement Learning Basics** | Graham Neubig & Daniel Fried | [Slides](https://www.cmu-agents.com/slides/lecture-09-rl-basics.pdf) | [YouTube](https://www.youtube.com/watch?v=paAcPaaYZGM&list=PLSN0qpDfUvTM&index=9) | Plane 3 · **Narrow Tries** | [Imitation & Group Trial-and-Error](mml/trajectory-sft-and-group-rl.md) |
| 10 | `5b` | Thu, Sep 24 | **Domains 3: Deep Research Agents** | Akari Asai | [Slides](https://www.cmu-agents.com/slides/lecture-10-deep-research-agents.pdf) | [YouTube](https://www.youtube.com/watch?v=nKUBrXFQBUM&list=PLSN0qpDfUvTM&index=10) | Plane 2 · **Missing Facts** | [Coding, Screen & Research Domains](mml/coding-gui-and-deep-research-domains.md) |
| 11 | `6a` | Tue, Sep 29 | **Training 3: Advanced RL Algorithms** | Graham Neubig & Daniel Fried | [Slides](https://www.cmu-agents.com/slides/lecture-11-rl-advanced.pdf) | [YouTube](https://www.youtube.com/watch?v=jKx7_fOZRzg&list=PLSN0qpDfUvTM&index=11) | Plane 3 · **Narrow Tries** | ScottyRL Synchronous & Parallel Training (`mml/assignment-3-scottyrl-sync-async-grpo.md`) |
| 12 | `6b` | Thu, Oct 1 | **Training 4: RL Systems** | Apurva Gandhi | [Slides](https://www.cmu-agents.com/slides/lecture-12-rl-systems.pdf) | [YouTube](https://www.youtube.com/watch?v=dwR6NP9nI-8&list=PLSN0qpDfUvTM&index=12) | Plane 3 · **Rework & Waiting** | Exact Word-Piece Stitching & Parallel Training (`mml/tito-sequence-extension-and-async-rl.md`) |
| 13 | `7a` | Tue, Oct 6 | **Safety 1: Agent Safety** | Graham Neubig & Daniel Fried | [Slides](https://www.cmu-agents.com/slides/lecture-13-agent-safety.pdf) | [YouTube](https://www.youtube.com/watch?v=Mbonnq-PUGM&list=PLSN0qpDfUvTM&index=13) | Plane 2 · **No Hard Wall** | [Evals, Sandboxes & Monitoring](mml/agent-evals-sandboxing-and-monitoring.md) |
| 14 | `7b` | Thu, Oct 8 | **Frameworks 1: OpenHands** | Graham Neubig | [Slides](https://www.cmu-agents.com/slides/lecture-14-openhands.pdf) | [YouTube](https://www.youtube.com/watch?v=VAzZkT68h2Q&list=PLSN0qpDfUvTM&index=14) | Plane 1 · **No Hard Wall** | [Action Loops & Tool Protocols](mml/harness-loops-and-tool-protocols.md) |
| 15 | `9a` | Tue, Oct 20 | **Frameworks 2: Orchestration and Monitoring** | Graham Neubig & Daniel Fried | [Slides](https://www.cmu-agents.com/slides/lecture-15-orchestration-and-monitoring.pdf) | [YouTube](https://www.youtube.com/watch?v=qX8_ct9cqC0) | Plane 2 · **Bad Grader Score** | [Chart Grader & Harbor Evals](mml/assignment-2-vlm-validator-and-harbor-evals.md) |
| 16 | `9b` | Thu, Oct 22 | **Safety 2: Observability and Monitoring** | Eric Wallace | — | — | Plane 2 · **Missing Facts** | [Evals, Sandboxes & Monitoring](mml/agent-evals-sandboxing-and-monitoring.md) |
| 17 | `10a` | Tue, Oct 27 | **Agents and the Future of Work** | Zora Wang | [Slides](https://www.cmu-agents.com/slides/2026-10-27-zora-wang.pdf) | [YouTube](https://www.youtube.com/watch?v=rhj9AdsWDYM) | Plane 4 · **Bad Grader Score** | [Human-AI Teamwork & Reliability](mml/human-ai-collaboration-emergent-protocols-and-reliability.md) |
| 18 | `10b` | Thu, Oct 29 | **Interaction 1: Multi-Agent Interaction** | Saujas Vaduguru | [Slides](https://www.cmu-agents.com/slides/lecture-18-multi-agent-systems.pdf) | [YouTube](https://www.youtube.com/watch?v=t3zeTlQBt3Y) | Plane 4 · **Late Signal** | [Human-AI Teamwork & Reliability](mml/human-ai-collaboration-emergent-protocols-and-reliability.md) |
| 19 | `12a` | Tue, Nov 10 | **Interaction 2: Human-Agent Interaction** | Valerie Chen | [Slides](https://www.cmu-agents.com/slides/2026-11-10-valerie-chen.pdf) | [YouTube](https://www.youtube.com/watch?v=BpIVqnbSwuM) | Plane 4 · **Late Signal** | [Human-AI Teamwork & Reliability](mml/human-ai-collaboration-emergent-protocols-and-reliability.md) |
| 20 | `12b` | Thu, Nov 12 | **Search 1: Reranking and Critic Models** | Graham Neubig & Daniel Fried | [Slides](https://www.cmu-agents.com/slides/lecture-20-search-basics.pdf) | — | Plane 2 · **Bad Grader Score** | [Search, Frameworks & Trust](mml/trajectory-search-frameworks-and-trust.md) |
| 21 | `13a` | Tue, Nov 17 | **Search 2: Tree Search** | JY Koh | [Slides](https://www.cmu-agents.com/slides/2026-11-17-jy-koh.pdf) | [YouTube](https://www.youtube.com/watch?v=ynZna2zE-Dk) | Plane 2 · **Rework & Waiting** | [Search, Frameworks & Trust](mml/trajectory-search-frameworks-and-trust.md) |
| 22 | `13b` | Thu, Nov 19 | **How to Trust Your AI Agents** | Karthik Narasimhan | [Slides](https://www.cmu-agents.com/slides/2026-11-19-karthik-narasimhan.pdf) | [YouTube](https://www.youtube.com/watch?v=Npwta2MZFEk) | Plane 4 · **Late Signal** | [Human-AI Teamwork & Reliability](mml/human-ai-collaboration-emergent-protocols-and-reliability.md) |
| 23 | `14a` | Tue, Nov 24 | **Lessons in Building a Coding Agent** | Sasha Rush | — | — | Plane 1 · **No Hard Wall** | [Harness, Compaction & Chess A/B](mml/assignment-1-harness-compaction-and-chess-ab.md) |

## First-Principles Core Principles & Deep-Why Questions by Lecture

### L01 (`1a`, Tue, Aug 25) — Course Overview: What Is an Agent?
- **Module:** Introduction and Agent Capabilities · **Lecturer:** Graham Neubig & Daniel Fried · **Layer:** Plane 1 (Action Loop) · **Root Limit:** **No Hard Wall**
- **Core Principle:** An agent wraps a fixed text-prediction model inside a software loop that reads results and runs tools, letting you fix recurring tool and state errors in normal code before paying to retrain the model.
- **Deep Why:** Why should engineers fix recurring agent failures in the surrounding control code first instead of jumping straight to retraining the model's weights?

### L02 (`1b`, Thu, Aug 27) — Agent Capabilities 1: Tool Use
- **Module:** Introduction and Agent Capabilities · **Lecturer:** Graham Neubig & Daniel Fried · **Layer:** Plane 1 (Action Loop) · **Root Limit:** **No Hard Wall**
- **Core Principle:** Output formatting rules keep tool calls in valid structured text and isolated code runs can bundle several actions at once, yet valid syntax never proves an action is truthful or safe.
- **Deep Why:** Why do strict output formatting rules stop syntax crashes without guaranteeing that a tool call is safe or factually right?

### L03 (`2a`, Tue, Sep 1) — Agent Capabilities 2: Context Management for Long-Context Agents
- **Module:** Introduction and Agent Capabilities · **Lecturer:** Graham Neubig & Daniel Fried · **Layer:** Plane 1 (Action Loop) · **Root Limit:** **Rework & Waiting**
- **Core Principle:** On every new turn the model re-reads the entire conversation history, so keeping the opening text unchanged to reuse saved math—and shortening old turns—controls both wait time and dollar cost on long tasks.
- **Deep Why:** Why does editing a single word near the start of a prompt wipe out saved opening calculations and multiply wait time across a 50-turn task?

### L04 (`2b`, Thu, Sep 3) — Agent Capabilities 3: Skills and Memory
- **Module:** Introduction and Agent Capabilities · **Lecturer:** Graham Neubig & Daniel Fried · **Layer:** Plane 1 (Action Loop) · **Root Limit:** **Rework & Waiting**
- **Core Principle:** On-demand skill loading puts only a short index in the starting prompt and opens full manuals when needed, while stored task notes carry proven steps across sessions.
- **Deep Why:** Why does pasting every skill manual into the starting instructions hurt rule-following compared to loading one manual only when the task calls for it?

### L05 (`3a`, Tue, Sep 8) — Agent Capabilities 4: Planning, Task Decomposition, and Multi-Agent Coordination
- **Module:** Introduction and Agent Capabilities · **Lecturer:** Graham Neubig & Daniel Fried · **Layer:** Plane 1 (Action Loop) · **Root Limit:** **Missing Facts**
- **Core Principle:** Writing a step-by-step plan upfront saves work when sub-tasks are independent and predictable, whereas acting first to gather fresh facts beats rigid planning when the environment holds surprises.
- **Deep Why:** When does stopping to write a detailed plan save steps, and when does taking a quick action to inspect the real state finish faster?

### L06 (`3b`, Thu, Sep 10) — Domains 1: Coding Agents
- **Module:** Domains · **Lecturer:** Graham Neubig & Daniel Fried · **Layer:** Plane 1 (Action Loop) · **Root Limit:** **Rework & Waiting**
- **Core Principle:** Coding agents succeed or fail based on how quickly they locate the right files, how cleanly their file-editing commands apply changes, and how fast isolated test runs return exact error messages.
- **Deep Why:** Why do small changes to file-editing commands and terminal output formatting shift coding solve rates even when the underlying model stays identical?
- **Milestone:** Assignment 1 due Mon, Sep 14: Harness

### L07 (`4a`, Tue, Sep 15) — Computer Use Agents
- **Module:** Domains · **Lecturer:** JY Koh · **Layer:** Plane 1 (Action Loop) · **Root Limit:** **No Hard Wall**
- **Core Principle:** Desktop and web agents translate screen images and hidden app element trees into mouse clicks and keystrokes, where a single misplaced click can derail a long sequence of steps.
- **Deep Why:** Why do hidden app element trees and visual pixel coordinates fail in opposite ways on real desktop and web software?

### L08 (`4b`, Thu, Sep 17) — Training 1: Supervised Fine-Tuning (SFT)
- **Module:** Training Methods · **Lecturer:** Yueqi Song · **Layer:** Plane 3 (Model Training) · **Root Limit:** **Narrow Tries**
- **Core Principle:** Training a model by copying verified multi-step transcripts teaches tool formatting quickly, yet pure imitation leaves the model unsure how to recover once a real task goes off the recorded path.
- **Deep Why:** Why does copying successful example runs teach basic tool formatting fast while still leaving an agent stuck whenever a live run hits an unexpected error?

### L09 (`5a`, Tue, Sep 22) — Training 2: Reinforcement Learning Basics
- **Module:** Training Methods · **Lecturer:** Graham Neubig & Daniel Fried · **Layer:** Plane 3 (Model Training) · **Root Limit:** **Narrow Tries**
- **Core Principle:** Trial-and-error learning lets an agent improve from its own attempts using pass-or-fail scores, and subtracting the average score of several tries on the same task removes noise caused by easy versus hard tasks.
- **Deep Why:** Why does comparing a group of attempts against their own average produce a cleaner training signal from sparse pass-or-fail scores than updating from one attempt at a time?

### L10 (`5b`, Thu, Sep 24) — Domains 3: Deep Research Agents
- **Module:** Domains · **Lecturer:** Akari Asai · **Layer:** Plane 2 (Checking & Safety) · **Root Limit:** **Missing Facts**
- **Core Principle:** Research agents must plan search queries, read primary documents, and check every citation so long reports stay grounded in real sources rather than plausible guesses.
- **Deep Why:** Why do open-ended research reports need changing, evidence-backed grading criteria instead of simple exact-match answer keys?

### L11 (`6a`, Tue, Sep 29) — Training 3: Advanced RL Algorithms
- **Module:** Training Methods · **Lecturer:** Graham Neubig & Daniel Fried · **Layer:** Plane 3 (Model Training) · **Root Limit:** **Narrow Tries**
- **Core Principle:** Stable trial-and-error training must handle groups where every try gets the same score, correct for examples generated by older model weights, and keep the model from collapsing onto one narrow habit across long runs.
- **Deep Why:** Why can a normal-looking average probability ratio between old and new model weights hide extreme outlier steps that break multi-turn training?

### L12 (`6b`, Thu, Oct 1) — Training 4: RL Systems
- **Module:** Training Methods · **Lecturer:** Apurva Gandhi · **Layer:** Plane 3 (Model Training) · **Root Limit:** **Rework & Waiting**
- **Core Principle:** Keeping exact word-piece number IDs from generation straight into training and running parallel attempt queues keeps graphics chips busy while preventing silent probability mismatches across turns.
- **Deep Why:** Why does converting a chat transcript back to plain text and re-splitting it into word pieces between generation and training create silent math errors that corrupt weight updates?
- **Milestone:** Assignment 2 due: Eval

### L13 (`7a`, Tue, Oct 6) — Safety 1: Agent Safety
- **Module:** Agent Safety · **Lecturer:** Graham Neubig & Daniel Fried · **Layer:** Plane 2 (Checking & Safety) · **Root Limit:** **No Hard Wall**
- **Core Principle:** Written prompt rules alone cannot stop hidden instructions planted inside untrusted web pages or files, so untrusted input must stay separated from powerful tools by strict software isolation.
- **Deep Why:** Why do written warnings in the starting instructions fail to stop hidden attacks whenever an agent reads untrusted web or file content?

### L14 (`7b`, Thu, Oct 8) — Frameworks 1: OpenHands
- **Module:** Agent Frameworks · **Lecturer:** Graham Neubig · **Layer:** Plane 1 (Action Loop) · **Root Limit:** **No Hard Wall**
- **Core Principle:** OpenHands separates its structured event-log loop from isolated container environments so teams can inspect, replay, and supervise coding runs deterministically.
- **Deep Why:** Why does recording every agent action and observation as a typed event log make debugging, replay, and permission checks easier than reading plain text logs?

### L15 (`9a`, Tue, Oct 20) — Frameworks 2: Orchestration and Monitoring
- **Module:** Agent Frameworks · **Lecturer:** Graham Neubig & Daniel Fried · **Layer:** Plane 2 (Checking & Safety) · **Root Limit:** **Bad Grader Score**
- **Core Principle:** Predictable multi-step pipelines belong in fixed code workflows, open-ended tasks need monitored agent loops, and step-by-step trace logs catch regressions that overall average scores hide.
- **Deep Why:** Why can two agent versions earn the exact same average benchmark score while hiding opposite failure bugs inside their step-by-step logs?

### L16 (`9b`, Thu, Oct 22) — Safety 2: Observability and Monitoring
- **Module:** Frameworks and Safety · **Lecturer:** Eric Wallace · **Layer:** Plane 2 (Checking & Safety) · **Root Limit:** **Missing Facts**
- **Core Principle:** Live monitoring watches tool calls, unusual patterns, and permission boundaries as runs happen so silent misbehavior is stopped before it causes permanent harm.
- **Deep Why:** Why is reviewing logs after a run finishes too slow for agents with high-privilege tools unless paired with live monitors and hard isolation?
- **Video Note:** Guest lecture recording not posted publicly.

### L17 (`10a`, Tue, Oct 27) — Agents and the Future of Work
- **Module:** Interaction · **Lecturer:** Zora Wang · **Layer:** Plane 4 (Human Teamwork) · **Root Limit:** **Bad Grader Score**
- **Core Principle:** Clean lab benchmarks overstate workplace readiness because real jobs involve unspoken context, handoffs across teammates, and judgment calls that isolated single-turn tests leave out.
- **Deep Why:** Why do high scores on isolated coding benchmarks still leave a wide gap on real-world paid work?

### L18 (`10b`, Thu, Oct 29) — Interaction 1: Multi-Agent Interaction
- **Module:** Interaction · **Lecturer:** Saujas Vaduguru · **Layer:** Plane 4 (Human Teamwork) · **Root Limit:** **Late Signal**
- **Core Principle:** Multiple agents improve outcomes only when they share verified state and honest uncertainty; ungrounded back-and-forth debate lets confident wrong answers outvote quiet facts.
- **Deep Why:** Why can adding more debating agents lower factual accuracy unless the interaction rules reward honest uncertainty over confident persuasion?
- **Milestone:** Assignment 3 due: Training

### L19 (`12a`, Tue, Nov 10) — Interaction 2: Human-Agent Interaction
- **Module:** Interaction · **Lecturer:** Valerie Chen · **Layer:** Plane 4 (Human Teamwork) · **Root Limit:** **Late Signal**
- **Core Principle:** Finishing a task in one silent pass is not collaboration: agents that ask clarifying questions early and keep people involved preserve human understanding instead of dumping unreadable changes.
- **Deep Why:** Why can full one-shot coding automation finish a single ticket faster while slowing down a team's long-term ability to maintain its codebase?

### L20 (`12b`, Thu, Nov 12) — Search 1: Reranking and Critic Models
- **Module:** Search and Inference · **Lecturer:** Graham Neubig & Daniel Fried · **Layer:** Plane 2 (Checking & Safety) · **Root Limit:** **Bad Grader Score**
- **Core Principle:** Generating many candidate attempts raises the chance that at least one is right, yet an imperfect automated grader caps final accuracy unless candidates are filtered and verified more reliably.
- **Deep Why:** Why does drawing 64 candidate attempts stop improving far below the true 64-try solve rate whenever the automated grader has even a small false-approval rate?
- **Video Note:** Slides hosted on cmu-agents.com; video hosted on Graham Neubig's channel.

### L21 (`13a`, Tue, Nov 17) — Search 2: Tree Search
- **Module:** Search and Inference · **Lecturer:** JY Koh · **Layer:** Plane 2 (Checking & Safety) · **Root Limit:** **Rework & Waiting**
- **Core Principle:** Branching search and environment simulators cut wasted trial runs by restarting from saved mid-task states, but only when the environment supports cheap snapshots or offline testing.
- **Deep Why:** Why does branching tree search beat starting over from scratch inside reversible test containers yet fail on irreversible live web or payment actions?

### L22 (`13b`, Thu, Nov 19) — How to Trust Your AI Agents
- **Module:** Advanced Topics · **Lecturer:** Karthik Narasimhan · **Layer:** Plane 4 (Human Teamwork) · **Root Limit:** **Late Signal**
- **Core Principle:** Because generating output is cheap and human checking is slow, trustworthy agents earn calibrated human reliance through strict tests, stated limits, and attached proof.
- **Deep Why:** Why does earning proper human trust require showing an agent's uncertainty and verification proof instead of making its answers sound more polished?

### L23 (`14a`, Tue, Nov 24) — Lessons in Building a Coding Agent
- **Module:** Advanced Topics · **Lecturer:** Sasha Rush · **Layer:** Plane 1 (Action Loop) · **Root Limit:** **No Hard Wall**
- **Core Principle:** Shipping a dependable coding agent comes down to strict tool boundaries, controlled prompt budgets, fast edit-and-test cycles, and honest recovery when tools fail.
- **Deep Why:** Which simple control-loop rules keep a production coding agent dependable even as underlying language models change from month to month?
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
