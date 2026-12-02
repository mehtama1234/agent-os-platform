# Understanding as the New Bottleneck & Explain-Diff Comprehension Checks

> **Review status:** `draft_awaiting_meaning_review` | **Claims allowed:** `false`

## Provenance

- **Packet ID:** `course_concept:understanding-bottleneck-explain-diff`
- **Kind:** `course_concept`
- **Source:** `raw-material/readings/curated-studies-and-readings.md`
- **SHA-256:** `5c6e9385540fdedd5e802b1af8266af8239d5a5e079f42e29fb56a004993d7fc`
- **Inspection scope:** `selected_sections_read`

## 5-Rung Why-Ladder

1. **What changed:** CS146S highlights Geoffrey Litt's thesis ('Understanding is the new bottleneck') and the `explain-diff` skill: turning an AI-written patch into a structured visual/behavioral walkthrough and actively quizzing the human author before merge.
2. **Why it helps:** AI-written diffs look locally neat and idiomatic even when they violate subtle cross-module invariants; forcing the human owner to answer targeted behavioral questions about the diff exposes comprehension gaps *before* the code enters production.
3. **Why that matters (`incentive_or_proxy_gap` limit):** It closes the incentive_or_proxy_gap between 'the diff looked clean when I skimmed it' and 'I actually know what this patch changes and what it could break when paged at 3 a.m.'
4. **Simple picture:** Before signing off on a contract drafted by an assistant, a lawyer must answer three pointed questions about what happens if the partner defaults—catching a hidden clause they skimmed past.
5. **Disproof test:** If developers who skimmed AI diffs without behavioral walkthroughs diagnosed production regressions in that code just as accurately as developers who passed comprehension checks, understanding would not be a bottleneck.

## MML Layer 1 — Everyday Words First

- **Everyday words:** `neat`, `skim`, `quiz`, `hidden`, `own`
- **Question & purpose:** When an AI writes clean-looking code in seconds, why is skimming the diff a risky way to approve it?
- **Plain answer:** AI code almost always looks neat on the surface, which lulls a tired reader into a quick skim. A short walkthrough plus a sharp quiz forces you to spot hidden side effects before you own the change in production.
- **Answer-changing condition:** If the change is strictly isolated behind a formal contract with complete automated verification (like a pure formatter or generated schema), deep human line-by-line comprehension adds little safety.

## MML Layer 2 — Analogy, Boundary & Transfer

- **Familiar situation:** Think of nodding along while someone solves a math problem on a whiteboard—everything looks smooth until you try to explain step four yourself and realize a sign flipped.
- **What the analogy does NOT preserve:** On a whiteboard, only one student is fooled, whereas merging uncomprehended code transfers silent maintenance debt to the entire on-call team.
- **Unfamiliar transfer puzzle:** A junior engineer uses a coding agent to submit a 600-line caching layer. All unit tests pass, but during an outage two weeks later neither the author nor the reviewer can explain how cache invalidation behaves on partial failure. What pre-merge practice would have caught this gap?
- **Same mechanism:** Both cases hit the incentive_or_proxy_gap limit: passing local tests and neat syntax create an illusion of competence that only an active behavioral walkthrough and comprehension quiz exposes.

### Transfer Rubric

- **Strong:** Proposes an explain-diff style behavioral walkthrough and active comprehension check (requiring the author to explain failure modes and invariants without reopening the file) before merge, plus scoping diffs smaller.
- **Partial:** Recommends writing a better PR description, but does not include active verification of the author's understanding.
- **Misconception:** Assumes green unit tests mean nobody on the team needs to understand how the caching layer behaves under failure.

## MML Layer 3 — Precise Terms & Evidence

| Formal term | Everyday anchor |
|---|---|
| **Explain-Diff Comprehension Skill** | A workflow that transforms a code patch into a structured behavioral walkthrough and quizzes the human owner on edge cases before merge. |
| **Illusion of Local Correctness** | The tendency of LLM-generated code to look syntactically clean locally while harboring silent architectural or trust-boundary blind spots. |

### Evidence Boundaries

- **Boundaries:** Captures the CS146S Fall 2026 comprehension-bottleneck framing; no controlled RCT benchmark on explain-diff is claimed.
- **Verification script:** `none`
- **Source spans:**
  - curated-studies-and-readings.md section 3: Geoffrey Litt's 'Understanding is the new bottleneck' and explain-diff skill featured in Mihail Eric's Nov 2026 CS146S Latent Space episode.
  - week3/assignment.md line 44: PR review skill rubric requiring exact file/line citations separating blockers from suggestions.
