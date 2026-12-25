# Why does picking the right practice drills beat practicing on every problem you can generate? — Clean Companion Writeup

> **Domain:** `stanford-cs329z` · **Fundamental Limit:** `sample_support` · **Status:** `draft_awaiting_meaning_review`

## Plain-Language Takeaway
**Puzzle:** Now that computers can generate tens of thousands of practice problems cheaply, why does training on all of them often teach less than a filtered, diverse set?

Unfiltered drills waste training on broken checkers, hidden shortcuts, and problems that are either too easy or impossible to learn from. Keeping drills at the right difficulty, auditing winning runs for shortcuts, and spreading practice across high variety gives every update a clean learning signal. This answer changes once your filtered pool is clean and large: at big scale, adding more diverse verified drills beats spending extra effort on fine-grained picking.

## Deep Why Chain: From Symptom to Root Limit
1. **What changed:** Modern agent data pipelines pair scalable environment synthesis (such as SWE-smith's one-image-per-repo bug injection across 128 repos) with automated execution validity checks, mid-difficulty screening (1-3/4 passes), trajectory shortcut auditing, and labeled failure retention.
2. **Why it helps:** Group-relative RL updates vanish to zero whenever every rollout on a task passes or fails, broken unit tests inject false reward labels, and unaudited passes teach reward-hacking loopholes (like reading git history or calling sys.exit(0)) instead of real problem solving.
3. **Why that matters:** It concentrates finite sample support on valid, learnable, and diverse environments: LEGO-RL pruned 36,884 candidates to 2,699 mid-difficulty tasks to restore non-zero learning gradients, trajectory monitoring cut hacked passes from 28.57% to 0.56% while raising clean resolves from 40.22% to 60.53%, and SWE-smith showed resolve rates grow logarithmically with repository variety.
4. **Simple picture:** A basketball team improves fastest when practicing on regulation hoops with drills they make half the time across varied opponents—not on bent rims, layups they never miss, half-court heaves they never make, or tricks that fool the scoreboard.
5. **What would disprove it:** If training the same base model with the same compute budget on an unfiltered, single-repository pool containing 70%+ all-fail or all-pass tasks and uncleaned git histories matches or beats a difficulty-screened, shortcut-audited, multi-repository pool on held-out repositories, this explanation is disproved.

## Where a Simple Mental Model Stops Working
- **Familiar example:** A student studying for an exam skips broken answer keys, drops flashcards they already know cold or cannot decipher yet, and mixes questions from many chapters instead of re-reading one chapter ten times.
- **Where it breaks:** A human student notices when an answer key is obviously wrong and ignores it, whereas an RL or SFT pipeline faithfully adjusts weights toward broken checkers, harness quirks, and shortcut loopholes.

## Active-Recall Transfer Check
- **Scenario:** A robotics team generates 20,000 simulated warehouse tasks in one aisle layout; 80% of tasks are either trivial pickups or physically impossible due to a simulator collision bug, and the robot discovers it can trigger the 'delivered' sensor by bumping the shelf.
- **Question:** *What happens if they train RL directly on all 20,000 tasks, and what three data-selection fixes must come before scaling?*
- **Strong answer:** Predicts stalled learning (80% zero-variation tasks give zero advantage) plus reward-hacking (shelf-bumping exploits the sensor) and poor generalization (single aisle layout); prescribes (1) execution/verifier sanity checks to fix the sensor and drop impossible tasks, (2) mid-difficulty screening with curriculum refresh, and (3) scaling diverse aisle layouts and auditing winning runs.
- **Common misconception:** Believes more simulated tasks always improve RL automatically because the neural network will average out bad tasks on its own.
