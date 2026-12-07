"""FastAPI router for ForgeProof Live Verification Sandbox & Anti-Reward-Hacking Cage (ADR-014)."""
from __future__ import annotations

from collections.abc import Callable
import os
from pathlib import Path
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from pydantic import BaseModel, Field

from packages.products.forgeproof.pilot_cage import PROOF_SCHEMA_VERSION, ForgeProofPilotCage

_cage: ForgeProofPilotCage | None = None
_database_url: str | None = None
_retention_days_by_tenant: dict[str, int] | None = None


def _default_tenant() -> str:
    return "demo"


def _is_auth_enforced(request: Request) -> bool:
    return bool(getattr(request.app.state, "auth_enforced", False))


def _require_tenant_match(request: Request, tenant_id: str, owner: str) -> None:
    if _is_auth_enforced(request) and tenant_id != owner:
        raise HTTPException(status_code=403, detail="Cross-tenant access denied")


def _bundle_has_source_linkage(bundle: dict[str, Any]) -> bool:
    return any(
        bundle.get(field)
        for field in (
            "source_family_id",
            "source_ref",
            "source_sha256",
            "purpose_grant_bindings",
        )
    )


def _bundle_has_active_exact_grants(
    bundle: dict[str, Any], tenant_id: str, ledger
) -> bool:
    if bundle.get("proof_schema_version") != PROOF_SCHEMA_VERSION:
        return False
    source_ref = bundle.get("source_ref")
    source_sha256 = bundle.get("source_sha256")
    bindings = bundle.get("purpose_grant_bindings")
    if (
        not isinstance(bundle.get("source_family_id"), str)
        or not bundle["source_family_id"]
        or not isinstance(source_ref, str)
        or not source_ref
        or not isinstance(source_sha256, str)
        or len(source_sha256) != 64
        or any(char not in "0123456789abcdef" for char in source_sha256)
        or not isinstance(bindings, list)
        or len(bindings) != 2
        or any(not isinstance(binding, dict) for binding in bindings)
        or {binding.get("purpose") for binding in bindings}
        != {"evaluation", "retention"}
    ):
        return False
    for binding in bindings:
        grant_id = binding.get("grant_id")
        if (
            not isinstance(grant_id, str)
            or not grant_id
            or binding.get("source_ref") != source_ref
            or binding.get("source_sha256") != source_sha256
        ):
            return False
        grant = ledger.get(tenant_id, grant_id)
        if (
            grant is None
            or grant.get("status") != "active"
            or grant.get("purpose") != binding["purpose"]
            or grant.get("source_ref") != source_ref
            or grant.get("source_sha256") != source_sha256
        ):
            return False
    return True


def get_cage() -> ForgeProofPilotCage:
    global _cage
    if _cage is None:
        db_path = Path(os.getenv("FORGEPROOF_DB", "agent-os-forgeproof.sqlite3"))
        _cage = ForgeProofPilotCage(
            db_path=db_path,
            db_url=_database_url,
            retention_days_by_tenant=_retention_days_by_tenant,
        )
    return _cage


def configure_database(
    db_url: str | None, retention_days_by_tenant: dict[str, int] | None = None
) -> None:
    global _database_url, _cage, _retention_days_by_tenant
    _database_url = db_url
    _retention_days_by_tenant = retention_days_by_tenant
    _cage = None


def set_cage(cage: ForgeProofPilotCage) -> None:
    global _cage
    _cage = cage


class VerifyPatchRequest(BaseModel):
    task_id: str = Field(min_length=1)
    candidate_code: str = Field(min_length=1)
    source_family_id: str | None = Field(
        default=None,
        min_length=1,
        max_length=256,
        description=(
            "When set, source_ref, source_sha256, evaluation_grant_id, and "
            "retention_grant_id are also required and must identify active exact-source grants."
        ),
    )
    source_ref: str | None = Field(default=None, min_length=1, max_length=256)
    source_sha256: str | None = Field(default=None, pattern=r"^[a-f0-9]{64}$")
    evaluation_grant_id: str | None = Field(default=None, pattern=r"^[a-f0-9]{32}$")
    retention_grant_id: str | None = Field(default=None, pattern=r"^[a-f0-9]{32}$")
    tenant_id: str | None = None


def make_router(tenant_dep: Callable[..., Any] | None = None) -> APIRouter:
    """Create the ForgeProof Pilot router wired with an optional tenant auth dependency."""
    api = APIRouter(
        prefix="/v1/forgeproof/pilot",
        tags=["forgeproof-pilot"],
        responses={
            503: {
                "description": "Hosted ForgeProof evidence access is disabled until purpose-specific consent is enforced"
            }
        },
    )
    dep = tenant_dep or _default_tenant

    @api.get("/tasks")
    def list_tasks(
        owner: str = Depends(dep),
    ) -> dict[str, Any]:
        _ = owner
        return {"tasks": get_cage().list_tasks()}

    @api.post("/verify")
    def verify_patch(
        req: VerifyPatchRequest,
        request: Request,
        owner: str = Depends(dep),
    ) -> dict[str, Any]:
        resolved_tenant = req.tenant_id or owner
        _require_tenant_match(request, resolved_tenant, owner)
        runtime = getattr(request.app.state, "runtime", None)
        if getattr(runtime, "environment", "development") in {"staging", "production"}:
            raise HTTPException(
                status_code=503,
                detail="ForgeProof candidate execution is disabled until a hosted sandbox passes qualification.",
            )
        purpose_grant_bindings = []
        binding_fields = (
            req.source_ref,
            req.source_sha256,
            req.evaluation_grant_id,
            req.retention_grant_id,
        )
        if req.source_family_id is not None:
            if any(value is None for value in binding_fields):
                raise HTTPException(
                    status_code=422,
                    detail="Linked ForgeProof runs require exact evaluation and retention grants for the source digest.",
                )
            ledger = getattr(request.app.state, "purpose_consents", None)
            if ledger is None:
                raise HTTPException(status_code=503, detail="Purpose-grant verification is unavailable.")
            for purpose, grant_id in (
                ("evaluation", req.evaluation_grant_id),
                ("retention", req.retention_grant_id),
            ):
                grant = ledger.get(resolved_tenant, grant_id)
                if (
                    grant is None
                    or grant["status"] != "active"
                    or grant["purpose"] != purpose
                    or grant["source_ref"] != req.source_ref
                    or grant["source_sha256"] != req.source_sha256
                ):
                    raise HTTPException(
                        status_code=403,
                        detail=f"An active exact-source {purpose} grant is required.",
                    )
                purpose_grant_bindings.append(
                    {
                        "grant_id": grant_id,
                        "purpose": purpose,
                        "source_ref": req.source_ref,
                        "source_sha256": req.source_sha256,
                    }
                )
        elif any(value is not None for value in binding_fields):
            raise HTTPException(
                status_code=422,
                detail="Purpose-grant bindings require a source family.",
            )
        try:
            return get_cage().verify_patch(
                tenant_id=resolved_tenant,
                task_id=req.task_id,
                candidate_code=req.candidate_code,
                source_family_id=req.source_family_id,
                source_ref=req.source_ref,
                source_sha256=req.source_sha256,
                purpose_grant_bindings=purpose_grant_bindings,
            )
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        except PermissionError as exc:
            raise HTTPException(status_code=403, detail=str(exc)) from exc
        except ValueError as exc:
            detail = str(exc)
            status_code = 503 if "retention policy" in detail else 422
            raise HTTPException(status_code=status_code, detail=detail) from exc

    @api.get("/bundles")
    def list_bundles(
        request: Request,
        tenant_id: str | None = Query(default=None),
        owner: str = Depends(dep),
    ) -> dict[str, Any]:
        resolved_tenant = tenant_id or owner
        _require_tenant_match(request, resolved_tenant, owner)
        bundles = get_cage().list_bundles(tenant_id=resolved_tenant)
        linked_bundles = [bundle for bundle in bundles if _bundle_has_source_linkage(bundle)]
        ledger = getattr(request.app.state, "purpose_consents", None)
        if linked_bundles and ledger is None:
            raise HTTPException(
                status_code=503,
                detail="Purpose-grant verification is unavailable.",
            )
        bundles = [
            bundle
            for bundle in bundles
            if not _bundle_has_source_linkage(bundle)
            or _bundle_has_active_exact_grants(bundle, resolved_tenant, ledger)
        ]
        return {"tenant_id": resolved_tenant, "count": len(bundles), "bundles": bundles}

    return api


router = make_router(None)
