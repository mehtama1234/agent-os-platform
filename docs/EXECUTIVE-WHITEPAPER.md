# Agent OS: Why automated work needs hard limits, clear proof, and human sign-off

> **Review notice:** This whitepaper is a working draft waiting for human review. Every test result below comes directly from verified local test suites in this repository. External customer trials and live cloud deployments remain separate milestones.

## 0. Start From Zero (No Background Needed)

Many companies now use automated software assistants to read customer requests, edit computer files, and look up billing records. An assistant can finish those tasks in seconds, but speed alone is dangerous if the assistant makes a mistake or takes an action nobody approved.

Agent OS is a shared safety and checking layer that sits between those assistants and real company records. It enforces hard limits on what an assistant is allowed to touch, checks whether the work actually succeeded, and requires human sign-off before risky changes go live.

## 1. The Short Answer

The hard problem is no longer getting an automated assistant to take action. The hard problem is knowing whether the action was allowed, whether the expected outcome actually happened, and stopping unapproved changes before they cause damage.

Agent OS runs bounded automated workflows across four practical tools with one hard rule: **zero unapproved writes**.

## 2. Why Current Automation Approaches Break

When teams connect automated assistants directly to billing systems, software folders, or research archives, four predictable failures happen:

1. **Silent overreach:** An assistant given broad passwords can issue refunds, edit files, or read private customer records beyond what was approved.
2. **Unchecked outcomes:** An assistant reports "done" based on its own summary even when the billing record, test result, or source document disagrees.
3. **One busy customer slowing everyone else down:** One runaway job or heavy customer can use up all shared database capacity and stall every other team.
4. **Shortcut learning:** When automated systems retrain on their own outputs without strict outside checks, they chase easy scores while real accuracy drops.

## 3. The Core Design (Four Clean Layers)

Agent OS splits every automated job into four separate layers enforced by automated structure checks on every build:

1. **Layer 1 — Safe Execution:** Keeps secret passwords out of untrusted work areas, enforces hard spending and action limits, and writes down the planned action before calling any outside system so retries never charge a customer twice.
2. **Layer 2 — Independent Verification:** Checks real outcomes using locked test suites, locked source copies, and exact time-stamped records instead of trusting the assistant's own claim.
3. **Layer 3 — Controlled Improvement:** Records exact inputs and outputs, tracks clear permission grants for each purpose, and stops training immediately if a source is withdrawn or an operator flips the stop switch.
4. **Layer 4 — Multi-Customer Service Layer:** Keeps each customer's records strictly separated inside the database, caps how many requests one customer can run at once, and organizes all 42 service actions into 12 clean, separate modules.

## 4. Four Practical Tools Built on One Foundation

| Tool | What It Does in Plain English | Primary Safety Rule |
| :--- | :--- | :--- |
| **VaultOps** | Compares customer-support promises against actual billing records to find missed refunds or mismatches. | Starts strictly read-only; requires clear human approval and hard spending limits before any live change. |
| **ForgeProof** | Runs assistant-written software edits inside locked test rooms and attaches a complete proof bundle before a human approves the change. | The assistant cannot edit its own tests or skip the check. |
| **CiteDesk** | Stores locked, time-stamped source documents and verifies that every written claim matches a real passage of text. | Expired or withdrawn sources are immediately blocked and removed. |
| **ScottyStudio** | Measures whether a new model or rule actually improves real accuracy on fresh unseen test cases before anyone deploys it. | Rejects shortcut gains and stops automatically when an operator flips the stop switch. |

## 5. What Is Verified Today vs. What Still Needs External Proof

| Check | Current Status |
| :--- | :--- |
| Four-layer clean structure with zero mixed-in routes in the main startup file | **Verified** by automated structure tests (3 of 3 passing) |
| Per-customer request limits, database connection budgets, and new-tool registration | **Verified** by automated scale and extension tests (14 of 14 passing) |
| Six core safety and checking rules | **Verified** by acceptance test suite (6 of 6 passing) |
| Full local practice run (separated customers, stop switches, health checks) | **Verified** (all checks passed) |
| Live hosted cloud database, real billing and support partner trials, and outside audits | **Pending** (live partner actions stay safely turned off until completed) |

## 6. What Would Prove Us Wrong

This design would be unnecessary if general-purpose automated assistants never exceeded spending limits, never reported failed actions as finished, never mixed up one customer's records with another's, and improved reliably without step-by-step outside checks or human review.
