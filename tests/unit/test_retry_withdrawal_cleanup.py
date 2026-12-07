from pathlib import Path
from types import SimpleNamespace
import json
import os
import stat

import pytest

from scripts import retry_withdrawal_cleanup as retry


def test_base_url_requires_https_or_loopback_http():
    assert retry._base_url("https://platform.example/api/") == "https://platform.example/api"
    assert retry._base_url("http://127.0.0.1:8000") == "http://127.0.0.1:8000"
    with pytest.raises(ValueError):
        retry._base_url("http://platform.example")
    with pytest.raises(ValueError):
        retry._base_url("https://user:secret@platform.example")


def test_apply_retries_withdrawal_then_reads_owner_history(monkeypatch):
    monkeypatch.setenv("AGENT_CLEANUP_RETRY_TOKEN", "secret-owner-token")
    calls = []

    def fake_request(base_url, token, method, path, body=None, *, include_headers=False):
        calls.append((base_url, token, method, path, body))
        if method == "POST":
            return 200, {"status": "withdrawn"}, {
                "x-withdrawal-cleanup-attempt-id": "a" * 32,
                "x-withdrawal-cleanup-result-sha256": "d" * 64,
            }
        return 200, {
            "attempts": [{
                "status": "complete",
                "attempt_id": "a" * 32,
                "target_type": "purpose_grant",
                "target_id": "b" * 32,
                "result_sha256": "d" * 64,
            }],
            "history_truncated": False,
            "next_cursor": None,
            "snapshot_count": 1,
            "purged_attempt_count": 0,
            "purged_attempt_ids_sha256": "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
        }

    monkeypatch.setattr(retry, "_request", fake_request)
    result = retry.run(SimpleNamespace(
        base_url="https://platform.example",
        target_type="purpose_grant",
        target_id="b" * 32,
        mode="apply",
    ))
    assert calls == [
        (
            "https://platform.example",
            "secret-owner-token",
            "POST",
            f"/v1/consents/grants/{'b' * 32}/withdraw",
            {"reason": "owner_requested_cleanup_retry"},
        ),
        (
            "https://platform.example",
            "secret-owner-token",
            "GET",
            f"/v1/consents/grants/{'b' * 32}/cleanup-attempts?limit=20",
            None,
        ),
    ]
    assert result["attempts"][0]["status"] == "complete"
    assert result["history_page_count"] == 1
    assert result["snapshot_attempt_count"] == 1
    assert result["action_attempt_id"] == "a" * 32
    assert result["action_result_sha256"] == "d" * 64
    assert result["action_attempt_status"] == "complete"
    assert "secret-owner-token" not in json.dumps(result)


def test_source_family_retry_action_extracts_attempt_evidence_from_response_body():
    attempt = {
        "attempt_id": "c" * 32,
        "result_sha256": "d" * 64,
        "status": "review_required",
    }
    assert retry._action_attempt(
        202, {"cleanup_attempt": attempt}, {}, "source_family"
    ) == attempt


def test_protected_report_is_private_external_and_exclusive(tmp_path):
    report = {"version": 1, "status": "complete"}
    target = tmp_path / "cleanup-report.json"
    digest = retry._write_report(target, report)
    assert len(digest) == 64
    assert stat.S_IMODE(os.stat(target).st_mode) == 0o600
    saved = json.loads(target.read_text())
    assert saved == {"report": report, "report_sha256": digest}
    with pytest.raises(FileExistsError):
        retry._write_report(target, report)
    with pytest.raises(ValueError, match="outside the repository"):
        retry._reserve_report(Path(retry.ROOT) / "report.json")
