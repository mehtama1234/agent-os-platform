# Why does an AI that searches by meaning still miss an exact error code or call the wrong tool? — Clean Companion Writeup

> **Domain:** `stanford-cs329z` · **Fundamental Limit:** `information` · **Status:** `draft_awaiting_meaning_review`

## Plain-Language Takeaway
**Puzzle:** Why does a meaning-based search engine miss an exact error code, and why can a helper still misuse a tool even with a standard menu?

One search method alone has a blind spot. Searching by meaning misses exact codes like part numbers, while exact word search misses rephrased questions. Blending both lists and handing the helper a clean tool menu with strict trust checks fixes missing facts and bad calls. The answer changes if every query uses exact tags or if the stored index is already stale, because no search blend can recover missing or outdated facts.

## Deep Why Chain: From Symptom to Root Limit
1. **What changed:** Modern agent retrieval pairs exact-word scoring with dense or token-level late-interaction retrieval (DPR, ColBERT) via rank-blended merging and contextualized chunks, while replacing per-API fine-tuning with runtime JSON schemas and Model Context Protocol (MCP) discovery (`tools/list`, `tools/call`) with separated inbound and outbound auth.
2. **Why it helps:** Sparse matching preserves exact rare literals (error codes, IDs) while dense vectors match paraphrases, and fusing their rank positions removes fragile score-scale mismatches; meanwhile, runtime MCP schemas let any model discover tool names, required fields, and types on demand without retraining weights per API.
3. **Why that matters:** An agent cannot answer or act beyond the evidence and contract visible at query time: missing recall, stale chunks, permission leaks, or ambiguous tool schemas cap correctness before generation even begins.
4. **Simple picture:** Finding a spare car part works fastest when you can search both by the exact stamped serial number and by a plain description like 'left rear brake light', then order from a parts counter that prints a checklist of required fitment fields before accepting the order.
5. **What would disprove it:** Evaluate meaning-only retrieval, exact-word-only retrieval, and rank-blended hybrid retrieval on a mixed benchmark of rare error-code lookups and paraphrased policy questions; if a single retriever matches hybrid recall on both slices without losing coverage, the complementary-information claim is false.

## Where a Simple Mental Model Stops Working
- **Familiar example:** A hospital librarian using both an exact-code catalog (for drug serial codes) and a topic index (for symptom descriptions), paired with a standardized lab-order form that lists required patient fields and checks staff badges before running a test.
- **Where it breaks:** A human librarian usually stops and asks when two records contradict each other or when a requester lacks clearance, whereas an AI text model reader can silently blend conflicting retrieved chunks, hallucinate a citation, or follow malicious instructions hidden inside retrieved text.

## Active-Recall Transfer Check
- **Scenario:** An airline support agent uses a vector-only search index over last month's policy PDFs and calls a single MCP refund tool that accepts any string for `booking_ref` without checking whether the caller owns that reservation.
- **Question:** *Predict two ways this system will fail in live customer support, and name the missing guards.*
- **Strong answer:** Predicts missed exact booking/fare codes (vector-only blind spot), stale policy answers, and unauthorized refunds (missing access-control/auth scoping); prescribes hybrid exact-word plus meaning-based rank-blended retrieval over freshly synced permission-filtered indexes plus server-side ownership checks and `pass^k` testing.
- **Common misconception:** Assumes wrapping the refund API in MCP automatically makes tool calls safe and accurate.
