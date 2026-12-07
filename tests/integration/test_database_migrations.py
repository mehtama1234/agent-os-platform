"""Upgrade coverage for the previous global VaultOps idempotency constraints."""

import json
from hashlib import sha256

from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, inspect, text
import pytest

from packages.core.database import sync_database_url


def test_sqlite_upgrade_scopes_legacy_vaultops_keys_by_tenant(tmp_path):
    database = tmp_path / "legacy-vaultops.sqlite3"
    url = "sqlite:///" + database.as_posix()
    engine = create_engine(url)
    with engine.begin() as connection:
        connection.exec_driver_sql(
            """
            CREATE TABLE vaultops_intents (
                intent_id VARCHAR NOT NULL PRIMARY KEY,
                tenant_id VARCHAR NOT NULL,
                idempotency_key VARCHAR NOT NULL UNIQUE,
                claim_key VARCHAR NOT NULL UNIQUE,
                payload_json TEXT NOT NULL
            )
            """
        )
        connection.execute(
            text(
                "INSERT INTO vaultops_intents "
                "(intent_id, tenant_id, idempotency_key, claim_key, payload_json) "
                "VALUES ('legacy-1', 'tenant-a', 'key-1', 'claim-1', '{}')"
            )
        )
    engine.dispose()

    config = Config("alembic.ini")
    config.set_main_option("sqlalchemy.url", sync_database_url(url).replace("%", "%%"))
    command.upgrade(config, "head")

    upgraded = create_engine(url)
    inspector = inspect(upgraded)
    constraints = inspector.get_unique_constraints("vaultops_intents")
    unique_columns = {tuple(item["column_names"]) for item in constraints}
    assert unique_columns == {
        ("tenant_id", "claim_key"),
        ("tenant_id", "idempotency_key"),
    }
    assert inspector.get_pk_constraint("vaultops_intents")["constrained_columns"] == [
        "tenant_id",
        "intent_id",
    ]
    with upgraded.connect() as connection:
        row = connection.execute(
            text("SELECT tenant_id, idempotency_key, claim_key FROM vaultops_intents")
        ).one()
    assert tuple(row) == ("tenant-a", "key-1", "claim-1")
    upgraded.dispose()


def test_sqlite_upgrade_scopes_pilot_record_ids_by_tenant(tmp_path):
    database = tmp_path / "legacy-pilot-records.sqlite3"
    url = "sqlite:///" + database.as_posix()
    engine = create_engine(url)
    with engine.begin() as connection:
        connection.exec_driver_sql(
            """
            CREATE TABLE closed_loop_cycles (
                cycle_id VARCHAR PRIMARY KEY,
                tenant_id VARCHAR NOT NULL,
                charge_id VARCHAR NOT NULL,
                as_of VARCHAR NOT NULL,
                policy_doc_id VARCHAR NOT NULL,
                policy_sha256 VARCHAR(64) NOT NULL,
                cap_cents INTEGER NOT NULL,
                final_status VARCHAR NOT NULL,
                total_refunded_cents INTEGER NOT NULL,
                kv_cache_hit_ratio FLOAT NOT NULL,
                holdout_mcc FLOAT NOT NULL,
                payload_json TEXT NOT NULL,
                created_at VARCHAR NOT NULL
            )
            """
        )
        connection.exec_driver_sql(
            """
            CREATE TABLE forgeproof_bundles (
                bundle_id VARCHAR PRIMARY KEY,
                tenant_id VARCHAR NOT NULL,
                task_id VARCHAR NOT NULL,
                verified INTEGER NOT NULL,
                proof_sha256 VARCHAR(64) NOT NULL,
                created_at VARCHAR NOT NULL,
                payload_json TEXT NOT NULL
            )
            """
        )
        connection.execute(
            text(
                "INSERT INTO closed_loop_cycles "
                "(cycle_id, tenant_id, charge_id, as_of, policy_doc_id, policy_sha256, "
                "cap_cents, final_status, total_refunded_cents, kv_cache_hit_ratio, "
                "holdout_mcc, payload_json, created_at) VALUES "
                "('cycle-shared', 'tenant-a', 'charge', '2026-01-01', 'policy', "
                ":digest, 100, 'confirmed', 100, 0.5, 0.2, '{}', 'now')"
            ),
            {"digest": "a" * 64},
        )
        connection.execute(
            text(
                "INSERT INTO forgeproof_bundles VALUES "
                "('bundle-shared', 'tenant-a', 'task', 1, :digest, 'now', '{}')"
            ),
            {"digest": "b" * 64},
        )
    engine.dispose()

    config = Config("alembic.ini")
    config.set_main_option("sqlalchemy.url", sync_database_url(url).replace("%", "%%"))
    command.upgrade(config, "head")

    upgraded = create_engine(url)
    inspector = inspect(upgraded)
    assert inspector.get_pk_constraint("closed_loop_cycles")["constrained_columns"] == [
        "tenant_id", "cycle_id"
    ]
    assert inspector.get_pk_constraint("forgeproof_bundles")["constrained_columns"] == [
        "tenant_id", "bundle_id"
    ]
    with upgraded.begin() as connection:
        connection.execute(
            text(
                "INSERT INTO closed_loop_cycles "
                "(cycle_id, tenant_id, charge_id, as_of, policy_doc_id, policy_sha256, "
                "cap_cents, final_status, total_refunded_cents, kv_cache_hit_ratio, "
                "holdout_mcc, payload_json, created_at, retention_until) VALUES "
                "('cycle-shared', 'tenant-b', 'charge', '2026-01-01', 'policy', "
                ":digest, 100, 'confirmed', 100, 0.5, 0.2, '{}', 'now', NULL)"
            ),
            {"digest": "c" * 64},
        )
        connection.execute(
            text(
                "INSERT INTO forgeproof_bundles "
                "(bundle_id, tenant_id, task_id, verified, proof_sha256, created_at, payload_json, retention_until) "
                "VALUES ('bundle-shared', 'tenant-b', 'task', 1, :digest, 'now', '{}', NULL)"
            ),
            {"digest": "d" * 64},
        )
        assert connection.execute(text("SELECT count(*) FROM closed_loop_cycles")).scalar_one() == 2
        assert connection.execute(text("SELECT count(*) FROM forgeproof_bundles")).scalar_one() == 2
    upgraded.dispose()


def test_sqlite_integrity_receipt_upgrade_backfills_retention_and_purges_expired(tmp_path):
    database = tmp_path / "legacy-integrity-receipts.sqlite3"
    url = "sqlite:///" + database.as_posix()
    config = Config("alembic.ini")
    config.set_main_option("sqlalchemy.url", sync_database_url(url).replace("%", "%%"))
    command.upgrade(config, "c7e1a0b3f942")

    legacy = create_engine(url)
    with legacy.begin() as connection:
        for trajectory_id, receipt_id, deadline in (
            ("active", "a" * 32, "2999-01-01T00:00:00+00:00"),
            ("expired", "b" * 32, "2000-01-01T00:00:00+00:00"),
        ):
            connection.execute(
                text(
                    "INSERT INTO trajectory_manifests "
                    "(tenant_id, trajectory_id, manifest_sha256, manifest_json, created_at, purged_at) "
                    "VALUES ('tenant-a', :trajectory, :digest, :manifest, 'now', NULL)"
                ),
                {
                    "trajectory": trajectory_id,
                    "digest": "c" * 64,
                    "manifest": json.dumps({"retention_until": deadline}),
                },
            )
            connection.execute(
                text(
                    "INSERT INTO trajectory_integrity_receipts "
                    "(tenant_id, trajectory_id, receipt_id, manifest_sha256, receipt_sha256, "
                    "schema_version, verifier_version, checked_at, receipt_json) "
                    "VALUES ('tenant-a', :trajectory, :receipt, :manifest_digest, :receipt_digest, "
                    "'trajectory-integrity-receipt.v1', 'verifier.v1', 'now', '{}')"
                ),
                {
                    "trajectory": trajectory_id,
                    "receipt": receipt_id,
                    "manifest_digest": "c" * 64,
                    "receipt_digest": "d" * 64,
                },
            )
    legacy.dispose()

    command.upgrade(config, "head")
    upgraded = create_engine(url)
    with upgraded.begin() as connection:
        deadlines = dict(
            connection.execute(
                text("SELECT receipt_id, retention_until FROM trajectory_integrity_receipts")
            ).all()
        )
        assert deadlines["a" * 32] == "2999-01-01T00:00:00+00:00"
        assert deadlines["b" * 32] == "2000-01-01T00:00:00+00:00"
    with pytest.raises(Exception, match="not retention-eligible"):
        with upgraded.begin() as connection:
            connection.execute(
                text("DELETE FROM trajectory_integrity_receipts WHERE receipt_id = :receipt"),
                {"receipt": "a" * 32},
            )
    with upgraded.begin() as connection:
        connection.execute(
            text("DELETE FROM trajectory_integrity_receipts WHERE receipt_id = :receipt"),
            {"receipt": "b" * 32},
        )
        tombstone = connection.execute(
            text(
                "SELECT receipt_sha256 FROM trajectory_integrity_receipt_tombstones "
                "WHERE tenant_id = 'tenant-a' AND receipt_id = :receipt"
            ),
            {"receipt": "b" * 32},
        ).scalar_one()
        assert tombstone == "d" * 64
    family_id = "withdrawal-family"
    receipt_id = "c" * 32
    initial_members = []
    registration_digest = sha256(json.dumps({
        "tenant_id": "tenant-a",
        "source_family_id": family_id,
        "authority_ref": "synthetic",
        "authority_sha256": "e" * 64,
        "members": initial_members,
    }, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()).hexdigest()
    membership_digest = sha256(b'{"members":[]}').hexdigest()
    withdrawal_digest = sha256(json.dumps({
        "tenant_id": "tenant-a",
        "source_family_id": family_id,
        "withdrawn_by": "owner",
        "withdrawn_at": "now",
        "reason": "synthetic withdrawal",
        "registration_sha256": registration_digest,
        "membership_sha256": membership_digest,
    }, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()).hexdigest()
    with upgraded.begin() as connection:
        connection.execute(
            text(
                "INSERT INTO source_family_registrations "
                "(tenant_id, source_family_id, authority_ref, authority_sha256, initial_members_json, "
                "registered_by, registered_at, registration_sha256) "
                "VALUES ('tenant-a', :family, 'synthetic', :authority_digest, '[]', 'owner', 'now', :registration_digest)"
            ),
            {"family": family_id, "authority_digest": "e" * 64, "registration_digest": registration_digest},
        )
        connection.execute(
            text(
                "INSERT INTO source_family_withdrawals "
                "(tenant_id, source_family_id, withdrawn_by, withdrawn_at, reason, withdrawal_sha256, registration_sha256, membership_sha256) "
                "VALUES ('tenant-a', :family, 'owner', 'now', 'synthetic withdrawal', :withdrawal_digest, :registration_digest, :membership_digest)"
            ),
            {"family": family_id, "withdrawal_digest": withdrawal_digest, "registration_digest": registration_digest, "membership_digest": membership_digest},
        )
        connection.execute(
            text(
                "INSERT INTO trajectory_integrity_receipts "
                "(tenant_id, trajectory_id, receipt_id, manifest_sha256, receipt_sha256, "
                "schema_version, verifier_version, checked_at, retention_until, receipt_json) "
                "VALUES ('tenant-a', 'withdrawn', :receipt, :digest, :digest, 'v2', 'v2', "
                "'now', '2999-01-01T00:00:00+00:00', :payload)"
            ),
            {
                "receipt": receipt_id,
                "digest": "a" * 64,
                "payload": json.dumps({"source_family_id": family_id}),
            },
        )
        connection.execute(
            text("DELETE FROM trajectory_integrity_receipts WHERE receipt_id = :receipt"),
            {"receipt": receipt_id},
        )
        family_tombstone = connection.execute(
            text(
                "SELECT receipt_sha256 FROM trajectory_integrity_receipt_tombstones "
                "WHERE tenant_id = 'tenant-a' AND receipt_id = :receipt"
            ),
            {"receipt": receipt_id},
        ).scalar_one()
        assert family_tombstone == "a" * 64
    upgraded.dispose()


def test_sqlite_vaultops_receipt_delete_creates_minimal_immutable_tombstone(tmp_path):
    database = tmp_path / "vaultops-receipt-tombstone.sqlite3"
    url = "sqlite:///" + database.as_posix()
    config = Config("alembic.ini")
    config.set_main_option("sqlalchemy.url", sync_database_url(url).replace("%", "%%"))
    command.upgrade(config, "c42e7d91a5f0")

    legacy = create_engine(url)
    study_id = "a" * 32
    case_id = "b" * 64
    with legacy.begin() as connection:
        connection.execute(
            text("INSERT INTO run_journal (tenant, id, revision, document) "
                 "VALUES ('tenant-a', :key, 0, :document)"),
            {"key": "blind-study-" + study_id, "document": json.dumps({"status": "sealed"})},
        )
        receipt = {
            "tenant_id": "tenant-a",
            "study_id": study_id,
            "case_id": case_id,
            "receipt_version": "vaultops-adjudication.v1",
            "source_family_id": "cohort-a",
        }
        connection.execute(
            text(
                "INSERT INTO vaultops_adjudication_receipts "
                "(tenant_id, study_id, case_id, study_key, receipt_sha256, receipt_json, created_at) "
                "VALUES ('tenant-a', :study_id, :case_id, :study_key, :digest, :receipt, 'now')"
            ),
            {
                "study_id": study_id,
                "case_id": case_id,
                "study_key": "blind-study-" + study_id,
                "digest": "c" * 64,
                "receipt": json.dumps(receipt),
            },
        )
    legacy.dispose()

    command.upgrade(config, "head")
    upgraded = create_engine(url)
    with upgraded.begin() as connection:
        connection.execute(
            text(
                "DELETE FROM vaultops_adjudication_receipts "
                "WHERE tenant_id = 'tenant-a' AND study_id = :study_id AND case_id = :case_id"
            ),
            {"study_id": study_id, "case_id": case_id},
        )
        tombstone = connection.execute(
            text(
                "SELECT receipt_sha256, source_family_id, receipt_version, purge_reason "
                "FROM vaultops_adjudication_tombstones WHERE tenant_id = 'tenant-a' "
                "AND study_id = :study_id AND case_id = :case_id"
            ),
            {"study_id": study_id, "case_id": case_id},
        ).one()
        assert tuple(tombstone) == (
            "c" * 64,
            "cohort-a",
            "vaultops-adjudication.v1",
            "study_deleted",
        )
        with pytest.raises(Exception, match="immutable"):
            connection.execute(
                text(
                    "UPDATE vaultops_adjudication_tombstones SET purge_reason = 'tampered' "
                    "WHERE tenant_id = 'tenant-a' AND study_id = :study_id AND case_id = :case_id"
                ),
                {"study_id": study_id, "case_id": case_id},
            )
    upgraded.dispose()
