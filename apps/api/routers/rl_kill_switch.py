"""Durable tenant-scoped RL learning kill-switch router (GET/PUT /v1/rl/kill-switch)."""

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, Field


class LearningStopRequest(BaseModel):
    disabled: bool
    reason: str = Field(min_length=1, max_length=512)


def build_rl_kill_switch_router(
    *,
    tenant,
    learning_controls,
    managers: dict,
    cache_control_header: dict,
) -> APIRouter:
    router = APIRouter()

    @router.get(
        "/v1/rl/kill-switch",
        responses={200: {"headers": cache_control_header}},
    )
    def get_learning_kill_switch(owner=Depends(tenant)):
        return learning_controls.get(owner)

    @router.put(
        "/v1/rl/kill-switch",
        responses={
            200: {"headers": cache_control_header},
            403: {"description": "Operator lacks control authority"},
        },
    )
    def set_learning_kill_switch(
        body: LearningStopRequest, request: Request, owner=Depends(tenant)
    ):
        actor = getattr(request.state, "operator", None)
        if not actor:
            raise HTTPException(403, "A named operator credential is required")
        if not body.disabled and actor not in managers.get(owner, []):
            raise HTTPException(
                403, "Only a configured release operator can re-enable learning"
            )
        return learning_controls.set(owner, body.disabled, actor, body.reason)

    return router
