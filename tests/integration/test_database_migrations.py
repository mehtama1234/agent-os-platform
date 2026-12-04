"""Upgrade coverage for the previous global VaultOps idempotency constraints."""

from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, inspect, text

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
                "INSERT INTO closed_loop_cycles VALUES "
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
                "INSERT INTO closed_loop_cycles VALUES "
                "('cycle-shared', 'tenant-b', 'charge', '2026-01-01', 'policy', "
                ":digest, 100, 'confirmed', 100, 0.5, 0.2, '{}', 'now')"
            ),
            {"digest": "c" * 64},
        )
        connection.execute(
            text(
                "INSERT INTO forgeproof_bundles VALUES "
                "('bundle-shared', 'tenant-b', 'task', 1, :digest, 'now', '{}')"
            ),
            {"digest": "d" * 64},
        )
        assert connection.execute(text("SELECT count(*) FROM closed_loop_cycles")).scalar_one() == 2
        assert connection.execute(text("SELECT count(*) FROM forgeproof_bundles")).scalar_one() == 2
    upgraded.dispose()
