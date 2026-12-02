# How does the environment's feedback channel reshape coding, GUI, and research agents?

> **Status:** `draft_awaiting_meaning_review` · `claims_allowed: false` · **Everyday words:** clues, screen, test, shift, proof

## Layer 1 — Everyday Puzzle & Plain Answer
**Puzzle:** Why does an agent that fixes code smoothly still click the wrong web button or miss a hidden research footnote?

Code gives a clear test check after every small edit, while a live screen shifts layouts and a research question hides clues across several documents. Each domain fails when the helper acts without enough grounded clues. Pairing visual screens with page structure and running multi-round searches brings the missing proof into view.

## 5-Rung Why-Ladder (Fundamental Limit: `information`)
1. **What changed:** Vertical agents tailor observation and action grounding to each environment: localize-reproduce-diff-verify loops for code, hybrid pixel+DOM selectors for GUIs, and multi-hop citation-bound search loops for deep research.
2. **Why it helps:** Targeted diffs plus executable tests ground code edits, hybrid UI trees anchor clicks when banners shift coordinates, and follow-up queries fetch cross-referenced facts invisible at turn 1.
3. **Why that matters:** It directly attacks the information limit: an agent cannot reliably edit code, click a shifting UI element, or cite a buried fact that never entered its grounded observation stream.
4. **Simple picture:** A plumber testing a tap before tightening one joint, an electrician reading both a photo and a labeled breaker map, and a reporter following a footnote across three public filings.
5. **What would disprove it:** If one-shot whole-file rewrites without tests, pixel-only clicking under layout shifts, and single-query RAG matched grounded multi-step loops across SWE-bench, OSWorld, and multi-hop QA, domain-specific grounding would add pure latency.

## Layer 2 — Familiar Example, Break Point & Transfer Check
- **Familiar situation:** Navigating a new city with both street-level photos and a live transit map rather than a single outdated postcard.
- **Where the analogy breaks:** Physical streets do not rewrite themselves between steps, whereas dynamic web pages shift button coordinates mid-load and codebases can silently break distant callers from a one-line change.
- **Boundary / counterexample:** Domain grounding is bounded by test-suite coverage (coding), canvas-only apps without DOM metadata (GUIs), and poisoned or incomplete web indexes (research).
- **Transfer puzzle:** A company builds one generic agent that clicks hardcoded `(x, y)` browser coordinates to download quarterly filings and runs a single top-5 vector query to summarize debt risk. *Why will both stages break in production, and how should each be re-grounded?*
  - *Strong answer:* Replaces hardcoded coordinates with direct filing APIs or semantic DOM/accessibility selectors plus pre-action checks, and upgrades single-query RAG to multi-hop retrieval that follows footnote/exhibit cross-references with citations.
  - *Common misconception:* Assumes higher-resolution screenshots and a larger top-k alone solve dynamic layout shifts and multi-hop cross-references.

## Layer 3 — Technical Names & Provenance
- **Technical names:** **Localize-Reproduce-Edit-Verify Loop** (Four-step coding workflow anchored by immutable executable tests), **Hybrid GUI Grounding (Visual + Accessibility/DOM)** (Pairing screen images with structured UI trees to survive layout shifts), **Multi-Hop Deep Research Loop** (Iterative query refinement following newly discovered clues to cited proof)
- **Source:** `research/deep-surveys/coding-gui-and-deep-research-domains.md` (SHA-256: `ef6499986ac55b44…`)
- **What proof does not establish:** Domain grounding is bounded by test-suite coverage (coding), canvas-only apps without DOM metadata (GUIs), and poisoned or incomplete web indexes (research).
