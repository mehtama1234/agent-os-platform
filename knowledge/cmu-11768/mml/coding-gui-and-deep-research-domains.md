# How does the environment's feedback channel reshape coding, screen-clicking, and research agents?

> **Status:** Draft awaiting human meaning review · Claims not yet approved · **Everyday words:** clues, screen, test, shift, proof

## Layer 1 — Everyday Puzzle & Plain Answer
**Puzzle:** Why does an agent that fixes code smoothly still click the wrong web button or miss a hidden research footnote?

Code gives a clear test check after every small edit, while a live screen can shift layouts and a research question hides clues across several documents. Each domain fails when the helper acts without enough grounded clues. Pairing visual screens with page structure and running multi-round searches brings the missing proof into view.

**Answer-changing condition:** If a task lives inside a static, single-document environment where every answer is visible on turn 1, multi-round lookup and hybrid screen-plus-structure grounding add unnecessary steps.

## 5-Rung Why-Ladder (Fundamental Limit: **Missing Facts**)
1. **What changed:** Domain-specific agents match their observation and action tools to each environment: find-reproduce-edit-test loops for code, paired screenshot plus page-structure selectors for graphical interfaces, and multi-round citation-bound search loops for deep research.
2. **Why it helps:** Small targeted edits plus executable tests verify code changes right away. Combining screenshots with the page's underlying button tree keeps clicks accurate even when banners shift pixel coordinates. Follow-up search rounds fetch cross-referenced facts that were invisible on turn 1.
3. **Why that matters:** It directly attacks the **Missing Facts** limit: an agent cannot reliably edit code, click a shifting interface button, or cite a buried fact that never entered its grounded observation stream.
4. **Simple picture:** A plumber tests a tap before tightening one joint, an electrician checks both a photo and a labeled breaker map, and a reporter follows a footnote across three public filings.
5. **What would disprove it:** If one-shot whole-file rewrites without tests, pixel-only clicking under layout shifts, and single-query document lookup matched grounded multi-step loops across SWE-bench, OSWorld, and multi-hop question answering, domain-specific grounding would add pure delay.

## Layer 2 — Real-World Example, Break Point & Transfer Check
- **Real-world example:** Navigating an unfamiliar city with both street-level photos and a live transit map rather than a single outdated postcard.
- **Where a Simple Mental Model Breaks Down:** Physical streets do not rewrite themselves between steps, whereas dynamic web pages shift button coordinates mid-load and codebases can silently break distant callers from a one-line change.
- **Boundary / counterexample:** Domain grounding is bounded by test-suite coverage in coding, canvas-only apps that expose no underlying page-structure tree in screen control, and poisoned or incomplete web indexes in research.
- **Transfer puzzle:** A company builds one generic agent that clicks hardcoded `(x, y)` browser coordinates to download quarterly filings and runs a single top-5 document lookup to summarize debt risk. *Why will both stages break in production, and how should each be re-grounded?*
  - *Strong answer:* Replaces hardcoded coordinates with direct filing interfaces or semantic page-structure and accessibility selectors plus pre-action checks, and upgrades single-query lookup to multi-round retrieval that follows footnote and exhibit cross-references with citations.
  - *Common misconception:* Assumes higher-resolution screenshots and fetching more passages in one query alone solve dynamic layout shifts and multi-document cross-references.

## Layer 3 — Plain Technical Map & Provenance
- **Core mechanisms:** **Find-Reproduce-Edit-Verify Loop** (A four-step coding workflow anchored by immutable executable tests), **Hybrid Screen Grounding (Pixels + Page Structure Tree)** (Pairing screen images with the app's structured accessibility and element tree to survive layout shifts), **Multi-Round Deep Research Loop** (Iterative query refinement following newly discovered clues to cited proof)
- **Source:** `research/deep-surveys/coding-gui-and-deep-research-domains.md` (SHA-256: `ef6499986ac55b44…`)
- **What proof does not establish:** Domain grounding is bounded by test-suite coverage in coding, canvas-only apps without page-structure metadata in screen control, and poisoned or incomplete web indexes in research.
