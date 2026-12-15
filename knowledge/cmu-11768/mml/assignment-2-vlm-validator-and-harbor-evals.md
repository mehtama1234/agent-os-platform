# Why pair deterministic Harbor tests with a calibrated VLM judge and test both against deliberate mutants?

> **Status:** `draft_awaiting_meaning_review` · `claims_allowed: false` · **Everyday words:** grader, numbers, picture, decoy, gap

## Layer 1 — Everyday Puzzle & Plain Answer
**Puzzle:** How do you know when an automated chart grader is catching real mistakes instead of passing unreadable or faked figures?

A code grader checks exact numbers fast, while a vision grader checks whether the final picture is readable. Test your grader with two deliberate decoy solutions: one fake answer it must reject and one broken picture it still misses. That pair reveals the exact gap between what code tests prove and what human eyes catch.

**Answer-changing condition:** If the task has no visual or perceptual criteria and every success rule reduces to exact file outputs, deterministic container tests alone are enough.

## 5-Rung Why-Ladder (Fundamental Limit: `incentive_or_proxy_gap`)
1. **What changed:** Assignment 2 grades single data-visualization runs across four error families (execution_failure, wrong_data, wrong_chart, hard_to_read) using macro-MCC on a fixed VLM (Qwen3-VL-30B-A3B-Instruct-FP8), adds 5 adversarial out-of-distribution tasks across 3 fixed agents, packages them into Harbor containers requiring plot.py and plotted_values.json, and validates each verifier with mutant solutions (forgery, hardcoded, illegible, sum_crates).
2. **Why it helps:** MCC penalizes constant-class shortcuts under imbalanced errors, adversarial OOD tasks expose validator blind spots that seed runs hide, Harbor verifiers catch forged or wrong numbers deterministically, and the mandatory passing-mutant (such as illegible 2pt text) pinpoints exactly where deterministic assertions fail to guard visual quality.
3. **Why that matters:** It exposes and narrows the incentive_or_proxy_gap—the distance between a cheap automated test score (reward 1.0 on plotted_values.json) and true task quality as seen by a human reader.
4. **Simple picture:** A restaurant health inspector checks fridge temperatures with a digital thermometer and also tastes the soup; a decoy dish kept at the exact right temperature can still be too salty for any diner to eat.
5. **What would disprove it:** If deterministic unit tests on plotted_values.json and plot.py rejected every unreadable, overlapping, or low-contrast chart (scoring 0.0 on the illegible mutant) with zero false alarms, a separate VLM visual judge would add no value.

## Layer 2 — Familiar Example, Break Point & Transfer Check
- **Familiar situation:** A spell-checker marks a resume error-free because every word is in the dictionary, even though the font is 3pt gray text overlapping the margins.
- **Where the analogy breaks:** A spell-checker checks only static text strings, whereas a Harbor verifier executes container code and compares computed numeric arrays while still remaining blind to rendered pixel legibility.
- **Boundary / counterexample:** MCC measures binary family classification only—not whether the validator's written evidence is truthful—and small self-authored task sets can trigger insufficient-support warnings when a family never occurs.
- **Transfer puzzle:** A frontend agent team grades generated web dashboards solely with DOM unit tests that check whether every metric number appears in the HTML tree. *What decoy failure will still score 1.0 under those DOM tests, and how should the team combine deterministic checks with a calibrated judge?*
  - *Strong answer:* Identifies visual rendering failures (white text on white background, overlapping cards, off-screen clipping) that pass DOM text assertions with reward 1.0, and pairs deterministic DOM/data checks with a screenshot VLM judge calibrated via balanced MCC and OOD adversarial cases.
  - *Partial answer:* Notes that screenshots should also be checked, without naming a concrete passing decoy or a balanced metric like MCC for judge calibration.
  - *Common misconception:* Assumes 100% DOM unit-test pass rate guarantees the rendered dashboard is usable and visually legible.

## Layer 3 — Technical Names & Provenance
- **Technical names:** **Matthews Correlation Coefficient (macro-MCC)** (Balanced four-family grader score that penalizes constant-class shortcuts), **Harbor Containerized Verifier** (Self-contained sandbox running deterministic code and numeric checks), **Mutant Boundary Test (caught vs. illegible)** (Two decoy solutions proving what the code grader catches and what it misses)
- **Source:** `knowledge/cmu-11768/assignments/assignment-2-evals-harbor.md` (SHA-256: `e7b30362645f9555…`)
- **What proof does not establish:** High macro-MCC on public seed runs does not guarantee generalization to private unseen chart types, and passing Harbor oracle/mutant checks does not verify human label quality or report rigor.
