"""Apply the reviewed Alembic revisions with the dedicated migration credential."""
import os
from pathlib import Path
import re

from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, text

from packages.core.database import sync_database_url


def _ensure_runtime_role(connection, *, app_role: str, app_password: str) -> None:
    migration_role = connection.scalar(text("SELECT current_user"))
    if migration_role == app_role:
        raise SystemExit("Migration and application database roles must be different")
    password_literal = "'" + app_password.replace("'", "''") + "'"
    quoted_role = f'"{app_role}"'
    role_exists = connection.scalar(
        text("SELECT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = :role)"),
        {"role": app_role},
    )
    action = "ALTER ROLE" if role_exists else "CREATE ROLE"
    connection.exec_driver_sql(
        f"{action} {quoted_role} LOGIN PASSWORD {password_literal} "
        "NOSUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT NOBYPASSRLS"
    )
    memberships = connection.execute(
        text(
            "SELECT parent.rolname FROM pg_auth_members membership "
            "JOIN pg_roles parent ON parent.oid = membership.roleid "
            "JOIN pg_roles member ON member.oid = membership.member "
            "WHERE member.rolname = :role"
        ),
        {"role": app_role},
    ).scalars().all()
    for membership in memberships:
        quoted_membership = connection.dialect.identifier_preparer.quote_identifier(
            membership
        )
        connection.exec_driver_sql(f"REVOKE {quoted_membership} FROM {quoted_role}")

    owns_database = connection.scalar(
        text(
            "SELECT EXISTS (SELECT 1 FROM pg_database "
            "WHERE datname = current_database() AND datdba = "
            "(SELECT oid FROM pg_roles WHERE rolname = :role))"
        ),
        {"role": app_role},
    )
    owns_schema_objects = connection.scalar(
        text(
            "SELECT EXISTS (SELECT 1 FROM pg_namespace "
            "WHERE nspowner = (SELECT oid FROM pg_roles WHERE rolname = :role)) "
            "OR EXISTS (SELECT 1 FROM pg_class "
            "WHERE relowner = (SELECT oid FROM pg_roles WHERE rolname = :role)) "
            "OR EXISTS (SELECT 1 FROM pg_proc "
            "WHERE proowner = (SELECT oid FROM pg_roles WHERE rolname = :role))"
        ),
        {"role": app_role},
    )
    if owns_database or owns_schema_objects:
        raise SystemExit(
            "Application database role must not own the database, schemas, tables, "
            "sequences, or functions; transfer ownership to the migration role first"
        )


def main() -> None:
    url = os.getenv("MIGRATION_DATABASE_URL") or os.getenv("DATABASE_URL")
    if not url:
        raise SystemExit("Set MIGRATION_DATABASE_URL to the migration-role database URL")
    sync_url = sync_database_url(url)
    is_postgres = sync_url.startswith("postgresql+")
    app_role = ""
    app_password = ""
    if is_postgres:
        app_role = os.getenv("APP_DATABASE_ROLE", "")
        app_password = os.getenv("APP_DATABASE_PASSWORD", "")
        if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]{0,62}", app_role):
            raise SystemExit("Set APP_DATABASE_ROLE to the non-superuser application role")
        if len(app_password) < 32:
            raise SystemExit("Set APP_DATABASE_PASSWORD to a unique secret of at least 32 characters")
    config = Config(str(Path(__file__).resolve().parents[1] / "alembic.ini"))
    config.set_main_option("sqlalchemy.url", sync_url.replace("%", "%%"))
    if is_postgres:
        engine = create_engine(sync_url)
        try:
            with engine.begin() as connection:
                _ensure_runtime_role(
                    connection, app_role=app_role, app_password=app_password
                )
                connection.exec_driver_sql(
                    f'REVOKE CREATE ON SCHEMA public FROM PUBLIC, "{app_role}"'
                )
        finally:
            engine.dispose()

    command.upgrade(config, "head")

    if is_postgres:
        engine = create_engine(sync_url)
        try:
            with engine.begin() as connection:
                database_name = connection.dialect.identifier_preparer.quote_identifier(
                    engine.url.database
                )
                quoted_role = f'"{app_role}"'
                connection.exec_driver_sql(
                    f"GRANT CONNECT ON DATABASE {database_name} TO {quoted_role}"
                )
                connection.execute(
                    text(f'GRANT USAGE ON SCHEMA public TO "{app_role}"')
                )
                connection.execute(
                    text(
                        f'GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES '
                        f'IN SCHEMA public TO "{app_role}"'
                    )
                )
                connection.execute(
                    text(
                        f'GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public '
                        f'TO "{app_role}"'
                    )
                )
                connection.exec_driver_sql(
                    f"REVOKE INSERT, UPDATE, DELETE, TRUNCATE, REFERENCES, TRIGGER "
                    f"ON TABLE alembic_version FROM {quoted_role}"
                )
        finally:
            engine.dispose()


if __name__ == "__main__":
    main()
