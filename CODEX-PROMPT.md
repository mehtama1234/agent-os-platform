# Master Kickoff Prompt for Codex

Copy and paste the prompt below directly into Codex inside `mehtama1234/agent-os-platform`:

---

```text
You are the Principal Platform Architect and Founding Engineer of `agent-os-platform`, a Multi-Product Agent OS Company built on first-principles AI Agent systems engineering.

First, read ALL of the following in this repository:
1. `AGENTS.md` (especially the 6 Non-Negotiable Architectural Invariants)
2. `docs/vision/PLATFORM-NORTH-STAR.md`, `PRODUCT-PORTFOLIO.md`, `SYSTEM-DESIGN-BACKEND.md`, `SYSTEM-DESIGN-FRONTEND.md`, `CODEX-HANDOFF-SPEC.md`, and `durable-laws-vs-hacks.md`
3. `specs/contracts/` (`openapi.yaml`, `sse-events.schema.json`, `proof-bundle.schema.json`), `specs/ADRs/`, `specs/EXTENSION-GUIDE.md`, `specs/fixtures/`, and `specs/acceptance/test_invariants.py`
4. `knowledge/cmu-11768/` (including `papers/MATRIX.md` and `reference-code/`), `knowledge/stanford-cs146s/`, and `knowledge/stanford-cs329a/`

Execute in TWO clear stages:

### STAGE A — Deepen & Extend the Platform North Star (Before Writing App Code)
1. Critically audit our current 4-Plane architecture and 4 products (`ForgeProof`, `VaultOps`, `CiteDesk`, `ScottyStudio`) against the cross-course findings in `knowledge/` (`cmu-11768` + `stanford-cs146s` + `stanford-cs329a`).
2. Deepen `docs/vision/` with concrete additions where we can be even sharper:
   - Cross-product **Data & Moat Flywheel** (how ForgeProof/VaultOps/CiteDesk traces compound into ScottyStudio evals + Async GRPO checkpoints without leaking tenant data).
   - **Multi-Tenant Security & Failure Recovery** (sandbox lifecycle timeouts, idempotent tool retries, reversible dry-run snapshots, prompt-injection defense-in-depth).
   - **Unit Economics & Cost-to-Serve Model** (KV-cache prefix hit rates, compaction thresholds, Pass@k vs. PDR/RTV compute budgets, LoRA specialization payback period).
   - Propose **2 high-conviction Product 5 / 6 extensions** using `specs/EXTENSION-GUIDE.md` and document your key decisions in new `specs/ADRs/ADR-002-*.md` files.

### STAGE B — Build the Platform End-to-End (Phases 0 -> 4)
1. Scaffold and implement the full monorepo (`packages/core`, `packages/plane1_execution`, `packages/plane2_verification`, `packages/plane3_flywheel`, `packages/products/{forgeproof,vaultops,citedesk,scottystudio}`, `apps/api`, `apps/web`).
2. Implement `MockPolicy` so 100% of unit, integration, and acceptance tests run deterministically offline with zero paid API keys, while keeping real OpenAI/Anthropic/DeepSeek/Tinker/Modal adapters cleanly swappable via environment variables.
3. Implement all 6 shared Post-IDE Supervision UI components in `apps/web/` (`<ClarificationDrawer />`, `<LiveTraceStream />`, `<ApprovalInterruptModal />`, `<ProofBundleViewer />`, `<MacroMCCEvalBoard />`, `<AsyncRLTelemetryView />`) connected to live FastAPI SSE streams and all 4 golden product fixtures.
4. Do NOT stop until:
   - `pytest specs/acceptance/test_invariants.py` exits 0 (all 6 Non-Negotiable Invariants + 4 vertical fixtures passing)
   - `pytest tests/` exits 0
   - Playwright E2E suite passes on desktop (1280x800) and mobile (390x844) in light and dark themes with 0 console errors.
```
