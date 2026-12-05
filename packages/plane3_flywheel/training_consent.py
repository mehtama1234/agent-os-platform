"""Canonical source identity and grant checks for learning jobs."""

from datetime import datetime, timezone
import hashlib
import json

import re

from sqlalchemy import Column, PrimaryKeyConstraint, String, Table, UniqueConstraint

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

# This ledger contains operator attestations about provider-side cleanup. It
# deliberately stores digests and bounded labels, never receipt contents or
# credentials. An accepted review means only that a second operator reviewed
# the submitted evidence; provider deletion remains externally unverified.
provider_deletion_evidence = Table(
    "provider_deletion_evidence",
    metadata,
    Column("tenant_id", String, nullable=False),
    Column("event_id", String(32), nullable=False),
    Column("event_type", String(24), nullable=False),
    Column("submission_id", String(32), nullable=True),
    Column("checkpoint_id_sha256", String(64), nullable=True),
    Column("worklist_sha256", String(64), nullable=True),
    Column("provider_code", String(32), nullable=True),
    Column("outcome", String(32), nullable=True),
    Column("evidence_sha256", String(64), nullable=True),
    Column("actor_id", String(128), nullable=False),
    Column("reason_code", String(32), nullable=False),
    Column("recorded_at", String(40), nullable=False),
    PrimaryKeyConstraint("tenant_id", "event_id"),
    UniqueConstraint("tenant_id", "submission_id", name="uq_provider_deletion_evidence_review"),
)


def _is_sha256(value: str) -> bool:
    return isinstance(value, str) and re.fullmatch(r"[0-9a-f]{64}", value) is not None


class ProviderDeletionEvidenceStore:
    """Append owner attestations and distinct-operator evidence reviews."""

    def __init__(self, url: str):
        self.database = PilotDatabase(url)
        self.training_invalidations = TrainingInvalidationStore(url)

    def report(self, tenant_id: str, *, event_id: str, actor_id: str,
               checkpoint_id_sha256: str, worklist_sha256: str,
               provider_code: str, outcome: str, evidence_sha256: str,
               reason_code: str = "owner_attestation") -> dict:
        if not all(_is_sha256(value) for value in
                   (checkpoint_id_sha256, worklist_sha256, evidence_sha256)):
            raise ValueError("checkpoint, worklist, and evidence digests must be lowercase SHA-256")
        if outcome not in {"deleted_reported", "absence_reported", "retained_by_policy", "unable_to_delete"}:
            raise ValueError("unsupported provider deletion outcome")
        worklist = self.training_invalidations.provider_checkpoint_deletion_worklist(tenant_id)
        if worklist_sha256 != worklist["worklist_sha256"]:
            raise ValueError("worklist digest does not match the current tenant invalidation worklist")
        known_checkpoint_digests = {
            hashlib.sha256(entry["checkpoint_id"].encode("utf-8")).hexdigest()
            for entry in worklist["entries"]
        }
        if checkpoint_id_sha256 not in known_checkpoint_digests:
            raise ValueError("checkpoint digest is not present in the current tenant worklist")
        self._append({
            "tenant_id": tenant_id, "event_id": event_id, "event_type": "reported",
            "submission_id": None, "checkpoint_id_sha256": checkpoint_id_sha256,
            "worklist_sha256": worklist_sha256, "provider_code": provider_code,
            "outcome": outcome, "evidence_sha256": evidence_sha256,
            "actor_id": actor_id, "reason_code": reason_code,
            "recorded_at": datetime.now(timezone.utc).isoformat(),
        })
        return {"event_id": event_id, "status": "evidence_submitted", "external_deletion_status": "not_verified"}

    def review(self, tenant_id: str, *, event_id: str, submission_id: str,
               actor_id: str, accepted: bool, reason_code: str) -> dict:
        with self.database.connect(tenant_id) as connection:
            parent = connection.execute(
                "SELECT actor_id, event_type FROM provider_deletion_evidence "
                "WHERE tenant_id = ? AND event_id = ?", (tenant_id, submission_id)
            ).fetchone()
        if parent is None or parent["event_type"] != "reported":
            raise ValueError("review must reference a provider evidence submission in this tenant")
        if parent["actor_id"] == actor_id:
            raise ValueError("provider deletion evidence requires a distinct reviewer")
        with self.database.connect(tenant_id) as connection:
            existing = connection.execute(
                "SELECT 1 FROM provider_deletion_evidence WHERE tenant_id = ? "
                "AND submission_id = ?", (tenant_id, submission_id)
            ).fetchone()
        if existing:
            raise ValueError("provider deletion submission has already been reviewed")
        self._append({
            "tenant_id": tenant_id, "event_id": event_id,
            "event_type": "review_accepted" if accepted else "review_rejected",
            "submission_id": submission_id, "checkpoint_id_sha256": None,
            "worklist_sha256": None, "provider_code": None, "outcome": None,
            "evidence_sha256": None, "actor_id": actor_id, "reason_code": reason_code,
            "recorded_at": datetime.now(timezone.utc).isoformat(),
        })
        return {"event_id": event_id,
                "status": "evidence_reviewed" if accepted else "evidence_review_rejected",
                "external_deletion_status": "not_verified"}

    def get_submission(self, tenant_id: str, submission_id: str) -> dict | None:
        with self.database.connect(tenant_id) as connection:
            row = connection.execute(
                "SELECT event_id, checkpoint_id_sha256, worklist_sha256, provider_code, "
                "outcome, evidence_sha256, actor_id, reason_code, recorded_at "
                "FROM provider_deletion_evidence WHERE tenant_id = ? AND event_id = ? "
                "AND event_type = 'reported'",
                (tenant_id, submission_id),
            ).fetchone()
            if row is None:
                return None
            reviews = connection.execute(
                "SELECT event_type, actor_id, reason_code, recorded_at "
                "FROM provider_deletion_evidence WHERE tenant_id = ? AND submission_id = ? "
                "AND event_type IN ('review_accepted','review_rejected') ORDER BY recorded_at",
                (tenant_id, submission_id),
            ).fetchall()
        return {
            **dict(row._mapping),
            "reviews": [dict(review._mapping) for review in reviews],
            "external_deletion_status": "not_verified",
        }

    def _append(self, event: dict) -> None:
        with self.database.connect(event["tenant_id"]) as connection:
            connection.execute(
                "INSERT INTO provider_deletion_evidence "
                "(tenant_id,event_id,event_type,submission_id,checkpoint_id_sha256,worklist_sha256,"
                "provider_code,outcome,evidence_sha256,actor_id,reason_code,recorded_at) "
                "VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
                tuple(event[key] for key in ("tenant_id", "event_id", "event_type", "submission_id",
                    "checkpoint_id_sha256", "worklist_sha256", "provider_code", "outcome",
                    "evidence_sha256", "actor_id", "reason_code", "recorded_at")),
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
        manifest = {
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
        digest_payload = {
            key: manifest[key]
            for key in (
                "format", "tenant_id", "entries", "unresolved_checkpoint_job_count",
                "external_deletion_verified",
            )
        }
        canonical = json.dumps(
            digest_payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False
        ).encode("utf-8")
        manifest["worklist_sha256"] = hashlib.sha256(canonical).hexdigest()
        return manifest
