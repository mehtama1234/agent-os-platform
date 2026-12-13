"""VaultOps shadow pilot reconciliation, operator decision, and audit router."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Request, Response

from apps.api.shadow_contract import (
    Decision,
    PilotError,
    ReviewEntry,
    ReviewHistory,
    ShadowInput,
    ShadowReport,
)


def build_vaultops_shadow_router(*, tenant, reviews) -> APIRouter:
    router = APIRouter()

    pilot_responses = {
        200: {
            "headers": {
                "Cache-Control": {"schema": {"type": "string", "const": "no-store"}}
            }
        },
        401: {"model": PilotError, "description": "Tenant credential required."},
        503: {
            "model": PilotError,
            "description": "Hosted data-purpose operation is disabled until purpose-specific consent is enforced",
        },
    }
    snapshot_responses = {
        **pilot_responses,
        403: {
            "model": PilotError,
            "description": "Export tenant or operator attribution differs from the credential.",
        },
    }

    @router.post(
        "/v1/vaultops/shadow/reconcile",
        response_model=ShadowReport,
        summary="Reconcile support and billing exports",
        responses=snapshot_responses,
    )
    async def shadow(body: ShadowInput, response: Response, owner=Depends(tenant)):
        """Compare one current row per merchant and source ID as of its export time.
        Both exports must belong to the caller's tenant. Scoring uses the latest
        assessment for identical evidence. The source records remain read-only.
        """
        response.headers["Cache-Control"] = "no-store"
        return await reviews.report(owner, body)

    @router.post(
        "/v1/vaultops/shadow/cases/{case_id}/decisions",
        response_model=ReviewEntry,
        summary="Append an operator decision",
        responses={
            **snapshot_responses,
            404: {
                "model": PilotError,
                "description": "Case absent from the supplied import.",
            },
            409: {
                "model": PilotError,
                "description": "Stale evidence, conflicting revision, or missing routing assessment for a match.",
            },
        },
    )
    async def record_decision(
        case_id: str,
        body: Decision,
        request: Request,
        response: Response,
        owner=Depends(tenant),
    ):
        """Use the current case ID, evidence hash and revision from reconciliation.
        An exact retry returns the original entry. This appends only to the tenant audit journal.
        """
        response.headers["Cache-Control"] = "no-store"
        operator = getattr(request.state, "operator", None)
        if operator and body.operator != operator:
            raise HTTPException(
                403, "Operator does not match the authenticated credential"
            )
        return await reviews.record(owner, case_id, body, authenticated=bool(operator))

    @router.get(
        "/v1/vaultops/shadow/audit",
        response_model=ReviewHistory,
        summary="Read the tenant decision history",
        responses=pilot_responses,
    )
    async def audit(
        response: Response,
        case_id: str | None = None,
        before: int | None = None,
        owner=Depends(tenant),
    ):
        """Return up to 50 entries, newest first. Pass next_before as before to read the next page."""
        response.headers["Cache-Control"] = "no-store"
        return await reviews.history(owner, case_id, before)

    return router
