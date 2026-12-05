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

# Finance truth is separate from the routing judgment receipts above.
vaultops_finance_outcome_receipts = Table(
    "vaultops_finance_outcome_receipts",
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

vaultops_finance_outcome_tombstones = Table(
    "vaultops_finance_outcome_tombstones",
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


async def _purge_finance_outcome_receipts(connection, tenant_id, study_id, reason):
    rows = (
        await connection.execute(
            select(
                vaultops_finance_outcome_receipts.c.case_id,
                vaultops_finance_outcome_receipts.c.receipt_sha256,
                vaultops_finance_outcome_receipts.c.receipt_json,
            ).where(
                vaultops_finance_outcome_receipts.c.tenant_id == tenant_id,
                vaultops_finance_outcome_receipts.c.study_id == study_id,
            )
        )
    ).mappings().all()
    for row in rows:
        payload = row["receipt_json"]
        await connection.execute(
            insert(vaultops_finance_outcome_tombstones).values(
                tenant_id=tenant_id,
                study_id=study_id,
                case_id=row["case_id"],
                receipt_sha256=row["receipt_sha256"],
                source_family_id=payload.get("source_family_id", ""),
                receipt_version=payload.get("receipt_version", ""),
                purge_reason=reason,
                purged_at=datetime.now(timezone.utc).isoformat(),
            )
        )
    result = await connection.execute(
        delete(vaultops_finance_outcome_receipts).where(
            vaultops_finance_outcome_receipts.c.tenant_id == tenant_id,
            vaultops_finance_outcome_receipts.c.study_id == study_id,
        )
    )
    return result.rowcount


def _receipt_grant_bindings(payload):
    """Return normalized grant bindings, or None for malformed receipt lineage."""
    if not isinstance(payload, dict):
        return None
    bindings = payload.get("grant_bindings")
    if not isinstance(bindings, list) or not bindings:
        return None
    normalized = []
    for binding in bindings:
        if (
            not isinstance(binding, dict)
            or set(binding) != {"purpose", "source_ref", "source_sha256", "grant_ids"}
            or binding.get("purpose") not in {"evaluation", "retention"}
            or not isinstance(binding.get("source_ref"), str)
            or not binding["source_ref"]
            or not isinstance(binding.get("source_sha256"), str)
            or len(binding["source_sha256"]) != 64
            or any(char not in "0123456789abcdef" for char in binding["source_sha256"])
            or not isinstance(binding.get("grant_ids"), list)
            or not binding["grant_ids"]
            or any(not isinstance(value, str) for value in binding["grant_ids"])
            or binding["grant_ids"] != sorted(set(binding["grant_ids"]))
        ):
            return None
        normalized.extend(
            (grant_id, binding["purpose"], binding["source_ref"], binding["source_sha256"])
            for grant_id in binding["grant_ids"]
        )
    if len({item[0] for item in normalized}) != len(normalized):
        return None
    return normalized


async def _receipt_grants_active(connection, tenant_id, payload):
    bindings = _receipt_grant_bindings(payload)
    if bindings is None:
        return None
    from apps.api.purpose_consent import (
        purpose_consent_grants,
        purpose_consent_withdrawals,
    )

    grant_ids = sorted({binding[0] for binding in bindings})
    grants = (
        await connection.execute(
            select(
                purpose_consent_grants.c.grant_id,
                purpose_consent_grants.c.purpose,
                purpose_consent_grants.c.source_ref,
                purpose_consent_grants.c.source_sha256,
                purpose_consent_grants.c.expires_at,
            ).where(
                purpose_consent_grants.c.tenant_id == tenant_id,
                purpose_consent_grants.c.grant_id.in_(grant_ids),
            )
        )
    ).mappings().all()
    by_id = {grant["grant_id"]: grant for grant in grants}
    withdrawn = set(
        (
            await connection.execute(
                select(purpose_consent_withdrawals.c.grant_id).where(
                    purpose_consent_withdrawals.c.tenant_id == tenant_id,
                    purpose_consent_withdrawals.c.grant_id.in_(grant_ids),
                )
            )
        ).scalars().all()
    )
    now = datetime.now(timezone.utc)
    for grant_id, purpose, source_ref, source_sha256 in bindings:
        grant = by_id.get(grant_id)
        if (
            grant is None
        ):
            return None
        if grant_id in withdrawn:
            return False
        if (
            grant["purpose"] != purpose
            or grant["source_ref"] != source_ref
            or grant["source_sha256"] != source_sha256
        ):
            return None
        try:
            expires_at = datetime.fromisoformat(grant["expires_at"])
        except (TypeError, ValueError):
            return None
        if (
            expires_at.tzinfo is None
            or expires_at.utcoffset() is None
        ):
            return None
        if expires_at.astimezone(timezone.utc) <= now:
            return False
    return True


async def _lock_active_receipt_grants(connection, tenant_id, payload, source_bindings):
    """Validate and lock the exact study grants before minting a receipt."""
    from apps.api.purpose_consent import (
        purpose_consent_grants,
        purpose_consent_withdrawals,
    )

    if (
        not isinstance(source_bindings, list)
        or len(source_bindings) != 2
        or any(
            not isinstance(binding, dict)
            or set(binding) != {"source_ref", "source_sha256"}
            or not isinstance(binding.get("source_ref"), str)
            or not binding["source_ref"]
            or not isinstance(binding.get("source_sha256"), str)
            or len(binding["source_sha256"]) != 64
            or any(char not in "0123456789abcdef" for char in binding["source_sha256"])
            for binding in source_bindings
        )
    ):
        raise PermissionError("study source bindings are malformed")
    expected = {
        (purpose, binding["source_ref"], binding["source_sha256"])
        for purpose in ("evaluation", "retention")
        for binding in source_bindings
    }
    grant_bindings = payload.get("grant_bindings")
    if not isinstance(grant_bindings, list) or not grant_bindings:
        raise PermissionError("receipt requires exact purpose grant bindings")
    ids_by_binding = {}
    grant_ids = []
    for binding in grant_bindings:
        if (
            not isinstance(binding, dict)
            or set(binding) != {"purpose", "source_ref", "source_sha256", "grant_ids"}
            or binding.get("purpose") not in {"evaluation", "retention"}
            or not isinstance(binding.get("source_ref"), str)
            or not isinstance(binding.get("source_sha256"), str)
            or not isinstance(binding.get("grant_ids"), list)
            or not binding["grant_ids"]
            or any(not isinstance(grant_id, str) for grant_id in binding["grant_ids"])
            or binding["grant_ids"] != sorted(set(binding["grant_ids"]))
        ):
            raise PermissionError("receipt grant binding is malformed")
        key = (binding["purpose"], binding["source_ref"], binding["source_sha256"])
        if key in ids_by_binding:
            raise PermissionError("receipt grant binding is duplicated")
        ids_by_binding[key] = set(binding["grant_ids"])
        grant_ids.extend(binding["grant_ids"])
    if set(ids_by_binding) != expected or len(grant_ids) != len(set(grant_ids)):
        raise PermissionError("receipt grants do not cover exact study sources")
    now = datetime.now(timezone.utc)
    for grant_id in sorted(grant_ids):
        grant = (
            await connection.execute(
                select(
                    purpose_consent_grants.c.purpose,
                    purpose_consent_grants.c.source_ref,
                    purpose_consent_grants.c.source_sha256,
                    purpose_consent_grants.c.expires_at,
                )
                .where(
                    purpose_consent_grants.c.tenant_id == tenant_id,
                    purpose_consent_grants.c.grant_id == grant_id,
                )
                .with_for_update()
            )
        ).mappings().one_or_none()
        withdrawal = await connection.scalar(
            select(purpose_consent_withdrawals.c.grant_id).where(
                purpose_consent_withdrawals.c.tenant_id == tenant_id,
                purpose_consent_withdrawals.c.grant_id == grant_id,
            )
        )
        if grant is None or withdrawal is not None:
            raise PermissionError("receipt purpose grant is unavailable")
        try:
            expires_at = datetime.fromisoformat(grant["expires_at"])
        except (TypeError, ValueError) as exc:
            raise PermissionError("receipt purpose grant expiry is invalid") from exc
        if (
            expires_at.tzinfo is None
            or expires_at.utcoffset() is None
            or expires_at.astimezone(timezone.utc) <= now
        ):
            raise PermissionError("receipt purpose grant is not active")
        key = (grant["purpose"], grant["source_ref"], grant["source_sha256"])
        if grant_id not in ids_by_binding.get(key, set()):
            raise PermissionError("receipt purpose grant does not match its exact source")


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
                registration = await connection.scalar(
                    select(source_family_registrations.c.registration_sha256)
                    .where(
                        source_family_registrations.c.tenant_id == tenant_id,
                        source_family_registrations.c.source_family_id == source_family_id,
                    ).with_for_update()
                )
                if registration is None:
                    raise PermissionError("receipt source family is not registered")
                withdrawn = await connection.execute(
                    select(source_family_withdrawals.c.withdrawal_sha256).where(
                        source_family_withdrawals.c.tenant_id == tenant_id,
                        source_family_withdrawals.c.source_family_id == source_family_id,
                    )
                )
                if withdrawn.first() is not None:
                    raise PermissionError("source family has been withdrawn")
                study_result = await connection.execute(
                    select(records.c.revision, records.c.document)
                    .where(
                        records.c.tenant == tenant_id,
                        records.c.id == study_key,
                    )
                    .with_for_update()
                )
                study_row = study_result.mappings().one_or_none()
                document = study_row["document"] if study_row else None
                case = (
                    document.get("cases", {}).get(case_id)
                    if isinstance(document, dict)
                    else None
                )
                if (
                    study_row is None
                    or not isinstance(document, dict)
                    or document.get("status") != "sealed"
                    or study_row["revision"] != payload.get("study_revision")
                    or document.get("sealed_revision") != payload.get("study_revision")
                    or document.get("snapshot_sha256") != payload.get("snapshot_sha256")
                    or document.get("protocol", {}).get("cohort_ref") != source_family_id
                    or not isinstance(case, dict)
                    or case.get("evidence_hash") != payload.get("evidence_hash")
                ):
                    raise Conflict("adjudication receipt study binding is no longer current")
                await _lock_active_receipt_grants(
                    connection,
                    tenant_id,
                    payload,
                    document.get("source_bindings"),
                )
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
            result = {}
            for row in rows.mappings():
                payload = row["receipt_json"]
                if (
                    not isinstance(payload, dict)
                    or receipt_digest(payload) != row["receipt_sha256"]
                ):
                    raise Conflict("stored VaultOps receipt failed digest verification")
                if not await _receipt_grants_active(connection, tenant_id, payload):
                    continue
                result[row["case_id"]] = {
                    "record_id": f"{study_id}/{row['case_id']}",
                    "digest": row["receipt_sha256"],
                    "version": payload.get("receipt_version"),
                    "source_family_id": payload.get("source_family_id"),
                }
            return result

    async def issue_finance_outcome(
        self, tenant_id: str, study_id: str, case_id: str, payload: dict
    ) -> dict:
        """Persist one immutable, digest-bound independent finance outcome."""
        if (
            payload.get("tenant_id") != tenant_id
            or payload.get("study_id") != study_id
            or payload.get("case_id") != case_id
            or payload.get("receipt_version") != "vaultops-finance-outcome.v1"
        ):
            raise PermissionError("finance outcome identity must match its study and case")
        if payload.get("outcome") not in {
            "verified", "unresolved", "reversed", "not_verified"
        }:
            raise ValueError("finance outcome is unsupported")
        for digest_field in (
            "snapshot_sha256",
            "case_evidence_sha256",
            "authoritative_source_ref_sha256",
            "authoritative_evidence_sha256",
        ):
            digest_value = payload.get(digest_field)
            if (
                not isinstance(digest_value, str)
                or len(digest_value) != 64
                or any(char not in "0123456789abcdef" for char in digest_value)
            ):
                raise ValueError(f"{digest_field} must be a lowercase SHA-256 digest")
        if not isinstance(payload.get("grant_bindings"), list) or not payload["grant_bindings"]:
            raise PermissionError("finance outcome requires exact purpose grant bindings")
        checksum = receipt_digest(payload)
        values = {
            "tenant_id": tenant_id,
            "study_id": study_id,
            "case_id": case_id,
            "study_key": f"blind-study-{study_id}",
            "receipt_sha256": checksum,
            "receipt_json": payload,
            "created_at": datetime.now(timezone.utc).isoformat(),
        }
        async with self.engine.begin() as connection:
            await set_tenant_context(connection, tenant_id)
            source_family_id = payload.get("source_family_id")
            registration = await connection.scalar(
                select(source_family_registrations.c.registration_sha256)
                .where(
                    source_family_registrations.c.tenant_id == tenant_id,
                    source_family_registrations.c.source_family_id == source_family_id,
                )
                .with_for_update()
            )
            if registration is None:
                raise PermissionError("finance outcome source family is not registered")
            withdrawn = await connection.execute(
                select(source_family_withdrawals.c.withdrawal_sha256).where(
                    source_family_withdrawals.c.tenant_id == tenant_id,
                    source_family_withdrawals.c.source_family_id == source_family_id,
                )
            )
            if withdrawn.first() is not None:
                raise PermissionError("study source family has been withdrawn")
            study = await connection.execute(
                select(records.c.revision, records.c.document)
                .where(
                    records.c.tenant == tenant_id,
                    records.c.id == values["study_key"],
                )
                .with_for_update()
            )
            study_row = study.mappings().one_or_none()
            document = study_row["document"] if study_row else None
            case = (
                document.get("cases", {}).get(case_id)
                if isinstance(document, dict)
                else None
            )
            if (
                study_row is None
                or not isinstance(document, dict)
                or document.get("status") != "sealed"
                or study_row["revision"] != payload.get("study_revision")
                or document.get("sealed_revision") != payload.get("study_revision")
                or document.get("snapshot_sha256") != payload.get("snapshot_sha256")
                or document.get("protocol", {}).get("cohort_ref") != source_family_id
                or not isinstance(case, dict)
                or case.get("evidence_hash") != payload.get("case_evidence_sha256")
            ):
                raise Conflict("finance outcome study binding is no longer current")
            await _lock_active_receipt_grants(
                connection,
                tenant_id,
                payload,
                document.get("source_bindings"),
            )
            existing = (
                await connection.execute(
                    select(
                        vaultops_finance_outcome_receipts.c.receipt_sha256,
                        vaultops_finance_outcome_receipts.c.receipt_json,
                    ).where(
                        vaultops_finance_outcome_receipts.c.tenant_id == tenant_id,
                        vaultops_finance_outcome_receipts.c.study_id == study_id,
                        vaultops_finance_outcome_receipts.c.case_id == case_id,
                    )
                )
            ).mappings().one_or_none()
            tombstone = await connection.execute(
                select(vaultops_finance_outcome_tombstones.c.study_id).where(
                    vaultops_finance_outcome_tombstones.c.tenant_id == tenant_id,
                    vaultops_finance_outcome_tombstones.c.study_id == study_id,
                    vaultops_finance_outcome_tombstones.c.case_id == case_id,
                )
            )
            if tombstone.first() is not None:
                raise Conflict("a purged finance outcome cannot be reissued")
            if existing is not None:
                prior = existing["receipt_json"]
                comparable_prior = {k: v for k, v in prior.items() if k != "adjudicated_at"}
                comparable_new = {k: v for k, v in payload.items() if k != "adjudicated_at"}
                if comparable_prior != comparable_new:
                    raise Conflict("finance outcome receipt is immutable")
                checksum = existing["receipt_sha256"]
                payload = prior
            else:
                await connection.execute(
                    insert(vaultops_finance_outcome_receipts).values(**values)
                )
        return {
            "record_id": f"{study_id}/{case_id}",
            "digest": checksum,
            "version": payload["receipt_version"],
            "source_family_id": payload["source_family_id"],
            "outcome": payload["outcome"],
            "adjudicated_at": payload["adjudicated_at"],
            "adjudicator": payload["adjudicator"],
        }

    async def list_finance_outcomes_for_study(
        self, tenant_id: str, study_id: str
    ) -> dict[str, dict]:
        async with self.engine.connect() as connection:
            await set_tenant_context(connection, tenant_id)
            rows = await connection.execute(
                select(
                    vaultops_finance_outcome_receipts.c.case_id,
                    vaultops_finance_outcome_receipts.c.receipt_sha256,
                    vaultops_finance_outcome_receipts.c.receipt_json,
                ).where(
                    vaultops_finance_outcome_receipts.c.tenant_id == tenant_id,
                    vaultops_finance_outcome_receipts.c.study_id == study_id,
                ).order_by(vaultops_finance_outcome_receipts.c.case_id)
            )
            result = {}
            for row in rows.mappings():
                payload = row["receipt_json"]
                if (
                    not isinstance(payload, dict)
                    or receipt_digest(payload) != row["receipt_sha256"]
                ):
                    raise Conflict("stored finance outcome receipt failed digest verification")
                if not await _receipt_grants_active(connection, tenant_id, payload):
                    continue
                result[row["case_id"]] = {
                    "record_id": f"{study_id}/{row['case_id']}",
                    "digest": row["receipt_sha256"],
                    "version": payload.get("receipt_version"),
                    "outcome": payload.get("outcome"),
                    "adjudicator": payload.get("adjudicator"),
                    "adjudicated_at": payload.get("adjudicated_at"),
                    "authoritative_source_ref_sha256": payload.get(
                        "authoritative_source_ref_sha256"
                    ),
                    "authoritative_evidence_sha256": payload.get(
                        "authoritative_evidence_sha256"
                    ),
                }
            return result

    async def purge_inactive_grant_receipts(
        self, tenant_id: str, *, apply: bool
    ) -> dict[str, int | str]:
        """Tombstone receipts bound to expired, withdrawn, or malformed grants."""
        receipt_families = (
            (
                vaultops_adjudication_receipts,
                vaultops_adjudication_tombstones,
            ),
            (
                vaultops_finance_outcome_receipts,
                vaultops_finance_outcome_tombstones,
            ),
        )
        purged = 0
        review_candidate_keys = set()
        candidate_keys = set()
        async with self.engine.begin() as connection:
            await set_tenant_context(connection, tenant_id)
            for receipts, tombstones in receipt_families:
                rows = (
                    await connection.execute(
                        select(
                            receipts.c.study_id,
                            receipts.c.case_id,
                            receipts.c.receipt_sha256,
                            receipts.c.receipt_json,
                        ).where(receipts.c.tenant_id == tenant_id)
                    )
                ).mappings().all()
                for row in rows:
                    payload = row["receipt_json"]
                    grant_state = await _receipt_grants_active(connection, tenant_id, payload)
                    if grant_state is True:
                        continue
                    key = (row["study_id"], row["case_id"])
                    candidate_keys.add(key)
                    if grant_state is None:
                        review_candidate_keys.add(key)
                    source_family_id = (
                        payload.get("source_family_id", "")
                        if isinstance(payload, dict)
                        else ""
                    )
                    receipt_version = (
                        payload.get("receipt_version", "")
                        if isinstance(payload, dict)
                        else ""
                    )
                    if not isinstance(source_family_id, str) or len(source_family_id) > 256:
                        review_candidate_keys.add(key)
                        source_family_id = ""
                    if not isinstance(receipt_version, str) or len(receipt_version) > 128:
                        review_candidate_keys.add(key)
                        receipt_version = ""
                    if apply:
                        await connection.execute(
                            insert(tombstones).values(
                                tenant_id=tenant_id,
                                study_id=row["study_id"],
                                case_id=row["case_id"],
                                receipt_sha256=row["receipt_sha256"],
                                source_family_id=source_family_id,
                                receipt_version=receipt_version,
                                purge_reason="consent_invalid",
                                purged_at=datetime.now(timezone.utc).isoformat(),
                            )
                        )
                        deleted = await connection.execute(
                            delete(receipts).where(
                                receipts.c.tenant_id == tenant_id,
                                receipts.c.study_id == row["study_id"],
                                receipts.c.case_id == row["case_id"],
                                receipts.c.receipt_sha256 == row["receipt_sha256"],
                            )
                        )
                        if deleted.rowcount != 1:
                            raise Conflict("VaultOps receipt changed during grant purge")
                        tombstone = await connection.execute(
                            select(
                                tombstones.c.receipt_sha256,
                                tombstones.c.source_family_id,
                                tombstones.c.receipt_version,
                                tombstones.c.purge_reason,
                            ).where(
                                tombstones.c.tenant_id == tenant_id,
                                tombstones.c.study_id == row["study_id"],
                                tombstones.c.case_id == row["case_id"],
                            )
                        )
                        if tombstone.one_or_none() != (
                            row["receipt_sha256"],
                            source_family_id,
                            receipt_version,
                            "consent_invalid",
                        ):
                            raise Conflict("VaultOps grant tombstone was not preserved")
                        purged += 1
        return {
            "purged": purged,
            "candidates": len(candidate_keys),
            "review_required": len(review_candidate_keys),
            "candidate_ids_sha256": hashlib.sha256(
                json.dumps(sorted(candidate_keys), separators=(",", ":")).encode()
            ).hexdigest(),
            "review_candidate_ids_sha256": hashlib.sha256(
                json.dumps(
                    sorted(review_candidate_keys), separators=(",", ":")
                ).encode()
            ).hexdigest(),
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
            outcomes_deleted = await _purge_finance_outcome_receipts(
                connection, tenant_id, study_id, reason
            )
            return result.rowcount + outcomes_deleted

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
            await _purge_finance_outcome_receipts(
                connection, tenant_id, study_id, reason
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

            outcome_rows = await connection.execute(
                select(
                    vaultops_finance_outcome_receipts.c.study_id,
                    vaultops_finance_outcome_receipts.c.receipt_json,
                ).where(vaultops_finance_outcome_receipts.c.tenant_id == tenant_id)
            )
            outcome_counts = {}
            for row in outcome_rows.mappings():
                payload = row["receipt_json"]
                if isinstance(payload, dict) and payload.get("source_family_id") == source_family_id:
                    outcome_counts[row["study_id"]] = outcome_counts.get(row["study_id"], 0) + 1

        study_ids = set(study_revisions) | set(receipt_counts) | set(outcome_counts)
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
                purged_receipts += outcome_counts.get(study_id, 0)
        return {
            "studies_purged": deleted_studies,
            "receipts_purged": purged_receipts,
        }

