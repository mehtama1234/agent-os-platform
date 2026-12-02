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

## 2. Active Systems Moats (2026–2028 Compounding Engineering Advantage)
These require serious distributed systems, evaluation, and security engineering that foundation-model APIs do not give you out of the box:
1. **Bounded-Staleness Async Producer-Consumer RL (`SkyRL`/`Tinker` + Prefix Trees):** Lifting GPU utilization from ~29% under sync stragglers to >90% while preventing policy-lag collapse (`L12`, `A3`, `lab06`).
2. **Progressive-Disclosure `SKILL.md` Catalog + Regression Pruning:** Cuts 20-skill prompt bloat by 89.6% (`lab03`), while continuously auditing skills because skills still hurt on 13/87 tasks (`L4` SkillsBench).
3. **Hybrid Visual + Accessibility/DOM Grounding & Multi-Hop Retrieval:** Lifts GUI click reliability from 62.3% → 95.0% under layout shifts and multi-hop recall from 30.3% → 90.0% (`lab04`).
4. **Harness-to-Weights Data Flywheel:** Capturing verified TITO trajectories from production harnesses and graduating recurring failure modes into cheaper, faster LoRA/specialized weights (`L1`, `L8`, `L9`, `L12`).

## 3. Temporary Harness Patches (Treat as Disposable — Prune on Every Model Upgrade)
- Hand-tuned chain-of-thought formatting prompts (`Let's think step by step`, verbose few-shot roleplay).
- Multi-stage static retry scripts built solely to compensate for an older model's weak tool calling.
- Eagerly injected mega-prompts ("dump 25 runbooks into system prompt") that actively displace stronger native strategies in newer models.
