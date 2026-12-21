# Why does an AI that searches by meaning still miss an exact error code or call the wrong tool?

> **Status:** `draft_awaiting_meaning_review` · `claims_allowed: false` · **Everyday words:** search, exact, meaning, menu, trust

## Layer 1 — Everyday Puzzle & Plain Answer
**Puzzle:** Why does a meaning-based search engine miss an exact error code, and why can a helper still misuse a tool even with a standard menu?

One search method alone has a blind spot. Searching by meaning misses exact codes like part numbers, while exact word search misses rephrased questions. Blending both lists and handing the helper a clean tool menu with strict trust checks fixes missing facts and bad calls. The answer changes if every query uses exact tags or if the stored index is already stale, because no search blend can recover missing or outdated facts.

## 5-Rung Why-Ladder (Fundamental Limit: **Missing Facts**)
1. **What changed:** Modern agent retrieval pairs exact keyword matching with meaning-based or word-level late-interaction search (DPR, ColBERT). It merges those ranked lists using rank-blending across search lists and adds short headers to each chunk. For tool use, it replaces per-API retraining with runtime JSON menus and Model Context Protocol (MCP) discovery (`tools/list`, `tools/call`) with separate inbound and outbound auth.
2. **Why it helps:** Exact keyword matching preserves rare literals such as error codes and IDs, while meaning-based vectors match rephrased questions. Blending their rank positions removes fragile score-scale mismatches between the two engines. Runtime MCP menus also let any model discover tool names, required fields, and types on demand without retraining weights per API.
3. **Why that matters:** An agent cannot answer or act beyond the evidence and contract visible at query time. Missing recall, stale chunks, permission leaks, or vague tool menus cap correctness before the model even writes a word.
4. **Simple picture:** Finding a spare car part works fastest when you can search both by the stamped serial number and by a plain phrase such as 'left rear brake light'. You then order from a counter that prints a checklist of required fitment fields before accepting the request.
5. **What would disprove it:** Test meaning-only search, exact keyword matching alone, and rank-blended hybrid search on a mixed benchmark of rare error-code lookups and rephrased policy questions. If a single retriever matches hybrid recall on both slices without losing coverage, this missing-facts explanation is false.

## Layer 2 — Real-World Example, Break Point & Transfer Check
- **Real-world example:** A hospital catalog supports both exact drug serial codes and symptom descriptions. It pairs that search with a standard lab-order form that lists required patient fields and checks staff badges before running a test.
- **Where a Simple Mental Model Breaks Down:** A human librarian stops and asks when two records contradict each other or when a requester lacks clearance. A language model can silently blend conflicting retrieved chunks, invent a citation, or obey hostile instructions hidden inside retrieved text.
- **Boundary / counterexample:** Hybrid search and MCP menus still fail when the stored index is stale or when retrieved text carries hidden prompt injections. They also fail when a user lacks permission for a retrieved chunk, or when a tool accepts valid field types with wrong domain values.
- **Transfer puzzle:** An airline support agent uses a meaning-only search index over last month's policy PDFs. It calls a single MCP refund tool that accepts any string for `booking_ref` without checking whether the caller owns that reservation. *Predict two ways this system will fail in live customer support, and name the missing guards.*
  - *Strong answer:* Predicts missed exact booking or fare codes (meaning-only blind spot), stale policy answers, and unauthorized refunds from missing access controls. Prescribes hybrid exact-keyword and meaning search with rank-blending over freshly synced, permission-filtered indexes, plus server-side ownership checks and `pass^k` testing.
  - *Common misconception:* Assumes wrapping the refund API in MCP makes tool calls safe and accurate by default.

## Layer 3 — Technical Names & Provenance
- **Technical names:** **Rank-Blending Across Search Lists (Reciprocal Rank Fusion)** (merging two search result lists by their rank order rather than raw scores). **ColBERT Late Interaction** (comparing individual word vectors at query time to stay fast while keeping fine detail). **Contextual Retrieval** (attaching a short document header to every chunk before indexing so it keeps its meaning). **Model Context Protocol (MCP)** (one shared runtime tool menu via `tools/list` and `tools/call` that any agent host can plug into). **pass^k Reliability** (checking whether a tool-using agent succeeds on every single retry, not just once).
- **Source:** `knowledge/stanford-cs329z/research/deep-surveys/02-hybrid-rag-and-mcp-tool-interfaces.md` (SHA-256: `80a618f439653fa6…`)
- **What proof does not establish:** Standard MCP menus and rank-blending across search lists do not guarantee permission enforcement or immunity to indirect prompt injection. Cited MS MARCO latency comparisons also come from 2020 hardware generations.
