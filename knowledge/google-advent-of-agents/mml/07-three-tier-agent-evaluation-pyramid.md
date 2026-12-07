# Why does checking an assistant take code tests, a model grader, and human review?

> **Status:** `draft_awaiting_meaning_review` · `claims_allowed: false` · **Everyday words:** checklist, grader, evidence, person, blindspot, trace

## Layer 1 — Everyday Puzzle & Plain Answer
**Puzzle:** If automated code tests are fast and cheap, why do production assistants still need a model grader and human checks?

Every single test has a blindspot when grading open-ended work. A fast code checklist verifies exact outputs and tool steps on every change, while a model grader checks explanation clarity against recorded evidence. Finally, a real person reviews live workflows and trace logs to catch user friction that automation misses. This answer changes when a task has one exact right answer and zero open-ended explanation.

## 5-Rung Why-Ladder (Fundamental Limit: `incentive_or_proxy_gap`)
1. **What changed:** Evaluation moves from single-metric spot checks to a Three-Tier Testing Pyramid: fast deterministic code and trajectory tests at the base, evidence-grounded LLM-as-a-judge and golden policy rubrics in the middle, and targeted human review plus live trace and AQuA auditing at the apex.
2. **Why it helps:** Each tier catches a failure class that the other tiers cannot observe: code tests verify objective schemas and tool paths, grounded model judges grade open-ended clarity against tool traces, and humans spot real UX friction and drift.
3. **Why that matters:** It narrows the incentive_or_proxy_gap between cheap automated scores and real user outcomes, preventing regressions that pass unit tests while confusing users or drifting off-policy in live traffic.
4. **Simple picture:** A car factory runs automated bolt-torque sensors on every car, uses calibrated optical scanners to check paint finish, and still has human test drivers take cars on real roads to feel rattles and awkward controls.
5. **What would disprove it:** If a single deterministic unit-test suite or an ungrounded LLM judge alone catches 100% of explanation errors, tool-trajectory regressions, and real-world UX failures across multi-turn production agent sessions, the three-tier proxy-gap explanation is disproved.

## Layer 2 — Familiar Example, Break Point & Transfer Check
- **Familiar situation:** Publishing a textbook by running spellcheck automatically, having a technical copyeditor grade clarity against a style rubric, and asking real students to test whether the chapters actually make sense.
- **Where the analogy breaks:** A printed textbook stays static after publication, whereas a production agent faces constantly shifting user prompts, external tool failures, and model updates that require continuous trace auditing and anomaly detection after launch.
- **Boundary / counterexample:** Even a three-tier pyramid drifts if the golden dataset becomes stale, if the LLM judge is not periodically recalibrated against human judgments, or if teams optimize pass rates while ignoring per-task token cost.
- **Transfer puzzle:** A customer-support agent exports billing CSVs and explains invoice adjustments to users. The team only runs an ungrounded LLM-as-a-judge that scores final replies 9.5/10 for politeness, and ships every week without code assertions or human workflow checks. *Which concrete failures can slip straight into production, and how does the three-tier pyramid close each gap?*
  - *Strong answer:* Identifies that an ungrounded judge can miss broken CSV formatting, wrong tool-call trajectories, and confusing multi-turn UX; assigns Tier 1 deterministic code/trajectory tests for CSV and tool verification, Tier 2 evidence-grounded rubric grading tied to tool traces, and Tier 3 human review plus live trace auditing.
  - *Common misconception:* Assumes raising the LLM judge's passing threshold from 9.5 to 9.9 or swapping in a larger judge model eliminates the need for deterministic code checks and human review.

## Layer 3 — Technical Names & Provenance
- **Technical names:** **3-Tier Testing Pyramid** (layering deterministic code checks, evidence-grounded model grading, and targeted human review), **ADK Trajectory Tests** (automated checklist tests verifying which tools an agent called and in what sequence on every push), **Evidence-Grounded LLM-as-a-Judge** (a model grader required to score clarity and policy rubrics using recorded execution evidence), **Hierarchical Trace Observability (OpenTelemetry / Arize Phoenix)** (nested step-by-step traces that expose silent tool and subagent failures), **Continuous Alignment & AQuA** (gating updates on golden policy rubrics before launch and auditing live production sessions afterward)
- **Source:** `knowledge/google-advent-of-agents/research/deep-surveys/07-three-tier-agent-evaluation-pyramid.md` (SHA-256: `e272fcd7f060ef99…`)
- **What proof does not establish:** Does not establish quantitative inter-rater agreement rates between LLM judges and human reviewers or false-positive rates for AQuA and Agent Anomaly Detection, because those metrics are not reported in the inspected digests.
