"""Tenant-scoped, source-bound purpose grants and immutable withdrawals."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from hashlib import sha256
import json
from typing import Literal
from uuid import uuid4

from pydantic import AwareDatetime, BaseModel, Field
from sqlalchemy import Column, ForeignKeyConstraint, Index, PrimaryKeyConstraint, String, Table

from packages.core.database import PilotDatabase, metadata


ConsentPurpose = Literal[
    "inference", "evaluation", "training", "retention", "provider_processing"
]


class GrantConflict(ValueError):
    pass


class InvalidGrant(ValueError):
    pass


class PurposeGrantInput(BaseModel):
    grant_id: str = Field(pattern=r"^[a-f0-9]{32}$")
    purpose: ConsentPurpose
    source_ref: str = Field(
        min_length=1,
        max_length=256,
        description="Opaque source identifier; do not include customer content or personal data",
    )
    source_sha256: str = Field(pattern=r"^[a-f0-9]{64}$")
    agreement_ref: str = Field(
        min_length=1,
        max_length=256,
        description="External agreement locator only; never copy agreement text here",
    )
    expires_at: AwareDatetime


class PurposeGrantWithdrawal(BaseModel):
    reason: str = Field(min_length=1, max_length=512)


class PurposeGrantWithdrawalRecord(BaseModel):
    withdrawn_at: str
    withdrawn_by: str
    reason: str


class PurposeGrantRecord(BaseModel):
    tenant_id: str
    grant_id: str
    purpose: ConsentPurpose
    source_ref: str
    source_sha256: str
    agreement_ref: str
    granted_by: str
    granted_at: str
    expires_at: str
    status: Literal["active", "expired", "withdrawn"]
    withdrawal: PurposeGrantWithdrawalRecord | None


class PurposeGrantList(BaseModel):
    grants: list[PurposeGrantRecord]


purpose_consent_grants = Table(
    "purpose_consent_grants",
    metadata,
    Column("tenant_id", String, nullable=False),
    Column("grant_id", String(32), nullable=False),
    Column("purpose", String(40), nullable=False),
    Column("source_ref", String(256), nullable=False),
    Column("source_sha256", String(64), nullable=False),
    Column("agreement_ref", String(256), nullable=False),
    Column("granted_by", String(128), nullable=False),
    Column("granted_at", String, nullable=False),
    Column("expires_at", String, nullable=False),
    Column("intent_sha256", String(64), nullable=False),
    PrimaryKeyConstraint("tenant_id", "grant_id"),
)
Index(
    "ix_purpose_consent_source",
    purpose_consent_grants.c.tenant_id,
    purpose_consent_grants.c.purpose,
    purpose_consent_grants.c.source_ref,
    purpose_consent_grants.c.source_sha256,
)

purpose_consent_withdrawals = Table(
    "purpose_consent_withdrawals",
    metadata,
    Column("tenant_id", String, nullable=False),
    Column("grant_id", String(32), nullable=False),
    Column("withdrawn_at", String, nullable=False),
    Column("withdrawn_by", String(128), nullable=False),
    Column("reason", String(512), nullable=False),
    ForeignKeyConstraint(
        ["tenant_id", "grant_id"],
        ["purpose_consent_grants.tenant_id", "purpose_consent_grants.grant_id"],
    ),
    PrimaryKeyConstraint("tenant_id", "grant_id"),
)

# Minimal record that an exact grant was used to authorize a CiteDesk query.
# The request itself and its content are intentionally not retained here.
purpose_consent_uses = Table(
    "purpose_consent_uses",
    metadata,
    Column("tenant_id", String, nullable=False),
    Column("use_id", String(32), nullable=False),
    Column("grant_id", String(32), nullable=False),
    Column("source_family_id", String(256)),
    Column("operation", String(64), nullable=False),
    Column("snapshot_sha256", String(64), nullable=False),
    Column("authorized_at", String, nullable=False),
    Column("retention_until", String(40), nullable=False),
    ForeignKeyConstraint(
        ["tenant_id", "grant_id"],
        ["purpose_consent_grants.tenant_id", "purpose_consent_grants.grant_id"],
    ),
    PrimaryKeyConstraint("tenant_id", "use_id"),
)
Index(
    "ix_purpose_consent_uses_grant",
    purpose_consent_uses.c.tenant_id,
    purpose_consent_uses.c.grant_id,
)
Index(
    "ix_purpose_consent_uses_family",
    purpose_consent_uses.c.tenant_id,
    purpose_consent_uses.c.source_family_id,
)
purpose_consent_use_tombstones = Table(
    "purpose_consent_use_tombstones",
    metadata,
    Column("tenant_id", String, nullable=False),
    Column("use_id", String(32), nullable=False),
    Column("snapshot_sha256", String(64), nullable=False),
    Column("purged_at", String(40), nullable=False),
    PrimaryKeyConstraint("tenant_id", "use_id"),
)


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def utc_stamp(value: datetime) -> str:
    return value.astimezone(timezone.utc).isoformat()


class PurposeConsentLedger:
    """Stores grant attestations without storing agreement text or source records."""

    def __init__(self, url: str, retention_days: dict[str, int] | None = None):
        self.database = PilotDatabase(url)
        self.retention_days = dict(retention_days or {})

    @staticmethod
    def _record(row, withdrawal=None) -> dict:
        if row is None:
            return None
        expires = datetime.fromisoformat(row["expires_at"])
        withdrawn = withdrawal is not None
        state = "withdrawn" if withdrawn else "expired" if expires <= utc_now() else "active"
        return {
            "tenant_id": row["tenant_id"],
            "grant_id": row["grant_id"],
            "purpose": row["purpose"],
            "source_ref": row["source_ref"],
            "source_sha256": row["source_sha256"],
            "agreement_ref": row["agreement_ref"],
            "granted_by": row["granted_by"],
            "granted_at": row["granted_at"],
            "expires_at": row["expires_at"],
            "status": state,
            "withdrawal": (
                {
                    "withdrawn_at": withdrawal["withdrawn_at"],
                    "withdrawn_by": withdrawal["withdrawn_by"],
                    "reason": withdrawal["reason"],
                }
                if withdrawn
                else None
            ),
        }

    def create(self, tenant: str, actor: str, grant: dict) -> dict:
        expires = grant["expires_at"]
        expires_at = utc_stamp(expires)
        grant_id = grant["grant_id"]
        intent = {
            "purpose": grant["purpose"],
            "source_ref": grant["source_ref"],
            "source_sha256": grant["source_sha256"],
            "agreement_ref": grant["agreement_ref"],
            "granted_by": actor,
            "expires_at": expires_at,
        }
        intent_hash = sha256(
            json.dumps(intent, sort_keys=True, separators=(",", ":")).encode("utf-8")
        ).hexdigest()
        with self.database.connect(tenant) as conn:
            prior = conn.execute(
                "SELECT * FROM purpose_consent_grants WHERE tenant_id = ? AND grant_id = ?",
                (tenant, grant_id),
            ).fetchone()
            if prior:
                if prior["intent_sha256"] != intent_hash:
                    raise GrantConflict("Grant ID is bound to a different intent")
                withdrawal = conn.execute(
                    "SELECT * FROM purpose_consent_withdrawals "
                    "WHERE tenant_id = ? AND grant_id = ?",
                    (tenant, grant_id),
                ).fetchone()
                return self._record(prior, withdrawal)
            if expires <= utc_now():
                raise InvalidGrant("Grant expiry must be in the future")
            conn.execute(
                "INSERT INTO purpose_consent_grants "
                "(tenant_id, grant_id, purpose, source_ref, source_sha256, agreement_ref, "
                "granted_by, granted_at, expires_at, intent_sha256) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?) "
                "ON CONFLICT (tenant_id, grant_id) DO NOTHING",
                (
                    tenant,
                    grant_id,
                    grant["purpose"],
                    grant["source_ref"],
                    grant["source_sha256"],
                    grant["agreement_ref"],
                    actor,
                    utc_stamp(utc_now()),
                    expires_at,
                    intent_hash,
                ),
            )
            row = conn.execute(
                "SELECT * FROM purpose_consent_grants WHERE tenant_id = ? AND grant_id = ?",
                (tenant, grant_id),
            ).fetchone()
            if row["intent_sha256"] != intent_hash:
                raise GrantConflict("Grant ID is bound to a different intent")
            withdrawal = conn.execute(
                "SELECT * FROM purpose_consent_withdrawals "
                "WHERE tenant_id = ? AND grant_id = ?",
                (tenant, grant_id),
            ).fetchone()
        return self._record(row, withdrawal)

    def get(self, tenant: str, grant_id: str) -> dict | None:
        with self.database.connect(tenant) as conn:
            row = conn.execute(
                "SELECT * FROM purpose_consent_grants WHERE tenant_id = ? AND grant_id = ?",
                (tenant, grant_id),
            ).fetchone()
            withdrawal = conn.execute(
                "SELECT * FROM purpose_consent_withdrawals WHERE tenant_id = ? AND grant_id = ?",
                (tenant, grant_id),
            ).fetchone()
        return self._record(row, withdrawal)

    def list(self, tenant: str, purpose: str, source_ref: str) -> list[dict]:
        with self.database.connect(tenant) as conn:
            rows = conn.execute(
                "SELECT g.*, w.withdrawn_at, w.withdrawn_by, w.reason AS withdrawal_reason "
                "FROM purpose_consent_grants AS g LEFT JOIN purpose_consent_withdrawals AS w "
                "ON g.tenant_id = w.tenant_id AND g.grant_id = w.grant_id "
                "WHERE g.tenant_id = ? AND g.purpose = ? AND g.source_ref = ? "
                "ORDER BY g.granted_at, g.grant_id",
                (tenant, purpose, source_ref),
            ).fetchall()
        result = []
        for row in rows:
            withdrawal = None
            if row["withdrawn_at"] is not None:
                withdrawal = {
                    "withdrawn_at": row["withdrawn_at"],
                    "withdrawn_by": row["withdrawn_by"],
                    "reason": row["withdrawal_reason"],
                }
            result.append(self._record(row, withdrawal))
        return result

    def has_active_grant(
        self, tenant: str, purpose: str, source_ref: str, source_sha256: str
    ) -> bool:
        return self.active_grant(tenant, purpose, source_ref, source_sha256) is not None

    def active_grant(
        self, tenant: str, purpose: str, source_ref: str, source_sha256: str
    ) -> dict | None:
        """Resolve one exact active grant for an immutable source identity."""
        matches = [
            grant
            for grant in self.list(tenant, purpose, source_ref)
            if grant["source_sha256"] == source_sha256 and grant["status"] == "active"
        ]
        return matches[-1] if matches else None

    def _insert_use_receipts(
        self,
        conn,
        tenant: str,
        bindings: list[dict[str, str]],
        *,
        source_family_id: str | None,
        source_family_member_sha256: str | None,
        product: str | None,
        operation: str,
        snapshot_sha256: str,
        authorized_at: str,
        retention_until: str,
    ) -> int:
        """Recheck authorization in the write statement on SQLite and PostgreSQL."""
        guards = []
        guard_params: list[str | None] = []
        for binding in bindings:
            guards.append(
                "EXISTS ("
                "SELECT 1 FROM purpose_consent_grants g "
                "LEFT JOIN purpose_consent_withdrawals w "
                "ON w.tenant_id = g.tenant_id AND w.grant_id = g.grant_id "
                "WHERE g.tenant_id = ? AND g.grant_id = ? AND g.purpose = ? "
                "AND g.source_ref = ? AND g.source_sha256 = ? "
                "AND g.expires_at > ? AND w.grant_id IS NULL)"
            )
            guard_params.extend(
                [
                    tenant,
                    binding["grant_id"],
                    binding["purpose"],
                    binding["source_ref"],
                    binding["source_sha256"],
                    authorized_at,
                ]
            )
        if source_family_id is not None:
            guards.append(
                "EXISTS (SELECT 1 FROM source_family_registrations r "
                "WHERE r.tenant_id = ? AND r.source_family_id = ? "
                "AND NOT EXISTS (SELECT 1 FROM source_family_withdrawals fw "
                "WHERE fw.tenant_id = r.tenant_id "
                "AND fw.source_family_id = r.source_family_id) "
                "AND EXISTS (SELECT 1 FROM source_family_members m "
                "WHERE m.tenant_id = r.tenant_id "
                "AND m.source_family_id = r.source_family_id AND m.product = ? "
                "AND m.source_ref = ? AND m.source_sha256 = ?))"
            )
            guard_params.extend(
                [
                    tenant,
                    source_family_id,
                    product,
                    bindings[0]["source_ref"],
                    source_family_member_sha256,
                ]
            )

        selects = []
        params: list[str | None] = []
        guard_sql = " AND ".join(guards)
        for binding in bindings:
            selects.append(
                "SELECT ?, ?, ?, ?, ?, ?, ?, ? WHERE " + guard_sql
            )
            params.extend(
                [
                    tenant,
                    uuid4().hex,
                    binding["grant_id"],
                    source_family_id,
                    operation,
                    snapshot_sha256,
                    authorized_at,
                    retention_until,
                ]
            )
            params.extend(guard_params)
        result = conn.execute(
            "INSERT INTO purpose_consent_uses "
            "(tenant_id, use_id, grant_id, source_family_id, operation, "
            "snapshot_sha256, authorized_at, retention_until) "
            + " UNION ALL ".join(selects),
            tuple(params),
        )
        return result.rowcount

    def authorize_and_record_use(
        self,
        tenant: str,
        grant_id: str,
        *,
        purpose: str,
        source_ref: str,
        source_sha256: str,
        operation: str,
        snapshot_sha256: str,
        source_family_id: str | None = None,
        source_family_member_sha256: str | None = None,
        product: str | None = None,
    ) -> bool:
        """Authorize and record use under the exact source-family and grant state."""
        days = self.retention_days.get(tenant)
        if type(days) is not int or not 1 <= days <= 36500:
            return False
        with self.database.connect(tenant) as conn:
            lock = " FOR UPDATE" if self.database.engine.dialect.name == "postgresql" else ""
            if source_family_id is not None:
                if (
                    not isinstance(source_family_id, str)
                    or not source_family_id
                    or len(source_family_id) > 256
                    or product not in {
                        "forgeproof", "vaultops", "citedesk", "scottystudio"
                    }
                    or not isinstance(source_family_member_sha256, str)
                    or len(source_family_member_sha256) != 64
                    or any(
                        char not in "0123456789abcdef"
                        for char in source_family_member_sha256
                    )
                ):
                    return False
                registration = conn.execute(
                    "SELECT 1 FROM source_family_registrations "
                    "WHERE tenant_id = ? AND source_family_id = ?" + lock,
                    (tenant, source_family_id),
                ).fetchone()
                family_withdrawal = conn.execute(
                    "SELECT 1 FROM source_family_withdrawals "
                    "WHERE tenant_id = ? AND source_family_id = ?",
                    (tenant, source_family_id),
                ).fetchone()
                member = conn.execute(
                    "SELECT 1 FROM source_family_members WHERE tenant_id = ? "
                    "AND source_family_id = ? AND product = ? AND source_ref = ? "
                    "AND source_sha256 = ?" + lock,
                    (
                        tenant,
                        source_family_id,
                        product,
                        source_ref,
                        source_family_member_sha256,
                    ),
                ).fetchone()
                if (
                    registration is None
                    or family_withdrawal is not None
                    or member is None
                ):
                    return False
            elif product is not None or source_family_member_sha256 is not None:
                return False
            grant = conn.execute(
                "SELECT * FROM purpose_consent_grants "
                "WHERE tenant_id = ? AND grant_id = ?" + lock,
                (tenant, grant_id),
            ).fetchone()
            withdrawal = conn.execute(
                "SELECT * FROM purpose_consent_withdrawals WHERE tenant_id = ? AND grant_id = ?",
                (tenant, grant_id),
            ).fetchone()
            record = self._record(grant, withdrawal)
            if (
                record is None
                or record["status"] != "active"
                or record["purpose"] != purpose
                or record["source_ref"] != source_ref
                or record["source_sha256"] != source_sha256
            ):
                return False
            authorized_at = utc_stamp(utc_now())
            inserted = self._insert_use_receipts(
                conn,
                tenant,
                [{
                    "grant_id": grant_id,
                    "purpose": purpose,
                    "source_ref": source_ref,
                    "source_sha256": source_sha256,
                }],
                source_family_id=source_family_id,
                source_family_member_sha256=source_family_member_sha256,
                product=product,
                operation=operation,
                snapshot_sha256=snapshot_sha256,
                authorized_at=authorized_at,
                retention_until=utc_stamp(
                    datetime.fromisoformat(authorized_at) + timedelta(days=days)
                ),
            )
            if inserted != 1:
                return False
        return True

    def authorize_and_record_use_bundle(
        self,
        tenant: str,
        bindings: list[dict[str, str]],
        *,
        source_family_id: str,
        product: str,
        operation: str,
        snapshot_sha256: str,
        source_family_member_sha256: str | None = None,
        record_use: bool = True,
    ) -> bool:
        """Atomically validate a grant bundle, optionally recording a use receipt."""
        days = self.retention_days.get(tenant)
        if record_use and (type(days) is not int or not 1 <= days <= 36500):
            return False
        required_purposes = {"evaluation", "retention"}
        if (
            not isinstance(source_family_id, str)
            or not source_family_id
            or len(source_family_id) > 256
            or product not in {"forgeproof", "vaultops", "citedesk", "scottystudio"}
            or not isinstance(bindings, list)
            or len(bindings) != 2
            or any(
                not isinstance(binding, dict)
                or set(binding) != {"grant_id", "purpose", "source_ref", "source_sha256"}
                for binding in bindings
            )
        ):
            return False
        if any(
            not isinstance(binding["grant_id"], str)
            or len(binding["grant_id"]) != 32
            or any(char not in "0123456789abcdef" for char in binding["grant_id"])
            or binding["purpose"] not in required_purposes
            or not isinstance(binding["source_ref"], str)
            or not binding["source_ref"]
            or not isinstance(binding["source_sha256"], str)
            or len(binding["source_sha256"]) != 64
            or any(char not in "0123456789abcdef" for char in binding["source_sha256"])
            for binding in bindings
        ):
            return False
        if (
            {binding["purpose"] for binding in bindings} != required_purposes
            or len({binding["grant_id"] for binding in bindings}) != 2
            or len({(binding["source_ref"], binding["source_sha256"]) for binding in bindings}) != 1
            or (record_use and (
                not isinstance(operation, str)
                or not operation
                or len(operation) > 64
            ))
            or not isinstance(snapshot_sha256, str)
            or len(snapshot_sha256) != 64
            or any(char not in "0123456789abcdef" for char in snapshot_sha256)
        ):
            return False
        family_member_sha256 = (
            bindings[0]["source_sha256"]
            if source_family_member_sha256 is None
            else source_family_member_sha256
        )
        if (
            not isinstance(family_member_sha256, str)
            or len(family_member_sha256) != 64
            or any(char not in "0123456789abcdef" for char in family_member_sha256)
        ):
            return False

        ordered = sorted(bindings, key=lambda binding: binding["grant_id"])
        with self.database.connect(tenant) as conn:
            lock = " FOR UPDATE" if self.database.engine.dialect.name == "postgresql" else ""
            registration = conn.execute(
                "SELECT source_family_id FROM source_family_registrations "
                "WHERE tenant_id = ? AND source_family_id = ?" + lock,
                (tenant, source_family_id),
            ).fetchone()
            withdrawal = conn.execute(
                "SELECT 1 FROM source_family_withdrawals "
                "WHERE tenant_id = ? AND source_family_id = ?",
                (tenant, source_family_id),
            ).fetchone()
            member = conn.execute(
                "SELECT 1 FROM source_family_members WHERE tenant_id = ? "
                "AND source_family_id = ? AND product = ? AND source_ref = ? "
                "AND source_sha256 = ?" + lock,
                (
                    tenant,
                    source_family_id,
                    product,
                    bindings[0]["source_ref"],
                    family_member_sha256,
                ),
            ).fetchone()
            if registration is None or withdrawal is not None or member is None:
                return False
            for binding in ordered:
                grant = conn.execute(
                    "SELECT * FROM purpose_consent_grants "
                    "WHERE tenant_id = ? AND grant_id = ?"
                    + lock,
                    (tenant, binding["grant_id"]),
                ).fetchone()
                withdrawal = conn.execute(
                    "SELECT * FROM purpose_consent_withdrawals "
                    "WHERE tenant_id = ? AND grant_id = ?",
                    (tenant, binding["grant_id"]),
                ).fetchone()
                record = self._record(grant, withdrawal)
                if (
                    record is None
                    or record["status"] != "active"
                    or record["purpose"] != binding["purpose"]
                    or record["source_ref"] != binding["source_ref"]
                    or record["source_sha256"] != binding["source_sha256"]
                ):
                    return False
            if record_use:
                authorized_at = utc_stamp(utc_now())
                inserted = self._insert_use_receipts(
                    conn,
                    tenant,
                    ordered,
                    source_family_id=source_family_id,
                    source_family_member_sha256=family_member_sha256,
                    product=product,
                    operation=operation,
                    snapshot_sha256=snapshot_sha256,
                    authorized_at=authorized_at,
                    retention_until=utc_stamp(
                        datetime.fromisoformat(authorized_at) + timedelta(days=days)
                    ),
                )
                if inserted != len(ordered):
                    return False
        return True

    def list_uses(self, tenant: str, grant_id: str) -> list[dict]:
        """Return minimized authorization receipts for audit and retention review."""
        with self.database.connect(tenant) as conn:
            rows = conn.execute(
                "SELECT use_id, grant_id, source_family_id, operation, snapshot_sha256, authorized_at, retention_until "
                "FROM purpose_consent_uses WHERE tenant_id = ? AND grant_id = ? "
                "ORDER BY authorized_at, use_id",
                (tenant, grant_id),
            ).fetchall()
        return [dict(row._mapping) for row in rows]

    def list_family_uses(self, tenant: str, source_family_id: str) -> list[dict]:
        """Return minimized, retained use receipts attributed to one source family."""
        with self.database.connect(tenant) as conn:
            rows = conn.execute(
                "SELECT use_id, grant_id, operation, snapshot_sha256, authorized_at, retention_until "
                "FROM purpose_consent_uses WHERE tenant_id = ? AND source_family_id = ? "
                "ORDER BY authorized_at, use_id",
                (tenant, source_family_id),
            ).fetchall()
        return [dict(row._mapping) for row in rows]

    def family_use_summary(self, tenant: str, source_family_id: str) -> dict:
        """Summarize attributed and legacy-unattributed CiteDesk use receipts."""
        from hashlib import sha256

        with self.database.connect(tenant) as conn:
            family_rows = conn.execute(
                "SELECT use_id FROM purpose_consent_uses "
                "WHERE tenant_id = ? AND source_family_id = ? ORDER BY use_id",
                (tenant, source_family_id),
            ).fetchall()
            legacy = conn.execute(
                "SELECT COUNT(*) FROM purpose_consent_uses "
                "WHERE tenant_id = ? AND source_family_id IS NULL "
                "AND operation LIKE 'citedesk.%'",
                (tenant,),
            ).scalar_one()
        use_ids = [row[0] for row in family_rows]
        return {
            "attributed_use_count": len(use_ids),
            "attributed_use_ids_sha256": sha256("\n".join(use_ids).encode()).hexdigest(),
            "legacy_unattributed_citedesk_use_count": int(legacy),
        }

    def purge_expired_uses(self, tenant: str, *, now: datetime | None = None, apply: bool = False) -> dict:
        """Dry-run or purge expired use receipts; DB triggers preserve digest tombstones."""
        from hashlib import sha256
        import json

        current = now or utc_now()
        if current.tzinfo is None or current.utcoffset() is None:
            raise ValueError("purge time must include a timezone")
        current = current.astimezone(timezone.utc)
        cutoff = utc_stamp(current)
        with self.database.connect(tenant) as conn:
            rows = conn.execute(
                "SELECT use_id, snapshot_sha256, retention_until FROM purpose_consent_uses "
                "WHERE tenant_id = ? ORDER BY use_id",
                (tenant,),
            ).fetchall()
            candidates = []
            invalid = 0
            for row in rows:
                try:
                    deadline = datetime.fromisoformat(row["retention_until"])
                    if deadline.tzinfo is None or deadline.utcoffset() is None:
                        raise ValueError("retention deadline lacks timezone")
                except (TypeError, ValueError):
                    invalid += 1
                    continue
                if deadline.astimezone(timezone.utc) <= current:
                    candidates.append(row)
            deleted = []
            if apply:
                for row in candidates:
                    result = conn.execute(
                        "DELETE FROM purpose_consent_uses WHERE tenant_id = ? AND use_id = ? "
                        "AND snapshot_sha256 = ? AND retention_until = ? AND retention_until <= ?",
                        (tenant, row["use_id"], row["snapshot_sha256"], row["retention_until"], cutoff),
                    )
                    if result.rowcount == 1:
                        deleted.append(row["use_id"])
            tombstones = []
            for offset in range(0, len(deleted), 500):
                chunk = deleted[offset : offset + 500]
                tombstones.extend(
                    conn.execute(
                        "SELECT use_id, snapshot_sha256 FROM purpose_consent_use_tombstones "
                        "WHERE tenant_id = ? AND use_id IN ("
                        + ",".join("?" for _ in chunk)
                        + ")",
                        (tenant, *chunk),
                    ).fetchall()
                )
        tombstone_hashes = {
            row["use_id"]: row["snapshot_sha256"] for row in tombstones
        }
        expected_hashes = {
            row["use_id"]: row["snapshot_sha256"]
            for row in candidates
            if row["use_id"] in deleted
        }
        missing = sum(
            tombstone_hashes.get(use_id) != snapshot_sha256
            for use_id, snapshot_sha256 in expected_hashes.items()
        )
        def digest(ids):
            return sha256(json.dumps(sorted(ids)).encode()).hexdigest()

        return {
            "status": "review_required" if invalid or missing else "complete",
            "tenant_id": tenant,
            "mode": "apply" if apply else "dry_run",
            "scanned": len(rows),
            "expired_candidates": len(candidates),
            "purged": len(deleted),
            "candidate_use_ids_sha256": digest([row["use_id"] for row in candidates]),
            "purged_use_ids_sha256": digest(deleted),
            "invalid_or_missing_deadline": invalid,
            "missing_tombstones": missing,
        }

    def withdraw(self, tenant: str, actor: str, grant_id: str, reason: str) -> dict | None:
        with self.database.connect(tenant) as conn:
            grant_query = (
                "SELECT * FROM purpose_consent_grants WHERE tenant_id = ? AND grant_id = ?"
            )
            if self.database.engine.dialect.name == "postgresql":
                grant_query += " FOR UPDATE"
            grant = conn.execute(
                grant_query,
                (tenant, grant_id),
            ).fetchone()
            if grant is None:
                return None
            withdrawal = conn.execute(
                "SELECT * FROM purpose_consent_withdrawals WHERE tenant_id = ? AND grant_id = ?",
                (tenant, grant_id),
            ).fetchone()
            if withdrawal is None:
                conn.execute(
                    "INSERT INTO purpose_consent_withdrawals "
                    "(tenant_id, grant_id, withdrawn_at, withdrawn_by, reason) "
                    "VALUES (?, ?, ?, ?, ?) ON CONFLICT (tenant_id, grant_id) DO NOTHING",
                    (tenant, grant_id, utc_stamp(utc_now()), actor, reason),
                )
                withdrawal = conn.execute(
                    "SELECT * FROM purpose_consent_withdrawals WHERE tenant_id = ? AND grant_id = ?",
                    (tenant, grant_id),
                ).fetchone()
        return self._record(grant, withdrawal)
