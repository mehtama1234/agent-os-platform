# Agent OS — Enterprise Rollout & Architecture Deck

**Format:** Canonical Markdown Single Source of Truth (10 Slides)  
**Rendered Export:** `apps/web/public/exports/agent-os-enterprise-deck.html`  
**Audience:** Chief Information Security Officers, Engineering Leaders, Operations, and Compliance Teams

---

## Slide 1: Deploying AI Agents Your Security & Engineering Teams Can Audit

Section: Security & Verification
Eyebrow: Enterprise Architecture
Thesis: Agent OS separates model reasoning from tool execution, verification, and write approval so every automated action is bounded and inspectable.
Stat: Auditable by Default
Stat Label: Strict separation between reasoning, execution, checking, and sign-off
Visual: image:big-picture-4plane-os-25d.jpg
Caption: Strict separation across execution, automated verification, learning, and governance.
Deep-Why Question: Why do security reviews stall ordinary AI tools while approving architectures with explicit execution and verification boundaries?
Bullets:
- Security teams get hard container isolation, narrow credential brokers, and zero unapproved external writes.
- Engineering teams get small, proof-carrying diffs checked automatically before a human opens a review.
- Operations and compliance teams get a replayable audit ledger pinning every input, tool call, and approval.
Speaker Notes: Set expectations for security and engineering leaders: this architecture assumes AI models will make mistakes and builds hard walls so mistakes cannot cause damage.

---

## Slide 2: Locked Sandboxes Cut Hostile Instruction Escapes From 38.0% to 1.5%

Section: Security & Verification
Eyebrow: Security & Isolation
Thesis: Instruction text inside a shared stream cannot stop hostile inputs; real security lives in locked sandboxes and code-enforced boundaries.
Stat: 38% → 1.5%
Stat Label: Hostile escape rate drop with outside-the-model sandboxes
Visual: image:plane1-harness-sandbox-25d.jpg
Caption: Throwaway execution boxes keep host files and secret keys unreachable from untrusted tool runs.
Deep-Why Question: Why does telling a model in plain text to ignore hostile instructions still fail 38% of the time?
Bullets:
- Every tool call runs inside a throwaway locked box with strict filesystem, network, and spending limits.
- Secret keys never enter untrusted work areas; a narrow gatekeeper signs approved requests outside the sandbox.
- Moving enforcement outside the model cuts hostile instruction escapes from 38.0% down to 1.5%.
Speaker Notes: Walk security teams through the boundary: untrusted documents and code never share memory or credentials with production databases.

---

## Slide 3: Independent Checkers and Balanced Audits Catch Silent Fake Passes

Section: Security & Verification
Eyebrow: Automated Verification
Thesis: Independent automated checkers grade final files, test suites, and rendered screens so agents never approve their own mistakes.
Stat: 15% Cap
Stat Label: False-pass graders cap 64 retries at 60%; exact checks remove the ceiling
Visual: image:plane2-harbor-evals-25d.jpg
Caption: Balanced error scores and locked post-run grading cages prevent agents from gaming their own checks.
Deep-Why Question: Why do extra retries fail to fix an agent when the automated grader stamps wrong answers as passing?
Bullets:
- Rubber-stamp graders can display 78.2% raw accuracy while missing every real bug; balanced error scores expose blind spots immediately.
- Even a 15% false-pass rate caps picking the best of 64 retries at 60%, proving exact checks beat extra retries.
- Consecutive-run tests verify that workflows succeed reliably across repeated trials rather than one lucky pass.
Speaker Notes: Show engineering leads how isolated post-run grading prevents agents from editing test files or faking green checks.

---

## Slide 4: Small Proof-Carrying Diffs Keep Human Reviewers Ahead of Agent Output

Section: Operations & Learning
Eyebrow: Human Control
Thesis: Small diffs paired with automated proof bundles let senior engineers approve more work in less time without losing code understanding.
Stat: Small Diffs
Stat Label: Proof-carrying changes calibrated to human review budgets
Visual: image:plane4-human-trust-25d.jpg
Caption: Proof bundles, diff budgets, and instant stop switches keep human reviewers in command.
Deep-Why Question: Why does generating ten times more code slow shipping down unless diff size and proof quality are bounded?
Bullets:
- Large automated dumps create review backlogs and understanding debt across engineering teams.
- Agent OS enforces focused diffs attached to exact test results, source spans, and risk labels.
- Stakes-based rules route low-risk read checks automatically while pausing high-stakes writes for named human sign-off.
Speaker Notes: Address the code-review bottleneck directly: engineering velocity increases only when verification and human comprehension keep pace with generation.

---

## Slide 5: System Controls Cut Rework by 84.6% Before Any Custom Model Training

Section: Operations & Learning
Eyebrow: Measurable ROI
Thesis: First-principles system controls deliver verified reductions in compute waste, silent visual defects, and security escape risk.
Stat: -84.6% Rework
Stat Label: 84.6% less prompt rework · 95% visual check · 38% -> 1.5% escapes
Visual: svg:enterprise_roi_bars
Caption: Measured Lab Gains: Rework, Visual Verification, and Security Escapes
Deep-Why Question: Why do the largest day-one cost and risk savings come from system controls rather than custom model training?
Bullets:
- Freezing fixed rules at line 1 cuts 12-turn repeated prompt math from 245,000 words to 37,800 words (84.6% less rework).
- Pairing image inspection with text checks lifts visual verification reliability to 95.0% compared to blind text self-checks.
- Moving policy enforcement outside the model cuts hostile escape rates from 38.0% down to 1.5%.
Speaker Notes: Walk buyers through each bar pair: every number is reproduced by a deterministic local Python script in our open verification suite.

---

## Slide 6: Exact Word-Piece Logs and Parallel Queues Lift Training Chip Use Past 90%

Section: Operations & Learning
Eyebrow: Safe Learning
Thesis: Exact-ID run logs and bounded parallel training queues let organizations improve agent reliability without stalling live machines or causing drift.
Stat: 29% → >90%
Stat Label: Worker machine utilization via bounded parallel training queues
Visual: image:plane3-scottyrl-flywheel-25d.jpg
Caption: Exact word-piece history and bounded parallel queues turn verified runs into safer model updates.
Deep-Why Question: Why do naive self-training loops quietly lose accuracy while exact-ID records and unseen tests steadily improve reliability?
Bullets:
- Recording exact word-piece IDs prevents subtle boundary mismatches when replaying historical runs for model updates.
- Overlapping practice runs through a bounded training queue lifts worker machine usage from 29% to above 90%.
- Candidate updates must pass fresh unseen test suites in ScottyStudio before any production traffic shifts.
Speaker Notes: Clarify for privacy and AI platform leaders: learning uses explicit per-purpose permissions, withdrawal cleanup, and unseen holdout verification.

---

## Slide 7: On-Demand Tool Manuals and Single-Writer Locks Connect Existing Software Cleanly

Section: Governance & Rollout
Eyebrow: Interoperability
Thesis: Standardized tool manuals and agent-to-agent handoffs connect existing enterprise software without rewriting your security core.
Stat: Zero Edit Collisions
Stat Label: Parallel read scouts paired with serialized writes and on-demand manuals
Visual: image:advent-protocols-mesh-25d.jpg
Caption: On-demand tool manuals and typed handoffs connect existing enterprise systems cleanly.
Deep-Why Question: Why can teams connect dozens of internal tools safely only when manuals load on demand and writes stay serialized?
Bullets:
- On-demand tool manuals load instructions only when needed, keeping the working context clean and predictable.
- One-writer, many-readers coordination lets specialist read workers gather facts in parallel without file edit collisions.
- An open tool registry lets internal APIs, ticketing systems, and billing ledgers plug in under existing tenant caps.
Speaker Notes: Reassure enterprise architects that Agent OS integrates with existing Git hosts, ticketing queues, and billing systems through narrow typed interfaces.

---

## Slide 8: Per-Tenant Isolation, Rate Caps, and SHA-256 Logs Satisfy Enterprise Audits

Section: Governance & Rollout
Eyebrow: Governance & Compliance
Thesis: Strict per-tenant isolation, fair-share request caps, and SHA-256 pinned evidence logs satisfy enterprise security and audit reviews.
Stat: 100% Replay
Stat Label: Per-tenant isolation · role approvals · instant operator stop switch
Visual: svg:governance_flow
Caption: Multi-Tenant Governance: Isolation, Approvals, and Replayable Audits
Deep-Why Question: Why do per-tenant isolation, fair rate caps, and replayable logs stop one runaway team from disrupting other business units?
Bullets:
- Each tenant runs with separate database boundaries and per-tenant rate caps so one busy team never stalls another.
- Dedicated background workers keep maintenance and alert loops separated from live customer web traffic.
- Every run stores exact inputs, checker outcomes, and named human approvals for full end-to-end replay.
Speaker Notes: Highlight operational maturity: clean service boundaries, bounded database connections, and instant per-tenant kill switches.

---

## Slide 9: Laptop-Verifiable Open Labs Let Security Teams Audit Every Claim First

Section: Governance & Rollout
Eyebrow: Open Verification
Thesis: Anyone on your security or engineering team can run our local verification labs to verify every claim before a pilot begins.
Stat: Laptop-Verifiable
Stat Label: Independent benchmarks your security team can run before a pilot
Visual: image:cs329z-compound-ai-25d.jpg
Caption: Reproducible local benchmarks give security and engineering teams a shared verification standard.
Deep-Why Question: Why publish our core verification labs openly instead of keeping evaluation methods behind a closed sales wall?
Bullets:
- Every verification lab runs deterministically on a standard laptop with zero paid GPU clusters or hidden APIs.
- Plain-language engineering briefs document the exact cause-and-effect mechanisms across university and lab curricula.
- Teams use the open labs to train internal engineers and establish shared hiring and review standards.
Speaker Notes: Invite the audience to run the local verification suite with their own engineering teams during technical diligence.

---

## Slide 10: Thirty-Day Enterprise Pilot: Four Weekly Gates From Read-Only to Capped Writes

Section: Governance & Rollout
Eyebrow: Pilot Blueprint
Thesis: A four-week gated rollout takes one high-value workflow from read-only discovery to audited, capped production writes.
Stat: 30-Day Pilot
Stat Label: 4 weekly gates · read-only first · audited production cutover
Visual: svg:pilot_timeline
Caption: 30-Day Enterprise Pilot Blueprint: Zero-Risk Rollout Checklist
Deep-Why Question: Why can a 30-day pilot prove measurable value without ever exposing live systems to unverified writes?
Bullets:
- Week 1–2: Connect one target workflow in read-only mode, enforce tenant caps, and wire automated checkers on 25 real tasks.
- Week 3: Run shadow tasks generating small proof-carrying diffs while measuring false passes and human review minutes.
- Week 4: Complete security audit replay and enable hard-capped production writes with an instant operator stop switch.
Speaker Notes: Close with clear next steps: select one high-consequence workflow, assign a security and engineering sponsor, and start Week 1 in read-only mode.
