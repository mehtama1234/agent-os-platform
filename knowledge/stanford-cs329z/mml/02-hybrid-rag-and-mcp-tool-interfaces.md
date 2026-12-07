# Why does an AI that searches by meaning still miss an exact error code or call the wrong tool?

> **Status:** `draft_awaiting_meaning_review` · `claims_allowed: false` · **Everyday words:** search, exact, meaning, menu, trust

## Layer 1 — Everyday Puzzle & Plain Answer
**Puzzle:** Why does a meaning-based search engine miss an exact error code, and why can a helper still misuse a tool even with a standard menu?

One search method alone has a blind spot. Searching by meaning misses exact codes like part numbers, while exact word search misses rephrased questions. Blending both lists and handing the helper a clean tool menu with strict trust checks fixes missing facts and bad calls. The answer changes if every query uses exact tags or if the stored index is already stale, because no search blend can recover missing or outdated facts.

## 5-Rung Why-Ladder (Fundamental Limit: `information`)
1. **What changed:** Modern agent retrieval pairs sparse keyword scoring (BM25) with dense or token-level late-interaction retrieval (DPR, ColBERT) via Reciprocal Rank Fusion and contextualized chunks, while replacing per-API fine-tuning with runtime JSON schemas and Model Context Protocol (MCP) discovery (`tools/list`, `tools/call`) with separated inbound and outbound auth.
2. **Why it helps:** Sparse matching preserves exact rare literals (error codes, IDs) while dense vectors match paraphrases, and fusing their rank positions removes fragile score-scale mismatches; meanwhile, runtime MCP schemas let any model discover tool names, required fields, and types on demand without retraining weights per API.
3. **Why that matters:** An agent cannot answer or act beyond the evidence and contract visible at query time: missing recall, stale chunks, permission leaks, or ambiguous tool schemas cap correctness before generation even begins.
4. **Simple picture:** Finding a spare car part works fastest when you can search both by the exact stamped serial number and by a plain description like 'left rear brake light', then order from a parts counter that prints a checklist of required fitment fields before accepting the order.
5. **What would disprove it:** Evaluate dense-only retrieval, BM25-only retrieval, and RRF hybrid retrieval on a mixed benchmark of rare error-code lookups and paraphrased policy questions; if a single retriever matches hybrid recall on both slices without losing coverage, the complementary-information claim is false.

## Layer 2 — Familiar Example, Break Point & Transfer Check
- **Familiar situation:** A hospital librarian using both an exact-code catalog (for drug serial codes) and a topic index (for symptom descriptions), paired with a standardized lab-order form that lists required patient fields and checks staff badges before running a test.
- **Where the analogy breaks:** A human librarian usually stops and asks when two records contradict each other or when a requester lacks clearance, whereas an LLM reader can silently blend conflicting retrieved chunks, hallucinate a citation, or follow malicious instructions hidden inside retrieved text.
- **Boundary / counterexample:** Hybrid retrieval and MCP schemas still fail when the underlying index is stale, when retrieved text contains indirect prompt injections, when a user lacks permission for a retrieved chunk, or when a tool schema accepts syntactically valid types with semantically wrong domain values.
- **Transfer puzzle:** An airline support agent uses a vector-only search index over last month's policy PDFs and calls a single MCP refund tool that accepts any string for `booking_ref` without checking whether the caller owns that reservation. *Predict two ways this system will fail in live customer support, and name the missing guards.*
  - *Strong answer:* Predicts missed exact booking/fare codes (vector-only blind spot), stale policy answers, and unauthorized refunds (missing access-control/auth scoping); prescribes hybrid BM25+dense RRF retrieval over freshly synced permission-filtered indexes plus server-side ownership checks and `pass^k` testing.
  - *Common misconception:* Assumes wrapping the refund API in MCP automatically makes tool calls safe and accurate.

## Layer 3 — Technical Names & Provenance
- **Technical names:** **Reciprocal Rank Fusion (RRF)** (merging two search result lists by their rank order rather than raw scores), **ColBERT Late Interaction** (comparing individual word vectors at query time to stay fast while keeping fine detail), **Contextual Retrieval** (attaching a short document header to every chunk before indexing so it keeps its meaning), **Model Context Protocol (MCP)** (one shared runtime tool menu (`tools/list`, `tools/call`) any agent host can plug into), **pass^k Reliability** (checking whether a tool-using agent succeeds on every single retry, not just once)
- **Source:** `knowledge/stanford-cs329z/research/deep-surveys/02-hybrid-rag-and-mcp-tool-interfaces.md` (SHA-256: `80a618f439653fa6…`)
- **What proof does not establish:** Standardized MCP schemas and RRF fusion do not guarantee permission enforcement or immunity to indirect prompt injection; cited MS MARCO latency comparisons come from 2020 hardware generations.
