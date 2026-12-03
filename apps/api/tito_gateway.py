"""FastAPI router for the TITO Inference Gateway and Contextual Policy Learner (ADR-009)."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, Field

from packages.plane2_verification.tito_gateway import TitoContractError, TitoGateway
from packages.plane3_flywheel.contextual_learner import ContextualPolicyLearner

_gateway = TitoGateway(
    provider="vllm",
    base_checkpoint="qwen3.5-4b",
    tokenizer_revision="tok-v1",
)
_run_owners: dict[str, str] = {}


def _default_tenant() -> str:
    return "demo"


def _is_auth_enforced(request: Request) -> bool:
    return bool(getattr(request.app.state, "auth_enforced", False))


def _require_tenant_match(request: Request, tenant_id: str, owner: str) -> None:
    if _is_auth_enforced(request) and tenant_id != owner:
        raise HTTPException(status_code=403, detail="Cross-tenant access denied")


def get_gateway() -> TitoGateway:
    """Return the process-scoped TITO gateway instance."""
    return _gateway


def reset_gateway(
    *,
    provider: str = "vllm",
    base_checkpoint: str = "qwen3.5-4b",
    tokenizer_revision: str = "tok-v1",
    sampling_checkpoint: str | None = None,
) -> TitoGateway:
    """Reset the module-level gateway (used in unit tests and local demos)."""
    global _gateway
    _gateway = TitoGateway(
        provider=provider,
        base_checkpoint=base_checkpoint,
        tokenizer_revision=tokenizer_revision,
        sampling_checkpoint=sampling_checkpoint,
    )
    _run_owners.clear()
    return _gateway


class RecordTurnRequest(BaseModel):
    tenant_id: str | None = None
    run_id: str = Field(min_length=1)
    turn_index: int = Field(ge=0)
    policy_version: int = Field(default=1, ge=0)
    prompt_token_ids: list[int]
    output_token_ids: list[int]
    sampling_logprobs: list[float]
    action_loss_mask: list[int] | None = None
    sampling_checkpoint: str | None = None


class IngestUpstreamRequest(BaseModel):
    tenant_id: str | None = None
    run_id: str = Field(min_length=1)
    payload: dict[str, Any]
    turn_index: int | None = None
    policy_version: int | None = None


class LabeledCase(BaseModel):
    features: dict[str, Any]
    label: str = Field(min_length=1)


class ContextualEvalRequest(BaseModel):
    tenant_id: str | None = None
    seed: int = 42
    train_cases: list[LabeledCase] = Field(default_factory=list)
    holdout_cases: list[LabeledCase] = Field(default_factory=list)
    use_demo_dataset: bool = False


_DEMO_TRAIN_CASES = [
    {"features": {"discrepancy_cents": 4000, "duplicate_ticket": 1}, "label": "needs_review"},
    {"features": {"discrepancy_cents": 2500, "duplicate_ticket": 1}, "label": "needs_review"},
    {"features": {"discrepancy_cents": 0, "duplicate_ticket": 0}, "label": "matched"},
    {"features": {"discrepancy_cents": 0, "duplicate_ticket": 0}, "label": "matched"},
] * 10

_DEMO_HOLDOUT_CASES = [
    {"features": {"discrepancy_cents": 3000, "duplicate_ticket": 1}, "label": "needs_review"},
    {"features": {"discrepancy_cents": 0, "duplicate_ticket": 0}, "label": "matched"},
    {"features": {"discrepancy_cents": 1500, "duplicate_ticket": 1}, "label": "needs_review"},
    {"features": {"discrepancy_cents": 0, "duplicate_ticket": 0}, "label": "matched"},
]


def make_router(tenant_dep: Callable[..., Any] | None = None) -> APIRouter:
    """Create the TITO Gateway router wired with an optional tenant auth dependency."""
    api = APIRouter(prefix="/v1/tito", tags=["tito-gateway"])
    dep = tenant_dep or _default_tenant

    @api.post("/turns")
    def record_tito_turn(
        body: RecordTurnRequest,
        request: Request,
        owner: str = Depends(dep),
    ) -> dict[str, Any]:
        """Capture an exact TITO completion turn and return its KV-cache telemetry."""
        if body.tenant_id is not None:
            _require_tenant_match(request, body.tenant_id, owner)
        enforced = _is_auth_enforced(request)
        if enforced and body.run_id in _run_owners and _run_owners[body.run_id] != owner:
            raise HTTPException(status_code=403, detail="Cross-tenant access denied")
        try:
            result = get_gateway().record_completion(
                run_id=body.run_id,
                turn_index=body.turn_index,
                policy_version=body.policy_version,
                prompt_token_ids=body.prompt_token_ids,
                output_token_ids=body.output_token_ids,
                sampling_logprobs=body.sampling_logprobs,
                action_loss_mask=body.action_loss_mask,
                sampling_checkpoint=body.sampling_checkpoint,
            )
        except TitoContractError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc
        if enforced:
            _run_owners[body.run_id] = owner
            result["tenant_id"] = owner
        return result

    @api.post("/ingest")
    def ingest_upstream_response(
        body: IngestUpstreamRequest,
        request: Request,
        owner: str = Depends(dep),
    ) -> dict[str, Any]:
        """Ingest an OpenAI/vLLM/SGLang upstream response; rejects text-only payloads."""
        if body.tenant_id is not None:
            _require_tenant_match(request, body.tenant_id, owner)
        enforced = _is_auth_enforced(request)
        if enforced and body.run_id in _run_owners and _run_owners[body.run_id] != owner:
            raise HTTPException(status_code=403, detail="Cross-tenant access denied")
        try:
            result = get_gateway().ingest_upstream_response(
                run_id=body.run_id,
                payload=body.payload,
                turn_index=body.turn_index,
                policy_version=body.policy_version,
            )
        except TitoContractError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc
        if enforced:
            _run_owners[body.run_id] = owner
            result["tenant_id"] = owner
        return result

    @api.get("/runs")
    def list_tito_runs(
        request: Request,
        owner: str = Depends(dep),
    ) -> dict[str, Any]:
        """List all runs tracked by the TITO gateway with KV-cache hit telemetry."""
        gw = get_gateway()
        runs = gw.list_runs()
        if _is_auth_enforced(request):
            runs = [r for r in runs if _run_owners.get(r["run_id"]) == owner]
        return {
            "gateway": {
                "provider": gw.provider,
                "base_checkpoint": gw.base_checkpoint,
                "tokenizer_revision": gw.tokenizer_revision,
                "sampling_checkpoint": gw.sampling_checkpoint,
            },
            "runs": runs,
        }

    @api.get("/runs/{run_id}")
    def get_tito_run(
        run_id: str,
        request: Request,
        owner: str = Depends(dep),
    ) -> dict[str, Any]:
        """Inspect token-exact KV-cache hit ratio, sequence extensions, and lineage for a run."""
        try:
            telemetry = get_gateway().get_run_telemetry(run_id)
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=f"Unknown TITO run: {run_id}") from exc
        if _is_auth_enforced(request):
            if _run_owners.get(run_id) != owner:
                raise HTTPException(status_code=403, detail="Cross-tenant access denied")
            telemetry["tenant_id"] = owner
        return telemetry

    @api.post("/contextual-learner/evaluate")
    def evaluate_contextual_learner(
        body: ContextualEvalRequest,
        request: Request,
        owner: str = Depends(dep),
    ) -> dict[str, Any]:
        """Fit and evaluate the deterministic contextual policy learner on holdout cases."""
        if body.tenant_id is not None:
            _require_tenant_match(request, body.tenant_id, owner)
        train_cases = (
            _DEMO_TRAIN_CASES
            if body.use_demo_dataset and not body.train_cases
            else [case.model_dump() for case in body.train_cases]
        )
        holdout_cases = (
            _DEMO_HOLDOUT_CASES
            if body.use_demo_dataset and not body.holdout_cases
            else [case.model_dump() for case in body.holdout_cases]
        )
        try:
            learner = ContextualPolicyLearner(seed=body.seed)
            result = learner.fit_and_evaluate(train_cases=train_cases, holdout_cases=holdout_cases)
        except ValueError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc
        if _is_auth_enforced(request):
            result["tenant_id"] = owner
        return result

    return api


router = make_router(None)
