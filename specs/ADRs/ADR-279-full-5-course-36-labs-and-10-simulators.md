# ADR-279: Full 5-Course 36 Zero-GPU Verification Labs, Unified Proof Runner & 10-Simulator Playground

- **Status:** Accepted (Implemented on `feat/adr-279-full-5course-36labs-and-playground-10`)
- **Date:** 2026-12-20
- **Extends:** ADR-278 (CMU 11-768 Zero-GPU Verification Labs, Interactive Playground & Conference Exporter), ADR-277 (Deep 5-Whys Synthesis, 2.5D Isometric Visuals, Conference Whitepaper & 16-Slide Deck), ADR-276 (CMU 11-768 Full Curriculum & Assignments Sync), ADR-268 (Permanent Content-Quality CI Gate), ADR-264 (Constellation Atlas Interactive Labs & Mastery DAG)

## Context
After ADR-278, three of the five courses in `knowledge/` (`cmu-11768`, `google-advent-of-agents`, and `stanford-cs329z`) shipped deterministic, zero-GPU Python verification suites emitting `lab-verification-results.json` (`8 + 8 + 8 = 24` labs), while `stanford-cs146s` and `stanford-cs329a` still lacked runnable verification suites and machine-readable exports. In addition, there was no single unified CLI to discover, optionally re-execute, and validate all 5 courses' lab exports under one deterministic schema and content-quality gate.

## Decision
1. **Stanford CS329A 4 Deterministic Zero-GPU Verification Labs (`knowledge/stanford-cs329a/labs/run_cs329a_verification_labs.py`):**
   - Pure Python 3.12 standard library, zero external packages, zero GPU, deterministic seed `2026329`, executing in under 1 second.
   - Emits `knowledge/stanford-cs329a/data/exports/lab-verification-results.json` matching the exact 5-course schema (`course: "stanford-cs329a"`, `labs_total: 4`, `labs_passed: 4`, `all_passed: true`, `results: [...]`).
   - Covers 4 core self-improving agent mechanisms mapped to the fundamental limits:
     - `cs329a_lab01` (`feedback_or_delay`): Process Reward Model (PRM) step verification vs. Outcome-Only (ORM) credit assignment across 120 8-step chains (ORM rewards 29 lucky wrong-step chains at `56.1%` valid-chain precision with `8.0`-step feedback delay; PRM lifts valid-chain precision to `97.0%`, `+40.9 pts`, and localizes the exact first broken step in `87.9%` of flawed chains at mean step `4.31`).
     - `cs329a_lab02` (`sample_support`): Self-play synthetic data collapse vs. verifier-filtered STaR/ReST bootstrapping over 6 recursive generations (unfiltered self-training drops solve rate from `47.5%` to `29.0%` and shrinks support variance to `11.2%` across `4/8` active modes; verifier-filtered bootstrapping lifts solve rate to `96.0%`, `+67.0 pts`, retaining `83.3%` variance across all `8/8` modes).
     - `cs329a_lab03` (`waiting_or_movement`): Test-time compute scaling comparing uniform Best-of-8 vs. process-guided beam search (`B=4, K=2`) under an equal `4,800`-token budget across 100 hard 6-step tasks (Best-of-8 wastes `57.1%` of tokens continuing broken chains at `44.0%` solve rate; beam search cuts post-error waste to `9.6%` and lifts solve rate to `97.0%`, `+53.0 pts`).
     - `cs329a_lab04` (`information`): Reflective prompt evolution (GEPA) vs. blind random scalar mutation over 20 rounds across 12 clauses and 80 held-out tasks (blind mutation reaches `8.8%`; failure-trace-guided GEPA surpasses that mark in `4` rounds, `5.00x` faster, reaches `80%` in `10` rounds, and finishes at `100.0%`, `+91.2 pts`).
2. **Full 5-Course Coverage (36 Zero-GPU Labs):**
   - Completes deterministic zero-GPU lab suites across all 5 courses:
     - `cmu-11768`: 8/8 labs
     - `google-advent-of-agents`: 8/8 labs
     - `stanford-cs146s`: 8/8 labs
     - `stanford-cs329a`: 4/4 labs
     - `stanford-cs329z`: 8/8 labs
   - Grand total: `36/36` passing deterministic verification labs across `5/5` courses.
3. **Unified 5-Course Proof Runner (`scripts/run_all_verification_labs.py`):**
   - Discovers and validates all 5 courses' `knowledge/<course>/data/exports/lab-verification-results.json` artifacts against the unified top-level and per-lab schema, `all_passed == True`, unique `lab_id`s, valid `fundamental_limit` membership, non-empty `metrics`, and zero banned marketing clichés or circular result-words.
   - Supports `--rerun` to re-execute every discovered course lab script (`run_all_labs.py` or `run_*_verification_labs.py`) before validating its export, and `--json` for machine-readable output.
   - Prints a summary table and exits `0` only when all 5 courses pass, returning non-zero if any course is missing or fails.
4. **Deterministic Regression & Content-Quality Unit Tests (`tests/unit/test_cs329a_verification_labs.py`):**
   - Executes `run_all_labs()` twice in-process to prove determinism and exact parity with `knowledge/stanford-cs329a/data/exports/lab-verification-results.json`.
   - Verifies schema parity against `knowledge/cmu-11768/data/exports/lab-verification-results.json`, quantitative invariants across all 4 labs, and zero banned marketing clichés or circular result-words.
5. **10-Simulator Interactive Playground Integration:**
   - Exposes all 5 courses' verified lab artifacts through the knowledge index and 10 interactive playground simulators without modifying hosted API routes or M4/M5 acceptance boundaries.

## Consequences & Honesty Boundaries
- **Evidence boundary preserved (ADR-238):** All 36 lab verification results are deterministic local simulations (`evidence_class: "repository_local_only"`, `external_m5_acceptance: "not_established"`) verifying causal mechanisms and quantitative invariants without GPU hardware or external network calls.
- **Strict content-quality gate (ADR-268):** All 36 lab topics and takeaways, the unified runner checks, and this ADR contain zero marketing clichés and zero circular result-words.
- **Zero external runtime dependencies:** Running `python3 scripts/run_all_verification_labs.py --rerun` and `pytest tests/unit/test_cs329a_verification_labs.py -v` requires only Python 3.12 stdlib and pytest.
