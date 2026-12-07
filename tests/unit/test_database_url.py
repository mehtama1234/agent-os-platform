from packages.core.database import sync_database_url


def test_sync_database_url_supports_postgresql_driver_schemes():
    assert sync_database_url("postgresql+asyncpg://u:p@db/name") == "postgresql+psycopg://u:p@db/name"
    assert sync_database_url("postgresql+psycopg://u:p@db/name") == "postgresql+psycopg://u:p@db/name"
    assert sync_database_url("postgresql://u:p@db/name") == "postgresql+psycopg://u:p@db/name"
    assert sync_database_url("postgres://u:p@db/name") == "postgresql+psycopg://u:p@db/name"
