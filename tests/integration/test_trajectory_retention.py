import asyncio
from datetime import datetime, timezone

from fastapi.testclient import TestClient
import pytest
from sqlalchemy import insert, select

from apps.api.main import create_app
from packages.core.database import (
    Conflict,
    set_tenant_context,
    trajectory_integrity_receipts,
    trajectory_integrity_receipt_tombstones,
)
from packages.plane3_flywheel.retention import (
    purge_expired_integrity_receipts,
    purge_expired_trajectory_artifacts,
)
from packages.plane3_flywheel.split_registry import (
    GroupedSplit,
    grouped_split_manifest_checksum,
)
from packages.plane3_flywheel.split_store import SplitStore, trajectory_splits
from packages.plane3_flywheel.integrity_index import TrajectoryIntegrityIndex
from packages.plane3_flywheel.trajectory_store import (
    TrajectoryStore,
    trajectory_manifests,
)
from tests.unit.test_trajectory_manifest import make_manifest
from tests.support.source_families import register_synthetic_source_family


def test_expired_trajectory_purge_scrubs_payloads_and_preserves_tombstones(tmp_path):
    db_url = "sqlite+aiosqlite:///" + (tmp_path / "trajectory-retention.db").as_posix()
    app = create_app(db_url, {"demo": "coord", "beta": "beta"})
    with TestClient(app):
        trajectories = TrajectoryStore(app.state.journal.engine)
        splits = SplitStore(app.state.journal.engine)
        for family_id in (
            "support-case-family-1",
            "train-family",
            "holdout-family",
        ):
            asyncio.run(
                register_synthetic_source_family(
                    app.state.source_family_registry, "demo", family_id
                )
            )
        expired = make_manifest(
            "expired-source", tenant_id="demo", retention_expired=True
        )
        expired_revoked = make_manifest(
            "expired-revoked-source", tenant_id="demo", retention_expired=True
        )
        active = make_manifest("active-source", tenant_id="demo")
        asyncio.run(trajectories.put("demo", expired))
        asyncio.run(trajectories.put("demo", expired_revoked))
        asyncio.run(trajectories.put("demo", active))
        revoked = asyncio.run(
            trajectories.revoke(
                "demo", "expired-revoked-source", "withdrawn", "operator"
            )
        )
        split = GroupedSplit(
            tenant_id="demo",
            split_id="split-with-expired-source",
            train_trajectory_ids=("expired-source",),
            holdout_trajectory_ids=("active-source",),
            train_source_families=("train-family",),
            holdout_source_families=("holdout-family",),
            trajectory_manifest_sha256={
                "expired-source": "d" * 64,
                "active-source": "e" * 64,
            },
            manifest_sha256="a" * 64,
        )
        split = split.model_copy(
            update={"manifest_sha256": grouped_split_manifest_checksum(split)}
        )
        asyncio.run(splits.put("demo", split))

        preview = asyncio.run(
            purge_expired_trajectory_artifacts(
                app.state.journal.engine, "demo", apply=False
            )
        )
        assert preview["mode"] == "dry_run"
        assert preview["expired_trajectory_candidates"] == 2
        assert preview["dependent_split_candidates"] == 1
        assert preview["purged_trajectories"] == 0
        assert preview["purged_splits"] == 0

        applied = asyncio.run(
            purge_expired_trajectory_artifacts(
                app.state.journal.engine, "demo", apply=True
            )
        )
        assert applied["status"] == "complete"
        assert applied["purged_trajectories"] == 2
        assert applied["purged_splits"] == 1
        assert asyncio.run(trajectories.get("demo", "expired-source")) is None
        assert asyncio.run(trajectories.get("demo", "active-source")) is not None
        assert asyncio.run(
            trajectories.get("demo", "expired-revoked-source")
        ) is None
        assert asyncio.run(
            trajectories.get_revocation("demo", "expired-revoked-source")
        ) == revoked
        assert asyncio.run(splits.get("demo", split.split_id)) is None
        with pytest.raises(Conflict, match="tombstoned"):
            asyncio.run(trajectories.put("demo", expired))
        with pytest.raises(Conflict, match="tombstoned"):
            asyncio.run(splits.put("demo", split))

        async def stored_payloads():
            async with app.state.journal.engine.connect() as conn:
                await set_tenant_context(conn, "demo")
                manifest_row = (
                    await conn.execute(
                        select(
                            trajectory_manifests.c.manifest_json,
                            trajectory_manifests.c.purged_at,
                        ).where(
                            trajectory_manifests.c.tenant_id == "demo",
                            trajectory_manifests.c.trajectory_id == "expired-source",
                        )
                    )
                ).one()
                split_row = (
                    await conn.execute(
                        select(
                            trajectory_splits.c.split_json,
                            trajectory_splits.c.purged_at,
                        ).where(
                            trajectory_splits.c.tenant_id == "demo",
                            trajectory_splits.c.split_id == split.split_id,
                        )
                    )
                ).one()
                return manifest_row, split_row

        manifest_row, split_row = asyncio.run(stored_payloads())
        assert manifest_row.manifest_json == {} and manifest_row.purged_at
        assert split_row.split_json == {} and split_row.purged_at


def test_trajectory_purge_retry_finishes_split_cleanup_from_existing_manifest_tombstone(tmp_path):
    db_url = "sqlite+aiosqlite:///" + (tmp_path / "trajectory-retention-retry.db").as_posix()
    app = create_app(db_url, {"demo": "coord"})
    with TestClient(app):
        async def seed_partial_purge():
            async with app.state.journal.engine.begin() as conn:
                await set_tenant_context(conn, "demo")
                await conn.execute(insert(trajectory_manifests).values(
                    tenant_id="demo", trajectory_id="already-purged-source",
                    manifest_sha256="d" * 64, manifest_json={},
                    created_at="2000-01-01T00:00:00+00:00",
                    purged_at="2020-01-01T00:00:00+00:00",
                ))
                await conn.execute(insert(trajectory_splits).values(
                    tenant_id="demo", split_id="orphaned-split",
                    manifest_sha256="e" * 64,
                    split_json={
                        "tenant_id": "demo", "split_id": "orphaned-split",
                        "train_trajectory_ids": ["already-purged-source"],
                        "holdout_trajectory_ids": [],
                        "train_source_families": ["synthetic-family"],
                        "holdout_source_families": [],
                        "created_at": "2020-01-01T00:00:00+00:00",
                    },
                    created_at="2020-01-01T00:00:00+00:00", purged_at=None,
                ))

        asyncio.run(seed_partial_purge())
        preview = asyncio.run(purge_expired_trajectory_artifacts(
            app.state.journal.engine, "demo", apply=False,
        ))
        assert preview["expired_trajectory_candidates"] == 0
        assert preview["dependent_split_candidates"] == 1
        assert preview["purged_splits"] == 0

        applied = asyncio.run(purge_expired_trajectory_artifacts(
            app.state.journal.engine, "demo", apply=True,
        ))
        assert applied["dependent_split_candidates"] == 1
        assert applied["purged_splits"] == 1
        assert asyncio.run(SplitStore(app.state.journal.engine).get("demo", "orphaned-split")) is None


def test_trajectory_purge_flags_malformed_deadline_without_scrubbing(tmp_path):
    db_url = "sqlite+aiosqlite:///" + (tmp_path / "trajectory-malformed.db").as_posix()
    app = create_app(db_url, {"demo": "coord"})
    with TestClient(app):
        async def seed():
            async with app.state.journal.engine.begin() as conn:
                await set_tenant_context(conn, "demo")
                await conn.execute(
                    insert(trajectory_manifests).values(
                        tenant_id="demo",
                        trajectory_id="malformed-source",
                        manifest_sha256="b" * 64,
                        manifest_json={"retention_until": "not-a-date"},
                        created_at=datetime.now(timezone.utc).isoformat(),
                    )
                )

        asyncio.run(seed())
        result = asyncio.run(
            purge_expired_trajectory_artifacts(
                app.state.journal.engine, "demo", apply=True
            )
        )
        assert result["status"] == "review_required"
        assert result["invalid_or_missing_deadline"] == 1
        assert result["purged_trajectories"] == 0
        assert asyncio.run(
            TrajectoryStore(app.state.journal.engine).get("demo", "malformed-source")
        ) is None


def test_expired_integrity_receipts_are_hidden_and_purged_to_immutable_tombstones(tmp_path):
    db_url = "sqlite+aiosqlite:///" + (tmp_path / "receipt-retention.db").as_posix()
    app = create_app(db_url, {"demo": "coord", "beta": "beta"})
    expired_at = "2000-01-01T00:00:00+00:00"
    active_at = "2999-01-01T00:00:00+00:00"
    with TestClient(app):
        async def seed():
            async with app.state.journal.engine.begin() as conn:
                await set_tenant_context(conn, "demo")
                for receipt_id, deadline in (("a" * 32, expired_at), ("b" * 32, active_at)):
                    await conn.execute(
                        insert(trajectory_integrity_receipts).values(
                            tenant_id="demo",
                            trajectory_id="trajectory-" + receipt_id[0],
                            receipt_id=receipt_id,
                            manifest_sha256="c" * 64,
                            receipt_sha256=receipt_id[0] * 64,
                            schema_version="trajectory-integrity-receipt.v1",
                            verifier_version="trajectory-evidence-verifier.v1",
                            checked_at="2000-01-01T00:00:00+00:00",
                            retention_until=deadline,
                            receipt_json={"synthetic": True},
                        )
                    )

        asyncio.run(seed())
        index = TrajectoryIntegrityIndex(app.state.journal.engine)
        assert asyncio.run(index.get("demo", "trajectory-a", "a" * 32)) is None
        assert asyncio.run(index.get("demo", "trajectory-b", "b" * 32)) is not None
        preview = asyncio.run(
            purge_expired_integrity_receipts(app.state.journal.engine, "demo")
        )
        assert preview["status"] == "complete"
        assert preview["expired_candidates"] == 1 and preview["purged"] == 0
        result = asyncio.run(
            purge_expired_integrity_receipts(
                app.state.journal.engine, "demo", apply=True
            )
        )
        assert result["status"] == "complete"
        assert result["purged"] == 1 and result["missing_tombstones"] == 0

        async def verify_rows():
            async with app.state.journal.engine.connect() as conn:
                await set_tenant_context(conn, "demo")
                remaining = await conn.scalar(
                    select(trajectory_integrity_receipts.c.receipt_id).where(
                        trajectory_integrity_receipts.c.tenant_id == "demo",
                        trajectory_integrity_receipts.c.receipt_id == "a" * 32,
                    )
                )
                tombstone = (
                    await conn.execute(
                        select(trajectory_integrity_receipt_tombstones).where(
                            trajectory_integrity_receipt_tombstones.c.tenant_id == "demo",
                            trajectory_integrity_receipt_tombstones.c.receipt_id == "a" * 32,
                        )
                    )
                ).mappings().one()
                return remaining, tombstone["receipt_sha256"]

        assert asyncio.run(verify_rows()) == (None, "a" * 64)
        with pytest.raises(Exception, match="immutable"):
            async def delete_tombstone():
                async with app.state.journal.engine.begin() as conn:
                    await set_tenant_context(conn, "demo")
                    await conn.execute(
                        trajectory_integrity_receipt_tombstones.delete().where(
                            trajectory_integrity_receipt_tombstones.c.receipt_id == "a" * 32
                        )
                    )

            asyncio.run(delete_tombstone())
