import json
from hashlib import sha256

from packages.core.database import SCHEMA_REVISION
from packages.plane3_flywheel.withdrawal_cleanup import audit_cleanup_attempt_rows


def _event(event_type: str, *, status: str, completed_at: str | None,
           completed: list[str] | None = None, failed: list[str] | None = None) -> dict:
    event = {
        "tenant_id": "tenant-a",
        "attempt_id": "a" * 32,
        "event_type": event_type,
        "target_type": "purpose_grant",
        "target_id": "grant-a",
        "schema_revision": SCHEMA_REVISION,
        "status": status,
        "started_at": "2026-12-07T00:00:00+00:00",
        "completed_at": completed_at,
        "completed_components": completed or [],
        "failed_components": failed or [],
    }
    event["result_sha256"] = sha256(
        json.dumps(event, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()
    return {
        **event,
        "completed_components_json": json.dumps(event["completed_components"]),
        "failed_components_json": json.dumps(event["failed_components"]),
    }


def test_restore_accepts_complete_cleanup_attempt():
    rows = [
        _event("started", status="running", completed_at=None),
        _event("finished", status="complete", completed_at="2026-12-07T00:01:00+00:00",
               completed=["local_purge"]),
    ]

    report = audit_cleanup_attempt_rows(rows)

    assert report["attempt_count"] == 1
    assert report["integrity_invalid_count"] == 0
    assert report["review_required_count"] == 0
    assert report["status"] == "clean"


def test_restore_holds_interrupted_failed_and_tampered_cleanup_attempts():
    interrupted = _event("started", status="running", completed_at=None)
    failed = "b" * 32
    failed_started = _event("started", status="running", completed_at=None)
    failed_finished = _event("finished", status="failed", completed_at="2026-12-07T00:02:00+00:00",
                             failed=["provider_copy"])
    failed_started["attempt_id"] = failed
    failed_finished["attempt_id"] = failed
    for row in (failed_started, failed_finished):
        event = {key: row[key] for key in (
            "tenant_id", "attempt_id", "target_type", "target_id", "schema_revision",
            "event_type", "status", "started_at", "completed_at",
        )}
        event["completed_components"] = json.loads(row["completed_components_json"])
        event["failed_components"] = json.loads(row["failed_components_json"])
        row["result_sha256"] = sha256(
            json.dumps(event, sort_keys=True, separators=(",", ":")).encode()
        ).hexdigest()
    tampered = _event("started", status="running", completed_at=None)
    tampered["attempt_id"] = "c" * 32
    tampered["target_id"] = "altered-grant"

    report = audit_cleanup_attempt_rows([interrupted, failed_started, failed_finished, tampered])

    assert report["attempt_count"] == 3
    assert report["integrity_invalid_count"] == 1
    assert report["review_required_count"] == 3
    assert report["status"] == "review_required"
