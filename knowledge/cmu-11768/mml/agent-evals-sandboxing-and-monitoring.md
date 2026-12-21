# Why do rubber-stamp judges score high accuracy and prompt rules fail to contain agents?

> **Status:** Draft awaiting human meaning review · Claims not yet approved · **Everyday words:** fence, keys, watch, rare, blind

## Layer 1 — Everyday Puzzle & Plain Answer
**Puzzle:** Why can a blind agent judge get eighty percent accuracy, and why is a "be careful" prompt never a real security fence?

When failures are rare, a blind judge that stamps "good" on every run earns high accuracy while missing every bug. Only a balanced hit-and-miss score exposes that trick. Likewise, written safety rules fade or get bypassed during long runs. Real safety needs a physical fence, minimal keys, and an active watch layer.

**Answer-changing condition:** If failures occur in half of all runs and the agent has only read-only access with zero irreversible actions, simple pass-rate counts and lightweight prompts carry far less risk.

## 5-Rung Why-Ladder (Fundamental Limit: **No Hard Wall**)
1. **What changed:** Evaluation moved from raw accuracy to a balanced hit-and-miss correlation score across error types over full runs (excluding final termination labels that leak the answer). Safety moved outside prompts into disposable operating-system containers, narrow credential gateways, and live tool-call monitors.
2. **Why it helps:** A balanced hit-and-miss correlation score gives constant rubber-stamp judges a score of `0.000` no matter how rare failures are. Outside the prompt, containers, narrow gateways, and live monitors physically block unsafe commands even when the model is tricked or forgets a rule.
3. **Why that matters:** It fixes the **No Hard Wall** limit around irreversible side effects while stopping uncalibrated judges from hiding silent agent failures.
4. **Simple picture:** A parking garage gives an attendant a speed-limited valet key that cannot open the trunk instead of a sticky note asking them to drive slowly, and tests a smoke alarm with real smoke instead of counting 99 quiet days as 99% accuracy.
5. **What would disprove it:** If raw accuracy cleanly separated constant rubber-stamp judges from sharp error detectors on imbalanced runs, and if system-prompt rules alone achieved 0% violation rates under prompt injection and history summarization, balanced correlation scores and hard containers would be unnecessary.

## Layer 2 — Real-World Example, Break Point & Transfer Check
- **Real-world example:** A chemistry lab runs volatile reactions inside a vented fume hood with small measured vials and an automatic gas shutoff instead of posting a sign that says "please do not spill."
- **Where a Simple Mental Model Breaks Down:** Chemicals follow fixed physical laws, whereas an agent facing hidden instructions inside web pages or files can actively probe environment variables, local network ports, or misconfigured folder mounts.
- **Boundary / counterexample:** A balanced hit-and-miss score does not automatically verify whether the judge's written explanation matches the actual log, and containers plus monitors cannot catch subtle logic bugs that stay inside allowed permissions.
- **Transfer puzzle:** A team puts a support agent inside a container with full Stripe payment keys, relies on a prompt saying "no refunds over \$50," and grades its judge with raw accuracy on a test suite where 92% of runs are clean. *What two failures will slip through, and how should both grading and containment be rebuilt?*
  - *Strong answer:* Identifies that raw accuracy rewards a blind judge at 92% on rare failures (switches to a balanced hit-and-miss correlation score averaged across error types) and identifies over-privileged payment keys inside the container (moves keys behind a hard \$50-capped gateway plus a live tool-call monitor).
  - *Common misconception:* Believes container isolation plus a 92%-accurate judge guarantee production safety.

## Layer 3 — Plain Technical Map & Provenance
- **Core mechanisms:** **Balanced Error-Family Correlation Score** (A hit-and-miss correlation formula averaged across error types, excluding final status flags, that scores blind rubber-stampers at `0.000`), **Narrow Credential Gateway** (Keeping master keys outside the container fence and exposing only narrow, capped actions), **Live Run Monitor** (An active watch layer inspecting tool calls and results mid-run to block unsafe moves)
- **Source:** `research/deep-surveys/agent-evals-sandboxing-and-monitoring.md` (SHA-256: `b580c80a73f61fd1…`)
- **What proof does not establish:** A balanced correlation score does not automatically check explanation grounding, and containers plus monitors cannot catch subtle logic bugs that stay within permitted scopes.
