"""Authenticated session identity & cookie login router (GET/POST /v1/session)."""

from __future__ import annotations

from pathlib import Path
from fastapi import APIRouter, Depends, Request, Response


def build_session_router(
    *,
    identify,
    journal,
    root: Path,
    policy,
    tenant_catalog,
    fingerprint,
    blind_reviewers: dict,
    managers: dict,
    purpose_grantors: dict,
    session_response_model,
    cache_control_header: dict,
) -> APIRouter:
    router = APIRouter()

    @router.get(
        "/v1/session",
        response_model=session_response_model,
        responses={200: {"headers": cache_control_header}},
    )
    async def session(request: Request, response: Response, owner=Depends(identify)):
        response.headers["Cache-Control"] = "no-store"
        result = {"tenant_id": owner, "model_id": policy.model_id}
        if getattr(request.state, "blind_reviewer", False):
            return dict(
                **result,
                operator=request.state.operator,
                study_role="reviewer",
                skills=[],
                can_manage_governance=False,
            )
        catalog, _, _ = await tenant_catalog(journal, owner, root / "skills", policy)
        result["skills"] = [
            dict(
                slug=skill.slug,
                name=skill.name,
                description=skill.description,
                sha256=fingerprint(skill),
            )
            for skill in catalog.values()
        ]
        if operator := getattr(request.state, "operator", None):
            result["operator"] = operator
            if blind_reviewers.get(owner):
                result["study_role"] = "coordinator"
            result["can_manage_routing"] = operator in managers.get(owner, [])
            result["can_manage_governance"] = operator in purpose_grantors.get(owner, [])
        return result

    @router.post(
        "/v1/session",
        responses={200: {"headers": cache_control_header}},
    )
    def login(response: Response, request: Request, owner=Depends(identify)):
        response.headers["Cache-Control"] = "no-store"
        credential = request.headers.get("authorization", "").removeprefix("Bearer ")
        response.set_cookie(
            "agent_session",
            credential,
            httponly=True,
            samesite="strict",
            secure=request.url.scheme == "https",
        )
        return {"tenant_id": owner}

    return router
