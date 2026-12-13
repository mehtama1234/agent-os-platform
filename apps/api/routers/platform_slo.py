"""Platform SLO telemetry snapshot router (/v1/platform/slo)."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query


def build_platform_slo_router(
    *,
    tenant,
    service_telemetry,
    evaluate_slo,
    slo_thresholds: dict,
    slo_alert_dispatcher,
    cache_control_header: dict,
) -> APIRouter:
    router = APIRouter()

    @router.get(
        "/v1/platform/slo",
        responses={200: {"headers": cache_control_header}},
    )
    async def read_service_slo(
        window_minutes: int = Query(default=60, ge=1, le=1440),
        owner=Depends(tenant),
    ):
        snapshot = await service_telemetry.snapshot(owner, window_minutes=window_minutes)
        snapshot["alert_evaluation"] = evaluate_slo(
            snapshot, slo_thresholds.get(owner, {})
        )
        snapshot["alert_delivery"] = await slo_alert_dispatcher.delivery_status(owner)
        return snapshot

    return router
