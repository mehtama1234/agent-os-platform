from __future__ import annotations

import json
import stat
from pathlib import Path

import pytest

from scripts.purge_vaultops_retention import (
    _reserve_report_file,
    _write_retention_report,
)
from scripts.verify_retention_run_report import main as verify_main
from scripts.verify_retention_run_report import verify_report


def _write_report(path, report, *, apply=False):
    _resolved, descriptor = _reserve_report_file(path)
    _write_retention_report(descriptor, report, apply=apply)


def test_verifier_accepts_report_without_disclosing_tenant_detail(tmp_path, capsys):
    report_path = tmp_path / "retention-report.json"
    _write_report(report_path, {
        "mode": "dry_run",
        "status": "review_required",
        "tenants": [{"tenant_id": "opaque-tenant", "candidate_digest": "a" * 64}],
    })

    assert verify_report(report_path) == {
        "status": "review_required",
        "mode": "dry_run",
        "evidence_sha256": json.loads(report_path.read_text())["evidence_sha256"],
    }
    assert verify_main([str(report_path)]) == 0
    assert "opaque-tenant" not in capsys.readouterr().out


def test_verifier_accepts_bounded_failure_report(tmp_path):
    report_path = tmp_path / "failed-retention-report.json"
    _write_report(
        report_path,
        {"status": "failed", "error_class": "RuntimeError"},
        apply=True,
    )
    assert verify_report(report_path)["status"] == "failed"


def test_verifier_rejects_digest_mismatch(tmp_path):
    report_path = tmp_path / "tampered-retention-report.json"
    _write_report(report_path, {"mode": "apply", "status": "complete"}, apply=True)
    envelope = json.loads(report_path.read_text())
    envelope["report"]["status"] = "review_required"
    report_path.write_text(json.dumps(envelope))
    report_path.chmod(0o600)

    with pytest.raises(ValueError, match="digest does not match"):
        verify_report(report_path)


def test_verifier_rejects_insecure_permissions(tmp_path):
    report_path = tmp_path / "insecure-retention-report.json"
    _write_report(report_path, {"mode": "dry_run", "status": "complete"})
    report_path.chmod(0o640)
    assert stat.S_IMODE(report_path.stat().st_mode) == 0o640
    with pytest.raises(ValueError, match="permissions expose"):
        verify_report(report_path)


def test_verifier_rejects_malformed_mode_without_crashing(tmp_path):
    report_path = tmp_path / "malformed-retention-report.json"
    _write_report(report_path, {"mode": "dry_run", "status": "complete"})
    envelope = json.loads(report_path.read_text())
    envelope["mode"] = []
    report_path.write_text(json.dumps(envelope))
    report_path.chmod(0o600)
    with pytest.raises(ValueError, match="mode is invalid"):
        verify_report(report_path)


def test_verifier_rejects_repository_paths():
    repository_report = Path(__file__)
    with pytest.raises(ValueError, match="outside the repository"):
        verify_report(repository_report)
