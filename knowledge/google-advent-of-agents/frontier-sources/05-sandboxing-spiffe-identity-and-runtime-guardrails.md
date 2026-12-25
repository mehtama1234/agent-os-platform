# Frontier Source 05: Sandboxing, SPIFFE Agent Identity, and Software-Enforced Guardrails

- **Primary Ingested Anchors:**
  - `knowledge/google-advent-of-agents/raw-digests/s4-day04.md` (SHA-256: `bc586b05fc0572d69218dd2260c141fa05ccf3d95544f86567a8ce603eadd502`, `complete_source_read`)
  - `knowledge/google-advent-of-agents/raw-digests/s4-day01.md` (SHA-256: `48ffea7a00a2a590a38a8cb7cda67e12d324040698fc83ce0ae07291b2d77727`, `complete_source_read`)
  - `knowledge/google-advent-of-agents/raw-digests/mcp.json` (SHA-256: `c56a0e6f7d391c23c858f4a5228bcf4a0ef1d5adf0343f7899504536e034f374`, `selected_sections_read`)
  - `knowledge/google-advent-of-agents/seasons/season-1-index.md` (SHA-256: `1b3a8d1c6f9cbb1673461faf8c07089cc2e3ec9779758b82887e7078cc9859aa`, `complete_source_read`) — S1 Day 22 (Security & Guardrails)
  - `knowledge/google-advent-of-agents/seasons/season-3-index.md` (SHA-256: `5269ca6b29c64bc6be9ea95b82fcfe69628bef9e67b45c8f53f5f048674de437`, `complete_source_read`) — S3 Days 02–16, 20–21, 27
- **Fundamental Limit:** `boundary_constraint`

## 1. Core Thesis from Inspected Sources

Across Seasons 1, 3, and 4, Google's security thesis is blunt: **"Prompt Engineering is not a Security Strategy" (S1 Day 22) and "Enforce safety in code, not prompts" (S4 Day 04).** Asking an AI text model to ignore untrusted instructions or protect PII fails because language models do not enforce a hardware or kernel boundary between instructions and untrusted data.

Season 3 (*October 2026 — Obsidian/Governance Edition*) and S4 Day 04 assemble a defense-in-depth control plane:
- **Isolated Runtime Sandboxes (S3 Day 13, S4 Day 04):** Execute untrusted model-generated code in air-gapped sandboxes (such as GKE Agent Sandbox with gVisor/Kata lightweight isolated virtual machines, cited via Jaymin West in `raw-digests/mcp.json`) using synthetic test data instead of production databases.
- **Cryptographic Agent Identity & Delegation (S3 Days 05–09, S4 Day 01):** Assign each agent its own **SPIFFE ID** separate from human users (S3 Day 05), use on-behalf-of (OBO) OAuth token delegation (S3 Day 06, S2 Day 26) or scoped offline refresh tokens (S3 Day 07), deny dangerous tools at **Agent Gateway** (S3 Day 08), and contain cross-project blast radius with **Principal Access Boundaries (PAB)** (S3 Day 09).
- **Prompt Shielding, PII Redaction, and Semantic Policies (S3 Days 10–12, S2 Day 23):** Pair **Model Armor** (inspecting inbound/outbound payloads for indirect prompt injection, e.g. hidden inside PR diffs) with **Sensitive Data Protection** PII redaction, in-process ADK callbacks (`before_agent_callback`, `before_tool_callback`, Karan Shingde in `mcp.json`), and Agent Gateway semantic policies.
- **Perimeter, Privacy, and Payment Mandates (S3 Days 16, 20, 27; S4 Day 04):** Enforce VPC-SC, CMEK, and data residency (S3 Day 27), pair Agent Gateway with Apigee for zero-trust egress (S3 Day 20), require AP2 cart-approval mandates for payments (S3 Day 16), and audit where tool outputs and memory actually flow (S4 Day 04 chapter `06:54`).

## 2. Three-Lens Synthesis

### Academia Signal
As highlighted in S3 Day 10's companion deep dive (*AI Security After Codex and Claude Code*, Swyx with CMU professors Zico Kolter & Matt Fredrikson, `raw-digests/mcp.json` lines 331–354), **Indirect Prompt Injection (IPI) attack success rates do not disappear as frontier models scale.** Defending the "Lethal Trifecta" (private data + untrusted content + external communication) requires system-level isolation, dedicated inbound/outbound filter models, and least-privilege identity rather than better system prompts.

### Industrial Lab Signal
Google Cloud translates SAIF threat modeling (S3 Day 02) into enforceable platform primitives: SPIFFE agent identities, Principal Access Boundaries, GKE Agent Sandbox, Agent Gateway + Model Armor, Sensitive Data Protection, and Terraform/Cloud Build IaC deployment (S3 Day 17).

### Industry Production Signal
Production security teams reject "god-mode" service accounts shared across agents. Without per-agent identity, OBO user scoping, credential isolation, and egress policies, a single prompt injection in a PR diff, email, or third-party skill can exfiltrate customer data or trigger destructive API calls.

## 3. Gap Diagnosis
Many teams still treat guardrails as prompt instructions or single-layer regexes. Even when teams add sandboxes, they frequently overlook **data-flow privacy** (S4 Day 04 `06:54`): tool outputs containing sensitive records silently flow into hosted AI text model prompts, session logs, and cross-session Memory Banks unless redacted and perimeter-bound at every hop.

## 4. Evidence Boundaries
- Grounded directly in `raw-digests/s4-day04.md` (lines 46, 58–60, 68), `raw-digests/s4-day01.md` (lines 47, 74–75), `seasons/season-3-index.md`, and companion video metadata in `raw-digests/mcp.json` (lines 277–485).
- Specific Model Armor detection rates or gVisor/Kata latency overheads are not reported in the ingested files.
