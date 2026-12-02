# Sandboxed Background Agents & Issue-to-PR Workspaces

> **Review status:** `draft_awaiting_meaning_review` | **Claims allowed:** `false`

## Provenance

- **Packet ID:** `course_concept:sandboxed-background-agents-issue-to-pr`
- **Kind:** `course_concept`
- **Source:** `raw-material/readings/curated-studies-and-readings.md`
- **SHA-256:** `5c6e9385540fdedd5e802b1af8266af8239d5a5e079f42e29fb56a004993d7fc`
- **Inspection scope:** `selected_sections_read`

## 5-Rung Why-Ladder

1. **What changed:** Fall 2026 Week 8 replaces one-prompt demo app building with background coding agents (e.g., Stripe's Minions and Monaco's agent-developer workspaces) that run asynchronously in isolated sandboxes where the agent can boot the app, run tests, and open an engineer-reviewed PR from an issue.
2. **Why it helps:** Moving agents from a developer's interactive laptop terminal into isolated, reproducible cloud workspaces lets multiple agents run in parallel without blocking the human, colliding on local files, or editing code blind without runtime feedback.
3. **Why that matters (`waiting_or_movement` limit):** It breaks both the waiting_or_movement limit (humans no longer sit idle watching one synchronous chat stream) and the boundary_constraint limit (isolated sandboxes bound blast radius while providing real execution feedback).
4. **Simple picture:** Instead of sharing one workbench with an apprentice and waiting while they saw each board, you give three apprentices their own locked workshops with test jigs and inspect the finished drawers when they arrive.
5. **Disproof test:** If synchronous single-threaded laptop chat agents matched isolated background fleets in engineer throughput without workspace collisions or unverified runtime bugs, sandboxed background workspaces would be unnecessary.

## MML Layer 1 — Everyday Words First

- **Everyday words:** `wait`, `room`, `test`, `safe`, `fleet`
- **Question & purpose:** Why does running coding helpers in separate cloud workspaces work better than running them one by one on your own laptop?
- **Plain answer:** On one laptop, you wait while a single helper edits files and locks your tools. Separate cloud workspaces give each helper its own safe room to boot the app and run every test. That lets a small fleet prepare clean pull requests in parallel while you focus on harder choices.
- **Answer-changing condition:** If tasks have vague goals or flaky setup scripts, a parallel fleet simply multiplies broken pull requests that flood your review queue.

## MML Layer 2 — Analogy, Boundary & Transfer

- **Familiar situation:** Think of a test kitchen giving each cook a separate station with identical ingredients and a working stove rather than having four cooks fight over one burner.
- **What the analogy does NOT preserve:** Kitchen stations share one physical pantry, whereas software sandboxes must also manage isolated credentials, network egress rules, and merge conflicts when multiple PRs touch the same files.
- **Unfamiliar transfer puzzle:** A team launches 10 background agents overnight against a shared staging database on ambiguous product tickets. By morning, tests cross-contaminate each other and 9 of 10 PRs conflict or miss the real requirement. What two prerequisites were missing?
- **Same mechanism:** Both cases hit waiting_or_movement and boundary_constraint: parallel execution requires isolated per-agent sandboxes/databases and crisp executable specs so parallel throughput does not turn into parallel garbage.

### Transfer Rubric

- **Strong:** Identifies missing environment isolation (shared staging DB causing cross-contamination) and underspecified tickets (causing wasted PRs), and recommends ephemeral per-agent sandboxes plus well-scoped specs before scaling fleet concurrency.
- **Partial:** Fixes the shared database with isolated sandboxes, but misses that ambiguous tickets still produce useless PRs at 10x speed.
- **Misconception:** Assumes increasing agent concurrency automatically increases merged feature throughput regardless of environment isolation or spec clarity.

## MML Layer 3 — Precise Terms & Evidence

| Formal term | Everyday anchor |
|---|---|
| **Background Coding Agent (e.g., Stripe Minions)** | An asynchronous agent that takes a scoped issue, works inside an isolated devbox with lint/test loops, and submits a PR for human review. |
| **Agent-Developer Workspace (e.g., Monaco)** | A reproducible sandbox where the agent can boot, exercise, and test the real application rather than editing source files blind. |

### Evidence Boundaries

- **Boundaries:** Synthesized from Fall 2026 Week 8 syllabus and Mihail Eric's public Latent Space CS146S discussion; internal Stripe/Monaco production metrics are not publicly disclosed.
- **Verification script:** `none`
- **Source spans:**
  - curated-studies-and-readings.md section 6: Stripe's Minions and Monaco's agent-developer workspaces highlighted in CS146S Fall 2026 Week 8.
  - cs146s-syllabus-2025-2026.json fall_2026.weeks[7]: Week 8 Background Agents, Fleets & Issue-to-PR Workspaces.
