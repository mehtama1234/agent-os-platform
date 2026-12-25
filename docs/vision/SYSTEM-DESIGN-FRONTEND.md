# Frontend & UX System Design: Post-IDE Async Supervision Surface

> **UX North Star:** *"Generation is cheap; human verification is scarce."* (CMU 11-768 L14, L19, L22).
> Every screen is engineered to **minimize human verification seconds per decision** across all 4 vertical products—never dumping walls of raw chat text or 800-line unverified diffs.

---

## 1. Shared Design System & Information Architecture

Built with **React 19 + TypeScript + Vite (or Next.js App Router) + Tailwind CSS + TanStack Query + EventSource (SSE)**, organized around **one unified shell** with 4 product workspaces sharing the same core supervision primitives:

```text
┌──────────────────────────────────────────────────────────────────────────────┐
│ Top Bar: [Agent OS Logo]  Workspace Switcher:                                │
│   [1. ForgeProof] [2. VaultOps] [3. CiteDesk] [4. ScottyStudio]  [Theme/Org] │
├────────────────────┬─────────────────────────────────────────────────────────┤
│ Left Rail          │ Main Supervision Canvas (Context-Aware by Run State)    │
│ • Active Runs      │                                                         │
│   (live badges:    │  State 1: CLARIFYING   -> Ambiguity Clarification Card  │
│    Needs Approval, │  State 2: PLANNING     -> Revisable Plan Proposal + DAG │
│    Verifying,      │  State 3: RUNNING      -> Live SSE Trace + KV/Cost Bar  │
│    Proof Ready)    │  State 4: PAUSED       -> Risk-Tiered Approval Modal    │
│ • Skill Catalog    │  State 5: VERIFIED     -> Proof Bundle & 1-Click Merge  │
│ • Eval Suites      │                                                         │
│ • RL Flywheel      │                                                         │
└────────────────────┴─────────────────────────────────────────────────────────┘
```

---

## 2. The 6 Shared Post-IDE Supervision Components (`packages/ui/`)

### 2.1 `<ClarificationDrawer />` *(Plane 4 — Pragmatic Ambiguity Gate)*
- Triggered when the agent detects underspecified requirements before burning 20 turns.
- Shows **at most 3 crisp multiple-choice / short-input questions** with a default recommended option and an explicit *"Why asking now saves ~15 turns"* note.
- Submitting calls `POST /v1/runs/{run_id}/clarify` and transitions the run cleanly into `planning`.

### 2.2 `<LiveTraceStream />` *(Plane 1 & 2 — Real-Time SSE Trajectory Viewer)*
- Consumes `GET /v1/runs/{run_id}/stream` via `EventSource` with automatic reconnect and last-event-ID replay.
- Displays a **compact timeline of structured turns** (never raw JSON dumps):
  - **Header Telemetry Pill Strip:** Live `KV-Cache Hit %`, `Active Context Tokens / 6,000 Compaction Bar`, `Loaded Skills (1–3 max)`, and `Total Cost ($)`.
  - **Compaction Event Marker:** Visually highlights when `compact_context()` fired and displays the **Pinned Rules Lock Badge** proving standing constraints survived verbatim.
  - **Expandable Exact-Token Inspector:** Toggle to inspect exact `token_ids`, `extends_prev_turn` badge (green = stitched, amber = split), and `action_loss_mask` shading.

### 2.3 `<ApprovalInterruptModal />` *(Plane 1 — Runtime Monitor & Proxy Gate)*
- Pops immediately when `monitor_verdict == "pause_approval"` (e.g., VaultOps refund > \$50, ForgeProof schema migration, CiteDesk external API call).
- Shows:
  1. **Exact Action & Deterministic Policy Check** (e.g., `stripe.refund.create($120)` — exceeds auto-cap `$50`).
  2. **Reversible Dry-Run / Before-After State Diff** (never an opaque tool name).
  3. **Monitor Reasoning & Risk Score** (rule triggered or model-monitor flag).
  4. **3 Actions:** `Approve Once` · `Edit Parameters` · `Block & Teach Rule` (creates a draft `SKILL.md` / policy rule).

### 2.4 `<ProofBundleViewer />` *(Plane 2 & 4 — Verification-First Deliverable)*
Tailored per vertical product, always structured around **proof before prose**:
- **ForgeProof (Coding):** Split view — Left: **Locked Reproduction Test** (`FAIL → PASS` log) + Authority-Map lint status; Right: **Minimal Scoped Diff** (<150 lines) + 3-bullet human verification checklist + `Approve & Merge PR`.
- **VaultOps (Enterprise Ops):** Action Audit Timeline + Credential Proxy Badge (*"Zero raw secrets exposed to sandbox"*) + Before/After SaaS state diff + Hybrid GUI screenshot with highlighted DOM selector bounding box.
- **CiteDesk (Deep Research):** Split-Pane Evidence Dossier — Left: Claim-numbered intelligence memo; Right: **Pinned Primary Source Viewer** (exact SEC filing / arXiv paper span + SHA-256 hash) + explicit *"What Proof Does Not Establish"* banner.

### 2.5 `<MacroMCCEvalBoard />` *(ScottyStudio — Calibrated Eval Dashboard)*
- Displays the **4-Family (or custom) Confusion Matrix & Balanced Grader Correlation Heatmap** (`execution_failure`, `wrong_data`, `wrong_chart`, `hard_to_read`).
- Explicitly renders **Naive Accuracy vs. Balanced Grader Correlation side by side** with an automatic **Rubber-Stamp Warning Banner** whenever a judge predicts a constant class (`MCC == 0.000`).
- Includes an **Observation A/B Experiment Comparator** (e.g., Board-only vs. Board+Legal-Moves) and a **`SKILL.md` Regression Matrix** flagging any skill that hurts on held-out tasks (highlighting SkillsBench-style regressions for 1-click pruning).

### 2.6 `<AsyncRLTelemetryView />` *(ScottyStudio — Flywheel Control Room)*
- Real-time charts for **Sync vs. Async GPU Utilization %**, **Rollout Length Straggler Histogram**, **Queue Staleness Distribution** (highlighting dropped rollouts above `max_staleness = 4`), **Sequence-Extension Stitch Ratio**, and **Held-Out Pass@k vs. Verifier Precision Curve** (visualizing the Bayes ceiling live).

---

## 3. Frontend State Machine & Failure Handling

```text
[idle] -> POST /v1/runs -> [clarifying] (optional)
       -> [planning] -> (user approves/edits plan) -> [running]
       -> [awaiting_approval] (on SSE approval_required) -> [running | blocked_by_monitor]
       -> [verifying] (Domain Verifier Cage runs) -> [succeeded (ProofBundle) | failed (Trace Diff)]
```

- **Zero Silent Failures:** Network drops, Modal sandbox timeouts, and tool-parse errors render as explicit structured timeline cards with 1-click `Retry Step` or `Fork from Checkpoint` (reversible branching).
- **Keyboard-First Review Velocity:** `j/k` navigates runs/turns, `a` approves safe pending action, `x` blocks, `p` toggles Proof Bundle vs. Raw Exact-Token Trace, `d` toggles light/dark theme.
