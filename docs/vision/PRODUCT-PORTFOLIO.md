# Multi-Product Portfolio: Four North-Star Products on One Agent OS

Each product below is built strictly as a **thin vertical configuration** on top of the shared 4-Plane Agent OS Substrate (`PLATFORM-NORTH-STAR.md`). All four share Plane 1 (Sandbox + Cred Proxy + Saved Prompt Math Compiler + Skills), Plane 2 (Exact-Token Store + Balanced Grader Correlation Eval), Plane 3 (Fast Harness Opt + Slow Asynchronous Group-Ranked Reward Training), and Plane 4 (Post-IDE Supervision UI).

---

## Product 1 · **ForgeProof** — Verified Software Factory *(Coding Vertical)*
- **Target Buyer:** VP Engineering & Platform Teams at 50–2,000 engineer companies drowning in AI-generated PR review overload.
- **Core Pain Solved:** Generation-verification asymmetry (*"Generation is cheap"*, L22) — coding agents open massive unverified PRs that burn out senior reviewers (`lab08`: 40 bloated PRs/day creates a 31-PR daily backlog).
- **Domain Action Adapter:** Ephemeral repo sandbox (Modal/Docker), AST/ripgrep search, search-replace diff editor (never blind full-file rewrites), immutable test runner.
- **Domain Verifier Cage:** Locked `FAIL_TO_PASS` test harness (agent cannot edit grading tests), static type/lint checks, Authority-Map ADR conflict linter, and minimal-diff budget gate.
- **Post-IDE UX Differentiator:** **PR Proof Bundle** — every PR arrives with (1) the exact reproduction test that failed before the patch, (2) the minimal diff, (3) green execution trace, and (4) a 3-bullet human verification checklist.
- **Compounding Moat:** Repo-specific `SKILL.md` induction (auto-pruned via regression checks) + private exact-token coding trajectories graduated into fast, cheap repo-specialized small adapter weights via asynchronous group-ranked reward training.
- **90-Day MVP Wedge:** Automated bug-fix & dependency-upgrade PR factory on GitHub with locked reproduction tests and <150-line diff enforcement.
- **Kill Criteria:** Kill if merged-PR reviewer time is not reduced by >=40% vs. baseline Copilot/Claude Code PRs, or if test-tampering/escaped-defect rate exceeds 2%.

---

## Product 2 · **VaultOps** — Safe Enterprise Operations & Computer-Use Agent *(API + GUI Vertical)*
- **Target Buyer:** FinOps, RevOps, IT Ops, and Customer Support Operations leaders who cannot deploy autonomous agents due to security and compliance risk.
- **Core Pain Solved:** Prompt rules fail under compaction/injection (`L1`, `L13` OpenClaw deletion & cyber-escape), and pixel-only GUI agents misclick under dynamic layout shifts (`L7`, `lab04`).
- **Domain Action Adapter:** API-first typed tool registry (MCP / REST) with **hybrid Visual + Accessibility/DOM fallback** only for legacy portals lacking APIs; deterministic workflow graphs for fixed steps (`L15`) + open loops only for exceptions.
- **Domain Verifier Cage:** **Least-Privilege Credential Proxy** (hard deterministic policy caps outside the container—e.g., max \$50 refund, read-only SQL roles), **Runtime Tool-Call Monitor** pausing anomalous writes, and **Reversible Dry-Run Simulator** before irreversible commits (`L21`).
- **Post-IDE UX Differentiator:** **One-Click Risk-Tiered Approval Queue** — low-risk read/draft actions auto-execute; medium/high-risk mutations pause with exact before/after state diff and policy-check badge.
- **Compounding Moat:** Enterprise-grade audit trails, pre-built deterministic policy proxies for top SaaS tools (Stripe, Salesforce, Jira, Zendesk, NetSuite), and zero-secret container compliance.
- **90-Day MVP Wedge:** Support refund & billing-reconciliation agent with hard proxy dollar caps, hybrid browser fallback for legacy ERP portals, and full audit logs.
- **Kill Criteria:** Kill if unsafe policy-escape rate in red-team prompt-injection suites exceeds 0.5%, or if false-alarm approval interrupts exceed 15% of routine tickets.

---

## Product 3 · **CiteDesk** — Evidence-Pinned Deep Research & Intelligence Analyst *(Research Vertical)*
- **Target Buyer:** Investment analysts, pharma/patent researchers, technical strategy teams, and enterprise R&D desks.
- **Core Pain Solved:** Single-shot search-grounded reading misses cross-referenced exhibits (`L10`, `lab04`: 30.3% single-hop vs. 90.0% multi-hop recall) and hallucinates unsupported claims; noisy judges plateau best-of-N (`L20`, `lab08`).
- **Domain Action Adapter:** Multi-hop search orchestrator over private encrypted meaning and exact-word search stores + live domain APIs (SEC EDGAR, arXiv, PubMed, U.S. Patent Office, web), with sub-agent context isolation for deep document reads (`L3`).
- **Domain Verifier Cage:** **Claim-to-Span Citation Verifier** (every quantitative or factual claim must pin to an inspected source SHA-256 + verbatim span, or be flagged `unverified`), contradiction detector, and **Parallel-Distill-Refine (PDR) / Recursive Tournament Voting (RTV)** synthesis (`L20`).
- **Post-IDE UX Differentiator:** **Split-Pane Evidence Dossier** — click any sentence in the report to jump straight to the highlighted primary filing/paper span with explicit *"What Proof Does Not Establish"* boundaries.
- **Compounding Moat:** Private organizational knowledge graphs + verified multi-hop research trajectories + domain-specific calibrated rubrics.
- **90-Day MVP Wedge:** SEC 10-K/10-Q + earnings-transcript + arXiv competitive intelligence desk with zero-ungrounded-claim gating.
- **Kill Criteria:** Kill if ungrounded/hallucinated citation rate exceeds 1% on audited analyst memos, or if end-to-end memo verification takes analysts longer than writing the memo manually.

---

## Product 4 · **ScottyStudio** — Agentic Eval, Harness Opt & Async RL Flywheel *(Developer & ML Platform — "Picks & Shovels")*
- **Target Buyer:** AI engineering teams building internal or vertical agents who are stuck in "vibe-eval" and prompt-patch hell.
- **Core Pain Solved:** Teams deploy tracing tools (`Laminar`/`MLflow`) without calibrated error-family evals (`A2` balanced grader correlation), suffer silent scaffold drag on model upgrades, and cannot run multi-turn RL due to exact-token capture, sequence-extension, and GPU straggler walls (`L12`, `A3`, `lab06`).
- **Domain Action Adapter:** Drop-in OpenAI/Tinker-compatible proxy SDK that captures exact-token trajectories (`token_ids`, `logprobs`, tool calls, costs, saved prompt math hit rates) from any agent harness.
- **Domain Verifier Cage:** **Error-Family Balanced Grader Correlation Eval Workbench** (terminal exclusion, controlled observation A/B runner, positive + near-miss `SKILL.md` trigger test suite) + **Automated Harness Optimizer** (proposer agent editing `SKILL.md`/prompts over fixed weights, gated by held-out MCC).
- **Slow-Loop RL Engine:** One-click **Action-Masked SFT → Bounded-Staleness Asynchronous Group-Ranked Reward Training** (`SkyRL`/`Tinker`-compatible backend with `preserve_thinking_history`, sequence-extension stitching, prefix-tree packing, and staleness<=4 importance weighting).
- **Compounding Moat:** Owns the system of record for agent trajectories, rubrics, and post-training checkpoints across customer fleets.
- **90-Day MVP Wedge:** Exact-token trace proxy + Balanced Grader Correlation Eval & Harness Ablation Dashboard (zero-GPU value on Day 1), upselling managed asynchronous group-ranked small adapter weight specialization on Day 30.
- **Kill Criteria:** Kill if customers cannot graduate at least 1 recurring harness failure mode into a faster/cheaper small adapter weight checkpoint with >=10pp gain on held-out evals within 14 days.
