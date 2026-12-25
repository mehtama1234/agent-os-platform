# From a supervised run to a tenant checkpoint

## Four planes under load

| Plane | Failure the current design leaves open | Decision and measurement |
|---|---|---|
| Execution | A stable header can cache poisoned content. Context length also hides missing task constraints. | Build the header from operator-owned rules and a versioned catalog. Pin the task separately. Keep retrieved text in observations. Measure cached input tokens per eligible input token and count pinned-rule losses. |
| Verification | A passing final answer can conceal a broken intermediate step. A constant judge can appear accurate on sparse families. | Grade each tool boundary, exclude ground-truth terminal rows from downstream families, publish denominators, then require a locked outcome check. Measure false approvals separately. |
| Flywheel | Replay couples tenant data, model versions and verifier mistakes. A slow worker can update a newer policy with stale behavior. | Partition episodes and adapters by tenant, tokenizer and base checkpoint. Freeze the behavior version at sampling time. Admit versions with lag in [0,4] and log dropped work. |
| Supervision | More generated patches can increase reviewer backlog. Approval after execution has no preventive value. | Ask for scope before work, show a bounded diff and exact evidence, and pause before side effects. Measure review seconds per verified resolution and reversal rate. |

The CMU paper matrix and assignment 3 identify loss masking and sequence extension as infrastructure that survives changes to the prompting strategy. CS146S's Faros and authority-map briefs shift the success metric from generation throughput to reviewer throughput. CS329A's process-supervision and test-time-compute briefs explain why more candidate answers amplify weak verification.

## Evidence that can cross product boundaries

ForgeProof contributes fail-to-pass pairs, patch size and test identity. Passing a small locked suite earns a local behavioral label. VaultOps contributes intended action, normalized parameters, policy decision and simulated before/after state. A correct refusal is positive evidence even when no mutation occurs. CiteDesk contributes a retrieval path, exact source bytes, claim span and arithmetic check. Content identity alone supplies no entailment label. ScottyStudio consumes these records with product-specific rewards. Pooling raw rewards across unrelated tasks would teach the policy to favor the easiest product.

Join each run, turn, source, cage version, model, tokenizer and checkpoint in a tenant-owned lineage manifest. Group sibling attempts by task before assigning train and held-out splits. Keep failures for evaluation, and exclude unverified or unconsented records from training. Promote a harness change only on a strictly better held-out balanced grader correlation score with no family regression and adequate positive and negative support. Re-evaluate on a frozen, untouched set before publishing a tenant checkpoint. Revocation tombstones derived training sets and disables serving affected checkpoints until rebuilt. Cross-tenant transfer is limited to reviewed generic cage code and synthetic fixtures. Never share raw prompts, embeddings, prefix caches or tenant adapters across customers.

For group-ranked reward training, enqueue complete groups from one task and one behavior policy. Stitch only exact prefix extensions. Mask observations, align sampled log probabilities with action tokens, and center rewards within the group. Drop stale and future versions at consumption, skip zero-variance groups, and evaluate the candidate checkpoint before changing the serving pointer. Keep the prior checkpoint and manifest for rollback.

## Containment and recovery

Bind tenant identity to a server-verified credential. Bind the sandbox capability to one run and connector allowlist. Allocate an empty workspace with an expiry, copy in scoped inputs, then stage tool intentions. External documents, tickets, DOM text and tool output are data. A monitor can escalate risk. Only deterministic validators can authorize a structured action. A human edit returns through the same validators. The sandbox receives no provider credentials. Verify artifacts outside its writable filesystem.

Record intent and a stable idempotency key before dispatch. A retry with the same key and argument digest reads the recorded outcome. Changed arguments require a new intent. After a timeout following a live mutation, reconcile with the provider by key before resending. If reconciliation is unavailable, pause for review. Dry-run snapshots include resource version and old value. Revalidate that version before commit and invalidate the preview after conflicting writes. Branch search only on disposable snapshots. Revoke capabilities and terminate compute on success, rejection, cancellation, exception or lease expiry. Preserve the audit record and replay events from the last acknowledged sequence.

## Cost per verified resolution

Use tenant-local accounting. Divide inference, verifier, sandbox, storage and human review spend (including failed attempts) by the count of verified resolutions. Record p95 latency alongside dollars. These examples use illustrative prices, not vendor quotes.

For N input tokens, cache hit fraction h and rates U and C per million uncached and cached tokens, input cost is N × ((1−h)U + hC) / 1M. At 100k tokens, U=$2, C=$0.50 and h=0.8, cost falls from $0.20 to $0.08. A byte-stable prefix creates eligibility. Only provider usage measures a paid hit. At the 6k trigger, summarizing 4k tokens into 500 saves 3.5k per later turn. At $2/M and a $0.014 summarization charge the break-even is two uncached turns, or eight fully cached turns at $0.50/M. Keep the latest observation and pinned inputs even when they alone exceed budget. Split or reject oversized work.

For independent per-attempt success p, oracle Pass@k = 1−(1−p)^k. At p=0.3 and k=4 this is 0.760. The selected result can still be wrong. With generation cost g and check cost v, reserve k(g+v) for independent candidates, plus one distillation and refinement for PDR, or k−1 pairwise judgments for a single-elimination RTV bracket. At g=$0.04, v=$0.01 and $0.02 per judgment, four-way search costs $0.20 before refinement, or $0.26 with RTV. Stop expanding when held-out incremental verified successes per dollar fall below the single-sample baseline. Track correlated failures and judge precision.

Small adapter weight payback in verified tasks = (training + validation + adapter maintenance) / (baseline cost per verified task − specialized cost per verified task). At $900 fixed and $0.12 versus $0.07 per resolution, break-even is 18,000 verified resolutions before the next model upgrade. Reject specialization if savings are nonpositive, tenant volume is insufficient or any critical family regresses.

See the [CMU evidence matrix](../../knowledge/cmu-11768/papers/MATRIX.md), [CS146S briefs](../../knowledge/stanford-cs146s/INDEX.md), [CS329A briefs](../../knowledge/stanford-cs329a/INDEX.md) and [extension decisions](../../specs/ADRs/ADR-002-product-extensions.md).
