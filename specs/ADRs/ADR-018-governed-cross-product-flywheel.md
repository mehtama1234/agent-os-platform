# ADR-018: Governed Cross-Product Flywheel

- **Status:** Proposed
- **Date:** 2026-12-03
- **Related:** ADR-005, ADR-006, ADR-009, ADR-010, ADR-011, ADR-015

## Context

The current closed loop connects CiteDesk provenance, VaultOps simulated writes, TITO, and contextual evaluation. ForgeProof and separate fast/slow learning paths are not joined by a governed trajectory contract. More traces are not necessarily better: rewards differ, outcomes may be unverified, data may lack training permission, and sibling attempts can leak across evaluation splits.

## Decision

Define a versioned tenant-owned trajectory manifest binding source snapshot/digest, product/task, authority grant, policy/evidence references, model/tokenizer, TITO capability, sandbox/verifier versions, proposed action, provider receipt, independently checked disposition, costs, and consent/retention state.

Join records using stable tenant-scoped lineage IDs, not free-text similarity. ForgeProof contributes locked-test proof and bounded diff; VaultOps contributes authority, intent, provider result, and reconciliation; CiteDesk contributes temporal source revision and verified spans. Missing or contradictory links leave a trajectory evaluation-only or quarantined.

Fast-loop proposals and slow-loop training are separate consumers. Both require tenant authorization, purpose-specific consent, adequate support, frozen grouped train/holdout splits, and comparison with the current harness/model plus a deterministic control. Product rewards remain product-specific. Shared measures include cost per independently verified resolution, review time, reversals, and unauthorized actions.

Promotion is operator-controlled and versioned. Each patch/checkpoint records source manifests and can be withdrawn. Consent withdrawal, source deletion, or verifier correction propagates to derived artifacts and release eligibility. Revocation cannot claim deletion of copies already exported; destinations must be tracked and receive their own deletion action.

The first release is an evidence and accounting orchestrator that produces auditable proposals and eligibility reports. Automated training or promotion waits for demonstrated consent controls and held-out gates.

## Consequences

- Optimize verified outcomes rather than trace volume.
- Cross-product joins require stable lineage and conflict handling.
- Cost includes inference, sandbox, storage, connector upkeep, and human review.
- A non-training orchestrator can still provide operational value.
- Tenant isolation and consent precede pooling or export.

## Acceptance gates

1. Synthetic trajectory links all four products and preserves tenant ownership/evidence versions.
2. Missing, stale, revoked, unconsented, or conflicting evidence is excluded from training.
3. Grouped splits prevent sibling-attempt and source-family leakage.
4. Reports disclose denominators, controls, costs, and held-out results.
5. Revocation invalidates downstream proposals/releases and leaves an audit record.
6. No write or model promotion occurs without independent authorization.
7. Tenant operators can durably stop model/learning work; fresh sampling checks the stop between producer results, stopped checkpoints are not published, stop/resume actions are audited, and resumption requires a configured release operator.
