"""Shared append-only start-event helper for withdrawal fanout."""

from datetime import datetime, timezone
from hashlib import sha256
import json
import re
from uuid import uuid4

from sqlalchemy import insert

from packages.core.database import SCHEMA_REVISION, purpose_withdrawal_cleanup_attempts

WITHDRAWAL_CLEANUP_SCHEMA_REVISIONS = frozenset({"b8c5d7a2e641", SCHEMA_REVISION})


def audit_cleanup_attempt_rows(rows) -> dict:
    """Validate restored append-only withdrawal events without exposing IDs."""
    attempts: dict[tuple[str, str], dict] = {}
    invalid: set[tuple[str, str]] = set()
    review: set[tuple[str, str]] = set()
    for row in rows:
        key = (row["tenant_id"], row["attempt_id"])
        event_type = row["event_type"]
        try:
            completed = json.loads(row["completed_components_json"])
            failed = json.loads(row["failed_components_json"])
            lists_valid = cleanup_component_lists_valid(completed, failed)
            event = {
                "tenant_id": row["tenant_id"],
                "attempt_id": row["attempt_id"],
                "target_type": row["target_type"],
                "target_id": row["target_id"],
                "schema_revision": row["schema_revision"],
                "event_type": event_type,
                "status": row["status"],
                "started_at": row["started_at"],
                "completed_at": row["completed_at"],
                "completed_components": completed,
                "failed_components": failed,
            }
            timestamps_valid = cleanup_event_timestamps_valid(event)
            digest = sha256(
                json.dumps(event, sort_keys=True, separators=(",", ":")).encode("utf-8")
            ).hexdigest()
            valid_shape = (
                re.fullmatch(r"[a-f0-9]{32}", row["attempt_id"]) is not None
                and row["target_type"] in {"purpose_grant", "source_family"}
                and isinstance(row["target_id"], str)
                and bool(row["target_id"])
                and row["schema_revision"] in WITHDRAWAL_CLEANUP_SCHEMA_REVISIONS
                and lists_valid
                and timestamps_valid
                and digest == row["result_sha256"]
            )
            valid_shape = valid_shape and (
                (event_type == "started" and row["status"] == "running"
                 and row["completed_at"] is None and completed == [] and failed == [])
                or (event_type == "finished" and row["status"] in {
                    "complete", "review_required", "failed"
                } and row["completed_at"] is not None)
            )
        except (KeyError, TypeError, ValueError):
            valid_shape = False
            event = None
        prior = attempts.get(key)
        if not valid_shape or event_type not in {"started", "finished"}:
            invalid.add(key)
            review.add(key)
            continue
        if prior is None:
            prior = {"start": None, "finish": None}
            attempts[key] = prior
        event_row = event
        slot = "start" if event_type == "started" else "finish"
        if prior[slot] is not None:
            invalid.add(key)
            review.add(key)
        prior[slot] = event_row

    for key, pair in attempts.items():
        start, finish = pair["start"], pair["finish"]
        if start is None or (finish is not None and any(
            finish[field] != start[field]
            for field in ("target_type", "target_id", "schema_revision", "started_at")
        )):
            invalid.add(key)
            review.add(key)
        elif finish is None or finish["status"] != "complete" or finish["failed_components"]:
            review.add(key)

    encoded_review = sorted(f"{tenant}\0{attempt}" for tenant, attempt in review)
    return {
        "attempt_count": len(set(attempts) | invalid),
        "integrity_invalid_count": len(invalid),
        "review_required_count": len(review),
        "review_ids_sha256": sha256("\n".join(encoded_review).encode("utf-8")).hexdigest(),
        "status": "review_required" if review else "clean",
    }


def cleanup_event_timestamps_valid(event: dict) -> bool:
    """Require timezone-aware event times and nonnegative cleanup duration."""
    try:
        started_at = datetime.fromisoformat(event["started_at"])
        if started_at.tzinfo is None or started_at.utcoffset() is None:
            return False
        completed_at_value = event["completed_at"]
        if completed_at_value is None:
            return event["event_type"] == "started"
        completed_at = datetime.fromisoformat(completed_at_value)
        return (
            completed_at.tzinfo is not None
            and completed_at.utcoffset() is not None
            and completed_at >= started_at
        )
    except (KeyError, TypeError, ValueError, OverflowError):
        return False


def cleanup_component_lists_valid(completed: object, failed: object) -> bool:
    """Require bounded, canonical, disjoint component lists in stored events."""
    if not isinstance(completed, list) or not isinstance(failed, list):
        return False
    if any(
        not isinstance(value, str) or not value or len(value) > 64
        for value in completed + failed
    ):
        return False
    return (
        completed == sorted(set(completed))
        and failed == sorted(set(failed))
        and set(completed).isdisjoint(failed)
    )


def _start_event(tenant_id: str, target_type: str, target_id: str) -> dict:
    attempt_id = uuid4().hex
    started_at = datetime.now(timezone.utc).isoformat()
    event = {
        "tenant_id": tenant_id,
        "attempt_id": attempt_id,
        "target_type": target_type,
        "target_id": target_id,
        "schema_revision": SCHEMA_REVISION,
        "event_type": "started",
        "status": "running",
        "started_at": started_at,
        "completed_at": None,
        "completed_components": [],
        "failed_components": [],
    }
    event["result_sha256"] = sha256(
        json.dumps(event, sort_keys=True, separators=(",", ":")).encode("utf-8")
    ).hexdigest()
    return event


def _row(event: dict, *, retention_until: str | None = None, target_scope_sha256: str | None = None) -> dict:
    return {
        **{key: event[key] for key in (
            "tenant_id", "attempt_id", "target_type", "target_id", "schema_revision",
            "status", "started_at", "completed_at", "result_sha256",
        )},
        "event_type": "started",
        "completed_components_json": "[]",
        "failed_components_json": "[]",
        "retention_until": retention_until,
        "target_scope_sha256": target_scope_sha256,
    }


def insert_start_event(connection, tenant_id: str, target_type: str, target_id: str, *, retention_until: str | None = None, target_scope_sha256: str | None = None) -> dict:
    """Insert a start marker inside the caller's sync or async transaction."""
    event = _start_event(tenant_id, target_type, target_id)
    result = connection.execute(insert(purpose_withdrawal_cleanup_attempts).values(**_row(event, retention_until=retention_until, target_scope_sha256=target_scope_sha256)))
    if hasattr(result, "__await__"):
        raise TypeError("async connection requires insert_start_event_async")
    return event


async def insert_start_event_async(
    connection, tenant_id: str, target_type: str, target_id: str, *, retention_until: str | None = None, target_scope_sha256: str | None = None
) -> dict:
    event = _start_event(tenant_id, target_type, target_id)
    await connection.execute(insert(purpose_withdrawal_cleanup_attempts).values(**_row(event, retention_until=retention_until, target_scope_sha256=target_scope_sha256)))
    return event
