# Why wrap a language model in a typed tool loop before retraining its weights?

> **Status:** Draft awaiting human meaning review · Claims not yet approved · **Everyday words:** loop, slot, error, retry, check

## Layer 1 — Everyday Puzzle & Plain Answer
**Puzzle:** How do you let a text writer press real computer buttons without crashing on typos or waiting weeks to retrain?

Wrap the writer in an outer loop with a shaped output slot so only valid button commands pass through. When a command still fails, hand the error note back so the writer can retry right away. Just remember a neat slot checks shape only, never whether the button choice is safe.

**Answer-changing condition:** If a model produces only plain human-facing prose with zero external tool calls, an outer tool loop and output-shape checker add no value.

## 5-Rung Why-Ladder (Fundamental Limit: **No Hard Wall**)
1. **What changed:** Agents wrap frozen language models in an observe-think-act loop with strict tool input templates, step-by-step grammar rule masks that block invalid characters as each token is chosen, recoverable error messages fed back as observations, and sandboxed code-as-action turns.
2. **Why it helps:** Grammar masks block syntax-breaking tokens mid-generation. Returning bad tool calls as text observations lets the model self-correct instead of crashing. Running short sandboxed scripts combines several tool actions in one turn.
3. **Why that matters:** It enforces the **No Hard Wall** boundary between free-form text and strict external programs while delivering instant error recovery without waiting weeks for model retraining.
4. **Simple picture:** A bank teller window has a slot cut strictly to fit valid deposit slips: a crumpled napkin cannot enter, and if a line is blank the clerk hands it back with a note instead of locking the vault.
5. **What would disprove it:** If unconstrained free-text tool calls parsed with 0% syntax errors and zero wrong arguments, or if strict structured-output masking alone prevented unauthorized destructive actions, typed harnesses and separate permission checks would be unnecessary.

## Layer 2 — Real-World Example, Break Point & Transfer Check
- **Real-world example:** An online tax form blocks letters inside a numeric box and highlights missing fields for a quick retry instead of deleting your entire return.
- **Where a Simple Mental Model Breaks Down:** A web form checks whole fields after you submit them, whereas token-level grammar masking tracks nested syntax stacks on every partial word piece because one token can span multiple grammar symbols.
- **Boundary / counterexample:** Grammar masks guarantee valid format only—never factual truth, safe permissions, or smart tool choice—so destructive tools still require containers and authorization checks.
- **Transfer puzzle:** A platform team locks its database agent to a strict structured-output schema so SQL tool calls never fail to parse, then removes human approval on DELETE operations. *Why does strict schema locking fail to make DELETE safe, and what two guards are still missing?*
  - *Strong answer:* Explains that schema constraints guarantee syntactic form only—not intent, truth, or authorization—and adds separate read-only versus write permissions plus a live approval or sandbox gate.
  - *Common misconception:* Assumes strict structured-output enforcement guarantees safe and correct tool execution.

## Layer 3 — Plain Technical Map & Provenance
- **Core mechanisms:** **Observe-Think-Act Agent Harness** (An outer control loop around a frozen language model that executes tool calls and returns results), **Step-by-Step Grammar Masking** (A token-level output slot tracking nested syntax rules to block format-breaking tokens during generation), **Scripted Action Batching** (Using sandboxed code scripts to compose multiple tool actions in one turn)
- **Source:** `research/deep-surveys/harness-loops-and-tool-protocols.md` (SHA-256: `5fa5577888e3ccc3…`)
- **What proof does not establish:** Grammar masks guarantee form only—never factual truth, safe permissions, or smart tool choice—so destructive tools still require sandboxing and authorization.
