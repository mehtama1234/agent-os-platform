# Agentic Code Review & The Faros Paradox (+98% PRs, +91% Review Time)

> **Review status:** `draft_awaiting_meaning_review` | **Claims allowed:** `false`

## Provenance

- **Packet ID:** `course_concept:agentic-code-review-faros-paradox`
- **Kind:** `course_concept`
- **Source:** `raw-material/readings/curated-studies-and-readings.md`
- **SHA-256:** `5c6e9385540fdedd5e802b1af8266af8239d5a5e079f42e29fb56a004993d7fc`
- **Inspection scope:** `selected_sections_read`

## Deep Why Chain: From Symptom to Root Limit

1. **What changed:** CS146S Week 6 treats code review as a core systems problem. It anchors on the Faros study: teams with high AI adoption merged 98% more PRs while PR review time rose 91%. This pushes teams toward adversarial multi-agent pre-review and smaller scoped diffs.
2. **Why it helps:** AI speeds up code *generation* far faster than human *verification*. Seeing this gap shifts engineering effort away from faster typing. Teams invest instead in automated pre-merge filtering, smaller atomic PRs, and second-agent adversarial critique before a human opens the diff.
3. **Why that matters (**Late Signal** limit):** It exposes a direct **Late Signal** and **Bad Grader Score** collision. Doubling incoming diffs into a fixed human review queue creates congestion and pushes tired reviewers into rubber-stamping.
4. **Simple picture:** A team doubles its weekly pull requests while keeping the same two senior reviewers. The review queue backs up, and tired reviewers start approving large diffs without checking every branch.
5. **Disproof test:** If doubling AI-generated PR volume left median PR review time flat or lower with no increase in escaped production defects, human review bandwidth would not be the binding bottleneck.

## MML Layer 1 — Everyday Words First

- **Everyday words:** `queue`, `fast`, `read`, `pile`, `limit`
- **Question & purpose:** When AI lets developers open twice as many pull requests, why does getting code reviewed take nearly twice as long?
- **Plain answer:** Writing code got fast, but human time to read and verify changes did not grow. Sending twice as many diffs into the same review queue makes work pile up and stretches wait times. Raising output only helps once you shrink diff size and filter bugs before humans read them.
- **Answer-changing condition:** If automated tests and replay harnesses can verify a change's behavior end to end without line-by-line human reading, the human review queue stops being the binding limit.

## MML Layer 2 — Real-World Example, Boundary & Transfer

- **Real-world example:** A 12-person engineering team adopts coding agents and jumps from 30 to 60 pull requests per week. With only three staff engineers owning approvals, median review wait time nearly doubles.
- **Where a Simple Mental Model Breaks Down:** A simple queue delay appears to be a harmless wait. In code review, a rushed reviewer rubber-stamping a plausible-looking AI diff hides subtle trust-boundary defects that only surface weeks later in production.
- **Unfamiliar transfer puzzle:** An engineering VP celebrates that AI coding tools doubled weekly PRs per engineer, yet release velocity barely moved. Senior engineers now spend 60% of their day reviewing massive 1,500-line diffs. What metric exposed the bottleneck, and what two workflow changes relieve it?
- **Same mechanism:** Both cases hit the **Late Signal** limit of queueing theory. Speeding up generation without matching verification capacity creates review congestion. Relieving it requires smaller atomic diffs and automated adversarial pre-review gates.

### Transfer Rubric

- **Strong:** Identifies review-queue congestion (PR review time rising alongside PR volume) and explains why raw PR count is a misleading proxy. Proposes enforcing small atomic diffs plus deterministic test and adversarial-critic gates before human review.
- **Partial:** Notes that senior engineers are overloaded by large diffs and suggests smaller PRs, but misses automated pre-review verification or the queueing dynamic.
- **Misconception:** Assumes hiring faster typists or adding more code-generation seats will speed up overall release delivery.

## MML Layer 3 — Precise Terms & Evidence

| Formal term | Everyday anchor |
|---|---|
| **Faros Review-Time Paradox** | Empirical observation that high-AI-adoption teams merged 98% more PRs while PR review time grew 91%. |
| **Adversarial Critic Agent** | A second independent agent pass tasked specifically with finding edge-case flaws, trust-boundary gaps, and spec mismatches before human review. |

### Evidence Boundaries

- **Boundaries:** Faros figures (+98% PRs, +91% review time) come from Mihail Eric's public CS146S discussion; queue congestion under varying FP/review parameters is simulated in experiments/run_all.py.
- **Verification script:** `experiments/run_all.py`
- **Source spans:**
  - curated-studies-and-readings.md section 2: Faros study cited in Mihail Eric's Nov 2026 Latent Space CS146S discussion (+98% PRs merged, +91% PR review time).
  - cs146s-syllabus-2025-2026.json fall_2026.weeks[5]: Week 6 Agentic Code Review, Best Practices & Architectures with Silas Alberti (Cognition).
