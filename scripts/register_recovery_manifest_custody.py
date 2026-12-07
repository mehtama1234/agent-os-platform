"""Create a protected owner attestation for a verified PostgreSQL recovery archive."""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import sys

from scripts.import_vaultops_exports import write_private_manifest
from packages.core.tenant_guard_inventory import IMMUTABLE_DELETE_GUARDS


MANIFEST_FORMAT = "agent-os-postgres-recovery-manifest/v7"
SHA256 = re.compile(r"^[0-9a-f]{64}$")
MAX_MANIFEST_BYTES = 16 * 1024 * 1024


def _unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("JSON object contains duplicate keys")
        result[key] = value
    return result


def _reject_constant(value: str):
    raise ValueError(f"JSON constant {value} is unsupported")


def _nonnegative_int(value) -> bool:
    return isinstance(value, int) and not isinstance(value, bool) and value >= 0


def _sha256(path: Path) -> tuple[str, int]:
    digest = hashlib.sha256()
    size = 0
    with path.open("rb") as source:
        while chunk := source.read(1024 * 1024):
            digest.update(chunk)
            size += len(chunk)
    return digest.hexdigest(), size


def build_custody_attestation(
    *, archive_path: Path, manifest_path: Path, owner_id: str,
    storage_reference_sha256: str, retention_until: str,
    encrypted_at_rest_confirmed: bool, access_control_reviewed: bool,
    created_at: str | None = None,
) -> dict:
    """Bind a local archive to a recovery manifest and owner custody assertions."""
    if not isinstance(owner_id, str) or not owner_id.strip() or len(owner_id) > 128:
        raise ValueError("owner ID must contain 1 to 128 characters")
    if not isinstance(storage_reference_sha256, str) or not SHA256.fullmatch(
        storage_reference_sha256
    ):
        raise ValueError("storage reference must be a lowercase SHA-256 digest")
    if not encrypted_at_rest_confirmed or not access_control_reviewed:
        raise ValueError("encrypted storage and access-control review must be attested")
    try:
        deadline = datetime.fromisoformat(retention_until.replace("Z", "+00:00"))
    except (ValueError, AttributeError):
        raise ValueError("retention deadline must be an ISO-8601 timestamp") from None
    if deadline.tzinfo is None or deadline.utcoffset() is None:
        raise ValueError("retention deadline must include a timezone")
    current = datetime.now(timezone.utc)
    if deadline.astimezone(timezone.utc) <= current:
        raise ValueError("retention deadline must be in the future")
    if created_at is None:
        created = current
    else:
        if not isinstance(created_at, str):
            raise ValueError("custody creation time must be an ISO-8601 timestamp")
        try:
            created = datetime.fromisoformat(created_at.replace("Z", "+00:00"))
        except ValueError:
            raise ValueError("custody creation time must be an ISO-8601 timestamp") from None
        if created.tzinfo is None or created.utcoffset() is None:
            raise ValueError("custody creation time must include a timezone")
        if created.astimezone(timezone.utc) > current:
            raise ValueError("custody creation time cannot be in the future")

    try:
        with manifest_path.open("rb") as source:
            manifest_bytes = source.read(MAX_MANIFEST_BYTES + 1)
    except OSError:
        raise ValueError("recovery manifest is unreadable JSON") from None
    if len(manifest_bytes) > MAX_MANIFEST_BYTES:
        raise ValueError("recovery manifest exceeds the 16 MiB limit")
    try:
        manifest = json.loads(
            manifest_bytes,
            object_pairs_hook=_unique_object,
            parse_constant=_reject_constant,
        )
    except (UnicodeDecodeError, json.JSONDecodeError, RecursionError, ValueError):
        raise ValueError("recovery manifest is unreadable JSON") from None
    if not isinstance(manifest, dict) or manifest.get("format") != MANIFEST_FORMAT:
        raise ValueError("recovery manifest format is not supported")
    verification = manifest.get("verification")
    if not isinstance(verification, dict):
        raise ValueError("recovery manifest verification section is malformed")
    if not all(verification.get(key) is True for key in (
        "archive_restored", "restricted_runtime_role_checked",
        "sanitized_tenant_fingerprints_matched", "scratch_database_removed",
    )):
        raise ValueError("recovery manifest does not record a successful restore rehearsal")
    fingerprint_exclusions = verification.get("fingerprint_exclusions")
    if (
        not isinstance(fingerprint_exclusions, list)
        or "ScottyStudio run-journal rows deleted to immutable tombstones for source-family withdrawal"
        not in fingerprint_exclusions
    ):
        raise ValueError("recovery manifest omits ScottyStudio restore fingerprint accounting")
    if not _nonnegative_int(verification.get("forced_rls_table_count")) or not verification[
        "forced_rls_table_count"
    ]:
        raise ValueError("recovery manifest has no verified forced-RLS table count")
    expected_guard_digest = hashlib.sha256(
        json.dumps(
            sorted(IMMUTABLE_DELETE_GUARDS), separators=(",", ":")
        ).encode()
    ).hexdigest()
    if (
        verification.get("immutable_delete_guard_count")
        != len(IMMUTABLE_DELETE_GUARDS)
        or verification.get("immutable_delete_guard_inventory_sha256")
        != expected_guard_digest
        or verification.get("immutable_delete_guards_checked_on_source_and_restore")
        is not True
    ):
        raise ValueError(
            "recovery manifest does not verify the current immutable delete-guard inventory"
        )
    restore_quarantine = manifest.get("restore_quarantine")
    tito_quarantine = (
        restore_quarantine.get("tito_payload_quarantine")
        if isinstance(restore_quarantine, dict)
        else None
    )
    if not isinstance(tito_quarantine, dict):
        raise ValueError("recovery manifest is missing the TITO quarantine report")
    tito_status = tito_quarantine.get("status")
    if not isinstance(tito_status, str) or tito_status not in {"clean", "purged"}:
        raise ValueError("TITO restore quarantine is unresolved")
    for key in (
        "turns_checked", "candidate_count", "withdrawn_family_candidate_count",
        "purged_count", "provider_calls_quarantined", "lineage_review_candidate_count",
    ):
        if not _nonnegative_int(tito_quarantine.get(key)):
            raise ValueError(f"TITO restore quarantine field {key} is malformed")
    if tito_quarantine["lineage_review_candidate_count"] != 0:
        raise ValueError("TITO restore quarantine still requires lineage review")
    if (
        tito_quarantine["candidate_count"] > tito_quarantine["turns_checked"]
        or tito_quarantine["withdrawn_family_candidate_count"]
        > tito_quarantine["candidate_count"]
        or tito_quarantine["purged_count"] != tito_quarantine["candidate_count"]
        or (tito_status == "clean" and tito_quarantine["candidate_count"] != 0)
    ):
        raise ValueError("TITO restore quarantine counts are inconsistent")
    for key in ("candidate_ids_sha256", "purged_ids_sha256"):
        if not isinstance(tito_quarantine.get(key), str) or not SHA256.fullmatch(
            tito_quarantine[key]
        ):
            raise ValueError(f"TITO restore quarantine field {key} is malformed")
    empty_identity_digest = hashlib.sha256(b"[]").hexdigest()
    if (
        (tito_quarantine["candidate_count"] == 0
         and tito_quarantine["candidate_ids_sha256"] != empty_identity_digest)
        or (tito_quarantine["purged_count"] == 0
            and tito_quarantine["purged_ids_sha256"] != empty_identity_digest)
        or tito_quarantine["candidate_ids_sha256"] != tito_quarantine["purged_ids_sha256"]
    ):
        raise ValueError("TITO restore quarantine identity digests are inconsistent")
    training_quarantine = restore_quarantine.get("tito_training_source_quarantine")
    if not isinstance(training_quarantine, dict):
        raise ValueError("recovery manifest is missing the TITO training-source quarantine report")
    training_status = training_quarantine.get("status")
    if not isinstance(training_status, str) or training_status not in {"clean", "purged"}:
        raise ValueError("TITO training-source restore quarantine is unresolved")
    for key in (
        "manifests_checked", "candidate_count", "purged_count",
        "lineage_review_candidate_count",
    ):
        if not _nonnegative_int(training_quarantine.get(key)):
            raise ValueError(f"TITO training-source quarantine field {key} is malformed")
    if (
        training_quarantine["lineage_review_candidate_count"] != 0
        or training_quarantine["candidate_count"] > training_quarantine["manifests_checked"]
        or training_quarantine["purged_count"] != training_quarantine["candidate_count"]
        or (training_status == "clean" and training_quarantine["candidate_count"] != 0)
        or (training_status == "purged" and training_quarantine["candidate_count"] == 0)
    ):
        raise ValueError("TITO training-source quarantine counts are inconsistent")
    for key in ("candidate_ids_sha256", "purged_ids_sha256"):
        if not isinstance(training_quarantine.get(key), str) or not SHA256.fullmatch(
            training_quarantine[key]
        ):
            raise ValueError(f"TITO training-source quarantine field {key} is malformed")
    if (
        (training_quarantine["candidate_count"] == 0
         and training_quarantine["candidate_ids_sha256"] != empty_identity_digest)
        or (training_quarantine["purged_count"] == 0
            and training_quarantine["purged_ids_sha256"] != empty_identity_digest)
        or training_quarantine["candidate_ids_sha256"]
        != training_quarantine["purged_ids_sha256"]
    ):
        raise ValueError("TITO training-source quarantine identity digests are inconsistent")
    any_tito_payload_purged = bool(
        tito_quarantine["purged_count"] or training_quarantine["purged_count"]
    )
    if (
        (tito_status == "clean" and any_tito_payload_purged)
        or (tito_status == "purged" and not any_tito_payload_purged)
    ):
        raise ValueError("combined TITO quarantine status does not match its subreports")
    job_lineage_review = restore_quarantine.get("training_job_lineage_review")
    if not isinstance(job_lineage_review, dict):
        raise ValueError("recovery manifest is missing training-job lineage review")
    job_lineage_count_fields = (
        "grant_lineage_review_candidates",
        "tito_lineage_review_candidates",
        "tito_orphan_binding_review_candidates",
        "source_manifest_review_candidates",
    )
    job_lineage_digest_fields = (
        "grant_lineage_review_candidate_ids_sha256",
        "tito_lineage_review_candidate_ids_sha256",
        "tito_orphan_binding_review_ids_sha256",
        "source_manifest_review_candidate_ids_sha256",
    )
    for key in job_lineage_count_fields:
        if not _nonnegative_int(job_lineage_review.get(key)):
            raise ValueError(f"training-job lineage review field {key} is malformed")
        if job_lineage_review[key] != 0:
            raise ValueError("training-job lineage review is unresolved")
    for key in job_lineage_digest_fields:
        if not isinstance(job_lineage_review.get(key), str) or not SHA256.fullmatch(
            job_lineage_review[key]
        ):
            raise ValueError(f"training-job lineage review field {key} is malformed")
    if any(
        job_lineage_review[digest_field] != empty_identity_digest
        for count_field, digest_field in zip(
            job_lineage_count_fields, job_lineage_digest_fields, strict=True
        )
        if job_lineage_review[count_field] == 0
    ):
        raise ValueError("empty training-job review counts require the empty identity digest")
    purpose_run_review_count = restore_quarantine.get(
        "purpose_bound_run_invalid_lineage_count"
    )
    purpose_run_review_digest = restore_quarantine.get(
        "purpose_bound_run_invalid_lineage_ids_sha256"
    )
    if not _nonnegative_int(purpose_run_review_count):
        raise ValueError("purpose-bound run lineage review count is malformed")
    if purpose_run_review_count:
        raise ValueError("purpose-bound run lineage review is unresolved")
    if purpose_run_review_digest != empty_identity_digest:
        raise ValueError("empty purpose-bound run review count requires the empty identity digest")
    for key in (
        "product_artifact_retention_missing_policy",
        "product_artifact_retention_invalid_deadlines",
    ):
        if not _nonnegative_int(restore_quarantine.get(key)):
            raise ValueError(f"product-artifact retention field {key} is malformed")
        if restore_quarantine[key] != 0:
            raise ValueError("product-artifact retention review is unresolved")
    for key in (
        "product_artifact_retention_missing_policy_ids_sha256",
        "product_artifact_retention_invalid_deadline_ids_sha256",
    ):
        if not isinstance(restore_quarantine.get(key), str) or not SHA256.fullmatch(
            restore_quarantine[key]
        ):
            raise ValueError(f"product-artifact retention field {key} is malformed")
        if restore_quarantine[key] != empty_identity_digest:
            raise ValueError("empty product-artifact review counts require the empty identity digest")
    scottystudio_counts = (
        "scottystudio_run_candidates",
        "scottystudio_runs_purged",
        "scottystudio_lineage_review_candidates",
    )
    for key in scottystudio_counts:
        if not _nonnegative_int(restore_quarantine.get(key)):
            raise ValueError(f"ScottyStudio restore field {key} is malformed")
    if restore_quarantine["scottystudio_lineage_review_candidates"] != 0:
        raise ValueError("ScottyStudio restore lineage review is unresolved")
    if restore_quarantine["scottystudio_runs_purged"] != restore_quarantine[
        "scottystudio_run_candidates"
    ]:
        raise ValueError("ScottyStudio restore purge count does not match its candidates")
    scottystudio_digests = (
        "scottystudio_run_candidate_ids_sha256",
        "scottystudio_lineage_review_ids_sha256",
    )
    for key in scottystudio_digests:
        if not isinstance(restore_quarantine.get(key), str) or not SHA256.fullmatch(
            restore_quarantine[key]
        ):
            raise ValueError(f"ScottyStudio restore field {key} is malformed")
    if (
        (restore_quarantine["scottystudio_run_candidates"] == 0
         and restore_quarantine["scottystudio_run_candidate_ids_sha256"] != empty_identity_digest)
        or (restore_quarantine["scottystudio_run_candidates"] > 0
            and restore_quarantine["scottystudio_run_candidate_ids_sha256"] == empty_identity_digest)
        or restore_quarantine["scottystudio_lineage_review_ids_sha256"] != empty_identity_digest
    ):
        raise ValueError("ScottyStudio restore identity digests are inconsistent")
    source_family_quarantine = restore_quarantine.get("source_family_split_quarantine")
    if not isinstance(source_family_quarantine, dict):
        raise ValueError("recovery manifest is missing source-family restore quarantine")
    if source_family_quarantine.get("status") not in {"clean", "purged"}:
        raise ValueError("source-family restore quarantine is unresolved")
    source_family_purge_fields = (
        "trajectory_manifests_purged",
        "integrity_receipts_purged",
        "citedesk_evidence_purged",
        "forgeproof_bundles_purged",
        "scottystudio_runs_purged",
        "vaultops_studies_purged",
        "vaultops_receipts_purged",
        "vaultops_finance_outcome_receipts_purged",
        "closed_loop_cycles_purged",
        "closed_loop_execution_intents_quarantined",
        "closed_loop_outcome_events_purged",
        "grouped_splits_purged",
    )
    for key in source_family_purge_fields:
        if not _nonnegative_int(source_family_quarantine.get(key)):
            raise ValueError(f"source-family restore field {key} is malformed")
    has_source_family_purges = any(
        source_family_quarantine[key] > 0 for key in source_family_purge_fields
    )
    if (
        source_family_quarantine["status"] == "clean" and has_source_family_purges
    ) or (
        source_family_quarantine["status"] == "purged" and not has_source_family_purges
    ):
        raise ValueError("source-family restore status does not match its purge totals")
    source_family_review_count = source_family_quarantine.get(
        "lineage_review_candidate_count"
    )
    source_family_review_digest = source_family_quarantine.get(
        "lineage_review_candidate_ids_sha256"
    )
    if not _nonnegative_int(source_family_review_count) or source_family_review_count != 0:
        raise ValueError("source-family restore lineage review is unresolved")
    if source_family_review_digest != empty_identity_digest:
        raise ValueError("empty source-family review count requires the empty identity digest")
    for key in (
        "closed_loop_execution_intent_review_candidates",
        "closed_loop_outcome_event_review_groups",
    ):
        if not _nonnegative_int(source_family_quarantine.get(key)):
            raise ValueError(f"source-family restore field {key} is malformed")
        if source_family_quarantine[key] != 0:
            raise ValueError("source-family restore has unresolved Closed-Loop evidence")
    purge_count_pairs = (
        ("trajectory_manifest_candidates", "trajectory_manifests_purged"),
        ("withdrawn_family_splits_invalidated", "grouped_splits_purged"),
        ("integrity_receipt_candidates", "integrity_receipts_purged"),
        ("citedesk_evidence_candidates", "citedesk_evidence_purged"),
        ("forgeproof_bundle_candidates", "forgeproof_bundles_purged"),
        ("scottystudio_run_candidates", "scottystudio_runs_purged"),
        ("vaultops_study_candidates", "vaultops_studies_purged"),
        ("vaultops_receipt_candidates", "vaultops_receipts_purged"),
        (
            "vaultops_finance_outcome_candidates",
            "vaultops_finance_outcome_receipts_purged",
        ),
        ("closed_loop_cycle_candidates", "closed_loop_cycles_purged"),
        ("closed_loop_retention_candidates", "closed_loop_retention_purged"),
        ("fast_loop_patch_retention_candidates", "fast_loop_patches_purged"),
        ("purpose_use_receipt_candidates", "purpose_use_receipts_purged"),
        ("purpose_bound_run_candidate_count", "purpose_bound_runs_purged"),
    )
    for candidates_key, purged_key in purge_count_pairs:
        candidate_count = restore_quarantine.get(candidates_key)
        purged_count = restore_quarantine.get(purged_key)
        if not _nonnegative_int(candidate_count) or not _nonnegative_int(purged_count):
            raise ValueError(
                f"restore quarantine fields {candidates_key}/{purged_key} are malformed"
            )
        if candidate_count != purged_count:
            raise ValueError(
                f"restore quarantine fields {candidates_key}/{purged_key} disagree"
            )
    expected_archive = manifest.get("archive")
    if not isinstance(expected_archive, dict):
        raise ValueError("recovery manifest archive section is malformed")
    if (
        expected_archive.get("file_name") != archive_path.name
        or not _nonnegative_int(expected_archive.get("bytes"))
        or not isinstance(expected_archive.get("sha256"), str)
        or not SHA256.fullmatch(expected_archive["sha256"])
    ):
        raise ValueError("recovery manifest archive identity is malformed")
    actual_archive_sha256, actual_archive_bytes = _sha256(archive_path)
    if (expected_archive["sha256"] != actual_archive_sha256
            or expected_archive["bytes"] != actual_archive_bytes):
        raise ValueError("archive does not match the recovery manifest")

    return {
        "format": "agent-os-recovery-manifest-custody/v7",
        "created_at": created.astimezone(timezone.utc).isoformat(),
        "owner_id": owner_id,
        "archive_sha256": actual_archive_sha256,
        "archive_bytes": actual_archive_bytes,
        "recovery_manifest_sha256": hashlib.sha256(manifest_bytes).hexdigest(),
        "tito_quarantine_status": tito_status,
        "tito_training_source_quarantine_sha256": hashlib.sha256(
            json.dumps(
                training_quarantine,
                sort_keys=True,
                separators=(",", ":"),
                ensure_ascii=False,
            ).encode("utf-8")
        ).hexdigest(),
        "training_job_lineage_review_sha256": hashlib.sha256(
            json.dumps(
                job_lineage_review,
                sort_keys=True,
                separators=(",", ":"),
                ensure_ascii=False,
            ).encode("utf-8")
        ).hexdigest(),
        "purpose_bound_run_lineage_review_sha256": hashlib.sha256(
            json.dumps(
                {
                    "count": purpose_run_review_count,
                    "ids_sha256": purpose_run_review_digest,
                },
                sort_keys=True,
                separators=(",", ":"),
            ).encode()
        ).hexdigest(),
        "product_artifact_retention_review_sha256": hashlib.sha256(
            json.dumps(
                {
                    key: restore_quarantine[key]
                    for key in (
                        "product_artifact_retention_missing_policy",
                        "product_artifact_retention_missing_policy_ids_sha256",
                        "product_artifact_retention_invalid_deadlines",
                        "product_artifact_retention_invalid_deadline_ids_sha256",
                    )
                },
                sort_keys=True,
                separators=(",", ":"),
                ensure_ascii=False,
            ).encode("utf-8")
        ).hexdigest(),
        "scottystudio_restore_quarantine_sha256": hashlib.sha256(
            json.dumps(
                {
                    key: restore_quarantine[key]
                    for key in (
                        "scottystudio_run_candidates",
                        "scottystudio_run_candidate_ids_sha256",
                        "scottystudio_runs_purged",
                        "scottystudio_lineage_review_candidates",
                        "scottystudio_lineage_review_ids_sha256",
                    )
                },
                sort_keys=True,
                separators=(",", ":"),
                ensure_ascii=False,
            ).encode("utf-8")
        ).hexdigest(),
        "source_family_restore_quarantine_sha256": hashlib.sha256(
            json.dumps(
                source_family_quarantine,
                sort_keys=True,
                separators=(",", ":"),
                ensure_ascii=False,
            ).encode("utf-8")
        ).hexdigest(),
        "restore_purge_count_pairs_sha256": hashlib.sha256(
            json.dumps(
                {
                    key: restore_quarantine[key]
                    for pair in purge_count_pairs
                    for key in pair
                },
                sort_keys=True,
                separators=(",", ":"),
                ensure_ascii=False,
            ).encode("utf-8")
        ).hexdigest(),
        "tito_quarantine_sha256": hashlib.sha256(
            json.dumps(
                tito_quarantine,
                sort_keys=True,
                separators=(",", ":"),
                ensure_ascii=False,
            ).encode("utf-8")
        ).hexdigest(),
        "storage_reference_sha256": storage_reference_sha256,
        "retention_until": deadline.astimezone(timezone.utc).isoformat(),
        "encrypted_at_rest_owner_attested": True,
        "access_control_reviewed_by_owner": True,
        "custody_status": "owner_attested",
        "external_copy_deletion": "not_verified",
        "independent_custody_verification": False,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", required=True, type=Path)
    parser.add_argument("--manifest", required=True, type=Path)
    parser.add_argument("--owner-id", required=True)
    parser.add_argument(
        "--storage-reference-sha256", required=True,
        help="SHA-256 of the storage locator; the locator itself is not retained",
    )
    parser.add_argument("--retention-until", required=True)
    parser.add_argument("--encrypted-at-rest-confirmed", action="store_true")
    parser.add_argument("--access-control-reviewed", action="store_true")
    parser.add_argument("--custody-out", required=True, type=Path)
    args = parser.parse_args()

    root = Path(__file__).resolve().parents[1]
    archive = args.archive.expanduser().resolve()
    manifest = args.manifest.expanduser().resolve()
    output = args.custody_out.expanduser().resolve()
    for name, path in (("archive", archive), ("manifest", manifest), ("custody output", output)):
        try:
            path.relative_to(root)
        except ValueError:
            pass
        else:
            parser.error(f"{name} must be outside the repository")
    if archive == manifest or output in {archive, manifest}:
        parser.error("archive, manifest, and custody output must be separate files")
    if not archive.is_file() or not manifest.is_file():
        parser.error("archive and manifest must be existing files")
    if not output.parent.is_dir() or output.exists():
        parser.error("custody output parent must exist and output must not already exist")

    try:
        receipt = build_custody_attestation(
            archive_path=archive, manifest_path=manifest,
            owner_id=args.owner_id,
            storage_reference_sha256=args.storage_reference_sha256,
            retention_until=args.retention_until,
            encrypted_at_rest_confirmed=args.encrypted_at_rest_confirmed,
            access_control_reviewed=args.access_control_reviewed,
        )
        write_private_manifest(output, receipt)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    receipt_bytes = json.dumps(receipt, sort_keys=True, separators=(",", ":")).encode()
    print(f"Custody attestation created: sha256={hashlib.sha256(receipt_bytes).hexdigest()}")
    print("Custody status: owner_attested; external copy deletion: not_verified")
    return 0


if __name__ == "__main__":
    sys.exit(main())
