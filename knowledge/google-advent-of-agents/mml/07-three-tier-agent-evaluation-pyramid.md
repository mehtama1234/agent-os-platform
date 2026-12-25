# Why does checking an assistant take code tests, a model grader, and human review?

> **Status:** `draft_awaiting_meaning_review` · `claims_allowed: false` · **Everyday words:** checklist, grader, evidence, person, blindspot, trace

## Layer 1 — Everyday Puzzle & Plain Answer
**Puzzle:** If automated code tests are fast and cheap, why do production assistants still need a model grader and human checks?

Every single test has a blindspot when grading open-ended work. A fast code checklist verifies exact outputs and tool steps on every change. A model grader then checks explanation clarity against recorded evidence. Finally, a real person reviews live workflows and trace logs to catch user friction that automation misses. This answer changes when a task has one exact right answer and zero open-ended explanation.

## 5-Rung Why-Ladder (Fundamental Limit: Bad Grader Score)
1. **What changed:** Evaluation moves from single-metric spot checks to a Three-Tier Testing Pyramid. Tier 1 runs fast code and trajectory tests, Tier 2 runs evidence-grounded model grading against policy rubrics, and Tier 3 adds targeted human review plus live trace and AQuA auditing.
2. **Why it helps:** Each tier catches a failure class that the other tiers cannot observe. Code tests verify exact schemas and tool paths, grounded model judges grade open-ended clarity against tool traces, and humans spot real UX friction and drift.
3. **Why that matters:** This narrows the **Bad Grader Score** gap between cheap automated scores and real user outcomes. It stops regressions that pass unit tests while confusing users or drifting outside allowed behavior rules in live traffic.
4. **Simple picture:** On every commit, Tier 1 code tests assert that the billing agent called the exact invoice tool and produced valid CSV columns. Tier 2 checks the reply text against recorded tool logs, and Tier 3 samples live OpenTelemetry traces for human review.
5. **What would disprove it:** Test a multi-turn production agent using only a single unit-test suite or only an ungrounded model judge. If that single check catches 100% of explanation errors, tool-sequence regressions, and real UX failures, the three-tier explanation is disproved.

## Layer 2 — Real-World Example, Break Point & Transfer Check
- **Real-world example:** Shipping a search feature uses automated unit tests for query parsing, relevance grading against labeled evidence sets, and live user-session audits to catch confusing layouts. The three-tier agent pyramid separates those exact same checks.
- **Where a Simple Mental Model Breaks Down:** Static software features stay predictable after release. A production agent faces shifting user prompts, external tool failures, and model updates that require ongoing trace auditing and anomaly detection after launch.
- **Boundary / counterexample:** Even a three-tier pyramid drifts if the golden dataset goes stale. It also breaks if teams skip recalibrating the model judge against human reviews or ignore per-task token cost.
- **Transfer puzzle:** A customer-support agent exports billing CSVs and explains invoice adjustments to users. The team only runs an ungrounded model judge that scores final replies 9.5/10 for politeness, and ships weekly without code assertions or human checks. *Which concrete failures can slip straight into production, and how does the three-tier pyramid close each gap?*
  - *Strong answer:* An ungrounded judge can miss broken CSV formatting, wrong tool-call sequences, and confusing multi-turn flows. Tier 1 code and trajectory tests verify CSVs and tool calls, Tier 2 grounded rubrics check replies against tool traces, and Tier 3 human review plus live trace auditing catch real user friction.
  - *Common misconception:* Raising the model judge's passing threshold from 9.5 to 9.9 or swapping in a larger judge model removes the need for code checks and human review.

## Layer 3 — Technical Names & Provenance
- **Technical names:**
  - **3-Tier Testing Pyramid:** Layering deterministic code checks, evidence-grounded model grading, and targeted human review.
  - **ADK Trajectory Tests:** Automated checklist tests verifying which tools an agent called and in what sequence on every push.
  - **Evidence-Grounded AI Text Model Grader:** A model grader required to score clarity and policy rubrics using recorded execution evidence.
  - **Hierarchical Trace Observability (OpenTelemetry / Arize Phoenix):** Nested step-by-step traces that expose silent tool and subagent failures.
  - **Continuous Alignment & AQuA:** Gating updates on golden policy rubrics before launch and auditing live production sessions afterward.
- **Source:** `knowledge/google-advent-of-agents/research/deep-surveys/07-three-tier-agent-evaluation-pyramid.md` (SHA-256: `e272fcd7f060ef99…`)
- **What proof does not establish:** The inspected digests do not report inter-rater agreement rates between model judges and human reviewers. They also do not report false-positive rates for AQuA or Agent Anomaly Detection.
