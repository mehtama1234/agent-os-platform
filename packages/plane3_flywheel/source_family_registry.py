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
    source_family_member_extensions,
    source_family_registrations,
    source_family_source_authorizations,
    source_family_withdrawals,
    scottystudio_run_tombstones,
)
from packages.plane3_flywheel.withdrawal_cleanup import insert_start_event_async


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


class SourceFamilySourceBindingInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    source_ref: str = Field(min_length=1, max_length=256)
    source_sha256: str = Field(pattern=r"^[a-f0-9]{64}$")


class SourceFamilySourceAuthorizationInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    authority_ref: str = Field(min_length=1, max_length=512)
    authority_sha256: str = Field(pattern=r"^[a-f0-9]{64}$")
    sources: list[SourceFamilySourceBindingInput] = Field(min_length=1, max_length=64)

    @model_validator(mode="after")
    def require_distinct_sources(self):
        normalize_source_bindings([source.model_dump() for source in self.sources])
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
                "source-family registration requires exactly four product members and optionally two VaultOps source members"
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
        if not isinstance(product, str) or product not in PRODUCTS:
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


def _member_projection(member: dict) -> dict:
    return {key: member[key] for key in (
        "product", "record_id", "record_digest", "record_version", "source_ref", "source_sha256"
    )}


def _membership_digest(members: list[dict]) -> str:
    normalized = (
        normalize_members([_member_projection(member) for member in members])
        if members else []
    )
    return sha256(_canonical({"members": normalized}).encode("utf-8")).hexdigest()


def normalize_source_bindings(sources: list[dict]) -> list[dict]:
    if not isinstance(sources, list) or not 1 <= len(sources) <= 64:
        raise ValueError("source-family authorization requires one to 64 source bindings")
    normalized = []
    for source in sources:
        if not isinstance(source, dict) or set(source) != {"source_ref", "source_sha256"}:
            raise ValueError("source-family source binding fields are invalid")
        source_ref = source["source_ref"]
        source_sha256 = source["source_sha256"]
        if not isinstance(source_ref, str) or not source_ref or len(source_ref) > 256:
            raise ValueError("source-family source_ref is invalid")
        if not isinstance(source_sha256, str) or not HEX_DIGEST.fullmatch(source_sha256):
            raise ValueError("source-family source_sha256 must be a SHA-256 digest")
        normalized.append({"source_ref": source_ref, "source_sha256": source_sha256})
    normalized.sort(key=lambda item: (item["source_ref"], item["source_sha256"]))
    if len({(item["source_ref"], item["source_sha256"]) for item in normalized}) != len(normalized):
        raise ValueError("source-family source bindings must be distinct")
    return normalized


def _source_authorization_payload(row: dict, sources: list[dict]) -> dict:
    return {
        "tenant_id": row["tenant_id"],
        "source_family_id": row["source_family_id"],
        "registration_sha256": row["registration_sha256"],
        "authority_ref": row["authority_ref"],
        "authority_sha256": row["authority_sha256"],
        "authorized_by": row["authorized_by"],
        "authorized_at": row["authorized_at"],
        "source_index": row["source_index"],
        "source": sources[0],
    }


def source_family_source_authorization_valid(registration: dict, authorization_rows: list[dict]) -> bool:
    try:
        if not isinstance(authorization_rows, list) or not authorization_rows:
            return False
        sources = normalize_source_bindings([
            {"source_ref": row["source_ref"], "source_sha256": row["source_sha256"]}
            for row in authorization_rows
        ])
        if len({(item["source_ref"], item["source_sha256"]) for item in sources}) != len(authorization_rows):
            return False
        ordered_rows = sorted(authorization_rows, key=lambda row: row["source_index"])
        common_keys = (
            "tenant_id", "source_family_id", "registration_sha256",
            "authority_ref", "authority_sha256",
        )
        for index, row in enumerate(ordered_rows):
            if (
                row["source_index"] != index
                or any(row[key] != ordered_rows[0][key] for key in common_keys)
                or row["tenant_id"] != registration["tenant_id"]
                or row["source_family_id"] != registration["source_family_id"]
                or row["registration_sha256"] != registration["registration_sha256"]
                or row["authority_ref"] != registration["authority_ref"]
                or row["authority_sha256"] != registration["authority_sha256"]
            ):
                return False
            source = {"source_ref": row["source_ref"], "source_sha256": row["source_sha256"]}
            payload = _source_authorization_payload(row, [source])
            if sha256(_canonical(payload).encode("utf-8")).hexdigest() != row["authorization_sha256"]:
                return False
        return True
    except (KeyError, TypeError, ValueError, RecursionError):
        return False


def _row_dict(row):
    return dict(getattr(row, "_mapping", row))


def _source_family_authorization_result(registration, withdrawal, authorization_rows, source_ref, source_sha256):
    if registration is None or withdrawal is not None:
        return False
    rows = [_row_dict(row) for row in authorization_rows]
    if not rows or not source_family_source_authorization_valid(_row_dict(registration), rows):
        return False
    return any(
        row["source_ref"] == source_ref and row["source_sha256"] == source_sha256
        for row in rows
    )


def source_family_source_authorized(
    connection, tenant_id: str, source_family_id: str,
    source_ref: str, source_sha256: str,
) -> bool:
    """Synchronously verify a source claim for synchronous product stores."""
    registration = connection.execute(
        select(source_family_registrations).where(
            source_family_registrations.c.tenant_id == tenant_id,
            source_family_registrations.c.source_family_id == source_family_id,
        )
    ).mappings().one_or_none()
    withdrawal = connection.execute(
        select(source_family_withdrawals.c.withdrawal_sha256).where(
            source_family_withdrawals.c.tenant_id == tenant_id,
            source_family_withdrawals.c.source_family_id == source_family_id,
        )
    ).scalar_one_or_none()
    authorization_rows = connection.execute(
        select(source_family_source_authorizations).where(
            source_family_source_authorizations.c.tenant_id == tenant_id,
            source_family_source_authorizations.c.source_family_id == source_family_id,
        )
    ).mappings().all()
    return _source_family_authorization_result(
        registration, withdrawal, authorization_rows, source_ref, source_sha256
    )


async def async_source_family_source_authorized(
    connection, tenant_id: str, source_family_id: str,
    source_ref: str, source_sha256: str,
) -> bool:
    registration = (
        await connection.execute(
            select(source_family_registrations).where(
                source_family_registrations.c.tenant_id == tenant_id,
                source_family_registrations.c.source_family_id == source_family_id,
            )
        )
    ).mappings().one_or_none()
    withdrawal = await connection.scalar(
        select(source_family_withdrawals.c.withdrawal_sha256).where(
            source_family_withdrawals.c.tenant_id == tenant_id,
            source_family_withdrawals.c.source_family_id == source_family_id,
        )
    )
    authorization_rows = (
        await connection.execute(
            select(source_family_source_authorizations).where(
                source_family_source_authorizations.c.tenant_id == tenant_id,
                source_family_source_authorizations.c.source_family_id == source_family_id,
            )
        )
    ).mappings().all()
    return _source_family_authorization_result(
        registration, withdrawal, authorization_rows, source_ref, source_sha256
    )


class SourceFamilyRegistry:
    def __init__(self, engine):
        self.engine = engine

    async def _persist_source_authorization(
        self, connection, registration, *, authorized_by: str, authorized_at: str,
        sources: list[dict],
    ):
        normalized = normalize_source_bindings(sources)
        existing = (
            await connection.execute(
                select(source_family_source_authorizations).where(
                    source_family_source_authorizations.c.tenant_id == registration["tenant_id"],
                    source_family_source_authorizations.c.source_family_id == registration["source_family_id"],
                )
            )
        ).mappings().all()
        existing = [dict(row) for row in existing]
        if existing:
            if not source_family_source_authorization_valid(dict(registration), existing):
                raise SourceFamilyConflict("source-family source authorization requires owner review")
        existing_sources = {
            (row["source_ref"], row["source_sha256"]) for row in existing
        }
        additions = [
            source for source in normalized
            if (source["source_ref"], source["source_sha256"]) not in existing_sources
        ]
        if not additions:
            return existing
        new_rows = []
        for source in additions:
            authorization = {
                "tenant_id": registration["tenant_id"],
                "source_family_id": registration["source_family_id"],
                "source_index": len(existing) + len(new_rows),
                "registration_sha256": registration["registration_sha256"],
                "authority_ref": registration["authority_ref"],
                "authority_sha256": registration["authority_sha256"],
                "authorized_by": authorized_by,
                "authorized_at": authorized_at,
                "source_ref": source["source_ref"],
                "source_sha256": source["source_sha256"],
            }
            authorization["authorization_sha256"] = sha256(
                _canonical(_source_authorization_payload(authorization, [source])).encode("utf-8")
            ).hexdigest()
            new_rows.append(authorization)
        await connection.execute(
            insert(source_family_source_authorizations), new_rows
        )
        return existing + new_rows

    async def authorize_sources(
        self,
        tenant_id: str,
        source_family_id: str,
        *,
        authority_ref: str,
        authority_sha256: str,
        authorized_by: str,
        sources: list[dict],
        now: datetime | None = None,
    ) -> dict:
        """Create an exact-source authorization anchor before product records exist."""
        if not isinstance(tenant_id, str) or not tenant_id or len(tenant_id) > 256:
            raise ValueError("tenant_id is invalid")
        if not isinstance(source_family_id, str) or not source_family_id or len(source_family_id) > 256:
            raise ValueError("source_family_id is invalid")
        if not isinstance(authority_ref, str) or not authority_ref or len(authority_ref) > 512:
            raise ValueError("authority_ref is invalid")
        if not HEX_DIGEST.fullmatch(authority_sha256):
            raise ValueError("authority_sha256 must be a SHA-256 digest")
        if not isinstance(authorized_by, str) or not authorized_by or len(authorized_by) > 256:
            raise ValueError("authorized_by is invalid")
        normalized_sources = normalize_source_bindings(sources)
        current = now or datetime.now(timezone.utc)
        if current.tzinfo is None or current.utcoffset() is None:
            raise ValueError("source-family authorization time must include a timezone")
        authorized_at = current.astimezone(timezone.utc).isoformat()
        empty_intent = {
            "tenant_id": tenant_id,
            "source_family_id": source_family_id,
            "authority_ref": authority_ref,
            "authority_sha256": authority_sha256,
            "members": [],
        }
        empty_registration_sha256 = sha256(
            _canonical(empty_intent).encode("utf-8")
        ).hexdigest()
        try:
            async with self.engine.begin() as connection:
                await set_tenant_context(connection, tenant_id)
                registration = (
                    await connection.execute(
                        select(source_family_registrations).where(
                            source_family_registrations.c.tenant_id == tenant_id,
                            source_family_registrations.c.source_family_id == source_family_id,
                        ).with_for_update()
                    )
                ).mappings().one_or_none()
                if registration is None:
                    registration_sha256 = empty_registration_sha256
                    await connection.execute(
                        insert(source_family_registrations).values(
                            tenant_id=tenant_id,
                            source_family_id=source_family_id,
                            authority_ref=authority_ref,
                            authority_sha256=authority_sha256,
                            registered_by=authorized_by,
                            registered_at=authorized_at,
                            registration_sha256=registration_sha256,
                            initial_members_json=[],
                        )
                    )
                    registration = {
                        **empty_intent,
                        "registration_sha256": registration_sha256,
                    }
                else:
                    if (
                        registration["authority_ref"] != authority_ref
                        or registration["authority_sha256"] != authority_sha256
                    ):
                        raise SourceFamilyConflict(
                            "source-family ID is already bound to another authority"
                        )
                    registration_sha256 = registration["registration_sha256"]
                withdrawal = await connection.scalar(
                    select(source_family_withdrawals.c.withdrawal_sha256).where(
                        source_family_withdrawals.c.tenant_id == tenant_id,
                        source_family_withdrawals.c.source_family_id == source_family_id,
                    )
                )
                if withdrawal is not None:
                    raise SourceFamilyConflict("withdrawn source-family authorization cannot be added")
                existing = (
                    await connection.execute(
                        select(source_family_source_authorizations).where(
                            source_family_source_authorizations.c.tenant_id == tenant_id,
                            source_family_source_authorizations.c.source_family_id == source_family_id,
                        )
                    )
                ).mappings().all()
                existing = [dict(row) for row in existing]
                if existing:
                    if not source_family_source_authorization_valid(dict(registration), existing):
                        raise SourceFamilyConflict(
                            "source-family source authorization requires owner review"
                        )
                await self._persist_source_authorization(
                    connection,
                    dict(registration),
                    authorized_by=authorized_by,
                    authorized_at=authorized_at,
                    sources=normalized_sources,
                )
        except IntegrityError as exc:
            raced = await self.get(tenant_id, source_family_id)
            if (
                raced is not None
                and raced.get("source_authorization_status") == "verified"
                and {
                    (source["source_ref"], source["source_sha256"])
                    for source in raced["source_authorization"]["sources"]
                }
                >= {
                    (source["source_ref"], source["source_sha256"])
                    for source in normalized_sources
                }
            ):
                return raced
            raise SourceFamilyConflict("source-family source authorization already exists") from exc
        return await self.get(tenant_id, source_family_id)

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
                        ).with_for_update()
                    )
                ).mappings().one_or_none()
                if existing is not None:
                    current_record = await self._load(connection, tenant_id, source_family_id)
                    if current_record["member_lineage_status"] != "verified":
                        raise SourceFamilyConflict(
                            "source-family membership chain requires owner review"
                        )
                    if existing["registration_sha256"] == registration_sha256:
                        return current_record
                    if (
                        existing["authority_ref"] != authority_ref
                        or existing["authority_sha256"] != authority_sha256
                    ):
                        raise SourceFamilyConflict(
                            "source-family ID is already bound to another authority"
                        )
                    authorization_status = current_record["source_authorization_status"]
                    if authorization_status == "review_required":
                        raise SourceFamilyConflict(
                            "source-family source authorization requires owner review"
                        )
                    authorized_sources = None
                    if authorization_status == "verified":
                        authorized_sources = {
                            (source["source_ref"], source["source_sha256"])
                            for source in current_record["source_authorization"]["sources"]
                        }
                        proposed_sources = {
                            (member["source_ref"], member["source_sha256"])
                            for member in normalized_members
                            if member["source_ref"] is not None
                        }
                        if proposed_sources != authorized_sources:
                            raise SourceFamilyConflict(
                                "product membership must preserve the exact authorized source bindings"
                            )
                    prior_members = [
                        _member_projection(member)
                        for member in current_record["members"]
                    ]
                    prior_by_key = {
                        (member["product"], member["record_id"]): member
                        for member in prior_members
                    }
                    requested_by_key = {
                        (member["product"], member["record_id"]): member
                        for member in normalized_members
                    }
                    if any(
                        requested_by_key.get(key) != member
                        for key, member in prior_by_key.items()
                    ):
                        raise SourceFamilyConflict(
                            "source-family extensions cannot replace or remove members"
                        )
                    additions = [
                        member for member in normalized_members
                        if (member["product"], member["record_id"]) not in prior_by_key
                    ]
                    if not additions:
                        if requested_by_key == prior_by_key:
                            return current_record
                        raise SourceFamilyConflict(
                            "source-family ID is already bound to another membership"
                        )
                    if current_record["status"] != "active":
                        raise SourceFamilyConflict(
                            "withdrawn source-family membership cannot be extended"
                        )
                    prior_digest = current_record["membership_sha256"]
                    added_digest = sha256(
                        _canonical({"members": additions}).encode("utf-8")
                    ).hexdigest()
                    sequence = len(current_record["member_extensions"]) + 1
                    extension = {
                        "tenant_id": tenant_id,
                        "source_family_id": source_family_id,
                        "sequence": sequence,
                        "previous_membership_sha256": prior_digest,
                        "added_members_sha256": added_digest,
                        "added_members_json": additions,
                        "added_by": registered_by,
                        "added_at": registered_at,
                    }
                    extension["extension_sha256"] = sha256(
                        _canonical(extension).encode("utf-8")
                    ).hexdigest()
                    withdrawal = await connection.scalar(
                        select(source_family_withdrawals.c.withdrawal_sha256).where(
                            source_family_withdrawals.c.tenant_id == tenant_id,
                            source_family_withdrawals.c.source_family_id == source_family_id,
                        )
                    )
                    if withdrawal is not None:
                        raise SourceFamilyConflict(
                            "withdrawn source-family membership cannot be extended"
                        )
                    await connection.execute(
                        insert(source_family_member_extensions).values(**extension)
                    )
                    await connection.execute(insert(source_family_members), [
                        {"tenant_id": tenant_id, "source_family_id": source_family_id, **member}
                        for member in additions
                    ])
                    if authorization_status == "unavailable":
                        proposed_pairs = sorted({
                            (member["source_ref"], member["source_sha256"])
                            for member in normalized_members
                            if member["source_ref"] is not None
                        })
                        if proposed_pairs:
                            await self._persist_source_authorization(
                                connection,
                                dict(existing),
                                authorized_by=registered_by,
                                authorized_at=registered_at,
                                sources=[
                                    {"source_ref": source_ref, "source_sha256": source_sha256}
                                    for source_ref, source_sha256 in proposed_pairs
                                ],
                            )
                    return await self._load(connection, tenant_id, source_family_id)
                await connection.execute(insert(source_family_registrations).values(
                    tenant_id=tenant_id,
                    source_family_id=source_family_id,
                    authority_ref=authority_ref,
                    authority_sha256=authority_sha256,
                    registered_by=registered_by,
                    registered_at=registered_at,
                    registration_sha256=registration_sha256,
                    initial_members_json=normalized_members,
                ))
                await connection.execute(insert(source_family_members), [
                    {"tenant_id": tenant_id, "source_family_id": source_family_id, **member}
                    for member in normalized_members
                ])
                source_pairs = sorted({
                    (member["source_ref"], member["source_sha256"])
                    for member in normalized_members
                    if member["source_ref"] is not None
                })
                if source_pairs:
                    registration = {
                        "tenant_id": tenant_id,
                        "source_family_id": source_family_id,
                        "authority_ref": authority_ref,
                        "authority_sha256": authority_sha256,
                        "registration_sha256": registration_sha256,
                    }
                    await self._persist_source_authorization(
                        connection,
                        registration,
                        authorized_by=registered_by,
                        authorized_at=registered_at,
                        sources=[
                            {"source_ref": source_ref, "source_sha256": source_sha256}
                            for source_ref, source_sha256 in source_pairs
                        ],
                    )
        except IntegrityError as exc:
            raced = await self.get(tenant_id, source_family_id)
            if raced is not None and raced["registration_sha256"] == registration_sha256:
                return raced
            if (
                raced is not None
                and raced["authority_ref"] == authority_ref
                and raced["authority_sha256"] == authority_sha256
                and raced["member_lineage_status"] == "verified"
                and {
                    (member["product"], member["record_id"]): _member_projection(member)
                    for member in raced["members"]
                } == {
                    (member["product"], member["record_id"]): member
                    for member in normalized_members
                }
            ):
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
        extensions = (
            await connection.execute(
                select(source_family_member_extensions).where(
                    source_family_member_extensions.c.tenant_id == tenant_id,
                    source_family_member_extensions.c.source_family_id == source_family_id,
                ).order_by(source_family_member_extensions.c.sequence)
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
        chain_digest = None
        member_lineage_status = "review_required"
        try:
            initial_payload = registration["initial_members_json"]
            initial = normalize_members(initial_payload) if initial_payload else []
            initial_intent = {
                "tenant_id": tenant_id,
                "source_family_id": source_family_id,
                "authority_ref": registration["authority_ref"],
                "authority_sha256": registration["authority_sha256"],
                "members": initial,
            }
            expected_initial_digest = sha256(
                _canonical(initial_intent).encode("utf-8")
            ).hexdigest()
            if expected_initial_digest != registration["registration_sha256"]:
                raise ValueError("initial family digest mismatch")
            chained = list(initial)
            chain_digest = _membership_digest(chained)
            for sequence, extension_row in enumerate(extensions, start=1):
                extension = dict(extension_row)
                additions = extension["added_members_json"]
                if (
                    extension["sequence"] != sequence
                    or extension["previous_membership_sha256"] != chain_digest
                    or not isinstance(additions, list)
                    or not additions
                    or sha256(_canonical({"members": additions}).encode("utf-8")).hexdigest()
                    != extension["added_members_sha256"]
                ):
                    raise ValueError("invalid family extension chain")
                unsigned_extension = {
                    key: extension[key]
                    for key in (
                        "tenant_id", "source_family_id", "sequence",
                        "previous_membership_sha256", "added_members_sha256",
                        "added_members_json", "added_by", "added_at",
                    )
                }
                if sha256(_canonical(unsigned_extension).encode("utf-8")).hexdigest() != extension["extension_sha256"]:
                    raise ValueError("family extension digest mismatch")
                prior_keys = {(member["product"], member["record_id"]) for member in chained}
                if any(
                    (member.get("product"), member.get("record_id")) in prior_keys
                    for member in additions
                ):
                    raise ValueError("family extension repeats a member")
                chained = normalize_members(chained + additions)
                chain_digest = _membership_digest(chained)
            actual_payload = [_member_projection(dict(member)) for member in members]
            actual = normalize_members(actual_payload) if actual_payload else []
            if actual != chained:
                raise ValueError("family member rows do not match the attested chain")
            if withdrawal is not None:
                withdrawal_payload = {
                    key: withdrawal[key]
                    for key in (
                        "tenant_id", "source_family_id", "withdrawn_by", "withdrawn_at",
                        "reason", "registration_sha256", "membership_sha256",
                    )
                }
                if (
                    withdrawal["registration_sha256"] != registration["registration_sha256"]
                    or withdrawal["membership_sha256"] != chain_digest
                    or sha256(_canonical(withdrawal_payload).encode("utf-8")).hexdigest()
                    != withdrawal["withdrawal_sha256"]
                ):
                    raise ValueError("withdrawal does not bind the current membership")
            member_lineage_status = "verified"
        except (KeyError, TypeError, ValueError, RecursionError):
            chain_digest = None
        source_authorization_rows = (
            await connection.execute(
                select(source_family_source_authorizations).where(
                    source_family_source_authorizations.c.tenant_id == tenant_id,
                    source_family_source_authorizations.c.source_family_id == source_family_id,
                )
            )
        ).mappings().all()
        source_authorization_rows = [dict(row) for row in source_authorization_rows]
        source_authorization_status = (
            "unavailable" if not source_authorization_rows else
            "verified" if source_family_source_authorization_valid(dict(registration), source_authorization_rows)
            else "review_required"
        )
        source_authorization = None
        if source_authorization_status == "verified":
            source_authorization = {
                "sources": normalize_source_bindings([
                    {"source_ref": row["source_ref"], "source_sha256": row["source_sha256"]}
                    for row in source_authorization_rows
                ]),
                "authorization_sha256": source_authorization_rows[0]["authorization_sha256"],
                "authorized_by": source_authorization_rows[0]["authorized_by"],
                "authorized_at": source_authorization_rows[0]["authorized_at"],
            }
        return {
            **dict(registration),
            "members": [dict(member) for member in members],
            "member_extensions": [dict(extension) for extension in extensions],
            "membership_sha256": chain_digest,
            "member_lineage_status": member_lineage_status,
            "source_authorization": source_authorization,
            "source_authorization_status": source_authorization_status,
            "status": "withdrawn" if withdrawal else "active",
            "withdrawal": dict(withdrawal) if withdrawal else None,
            "withdrawal_integrity_status": (
                "verified" if withdrawal is None or member_lineage_status == "verified"
                else "review_required"
            ),
            "owner_attestation_recorded": True,
            "member_records_resolved": False,
            "external_provenance_verified": False,
        }

    async def withdraw(
        self, tenant_id: str, source_family_id: str, *, withdrawn_by: str, reason: str,
        now: datetime | None = None, start_cleanup_attempt: bool = False,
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
                        select(source_family_registrations).where(
                            source_family_registrations.c.tenant_id == tenant_id,
                            source_family_registrations.c.source_family_id == source_family_id,
                        ).with_for_update()
                    )
                ).mappings().one_or_none()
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
                    family_before_withdrawal = await self._load(
                        connection, tenant_id, source_family_id
                    )
                    if family_before_withdrawal["member_lineage_status"] != "verified":
                        raise ValueError("source-family membership chain requires owner review")
                    withdrawal = {
                        "tenant_id": tenant_id,
                        "source_family_id": source_family_id,
                        "withdrawn_by": withdrawn_by,
                        "withdrawn_at": withdrawn_at,
                        "reason": reason.strip(),
                        "registration_sha256": registration["registration_sha256"],
                        "membership_sha256": family_before_withdrawal["membership_sha256"],
                    }
                    withdrawal_sha256 = sha256(_canonical(withdrawal).encode("utf-8")).hexdigest()
                    withdrawal = {**withdrawal, "withdrawal_sha256": withdrawal_sha256}
                    await connection.execute(
                        insert(source_family_withdrawals).values(**withdrawal)
                    )
                    existing = withdrawal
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
                cleanup_attempt = (
                    await insert_start_event_async(
                        connection, tenant_id, "source_family", source_family_id
                    )
                    if start_cleanup_attempt
                    else None
                )
        except IntegrityError:
            # Concurrent owner retries can race on the immutable withdrawal key.
            raced = await self.get(tenant_id, source_family_id)
            if raced is None or raced["status"] != "withdrawn":
                raise
            return raced
        result = {
            **dict(registration),
            "members": [dict(member) for member in members],
            "membership_sha256": _membership_digest([dict(member) for member in members]),
            "member_lineage_status": "verified",
            "status": "withdrawn",
            "withdrawal": dict(existing),
            "withdrawal_integrity_status": "verified",
            "owner_attestation_recorded": True,
            "member_records_resolved": False,
            "external_provenance_verified": False,
        }
        if cleanup_attempt is not None:
            result["_cleanup_attempt_start"] = cleanup_attempt
        return result

    async def resolve(self, tenant_id: str, source_family_id: str, members: list[dict]) -> dict:
        expected = normalize_members(members)
        registered = await self.get(tenant_id, source_family_id)
        if registered is None:
            return {"status": "unavailable", "reason": "source_family_not_registered"}
        if registered["status"] != "active":
            return {"status": "revoked", "reason": "source_family_withdrawn"}
        if registered["member_lineage_status"] != "verified":
            return {"status": "unresolved", "reason": "source_family_membership_review_required"}
        if len(registered["members"]) not in {len(PRODUCTS), len(PRODUCTS) + 2}:
            return {"status": "unresolved", "reason": "source_family_membership_incomplete"}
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
        if registered["member_lineage_status"] != "verified":
            return {"status": "unresolved", "reason": "source_family_membership_review_required"}
        if len(registered["members"]) not in {len(PRODUCTS), len(PRODUCTS) + 2}:
            return {"status": "unresolved", "reason": "source_family_membership_incomplete"}
        if not isinstance(checks, list) or len(checks) != len(PRODUCTS):
            return {"status": "unresolved", "reason": "four_product_checks_required"}
        if any(not isinstance(check, dict) for check in checks):
            return {"status": "unresolved", "reason": "four_distinct_product_checks_required"}
        checked_products = [check.get("product") for check in checks]
        if (
            any(not isinstance(product, str) for product in checked_products)
            or set(checked_products) != PRODUCTS
        ):
            return {"status": "unresolved", "reason": "four_distinct_product_checks_required"}
        if any(
            check.get("record_integrity_status") != "matched"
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
        if source_members:
            if not isinstance(resolved_sources, list) or len(resolved_sources) != len(source_members):
                return {"status": "unresolved", "reason": "vaultops_source_bindings_incomplete"}
            resolved_source_bindings_list = []
            for binding in resolved_sources:
                if not isinstance(binding, dict):
                    return {"status": "unresolved", "reason": "vaultops_source_binding_invalid"}
                source_ref = binding.get("source_ref")
                source_sha256 = binding.get("source_sha256")
                if (
                    not isinstance(source_ref, str)
                    or not source_ref
                    or len(source_ref) > 256
                    or not isinstance(source_sha256, str)
                    or not HEX_DIGEST.fullmatch(source_sha256)
                ):
                    return {"status": "unresolved", "reason": "vaultops_source_binding_invalid"}
                resolved_source_bindings_list.append((source_ref, source_sha256))
            resolved_source_bindings = set(resolved_source_bindings_list)
        else:
            resolved_source_bindings = set()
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
