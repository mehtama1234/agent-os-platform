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
