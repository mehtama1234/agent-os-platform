# Session, State, and Memory Bank Architecture — Clean Companion Writeup

> **Domain:** `google-advent-of-agents` · **Fundamental Limit:** `information` · **Status:** `draft_awaiting_meaning_review`

## Plain-Language Takeaway
**Puzzle:** Why does stuffing every past message into one giant chat box make an assistant forget today's step and leak private details?

When one huge chat log holds old talk, active flags, and lifelong habits, the assistant loses focus on what matters right now. Splitting records into a conversation log, a small active notepad, and a personal notebook behind strict walls keeps every reply sharp and private. This answer changes when a task lasts only two short turns with no saved user habits.

## Deep Why Chain: From Symptom to Root Limit
1. **What changed:** Agent memory moved from one flat append-only prompt transcript to three separated ADK layers—Session (full transcript and tool history), State (structured key-value scratchpad for active task fields), and Memory Bank (distilled cross-session preferences scoped by tenant IAM conditions).
2. **Why it helps:** Active task fields sit in exact key-value slots instead of getting buried in long chat text, repeated static prefixes can be cached and compacted, and cross-session habits are retrieved only within the authorized user or region scope.
3. **Why that matters:** Attention over long text degrades as noise grows ('lost in the middle'), and mixing users in one unpartitioned store leaks private records across tenants; separating and scoping memory preserves high-signal information at decision time.
4. **Simple picture:** Picture an accountant who keeps a receipt binder for history, a sticky note on the monitor for today's active total, and a locked client folder for each customer's permanent tax preferences.
5. **What would disprove it:** Run a 40-turn task plus a cross-tenant query comparing a flat transcript against split Session/State/scoped Memory Bank; if flat context shows zero degradation on active-flag recall and zero cross-tenant leakage at equal token cost, splitting is unnecessary.

## Everyday Example & Where It Stops
- **Familiar example:** A doctor keeps the full visit transcript in the chart, writes current vital signs on a top summary sheet, and stores long-term allergies in a separate patient-locked profile.
- **Where it breaks:** A human doctor naturally notices when an old preference conflicts with today's emergency, whereas an automated Memory Bank can silently inject stale distilled preferences unless expiration and override rules are coded.

## Active-Recall Transfer Check
- **Scenario:** A support bot serves both European healthcare clinics and US retail stores, saving every resolved ticket summary into one shared vector store and pasting full 80-turn histories into each reply.
- **Question:** *What two failures will appear as volume grows, and which memory separation and boundary guards are missing?*
- **Strong answer:** Predicts both active-ticket confusion from bloated 80-turn logs and cross-customer/cross-region privacy leaks from the shared store; specifies splitting active ticket fields into key-value state, compacting logs, and partitioning long-term memory with tenant and regional IAM scopes.
- **Common misconception:** Believes a larger context window or a smarter search index alone prevents cross-tenant memory leaks.
