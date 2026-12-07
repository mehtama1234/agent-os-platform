import hashlib
import json
from datetime import datetime, timedelta, timezone

import pytest

from scripts.register_recovery_manifest_custody import build_custody_attestation
from packages.core.tenant_guard_inventory import IMMUTABLE_DELETE_GUARDS


def _fixture(tmp_path):
    archive = tmp_path / "backup.dump"
    archive.write_bytes(b"synthetic archive bytes")
    manifest = tmp_path / "restore.manifest.json"
    manifest.write_text(json.dumps({
        "format": "agent-os-postgres-recovery-manifest/v7",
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
            "immutable_delete_guard_count": len(IMMUTABLE_DELETE_GUARDS),
            "immutable_delete_guard_inventory_sha256": hashlib.sha256(
                json.dumps(
                    sorted(IMMUTABLE_DELETE_GUARDS), separators=(",", ":")
                ).encode()
            ).hexdigest(),
            "immutable_delete_guards_checked_on_source_and_restore": True,
            "fingerprint_exclusions": [
                "ScottyStudio run-journal rows deleted to immutable tombstones for source-family withdrawal"
            ],
        },
        "restore_quarantine": {
            "trajectory_manifest_candidates": 0,
            "trajectory_manifests_purged": 0,
            "withdrawn_family_splits_invalidated": 0,
            "grouped_splits_purged": 0,
            "integrity_receipt_candidates": 0,
            "integrity_receipts_purged": 0,
            "citedesk_evidence_candidates": 0,
            "citedesk_evidence_purged": 0,
            "forgeproof_bundle_candidates": 0,
            "forgeproof_bundles_purged": 0,
            "vaultops_study_candidates": 0,
            "vaultops_studies_purged": 0,
            "vaultops_receipt_candidates": 0,
            "vaultops_receipts_purged": 0,
            "vaultops_finance_outcome_candidates": 0,
            "vaultops_finance_outcome_receipts_purged": 0,
            "closed_loop_cycle_candidates": 0,
            "closed_loop_cycles_purged": 0,
            "closed_loop_retention_candidates": 0,
            "closed_loop_retention_purged": 0,
            "fast_loop_patch_retention_candidates": 0,
            "fast_loop_patches_purged": 0,
            "purpose_use_receipt_candidates": 0,
            "purpose_use_receipts_purged": 0,
            "purpose_bound_run_candidate_count": 0,
            "purpose_bound_runs_purged": 0,
            "purpose_bound_run_invalid_lineage_count": 0,
            "purpose_bound_run_invalid_lineage_ids_sha256": hashlib.sha256(b"[]").hexdigest(),
            "product_artifact_retention_missing_policy": 0,
            "product_artifact_retention_missing_policy_ids_sha256": hashlib.sha256(b"[]").hexdigest(),
            "product_artifact_retention_invalid_deadlines": 0,
            "product_artifact_retention_invalid_deadline_ids_sha256": hashlib.sha256(b"[]").hexdigest(),
            "scottystudio_run_candidates": 0,
            "scottystudio_run_candidate_ids_sha256": hashlib.sha256(b"[]").hexdigest(),
            "scottystudio_runs_purged": 0,
            "scottystudio_lineage_review_candidates": 0,
            "scottystudio_lineage_review_ids_sha256": hashlib.sha256(b"[]").hexdigest(),
            "source_family_split_quarantine": {
                "status": "clean",
                "trajectory_manifests_purged": 0,
                "integrity_receipts_purged": 0,
                "citedesk_evidence_purged": 0,
                "forgeproof_bundles_purged": 0,
                "scottystudio_runs_purged": 0,
                "vaultops_studies_purged": 0,
                "vaultops_receipts_purged": 0,
                "vaultops_finance_outcome_receipts_purged": 0,
                "closed_loop_cycles_purged": 0,
                "closed_loop_execution_intents_quarantined": 0,
                "closed_loop_outcome_events_purged": 0,
                "grouped_splits_purged": 0,
                "lineage_review_candidate_count": 0,
                "lineage_review_candidate_ids_sha256": hashlib.sha256(b"[]").hexdigest(),
                "closed_loop_execution_intent_review_candidates": 0,
                "closed_loop_outcome_event_review_groups": 0,
            },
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
            },
            "tito_training_source_quarantine": {
                "status": "clean",
                "manifests_checked": 0,
                "candidate_count": 0,
                "purged_count": 0,
                "lineage_review_candidate_count": 0,
                "candidate_ids_sha256": hashlib.sha256(b"[]").hexdigest(),
                "purged_ids_sha256": hashlib.sha256(b"[]").hexdigest(),
            },
            "training_job_lineage_review": {
                "grant_lineage_review_candidates": 0,
                "grant_lineage_review_candidate_ids_sha256": hashlib.sha256(b"[]").hexdigest(),
                "tito_lineage_review_candidates": 0,
                "tito_lineage_review_candidate_ids_sha256": hashlib.sha256(b"[]").hexdigest(),
                "tito_orphan_binding_review_candidates": 0,
                "tito_orphan_binding_review_ids_sha256": hashlib.sha256(b"[]").hexdigest(),
                "source_manifest_review_candidates": 0,
                "source_manifest_review_candidate_ids_sha256": hashlib.sha256(b"[]").hexdigest(),
            },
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
