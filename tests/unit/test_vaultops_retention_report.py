from __future__ import annotations

import hashlib
import json
import stat
import sys
from pathlib import Path

import pytest

from scripts import purge_vaultops_retention


def test_apply_reserves_private_report_before_purge_and_binds_result(
    monkeypatch, tmp_path, capsys
):
    report_path = tmp_path / "retention-run.json"

    async def fake_run_purge(database_url, tenants, *, apply, **_kwargs):
        assert database_url == "postgresql://synthetic/db"
        assert tenants == ["tenant-a"]
        assert apply is True
        assert report_path.exists()
        assert stat.S_IMODE(report_path.stat().st_mode) == 0o600
        return {"status": "complete", "tenant_ids": tenants}

    monkeypatch.setattr(purge_vaultops_retention, "run_purge", fake_run_purge)
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "purge_vaultops_retention.py",
            "--apply",
            "--report-out",
            str(report_path),
        ],
    )
    monkeypatch.setenv("DATABASE_URL", "postgresql://synthetic/db")
    monkeypatch.setenv("AGENT_TENANT_KEYS", '{"tenant-a":"synthetic-token"}')

    assert purge_vaultops_retention.main() == 0
    envelope = json.loads(report_path.read_text())
    evidence_sha256 = envelope.pop("evidence_sha256")
    canonical = json.dumps(envelope, sort_keys=True, separators=(",", ":"))
    assert evidence_sha256 == hashlib.sha256(canonical.encode()).hexdigest()
    assert envelope["format"] == "agent-os-retention-run-report/v1"
    assert envelope["mode"] == "apply"
    assert envelope["report"] == {"status": "complete", "tenant_ids": ["tenant-a"]}
    assert stat.S_IMODE(report_path.stat().st_mode) == 0o600
    assert "tenant-a" not in capsys.readouterr().out


def test_report_path_rejects_existing_file_before_apply(monkeypatch, tmp_path):
    report_path = tmp_path / "already-present.json"
    report_path.write_text("preserve")
    called = False

    async def unexpected_purge(*_args, **_kwargs):
        nonlocal called
        called = True
        return {"status": "complete"}

    monkeypatch.setattr(purge_vaultops_retention, "run_purge", unexpected_purge)
    monkeypatch.setattr(
        sys,
        "argv",
        ["purge_vaultops_retention.py", "--apply", "--report-out", str(report_path)],
    )
    monkeypatch.setenv("DATABASE_URL", "postgresql://synthetic/db")
    monkeypatch.setenv("AGENT_TENANT_KEYS", '{"tenant-a":"synthetic-token"}')

    with pytest.raises(SystemExit):
        purge_vaultops_retention.main()
    assert not called
    assert report_path.read_text() == "preserve"


def test_report_path_rejects_repository_destination():
    repository_path = Path(__file__).resolve().parents[2] / "retention-run.json"
    with pytest.raises(ValueError, match="outside the repository"):
        purge_vaultops_retention._reserve_report_file(repository_path)


def test_partial_apply_failure_keeps_a_bounded_failure_report(
    monkeypatch, tmp_path, capsys
):
    report_path = tmp_path / "failed-retention-run.json"

    async def fail_after_start(*_args, **_kwargs):
        assert report_path.exists()
        raise RuntimeError("do not serialize this detail")

    monkeypatch.setattr(purge_vaultops_retention, "run_purge", fail_after_start)
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "purge_vaultops_retention.py",
            "--apply",
            "--report-out",
            str(report_path),
        ],
    )
    monkeypatch.setenv("DATABASE_URL", "postgresql://synthetic/db")
    monkeypatch.setenv("AGENT_TENANT_KEYS", '{"tenant-a":"synthetic-token"}')

    with pytest.raises(SystemExit):
        purge_vaultops_retention.main()
    assert "failure report evidence_sha256=" in capsys.readouterr().err
    envelope = json.loads(report_path.read_text())
    assert envelope["report"] == {"status": "failed", "error_class": "RuntimeError"}
    assert "do not serialize" not in report_path.read_text()
