"""Durable, tenant-scoped deduplication for inference-provider calls."""

from datetime import datetime, timedelta, timezone
from typing import Any, Awaitable, Callable

from sqlalchemy import delete, insert, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncEngine

from packages.core.database import set_tenant_context, tito_provider_calls


class ProviderCallConflict(Exception):
    """A request ID was reused with different provider input."""


class ProviderCallAmbiguous(Exception):
    """A matching request may have reached the provider but has no cached result."""


class TitoProviderCallStore:
    """Dispatch each identity once; replay only a response already stored durably.

    A crash after dispatch but before response persistence leaves the request
    ambiguous. Replaying it would risk sampling twice, so it is terminal until
    an operator resolves it from provider-side evidence.
    """

    async def run_once(
        self,
        engine: AsyncEngine,
        tenant_id: str,
        request_id: str,
        input_hash: str,
        operation: Callable[[], Awaitable[dict[str, Any]]],
    ) -> dict[str, Any]:
        now = datetime.now(timezone.utc).isoformat()
        try:
            async with engine.begin() as connection:
                await set_tenant_context(connection, tenant_id)
                await connection.execute(
                    insert(tito_provider_calls).values(
                        tenant_id=tenant_id,
                        request_id=request_id,
                        input_hash=input_hash,
                        status="dispatching",
                        response_payload=None,
                        created_at=now,
                        updated_at=now,
                    )
                )
            owns_dispatch = True
        except IntegrityError:
            owns_dispatch = False

        if not owns_dispatch:
            async with engine.connect() as connection:
                async with connection.begin():
                    await set_tenant_context(connection, tenant_id)
                    row = (
                        await connection.execute(
                            select(tito_provider_calls).where(
                                tito_provider_calls.c.tenant_id == tenant_id,
                                tito_provider_calls.c.request_id == request_id,
                            )
                        )
                    ).mappings().one_or_none()
            if row is None:
                raise ProviderCallAmbiguous("Provider request identity is not available")
            if row["input_hash"] != input_hash:
                raise ProviderCallConflict("Provider request ID was reused with different input")
            if row["status"] == "succeeded" and isinstance(row["response_payload"], dict):
                return dict(row["response_payload"])
            raise ProviderCallAmbiguous("Provider request is unresolved; it will not be dispatched again")

        try:
            response = await operation()
            if not isinstance(response, dict):
                raise TypeError("Provider response must be an object")
        except Exception:
            async with engine.begin() as connection:
                await set_tenant_context(connection, tenant_id)
                await connection.execute(
                    update(tito_provider_calls)
                    .where(
                        tito_provider_calls.c.tenant_id == tenant_id,
                        tito_provider_calls.c.request_id == request_id,
                        tito_provider_calls.c.status == "dispatching",
                    )
                    .values(status="ambiguous", updated_at=datetime.now(timezone.utc).isoformat())
                )
            raise

        async with engine.begin() as connection:
            await set_tenant_context(connection, tenant_id)
            result = await connection.execute(
                update(tito_provider_calls)
                .where(
                    tito_provider_calls.c.tenant_id == tenant_id,
                    tito_provider_calls.c.request_id == request_id,
                    tito_provider_calls.c.input_hash == input_hash,
                    tito_provider_calls.c.status == "dispatching",
                )
                .values(
                    status="succeeded",
                    response_payload=response,
                    updated_at=datetime.now(timezone.utc).isoformat(),
                )
            )
            if result.rowcount != 1:
                raise ProviderCallAmbiguous("Provider response could not be committed")
        return response

    async def expire_results(
        self, engine: AsyncEngine, tenant_id: str, retention_days: int
    ) -> int:
        """Drop cached generated output while preserving a no-resample tombstone."""
        cutoff = (datetime.now(timezone.utc) - timedelta(days=retention_days)).isoformat()
        async with engine.begin() as connection:
            await set_tenant_context(connection, tenant_id)
            result = await connection.execute(
                update(tito_provider_calls)
                .where(
                    tito_provider_calls.c.tenant_id == tenant_id,
                    tito_provider_calls.c.status == "succeeded",
                    tito_provider_calls.c.created_at < cutoff,
                )
                .values(
                    status="expired",
                    response_payload=None,
                    updated_at=datetime.now(timezone.utc).isoformat(),
                )
            )
        return result.rowcount

    async def inspect_call(self, engine: AsyncEngine, tenant_id: str, request_id: str):
        """Return safe status metadata only; never expose prompts or sampled output."""
        async with engine.begin() as connection:
            await set_tenant_context(connection, tenant_id)
            row = (await connection.execute(
                select(
                    tito_provider_calls.c.tenant_id,
                    tito_provider_calls.c.request_id,
                    tito_provider_calls.c.input_hash,
                    tito_provider_calls.c.status,
                    tito_provider_calls.c.created_at,
                    tito_provider_calls.c.updated_at,
                    tito_provider_calls.c.resolution_operator,
                    tito_provider_calls.c.resolution_reason,
                    tito_provider_calls.c.resolved_at,
                    tito_provider_calls.c.review_operator,
                    tito_provider_calls.c.review_evidence_sha256,
                    tito_provider_calls.c.review_disposition,
                    tito_provider_calls.c.reviewed_at,
                ).where(tito_provider_calls.c.tenant_id == tenant_id,
                        tito_provider_calls.c.request_id == request_id)
            )).mappings().one_or_none()
        if not row:
            return None
        return {**dict(row), "external_deletion_verified": False}

    async def abandon_call(self, engine: AsyncEngine, tenant_id: str, request_id: str,
                           operator: str, reason: str, stale_dispatch_seconds: int = 900) -> bool:
        """Tombstone an ambiguous call, or a dispatch older than the safety window."""
        now = datetime.now(timezone.utc)
        stale_before = (now - timedelta(seconds=stale_dispatch_seconds)).isoformat()
        async with engine.begin() as connection:
            await set_tenant_context(connection, tenant_id)
            result = await connection.execute(
                update(tito_provider_calls)
                .where(tito_provider_calls.c.tenant_id == tenant_id,
                       tito_provider_calls.c.request_id == request_id,
                       ((tito_provider_calls.c.status == "ambiguous") |
                        ((tito_provider_calls.c.status == "dispatching") &
                         (tito_provider_calls.c.updated_at <= stale_before))))
                .values(status="abandoned", response_payload=None,
                        resolution_operator=operator, resolution_reason=reason,
                        resolved_at=now.isoformat(), updated_at=now.isoformat())
            )
        return result.rowcount == 1

    async def review_abandoned_call(
        self,
        engine: AsyncEngine,
        tenant_id: str,
        request_id: str,
        operator: str,
        evidence_sha256: str,
        disposition: str,
    ) -> bool:
        """Record a distinct operator's evidence-backed review of an abandoned call."""
        if not isinstance(operator, str) or not operator or len(operator) > 128:
            raise ValueError("operator is invalid")
        if (
            not isinstance(evidence_sha256, str)
            or len(evidence_sha256) != 64
            or any(char not in "0123456789abcdef" for char in evidence_sha256)
        ):
            raise ValueError("evidence_sha256 must be a lowercase SHA-256 digest")
        allowed_dispositions = {"provider_not_dispatched", "provider_copy_deleted"}
        if not isinstance(disposition, str) or disposition not in allowed_dispositions:
            raise ValueError("disposition is unsupported")

        now = datetime.now(timezone.utc).isoformat()
        async with engine.begin() as connection:
            await set_tenant_context(connection, tenant_id)
            record = (
                await connection.execute(
                    select(tito_provider_calls)
                    .where(
                        tito_provider_calls.c.tenant_id == tenant_id,
                        tito_provider_calls.c.request_id == request_id,
                    )
                    .with_for_update()
                )
            ).mappings().one_or_none()
            if (
                record is None
                or record["status"] != "abandoned"
                or record["resolution_operator"] == operator
                or record["response_payload"] is not None
            ):
                return False
            result = await connection.execute(
                update(tito_provider_calls)
                .where(
                    tito_provider_calls.c.tenant_id == tenant_id,
                    tito_provider_calls.c.request_id == request_id,
                    tito_provider_calls.c.status == "abandoned",
                    tito_provider_calls.c.response_payload.is_(None),
                )
                .values(
                    status="reconciled",
                    review_operator=operator,
                    review_evidence_sha256=evidence_sha256,
                    review_disposition=disposition,
                    reviewed_at=now,
                    updated_at=now,
                )
            )
        return result.rowcount == 1

    async def delete_tenant(self, engine: AsyncEngine, tenant_id: str) -> int:
        """Delete provider-call payloads and tombstones for an approved tenant erasure."""
        async with engine.begin() as connection:
            await set_tenant_context(connection, tenant_id)
            result = await connection.execute(
                delete(tito_provider_calls).where(tito_provider_calls.c.tenant_id == tenant_id)
            )
        return result.rowcount
