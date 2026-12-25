# Human-on-the-Loop Software Factories & Open-Source Maintainer Gates

> **Review status:** `draft_awaiting_meaning_review` | **Claims allowed:** `false`

## Provenance

- **Packet ID:** `course_concept:human-on-the-loop-software-factories`
- **Kind:** `course_concept`
- **Source:** `raw-material/syllabus/cs146s-syllabus-2025-2026.json`
- **SHA-256:** `ec090946609b0712af021874945dc71f841e755cc71cb53e986fec184dfb7667`
- **Inspection scope:** `selected_sections_read`

## Deep Why Chain: From Symptom to Root Limit

1. **What changed:** Fall 2026 Weeks 9–10 frame the Software Factory: human-on-the-loop orchestration from issue to spec, agent build, automated checks, review, and governance via MCP portals and AI text model gateways. Grading shifts 30% to real PRs merged into 15 open-source partner repos.
2. **Why it helps:** Humans move from 'in the loop' (approving every keystroke) to 'on the loop' (setting intent, owning the quality bar, and governing high-risk boundaries). Delivery scales only when real external acceptance gates—such as OSS maintainers—stop low-value AI slop from shipping.
3. **Why that matters (**Bad Grader Score** limit):** It confronts the **Bad Grader Score** limit at the organizational layer. Internal demos reward fast code volume, whereas real open-source maintainers enforce whether a patch is wanted, minimal, understood, and safe.
4. **Simple picture:** An engineering team runs autonomous issue-to-PR pipelines governed by MCP portals and CI checks, while external maintainers still reject any pull request that violates repo conventions.
5. **Disproof test:** If unreviewed autonomous factories merged patches into mature open-source repositories at high acceptance rates without human intent-setting or maintainer rejection, human-on-the-loop governance would be unnecessary.

## MML Layer 1 — Everyday Words First

- **Everyday words:** `goal`, `bar`, `gate`, `risk`, `owner`
- **Question & purpose:** When agents can run most of the steps from issue to pull request, what is the human engineer's real job?
- **Plain answer:** An engineer moves from typing every line to setting the goal, owning the quality bar, and building the automated gate that catches bad work. Humans step in where risk is high or requirements are unclear. An outside owner still judges whether the change truly fits.
- **Answer-changing condition:** If the automated quality bar is weak or misaligned with what users and maintainers actually want, a fast factory only produces rejected work faster.

## MML Layer 2 — Real-World Example, Boundary & Transfer

- **Real-world example:** A student in CS146S uses an issue-to-PR agent pipeline to submit fixes to one of the 15 open-source partner repos. The student defines the spec, verifies tests, and answers maintainer review questions before merge.
- **Where a Simple Mental Model Breaks Down:** A single reviewer can inspect a short text change by eye in minutes. A software factory can generate cross-service diffs whose runtime interactions require automated verification harnesses rather than reading alone.
- **Unfamiliar transfer puzzle:** An open-source maintainer receives 40 AI-generated PRs in a week. All pass unit tests, yet they add unrequested features, break undocumented conventions, and cannot be explained by their submitters. Why did the contributors' software factory fail, and what human-on-the-loop step was skipped?
- **Same mechanism:** Both cases hit the **Bad Grader Score** limit. Passing local CI is only a partial proxy for maintainer intent and codebase fit. Humans on the loop must align intent, enforce repo conventions, and own comprehension before opening a PR.

### Transfer Rubric

- **Strong:** Explains the gap between local CI pass and maintainer intent or architectural fit. Identifies skipped human-on-the-loop intent alignment and comprehension ownership, and notes governance controls (MCP portals, review gates) needed at team scale.
- **Partial:** Notes that contributors should ask maintainers before submitting large AI PRs, but misses the broader distinction between local test proxies and organizational quality bars.
- **Misconception:** Assumes any AI-generated PR that passes the repo's existing unit tests should be automatically merged.

## MML Layer 3 — Precise Terms & Evidence

| Formal term | Everyday anchor |
|---|---|
| **Human-on-the-Loop Software Factory** | An orchestrated pipeline where humans set specs, own quality gates, and handle high-risk judgment while agents execute routine issue-to-PR loops. |
| **MCP Portal & AI Text Model Gateway** | Team-level governance infrastructure controlling which tools, scopes, models, and audit logs agents can use across an organization. |

### Evidence Boundaries

- **Boundaries:** Synthesized from Fall 2026 Weeks 9-10 syllabus, course description, and Mihail Eric's public Nov 2026 interview; final Fall 2026 student PR merge statistics are not yet published.
- **Verification script:** `none`
- **Source spans:**
  - cs146s-syllabus-2025-2026.json fall_2026.weeks[8-9] & open_source_partners: Weeks 9-10 cover The Software Factory and The AI-Native Team (MCP portals, AI text model gateways, human judgment) alongside 15 OSS partners.
  - curated-studies-and-readings.md section 6: Fall 2026 shifts 30% of grading to real merged PRs into OSS partner repos to test maintainer intent and regression risk.
