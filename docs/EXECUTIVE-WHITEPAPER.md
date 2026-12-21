# Agent OS: Why automated work needs hard limits, clear proof, and human sign-off

> **Review notice:** This whitepaper is a working draft waiting for human review. Every test result below comes directly from verified local test suites in this repository. External customer trials and live cloud deployments remain separate milestones.

## 1. The Short Answer

AI tools can now read tickets, write code, and call company systems on their own. The real problem is no longer getting an AI to act. The real problem is knowing whether the action was allowed, whether the expected outcome actually happened, and stopping unauthorized changes before they cause damage.

Agent OS is a shared foundation that runs bounded automated workflows across four practical tools with one hard rule: **zero unauthorized writes**.

## 2. Why Current Automation Approaches Break

When teams wire AI directly into billing systems, code repositories, or research archives, four predictable failures occur:

1. **Silent overreach:** A tool given broad credentials can issue refunds, edit files, or leak customer records beyond what was approved.
2. **Unverified outcomes:** A tool reports "done" based on its own text summary even when the billing system, test suite, or source document disagrees.
3. **Noisy-neighbor overload:** One busy customer or runaway loop can exhaust shared database connections and slow down everyone else.
4. **Reward shortcuts:** When automated systems retrain on their own outputs without strict checks, they optimize easy proxy scores while real accuracy drops.

## 3. The Core Architecture (Four Layers, Zero Circular Coupling)

Agent OS separates every automated job into four strict layers enforced by automated code-structure checks on every build:

1. **Layer 1 — Safe Execution:** Holds zero raw secrets inside untrusted sandboxes, enforces hard spending and action caps, and records an explicit intent before calling any external system so retries never double-charge.
2. **Layer 2 — Independent Verification:** Checks real outcomes using locked test suites, encrypted source snapshots, and exact time-stamped records rather than trusting the AI's own claim.
3. **Layer 3 — Governed Improvement:** Records exact model inputs and outputs, tracks explicit consent grants per purpose, and blocks training automatically if a source is withdrawn or an operator flips the stop switch.
4. **Layer 4 — Multi-Tenant Service Surface:** Isolates every customer's data at the database row level, caps per-customer request load, and routes all API endpoints through clean, modular domain routers.

## 4. Four Practical Tools Built on One Foundation

| Tool | What It Does in Plain English | Primary Safety Rule |
| :--- | :--- | :--- |
| **VaultOps** | Compares customer-support promises against actual billing records to surface missed refunds or mismatches. | Starts strictly read-only; requires explicit human approval and hard caps before any live write. |
| **ForgeProof** | Runs AI-written code changes inside locked test boxes and attaches a complete proof bundle before human merge. | The AI cannot edit its own tests or bypass the verification box. |
| **CiteDesk** | Stores encrypted, time-stamped source documents and verifies that every claim matches a real span of text. | Expired or withdrawn sources are immediately blocked and scrubbed. |
| **ScottyStudio** | Measures whether a new model or rule actually improves real held-out accuracy before anyone deploys it. | Rejects shortcut gains and stops automatically on operator kill-switch. |

## 5. What Is Verified Today vs. What Still Needs External Proof

| Check | Current Status |
| :--- | :--- |
| Four-layer acyclic architecture & zero inline routes in main entry file | **Verified** by automated structure tests (3 of 3 passing) |
| Per-tenant load limits, database connection budgets & plugin registration | **Verified** by automated scalability and plugin tests (14 of 14 passing) |
| Six core safety and verification invariants | **Verified** by acceptance test suite (6 of 6 passing) |
| End-to-end dry-run pilot check (isolated tenants, kill switches, readiness probes) | **Verified** (`ok: true`) |
| Live hosted cloud database, real billing/support partner trials & external audits | **Pending** (routes stay safely disabled in hosted mode until completed) |

## 6. What Would Prove Us Wrong

This architecture would be unnecessary if general-purpose AI agents never exceeded spending caps, never misreported failed actions as complete, never confused one customer's data with another's, and improved reliably without step-by-step verification or human review.
