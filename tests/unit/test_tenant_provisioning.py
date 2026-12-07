import json
import stat

import pytest

from scripts.provision_tenant import build_payload, write_secret_file


def test_provision_bundle_has_distinct_compatible_tenant_operator_tokens():
    payload = build_payload(
        "partner-one", ["Coordinator", "Reviewer"], ["Coordinator"]
    )
    assert payload["tenant_id"] == "partner-one"
    assert payload["release_operators"] == ["Coordinator"]
    credentials = list(payload["tenant_keys"].values())
    assert len(credentials) == len(set(credentials)) == 2
    assert all(len(token) >= 24 for token in credentials)


def test_provision_bundle_rejects_invalid_roles():
    with pytest.raises(ValueError, match="Release operators"):
        build_payload("partner-one", ["Coordinator"], ["Reviewer"])
    with pytest.raises(ValueError, match="unique named operator"):
        build_payload("partner-one", [], ["Coordinator"])


def test_secret_file_is_private_outside_repo_and_never_overwritten(tmp_path):
    path = tmp_path / "partner-one.json"
    payload = build_payload("partner-one", ["Coordinator"], ["Coordinator"])
    write_secret_file(path, payload)
    assert stat.S_IMODE(path.stat().st_mode) == 0o600
    assert json.loads(path.read_text()) == payload
    with pytest.raises(FileExistsError):
        write_secret_file(path, payload)
    assert json.loads(path.read_text()) == payload


def test_secret_file_refuses_output_inside_repository(tmp_path):
    from scripts.provision_tenant import REPOSITORY_ROOT

    path = REPOSITORY_ROOT / ".test-provisioning-secret"
    try:
        with pytest.raises(ValueError, match="outside the repository"):
            write_secret_file(path, {})
        assert not path.exists()
    finally:
        path.unlink(missing_ok=True)
