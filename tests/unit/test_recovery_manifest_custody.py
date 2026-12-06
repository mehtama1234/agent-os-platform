import hashlib
import json
from datetime import datetime, timedelta, timezone

import pytest

from scripts.register_recovery_manifest_custody import build_custody_attestation


def _fixture(tmp_path):
    archive = tmp_path / "backup.dump"
    archive.write_bytes(b"synthetic archive bytes")
    manifest = tmp_path / "restore.manifest.json"
    manifest.write_text(json.dumps({
        "format": "agent-os-postgres-recovery-manifest/v2",
        "archive": {
            "file_name": archive.name,
            "sha256": hashlib.sha256(archive.read_bytes()).hexdigest(),
            "bytes": archive.stat().st_size,
        },
        "verification": {
            "archive_restored": True,
            "restricted_runtime_role_checked": True,
            "sanitized_tenant_fingerprints_matched": True,
            "scratch_database_removed": True,
            "forced_rls_table_count": 1,
        },
        "restore_quarantine": {
            "tito_payload_quarantine": {
                "status": "clean",
                "turns_checked": 0,
                "candidate_count": 0,
                "withdrawn_family_candidate_count": 0,
                "purged_count": 0,
                "provider_calls_quarantined": 0,
                "lineage_review_candidate_count": 0,
                "candidate_ids_sha256": hashlib.sha256(b"[]").hexdigest(),
                "purged_ids_sha256": hashlib.sha256(b"[]").hexdigest(),
            }
        },
    }))
    return archive, manifest


def _build(archive, manifest, **overrides):
    values = {
        "archive_path": archive,
        "manifest_path": manifest,
        "owner_id": "account-owner-1",
        "storage_reference_sha256": "a" * 64,
        "retention_until": (datetime.now(timezone.utc) + timedelta(days=30)).isoformat(),
        "encrypted_at_rest_confirmed": True,
        "access_control_reviewed": True,
    }
    values.update(overrides)
    return build_custody_attestation(**values)


def test_custody_attestation_binds_archive_and_keeps_external_deletion_unverified(tmp_path):
    archive, manifest = _fixture(tmp_path)
    receipt = _build(archive, manifest)
    assert receipt["archive_sha256"] == hashlib.sha256(archive.read_bytes()).hexdigest()
    assert receipt["recovery_manifest_sha256"] == hashlib.sha256(manifest.read_bytes()).hexdigest()
    assert receipt["storage_reference_sha256"] == "a" * 64
    assert receipt["custody_status"] == "owner_attested"
    assert receipt["external_copy_deletion"] == "not_verified"
    assert receipt["independent_custody_verification"] is False


def test_custody_attestation_rejects_manifest_archive_mismatch(tmp_path):
    archive, manifest = _fixture(tmp_path)
    archive.write_bytes(b"different archive")
    with pytest.raises(ValueError, match="does not match"):
        _build(archive, manifest)


def test_custody_attestation_requires_explicit_storage_controls(tmp_path):
    archive, manifest = _fixture(tmp_path)
    with pytest.raises(ValueError, match="must be attested"):
        _build(archive, manifest, encrypted_at_rest_confirmed=False)
