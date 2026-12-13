"""Drop deployment-only DB credentials, validate horizontal DB pool budget, and start Uvicorn (ADR-271/272)."""

from __future__ import annotations

import os

from packages.core.database import postgres_pool_options
from packages.core.scalability import PoolScaleProfile


def build_uvicorn_argv() -> list[str]:
    workers_raw = os.getenv("AGENT_WORKERS", os.getenv("WEB_CONCURRENCY", "1")).strip() or "1"
    workers = int(workers_raw)
    if not 1 <= workers <= 64:
        raise ValueError("AGENT_WORKERS must be between 1 and 64")

    db_url = os.getenv("DATABASE_URL", "")
    if db_url.startswith("postgresql"):
        pool = postgres_pool_options()
        db_max_conn = int(os.getenv("AGENT_DB_MAX_CONNECTIONS", "200").strip() or "200")
        reserved = int(os.getenv("AGENT_DB_RESERVED_CONNECTIONS", "10").strip() or "10")
        PoolScaleProfile(
            worker_count=workers,
            pool_size=pool["pool_size"],
            max_overflow=pool["max_overflow"],
            db_max_connections=db_max_conn,
            reserved_admin_connections=reserved,
        )

    argv = [
        "uvicorn",
        "apps.api.main:app",
        "--host",
        "0.0.0.0",
        "--port",
        os.getenv("PORT", "8000"),
    ]
    if workers > 1:
        argv.extend(["--workers", str(workers)])
    return argv


def main() -> None:
    for key in ("MIGRATION_DATABASE_URL", "APP_DATABASE_PASSWORD", "APP_DATABASE_ROLE"):
        os.environ.pop(key, None)
    argv = build_uvicorn_argv()
    os.execvp("uvicorn", argv)


if __name__ == "__main__":
    main()
