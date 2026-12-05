"""Tenant-scoped durable storage for token-exact inference turns."""

from datetime import datetime, timezone
from typing import Any

from sqlalchemy import insert, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncEngine

from packages.core.database import set_tenant_context, tito_requests, tito_turns


class DuplicateTurn(Exception):
    """A tenant already recorded this run and turn index."""


class IdempotencyConflict(Exception):
    """The same tenant/run/turn was reused with a different inference request."""


class CompletionPending(Exception):
    """A matching completion intent exists but has not been finalized."""


class CompletionState:
    def __init__(self, request_id: str, status: str, result: dict[str, Any] | None = None):
        self.request_id = request_id
        self.status = status
        self.result = result


class TitoTurnStore:
    async def begin_completion(
        self,
        engine: AsyncEngine,
        tenant_id: str,
        run_id: str,
        turn_index: int,
        request_hash: str,
        request_id: str,
        *,
        _retry_race: bool = True,
    ) -> CompletionState:
        now = datetime.now(timezone.utc).isoformat()
        try:
            async with engine.begin() as connection:
                await set_tenant_context(connection, tenant_id)
                query = select(tito_requests).where(
                    tito_requests.c.tenant_id == tenant_id,
                    tito_requests.c.run_id == run_id,
                    tito_requests.c.turn_index == turn_index,
                )
                row = (await connection.execute(query)).mappings().one_or_none()
                if row is not None:
                    if row["request_hash"] != request_hash:
                        raise IdempotencyConflict
                    if row["purged_at"] is not None:
                        return CompletionState(row["upstream_request_id"], "payload_expired")
                    result = None
                    if row["status"] == "succeeded":
                        stored = await connection.execute(
                            select(tito_turns.c.payload).where(
                                tito_turns.c.tenant_id == tenant_id,
                                tito_turns.c.run_id == run_id,
                                tito_turns.c.turn_index == turn_index,
                            )
                        )
                        payload = stored.scalar_one_or_none()
                        if payload is None:
                            raise RuntimeError("Completed TITO request is missing its durable turn")
                        result = dict(payload)
                    return CompletionState(row["upstream_request_id"], row["status"], result)
                await connection.execute(
                    insert(tito_requests).values(
                        tenant_id=tenant_id,
                        run_id=run_id,
                        turn_index=turn_index,
                        request_hash=request_hash,
                        upstream_request_id=request_id,
                        status="pending",
                        created_at=now,
                        updated_at=now,
                    )
                )
            return CompletionState(request_id, "pending")
        except IntegrityError:
            # A concurrent identical request may have inserted the intent first.
            if not _retry_race:
                raise
            return await self.begin_completion(
                engine, tenant_id, run_id, turn_index, request_hash, request_id,
                _retry_race=False,
            )

    async def commit_completion(
        self,
        engine: AsyncEngine,
        tenant_id: str,
        request_hash: str,
        result: dict[str, Any],
    ) -> dict[str, Any]:
        now = datetime.now(timezone.utc).isoformat()
        run_id, turn_index = result["run_id"], result["turn_index"]
        try:
            async with engine.begin() as connection:
                await set_tenant_context(connection, tenant_id)
                where = (
                    (tito_requests.c.tenant_id == tenant_id)
                    & (tito_requests.c.run_id == run_id)
                    & (tito_requests.c.turn_index == turn_index)
                )
                request = (await connection.execute(select(tito_requests).where(where))).mappings().one_or_none()
                if (
                    request is None
                    or request["request_hash"] != request_hash
                    or request["upstream_request_id"] != result.get("request_id")
                ):
                    raise IdempotencyConflict
                if request["purged_at"] is not None:
                    raise PayloadExpired
                if request["status"] == "succeeded":
                    stored = await connection.execute(select(tito_turns.c.payload).where(
                        tito_turns.c.tenant_id == tenant_id,
                        tito_turns.c.run_id == run_id,
                        tito_turns.c.turn_index == turn_index,
                    ))
                    return dict(stored.scalar_one())
                await connection.execute(
                    insert(tito_turns).values(
                        tenant_id=tenant_id,
                        run_id=run_id,
                        turn_index=turn_index,
                        payload=result,
                        captured_at=now,
                        purged_at=None,
                    )
                )
                await connection.execute(
                    update(tito_requests)
                    .where(where)
                    .values(status="succeeded", updated_at=now)
                )
            return result
        except IntegrityError:
            # Concurrent retries share the upstream idempotency key; return the
            # result committed by the winning request if it is already durable.
            turns = await self.list_turns(engine, tenant_id, run_id)
            stored = next((turn for turn in turns if turn["turn_index"] == turn_index), None)
            if stored is None:
                raise DuplicateTurn
            return stored

    async def record(self, engine: AsyncEngine, tenant_id: str, turn: dict[str, Any]) -> None:
        async with engine.begin() as connection:
            await set_tenant_context(connection, tenant_id)
            try:
                await connection.execute(
                    insert(tito_turns).values(
                        tenant_id=tenant_id,
                        run_id=turn["run_id"],
                        turn_index=turn["turn_index"],
                        payload=turn,
                        captured_at=datetime.now(timezone.utc).isoformat(),
                        purged_at=None,
                    )
                )
            except IntegrityError as exc:
                raise DuplicateTurn from exc

    async def list_turns(
        self, engine: AsyncEngine, tenant_id: str, run_id: str | None = None
    ) -> list[dict[str, Any]]:
        query = select(
            tito_turns.c.run_id,
            tito_turns.c.turn_index,
            tito_turns.c.payload,
        ).where(
            tito_turns.c.tenant_id == tenant_id,
            tito_turns.c.purged_at.is_(None),
        )
        if run_id is not None:
            query = query.where(tito_turns.c.run_id == run_id)
        query = query.order_by(tito_turns.c.run_id, tito_turns.c.turn_index)
        async with engine.connect() as connection:
            async with connection.begin():
                await set_tenant_context(connection, tenant_id)
                rows = (await connection.execute(query)).all()
        turns = []
        for row in rows:
            payload = row.payload
            if (
                not isinstance(payload, dict)
                or payload.get("run_id") != row.run_id
                or payload.get("turn_index") != row.turn_index
            ):
                marker = dict(payload) if isinstance(payload, dict) else {}
                marker["run_id"] = row.run_id
                marker["turn_index"] = row.turn_index
                marker["_invalid_payload"] = True
                turns.append(marker)
            else:
                turns.append(dict(payload))
        return turns


class PayloadExpired(Exception):
    """A retained idempotency tombstone prevents resampling erased content."""
