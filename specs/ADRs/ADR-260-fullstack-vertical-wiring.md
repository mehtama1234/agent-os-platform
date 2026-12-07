# ADR-260: Full-Stack Vertical Wiring for Decision Replay and GEPA Prompt Evolution

- Status: Accepted
- Date: 2026-12-07

## Context

ADRs 249, 253, 256, 258, and 259 delivered core pure-Python governance,
tracing, and flywheel modules alongside an unmounted Plane 4 executive replay
UI preview:
- `packages/core/otel_trace.py` (`AgentSpanRecorder`),
- `packages/plane1_execution/privacy_guard.py` (`ContextualPrivacyGuard`),
- `packages/plane4_surface/decision_replay.py` (`build_decision_replay_bundle`),
- `packages/plane3_flywheel/gepa_evolver.py` (`evolve_and_gate_candidate`).

To exercise these modules over the FastAPI HTTP boundary while preserving
ADR-012 tenant isolation, ADR-238 repository-local honesty boundaries, and
hosted route-matrix compliance (`scripts/audit_hosted_route_matrix.py`), we
need explicit, contract-checked FastAPI router endpoints with `Cache-Control:
no-store` headers and strict request/path validation.

## Decision

1. **Plane 4 Decision Replay Router (`apps/api/decision_replay.py`):**
   - Expose `make_router(tenant_dep=None) -> APIRouter` (and module-level
     `router = make_router(None)`) mounted at prefix
     `/v1/governance/decision-replay` with tag `["decision-replay"]`.
   - Expose `GET /v1/governance/decision-replay/{run_id}` with
     `HOSTED_PURPOSE_RESPONSES` (`200`, `401`, `403`, `422`, `503`, each
     declaring `Cache-Control: no-store`) and runtime
     `response.headers["Cache-Control"] = "no-store"`.
   - Validate `run_id` via `Path(min_length=1, max_length=128, pattern=r"^[A-Za-z0-9_.-]+$")`
     and enforce ADR-012 tenant ownership via `_resolve_tenant`.
   - Record four plane spans (`plane1.privacy_egress`, `plane2.verifier_cage`,
     `plane3.policy_check`, `plane4.human_approval_gate`) with KV-cache hit
     ratio and cost attributes using `AgentSpanRecorder`.
   - Run `ContextualPrivacyGuard().evaluate(...)` on a benign summary payload
     to produce a digest-only `privacy_audit` dict (zero raw secret leakage).
   - Assemble and return `build_decision_replay_bundle(...)` enriched with
     `run_id`, `links`, and `summary_metrics`, preserving
     `replay_chain_sha256`, `trace_export`, `evidence_class:
     "repository_local_only"`, and `external_m5_acceptance: "not_established"`.

2. **Plane 3 GEPA Evolution Endpoint (`apps/api/fast_loop.py`):**
   - Add `EvolveRequest(BaseModel)` with `ConfigDict(extra="forbid")`,
     optional `tenant_id`, and `scenario: Literal["passing_candidate",
     "low_pass_power_k", "rubber_stamp_judge"] = "passing_candidate"`.
   - Add `POST /v1/flywheel/fast-loop/evolve` inside `make_router` with
     `Cache-Control: no-store`, `HOSTED_PURPOSE_RESPONSES`,
     `FAST_LOOP_INVALID_REQUEST_RESPONSES`, and ADR-012 `_resolve_tenant`.
   - Invoke `evolve_and_gate_candidate(...)` on deterministic synthetic
     scenarios demonstrating:
     - `passing_candidate`: Pareto non-dominated, `pass^5 = 1.0`, calibrated
       Macro-MCC (`1.0`), `0` regressions -> `admitted = True`.
     - `low_pass_power_k`: high `pass@5` (`1.0`) but low `pass^5` (`0.2 <
       0.80`) -> `admitted = False`, `blocking_reasons =
       ["pass_power_k_below_threshold"]`.
     - `rubber_stamp_judge`: constant `"pass"` judge -> `admitted = False`,
       `"judge_uncalibrated"` in `blocking_reasons`.
   - Return `{"tenant_id": effective_tenant, "scenario": req.scenario,
     **result}`, preserving `evidence_class: "repository_local_only"`,
     `external_m5_acceptance: "not_established"`, and
     `hosted_release_authorized: False`.

## Non-Goals and Scope Boundaries

- These routes expose deterministic repository-local vertical wiring only
  (`evidence_class = "repository_local_only"`).
- They do **NOT** authorize hosted production release
  (`hosted_release_authorized = False`) or establish external M4/M5 field
  acceptance (`external_m5_acceptance = "not_established"`).
- Mounting `decision_replay.make_router(tenant)` in `apps/api/main.py` and
  regenerating `specs/contracts/openapi.yaml` are handled by the parent
  integration step.

## Consequences

Both Plane 4 cryptographic decision replay and Plane 3 GEPA Pareto prompt
evolution are now callable over tenant-isolated, fail-closed FastAPI routers
with full `Cache-Control: no-store` compliance. Integration tests in
`tests/integration/test_fullstack_vertical_wiring.py` verify ADR-012 401/403
isolation, `Cache-Control: no-store`, cryptographic `replay_chain_sha256`
verification, all three GEPA scenarios, and OpenAPI response-header parity.
