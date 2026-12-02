# Platform North Star: Multi-Product Agent OS Company Vision

> **Company Thesis:** *Model intelligence commoditizes every 6 months; **containment, verification, TITO trace data, and human-trust ergonomics** compound forever.*

## 1. Why Single-Vertical Agent Wrappers Die — And Why a 4-Plane Substrate Wins
Most AI agent startups build a thin prompt scaffold around a frontier LLM API for one vertical. Six months later, the foundation lab absorbs that scaffold's tricks into model weights (*Neubig's Harness-to-Weights rule*, CMU 11-768 L1), and the wrapper's moat evaporates.

A **Multi-Product Agent Company** wins by inverting the architecture:
- Build **one durable 4-Plane Agent OS Substrate** grounded in the **6 Fundamental Limits** (`boundary_constraint`, `waiting_or_movement`, `incentive_or_proxy_gap`, `information`, `sample_support`, `feedback_or_delay`).
- Launch **four flagship vertical products** on top of that single substrate, where each vertical plugs in only two domain-specific adapters:
  1. **A Scoped Action Space & Sandbox Runtime** (tools, APIs, containers, credential scopes).
  2. **An Immutable Domain Verifier Cage** (tests, schema checks, policy monitors, citation grounders).
- Every user session across all 4 products feeds **Token-In Token-Out (TITO) verified trajectories** back into the shared Eval & RL Flywheel—making every product faster, safer, and cheaper over time.

## 2. The 4-Plane Agent OS Architecture

```text
================================================================================
                     FOUR NORTH-STAR VERTICAL PRODUCTS
  [1. Verified Software Factory]      [2. Safe Enterprise Ops / CUA]
  [3. Evidence-Pinned Research Desk]  [4. Agent Eval & RL Flywheel Studio]
================================================================================
              | (Domain Action Adapter)          | (Domain Verifier Cage)
              v                                  v
================================================================================
                        SHARED AGENT OS SUBSTRATE
--------------------------------------------------------------------------------
PLANE 4 · POST-IDE TRUST & DELEGATION SURFACE        [Limit: information / delay]
  • Plan-First Ambiguity Clarification Drawer (ask 1 question before 20 turns)
  • Scoped Diff / Action Preview + Attached Verification Proof Bundles
  • Real-Time SSE Trajectory Stream + Interactive Human Approval Interrupts
--------------------------------------------------------------------------------
PLANE 3 · SELF-IMPROVING FLYWHEEL                    [Limit: feedback / support]
  • Fast Loop (Minutes): Proposer-Agent Harness & SKILL.md Optimizer + Regression Gate
  • Slow Loop (Weeks):   TITO Traces -> Action-Masked SFT -> Bounded-Staleness Async GRPO
  • Model-Upgrade Pruning: Auto-ablate old harness patches when base models upgrade
--------------------------------------------------------------------------------
PLANE 2 · VERIFICATION, EVAL & TITO TRACE PLANE      [Limit: incentive_or_proxy_gap]
  • Immutable TITO Trajectory Store (exact token IDs, logprobs, tool I/O, diffs)
  • Error-Family Macro-MCC Calibrated Judges (terminal exclusion; 0.000 on rubber-stamps)
  • Test-Time Distillation Engine (Pass@k + Parallel-Distill-Refine + RTV)
--------------------------------------------------------------------------------
PLANE 1 · EXECUTION, CONTEXT & SECURITY PLANE        [Limit: boundary / waiting]
  • Ephemeral MicroVM / Container Sandboxes (Modal / Firecracker / Docker)
  • Least-Privilege Credential Proxy (zero raw secrets inside agent containers)
  • Deterministic + Model-Based Runtime Tool-Call & Result Monitor
  • KV-Cache-Stable Prompt Compiler + Pinned-Rule Compaction + Progressive SKILL.md
================================================================================
```

## 3. How the Four Products Reinforce Each Other (The Multi-Product Flywheel)

The [cross-product operating model](CROSS-PRODUCT-OPERATING-MODEL.md) specifies the tenant boundary, evidence lineage, failure recovery and cost per verified resolution. Tenant authorization governs every stage of reuse.
1. **Product 1 (Software Factory)** and **Product 2 (Enterprise Ops)** generate high-volume, high-stakes production trajectories with hard deterministic verifiers (`pytest`, SQL/API schemas, financial caps).
2. **Product 3 (Deep Research Desk)** battles open-ended verification (`information` limit), pushing Plane 2's citation-grounding and PDR/RTV distillation engines to frontier quality.
3. **Product 4 (Eval & RL Flywheel Studio)** starts as our internal platform powering Products 1–3, then ships externally as the **"picks and shovels"** developer platform—monetizing the exact macro-MCC evaluation, harness-ablation, and bounded-staleness Async GRPO infrastructure that enterprises cannot build in-house.

## 4. Non-Negotiable Architectural Invariants (Company Constitution)
1. **Zero Raw Credentials Inside Agent Sandboxes:** Every external API key lives in Plane 1's Credential Proxy behind deterministic policy caps (e.g., max refund amount, read-only DB role).
2. **Zero Unpinned Context Compaction:** Standing safety rules, active user constraints, and task specs are structurally pinned outside the summarized middle-turn buffer.
3. **Zero Prefix-Busting Dynamic Headers:** Leading system prompts and skill catalogs are byte-stable across turns to preserve ~85% KV-cache read savings.
4. **Zero String-Only RL Logging:** Every LLM call stores exact token IDs and sampling logprobs (TITO) so trajectories stitch cleanly into SFT/RL without retokenization drift.
5. **Zero Uncalibrated Accuracy Dashboards:** Every automated judge is scored with error-family **terminal-exclusion macro-MCC** before it is allowed to gate deployments or reward training.
6. **Zero Silent Giant Diffs:** High-impact runs clarify ambiguity upfront and ship with an attached machine-verified proof bundle.
