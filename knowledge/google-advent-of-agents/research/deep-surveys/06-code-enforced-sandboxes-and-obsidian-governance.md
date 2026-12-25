# Deep Survey 06: Code-Enforced Sandboxes and Hardened Enterprise ("Obsidian") Governance

- **Knowledge Base:** Google Cloud Advent of Agents (Seasons 1–4, Dec 2025 – Dec 2026)
- **Primary Inspected Sources:**
  - `knowledge/google-advent-of-agents/raw-digests/s4-day04.md` (`sha256`: `bc586b05fc0572d69218dd2260c141fa05ccf3d95544f86567a8ce603eadd502`) — *AI harnesses and production agents* (Annie Wang, 9:28; chapters `05:18`, `06:00`, `06:54`)
  - `knowledge/google-advent-of-agents/raw-digests/s4-day01.md` (`sha256`: `48ffea7a00a2a590a38a8cb7cda67e12d324040698fc83ce0ae07291b2d77727`) — *Inside Gemini: Desktop, Workspace, Mobile & CLI* (persistent cloud Agent Sandbox)
  - `knowledge/google-advent-of-agents/seasons/season-3-index.md` (`sha256`: `5269ca6b29c64bc6be9ea95b82fcfe69628bef9e67b45c8f53f5f048674de437`) — Days 02–16, 18–21, 26–27
  - `knowledge/google-advent-of-agents/seasons/season-2-index.md` (`sha256`: `3ac762d2d324c5f40e185220bbfb20da3556a3d5a7ec301e78b062f92ee10011`) — Days 14, 23, 26, 27
  - `knowledge/google-advent-of-agents/seasons/season-1-index.md` (`sha256`: `1b3a8d1c6f9cbb1673461faf8c07089cc2e3ec9779758b82887e7078cc9859aa`) — Day 22

> **Terminology note:** In this knowledge base, "Obsidian Governance" is our synthesis label for the hardened, defense-in-depth enterprise governance stack introduced across Season 3 (*Autumn / Halloween Edition*) and Season 4 Day 04; the literal word "Obsidian" does not appear as a Google Cloud product name in the inspected source digests.

---

## 1. Executive Synthesis: Why Prompt Engineering Is Not a Security Boundary

Across all four seasons, the single sharpest architectural thesis on agent safety is stated bluntly in **S1 Day 22 (*Security & Guardrails*)** and operationalized in **S4 Day 04 (*AI harnesses and production agents*)**:

> *"Prompt Engineering is not a Security Strategy. Asking an AI text model nicely to 'please ignore PII' is not governance; it's wishful thinking."* (S1 Day 22)
> *"Enforce safety in code, not prompts: Use sandbox isolation, restricted tool permissions, and human-approval pauses for sensitive actions instead of asking the model to be careful."* (S4 Day 04, Agent Action Patterns)

This bottoms out in a **hard safety boundary** limit. Inside a language model's context window, system instructions and untrusted external data (files, pull-request diffs, web pages, tool outputs) occupy the same token stream. Because indirect prompt injection can steer the model's next-token distribution, safety cannot rely on the model's voluntary compliance. Every security invariant must be enforced by **deterministic software, cryptographic identity, network perimeter, and sandbox boundaries outside the model**.

---

## 2. Runtime Isolation: Air-Gapped Sandboxes and Synthetic Test Data

### 2.1 Sandboxing Untrusted Agent Code
- **Harness-level isolation (S4 Day 04, `05:18` *Runtime: sandboxing the coding agent*):** Coding agents execute inside an isolated sandbox with restricted filesystem and network access and **synthetic / sample customer data** rather than live production databases.
- **Air-gapped stateful execution (S3 Day 13, *Code Execution Sandbox: Run Untrusted Agent Code Safely*):** Runs code written by an AI text model inside an isolated, **air-gapped sandbox** that still preserves stateful memory across conversation turns, preventing exfiltration while maintaining multi-step coding utility.
- **Worktree and container isolation (S2 Day 27, *Scion: an open testbed for agent orchestration*):** Isolates multi-agent runs inside dedicated git worktrees and containers so concurrent agents cannot corrupt shared host filesystems.
- **Cloud sandbox execution (S4 Day 01):** Persistent cloud Agent Sandbox executes planned subagent code away from the user's local machine.

### 2.2 Resisting Indirect Prompt Injection & Auditing Data Flow
- **Untrusted external files (S4 Day 04, `06:00` *Prompt injection and enforced permissions*):** External files are treated strictly as untrusted data. Tool permissions, credential isolation, and human-approval pauses for sensitive actions are enforced in harness software rather than prompt instructions.
- **Privacy & data-flow auditing (S4 Day 04, `06:54` *Privacy: where tool output and memory actually go*):** Production harnesses explicitly audit where tool outputs, session transcripts, and distilled long-term memories are sent (hosted models, session stores, memory banks).

---

## 3. The Hardened Enterprise Governance Stack (Season 3)

Season 3 expands single-harness sandboxing into a full multi-layer enterprise governance architecture:

### 3.1 Threat Modeling, Maturity, and Cryptographic Identity
- **Threat modeling (S3 Day 02, *Agent Security: Threat Modeling with SAIF*):** Maps agent architectures against Google's Secure AI Framework (SAIF) to identify prompt injection vectors, rogue tool actions, and sensitive data disclosure.
- **Staged maturity (S3 Day 04, *Governance Maturity Model: Progressive Trust for Agents*):** Scores an agent estate across five governance layers—from Foundation to Continuous Alignment—into a staged 90-day roadmap.
- **Per-agent identity & least-privilege delegation (S3 Days 05–07; S2 Day 26):**
  - **One SPIFFE ID per agent (S3 Day 05):** Gives each agent its own verifiable cryptographic identity rather than sharing a broad service account.
  - **On-behalf-of delegation (S3 Day 06; S2 Day 26):** Propagates end-user identity via OAuth consent so the agent only sees records the signed-in user is authorized to see.
  - **Offline delegation (S3 Day 07):** Runs unattended background jobs using scoped offline refresh tokens in Agent Identity Auth Manager or Cloud Secret Manager without super-admin rights.

### 3.2 Gateway Policy Enforcement, Blast-Radius Containment, and Firewalls
- **Agent Policies & Gateway deny rules (S3 Day 08):** Enforces network-level IAM access policies and explicit tool deny rules through **Agent Gateway** to block destructive actions.
- **Principal Access Boundaries (S3 Day 09):** Contains cross-project blast radius by blocking agents from accessing resources outside their boundary even when broader folder IAM would otherwise allow it.
- **Model Armor & PII Redaction (S2 Day 23; S3 Days 10–11):** **Model Armor** acts as an AI security firewall at the gateway to inspect and block prompt injections (including indirect injections hidden inside pull request diffs), jailbreaks, and data leakage; **Sensitive Data Protection** (S3 Day 11) redacts PII into safe placeholders before text enters the model context window or logs.
- **Semantic policy & payment mandates (S3 Days 12, 16; S2 Day 14):** Agent Gateway evaluates plain-English semantic policies on every tool call (S3 Day 12); financial and commerce actions require explicit human-in-the-loop approval breakpoints (S2 Day 14) or AP2 mandates verifying the exact approved cart (S3 Day 16).
- **Zero-trust egress & hub/mesh topologies (S3 Days 20–21):** Pairs **Agent Gateway** with **Apigee** to stop runaway agent loops and enforce zero-trust backend egress (S3 Day 20), scaling across lines of business via centralized hub-and-spoke gateways, federated regional registries, and two-tier SPIFFE access policies (S3 Day 21).

### 3.3 Supply-Chain Scanning, Memory Scoping, Perimeters, and Kill-Switches
- **CI/CD Skill Scanning (S3 Day 14):** Scans `SKILL.md` modules in CI/CD to block hidden prompt injections and exfiltration before publishing to Agent Registry.
- **Scoped Agent Memory (S3 Day 15):** Prevents cross-customer, cross-department, and cross-region memory leaks using Memory Bank scopes and Cloud IAM Conditions.
- **Compliance Perimeters (S3 Day 27):** Enforces **VPC-SC**, **CMEK**, and **Data Residency** boundaries.
- **Gating Self-Evolving Agents with a Kill-Switch (S3 Day 26):** Places **five governance gates** in front of self-modifying agents and maintains a one-call **kill-switch** that rolls the agent back to its Day 0 baseline.

---

## 4. Evidence Boundaries & Open Tensions

1. **Inspection scope:** Grounded in complete reads of `raw-digests/s4-day04.md` and `raw-digests/s4-day01.md`, plus complete index reads of `seasons/season-1-index.md`, `seasons/season-2-index.md`, and `seasons/season-3-index.md`.
2. **Usability vs. friction tradeoff:** Strict sandboxes, air-gapped networks, OAuth consent prompts, and human-approval pauses add operational latency and developer setup cost; overly coarse deny rules can stall legitimate workflows, pushing users to bypass governance.
3. **What the source does not establish:** The inspected digests do not include empirical red-team bypass rates for Model Armor or semantic gateway policies, nor do they prove that code-enforced boundaries eliminate logic bugs inside authorized tools (e.g., an agent misusing an allowed write tool within its permitted scope).
