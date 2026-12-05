import subprocess
import sys
from contextlib import nullcontext
from types import SimpleNamespace

import pytest

from scripts import verify_postgres_backup
from scripts.verify_postgres_backup import pg_env


def _mock_recovery_dependencies(monkeypatch, *, fingerprint_mismatch=False):
    monkeypatch.setattr(
        verify_postgres_backup, "_tenant_tables",
        lambda: [("run_journal", "tenant", ["tenant", "id"], ["tenant", "id", "revision", "document"])],
    )
    monkeypatch.setattr(verify_postgres_backup, "_migration_heads", lambda: {"head"})
    monkeypatch.setattr(verify_postgres_backup, "_export_snapshot", lambda *_: "snapshot-test")
    monkeypatch.setattr(verify_postgres_backup, "_lock_source_tables", lambda *_: None)
    monkeypatch.setattr(verify_postgres_backup, "_verify_runtime_role", lambda *_: {})
    monkeypatch.setattr(verify_postgres_backup, "_verify_schema", lambda *_: "head")
    monkeypatch.setattr(
        verify_postgres_backup,
        "_verify_recovery_invariants",
        lambda *_: {"intent_count": 2, "recovery_attempt_count": 1},
    )

    def fingerprint(url, tenants, tables, snapshot_id=None):
        digest = "a" if not fingerprint_mismatch or "/restore_verify_" not in url else "b"
        return {tenant: {"run_journal": {"rows": 1, "sha256": digest}} for tenant in tenants}

    monkeypatch.setattr(verify_postgres_backup, "_tenant_fingerprint", fingerprint)
    monkeypatch.setitem(sys.modules, "psycopg", SimpleNamespace(connect=lambda *_a, **_k: nullcontext()))

    class FakeAsyncConnection:
        async def __aenter__(self):
            return self

        async def __aexit__(self, *_args):
            return None

        async def exec_driver_sql(self, *_args):
            return None

    class FakeEngine:
        def connect(self):
            return FakeAsyncConnection()

        async def dispose(self):
            return None

    class FakeJournal:
        def __init__(self, _url):
            self.engine = FakeEngine()

        async def open(self):
            return None

    import packages.core.database

    monkeypatch.setattr(packages.core.database, "Journal", FakeJournal)


def test_backup_connection_environment_ignores_ambient_libpq_settings(monkeypatch):
    monkeypatch.setenv("PGPASSWORD", "ambient-secret")
    monkeypatch.setenv("PGHOST", "wrong-host")
    monkeypatch.setenv("PGOPTIONS", "-c role=wrong-role")

    env = pg_env(
        "postgresql://backup-user:backup-secret@db.example:5432/pilot"
        "?sslmode=verify-full&sslrootcert=%2Fsecure%2Fca.pem"
    )

    assert env["PGPASSWORD"] == "backup-secret"
    assert env["PGSSLMODE"] == "verify-full"
    assert env["PGSSLROOTCERT"] == "/secure/ca.pem"
    assert "PGHOST" not in env
    assert "PGOPTIONS" not in env


def test_backup_connection_environment_does_not_reuse_ambient_password(monkeypatch):
    monkeypatch.setenv("PGPASSWORD", "ambient-secret")

    env = pg_env("postgresql://backup-user@db.example:5432/pilot")

    assert "PGPASSWORD" not in env


def test_backup_script_restores_and_requires_scratch_database_cleanup(
    monkeypatch, tmp_path
):
    archive = tmp_path / "backup.dump"
    calls = []
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "verify_postgres_backup.py",
            "--source-url", "postgresql://source:secret@db.example/pilot",
            "--admin-url", "postgresql://admin:secret@db.example/pilot",
            "--application-url", "postgresql+asyncpg://app:secret@db.example/pilot",
            "--tenant", "tenant-a", "--tenant", "tenant-b",
            "--output", str(archive),
        ],
    )
    monkeypatch.setattr(verify_postgres_backup.shutil, "which", lambda _: "/bin/pg-tool")
    _mock_recovery_dependencies(monkeypatch)

    def fake_run(args, *, env, stdout=None, check):
        calls.append((args[0], args, check))
        if args[0] == "pg_dump":
            stdout.write(b"PGDMP")
        return subprocess.CompletedProcess(args, 0)

    monkeypatch.setattr(verify_postgres_backup.subprocess, "run", fake_run)

    assert verify_postgres_backup.main() == 0
    assert [tool for tool, _, _ in calls] == [
        "pg_dump", "createdb", "pg_restore", "pg_restore", "dropdb"
    ]
    assert calls[-1][2] is True
    assert calls[-1][1][1] == "--if-exists"
    assert "--no-acl" not in calls[0][1] and "--no-acl" not in calls[2][1]
    assert "--snapshot" in calls[0][1] and "snapshot-test" in calls[0][1]
    assert archive.stat().st_mode & 0o777 == 0o600
    assert archive.read_bytes() == b"PGDMP"


def test_backup_script_surfaces_cleanup_failure(monkeypatch, tmp_path):
    archive = tmp_path / "backup.dump"
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "verify_postgres_backup.py",
            "--source-url", "postgresql://source:secret@db.example/pilot",
            "--admin-url", "postgresql://admin:secret@db.example/pilot",
            "--application-url", "postgresql+asyncpg://app:secret@db.example/pilot",
            "--tenant", "tenant-a", "--tenant", "tenant-b",
            "--output", str(archive),
        ],
    )
    monkeypatch.setattr(verify_postgres_backup.shutil, "which", lambda _: "/bin/pg-tool")
    _mock_recovery_dependencies(monkeypatch)

    def fake_run(args, *, env, stdout=None, check):
        if args[0] == "pg_dump":
            stdout.write(b"PGDMP")
        if args[0] == "dropdb":
            raise subprocess.CalledProcessError(1, args)
        return subprocess.CompletedProcess(args, 0)

    monkeypatch.setattr(verify_postgres_backup.subprocess, "run", fake_run)
    with pytest.raises(RuntimeError, match="scratch database restore_verify_"):
        verify_postgres_backup.main()
    assert archive.exists()


def test_backup_script_cleans_scratch_after_restore_failure(monkeypatch, tmp_path):
    archive = tmp_path / "backup.dump"
    calls = []
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "verify_postgres_backup.py",
            "--source-url", "postgresql://source:secret@db.example/pilot",
            "--admin-url", "postgresql://admin:secret@db.example/pilot",
            "--application-url", "postgresql+asyncpg://app:secret@db.example/pilot",
            "--tenant", "tenant-a", "--tenant", "tenant-b",
            "--output", str(archive),
        ],
    )
    monkeypatch.setattr(verify_postgres_backup.shutil, "which", lambda _: "/bin/pg-tool")
    _mock_recovery_dependencies(monkeypatch)

    def fake_run(args, *, env, stdout=None, check):
        calls.append(args[0])
        if args[0] == "pg_dump":
            stdout.write(b"PGDMP")
        elif args[0] == "pg_restore" and "--exit-on-error" in args:
            raise subprocess.CalledProcessError(1, args)
        return subprocess.CompletedProcess(args, 0)

    monkeypatch.setattr(verify_postgres_backup.subprocess, "run", fake_run)
    with pytest.raises(subprocess.CalledProcessError):
        verify_postgres_backup.main()
    assert calls == ["pg_dump", "createdb", "pg_restore", "dropdb"]


def test_backup_script_rejects_state_mismatch_and_drops_scratch(monkeypatch, tmp_path):
    archive = tmp_path / "backup.dump"
    calls = []
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "verify_postgres_backup.py",
            "--source-url", "postgresql://source:secret@db.example/pilot",
            "--admin-url", "postgresql://admin:secret@db.example/pilot",
            "--application-url", "postgresql+asyncpg://app:secret@db.example/pilot",
            "--tenant", "tenant-a", "--tenant", "tenant-b",
            "--output", str(archive),
        ],
    )
    monkeypatch.setattr(verify_postgres_backup.shutil, "which", lambda _: "/bin/pg-tool")
    _mock_recovery_dependencies(monkeypatch, fingerprint_mismatch=True)

    def fake_run(args, *, env, stdout=None, check):
        calls.append(args[0])
        if args[0] == "pg_dump":
            stdout.write(b"PGDMP")
        return subprocess.CompletedProcess(args, 0)

    monkeypatch.setattr(verify_postgres_backup.subprocess, "run", fake_run)
    with pytest.raises(RuntimeError, match="digests differ"):
        verify_postgres_backup.main()
    assert calls[-1] == "dropdb"
    assert archive.exists()
