# AI Security Scanning & The 82–86% False-Positive Trap

> **Review status:** `draft_awaiting_meaning_review` | **Claims allowed:** `false`

## Provenance

- **Packet ID:** `course_concept:ai-security-scanning-false-positive-trap`
- **Kind:** `course_concept`
- **Source:** `raw-material/readings/curated-studies-and-readings.md`
- **SHA-256:** `5c6e9385540fdedd5e802b1af8266af8239d5a5e079f42e29fb56a004993d7fc`
- **Inspection scope:** `selected_sections_read`

## Deep Why Chain: From Symptom to Root Limit

1. **What changed:** CS146S Security week (with guest Isaac Evans, CEO of Semgrep) pairs deterministic static analysis (SAST/SCA) with AI text model security review. It highlights Semgrep's 11-repo study: Claude Code found 46 real vulnerabilities, but produced an 82–86% false-positive rate and non-deterministic outputs on identical code.
2. **Why it helps:** Knowing that AI text model scanners combine high semantic recall with an ~85% false-positive noise floor stops teams from wiring raw AI alerts as blocking CI gates. Instead, teams pair low-noise, repeatable SAST rules with targeted AI triage and evidence-backed exploit checks.
3. **Why that matters (**Bad Grader Score** limit):** It exposes a severe **Bad Grader Score** problem. When 5 out of 6 security alerts are false alarms and reruns give different answers, engineers suffer alert fatigue and start ignoring real vulnerabilities too.
4. **Simple picture:** A CI bot posts six security warnings on a clean pull request, and five are false. After two weeks of chasing phantoms, engineers stop reading the bot's comments and miss the one real auth flaw.
5. **Disproof test:** If an AI text model security scanner ran deterministically on identical commits with a false-positive rate below 5% across large open-source repositories, it could replace deterministic SAST as a standalone blocking gate.

## MML Layer 1 — Everyday Words First

- **Everyday words:** `alarms`, `real`, `noise`, `trust`, `check`
- **Question & purpose:** If an AI security scanner catches real bugs that older tools miss, why does making it block every pull request backfire?
- **Plain answer:** An AI scanner can spot subtle real flaws, yet in real tests more than four out of five alarms were false and reruns changed their answers. That noise destroys trust and slows every merge. Pairing steady rule checks with focused proof keeps real risks visible.
- **Answer-changing condition:** If an AI alert is automatically checked by a repeatable proof-of-concept test or deterministic rule before paging a human, the false-alarm noise drops sharply.

## MML Layer 2 — Real-World Example, Boundary & Transfer

- **Real-world example:** A security team enables an AI text model scanner as a mandatory merge check across 11 repositories. Developers hit dozens of false alarms per week, lose trust in the tool, and start bypassing security checks.
- **Where a Simple Mental Model Breaks Down:** A noisy traditional rule scanner at least fails consistently on the same line of code. An AI text model scanner is non-deterministic—running it twice on the exact same file can flag different lines.
- **Unfamiliar transfer puzzle:** A security team replaces its deterministic linter with an AI text model PR-blocker. In week one it catches two genuine auth bugs, but raises 38 false alarms across 45 PRs and gives different verdicts when developers re-run CI. Developers begin adding `# skip-scan` tags. How should the pipeline be redesigned?
- **Same mechanism:** Both cases hit the **Bad Grader Score** limit. An ~85% false-positive non-deterministic proxy triggers alert fatigue and bypass behavior. Fixing it requires deterministic SAST for blocking gates and evidence-gated AI review for deep semantic triage.

### Transfer Rubric

- **Strong:** Separates deterministic SAST/SCA (blocking CI gate) from non-deterministic AI text model review (advisory or filtered through reproducible exploit checks). Explicitly cites alert fatigue and non-determinism from the ~85% false-positive regime.
- **Partial:** Suggests making the AI text model scanner non-blocking to reduce friction, but omits deterministic baseline rules or evidence-based filtering.
- **Misconception:** Assumes tuning the prompt to 'only report high-confidence bugs' will make AI text model scanning deterministic and low-noise enough to replace SAST.

## MML Layer 3 — Precise Terms & Evidence

| Formal term | Everyday anchor |
|---|---|
| **SAST / SCA (Static Application Security Testing / Software Composition Analysis)** | Deterministic code-pattern and dependency scanners that produce repeatable, low-noise security checks. |
| **Alert-Fatigue Noise Floor** | The false-positive threshold (such as 82–86% in Semgrep's 11-repo study) above which human reviewers stop trusting or investigating security warnings. |

### Evidence Boundaries

- **Boundaries:** Numbers (11 repos, 46 real vulnerabilities, 82–86% FP rate) are cited from CS146S Security week summaries of Semgrep's study; exact false-positive curves are modeled in experiments/run_all.py.
- **Verification script:** `experiments/run_all.py`
- **Source spans:**
  - curated-studies-and-readings.md section 1: Semgrep study across 11 large OSS repos—Claude Code surfaced 46 real vulnerabilities with an 82–86% false-positive rate and non-deterministic results on identical code.
  - cs146s-syllabus-2025-2026.json fall_2026.weeks[6]: Week 7 Security in AI Codebases (SAST/SCA, prompt injection, agent-assisted remediation) with Isaac Evans (Semgrep).
