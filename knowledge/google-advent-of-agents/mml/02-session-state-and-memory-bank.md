# Session, State, and Memory Bank Architecture

> **Status:** `draft_awaiting_meaning_review` · `claims_allowed: false` · **Everyday words:** log, notepad, notebook, focus, walls

## Layer 1 — Everyday Puzzle & Plain Answer
**Puzzle:** Why does stuffing every past message into one giant chat box make an assistant forget today's step and leak private details?

One huge chat log mixes old talk, active flags, and lifelong habits together. That clutter makes the assistant lose focus on what matters right now. Splitting records into a conversation log, a small active notepad, and a personal notebook behind strict walls keeps every reply sharp and private. This answer changes when a task lasts only two short turns with no saved user habits.

## 5-Rung Why-Ladder (Fundamental Limit: Missing Facts)
1. **What changed:** Agent memory moved from one flat append-only prompt transcript to three separated ADK layers. Those layers are Session (full transcript and tool history), State (structured key-value scratchpad for active fields), and Memory Bank (distilled cross-session preferences scoped by tenant IAM conditions).
2. **Why it helps:** Active task fields sit in exact key-value slots instead of getting buried in long chat text. Repeated static prefixes can be cached and compacted, and cross-session habits are loaded only within the authorized user or region scope.
3. **Why that matters:** Attention over long text drops as noise grows ("lost in the middle"). Mixing users in one unpartitioned store also leaks private records across tenants. Separating and scoping memory preserves high-signal facts at decision time.
4. **Simple picture:** During a 40-turn support chat, the system keeps the full transcript in Session history and stores the active order ID and refund flag in a small State dictionary. Customer shipping preferences come from a tenant-locked Memory Bank instead of raw chat history.
5. **What would disprove it:** Run a 40-turn task plus a cross-tenant query comparing a flat transcript against split Session, State, and scoped Memory Bank. If flat context shows zero drop in active-flag recall and zero cross-tenant leakage at equal token cost, splitting is unnecessary.

## Layer 2 — Real-World Example, Break Point & Transfer Check
- **Real-world example:** A web application stores raw request logs in cold storage, holds active checkout cart items in a typed session store, and saves user billing preferences in a tenant-isolated database table. ADK applies that same separation to agent memory.
- **Where a Simple Mental Model Breaks Down:** A human support agent notices when an old preference conflicts with today's urgent request. An automated Memory Bank can silently inject stale preferences unless expiration and override rules are coded.
- **Boundary / counterexample:** Over-aggressive compaction can erase exact error codes needed to finish a bug fix. Stale distilled memories can also silently override a user's new instructions if they cannot be refreshed.
- **Transfer puzzle:** A support bot serves both European healthcare clinics and US retail stores. It saves every resolved ticket summary into one shared vector store and pastes full 80-turn histories into each reply. *What two failures will appear as volume grows, and which memory separation and boundary guards are missing?*
  - *Strong answer:* Bloated 80-turn logs will cause active-ticket confusion, and the shared store will leak private details across customers and regions. The fix is splitting active ticket fields into key-value State, compacting logs, and partitioning long-term memory with tenant and regional IAM scopes.
  - *Common misconception:* A larger context window or a smarter search index alone prevents cross-tenant memory leaks.

## Layer 3 — Technical Names & Provenance
- **Technical names:**
  - **ADK Session:** The persisted conversation log and tool history that lets a run resume or rewind.
  - **Application State:** The structured key-value notepad holding active task fields.
  - **Memory Bank & Dream Mode:** The distilled cross-session notebook of user preferences learned from past runs and user edits.
  - **Context Compaction & Caching:** Compiling a shorter, cached view of long logs so the model keeps focus and avoids lost-in-the-middle errors.
- **Source:** `raw-digests/s4-day04.md` (SHA-256: `bc586b05fc0572d6…`)
- **What proof does not establish:** The ingested digests establish the ADK memory architecture and scoping controls. They do not report empirical compaction ratios or Dream Mode precision metrics.
