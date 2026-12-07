"""Validation for digest-only tombstones of derived training jobs."""

from datetime import datetime


def _is_sha256(value) -> bool:
    return (
        isinstance(value, str)
        and len(value) == 64
        and all(char in "0123456789abcdef" for char in value)
    )


def _has_timezone(value) -> bool:
    if not isinstance(value, str):
        return False
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except (AttributeError, TypeError, ValueError):
        return False
    return parsed.tzinfo is not None and parsed.utcoffset() is not None


def valid_training_job_tombstone(
    document, *, tenant_id: str | None = None, job_id: str | None = None
) -> bool:
    """Accept only complete tombstones with no raw job or checkpoint payload."""
    if not isinstance(document, dict):
        return False
    allowed_fields = {
        "job_id",
        "tenant_id",
        "status",
        "availability",
        "checkpoint",
        "payload_purged",
        "payload_purged_at",
        "purge_reason_code",
        "source_bindings_sha256",
        "checkpoint_sha256",
        "release_artifacts_scrubbed_at",
        "release_cleanup_version",
        "application_payload_erased",
        "external_checkpoint_deletion",
        "holdout",
        "vaultops_evaluation",
    }
    current_job_id = document.get("job_id")
    reason = document.get("purge_reason_code")
    checkpoint_sha256 = document.get("checkpoint_sha256")
    if (
        set(document) - allowed_fields
        or "checkpoint" not in document
        or "checkpoint_sha256" not in document
        or type(document.get("payload_purged")) is not bool
        or document["payload_purged"] is not True
        or document.get("status") != "revoked"
        or document.get("availability") != "revoked"
        or document.get("checkpoint") is not None
        or document.get("application_payload_erased") is not True
        or document.get("external_checkpoint_deletion") != "not_verified"
        or not isinstance(current_job_id, str)
        or not current_job_id
        or (job_id is not None and current_job_id != job_id)
        or not isinstance(document.get("tenant_id"), str)
        or not document["tenant_id"]
        or (tenant_id is not None and document["tenant_id"] != tenant_id)
        or not _has_timezone(document.get("payload_purged_at"))
        or not isinstance(reason, str)
        or not reason
        or len(reason) > 32
        or not _is_sha256(document.get("source_bindings_sha256"))
        or (
            checkpoint_sha256 is not None
            and not _is_sha256(checkpoint_sha256)
        )
    ):
        return False

    cleanup_version = document.get("release_cleanup_version")
    if cleanup_version is not None and (
        type(cleanup_version) is not int or cleanup_version != 1
    ):
        return False
    cleanup_at = document.get("release_artifacts_scrubbed_at")
    if cleanup_at is not None and not _has_timezone(cleanup_at):
        return False
    if cleanup_version == 1 and cleanup_at is None:
        return False

    for field in ("holdout", "vaultops_evaluation"):
        value = document.get(field)
        if value is None:
            continue
        if (
            not isinstance(value, dict)
            or set(value) != {"candidate_checkpoint"}
            or not isinstance(value.get("candidate_checkpoint"), str)
            or not value["candidate_checkpoint"].startswith("sha256:")
            or not _is_sha256(value["candidate_checkpoint"][7:])
        ):
            return False
    return True
