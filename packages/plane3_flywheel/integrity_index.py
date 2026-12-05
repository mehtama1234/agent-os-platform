"""Durable immutable snapshots of server-verified trajectory record identity."""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from uuid import uuid4

from sqlalchemy import delete, insert, select

from packages.core.database import (
    set_tenant_context,
    source_family_registrations,
    source_family_withdrawals,
    trajectory_integrity_receipts,
    trajectory_integrity_receipt_tombstones,
)


SCHEMA_VERSION = "trajectory-integrity-receipt.v2"
VERIFIER_VERSION = "trajectory-evidence-verifier.v2"


class IntegrityReceiptConflict(ValueError):
    """Raised when source-family authority changes before receipt persistence."""


# The verifier report is intentionally reduced to metadata. Never persist source text,
# claims, reviewer explanations, prompts, or provider payloads in this index.
SAFE_CHECK_FIELDS = {
    "product",
    "record_id",
    "record_integrity_status",
    "digest_matches",
    "version_matches",
    "record_digest",
    "record_version",
    "source_snapshot_sha256",
    "source_sha256",
    "study_revision",
    "claim_verification_status",
    "sandbox_outcome_status",
    "independent_adjudication_status",
    "reason",
}


def canonical_digest(payload: dict) -> str:
    encoded = json.dumps(payload, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(encoded.encode()).hexdigest()


def manifest_digest(manifest) -> str:
    return canonical_digest(manifest.model_dump(mode="json"))


def receipt_payload(tenant_id: str, manifest, report: dict, checked_at: str) -> dict:
    references_by_product = {ref.product: ref for ref in manifest.evidence}
    checks = []
    for check in report.get("record_integrity_checks", []):
        safe_check = {key: check[key] for key in SAFE_CHECK_FIELDS if key in check}
        reference = references_by_product.get(check.get("product"))
        if reference is not None:
            safe_check["observed_record_digest"] = check.get(
                "record_digest", reference.digest
            )
            safe_check["observed_record_version"] = check.get(
                "record_version", reference.version
            )
        checks.append(safe_check)
    checks.sort(key=lambda item: item.get("product", ""))
    references = [
        {
            "product": ref.product,
            "record_id": ref.record_id,
            "digest": ref.digest,
            "version": ref.version,
            "source_family_id": ref.source_family_id,
        }
        for ref in sorted(manifest.evidence, key=lambda item: item.product)
    ]
    return {
        "schema_version": SCHEMA_VERSION,
        "verifier_version": VERIFIER_VERSION,
        "tenant_id": tenant_id,
        "trajectory_id": manifest.trajectory_id,
        "manifest_sha256": manifest_digest(manifest),
        "source_family_id": manifest.source_family_id,
        "source_family_resolution": report.get("source_family_resolution", {
            "status": "unavailable",
            "member_records_resolved": False,
            "external_provenance_verified": False,
        }),
        "evidence_references": references,
        "record_integrity_checks": checks,
        "evaluation_eligible": False,
        "training_eligible": False,
        "checked_at": checked_at,
    }


class TrajectoryIntegrityIndex:
    def __init__(self, engine):
        self.engine = engine

    async def record(self, tenant_id: str, manifest, report: dict) -> dict:
        if manifest.tenant_id != tenant_id:
            raise PermissionError("integrity receipt tenant must match authenticated tenant")
        if manifest.retention_until.astimezone(timezone.utc) <= datetime.now(timezone.utc):
            raise ValueError("expired trajectories cannot receive integrity receipts")
        checks = report.get("record_integrity_checks", [])
        family_resolution = report.get("source_family_resolution", {})
        if (
            len(checks) != 4
            or {item.get("product") for item in checks}
            != {ref.product for ref in manifest.evidence}
            or any(
                item.get("record_integrity_status") != "matched" for item in checks
            )
            or family_resolution.get("status") != "verified_records_match"
            or family_resolution.get("member_records_resolved") is not True
            or family_resolution.get("external_provenance_verified") is not False
        ):
            raise ValueError(
                "integrity receipts require matched four-product checks and source-family resolution"
            )
        receipt_id = uuid4().hex
        checked_at = datetime.now(timezone.utc).isoformat()
        payload = receipt_payload(tenant_id, manifest, report, checked_at)
        digest = canonical_digest(payload)
        async with self.engine.begin() as connection:
            await set_tenant_context(connection, tenant_id)
            family_resolution = report.get("source_family_resolution", {})
            registration_sha256 = (
                await connection.execute(
                    select(source_family_registrations.c.registration_sha256)
                    .where(
                        source_family_registrations.c.tenant_id == tenant_id,
                        source_family_registrations.c.source_family_id
                        == manifest.source_family_id,
                    )
                    .with_for_update()
                )
            ).scalar_one_or_none()
            withdrawn = (
                await connection.execute(
                    select(source_family_withdrawals.c.source_family_id).where(
                        source_family_withdrawals.c.tenant_id == tenant_id,
                        source_family_withdrawals.c.source_family_id
                        == manifest.source_family_id,
                    )
                )
            ).scalar_one_or_none()
            if (
                registration_sha256 is None
                or registration_sha256
                != family_resolution.get("registration_sha256")
                or withdrawn is not None
            ):
                raise IntegrityReceiptConflict(
                    "source-family registration changed before receipt persistence"
                )
            await connection.execute(
                insert(trajectory_integrity_receipts).values(
                    tenant_id=tenant_id,
                    trajectory_id=manifest.trajectory_id,
                    receipt_id=receipt_id,
                    manifest_sha256=payload["manifest_sha256"],
                    receipt_sha256=digest,
                    schema_version=SCHEMA_VERSION,
                    verifier_version=VERIFIER_VERSION,
                    checked_at=checked_at,
                    retention_until=manifest.retention_until.astimezone(timezone.utc).isoformat(),
                    receipt_json=payload,
                )
            )
        return {"receipt_id": receipt_id, "receipt_sha256": digest, "receipt": payload}

    async def get(self, tenant_id: str, trajectory_id: str, receipt_id: str) -> dict | None:
        async with self.engine.connect() as connection:
            await set_tenant_context(connection, tenant_id)
            row = (
                await connection.execute(
                    select(trajectory_integrity_receipts).where(
                        trajectory_integrity_receipts.c.tenant_id == tenant_id,
                        trajectory_integrity_receipts.c.trajectory_id == trajectory_id,
                        trajectory_integrity_receipts.c.receipt_id == receipt_id,
                    )
                )
            ).mappings().one_or_none()
        if row is None:
            return None
        try:
            retention_until = datetime.fromisoformat(row["retention_until"])
            if retention_until.tzinfo is None or retention_until.utcoffset() is None:
                return None
        except (TypeError, ValueError):
            return None
        if retention_until.astimezone(timezone.utc) <= datetime.now(timezone.utc):
            return None
        payload = row["receipt_json"]
        actual_digest = canonical_digest(payload)
        return {
            "receipt_id": receipt_id,
            "receipt_sha256": row["receipt_sha256"],
            "receipt": payload,
            "receipt_integrity_valid": (
                actual_digest == row["receipt_sha256"]
                and row["manifest_sha256"] == payload.get("manifest_sha256")
                and row["schema_version"] == payload.get("schema_version")
                and row["verifier_version"] == payload.get("verifier_version")
            ),
        }

    async def purge_source_family(self, tenant_id: str, source_family_id: str) -> int:
        """Delete linked receipts after withdrawal; the DB guard writes hash tombstones."""
        async with self.engine.connect() as connection:
            await set_tenant_context(connection, tenant_id)
            withdrawn = (
                await connection.execute(
                    select(source_family_withdrawals.c.source_family_id).where(
                        source_family_withdrawals.c.tenant_id == tenant_id,
                        source_family_withdrawals.c.source_family_id == source_family_id,
                    )
                )
            ).scalar_one_or_none()
            if withdrawn is None:
                raise ValueError("integrity receipt purge requires a withdrawn source family")
            rows = (
                await connection.execute(
                    select(
                        trajectory_integrity_receipts.c.receipt_id,
                        trajectory_integrity_receipts.c.receipt_sha256,
                        trajectory_integrity_receipts.c.receipt_json,
                    ).where(trajectory_integrity_receipts.c.tenant_id == tenant_id)
                )
            ).mappings().all()
        candidates = [
            row for row in rows
            if isinstance(row["receipt_json"], dict)
            and row["receipt_json"].get("source_family_id") == source_family_id
        ]
        purged_ids = []
        for row in candidates:
            async with self.engine.begin() as connection:
                await set_tenant_context(connection, tenant_id)
                result = await connection.execute(
                    delete(trajectory_integrity_receipts).where(
                        trajectory_integrity_receipts.c.tenant_id == tenant_id,
                        trajectory_integrity_receipts.c.receipt_id == row["receipt_id"],
                        trajectory_integrity_receipts.c.receipt_sha256 == row["receipt_sha256"],
                    ).returning(trajectory_integrity_receipts.c.receipt_id)
                )
                if result.scalar_one_or_none() is not None:
                    purged_ids.append(row["receipt_id"])
        if purged_ids:
            async with self.engine.connect() as connection:
                await set_tenant_context(connection, tenant_id)
                tombstones = (
                    await connection.execute(
                        select(trajectory_integrity_receipt_tombstones.c.receipt_id).where(
                            trajectory_integrity_receipt_tombstones.c.tenant_id == tenant_id,
                            trajectory_integrity_receipt_tombstones.c.receipt_id.in_(purged_ids),
                        )
                    )
                ).scalars().all()
            if set(tombstones) != set(purged_ids):
                raise RuntimeError("integrity receipt withdrawal tombstones are incomplete")
        return len(purged_ids)
