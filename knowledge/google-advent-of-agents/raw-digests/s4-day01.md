---
season: 4
season_name: "Season 4 — December 2026 (Getting Work Done with Gemini)"
day: 1
date: "Dec 1"
weekday: "Tue"
track: "dev-week"
week: "{DEV}"
week_title: "Dev Week Warm-Up"
title: "Inside Gemini: Desktop, Workspace, Mobile & CLI"
summary: "Follow one cloud workflow from Google Workspace slides to desktop models, terminal tasks, and mobile updates without losing context."
presenter: "Adam Fisher · Google Cloud"
duration: "13:58"
tags: ["Intro", "Dev Week Warm-Up"]
has_agent_brief: true
canonical_url: "https://adventofagents.com/2026/12/01"
markdown_url: "https://adventofagents.com/2026/12/01.md"
video_url: "https://www.youtube.com/watch?v=xgYDSQbY9n4"
---

# ✦ Day 01: Inside Gemini: Desktop, Workspace, Mobile & CLI

> **Season 4 — December 2026 (Getting Work Done with Gemini)** · {DEV} (Dev Week Warm-Up) · Dec 1 (Tue) · [Interactive Web View](https://adventofagents.com/2026/12/01?utm_source=adventofagents&utm_medium=markdown&utm_campaign=adventofagents_s4_2026&utm_content=day01) · [Raw Markdown](https://adventofagents.com/2026/12/01.md?utm_source=adventofagents&utm_medium=markdown&utm_campaign=adventofagents_s4_2026&utm_content=day01)

**Presenter:** Adam Fisher · Google Cloud · **Duration:** 13:58

**Summary:** Follow one cloud workflow from Google Workspace slides to desktop models, terminal tasks, and mobile updates without losing context.

## Overview

One shared session carries your work smoothly across desktop, Workspace apps, mobile, and CLI.

## Watch

- [Watch on YouTube](https://www.youtube.com/watch?v=xgYDSQbY9n4)

## Agent Brief: End-to-End Multi-Surface Workflow

This walkthrough from [Welcome to Gemini at Work 2026](https://cloud.google.com/blog/products/ai-machine-learning/welcome-to-gemini-at-work-2026?utm_source=adventofagents&utm_medium=markdown&utm_campaign=adventofagents_s4_2026&utm_content=day01) shows one persistent Gemini cloud session moving across desktop, Microsoft 365, Google Workspace, mobile Slack, and the CLI without losing context or governance controls.

### Core Architecture Shown

- **Unified prompt box and persistent cloud sandbox:** Describe an objective rather than manual steps. Gemini creates a plan, spawns subagents, writes code, and executes inside an isolated Agent Sandbox.
- **Multi-model Smart Routing:** Auto mode selects the best model per subtask across Gemini models (Argon for frontier reasoning, Flash for speed, Omni for media, Gemma for edge) and Anthropic Claude to balance accuracy, latency, and cost.
- **Projects, Skills, and Tools (MCP):** Group files, reusable plain-English Skills (from a company registry, GitHub repo, or personal library), and connectors (Google Workspace, Microsoft 365, Slack, Jira, BigQuery, Salesforce, ServiceNow, and internal or external MCP servers).
- **Four-layer memory and Dream Mode:** Gemini combines session memory (multi-day tasks), semantic memory (structured knowledge), procedural memory (reusable skills), and episodic memory (past runs). Dream Mode distills conversations and user edits into preferences such as bottom-line-up-front summaries and formatting rules.
- **Enterprise governance and FinOps:** Each agent receives a cryptographically attested identity separate from human users, full execution traces (subagents, LLM calls, policy checks, and tool calls), org-wide Agent Gateway policies (blocking sensitive data leaks and requiring human approval for external email), and hard per-project spend caps in the Cloud Billing Console.

### Workflow Steps Demonstrated

1. **Launch-pack generation in Microsoft 365:** From one prompt, Gemini loads a corporate brand skill, creates a SharePoint PowerPoint launch deck, builds an Excel revenue model, and embeds a Gemini Omni product walkthrough video.
2. **Team coworker inside Google Workspace:** A dedicated events coworker receives its own Workspace account, email address, calendar, and Drive, seeing only shared files and spaces. Tagging it in Google Chat drafts a launch-readiness Doc from a team template; tagging it in a Doc comment applies suggested edits and replies under its own identity in version history.
3. **Approval-gated scheduling and proactive inbox triage:** Gemini resolves regional leads from existing team context, checks calendars across time zones, requests approval before emailing external participants, and proactively flags a leadership meeting risk in Gmail so a single click prepares an executive brief.
4. **Mobile voice continuity in Slack:** Picking up the same cloud session on mobile, Gemini scans 35 customer feedback comments across three Slack threads and merges them into the in-progress executive summary.
5. **No-code microsite to terminal deployment:** Gemini prototypes an interactive HTML launch-readiness dashboard from Google Sheets and Jira blockers, then executes the same build, test, debug, and Firebase deployment workflow in the terminal using the Antigravity CLI (`agy`).
6. **Scheduled morning routines with feedback loops:** A daily wake-up job drafts replies to new emails; when the user edits a draft before sending, Gemini reviews the diff to improve future drafts.

### Video Chapters

- `00:00` [Introduction to Gemini](https://www.youtube.com/watch?v=xgYDSQbY9n4&t=0s): Single prompt box across desktop, web, mobile, and CLI.
- `01:05` [Agent setup and configuration](https://www.youtube.com/watch?v=xgYDSQbY9n4&t=65s): Model auto-routing, Projects, Skills, and enterprise connectors.
- `02:11` [Executing complex tasks](https://www.youtube.com/watch?v=xgYDSQbY9n4&t=131s): Subagent plan trace, corporate brand skill, PowerPoint, Excel model, and Gemini Omni video.
- `03:53` [Workspace integration](https://www.youtube.com/watch?v=xgYDSQbY9n4&t=233s): Dedicated coworker account in Google Chat and suggested edits in Google Docs.
- `05:43` [Proactive assistance](https://www.youtube.com/watch?v=xgYDSQbY9n4&t=343s): Approval-gated multi-party meeting scheduling via Workspace Intelligence.
- `07:07` [Context-aware management](https://www.youtube.com/watch?v=xgYDSQbY9n4&t=427s): Proactive Gmail risk card and mobile Slack voice triage across 35 comments.
- `08:51` [Custom tool development](https://www.youtube.com/watch?v=xgYDSQbY9n4&t=531s): No-code HTML launch microsite from Sheets + Jira and matching Antigravity CLI (`agy`) workflow.
- `10:28` [Personalization and learning](https://www.youtube.com/watch?v=xgYDSQbY9n4&t=628s): Dream Mode memory distillation and self-improving morning email routines.
- `11:58` [Governance and control](https://www.youtube.com/watch?v=xgYDSQbY9n4&t=718s): Unique agent identity, execution trace audits, Agent Gateway policies, and hard project budget caps.
- `13:41` [Conclusion](https://www.youtube.com/watch?v=xgYDSQbY9n4&t=821s): Cross-surface continuity for individuals and teams.

### Agent Action Patterns

- **Delegate outcomes, not click paths:** Specify the target deliverables, source systems, brand skill, and acceptance criteria in one objective prompt.
- **Scope coworker permissions via native sharing:** Give team agents dedicated identities so access follows existing Drive, Chat, and Workspace ACLs without extra data copies.
- **Pair autonomy with hard gates:** Require human-in-the-loop approval for external communication, enforce org-wide data policies in Agent Gateway, and set per-project billing caps before turning on scheduled routines.

### Companion Reading

- **[Welcome to Gemini at Work 2026 (Google Cloud Blog)](https://cloud.google.com/blog/products/ai-machine-learning/welcome-to-gemini-at-work-2026?utm_source=adventofagents&utm_medium=markdown&utm_campaign=adventofagents_s4_2026&utm_content=day01)**: Keynote overview covering Tools/MCP Registry, Skills Registry, four-layer memory, Knowledge Catalog, Smart Storage, Borderless Lakehouse, industry specializations (Financial Services and Legal), Agent Gateway, and TPU 8i infrastructure.

## Resources & Links

- **[Try Gemini Enterprise](https://cloud.google.com/gemini-enterprise?utm_source=adventofagents&utm_medium=markdown&utm_campaign=adventofagents_s4_2026&utm_content=day01)**
- **[Explore Google Workspace AI](https://workspace.google.com/solutions/ai/?utm_source=adventofagents&utm_medium=markdown&utm_campaign=adventofagents_s4_2026&utm_content=day01)**

## Completion Badge

Watch on the [interactive Day 1 page](https://adventofagents.com/2026/12/01?utm_source=adventofagents&utm_medium=markdown&utm_campaign=adventofagents_s4_2026&utm_content=day01) to unlock your Google Developer Profile badge.
