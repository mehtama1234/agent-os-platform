from __future__ import annotations

import asyncio
import hashlib
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

import pytest
from sqlalchemy import delete, update
from sqlalchemy.exc import IntegrityError

from packages.core.database import Journal, set_tenant_context, source_family_registrations
from packages.plane3_flywheel.source_family_registry import (
    SourceFamilyConflict,
    SourceFamilyRegistry,
)
from packages.plane3_flywheel.integrity_index import (
    IntegrityReceiptConflict,
    TrajectoryIntegrityIndex,
)


def _members():
    return [
        {
            "product": product,
            "record_id": f"record-{product}",
            "record_digest": str(index) * 64,
            "record_version": "v1",
            "source_ref": f"source-{product}",
            "source_sha256": str(index + 4) * 64,
        }
        for index, product in enumerate(
            ("forgeproof", "vaultops", "citedesk", "scottystudio"), start=1
        )
    ]


def test_source_family_registration_is_immutable_tenant_scoped_and_fail_closed(tmp_path):
    async def scenario():
        journal = Journal("sqlite+aiosqlite:///" + (tmp_path / "families.db").as_posix())
        await journal.open()
        registry = SourceFamilyRegistry(journal.engine)
        members = _members()
        created = await registry.register(
            "tenant-a",
            "family-a",
            authority_ref="owner-record-1",
            authority_sha256="a" * 64,
            registered_by="named-owner",
            members=members,
        )
        assert created["status"] == "active"
        assert created["owner_attestation_recorded"] is True
        assert created["member_records_resolved"] is False
        assert created["external_provenance_verified"] is False
        assert len(created["members"]) == 4

        replay = await registry.register(
            "tenant-a",
            "family-a",
            authority_ref="owner-record-1",
            authority_sha256="a" * 64,
            registered_by="named-owner",
            members=list(reversed(members)),
        )
        assert replay["registration_sha256"] == created["registration_sha256"]
        assert (await registry.get("tenant-b", "family-a")) is None

        resolved = await registry.resolve("tenant-a", "family-a", members)
        assert resolved["status"] == "registered_claim_match"
        assert resolved["member_records_resolved"] is False
        assert resolved["external_provenance_verified"] is False
        verified_checks = [
            {
                **member,
                "record_integrity_status": "matched",
            }
            for member in members
        ]
        persisted = await registry.resolve_verified_records(
            "tenant-a", "family-a", verified_checks
        )
        assert persisted["status"] == "verified_records_match"
        assert persisted["member_records_resolved"] is True
        assert persisted["external_provenance_verified"] is False
        mismatch_checks = [dict(check) for check in verified_checks]
        mismatch_checks[0]["record_digest"] = "f" * 64
        mismatch = await registry.resolve_verified_records(
            "tenant-a", "family-a", mismatch_checks
        )
        assert mismatch["status"] == "claim_mismatch"
        assert mismatch["member_records_resolved"] is False
        unavailable = await registry.resolve_verified_records(
            "tenant-a", "family-a", verified_checks[:3]
        )
        assert unavailable["status"] == "unresolved"
        changed = [dict(member) for member in members]
        changed[0]["record_digest"] = "f" * 64
        assert (await registry.resolve("tenant-a", "family-a", changed))["status"] == "claim_mismatch"

        with pytest.raises(SourceFamilyConflict):
            await registry.register(
                "tenant-a",
                "family-a",
                authority_ref="different-owner-record",
                authority_sha256="b" * 64,
                registered_by="named-owner",
                members=members,
            )
        with pytest.raises(SourceFamilyConflict):
            await registry.register(
                "tenant-a",
                "family-b",
                authority_ref="owner-record-2",
                authority_sha256="c" * 64,
                registered_by="named-owner",
                members=members,
            )

        withdrawn = await registry.withdraw(
            "tenant-a",
            "family-a",
            withdrawn_by="named-owner",
            reason="owner withdrew synthetic family authority",
        )
        assert withdrawn["status"] == "withdrawn"
        assert (await registry.resolve("tenant-a", "family-a", members))["status"] == "revoked"
        assert (await registry.resolve_verified_records(
            "tenant-a", "family-a", verified_checks
        ))["status"] == "revoked"
        with pytest.raises(IntegrityError):
            async with journal.engine.begin() as connection:
                await set_tenant_context(connection, "tenant-a")
                await connection.execute(
                    update(source_family_registrations)
                    .where(source_family_registrations.c.source_family_id == "family-a")
                    .values(authority_ref="mutated")
                )
        with pytest.raises(IntegrityError):
            async with journal.engine.begin() as connection:
                await set_tenant_context(connection, "tenant-a")
                await connection.execute(
                    delete(source_family_registrations).where(
                        source_family_registrations.c.source_family_id == "family-a"
                    )
                )
        await journal.engine.dispose()

    asyncio.run(scenario())


def test_source_family_registration_rejects_malformed_authority_and_members(tmp_path):
    async def scenario():
        journal = Journal("sqlite+aiosqlite:///" + (tmp_path / "invalid-families.db").as_posix())
        await journal.open()
        registry = SourceFamilyRegistry(journal.engine)
        with pytest.raises(ValueError, match="authority_sha256"):
            await registry.register(
                "tenant-a", "family-a", authority_ref="owner-record",
                authority_sha256="bad", registered_by="owner", members=_members(),
            )
        with pytest.raises(ValueError, match="exactly four"):
            await registry.register(
                "tenant-a", "family-a", authority_ref="owner-record",
                authority_sha256="a" * 64, registered_by="owner", members=_members()[:3],
            )
        await journal.engine.dispose()

    asyncio.run(scenario())


def test_exact_source_anchor_extends_to_immutable_product_lineage(tmp_path):
    async def scenario():
        journal = Journal("sqlite+aiosqlite:///" + (tmp_path / "staged-family.db").as_posix())
        await journal.open()
        registry = SourceFamilyRegistry(journal.engine)
        sources = [
            {"source_ref": "billing/export-2", "source_sha256": "2" * 64},
            {"source_ref": "tickets/export-1", "source_sha256": "1" * 64},
        ]
        anchor = await registry.authorize_sources(
            "tenant-a",
            "staged-family",
            authority_ref="synthetic-owner-authority",
            authority_sha256="a" * 64,
            authorized_by="named-owner",
            sources=sources,
        )
        assert anchor["status"] == "active"
        assert anchor["source_authorization_status"] == "verified"
        assert anchor["member_lineage_status"] == "verified"
        assert anchor["members"] == []
        assert anchor["source_authorization"]["sources"] == sources
        unresolved = await registry.resolve_verified_records(
            "tenant-a", "staged-family", []
        )
        assert unresolved["status"] == "unresolved"
        assert unresolved["reason"] == "source_family_membership_incomplete"

        members = [
            {
                "product": product,
                "record_id": f"record-{product}",
                "record_digest": hashlib.sha256(product.encode()).hexdigest(),
                "record_version": "synthetic-v1",
                "source_ref": None,
                "source_sha256": None,
            }
            for product in ("forgeproof", "citedesk", "scottystudio")
        ]
        members.append({
            "product": "vaultops",
            "record_id": "study/case-1",
            "record_digest": "3" * 64,
            "record_version": "vaultops-adjudication.v1",
            "source_ref": None,
            "source_sha256": None,
        })
        members.extend(
            {
                "product": "vaultops",
                "record_id": f"source-{index}",
                "record_digest": source["source_sha256"],
                "record_version": "vaultops-source.v1",
                **source,
            }
            for index, source in enumerate(sources, start=1)
        )
        finalized = await registry.register(
            "tenant-a",
            "staged-family",
            authority_ref="synthetic-owner-authority",
            authority_sha256="a" * 64,
            registered_by="named-owner",
            members=members,
        )
        assert finalized["member_lineage_status"] == "verified"
        assert finalized["source_authorization_status"] == "verified"
        assert len(finalized["members"]) == 6
        assert len(finalized["member_extensions"]) == 1
        replay = await registry.register(
            "tenant-a",
            "staged-family",
            authority_ref="synthetic-owner-authority",
            authority_sha256="a" * 64,
            registered_by="named-owner",
            members=list(reversed(members)),
        )
        assert replay["membership_sha256"] == finalized["membership_sha256"]
        assert len(replay["member_extensions"]) == 1

        withdrawn = await registry.withdraw(
            "tenant-a", "staged-family", withdrawn_by="named-owner", reason="withdraw synthetic family"
        )
        assert withdrawn["withdrawal"]["membership_sha256"] == finalized["membership_sha256"]
        assert withdrawn["withdrawal_integrity_status"] == "verified"
        with pytest.raises(SourceFamilyConflict, match="withdrawn"):
            await registry.authorize_sources(
                "tenant-a",
                "staged-family",
                authority_ref="synthetic-owner-authority",
                authority_sha256="a" * 64,
                authorized_by="named-owner",
                sources=[
                    {"source_ref": "new/export-1", "source_sha256": "4" * 64},
                    {"source_ref": "new/export-2", "source_sha256": "5" * 64},
                ],
            )
        await journal.engine.dispose()

    asyncio.run(scenario())


def test_concurrent_source_family_retries_resolve_to_one_immutable_record(tmp_path):
    async def scenario():
        journal = Journal("sqlite+aiosqlite:///" + (tmp_path / "family-retries.db").as_posix())
        await journal.open()
        registry = SourceFamilyRegistry(journal.engine)

        async def register():
            return await registry.register(
                "tenant-a",
                "family-retry",
                authority_ref="owner-record-retry",
                authority_sha256="a" * 64,
                registered_by="named-owner",
                members=_members(),
            )

        first, second = await asyncio.gather(register(), register())
        assert first["registration_sha256"] == second["registration_sha256"]
        assert first["members"] == second["members"]

        async def withdraw(reason):
            return await registry.withdraw(
                "tenant-a",
                "family-retry",
                withdrawn_by="named-owner",
                reason=reason,
            )

        results = await asyncio.gather(withdraw("first retry"), withdraw("second retry"))
        assert all(item["status"] == "withdrawn" for item in results)
        assert results[0]["withdrawal"]["withdrawal_sha256"] == results[1]["withdrawal"]["withdrawal_sha256"]
        await journal.engine.dispose()

    asyncio.run(scenario())


def test_withdrawal_between_verification_and_receipt_commit_is_rejected(tmp_path):
    async def scenario():
        journal = Journal("sqlite+aiosqlite:///" + (tmp_path / "family-receipt-race.db").as_posix())
        await journal.open()
        registry = SourceFamilyRegistry(journal.engine)
        members = _members()
        registration = await registry.register(
            "tenant-a",
            "family-receipt-race",
            authority_ref="synthetic-authority",
            authority_sha256="a" * 64,
            registered_by="named-owner",
            members=members,
        )
        manifest = SimpleNamespace(
            tenant_id="tenant-a",
            trajectory_id="trajectory-receipt-race",
            source_family_id="family-receipt-race",
            retention_until=datetime.now(timezone.utc) + timedelta(days=30),
            evidence=[
                SimpleNamespace(
                    product=member["product"],
                    record_id=member["record_id"],
                    digest=member["record_digest"],
                    version=member["record_version"],
                    source_family_id="family-receipt-race",
                )
                for member in members
            ],
            model_dump=lambda mode="json": {
                "tenant_id": "tenant-a",
                "trajectory_id": "trajectory-receipt-race",
                "source_family_id": "family-receipt-race",
                "evidence": [
                    {key: value for key, value in member.items()}
                    for member in members
                ],
            },
        )
        report = {
            "record_integrity_checks": [
                {
                    "product": member["product"],
                    "record_id": member["record_id"],
                    "record_digest": member["record_digest"],
                    "record_version": member["record_version"],
                    "record_integrity_status": "matched",
                }
                for member in members
            ],
            "source_family_resolution": {
                "status": "verified_records_match",
                "registration_sha256": registration["registration_sha256"],
                "member_records_resolved": True,
                "external_provenance_verified": False,
            },
        }
        await registry.withdraw(
            "tenant-a",
            "family-receipt-race",
            withdrawn_by="named-owner",
            reason="synthetic revocation between verification and receipt",
        )
        index = TrajectoryIntegrityIndex(journal.engine)
        with pytest.raises(IntegrityReceiptConflict):
            await index.record("tenant-a", manifest, report)
        await journal.engine.dispose()

    asyncio.run(scenario())
