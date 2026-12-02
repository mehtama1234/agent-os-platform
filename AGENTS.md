# Agent OS Platform — Engineering & Vision Standard (`AGENTS.md`)

This repository is the **Unified Agentic Monorepo** combining:
1. **`knowledge/`** — Curated first-principles agentic courses, 61-paper matrix, MML briefs, and reference code (`cmu-11768`, `stanford-cs146s`, `stanford-cs329a`, plus future agentic courses).
2. **`docs/vision/`** — Multi-Product Company Platform North Star (4-Plane Agent OS Substrate + 4 Vertical Products: `ForgeProof`, `VaultOps`, `CiteDesk`, `ScottyStudio`).
3. **`specs/`** — Machine-readable OpenAPI/JSON contracts, golden offline fixtures, ADRs, extension hooks, and executable red-green acceptance tests (`specs/acceptance/test_invariants.py`).
4. **`packages/` & `apps/`** — Implementation of Planes 1–4, 4 Vertical Products, FastAPI backend, and React 19 Post-IDE Supervision UI.

---

## 1. Two-Stage Mission for Codex
1. **Stage A — Deepen & Extend the North Star (`docs/vision/` + `specs/`):**
   - Synthesize across `knowledge/cmu-11768/`, `knowledge/stanford-cs146s/`, and `knowledge/stanford-cs329a/` to deepen multi-tenant isolation, cross-product data flywheel economics, failure-recovery state machines, and extension hooks for Product 5+.
   - Record any new architectural decisions as ADRs under `specs/ADRs/`.
2. **Stage B — Build End-to-End Against the Red-Green Verifier:**
   - Implement `packages/` (`core`, `plane1_execution`, `plane2_verification`, `plane3_flywheel`, `products/{forgeproof,vaultops,citedesk,scottystudio}`) and `apps/` (`api`, `web`).
   - Run `pytest specs/acceptance/test_invariants.py` and turn **every** acceptance test green offline via `MockPolicy` (zero paid API keys required), while keeping live OpenAI/Anthropic/DeepSeek/Tinker/Modal adapters swappable via `.env`.

---

## 2. Six Non-Negotiable Architectural Invariants (Never Violate)
1. **Zero Raw Credentials in Agent Sandboxes:** Secrets live strictly in Plane 1's Credential Proxy (`security_proxy.py`) behind deterministic policy caps (`max_amount_cents`, read-only SQL AST, locked test paths).
2. **Zero Unpinned Context Compaction:** Standing safety rules, user constraints, and task specs are pinned verbatim outside the summarized middle-turn window.
3. **Zero Prefix-Busting Dynamic Headers:** `[SYSTEM_PROMPT + PINNED_RULES + SKILL_METADATA_INDEX]` must remain byte-identical across turns to preserve ~85% KV-cache read savings.
4. **Zero String-Only RL Trajectories:** Every LLM turn logs exact `prompt_token_ids`, `output_token_ids`, `sampling_logprobs`, and `action_loss_mask` (TITO) with `extends_prev_turn` checked before stitching.
5. **Zero Uncalibrated Accuracy Dashboards:** Automated judges must be scored with **terminal-exclusion macro-MCC** (`macro_mcc == 0.0` for constant rubber-stampers) before gating deployments or rewards.
6. **Zero Silent Giant Diffs:** High-impact runs clarify ambiguity upfront (`<ClarificationDrawer />`) and ship with a machine-verified `<ProofBundleViewer />`.

---

## 3. Freedom-to-Extend Zones
While the 6 invariants above are locked, Codex is encouraged to **extend and innovate** in:
- Adding new vertical product adapters (`packages/products/<new_vertical>/`) following `specs/EXTENSION-GUIDE.md`.
- Designing richer deterministic verifier cages, Authority-Map linters, and hybrid DOM/visual selectors.
- Extending test-time search (`Pass@k`, Parallel-Distill-Refine, Recursive Tournament Voting, reversible tree search) and RL algorithms (GRPO, RLOO, DAPO, prefix-tree packing).
- Polishing the Post-IDE Supervision UX (`apps/web/`) for keyboard-first sub-30-second human verification.

---

## 4. Verification Commands
```bash
pytest specs/acceptance/test_invariants.py   # Must exit 0 (all 6 invariants + 4 product fixtures)
pytest tests/                                # Unit + FastAPI SSE + Proxy integration tests
pnpm --dir apps/web test:e2e                 # Playwright 1280x800 + 390x844, light/dark, 0 errors
```
