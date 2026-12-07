"""Unit tests for ADR-255: M4 field-evidence collector CLI and Cloud Staging IaC kit."""

from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import re

import pytest

from scripts.collect_m4_evidence import (
    CONDITIONAL_M4_GATES,
    MAX_EVIDENCE_BYTES,
    REQUIRED_M4_GATES,
    collect_evidence_inventory,
    main,
)
from scripts.verify_m4_field_evidence_packet import (
    CONDITIONAL_M4_GATES as VERIFIER_CONDITIONAL_GATES,
    REQUIRED_M4_GATES as VERIFIER_REQUIRED_GATES,
)


REPO_ROOT = Path(__file__).resolve().parents[2]
INFRA_DIR = REPO_ROOT / "infra" / "cloudrun-postgres17"


def _write_mode_file(path: Path, content: bytes, mode: int = 0o600) -> str:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(content)
    os.chmod(path, mode)
    return hashlib.sha256(content).hexdigest()


def test_gate_sets_match_canonical_m4_verifier() -> None:
    assert set(REQUIRED_M4_GATES) == set(VERIFIER_REQUIRED_GATES)
    assert len(REQUIRED_M4_GATES) == 5
    assert set(CONDITIONAL_M4_GATES) == set(VERIFIER_CONDITIONAL_GATES)
    assert len(CONDITIONAL_M4_GATES) == 2


def test_missing_gates_return_exit_1_with_explicit_missing_list(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    evidence_dir = tmp_path / "m4-empty"
    evidence_dir.mkdir()

    exit_code = main(["--evidence-dir", str(evidence_dir), "--json"])
    assert exit_code == 1

    payload = json.loads(capsys.readouterr().out)
    assert payload["inventory_complete"] is False
    assert payload["m4_field_gate_cleared"] is False
    assert payload["missing_gates"] == list(REQUIRED_M4_GATES)


def test_partial_gates_report_only_remaining_missing_gates(tmp_path: Path) -> None:
    evidence_dir = tmp_path / "m4-partial"
    evidence_dir.mkdir()
    present = REQUIRED_M4_GATES[:2]
    for gate in present:
        _write_mode_file(evidence_dir / f"{gate}.json", b'{"ok": true}\n', mode=0o600)

    report = collect_evidence_inventory(evidence_dir)
    assert report["inventory_complete"] is False
    assert report["m4_field_gate_cleared"] is False
    assert report["missing_gates"] == list(REQUIRED_M4_GATES[2:])


def test_world_readable_0644_evidence_flagged_as_permission_violation_fail_closed(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    evidence_dir = tmp_path / "m4-insecure"
    evidence_dir.mkdir()

    for idx, gate in enumerate(REQUIRED_M4_GATES):
        mode = 0o644 if idx == 0 else 0o600
        _write_mode_file(
            evidence_dir / f"{gate}.json",
            f'{{"gate": "{gate}"}}\n'.encode("utf-8"),
            mode=mode,
        )

    exit_code = main(["--evidence-dir", str(evidence_dir), "--json"])
    assert exit_code == 1

    payload = json.loads(capsys.readouterr().out)
    assert payload["inventory_complete"] is False
    assert payload["m4_field_gate_cleared"] is False
    assert payload["missing_gates"] == []
    assert len(payload["permission_violations"]) == 1
    violation = payload["permission_violations"][0]
    assert violation["gate"] == REQUIRED_M4_GATES[0]
    assert violation["code"] == "permission_violation"
    assert violation["mode"] == "0644"
    assert payload["gates"][REQUIRED_M4_GATES[0]]["status"] == "invalid"


def test_symlink_evidence_rejected_fail_closed(tmp_path: Path) -> None:
    evidence_dir = tmp_path / "m4-symlink"
    evidence_dir.mkdir()
    outside = tmp_path / "outside.json"
    _write_mode_file(outside, b'{"external": true}\n', mode=0o600)

    for idx, gate in enumerate(REQUIRED_M4_GATES):
        if idx == 0:
            os.symlink(outside, evidence_dir / f"{gate}.json")
        else:
            _write_mode_file(evidence_dir / f"{gate}.json", b"{}\n", mode=0o600)

    report = collect_evidence_inventory(evidence_dir)
    assert report["inventory_complete"] is False
    assert report["m4_field_gate_cleared"] is False
    assert any(v["code"] == "symlink_violation" for v in report["violations"])


def test_oversized_evidence_rejected_fail_closed(tmp_path: Path) -> None:
    evidence_dir = tmp_path / "m4-oversized"
    evidence_dir.mkdir()

    for idx, gate in enumerate(REQUIRED_M4_GATES):
        if idx == 0:
            big_path = evidence_dir / f"{gate}.bin"
            big_path.write_bytes(b"A" * (MAX_EVIDENCE_BYTES + 1))
            os.chmod(big_path, 0o600)
        else:
            _write_mode_file(evidence_dir / f"{gate}.json", b"{}\n", mode=0o600)

    report = collect_evidence_inventory(evidence_dir)
    assert report["inventory_complete"] is False
    assert report["m4_field_gate_cleared"] is False
    assert any(v["code"] == "size_limit_violation" for v in report["violations"])


def test_complete_mode_0600_evidence_produces_deterministic_sha256_and_keeps_gate_uncleared(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    evidence_dir = tmp_path / "m4-complete"
    evidence_dir.mkdir()

    expected_digests: dict[str, str] = {}
    for idx, gate in enumerate(REQUIRED_M4_GATES):
        payload_bytes = f'{{"gate":"{gate}","rehearsal":"owner-op"}}\n'.encode("utf-8")
        # Exercise both subdirectory layout and flat file layout
        if idx % 2 == 0:
            target = evidence_dir / gate / "artifact.json"
        else:
            target = evidence_dir / f"{gate}.json"
        expected_digests[gate] = _write_mode_file(target, payload_bytes, mode=0o600)

    exit_code = main(["--evidence-dir", str(evidence_dir), "--json"])
    assert exit_code == 0

    report = json.loads(capsys.readouterr().out)
    assert report["inventory_complete"] is True
    assert report["missing_gates"] == []
    assert report["permission_violations"] == []
    assert report["violations"] == []
    # Honest boundary: local inventory NEVER clears M4 without external signature verification
    assert report["m4_field_gate_cleared"] is False

    for gate, expected_sha in expected_digests.items():
        gate_entry = report["gates"][gate]
        assert gate_entry["status"] == "collected"
        assert len(gate_entry["artifacts"]) == 1
        artifact = gate_entry["artifacts"][0]
        assert artifact["mode"] == "0600"
        assert artifact["valid"] is True
        assert artifact["sha256"] == expected_sha

    # Deterministic repeat run produces identical digests
    repeat_report = collect_evidence_inventory(evidence_dir)
    assert repeat_report == report


def test_terraform_kit_enforces_security_invariants_and_zero_hardcoded_secrets() -> None:
    main_tf = (INFRA_DIR / "main.tf").read_text(encoding="utf-8")
    variables_tf = (INFRA_DIR / "variables.tf").read_text(encoding="utf-8")
    outputs_tf = (INFRA_DIR / "outputs.tf").read_text(encoding="utf-8")
    readme_md = (INFRA_DIR / "README.md").read_text(encoding="utf-8")
    all_tf = "\n".join([main_tf, variables_tf, outputs_tf])

    # Required platform invariants
    assert 'name  = "AGENT_ENV"' in main_tf
    assert 'default     = "staging"' in variables_tf
    assert 'database_version    = "POSTGRES_17"' in main_tf
    assert "require_ssl  = true" in main_tf
    assert '"10001:10001"' in main_tf
    assert "agent_os_migrator" in main_tf and "agent_os_migrator" in variables_tf
    assert "agent_os_app" in main_tf and "agent_os_app" in variables_tf

    # Required Secret Manager references
    for env_name in (
        "DATABASE_URL",
        "AGENT_TENANT_KEYS",
        "CITEDESK_ARTIFACT_KEY",
        "VAULTOPS_STRIPE_RESTRICTED_KEY",
    ):
        assert f'name = "{env_name}"' in main_tf
    assert "secret_key_ref" in main_tf

    # Zero hardcoded secret literals in Terraform files
    forbidden_patterns = (
        r"sk_live_[A-Za-z0-9]+",
        r"sk_test_[A-Za-z0-9]+",
        r"rk_live_[A-Za-z0-9]+",
        r"rk_test_[A-Za-z0-9]+",
        r"postgresql(\+asyncpg)?://[^:\s]+:[^@\s]+@",
        r'password\s*=\s*"[^"]+"',
        r"BEGIN (RSA |EC |OPENSSH )?PRIVATE KEY",
    )
    for pattern in forbidden_patterns:
        assert re.search(pattern, all_tf) is None, f"Forbidden secret pattern matched: {pattern}"

    # Honest M4/M5 governance boundary in README
    assert "does **NOT** clear M4" in readme_md
    assert "distinct reviewer signoff" in readme_md.lower()
