"""Create a PostgreSQL custom backup and verify it in a disposable database.

Both URLs must point to the same PostgreSQL cluster. The target admin account
must be able to create and drop databases. The scratch database name is unique
and is removed even when restore verification fails.
"""

from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import uuid
from pathlib import Path

from sqlalchemy.engine import make_url


def pg_env(url: str) -> dict[str, str]:
    parsed = make_url(url)
    if parsed.get_backend_name() != "postgresql":
        raise ValueError("backup and restore verification require PostgreSQL URLs")
    # libpq honors many PG* variables; do not let a caller's ambient settings
    # silently redirect a backup/restore command or supply another credential.
    env = {key: value for key, value in os.environ.items() if not key.startswith("PG")}
    if parsed.password is not None:
        env["PGPASSWORD"] = parsed.password
    env["PGSSLMODE"] = str(parsed.query.get("sslmode", "prefer"))
    for url_key, env_key in (
        ("sslrootcert", "PGSSLROOTCERT"),
        ("sslcert", "PGSSLCERT"),
        ("sslkey", "PGSSLKEY"),
        ("sslcrl", "PGSSLCRL"),
    ):
        if parsed.query.get(url_key):
            env[env_key] = str(parsed.query[url_key])
    return env


def pg_connection_args(url: str) -> list[str]:
    parsed = make_url(url)
    args = ["-h", parsed.host or "localhost", "-p", str(parsed.port or 5432)]
    if parsed.username:
        args += ["-U", parsed.username]
    return args


def pg_args(url: str, database: str | None = None) -> list[str]:
    parsed = make_url(url)
    return [*pg_connection_args(url), "-d", database or parsed.database or "postgres"]


def run(args: list[str], env: dict[str, str], *, stdout: object = None) -> None:
    subprocess.run(args, env=env, stdout=stdout, check=True)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-url", required=True, help="URL for the database to back up")
    parser.add_argument("--admin-url", required=True, help="URL with CREATEDB and DROP DATABASE rights")
    parser.add_argument("--output", required=True, type=Path, help="New custom-format archive path")
    args = parser.parse_args()

    source = make_url(args.source_url)
    admin = make_url(args.admin_url)
    if source.get_backend_name() != "postgresql" or admin.get_backend_name() != "postgresql":
        parser.error("both URLs must use a PostgreSQL scheme")
    if (source.host, source.port) != (admin.host, admin.port):
        parser.error("source and admin URLs must point to the same cluster")
    if not args.output.parent.exists() or args.output.exists():
        parser.error("output parent must exist and output file must not already exist")
    missing = [tool for tool in ("pg_dump", "pg_restore", "createdb", "dropdb") if shutil.which(tool) is None]
    if missing:
        parser.error(f"PostgreSQL client tools are missing: {', '.join(missing)}")

    scratch = f"restore_verify_{uuid.uuid4().hex[:16]}"
    source_env, admin_env = pg_env(args.source_url), pg_env(args.admin_url)
    backup_complete = False
    scratch_may_exist = False
    try:
        with args.output.open("xb") as archive:
            os.chmod(args.output, 0o600)
            run(["pg_dump", "--format=custom", "--no-owner", "--no-acl", *pg_args(args.source_url)], source_env, stdout=archive)
        backup_complete = True
        # A connection failure can obscure whether createdb reached the server.
        # Attempt cleanup after any create attempt, even if its client exits nonzero.
        scratch_may_exist = True
        run(["createdb", *pg_connection_args(args.admin_url), "--maintenance-db=postgres", scratch], admin_env)
        run(["pg_restore", "--exit-on-error", "--no-owner", "--no-acl", *pg_args(args.admin_url, scratch), str(args.output)], admin_env)
        run(["pg_restore", "--list", str(args.output)], admin_env, stdout=subprocess.DEVNULL)
    finally:
        if scratch_may_exist:
            run(
                [
                    "dropdb", "--if-exists", *pg_connection_args(args.admin_url),
                    "--maintenance-db=postgres", scratch,
                ],
                admin_env,
            )
        if not backup_complete and args.output.exists():
            args.output.unlink()
    print(f"Backup created and restored successfully into disposable database {scratch}.")
    print(f"Archive: {args.output} ({args.output.stat().st_size} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
