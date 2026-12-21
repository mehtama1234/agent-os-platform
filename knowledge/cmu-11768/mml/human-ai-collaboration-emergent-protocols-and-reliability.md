# Why does fast one-shot automation still break human trust, team understanding, and multi-agent coordination?

> **Status:** Draft awaiting human meaning review · Claims not yet approved · **Everyday words:** check, proof, ask, handover, trust

## Layer 1 — Everyday Puzzle & Plain Answer
**Puzzle:** Why can an agent finish a task quickly in one shot yet leave a human reviewer slower, less informed, and unable to trust the result?

Writing a huge answer is now fast, so the real bottleneck is the human check at the end. When an agent never stops to ask about unclear goals, it ships a big handover with no clear proof. Real trust grows when the agent asks early, shares small steps, and attaches proof a person can verify fast.

**Answer-changing condition:** If the task specification is completely unambiguous, reversible, and checked by an exact automated test suite, autonomous one-shot execution beats frequent human interruptions.

## 5-Rung Why-Ladder (Fundamental Limit: **Late Signal**)
1. **What changed:** Late-semester CMU 11-768 modules (Lectures 17–19, Lecture 22, and the Half-Semester Research Project) shift from one-shot completion benchmarks to mixed-initiative human-agent collaboration, calibrated multi-agent messaging protocols (shared state boards, uncertainty-aware self-play, truth-seeking debate), and verification-first trust interfaces.
2. **Why it helps:** Asking clarifying questions before large edits prevents misaligned work when goals are underspecified. Attaching compact verification proof cuts human review cost when writing is cheap and checking is slow. Grounding multi-agent messages in honest certainty stops persuasive bluffs from spreading across helper agents.
3. **Why that matters:** It addresses **Late Signal**—the compounding cost of acting autonomously for dozens of steps before receiving human intent corrections or grounded truth checks.
4. **Simple picture:** A contractor who tears down three walls before asking which room you wanted remodeled forces a painful rebuild, whereas one who sketches a quick floor plan and checks with you first finishes cleanly.
5. **What would disprove it:** If one-shot autonomous agents on underspecified real-world work matched mixed-initiative collaborators in both outcome quality and human comprehension, and if uncalibrated multi-agent debate never amplified shared errors, structured clarification and verification-first handovers would be unnecessary.

## Layer 2 — Real-World Example, Break Point & Transfer Check
- **Real-world example:** A junior analyst sends a 40-page slide deck with no source links or summary of assumptions, forcing the manager to spend longer auditing it than writing it from scratch.
- **Where a Simple Mental Model Breaks Down:** A human analyst usually hesitates or admits uncertainty when data is missing, whereas language agents generate fluent, high-confidence prose and code diffs even when key requirements are guessed.
- **Boundary / counterexample:** Excessive clarification slows down simple, reversible, well-tested tasks; the right handover cadence depends on ambiguity, stakes, and verification cost.
- **Transfer puzzle:** A product team deploys an autonomous coding agent that opens 800-line pull requests overnight from brief chat messages, and senior engineers start rubber-stamping them because review queues back up. *Which fundamental limit is failing here, and what three collaboration changes restore appropriate reliance?*
  - *Strong answer:* Identifies **Late Signal** and the gap between fast generation and slow human checking; proposes upfront clarification on ambiguous requests, smaller scoped diffs, and mandatory attached verification proof (passing tests, trace summary, explicit assumptions) so engineers can audit rather than rubber-stamp.
  - *Partial answer:* Suggests smaller pull requests or clearer prompts, without naming the generation-versus-verification gap, upfront clarification, or attached verification proof.
  - *Common misconception:* Assumes faster overnight code generation automatically increases team shipping reliability even when human review collapses into rubber-stamping.

## Layer 3 — Plain Technical Map & Provenance
- **Core mechanisms:** **Generation-Verification Gap** (Writing answers is cheap and fast while the final human check is the slow bottleneck), **Calibrated Reliance** (Matching human trust to actual evidence rather than blind acceptance), **Mixed-Initiative Collaboration** (Stopping to ask and align on unclear goals before a large handover), **Calibrated Multi-Agent Messaging** (Sharing grounded state and honest uncertainty across agents instead of persuasive bluffs)
- **Source:** `knowledge/cmu-11768/deep-surveys/human-ai-collaboration-emergent-protocols-and-reliability.md` (SHA-256: `8f438d73bdd49eb6…`)
- **What proof does not establish:** Controlled developer studies (such as (Im)Paired Programming and Completion != Collaboration) measure short-term productivity and comprehension; long-term organizational maintenance effects across years remain open.
