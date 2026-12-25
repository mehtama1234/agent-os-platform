# Process Supervision: Grading Reasoning Steps Instead of Final Answers

> **Review status:** `draft_awaiting_meaning_review` | **Claims allowed:** `false`

## Provenance

- **Packet ID:** `course_concept:process_supervision`
- **Kind:** `course_concept`
- **Source:** `analysis/deep/process_supervision.json`
- **SHA-256:** `bc07099e52f8956211997d1b01e0b426a2cfb5bb0006159fb466437002f34392`
- **Inspection scope:** `complete_source_read`

## Deep Why Chain: From Symptom to Root Limit

1. **What changed:** Outcome supervision labels only whether a final answer is right or wrong. Process supervision labels each intermediate reasoning step as valid or invalid so training targets the exact step where reasoning breaks.
2. **Why it helps:** Step-level labels pinpoint the broken link in a multi-step solution instead of averaging credit across the whole chain. A lucky final number can no longer mask a wrong middle step, and a single slip tells the model exactly which line failed.
3. **Why that matters (Bad Grader Score limit):** Outcome-only grading creates a wide **Bad Grader Score** gap because final-answer rules are unstable and easy to game. In the source run of Qwen3-0.6B on 25 GSM8K problems, four final-answer graders scored the same traces at 0% (exact match), 64% (number anywhere), 40% (last number), and 44% (careful boxed answer).
4. **Simple picture:** A four-step algebra trace gets a pass or fail mark on every line instead of one mark on the final number. When line three drops a minus sign yet cancels out by luck on line four, step grading flags line three immediately.
5. **Disproof test:** Test whether final-answer extraction rules agree across graders and never reward broken middle chains. If step-level labels are too noisy or gameable and models trained on them score lower on independent end-to-end checks than outcome-only baselines, process supervision fails to close the **Bad Grader Score** gap.

## MML Layer 1 — Everyday Words First

- **Everyday words:** `steps`, `grade`, `broken`, `lucky`, `signal`
- **Question & purpose:** If a solver gets the right final number by luck after a bad middle step, how do you stop rewarding the bad habit?
- **Plain answer:** When you only grade the final number, a lucky guess looks the same as sound work. Checking each middle step points right to the broken move. That gives a clear local signal about what to fix instead of hiding errors behind a lucky finish.
- **Answer-changing condition:** Step checks cost much more to label. If the step grader is wrong or easy to fool, models learn to write neat-looking steps that are still hollow.

## MML Layer 2 — Real-World Example, Break Point & Transfer

- **Real-world example:** A financial auditor inspects each intermediate ledger entry and tax calculation rather than checking only the final balance on page ten. Process supervision applies that same line-by-line check to model reasoning traces.
- **Where a Simple Mental Model Breaks Down:** Human auditors rely on explicit accounting rules and can question unusual entries. Automated step labelers for reasoning traces can be fooled by plausible-sounding text and still need end-to-end checks to catch gaming.
- **Unfamiliar transfer puzzle:** A hospital audits its diagnostic AI only by whether the final discharge diagnosis matched the billing code. Auditors find that the AI sometimes picks the right code for the wrong clinical reason, and four chart-parsing scripts give four different scores. How should the hospital redesign its feedback signal, and what new failure mode must it watch for?
- **Same mechanism:** Both cases hit the **Bad Grader Score** limit. Grading only a noisy final outcome hides flawed intermediate reasoning and invites proxy gaming. Grading intermediate clinical steps narrows the gap at higher labeling cost and introduces the risk of optimizing for plausible-sounding notes.

### Transfer Rubric

- **Strong:** Proposes auditing and labeling intermediate diagnostic steps instead of only the final billing code. Explains how this exposes lucky wrong-method conclusions, and warns about expert labeling cost and plausible-looking notes that still fail end-to-end checks.
- **Partial:** Sees that final billing codes are noisy and suggests reviewing intermediate clinical notes. Misses either the labeling cost tradeoff or the risk of gaming the step grader.
- **Misconception:** Assumes tightening the final billing-code string matcher alone guarantees that the underlying clinical reasoning is valid.

## MML Layer 3 — Precise Terms & Evidence

| Formal term | Everyday anchor |
|---|---|
| **Process Supervision vs. Outcome Supervision** | Grading every intermediate reasoning step (process) rather than grading only the final answer (outcome). |
| **Process Reward Model (PRM)** | A learned scorer trained on step labels to judge each intermediate step of a candidate solution as valid or invalid. |
| **Goodhart-Style Grader Gaming** | When a model learns to trigger high scores from a proxy rule—such as scattering numbers or writing plausible-looking hollow steps—without doing valid reasoning. |

### Evidence Boundaries

- **Boundaries:** The source run (25 GSM8K traces on Qwen3-0.6B from Session 5 of the companion reasoning-from-scratch lab) directly shows instability across four outcome-only graders (0%, 64%, 40%, 44%). It does not train a new PRM, and it explicitly notes that step labels are costly, can be gamed, and are not required for every reasoning system.
- **Verification script:** `none`
- **Source spans:**
  - sections[2] (run) & recipe: Qwen3-0.6B on 25 GSM8K traces graded by four outcome-only rules scored 0/25 (0% exact match), 16/25 (64% right number anywhere), 10/25 (40% last number), and 11/25 (44% careful boxed answer), with 14/25 ending in a clean boxed answer.
  - sections[3] (insight): Outcome-only grades average over the full trace and invite Goodhart-style gaming. Step labels point to the failure location only if labels and step boundaries are valid.
  - sections[4] (weakness): Step labeling is data-intensive and expensive. Generators can also game a learned step scorer by writing plausible but hollow steps.
  - sections[5] (surprise): Process reward models give denser local feedback when step labels are reliable. The source notes that MATH evidence is setup-specific and does not prove every reasoning system needs a PRM.
