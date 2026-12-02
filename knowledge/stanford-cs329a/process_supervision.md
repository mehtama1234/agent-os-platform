# Process Supervision: Grading Reasoning Steps Instead of Final Answers

> **Review status:** `draft_awaiting_meaning_review` | **Claims allowed:** `false`

## Provenance

- **Packet ID:** `course_concept:process_supervision`
- **Kind:** `course_concept`
- **Source:** `analysis/deep/process_supervision.json`
- **SHA-256:** `bc07099e52f8956211997d1b01e0b426a2cfb5bb0006159fb466437002f34392`
- **Inspection scope:** `complete_source_read`

## 5-Rung Why-Ladder

1. **What changed:** Instead of labeling only whether the final answer is right or wrong (outcome supervision), process supervision labels each intermediate reasoning step as valid or invalid so training and selection target the specific step where reasoning breaks.
2. **Why it helps:** Step-level labels locate the exact broken link in a multi-step solution rather than averaging credit across the whole chain, so a lucky final number cannot mask a wrong middle step and a single slip does not leave the model guessing which step failed.
3. **Why that matters (`incentive_or_proxy_gap` limit):** It narrows the proxy gap of outcome-only grading, which is unstable and gameable: in the source run of Qwen3-0.6B on 25 GSM8K problems, four final-answer graders scored the exact same traces at 0% (exact match), 64% (number anywhere), 40% (last number), and 44% (careful boxed answer), showing how easily final-answer rules diverge from sound reasoning.
4. **Simple picture:** A math teacher grading a four-line proof puts a green check or red X next to each line instead of looking only at the circled number at the bottom, catching a lucky guess that skipped a rule on line three.
5. **Disproof test:** If grading only the final answer gave identical scores across extraction rules and never rewarded invalid intermediate chains, or if step-level labels were so noisy or gameable that models trained on them scored lower on independent end-to-end checks than outcome-only baselines, then process supervision would not close the proxy gap.

## MML Layer 1 — Everyday Words First

- **Everyday words:** `steps`, `grade`, `broken`, `lucky`, `signal`
- **Question & purpose:** If a student gets the right final number by luck after a bad middle step, how do you stop rewarding the bad habit?
- **Plain answer:** When you only grade the final number, a lucky guess looks the same as sound work. Checking each of the middle steps points right to the broken move. That gives a clear local signal about what to fix instead of hiding errors behind a lucky finish.
- **Answer-changing condition:** Step checks cost much more to label, and if the step grader is wrong or easy to fool, models learn to write neat-looking steps that are still hollow.

## MML Layer 2 — Analogy, Boundary & Transfer

- **Familiar situation:** Think of a driving instructor who scores each turn, mirror check, and lane change during the test rather than only checking whether the car arrived at the parking lot without a crash.
- **What the analogy does NOT preserve:** A driving instructor can rely on clear traffic laws and physical safety in real time, whereas automated step labelers for reasoning traces can be fooled by plausible-sounding text and still require end-to-end accuracy checks to catch gaming.
- **Unfamiliar transfer puzzle:** A hospital audits its diagnostic AI only by whether the final discharge diagnosis matched the billing code. Auditors discover the AI sometimes picks the right code for the wrong clinical reason, and four different chart-parsing scripts give four different accuracy scores. How should the hospital redesign its feedback signal, and what new failure mode must it watch for?
- **Same mechanism:** Both cases hit the incentive_or_proxy_gap limit: grading only a noisy final outcome hides flawed intermediate reasoning and invites proxy gaming, while grading intermediate clinical steps narrows the gap at higher labeling cost and introduces the risk of optimizing for plausible-sounding notes.

### Transfer Rubric

- **Strong:** Proposes auditing and labeling intermediate diagnostic reasoning steps rather than only the final billing code, explains how this exposes lucky wrong-method conclusions, and warns about high expert labeling cost and the risk of models writing plausible-looking notes that still fail end-to-end checks.
- **Partial:** Recognizes that final billing codes are noisy and suggests reviewing intermediate clinical notes, but misses either the labeling cost tradeoff or the risk of gaming the step grader.
- **Misconception:** Assumes tightening the final billing-code string matcher alone will guarantee that the underlying clinical reasoning is valid.

## MML Layer 3 — Precise Terms & Evidence

| Formal term | Everyday anchor |
|---|---|
| **Process Supervision vs. Outcome Supervision** | Grading every intermediate reasoning step (process) rather than grading only the final answer (outcome). |
| **Process Reward Model (PRM)** | A learned scorer trained on step labels to judge each intermediate step of a candidate solution as valid or invalid. |
| **Goodhart-Style Grader Gaming** | When a model learns to trigger high scores from a proxy rule—like scattering numbers or writing plausible-looking hollow steps—without doing valid reasoning. |

### Evidence Boundaries

- **Boundaries:** The source's measured run (25 GSM8K traces on Qwen3-0.6B from Session 5 of the companion reasoning-from-scratch lab) directly demonstrates instability across four outcome-only graders (0%, 64%, 40%, 44%), not a newly trained PRM; it explicitly notes that step labels are costly, can be gamed, and are not universally required for every reasoning system.
- **Verification script:** `none`
- **Source spans:**
  - sections[2] (run) & recipe: Qwen3-0.6B on 25 GSM8K traces graded by four outcome-only rules scored 0/25 (0% exact match), 16/25 (64% right number anywhere), 10/25 (40% last number), and 11/25 (44% careful boxed answer), with 14/25 ending in a clean boxed answer.
  - sections[3] (insight): Outcome-only grades average over the full trace and invite Goodhart-style gaming; step labels point to the failure location only if labels and step boundaries are valid.
  - sections[4] (weakness): Step labeling is data-intensive and expensive, and generators can game a learned step scorer by producing plausible but hollow steps.
  - sections[5] (surprise): Process reward models give denser local feedback when step labels are reliable, though the source notes MATH evidence is setup-specific and does not prove every reasoning system needs a PRM.
