"""Tenant-scoped, immutable references to sealed VaultOps adjudications."""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone

from sqlalchemy import (
    Column,
    ForeignKeyConstraint,
    JSON,
    PrimaryKeyConstraint,
    String,
    Table,
    delete,
    insert,
    select,
)
from sqlalchemy.exc import IntegrityError

from packages.core.database import (
    Conflict,
    metadata,
    records,
    set_tenant_context,
    source_family_registrations,
    source_family_withdrawals,
)


vaultops_adjudication_receipts = Table(
    "vaultops_adjudication_receipts",
    metadata,
    Column("tenant_id", String, nullable=False),
    Column("study_id", String(32), nullable=False),
    Column("case_id", String(64), nullable=False),
    Column("study_key", String, nullable=False),
    Column("receipt_sha256", String(64), nullable=False),
    Column("receipt_json", JSON, nullable=False),
    Column("created_at", String, nullable=False),
    ForeignKeyConstraint(
        ["tenant_id", "study_key"],
        [records.c.tenant, records.c.id],
        ondelete="CASCADE",
    ),
    PrimaryKeyConstraint("tenant_id", "study_id", "case_id"),
)

vaultops_adjudication_tombstones = Table(
    "vaultops_adjudication_tombstones",
    metadata,
    Column("tenant_id", String, nullable=False),
    Column("study_id", String(32), nullable=False),
    Column("case_id", String(64), nullable=False),
    Column("receipt_sha256", String(64), nullable=False),
    Column("source_family_id", String(256), nullable=False),
    Column("receipt_version", String(128), nullable=False),
    Column("purge_reason", String(32), nullable=False),
    Column("purged_at", String, nullable=False),
    PrimaryKeyConstraint("tenant_id", "study_id", "case_id"),
)


def canonical_json(value: dict) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def receipt_digest(value: dict) -> str:
    return hashlib.sha256(canonical_json(value).encode("utf-8")).hexdigest()


class VaultOpsReceiptStore:
    """Stores server-issued receipt digests and opaque adjudication metadata."""

    def __init__(self, engine):
        self.engine = engine

    async def issue(self, tenant_id: str, study_id: str, case_id: str, payload: dict) -> dict:
        study_key = f"blind-study-{study_id}"
        if (
            payload.get("tenant_id") != tenant_id
            or payload.get("study_id") != study_id
            or payload.get("case_id") != case_id
        ):
            raise PermissionError("receipt tenant, study, and case must match the authenticated source")
        receipt_id = f"{study_id}/{case_id}"
        checksum = receipt_digest(payload)
        values = {
            "tenant_id": tenant_id,
            "study_id": study_id,
            "case_id": case_id,
            "study_key": study_key,
            "receipt_sha256": checksum,
            "receipt_json": payload,
            "created_at": datetime.now(timezone.utc).isoformat(),
        }
        try:
            async with self.engine.begin() as connection:
                await set_tenant_context(connection, tenant_id)
                source_family_id = payload.get("source_family_id")
                await connection.execute(
                    select(source_family_registrations.c.registration_sha256)
                    .where(
                        source_family_registrations.c.tenant_id == tenant_id,
                        source_family_registrations.c.source_family_id == source_family_id,
                    ).with_for_update()
                )
                withdrawn = await connection.execute(
                    select(source_family_withdrawals.c.withdrawal_sha256).where(
                        source_family_withdrawals.c.tenant_id == tenant_id,
                        source_family_withdrawals.c.source_family_id == source_family_id,
                    )
                )
                if withdrawn.first() is not None:
                    raise PermissionError("source family has been withdrawn")
                existing = await connection.execute(
                    select(
                        vaultops_adjudication_receipts.c.receipt_sha256,
                        vaultops_adjudication_receipts.c.receipt_json,
                    ).where(
                        vaultops_adjudication_receipts.c.tenant_id == tenant_id,
                        vaultops_adjudication_receipts.c.study_id == study_id,
                        vaultops_adjudication_receipts.c.case_id == case_id,
                    )
                )
                row = existing.mappings().one_or_none()
                tombstone = await connection.execute(
                    select(vaultops_adjudication_tombstones.c.study_id).where(
                        vaultops_adjudication_tombstones.c.tenant_id == tenant_id,
                        vaultops_adjudication_tombstones.c.study_id == study_id,
                        vaultops_adjudication_tombstones.c.case_id == case_id,
                    )
                )
                if tombstone.first() is not None:
                    raise Conflict("a purged VaultOps receipt cannot be reissued")
                if row is not None:
                    if row["receipt_sha256"] != checksum or row["receipt_json"] != payload:
                        raise Conflict("sealed adjudication receipt is immutable")
                else:
                    await connection.execute(insert(vaultops_adjudication_receipts).values(**values))
        except IntegrityError as exc:
            existing = await self.get(tenant_id, study_id, case_id)
            if existing is None or existing["receipt_sha256"] != checksum:
                raise Conflict("adjudication receipt already exists") from exc
        return {
            "record_id": receipt_id,
            "digest": checksum,
            "version": payload["receipt_version"],
            "source_family_id": payload["source_family_id"],
        }

    async def get(self, tenant_id: str, study_id: str, case_id: str) -> dict | None:
        async with self.engine.connect() as connection:
            await set_tenant_context(connection, tenant_id)
            result = await connection.execute(
                select(
                    vaultops_adjudication_receipts.c.receipt_sha256,
                    vaultops_adjudication_receipts.c.receipt_json,
                    vaultops_adjudication_receipts.c.created_at,
                ).where(
                    vaultops_adjudication_receipts.c.tenant_id == tenant_id,
                    vaultops_adjudication_receipts.c.study_id == study_id,
                    vaultops_adjudication_receipts.c.case_id == case_id,
                )
            )
            row = result.mappings().one_or_none()
            if row is None:
                return None
            return {
                "receipt_sha256": row["receipt_sha256"],
                "receipt": row["receipt_json"],
                "created_at": row["created_at"],
            }

    async def list_for_study(self, tenant_id: str, study_id: str) -> dict[str, dict]:
        async with self.engine.connect() as connection:
            await set_tenant_context(connection, tenant_id)
            rows = await connection.execute(
                select(
                    vaultops_adjudication_receipts.c.case_id,
                    vaultops_adjudication_receipts.c.receipt_sha256,
                    vaultops_adjudication_receipts.c.receipt_json,
                ).where(
                    vaultops_adjudication_receipts.c.tenant_id == tenant_id,
                    vaultops_adjudication_receipts.c.study_id == study_id,
                ).order_by(vaultops_adjudication_receipts.c.case_id)
            )
            return {
                row.case_id: {
                    "record_id": f"{study_id}/{row.case_id}",
                    "digest": row.receipt_sha256,
                    "version": row.receipt_json["receipt_version"],
                    "source_family_id": row.receipt_json["source_family_id"],
                }
                for row in rows
            }

    async def purge_study(
        self, tenant_id: str, study_id: str, *, reason: str = "study_deleted"
    ) -> int:
        """Replace receipt payloads with immutable, minimized lineage tombstones."""
        if reason not in {
            "retention_expired", "consent_invalid", "study_deleted",
            "source_family_withdrawn",
        }:
            raise ValueError("unsupported VaultOps receipt purge reason")
        async with self.engine.begin() as connection:
            await set_tenant_context(connection, tenant_id)
            rows = (
                await connection.execute(
                    select(
                        vaultops_adjudication_receipts.c.case_id,
                        vaultops_adjudication_receipts.c.receipt_sha256,
                        vaultops_adjudication_receipts.c.receipt_json,
                    ).where(
                        vaultops_adjudication_receipts.c.tenant_id == tenant_id,
                        vaultops_adjudication_receipts.c.study_id == study_id,
                    )
                )
            ).mappings().all()
            for row in rows:
                receipt = row["receipt_json"]
                await connection.execute(
                    insert(vaultops_adjudication_tombstones).values(
                        tenant_id=tenant_id,
                        study_id=study_id,
                        case_id=row["case_id"],
                        receipt_sha256=row["receipt_sha256"],
                        source_family_id=receipt.get("source_family_id", ""),
                        receipt_version=receipt.get("receipt_version", ""),
                        purge_reason=reason,
                        purged_at=datetime.now(timezone.utc).isoformat(),
                    )
                )
            result = await connection.execute(
                delete(vaultops_adjudication_receipts).where(
                    vaultops_adjudication_receipts.c.tenant_id == tenant_id,
                    vaultops_adjudication_receipts.c.study_id == study_id,
                )
            )
            return result.rowcount

    async def purge_study_and_delete(
        self, tenant_id: str, study_id: str, revision: int, *, reason: str
    ) -> bool:
        """Atomically tombstone receipts and compare-and-delete their study row."""
        if reason not in {
            "retention_expired", "consent_invalid", "source_family_withdrawn",
        }:
            raise ValueError("unsupported VaultOps study purge reason")
        study_key = f"blind-study-{study_id}"
        async with self.engine.begin() as connection:
            await set_tenant_context(connection, tenant_id)
            study = (
                await connection.execute(
                    select(records.c.revision).where(
                        records.c.tenant == tenant_id,
                        records.c.id == study_key,
                        records.c.revision == revision,
                    ).with_for_update()
                )
            ).one_or_none()
            if study is None:
                return False
            rows = (
                await connection.execute(
                    select(
                        vaultops_adjudication_receipts.c.case_id,
                        vaultops_adjudication_receipts.c.receipt_sha256,
                        vaultops_adjudication_receipts.c.receipt_json,
                    ).where(
                        vaultops_adjudication_receipts.c.tenant_id == tenant_id,
                        vaultops_adjudication_receipts.c.study_id == study_id,
                    )
                )
            ).mappings().all()
            for row in rows:
                receipt = row["receipt_json"]
                await connection.execute(
                    insert(vaultops_adjudication_tombstones).values(
                        tenant_id=tenant_id,
                        study_id=study_id,
                        case_id=row["case_id"],
                        receipt_sha256=row["receipt_sha256"],
                        source_family_id=receipt.get("source_family_id", ""),
                        receipt_version=receipt.get("receipt_version", ""),
                        purge_reason=reason,
                        purged_at=datetime.now(timezone.utc).isoformat(),
                    )
                )
            deleted = await connection.execute(
                delete(records).where(
                    records.c.tenant == tenant_id,
                    records.c.id == study_key,
                    records.c.revision == revision,
                ).returning(records.c.id)
            )
            if deleted.scalar_one_or_none() is None:
                return False
            await connection.execute(
                delete(vaultops_adjudication_receipts).where(
                    vaultops_adjudication_receipts.c.tenant_id == tenant_id,
                    vaultops_adjudication_receipts.c.study_id == study_id,
                )
            )
            return True

    async def purge_source_family(self, tenant_id: str, source_family_id: str) -> dict[str, int]:
        """Tombstone receipts and delete VaultOps studies linked to a withdrawn family."""
        async with self.engine.connect() as connection:
            await set_tenant_context(connection, tenant_id)
            withdrawal = await connection.execute(
                select(source_family_withdrawals.c.withdrawal_sha256).where(
                    source_family_withdrawals.c.tenant_id == tenant_id,
                    source_family_withdrawals.c.source_family_id == source_family_id,
                )
            )
            if withdrawal.first() is None:
                raise ValueError("VaultOps family purge requires a withdrawn source family")
            study_rows = await connection.execute(
                select(records.c.id, records.c.revision, records.c.document).where(
                    records.c.tenant == tenant_id,
                    records.c.id.like("blind-study-%"),
                )
            )
            study_revisions = {}
            for row in study_rows.mappings():
                document = row["document"]
                protocol = document.get("protocol") if isinstance(document, dict) else None
                if (
                    isinstance(protocol, dict)
                    and protocol.get("cohort_ref") == source_family_id
                ):
                    study_revisions[row["id"].removeprefix("blind-study-")] = row["revision"]
            receipt_rows = await connection.execute(
                select(
                    vaultops_adjudication_receipts.c.study_id,
                    vaultops_adjudication_receipts.c.receipt_json,
                ).where(vaultops_adjudication_receipts.c.tenant_id == tenant_id)
            )
            receipt_counts = {}
            for row in receipt_rows.mappings():
                receipt = row["receipt_json"]
                if isinstance(receipt, dict) and receipt.get("source_family_id") == source_family_id:
                    receipt_counts[row["study_id"]] = receipt_counts.get(row["study_id"], 0) + 1

        study_ids = set(study_revisions) | set(receipt_counts)
        deleted_studies = 0
        purged_receipts = 0
        for study_id in sorted(study_ids):
            revision = study_revisions.get(study_id)
            if revision is None:
                purged_receipts += await self.purge_study(
                    tenant_id, study_id, reason="source_family_withdrawn"
                )
                continue
            if await self.purge_study_and_delete(
                tenant_id, study_id, revision, reason="source_family_withdrawn"
            ):
                deleted_studies += 1
                purged_receipts += receipt_counts.get(study_id, 0)
        return {
            "studies_purged": deleted_studies,
            "receipts_purged": purged_receipts,
        }

