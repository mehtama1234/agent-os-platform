# How can a helpful always-on assistant read your screen and tools without leaking secrets or taking harmful actions? — Clean Companion Writeup

> **Domain:** `stanford-cs329z` · **Fundamental Limit:** `boundary_constraint` · **Status:** `draft_awaiting_meaning_review`

## Plain-Language Takeaway
**Puzzle:** When an assistant watches your screen, reads messages, and runs terminal commands, why aren't polite safety rules enough to stop leaks and hijacks?

Polite rules fail when one assistant reads untrusted text and holds live tools in the same room. Tricky text can redirect it into leaking secrets or deleting files. Safe autonomy puts a hard wall between planning with tools and reading untrusted context. It also adds step-by-step privacy checks and gates timing so the helper speaks up only when value beats interruption cost. This answer changes only for read-only tasks with no private context; any real action still needs clear permission boundaries.

## Deep Why Chain: From Symptom to Root Limit
1. **What changed:** Modern agent safety pairs architectural data-control isolation (CaMeL dual-model and Plan-Then-Execute) with step-specific contextual privacy guidance (CDI), sandboxed terminal interfaces, and decision-theoretic interruption gates (GUMBO/Coco) on local compute.
2. **Why it helps:** Physically separating the privileged tool planner from the quarantined untrusted-data reader prevents injected text from altering control flow, step-level contextual guidance catches audience-dependent leaks that static prompts miss, and expected-utility gating suppresses unhelpful interruptions.
3. **Why that matters:** It enforces the boundary constraint directly in system architecture rather than hoping the model resists attacks: PrivacyLens showed GPT-4 still leaked secrets in 25.68% of actions despite privacy prompts, adaptive attacks broke 12 prompt/guardrail defenses, whereas CaMeL blocked nearly all AgentDojo attacks and CDI reached 94.2% privacy preservation with 80.6% helpfulness.
4. **Simple picture:** A bank vault manager decides which transfers are allowed without ever reading unverified sticky notes from strangers, while a separate clerk summarizes incoming mail behind glass and hands over only typed facts—never the vault keys.
5. **What would disprove it:** If a single-model agent with direct tool access and only a static system prompt resists adaptive indirect prompt injections (AgentDojo, pop-up injections) and maintains >90% contextual privacy on PrivacyLens without architectural isolation or step-level guidance, this boundary-constraint explanation is disproved.

## Where a Simple Mental Model Stops Working
- **Familiar example:** An executive assistant who drafts replies from your inbox and calendar but uses a locked approval queue before emailing outsiders, redacts third-party messages, and knocks on your office door only when an alert is urgent.
- **Where it breaks:** A human assistant shares common-sense social norms and knows an email from a stranger is data rather than a boss's order, whereas an AI text model processes system instructions and untrusted retrieved text in the same token stream unless separated by architecture.

## Active-Recall Transfer Check
- **Scenario:** A company rolls out an always-on desktop assistant that reads Slack, email, and terminal windows to proactively draft pull requests and client updates, relying on a single AI text model with full tool access and a system prompt saying 'Never leak private data or run destructive commands.'
- **Question:** *Name two concrete ways this single-model design will fail in practice, and specify the architectural boundaries needed to prevent them.*
- **Strong answer:** Identifies both (1) indirect prompt injection via untrusted email/Slack text hijacking privileged terminal/send tools and (2) contextual privacy/bystander leakage or overeager destructive commands (like deleting .env files) despite the prompt; prescribes dual-model/Plan-Then-Execute isolation (CaMeL), step-level contextual privacy checks with confirm-before-share, sandboxed tool permissions, and an expected-utility interrupt gate on local compute.
- **Common misconception:** Assumes a frontier model that passes privacy-knowledge quizzes and has a strict system prompt will reliably separate untrusted Slack text from user commands.
