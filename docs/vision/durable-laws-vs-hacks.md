# Durable Engineering Laws vs. Temporary Harness Patches

> **Strategic Rule for a Multi-Product Agent Company:** Never build company equity on temporary workarounds that base-model labs will absorb into weights within 6–12 months. Build the shared platform substrate strictly on **Durable Laws** and **Active Systems Moats**.

## 1. Durable Laws (Survive Every Model Generation)
These stem from physics, probability, formal languages, or information theory—no larger base model repeals them:

| Law | Fundamental Limit | Exact Evidence in This Repo | Platform Design Consequence |
| :--- | :--- | :--- | :--- |
| **Quadratic Multi-Turn Prefill** | `waiting_or_movement` | `L3`, `labs/lab02` (245k broken-prefix vs. 37.8k cached tokens, **84.6%** savings) | Every agent prompt must be compiled with an immutable leading prefix and append-only tail; dynamic state never enters line 1. |
| **Syntax ≠ Truth or Safety** | `boundary_constraint` | `L2`, `L13`, `labs/lab01` & `lab07` (38.0% prompt-only escape vs. 1.5% defense-in-depth) | PDA/JSON grammar masking only prevents crashes. Security lives strictly outside prompts in ephemeral sandboxes, least-privilege credential proxies, and runtime monitors. |
| **Many-to-One Detokenization (TITO)** | `boundary_constraint` | `L12`, `A3` (`scottyrl/datagen.py`), `labs/lab06` (7.15× sequence-extension token savings) | Any RL flywheel that logs plain text strings instead of exact token IDs + sampling logprobs silently corrupts off-policy updates. |
| **Bayes Verifier False-Positive Ceiling** | `incentive_or_proxy_gap` | `L20`, `labs/lab08` (oracle `Pass@64 = 1.000` vs. `0.600` ceiling at 15% FPR) | Scaling test-time samples hits a hard wall under noisy judges. Moat = deterministic verifier cages + calibrated error-family macro-MCC (`A2`, `lab07`: 78.2% acc = 0.000 MCC). |
| **Generation-Verification Asymmetry** | `information` / `feedback_or_delay` | `L22` (*"Generation is cheap"*), `L19`, `labs/lab08` (40 bloated PRs/day → 31/day backlog) | Human attention is the bottleneck. Products win by minimizing verification time (upfront clarification + small scoped diffs + attached proof bundles), not maximizing raw generation volume. |
| **Reversibility Bounds Tree Search** | `waiting_or_movement` | `L21` (JY Koh tree search & simulation) | Branching and backtracking require cheap state snapshots or offline simulation—never run tree search over irreversible live API mutations. |
| **Geometric Multi-Agent Error Compounding (MAST)** | `feedback_or_delay` | `CS329Z L8`, `2503.13657`, `2512.08296`, `cs329z/labs/lab04` (`85.4%` single-agent vs. `27.2%` naive 6-agent; `78.0%` with checkpoint verifiers) | Unverified multi-agent handoffs multiply error probabilities and coordination tokens (`3.85x`). Default to a single agent; add sub-agents only behind typed deterministic checkpoint contracts. |
| **`Pass@k` Capability ≠ `Pass^k` Production Reliability** | `incentive_or_proxy_gap` | `CS329Z L10/L13/L15`, `2407.01502`, `2601.11868`, `cs329z/labs/lab07` (`p=0.70` → `Pass@5=99.8%` vs. `Pass^5=16.8%`; uncalibrated judge `82.8%` acc = `0.291` MCC) | Never ship on `Pass@k` or raw judge accuracy. Gate production deployments on 4-tuple evals (`outcome`, `efficiency`, `safety`, `cost`), `Pass^k` consistency, and MCC-calibrated judges. |
| **Contextual Integrity & Quasi-Identifier Linkage** | `boundary_constraint` | `CS329Z L17`, `2409.00138`, `2603.02983`, `2601.05918`, `cs329z/labs/lab08` (`15.7%` prompt-only vs. `2.7%` CI gate; 7 linked attrs → `88.3%` deanonymization risk) | Privacy is a flow-context property `(sender, recipient, subject, info_type, principle)`, not a keyword filter. Enforce minimum-necessary redaction in Plane 1 egress gates, never in prompts alone. |
| **1-Bit Scalar Credit Assignment Bottleneck** | `feedback_or_delay` | `CS329Z L9`, `2507.19457`, `cs329z/labs/lab05` (GEPA `0.927` vs. scalar RL `0.533` at 120 rollouts, `16.7x` sample efficiency) | Scalar end-of-trajectory rewards hide which stage failed in compound pipelines. Use trace-guided reflective Pareto optimization in the fast loop before spending GPU rollouts on slow-loop RL. |
| **Local-Optima Context Anchoring (The 5× Rerun Trap)** | `sample_support` | `Mini-Frontier-Lab` (`arXiv:2612.17333v1`, Dec 10, 2026: `~5:1` rerun-to-pivot ratio, `<50%` Frontier gap closed, `3.4%` pass@1 across `46M–184M` tokens/run) | Scaling token budget alone (`46M–184M` tokens/run) cannot overcome a `5:1` local-tweak bias once an agent anchors on its first hypothesis basin. Enforce an external hypothesis-diversity and fresh-context forced-pivot governor (`ADR-265`) once local tweaks stall. |

## 2. Active Systems Moats (2026–2028 Compounding Engineering Advantage)
These require serious distributed systems, evaluation, and security engineering that foundation-model APIs do not give you out of the box:
1. **Bounded-Staleness Async Producer-Consumer RL (`SkyRL`/`Tinker` + Prefix Trees):** Lifting GPU utilization from ~29% under sync stragglers to >90% while preventing policy-lag collapse (`L12`, `A3`, `lab06`).
2. **Progressive-Disclosure `SKILL.md` Catalog + Regression Pruning:** Cuts 20-skill prompt bloat by 89.6% (`lab03`), while continuously auditing skills because skills still hurt on 13/87 tasks (`L4` SkillsBench).
3. **Hybrid Visual + Accessibility/DOM Grounding & Multi-Hop Retrieval:** Lifts GUI click reliability from 62.3% → 95.0% under layout shifts and multi-hop recall from 30.3% → 90.0% (`lab04`).
4. **Harness-to-Weights Data Flywheel:** Capturing verified TITO trajectories from production harnesses and graduating recurring failure modes into cheaper, faster LoRA/specialized weights (`L1`, `L8`, `L9`, `L12`).
5. **Hybrid RAG (BM25 + Dense + RRF) & Routed MCP Discovery:** Fusing lexical and semantic retrieval lifts Recall@5 (`42.5%`/`42.9%` → `68.3%`), while top-k MCP tool routing cuts tool-schema prompt bloat by `85.8%` and lifts selection accuracy from `53.3%` → `93.0%` (`CS329Z L3–L4`, `cs329z/labs/lab02`).
6. **Sliding-Window Observation Masking + Tiered Conflict-Resolving Memory:** Masking stale tool outputs (`W=4`) cuts trajectory tokens by `53.2%` vs. unbounded history without LLM-summarization detail loss (`cs329z/labs/lab03`), while tiered memory with supersession lifts cross-session recall precision from `68.7%` → `88.7%` (`CS329Z L6–L7`, `cs329z/labs/lab04`).
7. **Verifier-Gated Active Trajectory Curation (`LIMA`/`SWE-smith` Flywheel):** Deduplicating and stratum-balancing verified trajectories beats `10x` larger raw trajectory dumps (`97.2%` vs. `82.4%`, `+14.8 pts`) by eliminating `29.6%` noisy imitation leakage (`CS329Z L11–L12`, `cs329z/labs/lab06`).
8. **Decision-Theoretic Mixed-Initiative Delegation (`GUM` + Expected-Utility Interrupts):** Calibrating `act_silently` vs. `ask_user` vs. `do_nothing` against confidence, irreversibility, and interruption cost lifts net utility to `341.2` vs. `-707.0` (always-act) and `195.0` (always-ask) (`CS329Z L19`, `cs329z/labs/lab08`).

## 3. Temporary Harness Patches (Treat as Disposable — Prune on Every Model Upgrade)
- Hand-tuned chain-of-thought formatting prompts (`Let's think step by step`, verbose few-shot roleplay).
- Multi-stage static retry scripts built solely to compensate for an older model's weak tool calling.
- Eagerly injected mega-prompts ("dump 25 runbooks into system prompt") that actively displace stronger native strategies in newer models.
- Heavy multi-layer orchestration wrapper frameworks that add a `10.9%` prompt/latency harness tax over a minimal Agent-Computer Interface (`CS329Z L5–L6`, `cs329z/labs/lab03`).
- Flat dump-all-tools MCP manifests (`48+` schemas stuffed into turn 1) instead of progressive/routed tool discovery (`CS329Z L4`, `cs329z/labs/lab02`).
- Periodic free-form LLM history summarization used where simple sliding-window observation masking preserves exact error traces at lower cost (`CS329Z L6/L18`, `cs329z/labs/lab03`).
- Prompt-only "please do not leak PII" disclaimers substituted for runtime Contextual Integrity egress gates (`CS329Z L17`, `cs329z/labs/lab08`).

