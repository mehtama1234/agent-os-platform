"""FastAPI router for Cross-Product Closed-Loop Pipeline (ADR-011)."""
from __future__ import annotations

from collections.abc import Callable
import os
from pathlib import Path
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from pydantic import BaseModel, Field

from packages.plane3_flywheel.closed_loop import ClosedLoopOrchestrator
from .shadow_contract import PilotError

HOSTED_PURPOSE_RESPONSES = {
    503: {
        "model": PilotError,
        "description": "Hosted closed-loop records are disabled until purpose-specific consent is enforced",
    }
}

_orchestrator: ClosedLoopOrchestrator | None = None
_database_url: str | None = None


def _default_tenant() -> str:
    return "demo"


def _is_auth_enforced(request: Request) -> bool:
    return bool(getattr(request.app.state, "auth_enforced", False))


def _require_tenant_match(request: Request, tenant_id: str, owner: str) -> None:
    if _is_auth_enforced(request) and tenant_id != owner:
        raise HTTPException(status_code=403, detail="Cross-tenant access denied")


def get_orchestrator() -> ClosedLoopOrchestrator:
    global _orchestrator
    if _orchestrator is None:
        db_path = Path(os.getenv("CLOSED_LOOP_DB", "agent-os-closed-loop.sqlite3"))
        _orchestrator = ClosedLoopOrchestrator(db_path=db_path, db_url=_database_url)
    return _orchestrator


def configure_database(db_url: str | None) -> None:
    global _database_url, _orchestrator
    _database_url = db_url
    _orchestrator = None


def set_orchestrator(orch: ClosedLoopOrchestrator) -> None:
    global _orchestrator
    _orchestrator = orch


class ClosedLoopRequest(BaseModel):
    tenant_id: str = Field(min_length=1)
    source_family_id: str | None = Field(default=None, min_length=1, max_length=256)
    merchant_id: str = Field(default="m_1")
    charge_id: str = Field(min_length=1)
    claim_id: str = Field(min_length=1)
    ticket_id: str = Field(min_length=1)
    amount_cents: int = Field(gt=0)
    as_of: str = Field(min_length=10)
    approver: str = Field(default="Alex")
    fault_mode: str = Field(default="none")
    simulate_duplicate_ticket: bool = False


def make_router(tenant_dep: Callable[..., Any] | None = None) -> APIRouter:
    """Create the Closed-Loop Pipeline router wired with an optional tenant auth dependency."""
    api = APIRouter(
        prefix="/v1/platform/closed-loop",
        tags=["closed-loop"],
        responses=HOSTED_PURPOSE_RESPONSES,
    )
    dep = tenant_dep or _default_tenant

    @api.post("/run")
    def run_closed_loop(
        req: ClosedLoopRequest,
        request: Request,
        owner: str = Depends(dep),
    ) -> dict[str, Any]:
        _require_tenant_match(request, req.tenant_id, owner)
        return get_orchestrator().run_closed_loop_case(
            tenant_id=req.tenant_id,
            merchant_id=req.merchant_id,
            charge_id=req.charge_id,
            claim_id=req.claim_id,
            ticket_id=req.ticket_id,
            amount_cents=req.amount_cents,
            as_of=req.as_of,
            source_family_id=req.source_family_id,
            approver=req.approver,
            fault_mode=req.fault_mode,
            simulate_duplicate_ticket=req.simulate_duplicate_ticket,
        )

    @api.get("/cycles")
    def list_cycles(
        request: Request,
        tenant_id: str = Query(..., min_length=1),
        owner: str = Depends(dep),
    ) -> dict[str, Any]:
        _require_tenant_match(request, tenant_id, owner)
        cycles = get_orchestrator().list_tenant_cycles(tenant_id=tenant_id)
        return {"tenant_id": tenant_id, "count": len(cycles), "cycles": cycles}

    return api


router = make_router(None)
