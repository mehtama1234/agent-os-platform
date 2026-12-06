from logging.config import fileConfig

from alembic import context
from sqlalchemy import engine_from_config, pool

from packages.core.database import metadata
import apps.api.main  # noqa: F401  # registers API-owned tables

config = context.config
if config.config_file_name is not None:
    fileConfig(config.config_file_name)
target_metadata = metadata


def run_migrations_offline():
    x_args = context.get_x_argument(as_dictionary=True)
    offline_dialect = x_args.get("offline_dialect")
    url = config.get_main_option("sqlalchemy.url")
    if offline_dialect is not None:
        if offline_dialect == "sqlite":
            url = "sqlite://"
        elif offline_dialect == "postgresql":
            # Offline mode renders SQL only; this URL is never connected to.
            url = "postgresql+psycopg://offline:offline@localhost/offline"
        else:
            raise ValueError(
                "offline_dialect must be sqlite or postgresql"
            )
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        compare_type=True,
    )
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online():
    connectable = engine_from_config(
        config.get_section(config.config_ini_section, {}),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )
    with connectable.connect() as connection:
        context.configure(
            connection=connection,
            target_metadata=target_metadata,
            compare_type=True,
        )
        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
