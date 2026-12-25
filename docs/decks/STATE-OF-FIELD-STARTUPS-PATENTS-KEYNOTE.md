# AI Agents: What Works, Who Wins & What Remains Open

> Canonical Markdown single source of truth for the 18-slide Market, Startups & Patents Keynote Deck (`2026–2030`).
> Exported to `apps/web/public/exports/agent-os-state-of-field-startups-patents-deck.html` via `scripts/export_landscape_keynote_deck.py`.

---

## Slide 1: Fluent AI Demos Break at Work Without Verifiable Control

- **Section:** The Problem
- **Eyebrow:** Market Reality · Proof Over Fluency
- **Icon:** `compass`
- **Thesis:** Fluency is now abundant; the next five years of durable enterprise value belong to systems that prove multi-step actions stayed safe and accurate.
- **Stat:** Proof beats fluency
- **Stat Label:** Fluent text is common; enterprise buyers pay for actions they can verify
- **Visual:** `image:landscape-startup-ecosystem-25d.jpg`
- **Caption:** Where startups crowd around demos while hard control problems stay open
- **Alt:** 2.5D Sense-to-Silicon map of the AI agent startup ecosystem across research, infrastructure, and open gaps
- **Deep-Why Question:** Why do billions spent on smarter AI text models still leave companies unable to trust automated workers with multi-step jobs?
- **Bullets:**
  - Across 9 engineering fields, 36 active startups, and 4,187 Jan–Oct 2026 U.S. Patent Office text-and-image AI filings, capital crowds demos while control layers stay open.
  - Every production agent failure traces back to 6 permanent system limits that larger model weights cannot repeal alone.
  - This briefing maps the full landscape from first principles so founders, buyers, and investors separate thin wrappers from compounding moats.
- **Speaker Notes:** Set the frame clearly: this briefing avoids hype and jargon. We trace every startup category and patent cluster back to concrete system limits.

---

## Slide 2: Every AI Agent Runs as a Four-Step Software Loop

- **Section:** The Problem
- **Eyebrow:** Core Mechanism · Four-Step Loop
- **Icon:** `loop`
- **Thesis:** An AI agent is not a mysterious mind; it is a four-step software loop pairing a text-predicting model with locked tools and independent checks.
- **Stat:** Read, act, isolate, check
- **Stat Label:** Every automated worker repeats these four steps until checks pass
- **Visual:** `svg:agent_loop_and_primer`
- **Caption:** How a software loop turns a text predictor into a checked worker
- **Deep-Why Question:** Why does moving from a single chat reply to a repeating four-step work loop suddenly expose failures that never appear in a quick demo?
- **Bullets:**
  - Each turn sends a working block of rules, history, and tool output to the model, which selects one structured command.
  - That command runs inside an isolated computer box so a mistake cannot touch production files, billing records, or private keys.
  - An independent checker grades the resulting files or numbers; the loop repeats until checks pass or a human approves the proof bundle.
- **Speaker Notes:** Use this slide to level-set mixed executive and technical rooms. Remind the audience they can press G at any time to open the plain-English glossary.

---

## Slide 3: Six Engineering Walls That Bigger Models Cannot Erase

- **Section:** The Problem
- **Eyebrow:** Systems Laws · Six Hard Limits
- **Icon:** `limits`
- **Thesis:** Bigger models improve single-step text replies, yet six physical, security, and feedback limits remain permanent systems engineering laws.
- **Stat:** 6.5× rework · 38% escapes
- **Stat Label:** Measured penalties when teams rely on bigger weights instead of hard rules
- **Visual:** `svg:six_hard_limits_matrix`
- **Caption:** Six physical and feedback bottlenecks that survive every model upgrade
- **Deep-Why Question:** Why do these six physical, security, and feedback limits stay broken even when the underlying AI model becomes much smarter?
- **Bullets:**
  - Rework & Waiting and No Hard Wall persist whenever changing line 1 forces 6.5x repeated math or rules share one stream with hostile text.
  - Bad Grader Score and Late Signal persist whenever rubber-stamp checkers report 78.2% raw scores or teams wait until step 40 to inspect work.
  - Missing Facts and Narrow Tries persist whenever parallel writers overwrite shared files or retries keep a broken first guess in view.
- **Speaker Notes:** Anchor the room here: every startup valuation and patent claim in the rest of this deck succeeds or fails based on which of these six limits it removes.

---

## Slide 4: Nine Engineering Domains Hold Twenty-Seven Unsolved Agent Problems

- **Section:** The Problem
- **Eyebrow:** Field Map · Nine Engineering Domains
- **Icon:** `grid9`
- **Thesis:** Production agent reliability decomposes cleanly into nine engineering domains, each carrying three unsolved problems across current research.
- **Stat:** Isolation, grading & review
- **Stat Label:** Three stack domains where unresolved enterprise gaps remain widest
- **Visual:** `svg:nine_fields_27_problems`
- **Caption:** Nine areas of agent engineering and the unsolved problems inside each
- **Deep-Why Question:** Why do twenty-seven separate research failures all boil down to the same nine engineering layers, and why do three of those layers stay widest open?
- **Bullets:**
  - Execution domains (F1–F3) govern memory recall, locked tool isolation, and single-writer locks across cooperating software workers.
  - Verification domains (F4–F6) govern balanced graders, branch recovery search, and exact word-piece training logs without silent drift.
  - Operations domains (F7–F9) govern small human review diffs, split prompt-and-reply serving, and plain-language team contracts.
- **Speaker Notes:** Highlight the burnt-rust accent bars (F2 Tools & Sandboxes, F4 Evals & Graders, F7 Human Review) — these three domains hold the widest commercial whitespace.

---

## Slide 5: Why Clean Research Benchmarks Fail in Multi-Tenant Work

- **Section:** Startups
- **Eyebrow:** Research to Production · Handoff Gap
- **Icon:** `bridge_lab`
- **Thesis:** Academic papers prove narrow mechanisms on clean benchmarks, while startups must survive messy permissions, billing caps, and legacy tools.
- **Stat:** Static benchmarks vs. live audits
- **Stat Label:** Papers test one clean run; companies audit every failure mode
- **Visual:** `image:landscape-research-to-startup-25d.jpg`
- **Caption:** From static academic benchmarks to multi-tenant enterprise software
- **Alt:** 2.5D Sense-to-Silicon illustration connecting university research labs to production startup infrastructure
- **Deep-Why Question:** Why does a method that scores near the top on a clean university benchmark break as soon as it touches real company permissions, budgets, and live tools?
- **Bullets:**
  - University labs publish breakthroughs on search trees, memory graphs, and verification math, usually tested on static offline datasets.
  - Production startups stall when they copy a paper's prompt loop without tenant isolation, replayable logs, and operator stop switches.
  - The strongest 2025–2026 companies translate one hard-limit theorem directly into a narrow, auditable enterprise control plane.
- **Speaker Notes:** Point out that research ideas take 12 to 24 months to harden into enterprise infrastructure, creating a predictable window for focused builders.

---

## Slide 6: Startup Capital Crowds Coding Screens While Audit Layers Stay Thin

- **Section:** Startups
- **Eyebrow:** Startup Map · 36 Active Companies
- **Icon:** `ecosystem`
- **Thesis:** Thirty-six leading startups now map directly onto the nine engineering fields, revealing intense crowding in coding screens and model serving.
- **Stat:** 36 companies · 9 layers
- **Stat Label:** Capital crowds coding screens while verification layers remain underbuilt
- **Visual:** `svg:startup_ecosystem_map`
- **Caption:** Active companies mapped across the nine layers of the agent stack
- **Deep-Why Question:** Why do company rollouts still stall in pilot even when thirty-six well-funded startups already cover every box on the market map?
- **Bullets:**
  - Memory (Letta, Mem0, Zep, Sentra), Sandboxes (E2B, Daytona, Modal, Runloop), and Orchestration (LangGraph, CrewAI, Temporal, Google ADK) anchor the runtime.
  - Evals (Braintrust, Langfuse, Arize, Promptfoo), Coding Agents (Cursor, Cognition, Poolside, Factory), and Review Gates (Graphite, CodeRabbit, Greptile, Qodo) compete for developer workflows.
  - Post-Training (Prime Intellect, Tinker, OpenPipe, SkyRL), Serving (vLLM, SGLang, Fireworks, Together), and Security (Lakera, Protect AI, Patronus, CalypsoAI) form the compute and defense base.
- **Speaker Notes:** Pause on this map: every single name listed is a real, active 2025–2026 company. The next three slides dissect where these categories still leave major gaps.

---

## Slide 7: Isolated Sandboxes Cut Escapes but Still Lack Replayable Proof

- **Section:** Startups
- **Eyebrow:** Execution Isolation · Sandboxes & Proof
- **Icon:** `quadrant`
- **Thesis:** Current sandbox startups excel at fast container startup and isolation, yet none bundle narrow key brokering with signed replayable proof.
- **Stat:** Escapes drop 38% → 1.5%
- **Stat Label:** Locked sandboxes stop host damage, yet buyers still need signed replay proof
- **Visual:** `svg:sandbox_quadrant`
- **Caption:** Fast isolation is crowded; isolation paired with signed replay proof is wide open
- **Deep-Why Question:** Why do security leaders still block sandboxed agents even when the code runs inside an isolated computer box?
- **Bullets:**
  - E2B, Daytona, Modal, and Runloop cluster in high containment, giving agents fast isolated computer boxes that cut host escapes from 38% to 1.5%.
  - Passive observability loggers sit in the lower-right: they record what went wrong after an unsafe command already executed.
  - The top-right quadrant — Proof-Carrying Execution pairing locked boxes, scoped credentials, and tamper-proof fingerprint replay logs — remains wide open.
- **Speaker Notes:** Highlight the open top-right target box. Containment stops immediate damage, while replayable proof satisfies enterprise compliance audits.

---

## Slide 8: Unversioned Chat History Causes Agents to Cite Expired Policies

- **Section:** Startups
- **Eyebrow:** Governed Memory · Expiry & Provenance
- **Icon:** `memory`
- **Thesis:** Enterprise memory is shifting from unstructured chat dumps toward time-aware graphs that track fact expiry, source fingerprints, and tenant walls.
- **Stat:** Facts need expiry dates
- **Stat Label:** Without timestamps and source hashes, stored memory turns stale and un-auditable
- **Visual:** `svg:memory_architectures`
- **Caption:** From flat chat dumps to self-edited files to time-stamped, governed records
- **Deep-Why Question:** Why does an agent with access to ten thousand company documents still quote last quarter's cancelled policy to a customer?
- **Bullets:**
  - Flat notes grow every turn, re-read outdated prices or policies, and mix unrelated logs until the working block overflows.
  - Self-edited summary files shrink prompt length, yet silent overwrites erase audit history and break multi-user permission boundaries.
  - Time-aware governed graphs stamp every fact with valid dates, pinned source fingerprints, and per-tenant read gates so agents cite verifiable state.
- **Speaker Notes:** Connect this to Letta, Mem0, Zep, and Sentra: each pushes past flat chat logs, yet enterprise-grade provenance and deletion audits remain underbuilt.

---

## Slide 9: A 15% False-Pass Grader Caps 64 Retries at 60% Real Success

- **Section:** The Numbers
- **Eyebrow:** Evaluation Math · Balanced Grading
- **Icon:** `grader`
- **Thesis:** A rubber-stamp grader reports 78.2% raw accuracy while scoring 0.000 on balanced error, and a 15% false-pass rate caps 64 retries at 60%.
- **Stat:** 78.2% raw · 0.000 real
- **Stat Label:** A 15% false-pass rate caps 64 parallel retries at 60% verified success
- **Visual:** `svg:grader_reality_chart`
- **Caption:** Why a 15% false-pass grader caps 64 parallel retries at 60% true success
- **Deep-Why Question:** Why does paying for sixty-four parallel retries still fail to push real workflow reliability past 60% when the checker misses broken runs?
- **Bullets:**
  - On skewed task sets where most samples pass, approving every output blindly produces an impressive 78.2% headline number while catching zero defects.
  - Balanced scoring exposes the illusion immediately by rating a rubber-stamp checker at 0.000.
  - When a checker passes 15% of broken runs, throwing 64x more retry compute at the model still hits a hard 60% true success ceiling.
- **Speaker Notes:** This is one of the highest-impact technical slides in the deck. Buyers and founders routinely over-spend on retries instead of hardening the checker.

---

## Slide 10: Why Agent Serving Splits Into Separate Reading and Writing Chips

- **Section:** The Numbers
- **Eyebrow:** AI Hardware & Serving · Silicon Split
- **Icon:** `compute`
- **Thesis:** Prompt reading saturates chip math units while word writing saturates memory bandwidth, creating a 6.5× cost gap between disciplined and naive stacks.
- **Stat:** 84.6% less repeated math
- **Stat Label:** Frozen prefixes, split reading/writing chip pools, and >90% cluster use
- **Visual:** `svg:training_serving_economics`
- **Caption:** Why agent workloads split into compute-bound reading chips and memory-bound writing chips
- **Deep-Why Question:** Why do two teams running the exact same AI model see a 6× gap in serving cost and reply speed on the exact same workload?
- **Bullets:**
  - Freezing fixed rules at the top of a 12-turn session cuts repeated prompt-reading math by 84.6%, dropping workload from 245,000 words to 37,800 words.
  - Separating compute-bound reading pools from memory-bandwidth-bound writing pools stops long prompt reads from stalling live replies, where chip math sits 86% idle waiting on memory.
  - Logging exact word-piece IDs speeds training replay by 7.15×, and background parallel worker queues lift cluster utilization from 29% past 90%.
- **Speaker Notes:** Tie the Sense-to-Silicon hardware split directly to gross margin: thin wrappers bleed compute on unfrozen prompts and mixed reading and writing queues; disciplined systems keep 60–75% software margins.

---

## Slide 11: Parallel Coding Agents Collide; One Serialized Writer Restores Merge Speed

- **Section:** The Numbers
- **Eyebrow:** Multi-Agent Control · Human Review
- **Icon:** `review`
- **Thesis:** Uncontrolled parallel agents create file collisions and 1,800-line diffs; a single serialized writer shipping small proof diffs restores human speed.
- **Stat:** 120-line proof diffs
- **Stat Label:** One serialized writer with small tested diffs beats clashing parallel agents
- **Visual:** `svg:human_review_control`
- **Caption:** Why one serialized writer with 120-line proof diffs beats clashing parallel agents
- **Deep-Why Question:** Why do software teams often ship code more slowly after turning on a fleet of parallel automated coding workers?
- **Bullets:**
  - When multiple agents edit the same files concurrently, overwritten lines and broken imports turn automated coding into an engineering cleanup tax.
  - Separating parallel read-only scouts from one serialized writer eliminates file clashes while preserving fast codebase discovery.
  - Capping pull requests to compact 120-line proof-carrying diffs with attached test outputs lets senior engineers verify changes in minutes.
- **Speaker Notes:** Connect this to Graphite, CodeRabbit, Greptile, and Qodo: review throughput is the real speed limit of software engineering, not code generation speed.

---

## Slide 12: Stitching Five Point Vendors Breaks End-to-End Audit Trails

- **Section:** Open Gaps & Patents
- **Eyebrow:** Integration Gap · Disconnected Vendors
- **Icon:** `canyon`
- **Thesis:** Point tools solve isolated slices of the agent loop, leaving an unbridged gap between fast execution, verified grading, and human sign-off.
- **Stat:** Handoffs break proof
- **Stat Label:** Disconnected tools break replayable records between execution and sign-off
- **Visual:** `image:landscape-whitespace-canyon-25d.jpg`
- **Caption:** The gap between disconnected point tools and one verifiable control plane
- **Alt:** 2.5D Sense-to-Silicon illustration of the gap separating point tools from unified proof-carrying systems
- **Deep-Why Question:** Why does stitching together five separate point vendors still leave a company unable to prove what its automated workers did?
- **Bullets:**
  - Sandbox vendors isolate containers without verifying business outputs; eval vendors score logs without enforcing live permission walls.
  - Enterprise buyers must stitch together five separate vendors, breaking replayable audit trails at every handoff boundary.
  - Closing this gap requires one connected operating plane where isolation, balanced grading, and human proof bundles share one ledger.
- **Speaker Notes:** Let the visual breathe here. This is the pivot from diagnosing today's fragmented market to pinpointing exact investable whitespace.

---

## Slide 13: Four High-Margin Agent Categories Remain Open Despite Startup Crowding

- **Section:** Open Gaps & Patents
- **Eyebrow:** Whitespace Scoring · Four Open Markets
- **Icon:** `heatmap`
- **Thesis:** Scoring all nine categories on crowding, hard-limit pain, margin durability, and open whitespace exposes four prime high-margin targets.
- **Stat:** Four open markets
- **Stat Label:** Proof sandboxes, balanced graders, review gates, and hard security walls
- **Visual:** `svg:whitespace_heatmap`
- **Caption:** Four high-margin agent categories remain open despite crowding in coding screens
- **Deep-Why Question:** Why do four specific layers of the stack keep strong pricing power and open room for new builders even as coding screens get crowded?
- **Bullets:**
  - Orchestration and raw Model Serving show high startup crowding and thin margins as base model providers absorb simple routing and inference.
  - Sandboxes & Execution, Evals & Graders, Code Review Gates, and Security Walls combine severe limit pain with open enterprise whitespace.
  - Memory & Context and Post-Training Infrastructure offer high margin durability for teams that own verifiable, time-stamped run ledgers.
- **Speaker Notes:** Walk across the burnt-rust 'Open' cells in the right column. Those four rows represent the highest-conviction whitespace for 2026–2030.

---

## Slide 14: U.S. Text-and-Image AI Patent Filings Surged 84% to 4,187 in 2026

- **Section:** Open Gaps & Patents
- **Eyebrow:** U.S. Patent Surge · 2023–2026 Filings
- **Icon:** `patent_surge`
- **Thesis:** U.S. Patent Office text-and-image AI filings surged 4.5× from 939 in 2023 to 4,187 in Jan–Oct 2026 (+84% year-over-year), led by SAP, Google, and IBM.
- **Stat:** 4,187 filings (+84%)
- **Stat Label:** Jan–Oct 2026 U.S. filings led by SAP (35), Google (35), and IBM (33)
- **Visual:** `svg:patent_surge`
- **Caption:** U.S. Patent Office text-and-image AI filings surged 84% to 4,187 in Jan–Oct 2026
- **Deep-Why Question:** Why are major enterprise incumbents filing thousands of AI patents now, and why do strict control and proof mechanisms remain wide open?
- **Bullets:**
  - Annual U.S. Patent Office text-and-image AI filings climbed from 939 (2023) to 1,141 (2024), 2,754 (2025), and 4,187 through October 2026 (9.99% peak share).
  - Top 2026 AI text model patent filers — SAP (35), Google (35), and IBM (33) — are locking down prompt routing, basic guardrails, and enterprise connectors.
  - Active clusters including US12412138B1, US12450494B1, US12111859B2, US12346713B1, US20250165890A1, and US20260017525A1 show rising focus on isolation and audit logs.
- **Speaker Notes:** Cite the exact U.S. Patent Office figures and real patent/publication numbers. Emphasize that incumbents are filing early, yet deterministic proof-carrying control planes remain thinly claimed.

---

## Slide 15: Prompt Patents Age Out Quickly; Deterministic Verification Protocols Last

- **Section:** Open Gaps & Patents
- **Eyebrow:** Patent Defensibility · Prompts vs. Systems
- **Icon:** `patent_shield`
- **Thesis:** Prompt templates and generic chat routing are crowded and brittle; defensible patent rights live in deterministic walls, balanced graders, and signed ledgers.
- **Stat:** Systems outlast prompts
- **Stat Label:** Prompt claims age out with new models; verification protocols compound
- **Visual:** `image:landscape-patent-terrain-25d.jpg`
- **Caption:** Crowded prompt-routing claims versus open deterministic system patents
- **Alt:** 2.5D Sense-to-Silicon terrain map contrasting crowded prompt patent claims with open deterministic system patents
- **Deep-Why Question:** Why do patents on prompt wording lose value within a year while patents on strict checking and proof protocols gain value for a decade?
- **Bullets:**
  - Crowded claim zones cover prompt formatting, basic tool selection, and surface-level text filters that expire when base models upgrade.
  - Open patent protection zones cover cross-plane mechanisms: key-brokered sandboxes, exact-ID replay logs, and false-pass-bounded grading loops.
  - Startups that patent verifiable execution and audit protocols build durable freedom to operate before enterprise incumbents consolidate the stack.
- **Speaker Notes:** Contrast surface-level prompt filings with systems-level mechanisms tied directly to the 6 hard limits.

---

## Slide 16: Falling Model Prices Compress Wrappers While Verification Ledgers Keep Margins

- **Section:** What Wins
- **Eyebrow:** Margin Migration · Ledgers Over Wrappers
- **Icon:** `moat_layers`
- **Thesis:** As base model prices fall, gross margin migrates away from thin prompt screens toward systems of record that own verified run ledgers.
- **Stat:** Ledgers keep margins
- **Stat Label:** Thin prompt screens erode; verified run ledgers stay anchored across model swaps
- **Visual:** `image:landscape-compounding-moat-25d.jpg`
- **Caption:** How gross margin shifts from thin prompt screens to durable verification ledgers
- **Alt:** 2.5D Sense-to-Silicon illustration comparing eroding thin wrappers against compounding verification moats
- **Deep-Why Question:** Why do thin prompt screens lose margin when base model prices fall 90%, while verified run ledgers keep their pricing power?
- **Bullets:**
  - Thin wrappers that only format prompts or call remote model services suffer margin compression whenever a base model absorbs their features natively.
  - Compounding moats accumulate four durable assets: tenant isolation policies, domain automated checkers, replayable audit trails, and verified run history.
  - When a company swaps underlying AI models, thin wrappers get replaced while the verification and governance plane stays anchored.
- **Speaker Notes:** Summarize the economic rule of thumb: if your product gets deleted when a new model ships, you are a wrapper; if your verification ledger gets richer, you are a moat.

---

## Slide 17: Proof-Carrying Execution Moves From 2026 Pilots to Mandatory 2030 Floor

- **Section:** What Wins
- **Eyebrow:** 2026–2030 Horizon · Mandatory Standards
- **Icon:** `horizon`
- **Thesis:** The market will move from ad-hoc chat pilots in 2026 to mandatory sandboxed execution in 2028 and audited proof-carrying standards by 2030.
- **Stat:** Pilots → Walls → Proof
- **Stat Label:** From fragmented 2026 tests to mandatory audited execution by 2030
- **Visual:** `image:landscape-2030-horizon-25d.jpg`
- **Caption:** The three-stage shift from ad-hoc pilots in 2026 to audited standards in 2030
- **Alt:** 2.5D Sense-to-Silicon architectural horizon depicting the 2026 to 2028 to 2030 evolution of AI agent infrastructure
- **Deep-Why Question:** Why will signed proof bundles shift from an optional enterprise feature in 2026 to a mandatory buying floor by 2030?
- **Bullets:**
  - 2026 (Pilot & Fragmentation): Teams test 36+ point tools while security reviews block unverified writes in finance, code, and legal.
  - 2028 (Consolidation & Hard Walls): Locked sandboxes, narrow key brokers, and balanced graders become baseline procurement checkboxes.
  - 2030 (Proof-Carrying Standard): Insurers, regulators, and enterprise buyers mandate signed proof bundles and replayable audit ledgers for every automated action.
- **Speaker Notes:** Walk the timeline from left to right. The winners of 2030 are building the audit and verification floor in 2026 before compliance makes it mandatory.

---

## Slide 18: Anchor 2026–2030 Decisions on Hard Limits, Balanced Graders, and Proof

- **Section:** What Wins
- **Eyebrow:** Action Plan · Founders, Buyers & Investors
- **Icon:** `playbook`
- **Thesis:** Every stakeholder can act today by anchoring decisions on the six hard limits, balanced grading, and replayable proof bundles.
- **Stat:** Ask for the failure log
- **Stat Label:** One diligence question separates durable infrastructure from fragile demos
- **Visual:** `svg:strategic_playbook`
- **Caption:** Concrete 2026–2030 playbooks for founders, enterprise buyers, and investors
- **Deep-Why Question:** Why does asking for a vendor's failure log and balanced checker score immediately separate durable 2030 infrastructure from a fragile 2026 demo?
- **Bullets:**
  - Founders: Build directly on an unrepealable hard limit, ship compact proof bundles on every action, and patent deterministic control mechanisms.
  - Enterprise Buyers: Require locked sandboxes and balanced grader scores during diligence, starting every pilot read-only before enabling capped writes.
  - Investors: Avoid thin prompt wrappers vulnerable to model upgrades; back open whitespace in proof-carrying execution, graders, diff gates, and security walls.
- **Speaker Notes:** Close with the diligence question: 'Show me your balanced error score and replayable proof log when a run fails.' If a vendor cannot answer, walk away.
