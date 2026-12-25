# Stanford CS329Z: Engineering AI Agents (Fall 2026)

Curated first-principles knowledge pack for **Stanford CS329Z: Engineering AI Agents** (Diyi Yang, Michael Ryan, John Yang — `https://cs329z.stanford.edu/`), pinned with SHA-256 provenance and mapped directly onto the **4-Plane `agent-os-platform` Substrate**.

## 1. Pinned Primary Corpus
- **17 Slide Decks (`1,491` pages total)** in `slides-digests/` (`lecture01.md`–`lecture13.md`, `lecture15.md`, `lecture17.md`–`lecture19.md`), each pinned to its Stanford PDF URL and SHA-256 hash in `slides-digests/manifest.json`.
- **38 arXiv Papers** in `papers/cs329z-38-paper-matrix.md` and `papers/manifest.json` (with exact arXiv IDs, publication dates, and abstract SHA-256 hashes), spanning ReAct, CoALA, MemGPT, ColBERT, Toolformer, Gorilla, CodeAct, DSPy, MIPROv2, GEPA, group-ranked reward training (`GRPO`), LIMA, SWE-bench, SWE-agent, SWE-smith, OpenHands, Terminal-Bench, MAST, PrivacyLens, Contextualized Privacy Defense, Agentic Deanonymization, GUM, and AutoMetrics.
- **93 Reference Code Files** in `reference-code/` (`assignment1-harness/`, `assignment2-harness/`, `lecture5-frameworks/`) indexed with per-file SHA-256 hashes in `reference-code/manifest.json`.

## 2. Eight Thematic Modules & Fundamental Limits

| Module | Lectures | Core Topics & Anchor Papers | Fundamental Limit | Verification Lab |
| :--- | :--- | :--- | :--- | :--- |
| **1. Compound AI & Context Budgets** | L01–L02 | Compound AI routing, frontier escalation, quadratic multi-turn prefill & saved prompt math prefix stability | `waiting_or_movement` | `labs/lab01_compound_ai_context_budget.py` |
| **2. Hybrid Search-Grounded Reading & MCP Tool Routing** | L03–L04 | Exact-word search + dense meaning search + rank-blended merging, ColBERT, progressive MCP tool discovery | `information` | `labs/lab02_hybrid_rag_rrf_mcp_routing.py` |
| **3. Scaffolds, ACI & Observation Masking** | L05–L06, L18 | Sliding-window observation masking vs. AI text model summarization, SWE-agent ACI, framework harness tax | `waiting_or_movement` | `labs/lab03_observation_masking_harness_tax.py` |
| **4. Tiered Memory & Multi-Agent Failures** | L07–L08 | CoALA / MemGPT working-episodic-semantic-procedural memory, MAST failure compounding (`2503.13657`, `2512.08296`) | `feedback_or_delay` | `labs/lab04_memory_tiers_and_mast_failure_compounding.py` |
| **5. Reflective Prompt & Policy Optimization** | L09 | DSPy, MIPROv2, GEPA reflective trade-off frontier evolution (`2507.19457`) vs. scalar-reward group-ranked training (`2402.03300`) | `feedback_or_delay` | `labs/lab05_gepa_pareto_vs_scalar_rl.py` |
| **6. Agent Data Flywheels & Active Selection** | L11–L12 | Verifier-gated deduplication, difficulty/diversity strata, LIMA (`2305.11206`), SWE-smith (`2504.21798`) | `sample_support` | `labs/lab06_data_flywheel_active_selection.py` |
| **7. Four-Tuple Eval, `Pass^k` & Judge Calibration** | L10, L13, L15 | Terminal-Bench/Harbor (`2601.11868`), `Pass@k` vs. `Pass^k`, model-as-a-judge correlation (`2404.12272`), tinyBenchmarks, AutoMetrics | `incentive_or_proxy_gap` | `labs/lab07_four_tuple_pass_at_k_vs_pass_power_k.py` |
| **8. Contextual Privacy & Proactive Agents** | L17, L19 | Contextual Integrity (`2409.00138`, `2603.02983`), agentic deanonymization (`2601.05918`), GUM & mixed-initiative gating | `boundary_constraint` | `labs/lab08_contextual_privacy_and_mixed_initiative.py` |

## 3. Eight Deterministic Zero-GPU Python Verification Labs

All 8 labs live in `labs/`, use pure Python standard library with fixed random seeds, require zero GPU, and expose `simulate() -> dict` returning `{"lab_id", "topic", "fundamental_limit", "metrics", "takeaway"}`.

Run all 8 labs and regenerate `data/exports/lab-verification-results.json`:

```bash
python3 knowledge/stanford-cs329z/labs/run_all_labs.py
```

| Lab | Verified Quantitative Signal |
| :--- | :--- |
| `cs329z_lab01` | Compound routing + verifier escalation matches monolithic frontier solve rate (`88.2%` vs. `87.5%`) at `55.0%` lower cost; prefix saved prompt math cuts 20-turn prefill movement by `91.7%`. |
| `cs329z_lab02` | Rank-blended merging lifts Recall@5 to `68.3%` vs. exact-word search (`42.5%`) and dense meaning search (`42.9%`); routed top-6 MCP discovery cuts tool-schema prompt tokens by `85.8%` and lifts accuracy from `53.3%` to `93.0%`. |
| `cs329z_lab03` | Observation masking (`W=4`) cuts trajectory tokens by `53.2%` vs. unbounded history and `10.0%` vs. AI text model summarization at `80.0%` solve rate; bloated orchestration wrappers add a `10.9%` harness tax. |
| `cs329z_lab04` | Tiered memory with supersession lifts recall precision from `68.7%` to `88.7%`; naive 6-agent handoffs collapse success from `85.4%` (1 agent) to `27.2%` unless gated by typed checkpoint verifiers (`78.0%`). |
| `cs329z_lab05` | Trace-guided GEPA reflective evolution reaches `0.927` in `120` rollouts vs. `0.533` for 1-bit scalar RL (`16.7x` sample-efficiency gain) while maintaining a `15`-candidate best trade-off frontier. |
| `cs329z_lab06` | Verifier-gated, deduplicated, stratum-balanced selection (`500` traces) reaches `97.2%` eval score vs. `82.4%` for `5,000` raw traces (`+14.8 pts` at `10x` lower data volume) by eliminating `29.6%` noisy imitation leakage. |
| `cs329z_lab07` | At `p = 0.70`, `Pass@5 = 99.8%` masks a `Pass^5 = 16.8%` production reliability collapse; an uncalibrated judge scores `82.8%` raw accuracy with only `0.291` MCC vs. `0.884` MCC after calibration. |
| `cs329z_lab08` | Runtime Contextual Integrity gating cuts privacy leakage from `15.7%` to `2.7%` (`96.0%` utility retained; 7 linked quasi-identifiers push deanonymization risk to `88.3%`); expected-utility mixed-initiative gating lifts net utility to `341.2` vs. `-707.0` (always-act) and `195.0` (always-ask). |

## 4. Direct Mapping onto `agent-os-platform` Planes 1–4

- **Plane 1 · Execution, Context & Security Plane (`boundary_constraint` / `waiting_or_movement`)**:
  - Compound model routing, stable-prefix saved prompt math compilation, and sliding-window observation masking (`lab01`, `lab03`).
  - Hybrid exact-word + dense meaning + rank-blended retrieval and progressive top-k MCP tool discovery (`lab02`).
  - Runtime Contextual Integrity egress gates and quasi-identifier redaction outside prompts (`lab08`).
- **Plane 2 · Verification, Eval & Exact-Token Trace Plane (`incentive_or_proxy_gap`)**:
  - Four-tuple evaluation (`outcome`, `efficiency`, `safety`, `cost`) reporting `Pass^k` reliability alongside `Pass@k` capability (`lab07`).
  - Human-aligned rubric + deterministic verifier judges gated on MCC rather than raw accuracy, plus stratified tinyBenchmarks anchors (`lab07`).
  - Typed verifier checkpoints at multi-agent handoff boundaries to stop MAST failure compounding (`lab04`).
- **Plane 3 · Self-Improving Flywheel (`feedback_or_delay` / `sample_support`)**:
  - Fast loop: GEPA reflective trace-guided best trade-off frontier evolution for prompt/harness programs (`lab05`).
  - Slow loop: Verifier-gated, deduplicated, stratum-balanced trajectory curation before SFT/RL weight updates (`lab06`).
  - Tiered cross-session memory with conflict supersession (`lab04`).
- **Plane 4 · Post-IDE Trust & Delegation Surface (`information` / `boundary_constraint`)**:
  - Decision-theoretic mixed-initiative gating (`act_silently` vs. `ask_user` vs. `do_nothing`) calibrated to confidence, action irreversibility, and human interruption cost (`lab08`).
  - Transparent proof bundles and minimal ACI affordances that keep human verification time low (`lab03`, `lab07`).
