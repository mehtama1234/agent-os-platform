from __future__ import annotations

import asyncio
import json
from datetime import datetime, timedelta, timezone

import pytest
from sqlalchemy import delete, insert, select, update
from sqlalchemy.exc import IntegrityError

from packages.core.database import (
    Journal,
    forgeproof_bundle_tombstones,
    forgeproof_bundles,
    source_family_members,
    source_family_registrations,
    set_tenant_context,
)
from packages.plane3_flywheel.retention import purge_expired_forgeproof_bundles
from packages.products.forgeproof.pilot_cage import ForgeProofPilotCage
from scripts.purge_vaultops_retention import run_purge


def test_forgeproof_retention_purge_is_tenant_scoped_and_tombstoned(tmp_path):
    async def scenario():
        database_url = "sqlite+aiosqlite:///" + (tmp_path / "forgeproof-retention.db").as_posix()
        journal = Journal(database_url)
        await journal.open()
        now = datetime.now(timezone.utc)
        async with journal.engine.begin() as connection:
            await set_tenant_context(connection, "tenant-a")
            await connection.execute(insert(source_family_registrations).values(
                tenant_id="tenant-a",
                source_family_id="family-v2",
                authority_ref="synthetic-fixture",
                authority_sha256="a" * 64,
                registered_by="fixture-operator",
                registered_at=now.isoformat(),
                registration_sha256="b" * 64,
            ))
            await connection.execute(insert(source_family_members).values(
                tenant_id="tenant-a",
                source_family_id="family-v2",
                product="forgeproof",
                record_id="synthetic-source-record",
                record_digest="f" * 64,
                record_version="v1",
                source_ref="synthetic-source",
                source_sha256="f" * 64,
            ))
        rows = [
            ("expired", "tenant-a", "a" * 64, (now - timedelta(days=1)).isoformat()),
            ("active", "tenant-a", "b" * 64, (now + timedelta(days=1)).isoformat()),
            ("legacy", "tenant-a", "c" * 64, None),
            ("unbound-no-family", "tenant-a", "6" * 64, (now + timedelta(days=1)).isoformat()),
            ("malformed-payload", "tenant-a", "7" * 64, (now + timedelta(days=1)).isoformat()),
            ("v2-linked", "tenant-a", "e" * 64, (now + timedelta(days=1)).isoformat()),
            ("other-tenant", "tenant-b", "d" * 64, (now - timedelta(days=1)).isoformat()),
        ]
        async with journal.engine.begin() as connection:
            for bundle_id, tenant_id, digest, deadline in rows:
                await set_tenant_context(connection, tenant_id)
                payload = {"source_family_id": "family-a"}
                if bundle_id == "v2-linked":
                    payload = {
                        "proof_schema_version": "forgeproof-proof.v2",
                        "source_family_id": "family-v2",
                        "source_ref": "synthetic-source",
                        "source_sha256": "f" * 64,
                        "purpose_grant_bindings": [
                            {
                                "grant_id": "1" * 32,
                                "purpose": "evaluation",
                                "source_ref": "synthetic-source",
                                "source_sha256": "f" * 64,
                            },
                            {
                                "grant_id": "2" * 32,
                                "purpose": "retention",
                                "source_ref": "synthetic-source",
                                "source_sha256": "f" * 64,
                            },
                        ],
                    }
                elif bundle_id == "unbound-no-family":
                    payload = {
                        "source_ref": "synthetic-source",
                        "source_sha256": "f" * 64,
                    }
                elif bundle_id == "malformed-payload":
                    payload = "{not-json"
                await connection.execute(
                    insert(forgeproof_bundles).values(
                        bundle_id=bundle_id,
                        tenant_id=tenant_id,
                        task_id="synthetic",
                        verified=1,
                        proof_sha256=digest,
                        created_at=now.isoformat(),
                        retention_until=deadline,
                        payload_json=(
                            payload if bundle_id == "malformed-payload" else json.dumps(payload)
                        ),
                    )
                )

        dry_run_result = await run_purge(
            database_url,
            ["tenant-a"],
            apply=False,
            forgeproof_retention_days={"tenant-a": 30},
        )
        dry_run = dry_run_result["tenants"][0]["forgeproof_bundles"]
        assert dry_run["mode"] == "dry_run"
        assert dry_run["expired_candidates"] == 1
        assert dry_run["legacy_deadlines_to_assign"] == 1
        assert dry_run["purged"] == 0
        assert dry_run["status"] == "review_required"
        assert dry_run["lineage_review"]["status"] == "review_required"
        assert dry_run["lineage_review"]["candidate_count"] == 5
        assert {row["bundle_id"] for row in dry_run["lineage_review"]["candidates"]} == {
            "expired", "active", "legacy", "unbound-no-family", "malformed-payload"
        }
        partial = next(
            row for row in dry_run["lineage_review"]["candidates"]
            if row["bundle_id"] == "unbound-no-family"
        )
        assert partial["source_family_id_sha256"] is None
        malformed = next(
            row for row in dry_run["lineage_review"]["candidates"]
            if row["bundle_id"] == "malformed-payload"
        )
        assert malformed["review_reason"] == (
            "payload_invalid_or_exact_source_grant_binding_missing_or_unsupported"
        )
        assert all(
            row["review_reason"] == "exact_source_grant_binding_missing_or_unsupported"
            for row in dry_run["lineage_review"]["candidates"]
            if row["bundle_id"] != "malformed-payload"
        )
        hidden_legacy = ForgeProofPilotCage(
            db_path=tmp_path / "forgeproof-retention.db"
        ).list_bundles("tenant-a")
        assert len(hidden_legacy) == 3

        applied_result = await run_purge(
            database_url,
            ["tenant-a"],
            apply=True,
            forgeproof_retention_days={"tenant-a": 30},
        )
        applied = applied_result["tenants"][0]["forgeproof_bundles"]
        assert applied["status"] == "review_required"
        assert applied["purged"] == 1
        assert applied["legacy_deadlines_assigned"] == 1
        assert applied["missing_tombstones"] == 0
        assert applied["purged_bundle_ids_sha256"] != "0" * 64

        async with journal.engine.connect() as connection:
            await set_tenant_context(connection, "tenant-a")
            remaining_a = set(
                (
                    await connection.execute(
                        select(forgeproof_bundles.c.bundle_id).where(
                            forgeproof_bundles.c.tenant_id == "tenant-a"
                        )
                    )
                ).scalars().all()
            )
            legacy_deadline = (
                await connection.execute(
                    select(forgeproof_bundles.c.retention_until).where(
                        forgeproof_bundles.c.tenant_id == "tenant-a",
                        forgeproof_bundles.c.bundle_id == "legacy",
                    )
                )
            ).scalar_one()
            tombstones = (
                await connection.execute(
                    select(
                        forgeproof_bundle_tombstones.c.bundle_id,
                        forgeproof_bundle_tombstones.c.source_family_id,
                    ).where(
                        forgeproof_bundle_tombstones.c.tenant_id == "tenant-a"
                    )
                )
            ).mappings().all()
        assert remaining_a == {
            "active", "legacy", "unbound-no-family", "malformed-payload", "v2-linked"
        }
        assert datetime.fromisoformat(legacy_deadline) > now
        assert len(tombstones) == 1
        assert tombstones[0]["bundle_id"] == "expired"
        assert tombstones[0]["source_family_id"] == "family-a"
        with pytest.raises(IntegrityError):
            async with journal.engine.begin() as connection:
                await set_tenant_context(connection, "tenant-a")
                await connection.execute(
                    delete(forgeproof_bundles).where(
                        forgeproof_bundles.c.bundle_id == "active"
                    )
                )
        with pytest.raises(IntegrityError):
            async with journal.engine.begin() as connection:
                await set_tenant_context(connection, "tenant-a")
                await connection.execute(
                    update(forgeproof_bundles)
                    .where(forgeproof_bundles.c.bundle_id == "legacy")
                    .values(retention_until=(now + timedelta(days=90)).isoformat())
                )
        visible_bundles = ForgeProofPilotCage(
            db_path=tmp_path / "forgeproof-retention.db"
        ).list_bundles("tenant-a")
        assert len(visible_bundles) == 4

        beta = await purge_expired_forgeproof_bundles(
            journal.engine, "tenant-b", now=now, apply=True
        )
        assert beta["purged"] == 1
        async with journal.engine.begin() as connection:
            await set_tenant_context(connection, "tenant-a")
            with pytest.raises(IntegrityError):
                await connection.execute(
                    delete(forgeproof_bundle_tombstones).where(
                        forgeproof_bundle_tombstones.c.bundle_id == "expired"
                    )
                )
        await journal.engine.dispose()

    asyncio.run(scenario())
