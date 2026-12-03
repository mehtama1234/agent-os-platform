"""FastAPI router for Cross-Product Closed-Loop Pipeline (ADR-011)."""
from __future__ import annotations

import os
from pathlib import Path

from fastapi import APIRouter, Query
from pydantic import BaseModel, Field

from packages.plane3_flywheel.closed_loop import ClosedLoopOrchestrator

router = APIRouter(prefix="/v1/platform/closed-loop", tags=["closed-loop"])

_orchestrator: ClosedLoopOrchestrator | None = None


def get_orchestrator() -> ClosedLoopOrchestrator:
    global _orchestrator
    if _orchestrator is None:
        db_path = Path(os.getenv("CLOSED_LOOP_DB", "agent-os-closed-loop.sqlite3"))
        _orchestrator = ClosedLoopOrchestrator(db_path=db_path)
    return _orchestrator


def set_orchestrator(orch: ClosedLoopOrchestrator) -> None:
    global _orchestrator
    _orchestrator = orch


class ClosedLoopRequest(BaseModel):
    tenant_id: str = Field(min_length=1)
    merchant_id: str = Field(default="m_1")
    charge_id: str = Field(min_length=1)
    claim_id: str = Field(min_length=1)
    ticket_id: str = Field(min_length=1)
    amount_cents: int = Field(gt=0)
    as_of: str = Field(min_length=10)
    approver: str = Field(default="Alex")
    fault_mode: str = Field(default="none")
    simulate_duplicate_ticket: bool = False


@router.post("/run")
def run_closed_loop(req: ClosedLoopRequest) -> dict:
    return get_orchestrator().run_closed_loop_case(
        tenant_id=req.tenant_id,
        merchant_id=req.merchant_id,
        charge_id=req.charge_id,
        claim_id=req.claim_id,
        ticket_id=req.ticket_id,
        amount_cents=req.amount_cents,
        as_of=req.as_of,
        approver=req.approver,
        fault_mode=req.fault_mode,
        simulate_duplicate_ticket=req.simulate_duplicate_ticket,
    )


@router.get("/cycles")
def list_cycles(tenant_id: str = Query(..., min_length=1)) -> dict:
    cycles = get_orchestrator().list_tenant_cycles(tenant_id=tenant_id)
    return {"tenant_id": tenant_id, "count": len(cycles), "cycles": cycles}
