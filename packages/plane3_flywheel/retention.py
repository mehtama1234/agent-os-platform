"""Tenant-scoped purge for expired unverified trajectory and split payloads."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from hashlib import sha256
import json

from sqlalchemy import delete, select, update

from packages.core.database import (
    set_tenant_context,
    trajectory_integrity_receipts,
    trajectory_integrity_receipt_tombstones,
    forgeproof_bundles,
    forgeproof_bundle_tombstones,
)
from .split_store import trajectory_splits
from .trajectory_store import trajectory_manifests


def _tombstone_digest(kind: str, tenant_id: str, artifact_id: str, purged_at: str) -> str:
    content = json.dumps(
        {"kind": kind, "tenant_id": tenant_id, "artifact_id": artifact_id, "purged_at": purged_at},
        sort_keys=True,
        separators=(",", ":"),
    )
    return sha256(content.encode()).hexdigest()


async def purge_expired_forgeproof_bundles(
    engine,
    tenant_id: str,
    *,
    now: datetime | None = None,
    retention_days: int | None = None,
    apply: bool = False,
) -> dict:
    """Assign approved legacy deadlines and delete expired bundles to tombstones."""
    current = now or datetime.now(timezone.utc)
    if current.tzinfo is None or current.utcoffset() is None:
        raise ValueError("purge time must include a timezone")
    current = current.astimezone(timezone.utc)
    if retention_days is not None and (type(retention_days) is not int or not 1 <= retention_days <= 36500):
        raise ValueError("ForgeProof retention days must be between 1 and 36500")
    async with engine.connect() as conn:
        await set_tenant_context(conn, tenant_id)
        rows = (
            await conn.execute(
                select(
                    forgeproof_bundles.c.bundle_id,
                    forgeproof_bundles.c.proof_sha256,
                    forgeproof_bundles.c.created_at,
                    forgeproof_bundles.c.retention_until,
                ).where(forgeproof_bundles.c.tenant_id == tenant_id)
            )
        ).all()

    candidates = []
    invalid_deadline = 0
    missing_policy = 0
    deadline_assignments = {}
    for row in rows:
        if row.retention_until is None:
            if retention_days is None:
                missing_policy += 1
                continue
            try:
                created_at = datetime.fromisoformat(row.created_at)
                if created_at.tzinfo is None or created_at.utcoffset() is None:
                    raise ValueError("ForgeProof creation time has no timezone")
                deadline = created_at.astimezone(timezone.utc) + timedelta(days=retention_days)
            except (TypeError, ValueError):
                invalid_deadline += 1
                continue
            deadline_assignments[row.bundle_id] = deadline.isoformat()
        else:
            try:
                deadline = datetime.fromisoformat(row.retention_until)
                if deadline.tzinfo is None or deadline.utcoffset() is None:
                    raise ValueError("ForgeProof deadline has no timezone")
            except (TypeError, ValueError):
                invalid_deadline += 1
                continue
        if deadline.astimezone(timezone.utc) <= current:
            candidates.append({
                "bundle_id": row.bundle_id,
                "proof_sha256": row.proof_sha256,
                "retention_until": deadline_assignments.get(
                    row.bundle_id, row.retention_until
                ),
            })

    purged_ids = []
    changed = 0
    assigned_count = 0
    assignment_failed = set()
    if apply:
        for bundle_id, deadline in deadline_assignments.items():
            async with engine.begin() as conn:
                await set_tenant_context(conn, tenant_id)
                assigned = await conn.execute(
                    update(forgeproof_bundles)
                    .where(
                        forgeproof_bundles.c.tenant_id == tenant_id,
                        forgeproof_bundles.c.bundle_id == bundle_id,
                        forgeproof_bundles.c.retention_until.is_(None),
                    )
                    .values(retention_until=deadline)
                )
                if assigned.rowcount != 1:
                    changed += 1
                    assignment_failed.add(bundle_id)
                else:
                    assigned_count += 1
        for row in candidates:
            if row["bundle_id"] in assignment_failed:
                continue
            async with engine.begin() as conn:
                await set_tenant_context(conn, tenant_id)
                deleted = await conn.execute(
                    delete(forgeproof_bundles)
                    .where(
                        forgeproof_bundles.c.tenant_id == tenant_id,
                        forgeproof_bundles.c.bundle_id == row["bundle_id"],
                        forgeproof_bundles.c.proof_sha256 == row["proof_sha256"],
                        forgeproof_bundles.c.retention_until == row["retention_until"],
                    )
                    .returning(forgeproof_bundles.c.bundle_id)
                )
                if deleted.scalar_one_or_none() is None:
                    changed += 1
                else:
                    purged_ids.append(row["bundle_id"])

    async with engine.connect() as conn:
        await set_tenant_context(conn, tenant_id)
        tombstones = (
            await conn.execute(
                select(forgeproof_bundle_tombstones.c.bundle_id).where(
                    forgeproof_bundle_tombstones.c.tenant_id == tenant_id,
                    forgeproof_bundle_tombstones.c.bundle_id.in_(purged_ids),
                )
            )
        ).scalars().all() if purged_ids else []

    missing_tombstones = len(set(purged_ids) - set(tombstones))
    return {
        "status": "review_required"
        if invalid_deadline or missing_policy or changed or missing_tombstones
        else "complete",
        "tenant_id": tenant_id,
        "mode": "apply" if apply else "dry_run",
        "scanned": len(rows),
        "expired_candidates": len(candidates),
        "legacy_deadlines_to_assign": len(deadline_assignments),
        "legacy_deadline_assignment_ids_sha256": sha256(
            json.dumps(sorted(deadline_assignments)).encode()
        ).hexdigest(),
        "legacy_deadlines_assigned": (
            assigned_count
        ),
        "purged": len(purged_ids),
        "candidate_bundle_ids_sha256": sha256(
            json.dumps(sorted(row["bundle_id"] for row in candidates)).encode()
        ).hexdigest(),
        "purged_bundle_ids_sha256": sha256(
            json.dumps(sorted(purged_ids)).encode()
        ).hexdigest(),
        "invalid_or_missing_deadline": invalid_deadline + missing_policy,
        "changed_during_purge": changed,
        "missing_tombstones": missing_tombstones,
    }


async def purge_expired_integrity_receipts(
    engine, tenant_id: str, *, now: datetime | None = None, apply: bool = False
) -> dict:
    """Delete only expired immutable receipts; the DB trigger records hash tombstones."""
    current = now or datetime.now(timezone.utc)
    if current.tzinfo is None or current.utcoffset() is None:
        raise ValueError("purge time must include a timezone")
    current = current.astimezone(timezone.utc)
    async with engine.connect() as conn:
        await set_tenant_context(conn, tenant_id)
        rows = (
            await conn.execute(
                select(
                    trajectory_integrity_receipts.c.receipt_id,
                    trajectory_integrity_receipts.c.receipt_sha256,
                    trajectory_integrity_receipts.c.retention_until,
                ).where(trajectory_integrity_receipts.c.tenant_id == tenant_id)
            )
        ).all()

    candidates = []
    invalid_deadline = 0
    for row in rows:
        try:
            deadline = datetime.fromisoformat(row.retention_until)
            if deadline.tzinfo is None or deadline.utcoffset() is None:
                raise ValueError("receipt deadline lacks timezone")
        except (TypeError, ValueError):
            invalid_deadline += 1
            continue
        if deadline.astimezone(timezone.utc) <= current:
            candidates.append(row)

    purged_ids = []
    changed = 0
    if apply:
        for row in candidates:
            async with engine.begin() as conn:
                await set_tenant_context(conn, tenant_id)
                deleted = await conn.execute(
                    delete(trajectory_integrity_receipts)
                    .where(
                        trajectory_integrity_receipts.c.tenant_id == tenant_id,
                        trajectory_integrity_receipts.c.receipt_id == row.receipt_id,
                        trajectory_integrity_receipts.c.receipt_sha256
                        == row.receipt_sha256,
                        trajectory_integrity_receipts.c.retention_until
                        == row.retention_until,
                    )
                    .returning(trajectory_integrity_receipts.c.receipt_id)
                )
                receipt_id = deleted.scalar_one_or_none()
                if receipt_id is None:
                    changed += 1
                else:
                    purged_ids.append(receipt_id)

    async with engine.connect() as conn:
        await set_tenant_context(conn, tenant_id)
        tombstones = (
            await conn.execute(
                select(trajectory_integrity_receipt_tombstones.c.receipt_id).where(
                    trajectory_integrity_receipt_tombstones.c.tenant_id == tenant_id,
                    trajectory_integrity_receipt_tombstones.c.receipt_id.in_(purged_ids),
                )
            )
        ).scalars().all() if purged_ids else []

    missing_tombstones = len(set(purged_ids) - set(tombstones))
    return {
        "status": "review_required"
        if invalid_deadline or changed or missing_tombstones
        else "complete",
        "tenant_id": tenant_id,
        "mode": "apply" if apply else "dry_run",
        "scanned": len(rows),
        "expired_candidates": len(candidates),
        "purged": len(purged_ids),
        "candidate_receipt_ids_sha256": sha256(
            json.dumps(sorted(row.receipt_id for row in candidates)).encode()
        ).hexdigest(),
        "purged_receipt_ids_sha256": sha256(
            json.dumps(sorted(purged_ids)).encode()
        ).hexdigest(),
        "invalid_or_missing_deadline": invalid_deadline,
        "changed_during_purge": changed,
        "missing_tombstones": missing_tombstones,
    }


async def purge_expired_trajectory_artifacts(
    engine, tenant_id: str, *, now: datetime | None = None, apply: bool = False
) -> dict:
    """Scrub expired manifest/split payloads and retain opaque no-reuse tombstones."""
    current = now or datetime.now(timezone.utc)
    if current.tzinfo is None or current.utcoffset() is None:
        raise ValueError("purge time must include a timezone")
    current = current.astimezone(timezone.utc)

    async with engine.connect() as conn:
        await set_tenant_context(conn, tenant_id)
        manifest_rows = (
            await conn.execute(
                select(
                    trajectory_manifests.c.trajectory_id,
                    trajectory_manifests.c.manifest_sha256,
                    trajectory_manifests.c.manifest_json,
                    trajectory_manifests.c.purged_at,
                ).where(trajectory_manifests.c.tenant_id == tenant_id)
            )
        ).all()

    manifest_candidates: dict[str, str] = {}
    invalid_deadline = 0
    expired_count = 0
    for row in manifest_rows:
        if row.purged_at is not None:
            continue
        document = row.manifest_json
        try:
            deadline = datetime.fromisoformat(document.get("retention_until"))
            if deadline.tzinfo is None or deadline.utcoffset() is None:
                raise ValueError("retention deadline lacks timezone")
        except (AttributeError, TypeError, ValueError):
            invalid_deadline += 1
            continue
        if deadline.astimezone(timezone.utc) <= current:
            manifest_candidates[row.trajectory_id] = row.manifest_sha256
            expired_count += 1

    split_rows = []
    if manifest_candidates:
        async with engine.connect() as conn:
            await set_tenant_context(conn, tenant_id)
            split_rows = (
                await conn.execute(
                    select(
                        trajectory_splits.c.split_id,
                        trajectory_splits.c.manifest_sha256,
                        trajectory_splits.c.split_json,
                        trajectory_splits.c.purged_at,
                    ).where(trajectory_splits.c.tenant_id == tenant_id)
                )
            ).all()

    split_candidates: dict[str, str] = {}
    invalid_split = 0
    expired_ids = set(manifest_candidates)
    for row in split_rows:
        if row.purged_at is not None:
            continue
        try:
            train_ids = row.split_json["train_trajectory_ids"]
            holdout_ids = row.split_json["holdout_trajectory_ids"]
            if not isinstance(train_ids, list) or not isinstance(holdout_ids, list):
                raise ValueError("split trajectory IDs are malformed")
        except (KeyError, TypeError, ValueError):
            invalid_split += 1
            continue
        if expired_ids.intersection(train_ids + holdout_ids):
            split_candidates[row.split_id] = row.manifest_sha256

    purged_at = current.isoformat()
    deleted_manifests: list[str] = []
    deleted_splits: list[str] = []
    changed = 0
    if apply:
        for trajectory_id, previous_digest in manifest_candidates.items():
            async with engine.begin() as conn:
                await set_tenant_context(conn, tenant_id)
                result = await conn.execute(
                    update(trajectory_manifests)
                    .where(
                        trajectory_manifests.c.tenant_id == tenant_id,
                        trajectory_manifests.c.trajectory_id == trajectory_id,
                        trajectory_manifests.c.manifest_sha256 == previous_digest,
                        trajectory_manifests.c.purged_at.is_(None),
                    )
                    .values(
                        manifest_json={},
                        manifest_sha256=_tombstone_digest(
                            "trajectory", tenant_id, trajectory_id, purged_at
                        ),
                        purged_at=purged_at,
                    )
                    .returning(trajectory_manifests.c.trajectory_id)
                )
                if result.scalar_one_or_none() is not None:
                    deleted_manifests.append(trajectory_id)
                else:
                    changed += 1
        for split_id, previous_digest in split_candidates.items():
            async with engine.begin() as conn:
                await set_tenant_context(conn, tenant_id)
                result = await conn.execute(
                    update(trajectory_splits)
                    .where(
                        trajectory_splits.c.tenant_id == tenant_id,
                        trajectory_splits.c.split_id == split_id,
                        trajectory_splits.c.manifest_sha256 == previous_digest,
                        trajectory_splits.c.purged_at.is_(None),
                    )
                    .values(
                        split_json={},
                        manifest_sha256=_tombstone_digest(
                            "split", tenant_id, split_id, purged_at
                        ),
                        purged_at=purged_at,
                    )
                    .returning(trajectory_splits.c.split_id)
                )
                if result.scalar_one_or_none() is not None:
                    deleted_splits.append(split_id)
                else:
                    changed += 1

    review_required = bool(invalid_deadline or invalid_split or changed)
    return {
        "status": "review_required" if review_required else "complete",
        "tenant_id": tenant_id,
        "scanned_trajectories": len(manifest_rows),
        "expired_trajectory_candidates": expired_count,
        "candidate_trajectory_ids_sha256": sha256(
            json.dumps(sorted(manifest_candidates), separators=(",", ":")).encode()
        ).hexdigest(),
        "purged_trajectories": len(deleted_manifests),
        "purged_trajectory_ids_sha256": sha256(
            json.dumps(sorted(deleted_manifests), separators=(",", ":")).encode()
        ).hexdigest(),
        "dependent_split_candidates": len(split_candidates),
        "purged_splits": len(deleted_splits),
        "purged_split_ids_sha256": sha256(
            json.dumps(sorted(deleted_splits), separators=(",", ":")).encode()
        ).hexdigest(),
        "invalid_or_missing_deadline": invalid_deadline,
        "invalid_or_missing_split_lineage": invalid_split,
        "changed_during_purge": changed,
        "mode": "apply" if apply else "dry_run",
    }
