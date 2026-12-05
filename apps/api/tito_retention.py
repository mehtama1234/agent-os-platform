"""Tenant-scoped payload expiry for TITO while preserving no-resample intents."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from hashlib import sha256
import json

from sqlalchemy import select, update

from packages.core.database import (
    set_tenant_context,
    tito_provider_calls,
    tito_requests,
    tito_turns,
)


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
                    .values(purged_at=purged_at, updated_at=purged_at)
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
