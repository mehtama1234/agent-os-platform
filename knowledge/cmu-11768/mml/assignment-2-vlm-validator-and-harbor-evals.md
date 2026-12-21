# Why pair deterministic Harbor tests with a calibrated vision grader and test both against deliberate decoys?

> **Status:** Draft awaiting human meaning review · Claims not yet approved · **Everyday words:** grader, numbers, picture, decoy, gap

## Layer 1 — Everyday Puzzle & Plain Answer
**Puzzle:** How do you know when an automated chart grader is catching real mistakes instead of passing unreadable or faked figures?

A code grader checks exact numbers fast, while a vision grader checks whether the final picture is readable. Test your grader with two deliberate decoy solutions: one fake answer it must reject and one broken picture it still misses. That pair reveals the exact gap between what code tests prove and what human eyes catch.

**Answer-changing condition:** If the task has no visual or perceptual criteria and every success rule reduces to exact file outputs, deterministic container tests alone are enough.

## 5-Rung Why-Ladder (Fundamental Limit: **Bad Grader Score**)
1. **What changed:** Assignment 2 grades single data-chart runs across four error types (crashed runs, wrong data, wrong chart type, and hard-to-read visuals) using a balanced hit-and-miss correlation score on a fixed vision-and-text model (Qwen3-VL-30B-A3B-Instruct-FP8). It adds 5 adversarial unseen tasks across 3 fixed agents, packages them into Harbor containers requiring a plotting script and a saved values file, and tests each verifier against decoy solutions (forged outputs, hardcoded numbers, tiny unreadable text, and wrong crate sums).
2. **Why it helps:** A balanced hit-and-miss score penalizes constant-class shortcuts when errors are rare. Adversarial unseen tasks expose grader blind spots that seed runs hide. Harbor container checks catch forged or wrong numbers deterministically, and the required passing decoy (such as unreadable 2pt text) pinpoints exactly where code assertions fail to guard visual quality.
3. **Why that matters:** It exposes and narrows the **Bad Grader Score** limit—the distance between a cheap automated test score (reward `1.0` on the saved values file) and true task quality as seen by a human reader.
4. **Simple picture:** A health inspector checks a restaurant fridge with a digital thermometer and also tastes the soup; a decoy dish held at the exact right temperature can still be too salty for any diner to eat.
5. **What would disprove it:** If deterministic unit tests on the saved values file and plotting script rejected every unreadable, overlapping, or low-contrast chart (scoring `0.0` on the unreadable decoy) with zero false alarms, a separate vision grader would add no value.

## Layer 2 — Real-World Example, Break Point & Transfer Check
- **Real-world example:** A spell-checker marks a resume error-free because every word is in the dictionary, even though the font is 3pt gray text overlapping the page margins.
- **Where a Simple Mental Model Breaks Down:** A spell-checker checks only static text strings, whereas a Harbor verifier executes container code and compares computed numeric arrays while still remaining blind to rendered pixel legibility.
- **Boundary / counterexample:** A balanced correlation score measures binary error-type classification only—not whether the grader's written evidence is truthful—and small self-authored task sets can lack enough examples when an error type never occurs.
- **Transfer puzzle:** A web-interface team grades generated dashboards solely with page-structure unit tests that check whether every metric number appears in the HTML text. *What decoy failure will still score `1.0` under those tests, and how should the team combine deterministic checks with a calibrated grader?*
  - *Strong answer:* Identifies visual rendering failures (white text on white background, overlapping cards, off-screen clipping) that pass HTML text checks with reward `1.0`, and pairs deterministic data checks with a screenshot vision grader calibrated via a balanced hit-and-miss correlation score and adversarial unseen cases.
  - *Partial answer:* Notes that screenshots should also be checked, without naming a concrete passing decoy or a balanced hit-and-miss metric for grader calibration.
  - *Common misconception:* Assumes a 100% HTML unit-test pass rate guarantees the rendered dashboard is usable and visually legible.

## Layer 3 — Plain Technical Map & Provenance
- **Core mechanisms:** **Balanced Four-Family Correlation Score** (A hit-and-miss correlation score averaged across all four error types that penalizes constant-class shortcuts), **Harbor Containerized Verifier** (A self-contained sandbox running deterministic code and numeric checks), **Decoy Boundary Test (caught vs. unreadable)** (Two decoy solutions proving what the code grader catches and what it misses)
- **Source:** `knowledge/cmu-11768/assignments/assignment-2-evals-harbor.md` (SHA-256: `e7b30362645f9555…`)
- **What proof does not establish:** High balanced correlation on public seed runs does not guarantee generalization to private unseen chart types, and passing Harbor reference and decoy checks does not verify human label quality or report rigor.
