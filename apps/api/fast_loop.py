"""FastAPI router for Plane 3 Fast-Loop Harness Optimizer & Model-Upgrade Auto-Pruning (ADR-015)."""
from __future__ import annotations

from collections.abc import Callable
import os
from pathlib import Path
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from pydantic import BaseModel, ConfigDict, Field

from packages.plane3_flywheel.fast_loop import FastLoopHarnessOptimizer
from .shadow_contract import PilotError

HOSTED_PURPOSE_RESPONSES = {
    200: {
        "description": "Fast-Loop data response",
        "headers": {
            "Cache-Control": {
                "description": "Prevents caching tenant-scoped Fast-Loop state.",
                "schema": {"type": "string", "const": "no-store"},
            }
        },
    },
    401: {
        "model": PilotError,
        "description": "Tenant credential required",
        "headers": {"Cache-Control": {"schema": {"type": "string", "const": "no-store"}}},
    },
    403: {
        "model": PilotError,
        "description": "Cross-tenant access is denied",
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
        "description": "Hosted Fast-Loop records are disabled until purpose-specific consent is enforced",
        "headers": {
            "Cache-Control": {
                "description": "Prevents caching hosted purpose-gate state.",
                "schema": {"type": "string", "const": "no-store"},
            }
        },
    }
}
FAST_LOOP_INVALID_REQUEST_RESPONSES = {
    400: {
        "model": PilotError,
        "description": "Fast-Loop request does not match supported catalog or model identities",
        "headers": {"Cache-Control": {"schema": {"type": "string", "const": "no-store"}}},
    }
}

_optimizer: FastLoopHarnessOptimizer | None = None
_database_url: str | None = None


def _default_tenant() -> str:
    return "demo"


def _is_auth_enforced(request: Request) -> bool:
    return bool(getattr(request.app.state, "auth_enforced", False))


def _resolve_tenant(request: Request, requested_tenant: str | None, owner: str) -> str:
    effective = requested_tenant if requested_tenant else owner
    if _is_auth_enforced(request) and effective != owner:
        raise HTTPException(status_code=403, detail="Cross-tenant access denied")
    return effective


def get_optimizer() -> FastLoopHarnessOptimizer:
    global _optimizer
    if _optimizer is None:
        db_path = Path(os.getenv("FAST_LOOP_DB", "agent-os-fast-loop.sqlite3"))
        _optimizer = FastLoopHarnessOptimizer(db_path=db_path, db_url=_database_url)
    return _optimizer


def configure_database(db_url: str | None) -> None:
    global _database_url, _optimizer
    _database_url = db_url
    _optimizer = None


def set_optimizer(opt: FastLoopHarnessOptimizer | None) -> None:
    global _optimizer
    _optimizer = opt


class ProposeRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    tenant_id: str | None = None
    product: str = Field(default="forgeproof", min_length=1)
    failure_family: str = Field(default="falsy_zero_coercion", min_length=1)
    base_model: str = Field(default="model-v1", min_length=1)


class PruneRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    tenant_id: str | None = None
    upgraded_model: str = Field(default="model-v2", min_length=1)
    min_marginal_lift: float = Field(default=0.02, ge=0.0, le=1.0)


def make_router(tenant_dep: Callable[..., Any] | None = None) -> APIRouter:
    """Create the Fast-Loop Harness Optimizer router wired with an optional tenant auth dependency."""
    api = APIRouter(
        prefix="/v1/flywheel/fast-loop",
        tags=["fast-loop"],
        responses=HOSTED_PURPOSE_RESPONSES,
    )
    dep = tenant_dep or _default_tenant

    @api.post("/propose", responses=FAST_LOOP_INVALID_REQUEST_RESPONSES)
    def propose_patch(
        req: ProposeRequest,
        request: Request,
        owner: str = Depends(dep),
    ) -> dict[str, Any]:
        tenant_id = _resolve_tenant(request, req.tenant_id, owner)
        try:
            return get_optimizer().propose_and_gate(
                tenant_id=tenant_id,
                product=req.product,
                failure_family=req.failure_family,
                base_model=req.base_model,
            )
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @api.post("/prune", responses=FAST_LOOP_INVALID_REQUEST_RESPONSES)
    def prune_patches(
        req: PruneRequest,
        request: Request,
        owner: str = Depends(dep),
    ) -> dict[str, Any]:
        tenant_id = _resolve_tenant(request, req.tenant_id, owner)
        try:
            return get_optimizer().prune_for_model_upgrade(
                tenant_id=tenant_id,
                upgraded_model=req.upgraded_model,
                min_marginal_lift=req.min_marginal_lift,
            )
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @api.get("/patches")
    def list_patches(
        request: Request,
        tenant_id: str | None = Query(default=None),
        owner: str = Depends(dep),
    ) -> dict[str, Any]:
        effective_tenant = _resolve_tenant(request, tenant_id, owner)
        return get_optimizer().list_patches(tenant_id=effective_tenant)

    return api


router = make_router(None)
