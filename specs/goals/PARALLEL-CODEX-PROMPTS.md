# Parallel Codex Execution Prompts (3 Disjoint Tracks — Zero Merge Conflicts)

Launch **3 parallel Codex runs** (each on its own branch, e.g., `feat/goal1-vaultops-writes`, `feat/goal2-tito-gateway`, `feat/goal3-citedesk-pilot`) against `mehtama1234/agent-os-platform`. Each track owns strictly disjoint files and has its own red-green acceptance test suite.

---

## Track 1 Prompt — VaultOps Live Write-Recovery & Chaos Runtime (`ADR-008`)
```text
You own Parallel Track 1 in `mehtama1234/agent-os-platform` on branch `feat/goal1-vaultops-writes`.
Read `AGENTS.md`, `docs/vision/FOUNDING-STRATEGY.md`, `specs/ADRs/ADR-008-vaultops-live-write-recovery.md`, and `specs/acceptance/test_goal1_vaultops_writes.py`.

Strict file ownership (do NOT modify files owned by Track 2 or Track 3):
- `packages/products/vaultops/intents.py`
- `packages/products/vaultops/reconciler.py`
- `packages/products/vaultops/chaos_provider.py`
- `apps/api/vaultops_writes.py` (register router cleanly in `apps/api/main.py`)
- `apps/web/src/WriteRecovery.tsx` (add tab in `apps/web/src/main.tsx`)
- Unit/integration tests in `tests/integration/test_vaultops_writes.py`

Build the durable Authority Mandate & Intent Ledger, cumulative-cap + duplicate-ticket guard, timeout -> `pending_reconciliation` state machine, signed webhook + authoritative provider readback reconciler, deterministic `ChaosRefundProvider`, REST endpoints, and the `WriteRecovery.tsx` UI tab.
Do NOT stop until BOTH:
1. `pytest specs/acceptance/test_goal1_vaultops_writes.py tests/integration/test_vaultops_writes.py` exits 0
2. `pytest specs/acceptance/test_invariants.py tests/` stays 100% green (zero regressions).
```

---

## Track 2 Prompt — Real TITO Inference Gateway & Contextual Learner (`ADR-009`)
```text
You own Parallel Track 2 in `mehtama1234/agent-os-platform` on branch `feat/goal2-tito-gateway`.
Read `AGENTS.md`, `specs/ADRs/ADR-009-tito-gateway-and-contextual-rl.md`, `packages/plane3_flywheel/lineage.py`, and `specs/acceptance/test_goal2_tito_gateway.py`.

Strict file ownership (do NOT modify files owned by Track 1 or Track 3):
- `packages/plane2_verification/tito_gateway.py`
- `packages/plane3_flywheel/contextual_learner.py`
- `apps/api/tito_gateway.py` (register router cleanly in `apps/api/main.py`)
- `apps/web/src/TitoGateway.tsx` (add tab in `apps/web/src/main.tsx`)
- Unit/integration tests in `tests/unit/test_tito_gateway.py`

Build the strict OpenAI/vLLM/SGLang TITO capture gateway (rejecting text-only upstream payloads, computing token-exact `kv_cache_hit_ratio` and `extends_prev_turn`), the deterministic `ContextualPolicyLearner` (beating constant/uniform baseline on held-out NLL and MCC), REST endpoints, and the `TitoGateway.tsx` telemetry tab.
Do NOT stop until BOTH:
1. `pytest specs/acceptance/test_goal2_tito_gateway.py tests/unit/test_tito_gateway.py` exits 0
2. `pytest specs/acceptance/test_invariants.py tests/` stays 100% green (zero regressions).
```

---

## Track 3 Prompt — CiteDesk Policy-Provenance Pilot & VaultOps Bridge (`ADR-010`)
```text
You own Parallel Track 3 in `mehtama1234/agent-os-platform` on branch `feat/goal3-citedesk-pilot`.
Read `AGENTS.md`, `docs/vision/FOUNDING-STRATEGY.md`, `specs/ADRs/ADR-010-citedesk-policy-provenance-pilot.md`, `specs/fixtures/citedesk_two_hop_corpus.json`, and `specs/acceptance/test_goal3_citedesk_pilot.py`.

Strict file ownership (do NOT modify files owned by Track 1 or Track 2):
- `packages/products/citedesk/corpus.py`
- `packages/products/citedesk/provenance.py`
- `apps/api/citedesk_pilot.py` (register router cleanly in `apps/api/main.py`)
- `apps/web/src/CiteDeskPilot.tsx` (add tab in `apps/web/src/main.tsx`)
- Unit/integration tests in `tests/integration/test_citedesk_pilot.py`

Build the versioned SHA-256 corpus store, multi-hop cross-reference provenance engine, temporal governing-policy resolver (mid-case policy revision support), zero-ungrounded-claim verifier (`verify_claim_grounding`), VaultOps citation bridge endpoint, and split-pane `CiteDeskPilot.tsx` UI.
Do NOT stop until BOTH:
1. `pytest specs/acceptance/test_goal3_citedesk_pilot.py tests/integration/test_citedesk_pilot.py` exits 0
2. `pytest specs/acceptance/test_invariants.py tests/` stays 100% green (zero regressions).
```
