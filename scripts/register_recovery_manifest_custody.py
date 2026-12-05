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


MANIFEST_FORMAT = "agent-os-postgres-recovery-manifest/v1"
SHA256 = re.compile(r"^[0-9a-f]{64}$")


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
    if not owner_id or len(owner_id) > 128:
        raise ValueError("owner ID must contain 1 to 128 characters")
    if not SHA256.fullmatch(storage_reference_sha256):
        raise ValueError("storage reference must be a lowercase SHA-256 digest")
    if not encrypted_at_rest_confirmed or not access_control_reviewed:
        raise ValueError("encrypted storage and access-control review must be attested")
    try:
        deadline = datetime.fromisoformat(retention_until.replace("Z", "+00:00"))
    except (ValueError, AttributeError):
        raise ValueError("retention deadline must be an ISO-8601 timestamp") from None
    if deadline.tzinfo is None:
        raise ValueError("retention deadline must include a timezone")
    if deadline.astimezone(timezone.utc) <= datetime.now(timezone.utc):
        raise ValueError("retention deadline must be in the future")

    try:
        manifest_bytes = manifest_path.read_bytes()
        manifest = json.loads(manifest_bytes)
    except (OSError, json.JSONDecodeError):
        raise ValueError("recovery manifest is unreadable JSON") from None
    if not isinstance(manifest, dict) or manifest.get("format") != MANIFEST_FORMAT:
        raise ValueError("recovery manifest format is not supported")
    verification = manifest.get("verification") or {}
    if not all(verification.get(key) is True for key in (
        "archive_restored", "restricted_runtime_role_checked",
        "sanitized_tenant_fingerprints_matched", "scratch_database_removed",
    )):
        raise ValueError("recovery manifest does not record a successful restore rehearsal")
    expected_archive = manifest.get("archive") or {}
    actual_archive_sha256, actual_archive_bytes = _sha256(archive_path)
    if (expected_archive.get("sha256") != actual_archive_sha256
            or expected_archive.get("bytes") != actual_archive_bytes):
        raise ValueError("archive does not match the recovery manifest")

    return {
        "format": "agent-os-recovery-manifest-custody/v1",
        "created_at": created_at or datetime.now(timezone.utc).isoformat(),
        "owner_id": owner_id,
        "archive_sha256": actual_archive_sha256,
        "archive_bytes": actual_archive_bytes,
        "recovery_manifest_sha256": hashlib.sha256(manifest_bytes).hexdigest(),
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
