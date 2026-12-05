# stanford-cs329z — Why can the exact same AI model succeed in one wrapper and stumble in another?

# Deep Survey 03: Frameworks, Scaffolds, and the Harness Tax

- **Course Anchor:** Stanford CS329Z (Fall 2026) — Lecture 5 (`knowledge/stanford-cs329z/slides-digests/lecture05.md`, Digest SHA-256 `36752a523dbf6acdc33cd0d722658101c27c97706b993615b355df31dcdbe0b5`), Lecture 6 (`lecture06.md`, Slides 31–54, 76–83, Digest SHA-256 `1b3c270673075443ff20dd12735be8f7976cd0dc76d66517da57a3cffbaa74d4`).
- **Pinned arXiv Papers:**
  - `2310.03714` — Khattab et al., *DSPy: Compiling Declarative Language Model Calls into Self-Improving Pipelines* (Abstract SHA-256 `5c20abe7c967b70bb2a60d4a1b1fc70d69af4e79caafa5cdd95ce1f26024a6d7`)
  - `2402.01030` — Wang et al., *Executable Code Actions Elicit Better LLM Agents* (Abstract SHA-256 `7e053453816217e97c5909f22f49b67c2a007b69d1148761e0a83017200f035e`)
  - `2405.15793` — Yang et al., *SWE-agent: Agent-Computer Interfaces Enable Automated Software Engineering* (Abstract SHA-256 `ea972f3764419aa209152b1bb8ba9b7d2688da1cb009cbdd4aa62664c263911a`)
  - `2407.16741` — Wang et al., *OpenHands: An Open Platform for AI Software Developers as Generalist Agents* (Abstract SHA-256 `cb94bd5d52d4abf7ff8511a64ac49d4699c795baa0446cd47e2b79616cc10408`)
- **Fundamental Limit:** `waiting_or_movement`
- **Inspection Scope:** `selected_sections_read`

---

## 1. What It Means to "Engineer" Agents

CS329Z Lecture 5 frames AI system engineering around **three pillars**: **Data** (training examples, rollouts, demonstrations, feedback), **System/Model** (LLM, compound workflow, or agent harness), and **Evaluation + Metric** (pass rate, exact match, LLM judge, cost, latency) (`lecture05.md` Slides 10–12). Frameworks sit across the agency spectrum (`lecture05.md` Slides 14–18):
- **Declarative Program Frameworks (`DSPy`, `2310.03714`):** Separate *what* a step must do (**Signatures**: typed input/output contracts), *how* it executes (**Modules**: `Predict`, `ChainOfThought`, `BestOfN`, `ReAct`), and how prompts or weights improve against a metric (**Optimizers**). Compiled DSPy programs outperform standard few-shot prompting by **>25%** on GPT-3.5 and **>65%** on Llama2-13b-chat, allowing 770M T5 and Llama2-13b-chat to compete with expert prompt chains on GPT-3.5.
- **Graph State Machines (`LangGraph`, `lecture05.md` Slides 53–76):** Model a workflow or agent over a shared **State** object mutated by **Nodes** (functions) connected by deterministic or conditional **Edges** from `Start` to `End`.

---

## 2. Action Form Factors and Plan-Then-Execute Compilation

How an agent expresses actions directly governs how many sequential round-trips it must wait through:
- **Agent-Computer Interface (`SWE-agent`, `2405.15793`):** Just as human developers rely on IDEs rather than raw syscalls, LM agents need purpose-built interfaces for navigating repositories, editing code, and running tests. Designing a tailored ACI lifted SWE-agent to **12.5% pass@1 on SWE-bench** and **87.7% on HumanEvalFix**, far exceeding non-interactive LMs.
- **Executable Code Actions (`CodeAct`, `2402.01030`):** Rigid JSON tool calls force one action per turn and prevent composing tools with loops or variables. Replacing JSON actions with executable Python code inside an interpreter gives up to **+20% higher success rate** across 17 LLMs while finishing tasks in fewer turns (`lecture06.md` Slides 43–46).
- **Decoupled Planning (`ReWOO` & `LLMCompiler`, `lecture06.md` Slides 47–52):** Instead of waiting for an LLM decode round-trip between every single tool call, ReWOO (`arxiv:2305.18323`) plans a dependency graph upfront to save tokens, and LLMCompiler (`arxiv:2312.04511`) adds **parallel tool execution** and **dynamic replanning**—a pattern now echoed by native parallel tool calling.

---

## 3. Open-Source Agent Harnesses and the "Harness Tax"

An **agent harness** packages the model's tools, state/history representation, context manager, and execution sandbox. CS329Z Lecture 5 (`lecture05.md` Slides 81–88) and Lecture 6 (`lecture06.md` Slides 76–83) compare four real-world harnesses to expose how design choices trade off latency, token overhead, and safety:

| Harness | Tool Surface | History & Context | Execution Environment | Built-in Guards |
|---------|--------------|-------------------|-----------------------|-----------------|
| **Mini SWE-Agent** | Bash only | Linear append-only message list | Stateless `subprocess.run` per step | Minimal |
| **OpenHands (`2407.16741`)** | Code, CLI, browser, multi-agent | Append-only JSON event log on disk; rebuilt per LLM call | Persistent `tmux` session (keeps `cd`, env vars, virtualenvs) | Stuck-loop detector halts after 4 identical action/result repeats |
| **Pi Agent** | 4 tools (`read`, `write`, `edit`, `bash`); <1,000-token system prompt | Tree-structured history (branchable); event log + progressive disclosure via skill files + compaction | Inherits launch process permissions | None (no permission popups, no plan mode, no sub-agents) |
| **OpenClaw** | Long-lived single-process gateway across chat channels | Markdown identity files (`AGENTS.md`, `SOUL.md`, `MEMORY.md`); 3 AM nightly consolidation | 30-min scheduled heartbeat (`NO_REPLY` when idle) | Scheduled silence/gateway control |

### The Harness Tax
Arena AI's empirical analysis (`lecture05.md` Slide 86, `coding-agents-harness-tax`) shows that **the exact same frontier model performs dramatically differently depending on its harness**—a phenomenon dubbed the **harness tax**, motivating automated harness search (`Meta-Harness`, `arxiv:2603.28052`; `lecture05.md` Slides 87–88). Every extra abstraction layer, bloated tool list, stateless shell reset, or serial JSON wrapper adds waiting time, token movement, and failure surface.

---

## 4. Production Orchestration, Durability, and Observability

Because autonomous agents run over long horizons (`lecture05.md` Slides 92–122), CS329Z stresses importing battle-tested distributed-systems practices:
- **Durable Execution (`Temporal`, `lecture05.md` Slides 95–117):** Separate flaky **Activities** (LLM calls, external API calls) from deterministic **Workflows** backed by persisted execution history, task queues, and automatic retry/backoff policies so crashes never lose multi-minute progress.
- **Observability & Telemetry (`MLflow`, `LangSmith`, `LangFuse`, `lecture05.md` Slides 118–125):** Trace every model call, tool call, state mutation, and error; enforce explicit timeouts, retry caps, and execution budgets.
- **Anti-Abstraction Discipline (`lecture05.md` Slides 124–130):** Start with the simplest workflow or minimal harness, inspect raw execution traces, and validate every added abstraction against a **custom domain eval** rather than generic public coding leaderboards.

### What the Inspected Evidence Does Not Establish
- The inspected CS329Z slide digests reference Arena AI's harness-tax figure and Meta-Harness (`2603.28052`) visually without tabulating exact per-model percentage deltas in the extracted text; those exact numbers are therefore not claimed here.
- Minimalist harnesses like Pi trade away permission gates and sandboxing for low overhead, which is unsafe in untrusted multi-tenant production environments.

---

# Why can the exact same AI model succeed in one wrapper and stumble in another?

> **Status:** `draft_awaiting_meaning_review` · `claims_allowed: false` · **Everyday words:** wrapper, turns, wait, state, reset

## Layer 1 — Everyday Puzzle & Plain Answer
**Puzzle:** Why can the exact same AI model finish a coding task cleanly inside one wrapper yet stall or fail inside another?

Every wrapper controls how many turns an assistant must wait through and whether its workspace state survives between actions. A heavy wrapper that forces one tiny call per turn, resets the shell each step, or hides errors adds a steep tax in time and mistakes. Letting the helper run compact code actions in a persistent workspace with clear retries cuts wasted turns. The answer changes on simple one-step tasks where no workspace state or multi-turn waiting exists.

## 5-Rung Why-Ladder (Fundamental Limit: `waiting_or_movement`)
1. **What changed:** Modern agent harnesses replace rigid one-call-at-a-time JSON wrappers and stateless subprocess resets with purpose-built Agent-Computer Interfaces (SWE-agent), executable Python code actions (CodeAct), persistent shell sessions and stuck-loop detectors (OpenHands), minimalist toolsets (Pi), and durable workflow orchestration (Temporal).
2. **Why it helps:** Composing multiple operations inside one executable code action cuts sequential LLM decode round-trips, keeping a persistent terminal avoids re-establishing directories and environment variables after every command, and durable activity queues recover from flaky API failures without restarting the entire trajectory from step zero.
3. **Why that matters:** Every extra round-trip, stateless reset, and unbatched orchestration hop consumes wall-clock latency, token movement, and failure budget—creating a measurable 'harness tax' that can outweigh upgrading the underlying model.
4. **Simple picture:** A carpenter who must walk back to the truck and unpack the toolbox after driving every single nail finishes far later and makes more errors than one wearing a light tool belt with a steady workbench.
5. **What would disprove it:** Run the exact same base model on identical multi-step repository tasks across a stateless one-JSON-call-per-turn wrapper and a persistent CodeAct/ACI harness; if turn count, wall-clock latency, and pass rate are statistically identical, the harness-tax mechanism is false.

## Layer 2 — Familiar Example, Break Point & Transfer Check
- **Familiar situation:** Editing a large spreadsheet by emailing a clerk one cell change at a time and reopening the file after each email, versus running a short formula script inside an open workbook with autosave.
- **Where the analogy breaks:** A spreadsheet script runs deterministically with fixed safety bounds, whereas giving an LLM arbitrary executable code actions or a permission-free minimalist harness (like Pi) expands the blast radius if the model emits a destructive command without sandboxing.
- **Boundary / counterexample:** Minimalist, permission-free harnesses (like Pi) minimize token and latency overhead but lack sandboxing and approval gates, making them unsafe for untrusted inputs or multi-tenant production systems.
- **Transfer puzzle:** A DevOps team wraps a frontier model in a custom agent framework that exposes 45 narrow JSON tools, spawns a fresh stateless shell container on every single command, and has no stuck-loop detector or durable retry queue. *Predict three operational failures this harness will suffer on a 30-minute incident-response task, and name the design changes that remove them.*
  - *Strong answer:* Predicts high turn latency/tool confusion from 45 JSON schemas, repeated setup work from stateless container resets, and wasted budget/lost progress from infinite retry loops or transient API crashes; prescribes a minimal stateful sandboxed ACI/CodeAct interface, a stuck-loop detector, and durable activity execution.
  - *Common misconception:* Assumes swapping in a smarter base model will fix the timeouts and repeated setup steps without changing the harness.

## Layer 3 — Technical Names & Provenance
- **Technical names:** **Harness Tax** (the drop in speed and success caused by a clumsy wrapper around the same model), **Agent-Computer Interface (ACI)** (purpose-built commands and file views shaped for how an AI navigates code), **CodeAct** (letting the assistant write runnable code to combine several steps in one turn), **Durable Execution (Temporal)** (saving each completed step so a crash retries only the broken piece instead of resetting), **Declarative Signatures (DSPy)** (stating the input and output contract instead of hand-coding fragile prompt strings)
- **Source:** `knowledge/stanford-cs329z/research/deep-surveys/03-frameworks-scaffolds-and-harness-tax.md` (SHA-256: `01f1a8dc5ab6d243…`)
- **What proof does not establish:** The inspected slide digests cite Arena AI's harness-tax chart and Meta-Harness visually without tabulating exact per-model percentage gaps in text; exact numeric gaps for those slides are therefore omitted.
