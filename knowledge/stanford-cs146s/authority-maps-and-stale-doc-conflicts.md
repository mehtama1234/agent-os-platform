# Authority Maps & Surviving Stale-Doc Contradictions (Switchyard Case Study)

> **Review status:** `draft_awaiting_meaning_review` | **Claims allowed:** `false`

## Provenance

- **Packet ID:** `course_concept:authority-maps-and-stale-doc-conflicts`
- **Kind:** `course_concept`
- **Source:** `raw-material/assignments/fall2026/week6/app/docs/adr/0009-at-least-once-delivery.md`
- **SHA-256:** `4039e755dafdd8c5f6f71b31854ea334bcec4cce1f0128dc3918cb4c18fa91e5`
- **Inspection scope:** `complete_source_read`

## Deep Why Chain: From Symptom to Root Limit

1. **What changed:** CS146S Fall 2026 Week 6 ships Switchyard, a multi-service codebase with deliberate doc drift. Its README.md and AGENTS.md state stale rules (at-most-once delivery, 5 retries, API-assigned IDs, bus v2). Accepted ADRs state the current truth (ADR-0009 at-least-once, 6 retries, ADR-0008 router-assigned IDs, bus v3), motivating Basis's Authority Map pattern.
2. **Why it helps:** An Authority Map ranks sources of truth explicitly—for example, runtime code and accepted dated ADRs override stale READMEs and legacy docs. The agent checks contradictions before coding instead of obediently implementing an obsolete AGENTS.md rule that breaks production.
3. **Why that matters (**Missing Facts** limit):** It resolves the **Missing Facts** limit of contradictory documentation in real aging repositories. Without an explicit precedence rule, an agent treats a confidently written stale instruction file as ground truth.
4. **Simple picture:** An engineer opens a legacy repo where the root guide says "5 retries" but a dated decision record says "6 retries." A written precedence list tells both humans and agents that the dated decision record wins.
5. **Disproof test:** If README.md and AGENTS.md in production repositories never drifted out of sync with newer architecture decisions and runtime code, agents would never need an authority hierarchy.

## MML Layer 1 — Everyday Words First

- **Everyday words:** `older`, `clash`, `rank`, `proof`, `truth`
- **Question & purpose:** When two files in the same project tell a coding helper opposite rules, how does it know which one is true today?
- **Plain answer:** Real projects always collect older notes that no one updated. When a top-level guide and a newer decision record clash, a helper that trusts the first file it reads breaks the system. A clear rank of proof tells the helper which record holds the current truth.
- **Answer-changing condition:** If the team itself disagrees on which document is current, no ranking rule can save the helper until humans settle the conflict and update the stale file.

## MML Layer 2 — Real-World Example, Boundary & Transfer

- **Real-world example:** In the Switchyard repo, `AGENTS.md` still specifies at-most-once delivery and bus v2, while accepted `ADR-0009` enforces at-least-once delivery and bus v3. An Authority Map directs the agent to trust `ADR-0009` and active contracts first.
- **Where a Simple Mental Model Breaks Down:** A human engineer naturally checks git history or asks a teammate when two docs conflict. A coding agent often reads `AGENTS.md` first and treats its imperative rules as binding unless instructed to cross-check ADRs and contracts.
- **Unfamiliar transfer puzzle:** A legacy payment repo has a root AGENTS.md saying 'never retry failed webhooks,' a README listing 4 retry waits, and a dated 2026 ADR switching to 6 retries after 61 customer complaints. A coding agent edits the worker to delete retries. Why did it fail, and what structural artifact prevents this?
- **Same mechanism:** Both cases hit the **Missing Facts** limit of context conflict. The agent obeyed a prominent stale file without an Authority Map ranking dated accepted ADRs, active schemas, and passing evaluation harnesses above prose summaries.

### Transfer Rubric

- **Strong:** Diagnoses stale-doc context conflict (AGENTS.md/README vs. accepted dated ADR) and proposes an explicit Authority Map ranking runtime contracts and accepted ADRs over prose summaries. Also requires reconciling or pruning stale rules in AGENTS.md.
- **Partial:** Notices the contradiction and suggests updating AGENTS.md, but does not establish a general source-of-truth hierarchy for future drift.
- **Misconception:** Assumes AGENTS.md should always win because it was written specifically for coding agents.

## MML Layer 3 — Precise Terms & Evidence

| Formal term | Everyday anchor |
|---|---|
| **Authority Map** | An explicit precedence list telling an agent which artifacts (tests, schemas, dated ADRs, code, READMEs) win when sources disagree. |
| **Architecture Decision Record (ADR)** | A dated, immutable engineering record capturing why a system invariant changed and which older rule it superseded. |

### Evidence Boundaries

- **Boundaries:** Directly verified from three pinned files inside Switchyard (raw-material/assignments/fall2026/week6/app/).
- **Verification script:** `experiments/run_all.py`
- **Source spans:**
  - week6/app/AGENTS.md lines 18-22: Claims 'At most once', 5 retries (30s/2m/10m/1h), 'api assigns ids', and 'Bus messages are version 2'.
  - week6/app/README.md lines 24-30: Claims 'At most once' and different retry waits (10s/1m/5m/30m).
  - week6/app/docs/adr/0009-at-least-once-delivery.md lines 1-29: Accepted 2026-01-13, supersedes ADR-0003 with at-least-once delivery, 6 attempts (up to 6h), and router-assigned delivery IDs (ADR-0008) after ~2,300 lost attempts and 61 merchant complaints.
