"""Operator provider-deletion evidence reporting and review router."""

from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.exc import IntegrityError


def build_operator_deletion_router(
    *,
    named_tenant_operator,
    provider_deletion_evidence,
    evidence_input_model,
    evidence_review_input_model,
) -> APIRouter:
    router = APIRouter()

    @router.post(
        "/v1/operator/provider-deletion-evidence",
        status_code=201,
        responses={201: {"headers": {"Cache-Control": {"schema": {"type": "string"}}}}},
    )
    def report_provider_deletion_evidence(
        body: evidence_input_model,
        auth=Depends(named_tenant_operator),
    ):
        owner, actor = auth
        event_id = uuid4().hex
        try:
            result = provider_deletion_evidence.report(
                owner,
                event_id=event_id,
                actor_id=actor,
                target_type=body.target_type,
                checkpoint_id_sha256=body.checkpoint_id_sha256,
                target_id_sha256=body.target_id_sha256,
                source_family_id=body.source_family_id,
                worklist_sha256=body.worklist_sha256,
                provider_code=body.provider_code,
                outcome=body.outcome,
                evidence_sha256=body.evidence_sha256,
                reason_code=body.reason_code,
            )
        except ValueError as exc:
            raise HTTPException(422, str(exc)) from exc
        return result

    @router.get(
        "/v1/operator/provider-deletion-evidence/{submission_id}",
        responses={200: {"headers": {"Cache-Control": {"schema": {"type": "string"}}}}},
    )
    def get_provider_deletion_evidence(
        submission_id: str, auth=Depends(named_tenant_operator)
    ):
        owner, _actor = auth
        evidence = provider_deletion_evidence.get_submission(owner, submission_id)
        if evidence is None:
            raise HTTPException(404, "Provider deletion evidence submission not found")
        return evidence

    @router.post(
        "/v1/operator/provider-deletion-evidence/{submission_id}/review",
        responses={200: {"headers": {"Cache-Control": {"schema": {"type": "string"}}}}},
    )
    def review_provider_deletion_evidence(
        submission_id: str,
        body: evidence_review_input_model,
        auth=Depends(named_tenant_operator),
    ):
        owner, actor = auth
        try:
            return provider_deletion_evidence.review(
                owner,
                event_id=uuid4().hex,
                submission_id=submission_id,
                actor_id=actor,
                accepted=body.accepted,
                reason_code=body.reason_code,
            )
        except ValueError as exc:
            raise HTTPException(422, str(exc)) from exc
        except IntegrityError as exc:
            raise HTTPException(
                409, "Provider deletion submission has already been reviewed"
            ) from exc

    return router
