"""Health and database readiness probes router (/healthz, /readyz)."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException
from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError


def build_health_router(*, journal, environment: str) -> APIRouter:
    """Create liveness and readiness probe routes without changing OpenAPI public paths."""
    router = APIRouter()

    @router.get("/healthz", include_in_schema=False)
    async def healthz():
        return {"status": "ok", "environment": environment}

    @router.get("/readyz", include_in_schema=False)
    async def readyz():
        try:
            async with journal.engine.connect() as connection:
                await connection.execute(select(1))
        except SQLAlchemyError as exc:
            raise HTTPException(
                status_code=503, detail="Database readiness check failed"
            ) from exc
        return {"status": "ready", "environment": environment}

    return router
