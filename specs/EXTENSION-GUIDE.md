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

## 4. Adding a New Post-Training Algorithm (`packages/plane3_flywheel/algorithms/`)
Implement `AdvantageEstimator.compute(group_rewards, metadata) -> list[float]` (e.g., GRPO, RLOO, DAPO) consuming TITO `TokenSequence` batches from `sequence_stitcher.py`.
