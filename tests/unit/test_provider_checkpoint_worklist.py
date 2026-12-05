import json
import stat
import sys

import pytest

from scripts import export_provider_checkpoint_worklist as export_worklist


def test_worklist_cli_writes_private_file_and_never_overwrites(monkeypatch, tmp_path, capsys):
    manifest = {
        "format": "provider-checkpoint-deletion-worklist/v1",
        "tenant_id": "tenant-a",
        "generated_at": "2026-12-05T00:00:00+00:00",
        "entries": [{
            "artifact_type": "training_checkpoint",
            "provider": "owner_identifies",
            "checkpoint_id": "provider-secret-checkpoint-id",
            "affected_job_ids": ["job-synthetic"],
            "invalidation_reasons": ["grant_withdrawn"],
            "external_deletion_status": "not_verified",
        }],
        "unresolved_checkpoint_job_count": 0,
        "external_deletion_verified": False,
        "worklist_sha256": "d" * 64,
    }

    class Store:
        def __init__(self, database_url):
            assert database_url == "sqlite:///synthetic.db"

        def provider_checkpoint_deletion_worklist(self, tenant_id):
            assert tenant_id == "tenant-a"
            return manifest

    monkeypatch.setattr(export_worklist, "TrainingInvalidationStore", Store)
    monkeypatch.setenv("APP_DATABASE_URL", "sqlite:///synthetic.db")
    target = tmp_path / "checkpoint-worklist.json"
    monkeypatch.setattr(
        sys,
        "argv",
        ["export_provider_checkpoint_worklist", "--tenant", "tenant-a", "--out", str(target)],
    )

    assert export_worklist.main() == 0
    summary = json.loads(capsys.readouterr().out)
    assert summary["checkpoint_count"] == 1
    assert summary["external_deletion_verified"] is False
    assert summary["worklist_sha256"] == "d" * 64
    assert len(summary["file_sha256"]) == 64
    assert "provider-secret-checkpoint-id" not in json.dumps(summary)
    assert "tenant-a" not in json.dumps(summary)
    assert json.loads(target.read_text()) == manifest
    assert stat.S_IMODE(target.stat().st_mode) == 0o600

    with pytest.raises(SystemExit):
        export_worklist.main()
    assert json.loads(target.read_text()) == manifest


def test_worklist_cli_rejects_repository_output_path(monkeypatch, tmp_path):
    monkeypatch.setenv("APP_DATABASE_URL", "sqlite:///synthetic.db")
    repository_root = export_worklist.Path(__file__).resolve().parents[2]
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "export_provider_checkpoint_worklist",
            "--tenant",
            "tenant-a",
            "--out",
            str(repository_root / "unsafe-worklist.json"),
        ],
    )

    with pytest.raises(SystemExit):
        export_worklist.main()
