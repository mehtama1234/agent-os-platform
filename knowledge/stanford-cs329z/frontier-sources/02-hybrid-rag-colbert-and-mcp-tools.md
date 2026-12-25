# Frontier Source Digest 02: Hybrid Search-Grounded Reading, Late Interaction, and MCP Tool Interfaces

- **Course Anchor:** Stanford CS329Z — Lecture 3 (`lecture03.md`, PDF SHA-256 `7122e4166f03337c4ff9763646506fd25b30979c076b7649fa7fb07117bf5fab`, Digest SHA-256 `5aedf68902af9d7b7316cbb13d3189b64c580ff38ab1afde946581928187374e`), Lecture 4 (`lecture04.md`, PDF SHA-256 `96ddc3339edb615ff7a8623a88b89db10de1a0acdf0c9a5d3919d9f78a2e4716`, Digest SHA-256 `df0ae74c91fcc86d30ea207f09a5f3bdf23629eff0982d6436dd5616d824c62b`)
- **Pinned arXiv Sources:**
  - `2005.11401` — Lewis et al., *Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks* (2020-05-22, Abstract SHA-256 `766b22c091b5e3c8cdd736cd8c8d1529a5abe2f4895f6bd8f01df31f93851d55`)
  - `2004.04906` — Karpukhin et al., *Dense Passage Retrieval for Open-Domain Question Answering* (2020-04-10, Abstract SHA-256 `1d92ab3f358bc517ca0fd9d5169dfe04832dadfdb47fd8baf2488f9d9f76fbc2`)
  - `2004.12832` — Khattab & Zaharia, *ColBERT: Efficient and Effective Passage Search via Contextualized Late Interaction over BERT* (2020-04-27, Abstract SHA-256 `ee8d5bb9575d081e4670be4a60e614902cac555fff22f31508ac75b5c8298bee`)
  - `2302.04761` — Schick et al., *Toolformer: Language Models Can Teach Themselves to Use Tools* (2023-02-09, Abstract SHA-256 `d131ed654bcc879a2cc35030ad2658788743592dd5f0e10697fb2de943c4014e`)
  - `2305.15334` — Patil et al., *Gorilla: Large Language Model Connected with Massive APIs* (2023-05-24, Abstract SHA-256 `3e03b219fe6ddfb7556e0b4482c8efc8cb990a5813c3999745b8a0201f0d9cec`)
- **Inspection Scope:** `selected_sections_read` (ingested CS329Z slide digests + arXiv metadata/abstracts)

## 1. Academia Signal
- **Parametric + Non-Parametric Memory (`2005.11401`, `2004.04906`, `2004.12832`):** Search-grounded reading couples a parametric generator with a non-parametric dense index via marginalization (`RAG-Sequence` vs. `RAG-Token`). DPR (`2004.04906`) beats Lucene exact-word search by 9%–19% absolute in top-20 retrieval accuracy using dual encoders trained with contrastive loss and exact-word hard negatives. ColBERT (`2004.12832`) bridges bi-encoders and cross-encoders via token-level late interaction (`MaxSim`), executing 2 orders of magnitude faster and using 4 orders of magnitude fewer FLOPs than cross-encoder BERT (458 ms end-to-end vs. 10,700 ms per 1k passages for BERT-base cross-encoder; `lecture03.md` Slide 54).
- **Self-Supervised & Retrieval-Aware Tool Learning (`2302.04761`, `2305.15334`):** Toolformer trains GPT-J (6B) by sampling candidate API calls, executing them, and keeping only calls that lower weighted next-token cross-entropy loss. Gorilla fine-tunes LLaMA on 1,645 APIs (APIBench: HuggingFace, TorchHub, TensorHub) with Retrieval-Aware Training (RAT) and evaluates API hallucination via AST sub-tree matching.

## 2. Industrial Lab Signal
- **Contextual & Hybrid Retrieval (`lecture03.md` Slides 26–30, 49):** Because exact-word search misses paraphrases while dense embeddings miss rare literals (error codes, product IDs), labs combine sparse + dense retrieval via rank-blended merging (`RRF(d) = sum 1/(k + rank_r(d))`, `k=60`) and prepend document-level context to chunks (Contextual Retrieval) or pool long-context token embeddings (Late Chunking).
- **Agentic Retrieval Loops (`lecture03.md` Slides 56–61):** `Self-RAG` (Asai et al., 2024), CRAG (Yan et al., 2024), and Search-R1 (Jin et al., 2025) turn retrieval into an explicit agent action with three decisions: whether to retrieve, what query to issue, and when evidence is sufficient.
- **Standardized Runtime Contracts (`lecture04.md` Slides 47–56):** Instead of retraining models per API, the ecosystem moved across three generations: human-facing REST APIs -> model-facing JSON Function Calling -> ecosystem-facing Model Context Protocol (MCP) with JSON-RPC `tools/list` discovery and `tools/call` execution, separating inbound agent auth (`AGENT_TOKEN`) from outbound service auth (`LMS_TOKEN`).

## 3. Industry Production Signal
- **Three-Sided Search-Grounded Failure Matrix (`lecture03.md` Slide 63, `lecture04.md` Slide 4):** Production search-grounded reading breaks on retrieval-side (recall ceiling, stale index, permission leaks), reader-side (lost in the middle, distraction, evidence conflict, hallucinated citations), and loop-side (compounding errors, missing stopping rules, indirect prompt injection).
- **Tool Reliability Benchmarks (`lecture04.md` Slides 58–67):** BFCL tests AST/execution/stateful calling plus irrelevance detection; ToolBench scales to 16k+ RapidAPI endpoints; tau-bench introduces `pass^k` (`P(all k trials succeed)`) to expose non-deterministic failures where an agent passes once but fails on retry.

## 4. Gap Diagnosis & Fundamental Limit
- **Gap Diagnosis:** Standardizing tool transport via MCP solves N-to-M integration plumbing, and hybrid rank-blended merging improves candidate recall, but neither prevents an agent from calling the wrong tool, hallucinating arguments, ignoring permissions, or failing under `pass^k` consistency checks when retrieval returns stale or conflicting evidence.
- **Fundamental Limit:** `information` — missing, stale, ambiguous, or ungrounded evidence at query and tool-invocation time sets an upper bound on both answer correctness and action validity.
