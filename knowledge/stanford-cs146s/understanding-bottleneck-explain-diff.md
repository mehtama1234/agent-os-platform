# Understanding as the New Bottleneck & Explain-Diff Comprehension Checks

> **Review status:** `draft_awaiting_meaning_review` | **Claims allowed:** `false`

## Provenance

- **Packet ID:** `course_concept:understanding-bottleneck-explain-diff`
- **Kind:** `course_concept`
- **Source:** `raw-material/readings/curated-studies-and-readings.md`
- **SHA-256:** `5c6e9385540fdedd5e802b1af8266af8239d5a5e079f42e29fb56a004993d7fc`
- **Inspection scope:** `selected_sections_read`

## Deep Why Chain: From Symptom to Root Limit

1. **What changed:** CS146S highlights Geoffrey Litt's thesis ('Understanding is the new bottleneck') and the `explain-diff` skill. It turns an AI-written patch into a structured behavioral walkthrough and actively quizzes the human author before merge.
2. **Why it helps:** AI-written diffs look locally neat and idiomatic even when they violate subtle cross-module invariants. Forcing the human owner to answer targeted behavioral questions about the diff exposes comprehension gaps *before* the code enters production.
3. **Why that matters (**Bad Grader Score** limit):** It closes the **Bad Grader Score** gap between 'the diff looked clean when I skimmed it' and 'I actually know what this patch changes and what it could break when paged at 3 a.m.'
4. **Simple picture:** Before merging a 400-line AI-generated PR, the author runs `explain-diff` and answers three questions about failure modes—catching an unhandled timeout they skimmed past.
5. **Disproof test:** If developers who skimmed AI diffs without behavioral walkthroughs diagnosed production regressions in that code just as accurately as developers who passed comprehension checks, understanding would not be a bottleneck.

## MML Layer 1 — Everyday Words First

- **Everyday words:** `neat`, `skim`, `quiz`, `hidden`, `own`
- **Question & purpose:** When an AI writes clean-looking code in seconds, why is skimming the diff a risky way to approve it?
- **Plain answer:** AI code almost always looks neat on the surface, which lulls a tired reader into a quick skim. A short walkthrough plus a sharp quiz forces you to spot hidden side effects before you own the change in production.
- **Answer-changing condition:** If the change is strictly isolated behind a formal contract with complete automated verification (such as a pure formatter or generated schema), deep human line-by-line comprehension adds little safety.

## MML Layer 2 — Real-World Example, Boundary & Transfer

- **Real-world example:** An engineer skims a clean-looking AI pull request for a retry queue and prepares to approve it. Running `explain-diff` asks what happens when the worker restarts mid-batch, exposing a missing idempotency check.
- **Where a Simple Mental Model Breaks Down:** Skipping a comprehension check seems to be a personal shortcut that only affects the author. In production software, merging uncomprehended code transfers silent maintenance debt to the entire on-call team.
- **Unfamiliar transfer puzzle:** A junior engineer uses a coding agent to submit a 600-line caching layer. All unit tests pass, but during an outage two weeks later neither the author nor the reviewer can explain how cache invalidation behaves on partial failure. What pre-merge practice would have caught this gap?
- **Same mechanism:** Both cases hit the **Bad Grader Score** limit. Passing local tests and neat syntax create an illusion of competence that only an active behavioral walkthrough and comprehension quiz exposes.

### Transfer Rubric

- **Strong:** Proposes an `explain-diff` behavioral walkthrough and active comprehension check before merge (requiring the author to explain failure modes and invariants without reopening the file), plus scoping diffs smaller.
- **Partial:** Recommends writing a better PR description, but does not include active verification of the author's understanding.
- **Misconception:** Assumes green unit tests mean nobody on the team needs to understand how the caching layer behaves under failure.

## MML Layer 3 — Precise Terms & Evidence

| Formal term | Everyday anchor |
|---|---|
| **Explain-Diff Comprehension Skill** | A workflow that transforms a code patch into a structured behavioral walkthrough and quizzes the human owner on edge cases before merge. |
| **Illusion of Local Correctness** | The tendency of AI-generated code to look syntactically clean locally while harboring silent architectural or trust-boundary blind spots. |

### Evidence Boundaries

- **Boundaries:** Captures the CS146S Fall 2026 comprehension-bottleneck framing; no controlled RCT benchmark on explain-diff is claimed.
- **Verification script:** `none`
- **Source spans:**
  - curated-studies-and-readings.md section 3: Geoffrey Litt's 'Understanding is the new bottleneck' and explain-diff skill featured in Mihail Eric's Nov 2026 CS146S Latent Space episode.
  - week3/assignment.md line 44: PR review skill rubric requiring exact file/line citations separating blockers from suggestions.
