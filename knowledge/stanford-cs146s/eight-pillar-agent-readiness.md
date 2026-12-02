# Eight-Pillar Agent Readiness & Critiquing Automated Checklists

> **Review status:** `draft_awaiting_meaning_review` | **Claims allowed:** `false`

## Provenance

- **Packet ID:** `course_concept:eight-pillar-agent-readiness`
- **Kind:** `course_concept`
- **Source:** `raw-material/assignments/fall2026/week5/assignment.md`
- **SHA-256:** `28ffeae940d00a12fa534e51169dcdf17d45f627b70d8b6201c6102b6d37df0f`
- **Inspection scope:** `complete_source_read`

## 5-Rung Why-Ladder

1. **What changed:** Week 5 (with guest Eno Reyes, CTO of Factory) audits real open-source repos across eight readiness pillars (Style & Validation, Build System, Testing, Documentation, Dev Environment, Code Quality, Observability, Security & Governance) and requires comparing three diverse repos to find the cheapest high-leverage fix and critique where the scoring framework itself falls short.
2. **Why it helps:** Most coding-agent failures blamed on 'weak models' are actually missing repository feedback loops—broken local builds, missing fast tests, or undocumented environment setup—so auditing repo infrastructure fixes root causes for every agent and human simultaneously.
3. **Why that matters (`feedback_or_delay` limit):** It attacks the feedback_or_delay limit at the codebase level: an agent cannot self-correct if running a build or unit test takes 20 minutes or fails due to undocumented local dependencies.
4. **Simple picture:** Before blaming a new chef for slow meals, you inspect the kitchen and find dull knives, unlabeled spice jars, and an oven with no temperature gauge.
5. **Disproof test:** If agents achieved identical PR merge rates on repos with broken builds, zero automated tests, and missing dev setup as on repos with fast deterministic tests and clean builds, repository readiness would not predict agent success.

## MML Layer 1 — Everyday Words First

- **Everyday words:** `check`, `fast`, `broken`, `score`, `fix`
- **Question & purpose:** When a coding helper struggles on an older codebase, why is the codebase itself often the real bottleneck?
- **Plain answer:** A helper learns whether an edit works only by running local checks. When a project has a broken setup, slow tests, or missing linters, the helper flies blind. Auditing the codebase finds the one cheap fix that restores fast feedback, though no fixed score fits every project.
- **Answer-changing condition:** A generic checklist can over-weight enterprise checks (like complex observability) on a tiny library while missing repo-specific blockers like flaky integration tests.

## MML Layer 2 — Analogy, Boundary & Transfer

- **Familiar situation:** Think of a home inspection checklist that catches a missing smoke alarm and leaky shutoff valve, yet docks a small cabin for lacking a two-car garage.
- **What the analogy does NOT preserve:** A home inspection is static, whereas repo readiness directly changes the speed and accuracy of an agent's live edit-test-repair loop on every task.
- **Unfamiliar transfer puzzle:** A company runs an automated readiness score on three services—a small CLI tool, a legacy monolith, and a web app. The tool flags 'missing Kubernetes dashboards' as top priority on all three, even though the monolith's unit tests cannot run locally at all. How should the engineering lead prioritize?
- **Same mechanism:** Both cases hit the feedback_or_delay limit while exposing checklist proxy gaps: restoring fast local test execution gives immediate feedback on every edit, whereas blindly chasing the checklist's top generic item wastes effort.

### Transfer Rubric

- **Strong:** Prioritizes restoring fast local build/test feedback loops on the monolith as the cheapest high-leverage fix, compares patterns across all three repos, and explicitly critiques why the generic checklist misweighted Kubernetes dashboards for a small CLI.
- **Partial:** Chooses local tests over dashboards, but does not explain why automated readiness frameworks mis-score different repo archetypes.
- **Misconception:** Follows the automated readiness tool's top remediation item mechanically to maximize the numerical score.

## MML Layer 3 — Precise Terms & Evidence

| Formal term | Everyday anchor |
|---|---|
| **Eight-Pillar Agent Readiness Framework** | Factory's 60+ criterion audit across Style & Validation, Build System, Testing, Documentation, Dev Environment, Code Quality, Observability, and Security & Governance. |
| **Cheapest High-Leverage Fix** | The smallest repository change (usually fast deterministic tests or reproducible build commands) that unlocks the biggest jump in agent self-correction. |

### Evidence Boundaries

- **Boundaries:** Verified directly from Fall 2026 Week 5 assignment specification; does not assume Factory's weights are optimal for all repository types.
- **Verification script:** `none`
- **Source spans:**
  - week5/assignment.md lines 15-28: Eight pillars and 60+ criteria evaluated across three contrasting OSS repos via Factory's readiness report.
  - week5/assignment.md lines 41-48: Explicit requirement to identify the cheapest high-leverage fix, critique where the framework falls short, and scope claims to a 3-repo sample.
