# Frontier Source Digest 01: Compound AI Systems, ReAct Loops, and Context Limits

- **Course Anchor:** Stanford CS329Z — Lecture 1 (`lecture01.md`, PDF SHA-256 `c0640befa48fcf8cd7c7a52e25f09849c80ffee70dbaf2a8869f5087265a1125`, Digest SHA-256 `0600c1c9f64a663b8a2f4604bd6abd6d2fe5cbc0b71ba8dbbf6abb1068c6851b`), Lecture 2 (`lecture02.md`, Digest SHA-256 `aa03149f6d859ae4455556fe6c4815e684228fae0a7f13461e461c0b8ca91226`), Lecture 6 (`lecture06.md`, Digest SHA-256 `1b3c270673075443ff20dd12735be8f7976cd0dc76d66517da57a3cffbaa74d4`)
- **Pinned arXiv Sources:**
  - `2210.03629` — Yao et al., *ReAct: Synergizing Reasoning and Acting in Language Models* (2022-10-06, Abstract SHA-256 `d54d4d76519ed21b2bfeedd94901a9bb559802e0c0bde7e09fb1e0a8bcdb3679`)
  - `1706.03762` — Vaswani et al., *Attention Is All You Need* (2017-06-12, Abstract SHA-256 `062c384a940b00416e76c513973d595aeb1fbc6e0e09a433c18fddc5bdf529eb`)
  - `2006.16236` — Katharopoulos et al., *Transformers are RNNs: Fast Autoregressive Transformers with Linear Attention* (2020-06-29, Abstract SHA-256 `d3138d1a8695ab6225227336211ea6f997c0531628f460d08cc60e7d5e41cdcf`)
- **Inspection Scope:** `selected_sections_read` (ingested CS329Z slide digests + arXiv metadata/abstracts)

## 1. Academia Signal
- **Interleaved Reasoning and Acting (`2210.03629`):** ReAct separates internal reasoning traces (`Think[...]`) from environment actions (`Act:`) and observations (`Obs:`). On HotpotQA and FEVER, interleaving Wikipedia API actions with reasoning reduces chain-of-thought hallucination and error propagation. On ALFWorld and WebShop, ReAct outperforms imitation and reinforcement learning baselines by +34% and +10% absolute success rate using only 1–2 in-context examples.
- **Quadratic Attention & Context Cost (`1706.03762`, `2006.16236`):** Standard self-attention scales as O(N^2) in sequence length N; linear attention via kernel feature maps reduces complexity to O(N) and exposes the Transformer-to-RNN equivalence, achieving up to 4000x faster autoregressive prediction on very long sequences.
- **Context Saturation (`lecture04.md` Slides 6–7, `lecture06.md` Slides 58–59):** Models cannot attend uniformly to arbitrarily long contexts (Liu et al., 2023): GPT-3.5-Turbo reaches ~88.5% with an oracle single document vs. ~56% closed-book, while search-grounded reading gains saturate after 10–20 documents even as retriever recall climbs toward 90%.

## 2. Industrial Lab Signal
- **Compound AI Systems (`lecture01.md` Slide 56):** Following Zaharia et al. (BAIR, 2024), frontier systems are compound architectures combining AI text models with deterministic code, verifiers, and execution modules (e.g., AlphaCode 2 generating up to 1M candidate solutions then filtering/scoring).
- **Context Engineering Principles (`lecture06.md` Slides 57–75):** Industrial labs treat context management around two explicit invariants: *focus the context* (eliminate context bloat) and *preserve continuity* (retain requirements, goals, constraints, and saved prompt math prefix stability). Five composable patterns dominate: persistent event logs (OpenHands), memory offloading (MemGPT), compaction, observation masking (`arxiv:2508.21433`), and context isolation / progressive disclosure via skill files.
- **Inference Mechanics (`lecture02.md` Slides 120–137):** Prefill is compute-bound while autoregressive decode is memory-bandwidth-bound on the roofline model; preserving saved prompt math prefixes directly determines latency and token cost in multi-turn agent loops.

## 3. Industry Production Signal
- **Workflows vs. Agents (`lecture01.md` Slide 56, `lecture06.md` Slides 9–12):** Production teams distinguish *workflows* (control flow fixed in program code; predictable, reproducible) from *agents* (control flow delegated to the AI text model; flexible for open-ended exploration). Most production systems compose workflows (prompt chaining, routing, parallelization, orchestrator-workers, evaluator-optimizer) and restrict full agency to bounded sub-loops.
- **Capability–Reliability Gap (`lecture01.md` Slides 61–64):** Errors compound over multi-step horizons; task completion does not imply safety compliance (HarnessAudit Bench) or run-to-run consistency (HAL Reliability Dashboard). Furthermore, Shen & Tamkin (Anthropic, 2026; `lecture01.md` Slide 15) report in an RCT of 52 engineers that AI assistance lowered follow-up quiz scores by 17%, with the sharpest drop in debugging mastery.

## 4. Gap Diagnosis & Fundamental Limit
- **Gap Diagnosis:** Expanding raw context windows creates the illusion that dumping full trajectories and documents into prompts solves long-horizon tasks, yet attention dilution ("lost in the middle"), saved prompt math invalidation on mutable prefixes, and compounding step errors degrade both reliability and latency.
- **Fundamental Limit:** `information` — usable signal-to-noise ratio inside a bounded working context window, governed by what evidence is selected, ordered, and preserved without overflowing attention or invalidating cached prefixes.
