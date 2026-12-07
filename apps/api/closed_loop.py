"""FastAPI router for Cross-Product Closed-Loop Pipeline (ADR-011)."""
from __future__ import annotations

from collections.abc import Callable
import os
from pathlib import Path
from threading import Lock
from typing import Any, Literal
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response
from pydantic import BaseModel, Field
from sqlalchemy.exc import IntegrityError

from packages.plane3_flywheel.closed_loop import ClosedLoopOrchestrator
from .shadow_contract import PilotError

HOSTED_PURPOSE_RESPONSES = {
    200: {
        "headers": {
            "Cache-Control": {
                "description": "Prevents caching tenant-scoped Closed-Loop records.",
                "schema": {"type": "string", "const": "no-store"},
            }
        }
    },
    401: {
        "model": PilotError,
        "description": "Tenant credential required",
        "headers": {"Cache-Control": {"schema": {"type": "string", "const": "no-store"}}},
    },
    403: {
        "model": PilotError,
        "description": "Exact-purpose authorization or tenant scope is unavailable",
        "headers": {"Cache-Control": {"schema": {"type": "string", "const": "no-store"}}},
    },
    422: {
        "description": "Validation Error",
        "headers": {"Cache-Control": {"schema": {"type": "string", "const": "no-store"}}},
        "content": {
            "application/json": {
                "schema": {"$ref": "#/components/schemas/HTTPValidationError"}
            }
        },
    },
    503: {
        "model": PilotError,
        "description": "Hosted closed-loop records are disabled until purpose-specific consent is enforced",
        "headers": {"Cache-Control": {"schema": {"type": "string", "const": "no-store"}}},
    }
}

_orchestrator: ClosedLoopOrchestrator | None = None
_database_url: str | None = None
_orchestrator_lock = Lock()
NO_STORE_HEADER = {"Cache-Control": {"schema": {"type": "string", "const": "no-store"}}}


def _default_tenant() -> str:
    return "demo"


def _is_auth_enforced(request: Request) -> bool:
    return bool(getattr(request.app.state, "auth_enforced", False))


def _synthetic_fixture_enabled(request: Request) -> bool:
    runtime = getattr(request.app.state, "runtime", None)
    return (
        getattr(runtime, "environment", "development") in {"development", "test"}
        and os.getenv("AGENT_POLICY") == "mock"
        and os.getenv("AGENT_SANDBOX") == "fixture"
    )


def _hosted_gate_active(request: Request) -> bool:
    runtime = getattr(request.app.state, "runtime", None)
    return (
        getattr(runtime, "environment", "development") in {"staging", "production"}
        or (_is_auth_enforced(request) and not _synthetic_fixture_enabled(request))
    )


def _require_tenant_match(request: Request, tenant_id: str, owner: str) -> None:
    if _is_auth_enforced(request) and tenant_id != owner:
        raise HTTPException(status_code=403, detail="Cross-tenant access denied")


def get_orchestrator() -> ClosedLoopOrchestrator:
    global _orchestrator
    with _orchestrator_lock:
        if _orchestrator is None:
            db_path = Path(os.getenv("CLOSED_LOOP_DB", "agent-os-closed-loop.sqlite3"))
            _orchestrator = ClosedLoopOrchestrator(db_path=db_path, db_url=_database_url)
        return _orchestrator


def configure_database(db_url: str | None) -> None:
    global _database_url, _orchestrator
    with _orchestrator_lock:
        _database_url = db_url
        _orchestrator = None


def set_orchestrator(orch: ClosedLoopOrchestrator) -> None:
    global _orchestrator
    with _orchestrator_lock:
        _orchestrator = orch


class ClosedLoopRequest(BaseModel):
    tenant_id: str = Field(min_length=1)
    source_family_id: str | None = Field(default=None, min_length=1, max_length=256)
    source_bindings: list[dict[str, str]] | None = None
    merchant_id: str = Field(default="m_1")
    charge_id: str = Field(min_length=1)
    claim_id: str = Field(min_length=1)
    ticket_id: str = Field(min_length=1)
    amount_cents: int = Field(gt=0)
    as_of: str = Field(min_length=10)
    approver: str = Field(default="Alex")
    fault_mode: str = Field(default="none")
    simulate_duplicate_ticket: bool = False


class ClosedLoopOutcomeAttestationInput(BaseModel):
    outcome: Literal[
        "provider_succeeded", "provider_absent", "provider_failed", "indeterminate"
    ]
    evidence_sha256: str = Field(pattern=r"^[0-9a-f]{64}$")
    reason_code: str = Field(pattern=r"^[a-z0-9_]{1,64}$")


class ClosedLoopOutcomeReviewInput(BaseModel):
    accepted: bool
    reason_code: str = Field(pattern=r"^[a-z0-9_]{1,64}$")


def make_router(
    tenant_dep: Callable[..., Any] | None = None,
    purpose_consents=None,
    operator_dep: Callable[..., Any] | None = None,
) -> APIRouter:
    """Create the Closed-Loop Pipeline router wired with an optional tenant auth dependency."""
    api = APIRouter(
        prefix="/v1/platform/closed-loop",
        tags=["closed-loop"],
        responses=HOSTED_PURPOSE_RESPONSES,
    )
    dep = tenant_dep or _default_tenant
    operator_auth = operator_dep

    def exact_grant_bindings(
        request: Request, owner: str, req: ClosedLoopRequest
    ):
        if req.source_family_id is None:
            if _synthetic_fixture_enabled(request):
                return []
            raise HTTPException(
                403,
                "A registered source family and exact-purpose grants are required",
            )
        if purpose_consents is None:
            raise HTTPException(403, "Exact evaluation and retention grants are required")
        try:
            sources = ClosedLoopOrchestrator._normalize_source_bindings(req.source_bindings)
        except ValueError as exc:
            raise HTTPException(422, str(exc)) from exc
        result = []
        for purpose in ("evaluation", "retention"):
            for source in sources:
                ids = sorted(
                    row["grant_id"]
                    for row in purpose_consents.list(owner, purpose, source["source_ref"])
                    if row["source_sha256"] == source["source_sha256"]
                    and row["status"] == "active"
                )
                if not ids:
                    raise HTTPException(
                        403,
                        "Active exact evaluation and retention grants are required for each source",
                    )
                result.append(
                    {
                        "purpose": purpose,
                        "source_ref": source["source_ref"],
                        "source_sha256": source["source_sha256"],
                        "grant_ids": ids,
                    }
                )
        return result

    @api.post("/run")
    def run_closed_loop(
        req: ClosedLoopRequest,
        request: Request,
        response: Response,
        owner: str = Depends(dep),
    ) -> dict[str, Any]:
        response.headers["Cache-Control"] = "no-store"
        _require_tenant_match(request, req.tenant_id, owner)
        if _hosted_gate_active(request):
            raise HTTPException(
                status_code=503,
                detail="Hosted Closed-Loop remains held pending complete lifecycle evidence",
            )
        bindings = exact_grant_bindings(request, owner, req)
        return get_orchestrator().run_closed_loop_case(
            tenant_id=req.tenant_id,
            merchant_id=req.merchant_id,
            charge_id=req.charge_id,
            claim_id=req.claim_id,
            ticket_id=req.ticket_id,
            amount_cents=req.amount_cents,
            as_of=req.as_of,
            source_family_id=req.source_family_id,
            source_bindings=req.source_bindings,
            grant_bindings=bindings,
            approver=req.approver,
            fault_mode=req.fault_mode,
            simulate_duplicate_ticket=req.simulate_duplicate_ticket,
        )

    @api.get("/cycles")
    def list_cycles(
        request: Request,
        response: Response,
        tenant_id: str = Query(..., min_length=1),
        owner: str = Depends(dep),
    ) -> dict[str, Any]:
        response.headers["Cache-Control"] = "no-store"
        _require_tenant_match(request, tenant_id, owner)
        if _hosted_gate_active(request):
            raise HTTPException(
                status_code=503,
                detail="Hosted Closed-Loop records remain held pending complete lifecycle evidence",
            )
        cycles = get_orchestrator().list_tenant_cycles(tenant_id=tenant_id)
        return {"tenant_id": tenant_id, "count": len(cycles), "cycles": cycles}

    @api.get(
        "/operator/review-required",
        responses={
            200: {
                "description": "Minimized tenant-scoped inventory; provider outcomes remain unverified",
                "headers": {"Cache-Control": {"schema": {"type": "string", "const": "no-store"}}},
            },
            403: {
                "model": PilotError,
                "description": "Named tenant operator required",
                "headers": {"Cache-Control": {"schema": {"type": "string", "const": "no-store"}}},
            },
            503: {
                "model": PilotError,
                "description": "Named operator authentication is unavailable",
                "headers": {"Cache-Control": {"schema": {"type": "string", "const": "no-store"}}},
            },
        },
    )
    def list_review_required(
        response: Response,
        auth=Depends(operator_auth or dep),
    ) -> dict[str, Any]:
        response.headers["Cache-Control"] = "no-store"
        if operator_auth is None:
            raise HTTPException(503, "Named operator authentication is unavailable")
        owner, _actor = auth
        items = get_orchestrator().list_review_required_intents(owner)
        return {
            "tenant_id": owner,
            "count": len(items),
            "provider_outcome": "unverified",
            "intents": items,
        }

    @api.post(
        "/operator/review-required/{cycle_id}/outcomes",
        status_code=201,
        responses={
            201: {"description": "Outcome attestation recorded; provider remains unverified", "headers": NO_STORE_HEADER},
            503: {"model": PilotError, "description": "Named operator authentication is unavailable", "headers": NO_STORE_HEADER},
            403: {"model": PilotError, "description": "Named tenant operator required", "headers": NO_STORE_HEADER},
            409: {"model": PilotError, "description": "Intent or attestation state conflicts", "headers": NO_STORE_HEADER},
            422: {"description": "Invalid outcome evidence metadata", "headers": NO_STORE_HEADER},
        },
    )
    def submit_outcome_attestation(
        cycle_id: str,
        body: ClosedLoopOutcomeAttestationInput,
        response: Response,
        auth=Depends(operator_auth or dep),
    ) -> dict[str, Any]:
        response.headers["Cache-Control"] = "no-store"
        if operator_auth is None:
            raise HTTPException(503, "Named operator authentication is unavailable")
        owner, actor = auth
        try:
            return get_orchestrator().submit_outcome_attestation(
                owner,
                cycle_id=cycle_id,
                event_id=uuid4().hex,
                actor_id=actor,
                outcome=body.outcome,
                evidence_sha256=body.evidence_sha256,
                reason_code=body.reason_code,
            )
        except ValueError as exc:
            raise HTTPException(422, str(exc)) from exc
        except IntegrityError as exc:
            raise HTTPException(409, "Outcome attestation conflicts with existing review state") from exc

    @api.get(
        "/operator/outcome-attestations/{submission_id}",
        responses={
            200: {"description": "Digest-only attestation and review record; external outcome is unverified", "headers": NO_STORE_HEADER},
            503: {"model": PilotError, "description": "Named operator authentication is unavailable", "headers": NO_STORE_HEADER},
            403: {"model": PilotError, "description": "Named tenant operator required", "headers": NO_STORE_HEADER},
            404: {"model": PilotError, "description": "Tenant-scoped submission not found", "headers": NO_STORE_HEADER},
        },
    )
    def get_outcome_attestation(
        submission_id: str,
        response: Response,
        auth=Depends(operator_auth or dep),
    ) -> dict[str, Any]:
        response.headers["Cache-Control"] = "no-store"
        if operator_auth is None:
            raise HTTPException(503, "Named operator authentication is unavailable")
        owner, _actor = auth
        result = get_orchestrator().get_outcome_attestation(owner, submission_id)
        if result is None:
            raise HTTPException(404, "Outcome attestation not found")
        return result

    @api.post(
        "/operator/outcome-attestations/{submission_id}/review",
        responses={
            200: {"description": "Distinct reviewer decision recorded; intent remains held", "headers": NO_STORE_HEADER},
            503: {"model": PilotError, "description": "Named operator authentication is unavailable", "headers": NO_STORE_HEADER},
            403: {"model": PilotError, "description": "Named tenant operator required", "headers": NO_STORE_HEADER},
            409: {"model": PilotError, "description": "Submission has already been reviewed", "headers": NO_STORE_HEADER},
            422: {"description": "Invalid or ineligible outcome review", "headers": NO_STORE_HEADER},
        },
    )
    def review_outcome_attestation(
        submission_id: str,
        body: ClosedLoopOutcomeReviewInput,
        response: Response,
        auth=Depends(operator_auth or dep),
    ) -> dict[str, Any]:
        response.headers["Cache-Control"] = "no-store"
        if operator_auth is None:
            raise HTTPException(503, "Named operator authentication is unavailable")
        owner, actor = auth
        try:
            return get_orchestrator().review_outcome_attestation(
                owner,
                submission_id=submission_id,
                event_id=uuid4().hex,
                actor_id=actor,
                accepted=body.accepted,
                reason_code=body.reason_code,
            )
        except ValueError as exc:
            raise HTTPException(422, str(exc)) from exc
        except IntegrityError as exc:
            raise HTTPException(409, "Outcome submission has already been reviewed") from exc

    return api


router = make_router(None)
