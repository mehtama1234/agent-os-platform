"""Tenant-scoped payload expiry for TITO while preserving no-resample intents."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from hashlib import sha256
import json

from sqlalchemy import select, update

from packages.core.database import (
    set_tenant_context,
    source_family_withdrawals,
    tito_provider_calls,
    tito_requests,
    tito_turns,
)
from .purpose_consent import (
    purpose_consent_grants,
    purpose_consent_withdrawals,
    purpose_grant_intent_matches,
)


_TITO_PURPOSES = {"inference", "provider_processing", "retention"}


async def _reconcile_pending_completion(
    engine,
    tenant_id: str,
    run_id: str,
    turn_index: int,
    bindings: list[dict],
    *,
    now: str,
) -> str:
    """Scrub a settled local completion when its exact grants are inactive."""
    async with engine.begin() as connection:
        await set_tenant_context(connection, tenant_id)
        request = (
            await connection.execute(
                select(tito_requests)
                .where(
                    tito_requests.c.tenant_id == tenant_id,
                    tito_requests.c.run_id == run_id,
                    tito_requests.c.turn_index == turn_index,
                )
                .with_for_update()
            )
        ).mappings().one_or_none()
        if (
            request is None
            or request["status"] != "pending"
            or request["purged_at"] is not None
            or request["purpose_grant_bindings"] != bindings
        ):
            return "resolved"

        inactive = False
        for binding in sorted(bindings, key=lambda item: item["grant_id"]):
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
                or grant["purpose"] != binding["purpose"]
                or grant["source_ref"] != binding["source_ref"]
                or grant["source_sha256"] != binding["source_sha256"]
            ):
                return "review_required"
            try:
                expires_at = datetime.fromisoformat(grant["expires_at"])
            except (TypeError, ValueError):
                return "review_required"
            if expires_at.tzinfo is None or expires_at.utcoffset() is None:
                return "review_required"
            inactive = inactive or withdrawal is not None or (
                expires_at.astimezone(timezone.utc) <= datetime.fromisoformat(now)
            )
        if not inactive:
            return "pending"

        turn = (
            await connection.execute(
                select(tito_turns.c.run_id).where(
                    tito_turns.c.tenant_id == tenant_id,
                    tito_turns.c.run_id == run_id,
                    tito_turns.c.turn_index == turn_index,
                )
            )
        ).scalar_one_or_none()
        if turn is not None:
            return "pending"

        provider_call = (
            await connection.execute(
                select(tito_provider_calls)
                .where(
                    tito_provider_calls.c.tenant_id == tenant_id,
                    tito_provider_calls.c.request_id == request["upstream_request_id"],
                )
                .with_for_update()
            )
        ).mappings().one_or_none()
        if provider_call is None or provider_call["status"] == "dispatching":
            return "pending"
        if provider_call["status"] not in {
            "succeeded", "expired", "abandoned", "ambiguous", "reconciled"
        }:
            return "review_required"
        if provider_call["status"] in {"abandoned", "ambiguous"}:
            return "ambiguous"
        if provider_call["status"] == "succeeded":
            await connection.execute(
                update(tito_provider_calls)
                .where(
                    tito_provider_calls.c.tenant_id == tenant_id,
                    tito_provider_calls.c.request_id == request["upstream_request_id"],
                    tito_provider_calls.c.status == "succeeded",
                )
                .values(status="expired", response_payload=None, updated_at=now)
            )
        await connection.execute(
            update(tito_requests)
            .where(
                tito_requests.c.tenant_id == tenant_id,
                tito_requests.c.run_id == run_id,
                tito_requests.c.turn_index == turn_index,
                tito_requests.c.status == "pending",
                tito_requests.c.purged_at.is_(None),
            )
            .values(
                status="failed",
                purged_at=now,
                updated_at=now,
                purpose_grant_bindings=None,
            )
        )
        return "scrubbed"


async def purge_tito_turns_for_inactive_grants(
    engine,
    tenant_id: str,
    purpose_consents,
    *,
    grant_id: str | None = None,
    now: datetime | None = None,
    apply: bool = False,
) -> dict:
    """Scrub exact-grant-bound TITO payloads while retaining no-resample tombstones."""
    if grant_id is not None and (not isinstance(grant_id, str) or not grant_id):
        raise ValueError("grant_id must be a non-empty string")
    current = now or datetime.now(timezone.utc)
    if current.tzinfo is None or current.utcoffset() is None:
        raise ValueError("purge time must include a timezone")
    current = current.astimezone(timezone.utc)
    purged_at = current.isoformat()

    async with engine.connect() as connection:
        async with connection.begin():
            await set_tenant_context(connection, tenant_id)
            rows = (
                await connection.execute(
                    select(
                        tito_turns.c.run_id,
                        tito_turns.c.turn_index,
                        tito_turns.c.payload,
                        tito_turns.c.captured_at,
                    ).where(
                        tito_turns.c.tenant_id == tenant_id,
                        tito_turns.c.purged_at.is_(None),
                    )
                )
            ).all()
            pending_requests = (
                await connection.execute(
                    select(
                        tito_requests.c.run_id,
                        tito_requests.c.turn_index,
                        tito_requests.c.purpose_grant_bindings,
                    ).where(
                        tito_requests.c.tenant_id == tenant_id,
                        tito_requests.c.status == "pending",
                        tito_requests.c.purged_at.is_(None),
                    )
                )
            ).all()

    candidates = []
    unbound = 0
    lineage_review = 0
    grant_check_errors = 0
    for row in rows:
        payload = row.payload
        bindings = payload.get("purpose_grant_bindings") if isinstance(payload, dict) else None
        if not isinstance(bindings, list):
            if grant_id is None:
                unbound += 1
            continue
        if grant_id is not None and not any(
            isinstance(item, dict) and item.get("grant_id") == grant_id
            for item in bindings
        ):
            continue
        base_binding_fields = {"purpose", "grant_id", "source_ref", "source_sha256"}
        family_binding_fields = base_binding_fields | {
            "source_family_id", "family_registration_sha256"
        }
        binding_shapes = (
            {frozenset(item) for item in bindings if isinstance(item, dict)}
            if isinstance(bindings, list)
            else set()
        )
        if len(bindings) != len(_TITO_PURPOSES) or binding_shapes not in (
            {frozenset(base_binding_fields)},
            {frozenset(family_binding_fields)},
        ) or any(
            not isinstance(item, dict)
            or item.get("purpose") not in _TITO_PURPOSES
            or not isinstance(item.get("grant_id"), str)
            or not isinstance(item.get("source_ref"), str)
            or not isinstance(item.get("source_sha256"), str)
            or len(item.get("source_sha256", "")) != 64
            for item in bindings
        ):
            lineage_review += 1
            continue
        if binding_shapes == {frozenset(family_binding_fields)} and (
            len({item.get("source_family_id") for item in bindings}) != 1
            or len({item.get("family_registration_sha256") for item in bindings}) != 1
            or any(
                not isinstance(item.get("source_family_id"), str)
                or not isinstance(item.get("family_registration_sha256"), str)
                or len(item.get("family_registration_sha256", "")) != 64
                or any(char not in "0123456789abcdef" for char in item.get("family_registration_sha256", ""))
                for item in bindings
            )
        ):
            lineage_review += 1
            continue
        purposes = [item["purpose"] for item in bindings]
        grant_ids = [item["grant_id"] for item in bindings]
        source_refs = {item["source_ref"] for item in bindings}
        source_digests = {item["source_sha256"] for item in bindings}
        if (
            set(purposes) != _TITO_PURPOSES
            or len(set(grant_ids)) != len(_TITO_PURPOSES)
            or len(source_refs) != 1
            or len(source_digests) != 1
        ):
            lineage_review += 1
            continue

        records = []
        malformed = False
        for item in bindings:
            try:
                record = purpose_consents.get(tenant_id, item["grant_id"])
            except Exception:
                grant_check_errors += 1
                malformed = True
                break
            if (
                record is None
                or record["purpose"] != item["purpose"]
                or record["source_ref"] != item["source_ref"]
                or record["source_sha256"] != item["source_sha256"]
            ):
                malformed = True
                break
            if record["status"] not in {"active", "withdrawn", "expired"}:
                malformed = True
                break
            records.append(record)
        if malformed:
            lineage_review += 1
            continue
        if grant_id is not None and grant_id not in grant_ids:
            continue
        if any(record["status"] in {"withdrawn", "expired"} for record in records):
            candidates.append(row)

    pending_completion_keys = []
    pending_reconcile_candidates = []
    ambiguous_provider_keys = []
    for request in pending_requests:
        bindings = request.purpose_grant_bindings
        if not isinstance(bindings, list):
            lineage_review += 1
            pending_completion_keys.append((request.run_id, request.turn_index))
            continue
        if len(bindings) != len(_TITO_PURPOSES):
            lineage_review += 1
            pending_completion_keys.append((request.run_id, request.turn_index))
            continue
        binding_shapes = {frozenset(binding) for binding in bindings if isinstance(binding, dict)}
        if binding_shapes not in (
            {frozenset(base_binding_fields)},
            {frozenset(family_binding_fields)},
        ) or any(
            not isinstance(binding, dict)
            or not isinstance(binding.get("grant_id"), str)
            or not isinstance(binding.get("purpose"), str)
            or not isinstance(binding.get("source_ref"), str)
            or not binding.get("source_ref")
            or not isinstance(binding.get("source_sha256"), str)
            or len(binding.get("source_sha256", "")) != 64
            or any(char not in "0123456789abcdef" for char in binding.get("source_sha256", ""))
            or not binding.get("grant_id")
            for binding in bindings
        ):
            lineage_review += 1
            pending_completion_keys.append((request.run_id, request.turn_index))
            continue
        if binding_shapes == {frozenset(family_binding_fields)} and (
            len({binding.get("source_family_id") for binding in bindings}) != 1
            or len({binding.get("family_registration_sha256") for binding in bindings}) != 1
            or any(
                not isinstance(binding.get("source_family_id"), str)
                or not binding.get("source_family_id")
                or not isinstance(binding.get("family_registration_sha256"), str)
                or len(binding.get("family_registration_sha256", "")) != 64
                or any(
                    char not in "0123456789abcdef"
                    for char in binding.get("family_registration_sha256", "")
                )
                for binding in bindings
            )
        ):
            lineage_review += 1
            pending_completion_keys.append((request.run_id, request.turn_index))
            continue
        if (
            {binding["purpose"] for binding in bindings} != _TITO_PURPOSES
            or len({binding["grant_id"] for binding in bindings}) != len(_TITO_PURPOSES)
            or len({binding["source_ref"] for binding in bindings}) != 1
            or len({binding["source_sha256"] for binding in bindings}) != 1
        ):
            lineage_review += 1
            pending_completion_keys.append((request.run_id, request.turn_index))
            continue
        if grant_id is not None:
            if any(binding["grant_id"] == grant_id for binding in bindings):
                pending_reconcile_candidates.append((request, bindings))
            continue
        inactive = False
        malformed = False
        for binding in bindings:
            try:
                record = purpose_consents.get(tenant_id, binding["grant_id"])
            except Exception:
                grant_check_errors += 1
                malformed = True
                break
            if (
                record is None
                or record["purpose"] != binding["purpose"]
                or record["source_ref"] != binding["source_ref"]
                or record["source_sha256"] != binding["source_sha256"]
            ):
                malformed = True
                break
            if record["status"] not in {"active", "withdrawn", "expired"}:
                malformed = True
                break
            if record["status"] in {"withdrawn", "expired"}:
                inactive = True
        if malformed:
            lineage_review += 1
            pending_completion_keys.append((request.run_id, request.turn_index))
        elif inactive:
            pending_reconcile_candidates.append((request, bindings))

    if apply:
        for request, bindings in pending_reconcile_candidates:
            outcome = await _reconcile_pending_completion(
                engine,
                tenant_id,
                request.run_id,
                request.turn_index,
                bindings,
                now=purged_at,
            )
            key = (request.run_id, request.turn_index)
            if outcome in {"pending", "review_required"}:
                pending_completion_keys.append(key)
                if outcome == "review_required":
                    lineage_review += 1
            elif outcome == "ambiguous":
                ambiguous_provider_keys.append(key)
    else:
        pending_completion_keys.extend(
            (request.run_id, request.turn_index)
            for request, _bindings in pending_reconcile_candidates
        )

    candidate_keys = sorted((row.run_id, row.turn_index) for row in candidates)
    provider_candidate_count = 0
    if candidates:
        async with engine.connect() as connection:
            async with connection.begin():
                await set_tenant_context(connection, tenant_id)
                for row in candidates:
                    upstream_ids = select(tito_requests.c.upstream_request_id).where(
                        tito_requests.c.tenant_id == tenant_id,
                        tito_requests.c.run_id == row.run_id,
                        tito_requests.c.turn_index == row.turn_index,
                    )
                    provider_rows = await connection.execute(
                        select(tito_provider_calls.c.request_id).where(
                            tito_provider_calls.c.tenant_id == tenant_id,
                            tito_provider_calls.c.request_id.in_(upstream_ids),
                            tito_provider_calls.c.status == "succeeded",
                        )
                    )
                    provider_candidate_count += len(provider_rows.all())

    purged_keys = []
    changed = 0
    provider_payloads_scrubbed = 0
    if apply:
        for row in candidates:
            async with engine.begin() as connection:
                await set_tenant_context(connection, tenant_id)
                current_row = (
                    await connection.execute(
                        select(tito_turns)
                        .where(
                            tito_turns.c.tenant_id == tenant_id,
                            tito_turns.c.run_id == row.run_id,
                            tito_turns.c.turn_index == row.turn_index,
                            tito_turns.c.purged_at.is_(None),
                        )
                        .with_for_update()
                    )
                ).mappings().one_or_none()
                if (
                    current_row is None
                    or current_row["captured_at"] != row.captured_at
                    or current_row["payload"] != row.payload
                ):
                    changed += 1
                    continue
                scrubbed = await connection.execute(
                    update(tito_turns)
                    .where(
                        tito_turns.c.tenant_id == tenant_id,
                        tito_turns.c.run_id == row.run_id,
                        tito_turns.c.turn_index == row.turn_index,
                        tito_turns.c.captured_at == row.captured_at,
                        tito_turns.c.purged_at.is_(None),
                    )
                    .values(payload={}, purged_at=purged_at)
                )
                if scrubbed.rowcount != 1:
                    changed += 1
                    continue
                upstream_ids = select(tito_requests.c.upstream_request_id).where(
                    tito_requests.c.tenant_id == tenant_id,
                    tito_requests.c.run_id == row.run_id,
                    tito_requests.c.turn_index == row.turn_index,
                )
                provider_result = await connection.execute(
                    update(tito_provider_calls)
                    .where(
                        tito_provider_calls.c.tenant_id == tenant_id,
                        tito_provider_calls.c.request_id.in_(upstream_ids),
                        tito_provider_calls.c.status == "succeeded",
                    )
                    .values(status="expired", response_payload=None, updated_at=purged_at)
                )
                provider_payloads_scrubbed += provider_result.rowcount or 0
                await connection.execute(
                    update(tito_requests)
                    .where(
                        tito_requests.c.tenant_id == tenant_id,
                        tito_requests.c.run_id == row.run_id,
                        tito_requests.c.turn_index == row.turn_index,
                        tito_requests.c.purged_at.is_(None),
                    )
                    .values(
                        purged_at=purged_at,
                        updated_at=purged_at,
                        purpose_grant_bindings=None,
                    )
                )
                purged_keys.append((row.run_id, row.turn_index))

    pending_completion_keys = sorted(pending_completion_keys)
    ambiguous_provider_keys = sorted(ambiguous_provider_keys)
    review_required = bool(
        unbound
        or lineage_review
        or grant_check_errors
        or changed
        or pending_completion_keys
        or ambiguous_provider_keys
    )
    return {
        "status": "review_required" if review_required else "complete",
        "tenant_id": tenant_id,
        "grant_id_sha256": (
            sha256(grant_id.encode()).hexdigest() if grant_id is not None else None
        ),
        "candidate_payloads": len(candidates),
        "candidate_keys_sha256": sha256(
            json.dumps(candidate_keys, separators=(",", ":")).encode()
        ).hexdigest(),
        "provider_calls_candidate_count": provider_candidate_count,
        "purged_payloads": len(purged_keys),
        "purged_keys_sha256": sha256(
            json.dumps(sorted(purged_keys), separators=(",", ":")).encode()
        ).hexdigest(),
        "provider_payloads_scrubbed": provider_payloads_scrubbed,
        "unbound_payloads": unbound,
        "lineage_review": lineage_review,
        "grant_check_errors": grant_check_errors,
        "changed_during_purge": changed,
        "pending_completion_count": len(pending_completion_keys),
        "pending_completion_keys_sha256": sha256(
            json.dumps(pending_completion_keys, separators=(",", ":")).encode()
        ).hexdigest(),
        "ambiguous_provider_outcome_count": len(ambiguous_provider_keys),
        "ambiguous_provider_outcome_keys_sha256": sha256(
            json.dumps(ambiguous_provider_keys, separators=(",", ":")).encode()
        ).hexdigest(),
        "mode": "apply" if apply else "dry_run",
        "preserved": [
            "tenant/run/turn primary keys",
            "completion request hash and upstream request identity",
            "provider no-resample metadata",
        ],
    }


async def purge_tito_turns_for_source_family(
    engine,
    tenant_id: str,
    source_family_id: str,
    *,
    now: datetime | None = None,
    apply: bool = True,
) -> dict:
    """Scrub family-bound TITO turns and provider responses on family withdrawal."""
    if not isinstance(source_family_id, str) or not source_family_id:
        raise ValueError("source_family_id must be a non-empty string")
    current = now or datetime.now(timezone.utc)
    if current.tzinfo is None or current.utcoffset() is None:
        raise ValueError("purge time must include a timezone")
    purged_at = current.astimezone(timezone.utc).isoformat()
    async with engine.begin() as connection:
        await set_tenant_context(connection, tenant_id)
        withdrawal = await connection.execute(
            select(source_family_withdrawals.c.source_family_id).where(
                source_family_withdrawals.c.tenant_id == tenant_id,
                source_family_withdrawals.c.source_family_id == source_family_id,
            )
        )
        if withdrawal.scalar_one_or_none() is None:
            raise ValueError(
                "TITO family payload purge requires a durable source-family withdrawal"
            )
        turn_rows = (
            await connection.execute(
                select(tito_turns.c.run_id, tito_turns.c.turn_index, tito_turns.c.payload)
                .where(tito_turns.c.tenant_id == tenant_id, tito_turns.c.purged_at.is_(None))
                .with_for_update()
            )
        ).all()
        request_rows = (
            await connection.execute(
                select(
                    tito_requests.c.run_id,
                    tito_requests.c.turn_index,
                    tito_requests.c.upstream_request_id,
                    tito_requests.c.purpose_grant_bindings,
                    tito_requests.c.purged_at,
                    tito_requests.c.status,
                )
                .where(tito_requests.c.tenant_id == tenant_id)
                .with_for_update()
            )
        ).all()
        turn_candidates = []
        lineage_review = 0
        for row in turn_rows:
            payload = row.payload
            if not isinstance(payload, dict):
                continue
            family_binding = payload.get("source_family_binding")
            bindings = payload.get("purpose_grant_bindings")
            family_ids = {
                item.get("source_family_id")
                for item in bindings
                if isinstance(item, dict) and "source_family_id" in item
            } if isinstance(bindings, list) else set()
            if source_family_id not in family_ids and not (
                isinstance(family_binding, dict)
                and family_binding.get("source_family_id") == source_family_id
            ):
                continue
            if (
                not isinstance(family_binding, dict)
                or family_binding.get("source_family_id") != source_family_id
                or not isinstance(family_binding.get("family_registration_sha256"), str)
                or len(family_binding["family_registration_sha256"]) != 64
                or any(
                    char not in "0123456789abcdef"
                    for char in family_binding["family_registration_sha256"]
                )
            ):
                lineage_review += 1
                continue
            turn_candidates.append(row)

        request_candidates = []
        for row in request_rows:
            bindings = row.purpose_grant_bindings
            if not isinstance(bindings, list) or not any(
                isinstance(item, dict)
                and item.get("source_family_id") == source_family_id
                for item in bindings
            ):
                continue
            expected_fields = {
                "purpose", "grant_id", "source_ref", "source_sha256",
                "source_family_id", "family_registration_sha256",
            }
            if (
                len(bindings) != len(_TITO_PURPOSES)
                or any(not isinstance(item, dict) or set(item) != expected_fields for item in bindings)
                or len({item.get("source_family_id") for item in bindings if isinstance(item, dict)}) != 1
                or len({item.get("family_registration_sha256") for item in bindings if isinstance(item, dict)}) != 1
            ):
                lineage_review += 1
                continue
            request_candidates.append(row)
        request_ids = sorted({row.upstream_request_id for row in request_candidates})
        provider_rows = []
        if request_ids:
            provider_rows = (
                await connection.execute(
                    select(
                        tito_provider_calls.c.request_id,
                        tito_provider_calls.c.status,
                        tito_provider_calls.c.review_disposition,
                    )
                    .where(
                        tito_provider_calls.c.tenant_id == tenant_id,
                        tito_provider_calls.c.request_id.in_(request_ids),
                    )
                    .with_for_update()
                )
            ).all()
        unresolved_provider_ids = {
            row.request_id
            for row in provider_rows
            if row.status in {"dispatching", "ambiguous"}
            or (row.status == "abandoned" and row.review_disposition is None)
        }
        pending_provider = max(
            len(unresolved_provider_ids),
            sum(row.status == "pending" for row in request_candidates),
        )
        ambiguous_provider = sum(row.status == "ambiguous" for row in provider_rows)
        purged_turns = 0
        purged_requests = 0
        scrubbed_provider_responses = 0
        if apply:
            for row in turn_candidates:
                result = await connection.execute(
                    update(tito_turns)
                    .where(
                        tito_turns.c.tenant_id == tenant_id,
                        tito_turns.c.run_id == row.run_id,
                        tito_turns.c.turn_index == row.turn_index,
                        tito_turns.c.purged_at.is_(None),
                    )
                    .values(payload={}, purged_at=purged_at)
                )
                purged_turns += result.rowcount or 0
            if request_candidates:
                result = await connection.execute(
                    update(tito_requests)
                    .where(
                        tito_requests.c.tenant_id == tenant_id,
                        tito_requests.c.upstream_request_id.in_(request_ids),
                        tito_requests.c.purged_at.is_(None),
                    )
                    .values(status="failed", purged_at=purged_at, updated_at=purged_at)
                )
                purged_requests = result.rowcount or 0
            if request_ids:
                result = await connection.execute(
                    update(tito_provider_calls)
                    .where(
                        tito_provider_calls.c.tenant_id == tenant_id,
                        tito_provider_calls.c.request_id.in_(request_ids),
                        tito_provider_calls.c.status == "succeeded",
                    )
                    .values(status="expired", response_payload=None, updated_at=purged_at)
                )
                scrubbed_provider_responses = result.rowcount or 0
                # Prevent a late provider response from being cached after family
                # withdrawal. Preserve the existing operator abandon/review path.
                await connection.execute(
                    update(tito_provider_calls)
                    .where(
                        tito_provider_calls.c.tenant_id == tenant_id,
                        tito_provider_calls.c.request_id.in_(request_ids),
                        tito_provider_calls.c.status.in_(("dispatching", "ambiguous")),
                    )
                    .values(
                        status="ambiguous",
                        response_payload=None,
                        updated_at=purged_at,
                    )
                )

    candidate_keys = sorted((row.run_id, row.turn_index) for row in turn_candidates)
    status = "review_required" if lineage_review or pending_provider or ambiguous_provider else "complete"
    return {
        "status": status,
        "mode": "apply" if apply else "dry_run",
        "candidate_turns": len(turn_candidates),
        "purged_turns": purged_turns,
        "candidate_completions": len(request_candidates),
        "purged_completions": purged_requests,
        "scrubbed_provider_responses": scrubbed_provider_responses,
        "pending_provider_operations": pending_provider,
        "ambiguous_provider_operations": ambiguous_provider,
        "lineage_review": lineage_review,
        "candidate_keys_sha256": sha256(
            json.dumps(candidate_keys, separators=(",", ":")).encode()
        ).hexdigest(),
    }


async def purge_expired_tito_turns(
    engine,
    tenant_id: str,
    retention_days: int,
    *,
    now: datetime | None = None,
    apply: bool = False,
) -> dict:
    """Scrub expired token/output payloads and keep their unique IDs as tombstones."""
    if type(retention_days) is not int or not 1 <= retention_days <= 36500:
        raise ValueError("TITO turn retention must be between 1 and 36500 days")
    current = now or datetime.now(timezone.utc)
    if current.tzinfo is None or current.utcoffset() is None:
        raise ValueError("purge time must include a timezone")
    current = current.astimezone(timezone.utc)
    cutoff = (current - timedelta(days=retention_days)).isoformat()

    async with engine.connect() as connection:
        async with connection.begin():
            await set_tenant_context(connection, tenant_id)
            all_rows = (
                await connection.execute(
                    select(
                        tito_turns.c.run_id,
                        tito_turns.c.turn_index,
                        tito_turns.c.captured_at,
                    ).where(
                        tito_turns.c.tenant_id == tenant_id,
                        tito_turns.c.purged_at.is_(None),
                    )
                )
            ).all()

    rows = []
    invalid_timestamp = []
    for row in all_rows:
        try:
            captured_at = datetime.fromisoformat(row.captured_at)
            if captured_at.tzinfo is None or captured_at.utcoffset() is None:
                raise ValueError("timestamp lacks timezone")
        except (TypeError, ValueError):
            invalid_timestamp.append((row.run_id, row.turn_index))
            continue
        if captured_at.astimezone(timezone.utc) <= current - timedelta(days=retention_days):
            rows.append(row)

    candidate_keys = sorted((row.run_id, row.turn_index) for row in rows)
    provider_calls_candidate_count = 0
    if rows:
        async with engine.connect() as connection:
            await set_tenant_context(connection, tenant_id)
            for row in rows:
                upstream_request_ids = select(tito_requests.c.upstream_request_id).where(
                    tito_requests.c.tenant_id == tenant_id,
                    tito_requests.c.run_id == row.run_id,
                    tito_requests.c.turn_index == row.turn_index,
                )
                linked_calls = await connection.execute(
                    select(tito_provider_calls.c.request_id).where(
                        tito_provider_calls.c.tenant_id == tenant_id,
                        tito_provider_calls.c.request_id.in_(upstream_request_ids),
                        tito_provider_calls.c.status == "succeeded",
                    )
                )
                provider_calls_candidate_count += len(linked_calls.all())
    changed = 0
    purged = 0
    provider_payloads_scrubbed = 0
    purged_keys = []
    purged_at = current.isoformat()
    if apply:
        for row in rows:
            async with engine.begin() as connection:
                await set_tenant_context(connection, tenant_id)
                result = await connection.execute(
                    update(tito_turns)
                    .where(
                        tito_turns.c.tenant_id == tenant_id,
                        tito_turns.c.run_id == row.run_id,
                        tito_turns.c.turn_index == row.turn_index,
                        tito_turns.c.captured_at == row.captured_at,
                        tito_turns.c.purged_at.is_(None),
                    )
                    .values(payload={}, purged_at=purged_at)
                )
                if result.rowcount != 1:
                    changed += 1
                    continue
                upstream_request_ids = select(tito_requests.c.upstream_request_id).where(
                    tito_requests.c.tenant_id == tenant_id,
                    tito_requests.c.run_id == row.run_id,
                    tito_requests.c.turn_index == row.turn_index,
                )
                provider_result = await connection.execute(
                    update(tito_provider_calls)
                    .where(
                        tito_provider_calls.c.tenant_id == tenant_id,
                        tito_provider_calls.c.request_id.in_(upstream_request_ids),
                        tito_provider_calls.c.status == "succeeded",
                    )
                    .values(
                        status="expired",
                        response_payload=None,
                        updated_at=purged_at,
                    )
                )
                provider_payloads_scrubbed += provider_result.rowcount or 0
                await connection.execute(
                    update(tito_requests)
                    .where(
                        tito_requests.c.tenant_id == tenant_id,
                        tito_requests.c.run_id == row.run_id,
                        tito_requests.c.turn_index == row.turn_index,
                        tito_requests.c.purged_at.is_(None),
                    )
                    .values(
                        purged_at=purged_at,
                        updated_at=purged_at,
                        purpose_grant_bindings=None,
                    )
                )
                purged += 1
                purged_keys.append((row.run_id, row.turn_index))

    issue_count = len(invalid_timestamp) + changed
    return {
        "status": "review_required" if issue_count else "complete",
        "tenant_id": tenant_id,
        "retention_days": retention_days,
        "cutoff": cutoff,
        "scanned_expired_candidates": len(rows),
        "provider_calls_candidate_count": provider_calls_candidate_count,
        "candidate_keys_sha256": sha256(
            json.dumps(candidate_keys, separators=(",", ":")).encode()
        ).hexdigest(),
        "purged_payloads": purged,
        "provider_payloads_scrubbed": provider_payloads_scrubbed,
        "purged_keys_sha256": sha256(
            json.dumps(
                sorted(purged_keys),
                separators=(",", ":"),
            ).encode()
        ).hexdigest(),
        "invalid_or_timezone_missing_timestamps": len(invalid_timestamp),
        "changed_during_purge": changed,
        "mode": "apply" if apply else "dry_run",
        "preserved": [
            "tenant/run/turn primary keys",
            "completion request hash and upstream request identity",
            "provider no-resample metadata",
        ],
    }
