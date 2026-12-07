import hashlib
import json
import os
import sys

import pytest

from scripts.run_m4_synthetic_rehearsal import (
    EXPECTED_STAGE_NAMES,
    ROOT,
    _protected_output_path,
    _safe_test_environment,
    _stage_record,
    build_rehearsal_report,
)


def test_rehearsal_report_binds_results_and_keeps_external_gates_open():
    stages = [
        {"name": name, "status": "pass", "output_sha256": "a" * 64}
        for name in EXPECTED_STAGE_NAMES
    ]
    report = build_rehearsal_report(
        commit="b" * 40,
        branch="pilot/test",
        heads=["c" * 12],
        stages=stages,
    )
    digest_input = dict(report)
    digest = digest_input.pop("evidence_sha256")
    assert hashlib.sha256(
        json.dumps(digest_input, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest() == digest
    assert report["repo_synthetic_status"] == "pass"
    assert report["hosted_field_readiness"] == "not_assessed"
    assert all(gate["status"] == "not_run" for gate in report["external_gates"])


def test_rehearsal_output_is_outside_repo_and_never_overwritten(tmp_path):
    output = tmp_path / "m4-evidence.json"
    assert _protected_output_path(output) == output
    output.write_text("existing")
    with pytest.raises(ValueError, match="must not already exist"):
        _protected_output_path(output)
    with pytest.raises(ValueError, match="outside the repository"):
        _protected_output_path(ROOT / "evidence.json")


def test_rehearsal_environment_strips_provider_and_database_credentials(monkeypatch):
    monkeypatch.setenv("DATABASE_URL", "postgresql://private")
    monkeypatch.setenv("TEST_POSTGRES_ADMIN_URL", "postgresql://private-admin")
    monkeypatch.setenv("STRIPE_RESTRICTED_READ_KEY", "rk_live_private")
    monkeypatch.setenv("AGENT_TENANT_KEYS", "private-tenant-secret")
    monkeypatch.setenv("PATH", "/usr/bin")
    env = _safe_test_environment()
    assert env["PATH"] == "/usr/bin"
    assert not {"DATABASE_URL", "TEST_POSTGRES_ADMIN_URL", "STRIPE_RESTRICTED_READ_KEY", "AGENT_TENANT_KEYS"} & set(env)
    assert "private" not in json.dumps(env)


def test_rehearsal_stage_hashes_output_without_retaining_it():
    record = _stage_record(
        "safe-output",
        [sys.executable, "-c", "print('private synthetic fixture')"],
        {"PATH": os.environ.get("PATH", "")},
        scope=["synthetic-test"],
    )
    assert record["status"] == "pass"
    assert len(record["output_sha256"]) == 64
    assert len(record["command_sha256"]) == 64
    assert "private synthetic fixture" not in json.dumps(record)
