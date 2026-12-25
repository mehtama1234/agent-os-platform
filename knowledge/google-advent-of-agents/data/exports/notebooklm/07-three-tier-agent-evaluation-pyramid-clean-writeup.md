# Why does checking an assistant take code tests, a model grader, and human review? — Clean Companion Writeup

> **Domain:** `google-advent-of-agents` · **Fundamental Limit:** `incentive_or_proxy_gap` · **Status:** `draft_awaiting_meaning_review`

## Plain-Language Takeaway
**Puzzle:** If automated code tests are fast and cheap, why do production assistants still need a model grader and human checks?

Every single test has a blindspot when grading open-ended work. A fast code checklist verifies exact outputs and tool steps on every change, while a model grader checks explanation clarity against recorded evidence. Finally, a real person reviews live workflows and trace logs to catch user friction that automation misses. This answer changes when a task has one exact right answer and zero open-ended explanation.

## Deep Why Chain: From Symptom to Root Limit
1. **What changed:** Evaluation moves from single-metric spot checks to a Three-Tier Testing Pyramid: fast deterministic code and trajectory tests at the base, evidence-grounded AI text model graders and golden policy rubrics in the middle, and targeted human review plus live trace and AQuA auditing at the apex.
2. **Why it helps:** Each tier catches a failure class that the other tiers cannot observe: code tests verify objective schemas and tool paths, grounded model judges grade open-ended clarity against tool traces, and humans spot real UX friction and drift.
3. **Why that matters:** It narrows the bad grader incentive gap between cheap automated scores and real user outcomes, preventing regressions that pass unit tests while confusing users or drifting away from policy rules in live traffic.
4. **Simple picture:** A car factory runs automated bolt-torque sensors on every car, uses calibrated optical scanners to check paint finish, and still has human test drivers take cars on real roads to feel rattles and awkward controls.
5. **What would disprove it:** If a single deterministic unit-test suite or an ungrounded AI text model grader alone catches 100% of explanation errors, tool-trajectory regressions, and real-world UX failures across multi-turn production agent sessions, the three-tier proxy-gap explanation is disproved.

## Everyday Example & Where It Stops
- **Familiar example:** Publishing a textbook by running spellcheck automatically, having a technical copyeditor grade clarity against a style rubric, and asking real students to test whether the chapters actually make sense.
- **Where it breaks:** A printed textbook stays static after publication, whereas a production agent faces constantly shifting user prompts, external tool failures, and model updates that require continuous trace auditing and anomaly detection after launch.

## Active-Recall Transfer Check
- **Scenario:** A customer-support agent exports billing CSVs and explains invoice adjustments to users. The team only runs an ungrounded AI text model grader that scores final replies 9.5/10 for politeness, and ships every week without code assertions or human workflow checks.
- **Question:** *Which concrete failures can slip straight into production, and how does the three-tier pyramid close each gap?*
- **Strong answer:** Identifies that an ungrounded judge can miss broken CSV formatting, wrong tool-call trajectories, and confusing multi-turn UX; assigns Tier 1 deterministic code/trajectory tests for CSV and tool verification, Tier 2 evidence-grounded rubric grading tied to tool traces, and Tier 3 human review plus live trace auditing.
- **Common misconception:** Assumes raising the AI text model grader's passing threshold from 9.5 to 9.9 or swapping in a larger judge model eliminates the need for deterministic code checks and human review.
