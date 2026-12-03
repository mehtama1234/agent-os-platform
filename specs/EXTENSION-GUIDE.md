# Extension Guide: Adding Product 5+, Verifier Cages, Proxy Connectors & RL Algorithms

Codex and engineers can extend `agent-os-platform` cleanly **without modifying core Plane 1–3 code** by implementing these 4 plugin contracts:

## 1. Adding a New Vertical Product (`packages/products/<product_slug>/`)
Create just **2 files** and register the product in `packages/products/registry.py`:
1. `adapter.py` — Implements `ProductAdapter`:
   - `build_action_space(run_ctx) -> list[ToolSpec]` (typed schemas + risk tiers)
   - `clarification_questions(task) -> list[Question]` (upfront ambiguity check)
   - `build_proof_bundle(run, verifier_report) -> ProofBundle` (matching `specs/contracts/proof-bundle.schema.json`)
2. `verifier_cage.py` — Implements `VerifierCage`:
   - `verify(run, artifacts) -> VerifierReport` (immutable checks the agent cannot edit)

## 2. Adding a New Credential Proxy Connector (`packages/plane1_execution/connectors/`)
Implement `ProxyConnector` with:
- `validate_deterministic_caps(action, params, policy) -> Literal["allow","pause_approval","block"]`
- `execute_with_secret(action, params, kms_secret) -> dict` (secret never leaves the proxy process)

## 3. Adding a New `SKILL.md` Capability
Drop a folder under `skills/<slug>/SKILL.md` with YAML frontmatter (`name`, `description`, `positive_triggers`, `near_miss_triggers`). The base prompt includes the skill name and description. Keep the registered positive and near-miss examples fixed across a proposal. Promotion requires both kinds of examples to pass, strictly better held-out macro-MCC, adequate support in each family, and no family MCC regression. `POST /v1/skills/ablate` reports these checks for the selected skill.

To publish an improvement, run the catalog command from the repository root with the API deployment's database and policy settings. It requires operator access to the database. The shipped example uses three synthetic cases and runs locally with the default mock policy.

```sh
python -m packages.plane3_flywheel.skill_release --tenant demo --slug scoped-review --suite skills/scoped-review/evaluation.example.json --instruction "Clarify how to verify the input and execution status."
```

Supply `--candidate path/to/SKILL.md` for an authored proposal, or `--instruction` for a policy-generated body edit. The evaluator samples both versions on a tenant's labeled tasks. The proposer only receives the active skill and edit request. Keep evaluation tasks independent of proposal development. The command prints the paired scores, promotion outcome and proof ID. An exact retry resumes after a transport interruption. The mock returns an empty judgment for both versions and the example yields zero MCC gain. Assessing a deployed policy requires independently labeled tenant cases and its configured TITO gateway.

Open **Skills for this run** in a product workspace and select the skill before launch. The trace shows the content hash used for that run. An API client can read the catalog summaries from `GET /v1/session`, then send `skill_slugs` and the displayed hashes in `expected_skill_revisions` to `POST /v1/runs`. [Publication and isolation decisions](ADRs/ADR-005-tenant-skill-publication.md)

## 4. Adding a New Post-Training Algorithm (`packages/plane3_flywheel/algorithms/`)
To make a product eligible for fresh sampling, implement `rollout_choices(artifacts)` on its adapter. Return two pairs of a prompt-visible option and the corresponding candidate artifact. Keep verifier labels outside the prompt and use an immutable cage that can grade both options without external mutations. The current sampler accepts one token per sibling. [Fresh product rollouts](ADRs/ADR-006-fresh-product-rollouts.md)

Implement `AdvantageEstimator.compute(group_rewards, metadata) -> list[float]` (e.g., GRPO, RLOO, DAPO) consuming TITO `TokenSequence` batches from `sequence_stitcher.py`.
