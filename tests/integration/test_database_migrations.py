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
