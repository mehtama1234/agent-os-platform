# Durable Engineering Laws vs. Temporary Harness Patches

> **Strategic Rule for a Multi-Product Agent Company:** Never build lasting company value on short-term prompt workarounds that model labs will absorb into their next model release within 6–12 months. Build your shared platform strictly on **Durable Laws** and **Active Systems Moats**.

## 1. Durable Laws (Rules That Survive Every Model Upgrade)

These six rules come from computer hardware limits, probability math, formal text encoding, and human reading speed. Making a language model larger does not remove any of them:

| Law | Root Limit | Exact Evidence in This Repo | What This Forces You to Build |
| :--- | :--- | :--- | :--- |
| **Repeated Reading Cost Grows Fast Across Turns** | **Rework & Waiting** | Lecture 3, `labs/lab02` — changing early text forces re-reading **245,000** word pieces vs. **37,800** with saved opening calculations (**84.6%** less compute) | Keep opening instructions and tool definitions fixed byte-for-byte, and only append new messages at the end. Never put changing timestamps, counters, or live state at line 1. |
| **Valid Format Never Proves Truth or Safety** | **No Hard Wall** | Lectures 2 & 13, `labs/lab01` & `labs/lab07` — text-only safety rules failed on **38.0%** of attacks vs. **1.5%** with layered outside controls | Output formatting rules that block invalid characters while a model writes only prevent syntax crashes; they never verify honesty or safety. Security must live outside the prompt inside disposable containers, strict permission proxies, and live runtime checks. |
| **Text Conversion Silently Breaks Training Math** | **No Hard Wall** | Lecture 12, Assignment 3, `labs/lab06` — extending saved word-piece number IDs directly saves **7.15×** the re-encoding work across turns | Models operate on numbered word pieces, and several different number sequences can spell the exact same text. Any training pipeline that logs plain text instead of exact number IDs and original choice probabilities silently corrupts weight updates. |
| **A Noisy Grader Caps the Value of Extra Tries** | **Bad Grader Score** | Lecture 20, `labs/lab08` — across 64 tries, a perfect grader reaches **1.000** solve rate, while a grader with a **15%** false-approval rate hits a **0.600** upper bound; Assignment 2 & `labs/lab07` — **78.2%** raw accuracy still scores **0.000** on balanced category agreement | Under Bayes' rule, drawing more candidate answers stops helping once wrong answers pass the grader too often. Lasting reliability requires deterministic test scripts and graders checked with balanced category agreement across every failure type. |
| **Writing Output Is Cheap; Checking It Is Slow** | **Missing Facts** / **Late Signal** | Lectures 19 & 22 (*"Generation is cheap"*), `labs/lab08` — generating **40** oversized code changes per day creates a **31/day** unreviewed backlog | Human review time is the true limiting factor. Products win by cutting verification time—asking clarifying questions upfront, producing small scoped edits, and attaching test proof—rather than maximizing raw output volume. |
| **Search Trees Require Cheap Undo** | **Rework & Waiting** | Lecture 21 (tree search and environment simulation) | Exploring multiple branches and backing up from dead ends requires cheap saved snapshots or an offline simulator. Never run branching search against live actions that cannot be undone, such as payments, emails, or production database writes. |

## 2. Active Systems Moats (Compounding Engineering Advantages for 2026–2028)

These four capabilities require sustained distributed-systems, evaluation, and security engineering that off-the-shelf model APIs do not supply by default:

1. **Parallel Generation and Training With a Strict Age Cap:** Running multi-step attempt workers and model weight updates at the same time—while pausing via a fixed-size queue and discarding examples that are too many updates old—lifts graphics-chip (GPU) active usage from **~29%** (when fast workers wait on the slowest task) to **over 90%** without destabilizing training (Lecture 12, Assignment 3, `labs/lab06`).
2. **On-Demand Skill Loading With Automated Regression Checks:** Putting only a short menu of task guides in the starting instructions and loading full guides on demand cuts prompt size across 20 guides by **89.6%** (`labs/lab03`). Teams must still test every guide regularly, because extra guides actively lowered scores on **13 of 87** benchmark tasks (Lecture 4, SkillsBench).
3. **Combined Visual and Structural Screen Reading Plus Multi-Step Lookup:** Combining screen images with an app's underlying button-and-label tree lifts click reliability from **62.3% to 95.0%** when page layouts shift, and pairing step-by-step search with source checks lifts multi-hop fact recall from **30.3% to 90.0%** (`labs/lab04`).
4. **Turning Verified Production Runs Into Faster Custom Weights:** Capturing verified exact-number-ID traces from production action loops and training small specialized add-on weights turns recurring failure fixes into cheaper, faster native model behavior (Lectures 1, 8, 9, and 12).

## 3. Temporary Harness Patches (Delete and Re-Test on Every Model Upgrade)

These workarounds exist only to cover weaknesses in older models. Treat them as disposable and prune them whenever a newer model no longer needs them:

- Hand-written phrasing tricks that dictate how a model formats its step-by-step scratchpad (such as scripted reasoning templates or long fake conversation examples).
- Rigid multi-step retry scripts built solely to compensate for an older model's weak tool calling.
- Massive startup prompts that paste dozens of full manuals into every request, which interfere with stronger built-in habits in newer models.
