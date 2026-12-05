"""Canonical source identity and grant checks for learning jobs."""

from datetime import datetime, timezone

from sqlalchemy import Column, PrimaryKeyConstraint, String, Table

from packages.core.database import PilotDatabase, metadata
from packages.plane1_execution.tool_dispatch import digest

training_invalidations = Table(
    "training_invalidations",
    metadata,
    Column("tenant_id", String, nullable=False),
    Column("job_id", String(32), nullable=False),
    Column("source_run_id", String, nullable=False),
    Column("checkpoint_id", String, nullable=True),
    Column("training_grant_id", String(32), nullable=False),
    Column("source_sha256", String(64), nullable=False),
    Column("invalidated_at", String, nullable=False),
    Column("reason", String(32), nullable=False),
    PrimaryKeyConstraint("tenant_id", "job_id", "source_run_id"),
)


def training_source_material(document: dict) -> dict:
    """Fields that influence training, held-out sampling, or source attribution."""
    return {
        "run": document.get("run"),
        "request": document.get("request"),
        "answers": document.get("answers"),
        "proof": document.get("proof"),
        "turns": document.get("turns"),
        "skill_revisions": document.get("skill_revisions"),
    }


def training_source_digest(document: dict) -> str:
    return digest(training_source_material(document))


def training_grant_matches(ledger, tenant_id: str, source: dict) -> bool:
    grant_id = source.get("training_grant_id")
    source_ref = source.get("run_id")
    source_sha256 = source.get("source_sha256")
    if not all(isinstance(value, str) and value for value in (grant_id, source_ref, source_sha256)):
        return False
    grant = ledger.get(tenant_id, grant_id)
    return bool(
        grant
        and grant["status"] == "active"
        and grant["purpose"] == "training"
        and grant["source_ref"] == source_ref
        and grant["source_sha256"] == source_sha256
    )


class TrainingInvalidationStore:
    """Append-only tenant evidence for a derived training artifact invalidation."""

    def __init__(self, url: str):
        self.database = PilotDatabase(url)

    def record(self, tenant_id: str, job: dict, source: dict, reason: str) -> dict:
        checkpoint_id = (job.get("checkpoint") or {}).get("checkpoint_id")
        event = {
            "tenant_id": tenant_id,
            "job_id": job["job_id"],
            "source_run_id": source["run_id"],
            "checkpoint_id": checkpoint_id,
            "training_grant_id": source["training_grant_id"],
            "source_sha256": source["source_sha256"],
            "invalidated_at": datetime.now(timezone.utc).isoformat(),
            "reason": reason,
        }
        with self.database.connect(tenant_id) as connection:
            connection.execute(
                "INSERT INTO training_invalidations "
                "(tenant_id, job_id, source_run_id, checkpoint_id, training_grant_id, "
                "source_sha256, invalidated_at, reason) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?) ON CONFLICT DO NOTHING",
                (
                    event["tenant_id"],
                    event["job_id"],
                    event["source_run_id"],
                    event["checkpoint_id"],
                    event["training_grant_id"],
                    event["source_sha256"],
                    event["invalidated_at"],
                    event["reason"],
                ),
            )
            row = connection.execute(
                "SELECT * FROM training_invalidations "
                "WHERE tenant_id = ? AND job_id = ? AND source_run_id = ?",
                (tenant_id, job["job_id"], source["run_id"]),
            ).fetchone()
        return dict(row._mapping)

    def list_for_job(self, tenant_id: str, job_id: str) -> list[dict]:
        with self.database.connect(tenant_id) as connection:
            rows = connection.execute(
                "SELECT * FROM training_invalidations "
                "WHERE tenant_id = ? AND job_id = ? ORDER BY source_run_id",
                (tenant_id, job_id),
            ).fetchall()
        return [dict(row._mapping) for row in rows]

    def provider_checkpoint_deletion_worklist(self, tenant_id: str) -> dict:
        """Build a minimized, owner-only worklist from immutable invalidations."""
        from collections import defaultdict

        rows_by_checkpoint = defaultdict(lambda: {"jobs": set(), "reasons": set()})
        unresolved_jobs = set()
        with self.database.connect(tenant_id) as connection:
            rows = connection.execute(
                "SELECT job_id, checkpoint_id, reason FROM training_invalidations "
                "WHERE tenant_id = ? ORDER BY checkpoint_id, job_id",
                (tenant_id,),
            ).fetchall()
        for row in rows:
            job_id, checkpoint_id, reason = row
            if not checkpoint_id:
                unresolved_jobs.add(job_id)
                continue
            entry = rows_by_checkpoint[checkpoint_id]
            entry["jobs"].add(job_id)
            entry["reasons"].add(reason)
        return {
            "format": "provider-checkpoint-deletion-worklist/v1",
            "tenant_id": tenant_id,
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "entries": [
                {
                    "artifact_type": "training_checkpoint",
                    "provider": "owner_identifies",
                    "checkpoint_id": checkpoint_id,
                    "affected_job_ids": sorted(entry["jobs"]),
                    "invalidation_reasons": sorted(entry["reasons"]),
                    "external_deletion_status": "not_verified",
                }
                for checkpoint_id, entry in sorted(rows_by_checkpoint.items())
            ],
            "unresolved_checkpoint_job_count": len(unresolved_jobs),
            "external_deletion_verified": False,
        }
