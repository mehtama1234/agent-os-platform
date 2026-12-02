# ADR-001: Six Non-Negotiable Platform Invariants & Tech-Stack Boundaries

- **Status:** Accepted
- **Date:** 2026-12-02
- **Grounded In:** `knowledge/cmu-11768/papers/durable-laws-vs-hacks.md`, `knowledge/stanford-cs146s/`, `knowledge/stanford-cs329a/`

## Decision
1. **Offline-First Development & Testing (`MockPolicy`):** Every unit, integration, and Playwright E2E test MUST pass with zero external network calls and zero paid API keys. Live providers (OpenAI, Anthropic, DeepSeek, Tinker/SkyRL, Modal) are injected strictly via adapter interfaces.
2. **Storage:** SQLite (dev/test) + Postgres 16 (prod) via SQLAlchemy 2 async; TITO token-ID arrays and sampling logprobs stored verbatim (never reconstructed from text strings).
3. **Security Proxy:** Agent sandboxes never receive raw third-party credentials. All external mutations route through `plane1_execution/security_proxy.py` with deterministic policy caps.
4. **Prompt Compiler:** Prefix `[SYSTEM + PINNED_RULES + SKILL_INDEX]` is immutable across turns; compaction summarizes middle turns only and never touches pinned rules.
5. **Evaluation:** Terminal-exclusion `macro_mcc` is mandatory on all multi-family validators; raw accuracy alone is forbidden as a release gate.
6. **No Premature Infra Sprawl:** Do NOT introduce Kubernetes, Kafka, or microservices split across 10 repos in Phases 0–4; keep a clean modular Python + React monorepo runnable with `docker compose up` or local `uv` + `pnpm`.
