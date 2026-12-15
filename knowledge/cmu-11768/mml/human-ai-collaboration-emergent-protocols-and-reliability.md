# Why does fast one-shot automation still break human trust, team understanding, and multi-agent coordination?

> **Status:** `draft_awaiting_meaning_review` · `claims_allowed: false` · **Everyday words:** check, proof, ask, handover, trust

## Layer 1 — Everyday Puzzle & Plain Answer
**Puzzle:** Why can an agent finish a task quickly in one shot yet leave a human reviewer slower, less informed, and unable to trust the result?

Writing a huge answer is now fast, so the real bottleneck is the human check at the end. When an agent never stops to ask about unclear goals, it ships a big handover with no clear proof. Real trust grows when the agent asks early, shares small steps, and attaches proof a person can verify fast.

**Answer-changing condition:** If the task specification is completely unambiguous, reversible, and checked by an exact automated test suite, autonomous one-shot execution beats frequent human interruptions.

## 5-Rung Why-Ladder (Fundamental Limit: `feedback_or_delay`)
1. **What changed:** Late-semester CMU 11-768 modules (Lectures 17–19, Lecture 22, and the Half-Semester Research Project) shift from one-shot completion benchmarks to mixed-initiative human-agent collaboration, calibrated multi-agent communication protocols (blackboards, uncertainty-aware self-play, truth-seeking debate), and verification-first trust interfaces.
2. **Why it helps:** Asking clarifying questions before large edits prevents misaligned work when goals are underspecified, attaching compact verification proof reduces human review cost under generation-verification asymmetry, and grounding multi-agent messages in calibrated certainty stops persuasive bluffs from propagating across sub-agents.
3. **Why that matters:** It addresses feedback_or_delay—the compounding cost of acting autonomously for dozens of steps before receiving human intent corrections or grounded truth checks.
4. **Simple picture:** A contractor who tears down three walls before asking which room you wanted remodeled forces a painful rebuild, whereas one who sketches a quick floor plan and checks with you first finishes cleanly.
5. **What would disprove it:** If one-shot autonomous agents on underspecified real-world work matched mixed-initiative collaborators in both outcome quality and human comprehension, and if uncalibrated multi-agent debate never amplified shared errors, structured clarification and verification-first handovers would be unnecessary.

## Layer 2 — Familiar Example, Break Point & Transfer Check
- **Familiar situation:** A junior analyst sends a 40-page slide deck with no source links or summary of assumptions, forcing the manager to spend longer auditing it than writing it from scratch.
- **Where the analogy breaks:** A human analyst usually hesitates or admits uncertainty when data is missing, whereas language agents generate fluent, high-confidence prose and diffs even when key requirements are guessed.
- **Boundary / counterexample:** Excessive clarification slows down simple, reversible, well-tested tasks; the right handover cadence depends on ambiguity, stakes, and verification cost.
- **Transfer puzzle:** A product team deploys an autonomous coding agent that opens 800-line pull requests overnight from brief Slack messages, and senior engineers start rubber-stamping them because review queues back up. *Which fundamental limit is failing here, and what three collaboration/protocol changes restore appropriate reliance?*
  - *Strong answer:* Identifies feedback_or_delay and generation-verification asymmetry; proposes upfront clarification on ambiguous Slack requests, smaller scoped diffs, and mandatory attached verification proof (passing tests, trace summary, explicit assumptions) so engineers can audit rather than rubber-stamp.
  - *Partial answer:* Suggests smaller pull requests or better prompts, without naming generation-verification asymmetry, upfront clarification, or attached verification proof.
  - *Common misconception:* Assumes faster overnight code generation automatically increases team shipping reliability even when human review collapses into rubber-stamping.

## Layer 3 — Technical Names & Provenance
- **Technical names:** **Generation-Verification Asymmetry** (Writing answers is cheap while the final human check is the slow bottleneck), **Appropriate Reliance** (Calibrated trust matched to actual evidence rather than blind acceptance), **Mixed-Initiative Collaboration** (Stopping to ask and align on unclear goals before a large handover), **Calibrated Multi-Agent Communication** (Sharing grounded state and honest uncertainty across agents instead of persuasive bluffs)
- **Source:** `knowledge/cmu-11768/deep-surveys/human-ai-collaboration-emergent-protocols-and-reliability.md` (SHA-256: `8f438d73bdd49eb6…`)
- **What proof does not establish:** Controlled developer studies (such as (Im)Paired Programming and Completion != Collaboration) measure short-term productivity and comprehension; long-term organizational maintenance effects across years remain open.
