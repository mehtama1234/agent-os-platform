"""Tenant-scoped durable storage for token-exact inference turns."""

from datetime import datetime, timezone
from typing import Any

from sqlalchemy import insert, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncEngine

from packages.core.database import (
    set_tenant_context,
    tito_provider_calls,
    tito_requests,
    tito_turns,
    source_family_members,
    source_family_registrations,
    source_family_withdrawals,
)
from .purpose_consent import (
    purpose_consent_grants,
    purpose_consent_withdrawals,
    purpose_grant_intent_matches,
)


class DuplicateTurn(Exception):
    """A tenant already recorded this run and turn index."""


class IdempotencyConflict(Exception):
    """The same tenant/run/turn was reused with a different inference request."""


class InactivePurposeGrant(Exception):
    """A TITO payload's exact-purpose grants became inactive before persistence."""


_TITO_PURPOSES = {"inference", "provider_processing", "retention"}


async def _lock_active_tito_grants(connection, tenant_id: str, payload: dict[str, Any]) -> None:
    source_ref = payload.get("source_ref")
    source_sha256 = payload.get("source_sha256")
    bindings = payload.get("purpose_grant_bindings")
    # Preserve legacy/local synthetic rows so retention review can identify them;
    # every API path that captures governed TITO data supplies this binding tuple.
    if source_ref is None and source_sha256 is None and bindings is None:
        return
    if (
        not isinstance(source_ref, str)
        or not source_ref
        or not isinstance(source_sha256, str)
        or len(source_sha256) != 64
        or any(char not in "0123456789abcdef" for char in source_sha256)
        or not isinstance(bindings, list)
        or len(bindings) != len(_TITO_PURPOSES)
        or any(not isinstance(binding, dict) for binding in bindings)
    ):
        raise InactivePurposeGrant
    legacy_fields = {"purpose", "grant_id", "source_ref", "source_sha256"}
    family_fields = legacy_fields | {"source_family_id", "family_registration_sha256"}
    binding_shapes = {frozenset(binding) for binding in bindings}
    if binding_shapes not in ({frozenset(legacy_fields)}, {frozenset(family_fields)}):
        raise InactivePurposeGrant
    if (
        any(
            not isinstance(binding["purpose"], str)
            or not isinstance(binding["grant_id"], str)
            or not isinstance(binding["source_ref"], str)
            or not isinstance(binding["source_sha256"], str)
            for binding in bindings
        )
        or {binding["purpose"] for binding in bindings} != _TITO_PURPOSES
        or len({binding["grant_id"] for binding in bindings}) != len(_TITO_PURPOSES)
        or any(
            not binding["grant_id"]
            or binding["source_ref"] != source_ref
            or binding["source_sha256"] != source_sha256
            for binding in bindings
        )
    ):
        raise InactivePurposeGrant

    family_id = None
    if binding_shapes == {frozenset(family_fields)}:
        family_ids = {binding.get("source_family_id") for binding in bindings}
        registration_hashes = {
            binding.get("family_registration_sha256") for binding in bindings
        }
        if (
            len(family_ids) != 1
            or len(registration_hashes) != 1
            or not isinstance(next(iter(family_ids)), str)
            or not next(iter(family_ids))
            or not isinstance(next(iter(registration_hashes)), str)
            or len(next(iter(registration_hashes))) != 64
            or any(
                char not in "0123456789abcdef"
                for char in next(iter(registration_hashes))
            )
        ):
            raise InactivePurposeGrant
        family_id = next(iter(family_ids))
        registration_hash = next(iter(registration_hashes))
        registration = (
            await connection.execute(
                select(source_family_registrations.c.registration_sha256)
                .where(
                    source_family_registrations.c.tenant_id == tenant_id,
                    source_family_registrations.c.source_family_id == family_id,
                )
                .with_for_update()
            )
        ).scalar_one_or_none()
        withdrawn = (
            await connection.execute(
                select(source_family_withdrawals.c.source_family_id).where(
                    source_family_withdrawals.c.tenant_id == tenant_id,
                    source_family_withdrawals.c.source_family_id == family_id,
                )
            )
        ).scalar_one_or_none()
        member_ref = (
            await connection.execute(
                select(source_family_members.c.source_ref).where(
                    source_family_members.c.tenant_id == tenant_id,
                    source_family_members.c.source_family_id == family_id,
                    source_family_members.c.source_ref == source_ref,
                ).limit(1)
            )
        ).scalar_one_or_none()
        if registration != registration_hash or withdrawn is not None or member_ref is None:
            raise InactivePurposeGrant

    # A stable lock order lets concurrent capture commits serialize safely.
    for binding in sorted(bindings, key=lambda value: value["grant_id"]):
        grant = (
            await connection.execute(
                select(purpose_consent_grants)
                .where(
                    purpose_consent_grants.c.tenant_id == tenant_id,
                    purpose_consent_grants.c.grant_id == binding["grant_id"],
                )
                .with_for_update()
            )
        ).mappings().one_or_none()
        withdrawal = (
            await connection.execute(
                select(purpose_consent_withdrawals.c.grant_id).where(
                    purpose_consent_withdrawals.c.tenant_id == tenant_id,
                    purpose_consent_withdrawals.c.grant_id == binding["grant_id"],
                )
            )
        ).scalar_one_or_none()
        if (
            grant is None
            or not purpose_grant_intent_matches(grant)
            or withdrawal is not None
            or grant["purpose"] != binding["purpose"]
            or grant["source_ref"] != source_ref
            or grant["source_sha256"] != source_sha256
        ):
            raise InactivePurposeGrant
        try:
            expires_at = datetime.fromisoformat(grant["expires_at"])
        except (TypeError, ValueError) as exc:
            raise InactivePurposeGrant from exc
        if (
            expires_at.tzinfo is None
            or expires_at.utcoffset() is None
            or expires_at.astimezone(timezone.utc) <= datetime.now(timezone.utc)
        ):
            raise InactivePurposeGrant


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
        source_ref: str | None = None,
        source_sha256: str | None = None,
        purpose_grant_bindings: list[dict[str, str]] | None = None,
        _retry_race: bool = True,
    ) -> CompletionState:
        now = datetime.now(timezone.utc).isoformat()
        try:
            async with engine.begin() as connection:
                await set_tenant_context(connection, tenant_id)
                if purpose_grant_bindings is not None:
                    await _lock_active_tito_grants(
                        connection,
                        tenant_id,
                        {
                            "source_ref": source_ref,
                            "source_sha256": source_sha256,
                            "purpose_grant_bindings": purpose_grant_bindings,
                        },
                    )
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
                    if (
                        purpose_grant_bindings is not None
                        and row["purpose_grant_bindings"] != purpose_grant_bindings
                    ):
                        raise IdempotencyConflict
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
                        purpose_grant_bindings=purpose_grant_bindings,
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
                engine,
                tenant_id,
                run_id,
                turn_index,
                request_hash,
                request_id,
                source_ref=source_ref,
                source_sha256=source_sha256,
                purpose_grant_bindings=purpose_grant_bindings,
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
        inactive_grant = False
        try:
            async with engine.begin() as connection:
                await set_tenant_context(connection, tenant_id)
                where = (
                    (tito_requests.c.tenant_id == tenant_id)
                    & (tito_requests.c.run_id == run_id)
                    & (tito_requests.c.turn_index == turn_index)
                )
                request = (
                    await connection.execute(
                        select(tito_requests).where(where).with_for_update()
                    )
                ).mappings().one_or_none()
                if (
                    request is None
                    or request["request_hash"] != request_hash
                    or request["upstream_request_id"] != result.get("request_id")
                ):
                    raise IdempotencyConflict
                if request["purged_at"] is not None:
                    raise PayloadExpired
                if request["purpose_grant_bindings"] != result.get("purpose_grant_bindings"):
                    raise IdempotencyConflict
                try:
                    await _lock_active_tito_grants(connection, tenant_id, result)
                except InactivePurposeGrant:
                    inactive_grant = True
                    await connection.execute(
                        update(tito_provider_calls)
                        .where(
                            tito_provider_calls.c.tenant_id == tenant_id,
                            tito_provider_calls.c.request_id == request["upstream_request_id"],
                            tito_provider_calls.c.status == "succeeded",
                        )
                        .values(
                            status="expired",
                            response_payload=None,
                            updated_at=now,
                        )
                    )
                    await connection.execute(
                        update(tito_requests)
                        .where(where)
                        .values(
                            purged_at=now,
                            updated_at=now,
                            purpose_grant_bindings=None,
                        )
                    )
                if inactive_grant:
                    pass
                elif request["status"] == "succeeded":
                    stored = await connection.execute(select(tito_turns.c.payload).where(
                        tito_turns.c.tenant_id == tenant_id,
                        tito_turns.c.run_id == run_id,
                        tito_turns.c.turn_index == turn_index,
                    ))
                    return dict(stored.scalar_one())
                else:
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
            if inactive_grant:
                raise InactivePurposeGrant
            return result
        except IntegrityError:
            # Concurrent retries share the upstream idempotency key; return the
            # result committed by the winning request if it is already durable.
            turns = await self.list_turns(engine, tenant_id, run_id)
            stored = next((turn for turn in turns if turn["turn_index"] == turn_index), None)
            if stored is None:
                raise DuplicateTurn
            return stored

    async def fail_contract_completion(
        self,
        engine: AsyncEngine,
        tenant_id: str,
        run_id: str,
        turn_index: int,
        request_hash: str,
        request_id: str,
    ) -> bool:
        """Tombstone a settled, contract-invalid completion and clear its local response."""
        now = datetime.now(timezone.utc).isoformat()
        async with engine.begin() as connection:
            await set_tenant_context(connection, tenant_id)
            where = (
                (tito_requests.c.tenant_id == tenant_id)
                & (tito_requests.c.run_id == run_id)
                & (tito_requests.c.turn_index == turn_index)
            )
            request = (
                await connection.execute(
                    select(tito_requests).where(where).with_for_update()
                )
            ).mappings().one_or_none()
            if (
                request is None
                or request["request_hash"] != request_hash
                or request["upstream_request_id"] != request_id
                or request["status"] != "pending"
                or request["purged_at"] is not None
            ):
                return False
            await connection.execute(
                update(tito_provider_calls)
                .where(
                    tito_provider_calls.c.tenant_id == tenant_id,
                    tito_provider_calls.c.request_id == request_id,
                    tito_provider_calls.c.status == "succeeded",
                )
                .values(status="expired", response_payload=None, updated_at=now)
            )
            await connection.execute(
                update(tito_requests)
                .where(where)
                .values(
                    status="failed",
                    purged_at=now,
                    updated_at=now,
                    purpose_grant_bindings=None,
                )
            )
        return True

    async def record(self, engine: AsyncEngine, tenant_id: str, turn: dict[str, Any]) -> None:
        async with engine.begin() as connection:
            await set_tenant_context(connection, tenant_id)
            await _lock_active_tito_grants(connection, tenant_id, turn)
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
