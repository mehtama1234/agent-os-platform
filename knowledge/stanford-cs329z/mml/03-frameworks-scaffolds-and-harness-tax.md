# Why can the exact same AI model succeed in one wrapper and stumble in another?

> **Status:** `draft_awaiting_meaning_review` · `claims_allowed: false` · **Everyday words:** wrapper, turns, wait, state, reset

## Layer 1 — Everyday Puzzle & Plain Answer
**Puzzle:** Why can the exact same AI model finish a coding task cleanly inside one wrapper yet stall or fail inside another?

Every wrapper controls how many turns an assistant must wait through and whether its workspace state survives between actions. A heavy wrapper that forces one tiny call per turn, resets the shell each step, or hides errors adds a steep tax in time and mistakes. Letting the helper run compact code actions in a persistent workspace with clear retries cuts wasted turns. The answer changes on simple one-step tasks where no workspace state or multi-turn waiting exists.

## 5-Rung Why-Ladder (Fundamental Limit: **Rework & Waiting**)
1. **What changed:** Modern agent harnesses replace rigid one-call-at-a-time JSON wrappers and stateless subprocess resets. They use purpose-built Agent-Computer Interfaces (SWE-agent), runnable Python code actions (CodeAct), persistent shell sessions with stuck-loop detectors (OpenHands), minimalist toolsets (Pi), and durable workflow runners (Temporal).
2. **Why it helps:** Combining several operations inside one runnable code action cuts sequential model round-trips. Keeping a persistent terminal avoids setting up folders and environment variables again after every command. Durable activity queues also recover from flaky API errors without restarting the whole run from step zero.
3. **Why that matters:** Every extra round-trip, stateless reset, and unbatched hop burns wall-clock wait time, token movement, and failure budget. This creates a measurable 'harness tax' that can matter more than upgrading the underlying model.
4. **Simple picture:** A carpenter who walks back to the truck and unpacks the toolbox after every single nail finishes far later and makes more errors. Wearing a light tool belt at a steady workbench avoids all that wasted motion.
5. **What would disprove it:** Run the exact same base model on identical multi-step repository tasks using two harnesses: a stateless one-JSON-call-per-turn wrapper and a persistent CodeAct or ACI harness. If turn count, wall-clock latency, and pass rate are statistically identical, the harness-tax mechanism is false.

## Layer 2 — Real-World Example, Break Point & Transfer Check
- **Real-world example:** A developer runs a short script inside an open terminal with saved state instead of starting a brand-new container for every single shell command. Each step reuses the same working directory and cached build files.
- **Where a Simple Mental Model Breaks Down:** A local script runs predictably within fixed user permissions. Giving a language model arbitrary runnable code actions or a permission-free minimalist harness (such as Pi) widens the blast radius if the model emits a destructive command without sandboxing.
- **Boundary / counterexample:** Minimalist, permission-free harnesses (such as Pi) cut token and latency overhead. However, they lack sandboxing and approval gates, making them unsafe for untrusted inputs or multi-tenant production systems.
- **Transfer puzzle:** A DevOps team wraps a frontier model in a custom framework with 45 narrow JSON tools. It spawns a fresh stateless shell container on every single command and has no stuck-loop detector or durable retry queue. *Predict three operational failures this harness will suffer on a 30-minute incident-response task, and name the design changes that remove them.*
  - *Strong answer:* Predicts high turn latency and tool confusion from 45 JSON schemas, repeated setup work from stateless container resets, and lost progress from infinite retry loops or brief API crashes. Prescribes a minimal stateful sandboxed ACI or CodeAct interface, a stuck-loop detector, and durable activity execution.
  - *Common misconception:* Assumes swapping in a smarter base model will fix the timeouts and repeated setup steps without changing the harness.

## Layer 3 — Technical Names & Provenance
- **Technical names:** **Harness Tax** (the drop in speed and success caused by a clumsy wrapper around the same model). **Agent-Computer Interface (ACI)** (purpose-built commands and file views shaped for how an AI navigates code). **CodeAct** (letting the assistant write runnable code to combine several steps in one turn). **Durable Execution (Temporal)** (saving each completed step so a crash retries only the broken piece instead of resetting). **Declarative Signatures (DSPy)** (stating the input and output contract instead of hand-coding fragile prompt strings).
- **Source:** `knowledge/stanford-cs329z/research/deep-surveys/03-frameworks-scaffolds-and-harness-tax.md` (SHA-256: `01f1a8dc5ab6d243…`)
- **What proof does not establish:** The inspected slide digests cite Arena AI's harness-tax chart and Meta-Harness visually without listing exact per-model percentage gaps in text. Exact numeric gaps for those slides are therefore omitted.
