from datetime import datetime
from pathlib import Path

from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, text


def test_upgrade_preserves_and_timestamps_legacy_telemetry(tmp_path):
    database_path = tmp_path / "legacy-study-telemetry.db"
    database_url = "sqlite:///" + database_path.as_posix()
    config = Config(str(Path(__file__).resolve().parents[2] / "alembic.ini"))
    config.set_main_option("sqlalchemy.url", database_url)

    command.upgrade(config, "e3109a84fd62")
    engine = create_engine(database_url)
    with engine.begin() as connection:
        connection.execute(
            text(
                "INSERT INTO study_telemetry (tenant_id, event, count) "
                "VALUES ('tenant-a', 'enrollment', 17)"
            )
        )
    engine.dispose()

    command.upgrade(config, "head")
    engine = create_engine(database_url)
    with engine.connect() as connection:
        row = connection.execute(
            text(
                "SELECT tenant_id, event, count, migrated_at "
                "FROM study_telemetry_legacy"
            )
        ).one()
    engine.dispose()

    assert row.tenant_id == "tenant-a"
    assert row.event == "enrollment"
    assert row.count == 17
    migrated_at = datetime.fromisoformat(row.migrated_at)
    assert migrated_at.tzinfo is not None
