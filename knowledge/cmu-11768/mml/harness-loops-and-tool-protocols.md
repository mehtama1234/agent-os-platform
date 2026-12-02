# Why wrap a language model in a typed tool loop before retraining its weights?

> **Status:** `draft_awaiting_meaning_review` · `claims_allowed: false` · **Everyday words:** loop, slot, error, retry, check

## Layer 1 — Everyday Puzzle & Plain Answer
**Puzzle:** How do you let a text writer press real computer buttons without crashing on typos or waiting weeks to retrain?

Wrap the writer in an outer loop with a shaped output slot so only valid button commands pass through. When a command still fails, hand the error note back so the writer can retry right away. Just remember a neat slot checks shape only, never whether the button choice is safe.

## 5-Rung Why-Ladder (Fundamental Limit: `boundary_constraint`)
1. **What changed:** Agents wrap frozen language models in a ReAct loop with typed tool schemas, pushdown-automaton grammar masks, recoverable error observations, and sandboxed code-as-action turns.
2. **Why it helps:** Grammar masks block syntax-breaking tokens mid-generation, returning bad tool calls as text observations lets the model self-correct instead of crashing, and code execution composes several actions in one turn.
3. **Why that matters:** It enforces the hard boundary_constraint between free-form text and typed external systems while delivering instant error recovery without waiting weeks for model retraining.
4. **Simple picture:** A bank teller window with a slot cut strictly to fit valid deposit slips: a crumpled napkin cannot enter, and if a line is blank the clerk hands it back with a sticky note instead of locking the vault.
5. **What would disprove it:** If unconstrained free-text tool calls parsed with 0% syntax errors and zero wrong arguments, or if strict JSON grammar masking alone prevented unauthorized destructive actions, typed harnesses and separate permission checks would be unnecessary.

## Layer 2 — Familiar Example, Break Point & Transfer Check
- **Familiar situation:** An online tax form that blocks letters inside a numeric box and highlights missing fields for a quick retry instead of deleting your entire return.
- **Where the analogy breaks:** A web form checks whole fields after you submit them, whereas token-level grammar masking tracks nested syntax stacks on every partial subword token because one token can span multiple grammar symbols.
- **Boundary / counterexample:** Grammar masks guarantee form only—never factual truth, safe permissions, or optimal tool choice—so destructive tools still require sandboxing and authorization.
- **Transfer puzzle:** A platform team locks its database agent to a strict JSON schema so SQL tool calls never fail to parse, then removes human approval on DELETE operations. *Why does strict schema locking fail to make DELETE safe, and what two guards are still missing?*
  - *Strong answer:* Explains that schema constraints guarantee syntactic form only—not intent, truth, or authorization—and adds least-privilege read/write separation plus a runtime approval/sandbox gate.
  - *Common misconception:* Assumes strict JSON schema enforcement guarantees safe and correct tool execution.

## Layer 3 — Technical Names & Provenance
- **Technical names:** **ReAct Agent Harness** (Outer observe-think-act loop around a frozen model), **PDA Constrained Decoding** (Token-level output slot blocking syntax-breaking tokens), **Programmatic Tool Calling (CodeAct)** (Using sandboxed code scripts to compose multiple tool actions in one turn)
- **Source:** `research/deep-surveys/harness-loops-and-tool-protocols.md` (SHA-256: `5fa5577888e3ccc3…`)
- **What proof does not establish:** Grammar masks guarantee form only—never factual truth, safe permissions, or optimal tool choice—so destructive tools still require sandboxing and authorization.
