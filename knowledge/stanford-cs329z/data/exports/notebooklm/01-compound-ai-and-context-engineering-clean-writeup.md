# Why does giving an AI assistant every past note make it miss the right answer? — Clean Companion Writeup

> **Domain:** `stanford-cs329z` · **Fundamental Limit:** `information` · **Status:** `draft_awaiting_meaning_review`

## Plain-Language Takeaway
**Puzzle:** Why does stuffing every past note and log into a helper's workspace make it miss key facts instead of getting smarter?

A small desk can only hold so many open pages before clutter hides the one fact you need. When a helper reads too many old notes at once, it loses track of details in the middle and burns time rereading changed pages. Checking outside facts between steps and clearing old clutter keeps the right clues in view. The answer changes if the task only needs a tiny handful of short, stable notes that fit cleanly within the desk limit.

## Deep Why Chain: From Symptom to Root Limit
1. **What changed:** Compound AI systems pair a language model with fixed software workflows, external action checks (ReAct), and active context curation—append-only event logs, memory offloading, compaction, observation masking, and progressive skill loading—rather than dumping raw history into one growing prompt.
2. **Why it helps:** Separating immutable event storage from the active prompt removes irrelevant middle tokens that dilute attention, anchors intermediate claims against real tool outputs before errors compound, and keeps the leading prompt prefix unchanged so cached key-value states can be reused during memory-bandwidth-bound decoding.
3. **Why that matters:** Even when a model advertises a large token window, attention weight spreads thin across distractors (saturation after 10 to 20 documents) and mutating early prompt text forces full prefix recomputation, placing a hard ceiling on usable signal inside working context.
4. **Simple picture:** A mechanic repairing an engine keeps only the current wiring diagram and active wrench on the bench while filing old inspection sheets in a binder, instead of piling ten years of repair manuals on top of the hood.
5. **What would disprove it:** Feed a model 100 noisy historical tool logs alongside one buried requirement in the middle of the prompt and compare its accuracy and decode latency against a pruned prompt keeping only the stable goal and active evidence; if full raw history matches or beats curated context in both accuracy and latency across long horizons, the explanation is false.

## Where a Simple Mental Model Stops Working
- **Familiar example:** Cooking a multi-course dinner using one small counter: if you leave every dirty bowl, empty wrapper, and old recipe page on the counter, you misread measurements and knock over ingredients; clearing finished scraps into the sink while keeping the active recipe pinned on a stand prevents mistakes.
- **Where it breaks:** Clearing a kitchen counter permanently removes physical scraps from sight, whereas an agent's persistent event log keeps every raw event on disk for auditing or later retrieval, and changing the first line of a recipe on a stand does not force a human cook to re-read every word from scratch the way a prefix edit invalidates a GPU KV cache.

## Active-Recall Transfer Check
- **Scenario:** A hospital triage software team builds an AI assistant that reads a patient's entire 10-year raw billing and lab dump on every chat turn, prepending a fresh live timestamp at line 1 of the prompt each time.
- **Question:** *Predict two failures this design will trigger, and name the two guards needed to fix it.*
- **Strong answer:** Predicts both attention dilution (missing a critical allergy buried in old billing clutter) and broken prefix caching from the changing line-1 timestamp (driving up latency/cost); prescribes an append-only record with pruned active summary/masking plus moving volatile timestamps out of the static prefix.
- **Common misconception:** Assumes buying a model with a larger advertised context window will automatically let the assistant read all 10 years of raw records at full accuracy and speed.
