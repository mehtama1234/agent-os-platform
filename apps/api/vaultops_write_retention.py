"""Owner-run retention for terminal VaultOps recovery-attempt telemetry."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
import hashlib
import json
import math

from sqlalchemy import text

from packages.core.database import set_tenant_context


TERMINAL_INTENT_STATUSES = frozenset(
    {"confirmed", "failed", "blocked_expired", "blocked_cap_exceeded"}
)


def _parse_timestamp(value: object) -> datetime | None:
    if not isinstance(value, str):
        return None
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        return None
    return parsed.astimezone(timezone.utc)


def _ids_digest(intent_ids: list[str]) -> str:
    return hashlib.sha256(
        json.dumps(sorted(intent_ids), separators=(",", ":")).encode("utf-8")
    ).hexdigest()


async def purge_vaultops_recovery_attempts(
    engine,
    tenant_id: str,
    *,
    retention_days: int,
    apply: bool = False,
    now: datetime | None = None,
) -> dict:
    """Purge old recovery telemetry only when its intent is terminal and lease ended."""
    if type(retention_days) is not int or not 1 <= retention_days <= 36500:
        return {"status": "review_required", "error": "invalid_retention_days"}
    if not isinstance(tenant_id, str) or not tenant_id.strip():
        return {"status": "review_required", "error": "invalid_tenant"}
    instant = now or datetime.now(timezone.utc)
    if instant.tzinfo is None or instant.utcoffset() is None:
        return {"status": "review_required", "error": "invalid_current_time"}
    instant = instant.astimezone(timezone.utc)
    cutoff = instant - timedelta(days=retention_days)
    postgres = engine.dialect.name == "postgresql"
    lock = " FOR UPDATE OF a, i" if postgres else ""
    status_expr = (
        "CAST(i.payload_json AS JSONB) ->> 'status'"
        if postgres
        else "CASE WHEN json_valid(i.payload_json) THEN "
        "json_extract(i.payload_json, '$.status') ELSE NULL END"
    )
    query = text(
        "SELECT a.intent_id, a.lease_expires_at, a.last_attempt_finished_at, "
        "a.last_outcome, i.payload_json "
        "FROM vaultops_recovery_attempts AS a "
        "JOIN vaultops_intents AS i ON i.tenant_id = a.tenant_id "
        "AND i.intent_id = a.intent_id "
        "WHERE a.tenant_id = :tenant_id" + lock
    )
    orphan_query = text(
        "SELECT COUNT(*) FROM vaultops_recovery_attempts AS a "
        "LEFT JOIN vaultops_intents AS i ON i.tenant_id = a.tenant_id "
        "AND i.intent_id = a.intent_id "
        "WHERE a.tenant_id = :tenant_id AND i.intent_id IS NULL"
    )
    delete_query = text(
        "DELETE FROM vaultops_recovery_attempts WHERE tenant_id = :tenant_id "
        "AND intent_id = :intent_id AND lease_expires_at <= :now_epoch "
        "AND last_attempt_finished_at = :last_attempt_finished_at AND EXISTS ("
        "SELECT 1 FROM vaultops_intents AS i "
        "WHERE i.tenant_id = vaultops_recovery_attempts.tenant_id "
        "AND i.intent_id = vaultops_recovery_attempts.intent_id "
        f"AND vaultops_recovery_attempts.last_outcome = {status_expr} "
        f"AND {status_expr} IN ('confirmed', 'failed', 'blocked_expired', 'blocked_cap_exceeded'))"
    )
    candidates: list[tuple[str, float, str]] = []
    review_required = 0
    orphan_count = 0
    deleted = 0
    async with engine.connect() as connection:
        async with connection.begin():
            await set_tenant_context(connection, tenant_id)
            orphan_count = int(
                (await connection.execute(orphan_query, {"tenant_id": tenant_id})).scalar_one()
            )
            review_required += orphan_count
            rows = (await connection.execute(query, {"tenant_id": tenant_id})).mappings().all()
            for row in rows:
                try:
                    payload = row["payload_json"]
                    if isinstance(payload, str):
                        payload = json.loads(payload)
                    status = payload.get("status") if isinstance(payload, dict) else None
                except (TypeError, json.JSONDecodeError):
                    status = None
                lease_expires_at = row["lease_expires_at"]
                finished_at = _parse_timestamp(row["last_attempt_finished_at"])
                if (
                    not isinstance(lease_expires_at, (int, float))
                    or isinstance(lease_expires_at, bool)
                    or not math.isfinite(float(lease_expires_at))
                    or not isinstance(status, str)
                    or not isinstance(row["intent_id"], str)
                ):
                    review_required += 1
                    continue
                if status not in TERMINAL_INTENT_STATUSES:
                    review_required += 1
                    continue
                if float(lease_expires_at) > instant.timestamp():
                    review_required += 1
                    continue
                if row["last_outcome"] != status:
                    review_required += 1
                    continue
                if finished_at is None or finished_at > instant:
                    review_required += 1
                    continue
                if finished_at > cutoff:
                    continue
                candidates.append(
                    (row["intent_id"], float(lease_expires_at), row["last_attempt_finished_at"])
                )
            if apply:
                for intent_id, lease_expires_at, finished_at in candidates:
                    result = await connection.execute(
                        delete_query,
                        {
                            "tenant_id": tenant_id,
                            "intent_id": intent_id,
                            "now_epoch": instant.timestamp(),
                            "last_attempt_finished_at": finished_at,
                        },
                    )
                    deleted += max(result.rowcount, 0)
    changed_during_purge = max(len(candidates) - deleted, 0) if apply else 0
    return {
        "status": "review_required" if review_required or changed_during_purge else "complete",
        "mode": "apply" if apply else "dry_run",
        "tenant_id": tenant_id,
        "retention_days": retention_days,
        "cutoff": cutoff.isoformat(),
        "candidate_count": len(candidates),
        "candidate_intent_ids_sha256": _ids_digest([item[0] for item in candidates]),
        "deleted_count": deleted,
        "delete_parity": deleted == len(candidates) if apply else None,
        "changed_during_purge": changed_during_purge,
        "review_required_count": review_required,
        "orphan_attempt_count": orphan_count,
        "scope": "expired recovery-attempt telemetry for terminal VaultOps intents only",
        "excluded_scope": [
            "VaultOps intent payloads and idempotency records",
            "charge-cap counters",
            "pending or operator-review recovery attempts",
            "provider, backup, log, and export copies",
        ],
    }
