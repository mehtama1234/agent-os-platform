# Deep Survey 02: Hybrid Search-Grounded Reading and MCP Tool Interfaces

- **Course Anchor:** Stanford CS329Z (Fall 2026) — Lecture 3 (`knowledge/stanford-cs329z/slides-digests/lecture03.md`, Digest SHA-256 `5aedf68902af9d7b7316cbb13d3189b64c580ff38ab1afde946581928187374e`), Lecture 4 (`lecture04.md`, Digest SHA-256 `df0ae74c91fcc86d30ea207f09a5f3bdf23629eff0982d6436dd5616d824c62b`).
- **Pinned arXiv Papers:**
  - `2005.11401` — Lewis et al., *Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks* (Abstract SHA-256 `766b22c091b5e3c8cdd736cd8c8d1529a5abe2f4895f6bd8f01df31f93851d55`)
  - `2004.04906` — Karpukhin et al., *Dense Passage Retrieval for Open-Domain Question Answering* (Abstract SHA-256 `1d92ab3f358bc517ca0fd9d5169dfe04832dadfdb47fd8baf2488f9d9f76fbc2`)
  - `2004.12832` — Khattab & Zaharia, *ColBERT: Efficient and Effective Passage Search via Contextualized Late Interaction over BERT* (Abstract SHA-256 `ee8d5bb9575d081e4670be4a60e614902cac555fff22f31508ac75b5c8298bee`)
  - `2302.04761` — Schick et al., *Toolformer: Language Models Can Teach Themselves to Use Tools* (Abstract SHA-256 `d131ed654bcc879a2cc35030ad2658788743592dd5f0e10697fb2de943c4014e`)
  - `2305.15334` — Patil et al., *Gorilla: Large Language Model Connected with Massive APIs* (Abstract SHA-256 `3e03b219fe6ddfb7556e0b4482c8efc8cb990a5813c3999745b8a0201f0d9cec`)
- **Fundamental Limit:** `information`
- **Inspection Scope:** `selected_sections_read`

---

## 1. Why Retrieval and Tools Are Necessary

Language models store static knowledge in parametric weights, which creates three hard blind spots (`lecture03.md` Slides 10–11; `lecture04.md` Slide 17):
1. **What AI text models cannot compute reliably:** large-scale arithmetic, multi-step symbolic deduction, and deterministic verifiable operations.
2. **What AI text models never saw in training:** long-tail facts, post-cutoff events, and private or proprietary records.
3. **What AI text models cannot reach:** external APIs, live databases, clocks, sensors, and physical or software state.

**Search-grounded reading** (`2005.11401`) addresses the knowledge gap by coupling a parametric generator `p(y|x, z)` with a non-parametric retriever `p(z|x)` over an updatable external index, marginalizing across top-K passages (`RAG-Sequence` vs. `RAG-Token`; `lecture03.md` Slide 16). **Tool use** extends this boundary from passive reading to active execution via external functions (`lecture04.md` Slide 18).

---

## 2. Indexing and Hybrid Retrieval Architecture

### 2.1 Chunking & Context Preservation
Chunking defines the atomic unit of retrieval (`lecture03.md` Slides 24–35). Fixed-size chunks (100–500 tokens) risk losing context when too small or averaging unrelated topics when too large. CS329Z contrasts four upgrades:
- **Contextual Retrieval** (`lecture03.md` Slides 26–29): Prepend a succinct model-written document context (e.g., company name, filing quarter) to each chunk before embedding and exact-word indexing.
- **Late Chunking** (Günther et al., 2024; `lecture03.md` Slide 30): Encode the full document with a long-context encoder first, then mean-pool token vectors per chunk span—carrying document context in the vector without per-chunk AI text model calls.
- **Hierarchical & Graph Indexing:** RAPTOR (`lecture03.md` Slides 32–33) clusters and recursively summarizes chunks into a tree so thematic queries match upper nodes while detail queries match leaves; GraphRAG (`lecture03.md` Slides 34–35) detects communities over a model-built entity graph.

### 2.2 Sparse, Dense, Late Interaction, and Reciprocal Rank Fusion
No single retriever wins on every query (`lecture03.md` Slides 40–54):
- **Exact-word search (Sparse):** Inverted index (~62 ms query latency on MS MARCO); excels on exact literals (IDs, names, error codes) but misses paraphrases and synonyms.
- **DPR (Dense Bi-Encoder, `2004.04906`):** Dual encoders trained with contrastive loss and exact-word hard negatives beat Lucene exact-word search by **9%–19% absolute** in top-20 passage retrieval accuracy, running in tens of milliseconds via approximate nearest neighbor indexes (IVF, PQ, HNSW), but miss rare literals.
- **ColBERT (Late Interaction, `2004.12832`):** Retains one vector per token and computes token-level `MaxSim` at query time, executing **2 orders of magnitude faster** and using **4 orders of magnitude fewer FLOPs** than BERT cross-encoders (458 ms end-to-end vs. 10,700 ms per 1k passages for BERT-base cross-encoder; `lecture03.md` Slide 54), at the cost of larger token-level indexes.
- **Hybrid Search + Rank-Blended Merging (`lecture03.md` Slide 49):** Running sparse + dense retrievers in parallel and fusing rankings via **Reciprocal Rank Fusion** (`RRF(d) = sum 1/(k + rank_r(d))`, `k=60`) merges complementary recall without fragile score-scale calibration.

### 2.3 Agentic Search-Grounded Reading & Failure Modes
Static one-shot retrieval cannot decide *whether* to retrieve, *how* to reformulate a query, or *when* to stop. Agentic search—`Self-RAG`, `CRAG`, and RL-trained `Search-R1` (`lecture03.md` Slides 56–61)—moves retrieval inside the agent loop. Still, CS329Z documents a **three-sided retrieval failure matrix** (`lecture03.md` Slide 63; `lecture04.md` Slide 4):
- *Retrieval-side:* recall ceiling, stale embeddings/indexes, permission leaks.
- *Reader-side:* lost-in-the-middle position bias, distraction from similar-but-irrelevant chunks, evidence conflicts, hallucinated citations (Liu et al., 2023; `lecture04.md` Slides 8–9).
- *Loop-side:* compounding early errors, missing stopping rules, and indirect prompt injection from retrieved text.

---

## 3. Tool Learning to Standardized Runtime Contracts (MCP)

Early work taught models to call tools via weight updates (`lecture04.md` Slides 22–45):
- **Toolformer (`2302.04761`):** Self-supervised GPT-J (6B) samples candidate API calls, executes them, and keeps only calls that reduce weighted next-token cross-entropy loss across 5 tools.
- **ToolkenGPT (Hao et al., 2024):** Represents 234 tools as learned special tokens ("toolkens").
- **Gorilla (`2305.15334`):** Fine-tunes LLaMA on 1,645 JSON-described APIs (APIBench: HuggingFace, TorchHub, TensorHub) with **Retrieval-Aware Training (RAT)**—mixing correct and noisy retrievals—and scores API hallucination via **AST sub-tree matching**.

Retraining a model for every new API does not scale. CS329Z traces **three generations of runtime interfaces** (`lecture04.md` Slides 47–56):
1. **Human-facing REST APIs:** Endpoints and prose docs; no machine-readable contract; model hand-writes HTTP requests.
2. **Model-facing Function Calling:** Typed JSON Schema per tool inside the application codebase; model emits `{name, arguments}`; harness validates and dispatches.
3. **Ecosystem-facing Model Context Protocol (MCP):** One JSON-RPC 2.0 protocol across hosts and servers. Clients dynamically discover tools via `tools/list` (receiving `name`, `description`, `inputSchema`, `ttlMs`) and invoke them via `tools/call`. Crucially, MCP gateways cleanly decouple **inbound agent authentication** (`AGENT_TOKEN`) from **outbound service credentials** (`LMS_TOKEN`) (`lecture04.md` Slide 56).

---

## 4. Tool Evaluation & Reliability Limits

Lecture 4 (`lecture04.md` Slides 58–67) evaluates tool use across three escalating regimes:
- **BFCL (Berkeley Function-Calling Leaderboard):** Offline AST checks, live execution, stateful multi-turn calls, and *irrelevance detection* (refusing to call when no provided tool matches).
- **ToolBench / ToolLLM:** 16k+ real-world RapidAPI endpoints.
- **tau-bench (Yao et al., 2024):** Multi-turn tool-agent-user conversations graded by **`pass^k`** (`P(all k sampled trials succeed)`), exposing non-determinism where an agent passes once (`pass@k`) yet fails repeatedly in production.

### What the Inspected Evidence Does Not Establish
- Standardized MCP schemas and rank-blended merging do not guarantee permission enforcement at the retrieval layer or prevent semantic argument errors when a tool's schema accepts valid types with wrong domain values.
- Latency figures cited from Khattab & Zaharia (2020) and Karpukhin et al. (2020) were measured on different hardware generations and MS MARCO corpora; absolute timings will differ on modern GPU/CPU stacks.
