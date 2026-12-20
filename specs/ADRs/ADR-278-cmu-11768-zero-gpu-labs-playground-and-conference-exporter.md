# ADR-278: CMU 11-768 Zero-GPU Verification Labs, Interactive Playground & Conference Exporter

- **Status:** Accepted (Implemented on `feat/adr-278-cmu-labs-playground-conference-exporter`)
- **Date:** 2026-12-20
- **Extends:** ADR-277 (Deep 5-Whys Synthesis, 2.5D Isometric Visuals, Conference Whitepaper & 16-Slide Deck), ADR-276 (CMU 11-768 Full Curriculum & Assignments Sync), ADR-268 (Permanent Content-Quality CI Gate), ADR-264 (Constellation Atlas Interactive Labs & Mastery DAG)

## Context
Following ADR-276 and ADR-277, `knowledge/cmu-11768/` contained the complete CMU 11-768 Fall 2026 curriculum, Assignments 1–3 specifications, 5-Rung Why-Ladder + 3-Layer MML briefs, whitepaper, and 16-slide conference deck. Unlike `knowledge/stanford-cs329z/`, however, CMU 11-768 did not yet ship a standalone, deterministic, zero-GPU Python verification suite emitting `lab-verification-results.json` to back the core quantitative claims across Assignments 1–3 and Lectures 3–22 with reproducible local simulations.

## Decision
1. **Eight Deterministic Zero-GPU Verification Labs (`knowledge/cmu-11768/labs/run_cmu_verification_labs.py`):**
   - Pure Python 3.12 standard library, zero external packages, zero GPU, deterministic seed `202611768`, executing in under 1 second.
   - Emits `knowledge/cmu-11768/data/exports/lab-verification-results.json` matching the exact top-level and per-lab schema of `knowledge/stanford-cs329z/data/exports/lab-verification-results.json` (`course: "cmu-11768"`, `labs_total: 8`, `labs_passed: 8`, `all_passed: true`, `results: [...]`).
   - Covers all 8 core CMU 11-768 mechanisms mapped to the 6 fundamental limits:
     - `cmu_lab01` (`waiting_or_movement`): Immutable Prefix KV-Cache (`84.6%` cached prefix token savings over 12 turns: `245,100` vs. `37,750` prefill tokens) and `COMPACT_THRESHOLD=6000` context compaction.
     - `cmu_lab02` (`information`): Progressive-Disclosure Skills YAML frontmatter catalog + on-demand `invoke_skill` vs. full-prompt dumping across 12 skills (`0` unloaded-skill leaks, `84.7%` prompt token reduction).
     - `cmu_lab03` (`information`): 4-Way Chess Observation A/B (board-only vs. board + enumerated legal moves) across `DeepSeek-V4-Flash` and `GPT-OSS`.
     - `cmu_lab04` (`incentive_or_proxy_gap`): Harbor containerized mutation testing (`oracle: 1.0`, `nop: 0.0`, `forgery/hardcoded/sum_crates: 0.0`, `illegible: 1.0` blindspot) plus exact per-family and Macro-MCC VLM judge calibration.
     - `cmu_lab05` (`boundary_constraint`): Token-In-Token-Out (TITO) exact token-ID stitching (`0` drift, `100.0%` logprob alignment) vs. string detokenization cross-boundary BPE merge drift.
     - `cmu_lab06` (`sample_support`): ScottyRL `REINFORCE (G=1)` vs. `Sync GRPO (G=8)` vs. `Async stale4_noiw` (variance explosion/drift) vs. `Async stale4_iw` (clipped importance weighting + bounded queue GPU utilization lift).
     - `cmu_lab07` (`incentive_or_proxy_gap`): `pass^k` consecutive reliability vs. `pass@1` capability over `k=10` runs (consistent 60% specialist `pass^10 = 0.60` vs. noisy 80% generalist `pass^10 = 0.8^10 = 0.1074`).
     - `cmu_lab08` (`feedback_or_delay`): Emergent multi-agent protocol drift under tightening turn budgets (free-text auditability collapse into opaque shorthand) vs. typed handoff contracts (`100.0%` human auditability, `0.0%` silent misreads).
2. **Deterministic Regression & Content-Quality Unit Tests (`tests/unit/test_cmu_verification_labs.py`):**
   - Runs `run_all_labs()` in-process twice to prove determinism and exact parity with `knowledge/cmu-11768/data/exports/lab-verification-results.json`.
   - Enforces schema parity against `stanford-cs329z`, valid `fundamental_limit` membership, quantitative invariants for all 8 labs, and zero banned marketing clichés or circular result-words in any `topic` or `takeaway`.
3. **Interactive Playground & Conference Exporter Integration Scope:**
   - Provides the machine-readable `lab-verification-results.json` artifact consumed by downstream interactive playground cards and conference deck exporters without modifying hosted API routes or M4/M5 acceptance boundaries.

## Consequences & Honesty Boundaries
- **Evidence boundary preserved (ADR-238):** All lab metrics are deterministic local simulations (`evidence_class: "repository_local_only"`, `external_m5_acceptance: "not_established"`) designed to verify causal mechanisms and invariants without requiring GPU hardware or external network access.
- **Strict content-quality gate (ADR-268):** All lab topics, takeaways, and this ADR contain zero marketing clichés and zero circular result-words.
- **Zero external runtime dependencies:** Running `python3 knowledge/cmu-11768/labs/run_cmu_verification_labs.py` and `pytest tests/unit/test_cmu_verification_labs.py -v` requires only Python 3.12 stdlib and pytest.
