"""Tenant-scoped immutable owner attestations for cross-product source families.

Registry membership is an owner claim over persisted record identities. It does
not independently verify external authority or source provenance.
"""

from __future__ import annotations

from datetime import datetime, timezone
from hashlib import sha256
import json
import re

from sqlalchemy import delete, insert, select
from sqlalchemy.exc import IntegrityError
from pydantic import BaseModel, ConfigDict, Field, model_validator

from packages.core.database import (
    records,
    set_tenant_context,
    source_family_members,
    source_family_registrations,
    source_family_withdrawals,
    scottystudio_run_tombstones,
)


PRODUCTS = {"forgeproof", "vaultops", "citedesk", "scottystudio"}
HEX_DIGEST = re.compile(r"^[a-f0-9]{64}$")


class SourceFamilyMemberInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    product: str = Field(pattern=r"^(forgeproof|vaultops|citedesk|scottystudio)$")
    record_id: str = Field(min_length=1, max_length=256)
    record_digest: str = Field(pattern=r"^[a-f0-9]{64}$")
    record_version: str = Field(min_length=1, max_length=128)
    source_ref: str | None = Field(default=None, min_length=1, max_length=256)
    source_sha256: str | None = Field(default=None, pattern=r"^[a-f0-9]{64}$")

    @model_validator(mode="after")
    def require_paired_source_identity(self):
        if (self.source_ref is None) != (self.source_sha256 is None):
            raise ValueError("source_ref and source_sha256 must be supplied together")
        return self


class SourceFamilyRegistrationInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    authority_ref: str = Field(min_length=1, max_length=512)
    authority_sha256: str = Field(pattern=r"^[a-f0-9]{64}$")
    members: list[SourceFamilyMemberInput] = Field(
        min_length=4,
        max_length=6,
        description=(
            "Provide exactly four base product members, or six members with one "
            "VaultOps cohort member and two exact VaultOps source members."
        ),
        json_schema_extra={
            "oneOf": [
                {"minItems": 4, "maxItems": 4},
                {"minItems": 6, "maxItems": 6},
            ]
        },
    )

    @model_validator(mode="after")
    def require_valid_product_membership(self):
        counts = {
            product: sum(member.product == product for member in self.members)
            for product in PRODUCTS
        }
        if any(counts[product] != 1 for product in PRODUCTS - {"vaultops"}):
            raise ValueError("source-family registration requires a base member for every product")
        if counts["vaultops"] not in {1, 3}:
            raise ValueError(
                "VaultOps source-family membership requires one cohort member or one cohort plus two source members"
            )
        if counts["vaultops"] == 3:
            vaultops = [member for member in self.members if member.product == "vaultops"]
            if (
                sum(member.source_ref is None for member in vaultops) != 1
                or sum(member.source_ref is not None for member in vaultops) != 2
                or len({
                    (member.source_ref, member.source_sha256)
                    for member in vaultops if member.source_ref is not None
                }) != 2
            ):
                raise ValueError(
                    "extended VaultOps source-family membership requires one cohort member and two exact source members"
                )
        if len({(member.product, member.record_id) for member in self.members}) != len(self.members):
            raise ValueError("source-family member record references must be unique")
        return self


class SourceFamilyWithdrawalInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    reason: str = Field(min_length=1, max_length=1024)


class SourceFamilyConflict(ValueError):
    """Raised when an immutable source-family identity is reused inconsistently."""


def _canonical(value: dict) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def normalize_members(members: list[dict]) -> list[dict]:
    if not isinstance(members, list) or len(members) not in {len(PRODUCTS), len(PRODUCTS) + 2}:
        raise ValueError(
            "source-family registration requires four product members and optionally two VaultOps source members"
        )
    normalized = []
    for member in members:
        if not isinstance(member, dict) or set(member) != {
            "product", "record_id", "record_digest", "record_version", "source_ref", "source_sha256"
        }:
            raise ValueError("source-family member fields are invalid")
        product = member["product"]
        record_id = member["record_id"]
        digest = member["record_digest"]
        version = member["record_version"]
        source_ref = member["source_ref"]
        source_digest = member["source_sha256"]
        if product not in PRODUCTS:
            raise ValueError("source-family member product is unsupported")
        if not isinstance(record_id, str) or not record_id or len(record_id) > 256:
            raise ValueError("source-family member record_id is invalid")
        if not isinstance(digest, str) or not HEX_DIGEST.fullmatch(digest):
            raise ValueError("source-family member record_digest must be a SHA-256 digest")
        if not isinstance(version, str) or not version or len(version) > 128:
            raise ValueError("source-family member record_version is invalid")
        if (source_ref is None) != (source_digest is None):
            raise ValueError("source-family source_ref and source_sha256 must be supplied together")
        if source_ref is not None:
            if not isinstance(source_ref, str) or not source_ref or len(source_ref) > 256:
                raise ValueError("source-family member source_ref is invalid")
            if not isinstance(source_digest, str) or not HEX_DIGEST.fullmatch(source_digest):
                raise ValueError("source-family member source_sha256 must be a SHA-256 digest")
        normalized.append({
            "product": product,
            "record_id": record_id,
            "record_digest": digest,
            "record_version": version,
            "source_ref": source_ref,
            "source_sha256": source_digest,
        })
    product_counts = {product: sum(member["product"] == product for member in normalized) for product in PRODUCTS}
    if set(product_counts) != PRODUCTS or any(
        product_counts[product] != 1 for product in PRODUCTS - {"vaultops"}
    ):
        raise ValueError("source-family registration requires a base member for every product")
    if product_counts["vaultops"] not in {1, 3}:
        raise ValueError(
            "VaultOps source-family membership requires one cohort member or one cohort plus two source members"
        )
    if product_counts["vaultops"] == 3:
        vaultops = [member for member in normalized if member["product"] == "vaultops"]
        if (
            sum(member["source_ref"] is None for member in vaultops) != 1
            or sum(member["source_ref"] is not None for member in vaultops) != 2
            or len({
                (member["source_ref"], member["source_sha256"])
                for member in vaultops if member["source_ref"] is not None
            }) != 2
        ):
            raise ValueError(
                "extended VaultOps source-family membership requires one cohort member and two exact source members"
            )
    if len({(member["product"], member["record_id"]) for member in normalized}) != len(normalized):
        raise ValueError("source-family member record references must be unique")
    return sorted(normalized, key=lambda item: (item["product"], item["record_id"]))


class SourceFamilyRegistry:
    def __init__(self, engine):
        self.engine = engine

    async def register(
        self,
        tenant_id: str,
        source_family_id: str,
        *,
        authority_ref: str,
        authority_sha256: str,
        registered_by: str,
        members: list[dict],
        now: datetime | None = None,
    ) -> dict:
        if not isinstance(tenant_id, str) or not tenant_id or len(tenant_id) > 256:
            raise ValueError("tenant_id is invalid")
        if not isinstance(source_family_id, str) or not source_family_id or len(source_family_id) > 256:
            raise ValueError("source_family_id is invalid")
        if not isinstance(authority_ref, str) or not authority_ref or len(authority_ref) > 512:
            raise ValueError("authority_ref is invalid")
        if not isinstance(authority_sha256, str) or not HEX_DIGEST.fullmatch(authority_sha256):
            raise ValueError("authority_sha256 must be a SHA-256 digest")
        if not isinstance(registered_by, str) or not registered_by or len(registered_by) > 256:
            raise ValueError("registered_by is invalid")
        normalized_members = normalize_members(members)
        intent = {
            "tenant_id": tenant_id,
            "source_family_id": source_family_id,
            "authority_ref": authority_ref,
            "authority_sha256": authority_sha256,
            "members": normalized_members,
        }
        registration_sha256 = sha256(_canonical(intent).encode("utf-8")).hexdigest()
        current = now or datetime.now(timezone.utc)
        if current.tzinfo is None or current.utcoffset() is None:
            raise ValueError("source-family registration time must include a timezone")
        registered_at = current.astimezone(timezone.utc).isoformat()

        try:
            async with self.engine.begin() as connection:
                await set_tenant_context(connection, tenant_id)
                existing = (
                    await connection.execute(
                        select(source_family_registrations).where(
                            source_family_registrations.c.tenant_id == tenant_id,
                            source_family_registrations.c.source_family_id == source_family_id,
                        )
                    )
                ).mappings().one_or_none()
                if existing is not None:
                    if existing["registration_sha256"] != registration_sha256:
                        raise SourceFamilyConflict("source-family ID is already bound to another registration")
                    return await self._load(connection, tenant_id, source_family_id)
                await connection.execute(insert(source_family_registrations).values(
                    tenant_id=tenant_id,
                    source_family_id=source_family_id,
                    authority_ref=authority_ref,
                    authority_sha256=authority_sha256,
                    registered_by=registered_by,
                    registered_at=registered_at,
                    registration_sha256=registration_sha256,
                ))
                await connection.execute(insert(source_family_members), [
                    {"tenant_id": tenant_id, "source_family_id": source_family_id, **member}
                    for member in normalized_members
                ])
        except IntegrityError as exc:
            raced = await self.get(tenant_id, source_family_id)
            if raced is not None and raced["registration_sha256"] == registration_sha256:
                return raced
            raise SourceFamilyConflict("source-family member is already registered") from exc
        return await self.get(tenant_id, source_family_id)

    async def get(self, tenant_id: str, source_family_id: str) -> dict | None:
        async with self.engine.connect() as connection:
            await set_tenant_context(connection, tenant_id)
            return await self._load(connection, tenant_id, source_family_id)

    async def list_withdrawn(self, tenant_id: str, source_family_ids: set[str]) -> set[str]:
        if not source_family_ids:
            return set()
        async with self.engine.connect() as connection:
            await set_tenant_context(connection, tenant_id)
            rows = await connection.execute(
                select(source_family_withdrawals.c.source_family_id).where(
                    source_family_withdrawals.c.tenant_id == tenant_id,
                    source_family_withdrawals.c.source_family_id.in_(source_family_ids),
                )
            )
            return set(rows.scalars().all())

    async def purge_scottystudio_runs(
        self, tenant_id: str, source_family_id: str
    ) -> int:
        """Purge only registered ScottyStudio records whose identity still matches."""
        now = datetime.now(timezone.utc).isoformat()
        purged = 0
        async with self.engine.begin() as connection:
            await set_tenant_context(connection, tenant_id)
            registration = (
                await connection.execute(
                    select(source_family_registrations.c.registration_sha256).where(
                        source_family_registrations.c.tenant_id == tenant_id,
                        source_family_registrations.c.source_family_id == source_family_id,
                    ).with_for_update()
                )
            ).scalar_one_or_none()
            if registration is None:
                raise ValueError("ScottyStudio family purge requires a registered source family")
            withdrawal = (
                await connection.execute(
                    select(source_family_withdrawals.c.withdrawal_sha256).where(
                        source_family_withdrawals.c.tenant_id == tenant_id,
                        source_family_withdrawals.c.source_family_id == source_family_id,
                    )
                )
            ).scalar_one_or_none()
            if withdrawal is None:
                raise ValueError("ScottyStudio family purge requires a withdrawn source family")
            members = (
                await connection.execute(
                    select(source_family_members).where(
                        source_family_members.c.tenant_id == tenant_id,
                        source_family_members.c.source_family_id == source_family_id,
                        source_family_members.c.product == "scottystudio",
                    )
                )
            ).mappings().all()
            for member in members:
                row = (
                    await connection.execute(
                        select(records.c.revision, records.c.document).where(
                            records.c.tenant == tenant_id,
                            records.c.id == member["record_id"],
                        ).with_for_update()
                    )
                ).mappings().one_or_none()
                if row is None:
                    continue
                document = row["document"]
                run = document.get("run") if isinstance(document, dict) else None
                if (
                    not isinstance(run, dict)
                    or run.get("product") != "scottystudio"
                    or run.get("run_id") != member["record_id"]
                ):
                    continue
                digest = sha256(_canonical(document).encode("utf-8")).hexdigest()
                version = f"run_journal:{row['revision']}"
                if (
                    digest != member["record_digest"]
                    or version != member["record_version"]
                ):
                    continue
                await connection.execute(
                    insert(scottystudio_run_tombstones).values(
                        tenant_id=tenant_id,
                        run_id=member["record_id"],
                        source_family_id=source_family_id,
                        record_sha256=digest,
                        record_version=version,
                        purge_reason="source_family_withdrawn",
                        purged_at=now,
                    )
                )
                deleted = await connection.execute(
                    delete(records).where(
                        records.c.tenant == tenant_id,
                        records.c.id == member["record_id"],
                        records.c.revision == row["revision"],
                    )
                )
                if deleted.rowcount == 1:
                    purged += 1
        return purged

    async def _load(self, connection, tenant_id: str, source_family_id: str) -> dict | None:
        registration = (
            await connection.execute(
                select(source_family_registrations).where(
                    source_family_registrations.c.tenant_id == tenant_id,
                    source_family_registrations.c.source_family_id == source_family_id,
                )
            )
        ).mappings().one_or_none()
        if registration is None:
            return None
        members = (
            await connection.execute(
                select(source_family_members).where(
                    source_family_members.c.tenant_id == tenant_id,
                    source_family_members.c.source_family_id == source_family_id,
                ).order_by(
                    source_family_members.c.product,
                    source_family_members.c.record_id,
                )
            )
        ).mappings().all()
        withdrawal = (
            await connection.execute(
                select(source_family_withdrawals).where(
                    source_family_withdrawals.c.tenant_id == tenant_id,
                    source_family_withdrawals.c.source_family_id == source_family_id,
                )
            )
        ).mappings().one_or_none()
        return {
            **dict(registration),
            "members": [dict(member) for member in members],
            "status": "withdrawn" if withdrawal else "active",
            "withdrawal": dict(withdrawal) if withdrawal else None,
            "owner_attestation_recorded": True,
            "member_records_resolved": False,
            "external_provenance_verified": False,
        }

    async def withdraw(
        self, tenant_id: str, source_family_id: str, *, withdrawn_by: str, reason: str,
        now: datetime | None = None,
    ) -> dict | None:
        current = now or datetime.now(timezone.utc)
        if current.tzinfo is None or current.utcoffset() is None:
            raise ValueError("source-family withdrawal time must include a timezone")
        if not isinstance(withdrawn_by, str) or not withdrawn_by or len(withdrawn_by) > 256:
            raise ValueError("withdrawn_by is invalid")
        if not isinstance(reason, str) or not reason.strip() or len(reason) > 1024:
            raise ValueError("source-family withdrawal reason is invalid")
        try:
            async with self.engine.begin() as connection:
                await set_tenant_context(connection, tenant_id)
                registration = (
                    await connection.execute(
                        select(source_family_registrations.c.registration_sha256).where(
                            source_family_registrations.c.tenant_id == tenant_id,
                            source_family_registrations.c.source_family_id == source_family_id,
                        ).with_for_update()
                    )
                ).scalar_one_or_none()
                if registration is None:
                    return None
                existing = (
                    await connection.execute(
                        select(source_family_withdrawals).where(
                            source_family_withdrawals.c.tenant_id == tenant_id,
                            source_family_withdrawals.c.source_family_id == source_family_id,
                        )
                    )
                ).mappings().one_or_none()
                if existing is None:
                    withdrawn_at = current.astimezone(timezone.utc).isoformat()
                    withdrawal = {
                        "tenant_id": tenant_id,
                        "source_family_id": source_family_id,
                        "withdrawn_by": withdrawn_by,
                        "withdrawn_at": withdrawn_at,
                        "reason": reason.strip(),
                        "registration_sha256": registration,
                    }
                    withdrawal_sha256 = sha256(_canonical(withdrawal).encode("utf-8")).hexdigest()
                    await connection.execute(insert(source_family_withdrawals).values(
                        tenant_id=tenant_id,
                        source_family_id=source_family_id,
                        withdrawn_by=withdrawn_by,
                        withdrawn_at=withdrawn_at,
                        reason=reason.strip(),
                        withdrawal_sha256=withdrawal_sha256,
                    ))
        except IntegrityError:
            # Concurrent owner retries can race on the immutable withdrawal key.
            raced = await self.get(tenant_id, source_family_id)
            if raced is None or raced["status"] != "withdrawn":
                raise
            return raced
        return await self.get(tenant_id, source_family_id)

    async def resolve(self, tenant_id: str, source_family_id: str, members: list[dict]) -> dict:
        expected = normalize_members(members)
        registered = await self.get(tenant_id, source_family_id)
        if registered is None:
            return {"status": "unavailable", "reason": "source_family_not_registered"}
        if registered["status"] != "active":
            return {"status": "revoked", "reason": "source_family_withdrawn"}
        actual = normalize_members([
            {key: member[key] for key in (
                "product", "record_id", "record_digest", "record_version", "source_ref", "source_sha256"
            )}
            for member in registered["members"]
        ])
        if expected != actual:
            return {
                "status": "claim_mismatch",
                "reason": "source_family_member_mismatch",
                "member_records_resolved": False,
            }
        return {
            "status": "registered_claim_match",
            "registration_sha256": registered["registration_sha256"],
            "member_records_resolved": False,
            "external_provenance_verified": False,
        }

    async def resolve_verified_records(
        self, tenant_id: str, source_family_id: str, checks: list[dict]
    ) -> dict:
        """Compare an owner claim with server-verified persisted record identities."""
        registered = await self.get(tenant_id, source_family_id)
        if registered is None:
            return {"status": "unavailable", "reason": "source_family_not_registered"}
        if registered["status"] != "active":
            return {"status": "revoked", "reason": "source_family_withdrawn"}
        if not isinstance(checks, list) or len(checks) != len(PRODUCTS):
            return {"status": "unresolved", "reason": "four_product_checks_required"}
        if {check.get("product") for check in checks if isinstance(check, dict)} != PRODUCTS:
            return {"status": "unresolved", "reason": "four_distinct_product_checks_required"}
        if any(
            not isinstance(check, dict)
            or check.get("record_integrity_status") != "matched"
            for check in checks
        ):
            return {"status": "unresolved", "reason": "persisted_record_check_unmatched"}

        actual_members = []
        for check in checks:
            record_digest = check.get("record_digest")
            record_version = check.get("record_version")
            record_id = check.get("record_id")
            if not all(isinstance(value, str) and value for value in (
                record_digest, record_version, record_id
            )):
                return {
                    "status": "unresolved",
                    "reason": "persisted_record_identity_incomplete",
                    "product": check.get("product"),
                }
            actual_members.append({
                "product": check["product"],
                "record_id": record_id,
                "record_digest": record_digest,
                "record_version": record_version,
                "source_ref": check.get("source_ref"),
                "source_sha256": check.get("source_sha256"),
            })

        try:
            actual = normalize_members(actual_members)
        except ValueError:
            return {"status": "unresolved", "reason": "persisted_record_identity_invalid"}
        claimed = normalize_members([
            {key: member[key] for key in (
                "product", "record_id", "record_digest", "record_version", "source_ref", "source_sha256"
            )}
            for member in registered["members"]
        ])
        if len(claimed) == len(PRODUCTS):
            claimed_core = claimed
            source_members = []
        else:
            claimed_core = [
                member for member in claimed
                if member["product"] != "vaultops" or member["source_ref"] is None
            ]
            source_members = [
                member for member in claimed
                if member["product"] == "vaultops" and member["source_ref"] is not None
            ]
        resolved_sources = next(
            (check.get("source_bindings") for check in checks if check.get("product") == "vaultops"),
            None,
        )
        source_member_bindings = {
            (member["source_ref"], member["source_sha256"]) for member in source_members
        }
        resolved_source_bindings = {
            (binding.get("source_ref"), binding.get("source_sha256"))
            for binding in resolved_sources
            if isinstance(binding, dict)
        } if isinstance(resolved_sources, list) else set()
        if (
            actual != claimed_core
            or (source_members and source_member_bindings != resolved_source_bindings)
        ):
            return {
                "status": "claim_mismatch",
                "reason": "source_family_member_mismatch",
                "registration_sha256": registered["registration_sha256"],
                "member_records_resolved": False,
                "external_provenance_verified": False,
            }
        return {
            "status": "verified_records_match",
            "registration_sha256": registered["registration_sha256"],
            "member_records_resolved": True,
            "external_provenance_verified": False,
        }
