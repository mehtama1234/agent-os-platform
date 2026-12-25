# Eight-Pillar Agent Readiness & Critiquing Automated Checklists

> **Review status:** `draft_awaiting_meaning_review` | **Claims allowed:** `false`

## Provenance

- **Packet ID:** `course_concept:eight-pillar-agent-readiness`
- **Kind:** `course_concept`
- **Source:** `raw-material/assignments/fall2026/week5/assignment.md`
- **SHA-256:** `28ffeae940d00a12fa534e51169dcdf17d45f627b70d8b6201c6102b6d37df0f`
- **Inspection scope:** `complete_source_read`

## Deep Why Chain: From Symptom to Root Limit

1. **What changed:** Week 5 (with guest Eno Reyes, CTO of Factory) audits real open-source repos across eight readiness pillars: Style & Validation, Build System, Testing, Documentation, Dev Environment, Code Quality, Observability, and Security & Governance. Students compare three diverse repos to find the cheapest high-impact fix and critique where the scoring framework falls short.
2. **Why it helps:** Most coding-agent failures blamed on 'weak models' are actually missing repository feedback loops—broken local builds, missing fast tests, or undocumented setup. Auditing repo infrastructure fixes root causes for every agent and human at once.
3. **Why that matters (**Late Signal** limit):** It attacks the **Late Signal** limit at the codebase level. An agent cannot self-correct if running a build or unit test takes 20 minutes or fails due to undocumented local dependencies.
4. **Simple picture:** Before blaming a coding agent for broken patches, you check the repository and find missing test commands, broken local builds, and undocumented environment variables.
5. **Disproof test:** Suppose agents achieved identical PR merge rates on repos with broken builds, zero automated tests, and missing dev setup as on repos with fast deterministic tests and clean builds. Then repository readiness would not predict agent success.

## MML Layer 1 — Everyday Words First

- **Everyday words:** `check`, `fast`, `broken`, `score`, `fix`
- **Question & purpose:** When a coding helper struggles on an older codebase, why is the codebase itself often the real bottleneck?
- **Plain answer:** A helper learns whether an edit works only by running local checks. When a project has a broken setup, slow tests, or missing linters, the helper flies blind. Auditing the codebase finds the one cheap fix that restores fast feedback, though no fixed score fits every project.
- **Answer-changing condition:** A generic checklist can over-weight enterprise checks (such as complex observability) on a tiny library while missing repo-specific blockers such as flaky integration tests.

## MML Layer 2 — Real-World Example, Boundary & Transfer

- **Real-world example:** Running Factory's 60+ readiness checks across a small CLI repo and a large web app highlights a missing fast test command on the web app, while unfairly docking the small CLI for lacking enterprise observability dashboards.
- **Where a Simple Mental Model Breaks Down:** A static compliance audit scores every repo on the same fixed rubric. Real repo readiness directly changes the speed and reliability of an agent's live edit-test-repair loop on every task.
- **Unfamiliar transfer puzzle:** A company runs an automated readiness score on three services—a small CLI tool, a legacy monolith, and a web app. The tool flags 'missing Kubernetes dashboards' as top priority on all three, even though the monolith's unit tests cannot run locally at all. How should the engineering lead prioritize?
- **Same mechanism:** Both cases hit the **Late Signal** limit while exposing checklist proxy gaps. Restoring fast local test execution gives immediate feedback on every edit, whereas blindly chasing the checklist's top generic item wastes effort.

### Transfer Rubric

- **Strong:** Prioritizes restoring fast local build and test feedback loops on the monolith as the cheapest high-impact fix. Compares patterns across all three repos and critiques why the generic checklist misweighted Kubernetes dashboards for a small CLI.
- **Partial:** Chooses local tests over dashboards, but does not explain why automated readiness frameworks mis-score different repo archetypes.
- **Misconception:** Follows the automated readiness tool's top remediation item mechanically to maximize the numerical score.

## MML Layer 3 — Precise Terms & Evidence

| Formal term | Everyday anchor |
|---|---|
| **Eight-Pillar Agent Readiness Framework** | Factory's 60+ criterion audit across Style & Validation, Build System, Testing, Documentation, Dev Environment, Code Quality, Observability, and Security & Governance. |
| **Cheapest High-Impact Fix** | The smallest repository change (usually fast deterministic tests or reproducible build commands) that produces the biggest jump in agent self-correction. |

### Evidence Boundaries

- **Boundaries:** Verified directly from Fall 2026 Week 5 assignment specification; does not assume Factory's weights are optimal for all repository types.
- **Verification script:** `none`
- **Source spans:**
  - week5/assignment.md lines 15-28: Eight pillars and 60+ criteria evaluated across three contrasting OSS repos via Factory's readiness report.
  - week5/assignment.md lines 41-48: Explicit requirement to identify the cheapest high-impact fix, critique where the framework falls short, and scope claims to a 3-repo sample.
