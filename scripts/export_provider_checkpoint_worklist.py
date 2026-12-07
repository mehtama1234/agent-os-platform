"""Write a protected worklist of checkpoints whose source training grant was revoked.

The file is an owner aid for provider-side reconciliation. Exporting it does not
delete a checkpoint or verify provider, backup, log, or export copies.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path

from scripts.import_vaultops_exports import write_private_manifest
from packages.plane3_flywheel.training_consent import TrainingInvalidationStore


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tenant", required=True, help="Tenant to inventory")
    parser.add_argument(
        "--out",
        required=True,
        type=Path,
        help="New protected worklist path outside this repository (mode 0600)",
    )
    args = parser.parse_args()
    if not args.tenant.strip():
        parser.error("--tenant must be non-empty")
    database_url = os.getenv("APP_DATABASE_URL", "")
    if not database_url:
        parser.error("APP_DATABASE_URL is required")
    repository_root = Path(__file__).resolve().parents[1]
    output_path = args.out.expanduser().resolve()
    try:
        output_path.relative_to(repository_root)
    except ValueError:
        pass
    else:
        parser.error("--out must be outside the repository")
    if not output_path.parent.is_dir():
        parser.error("--out parent directory must already exist")
    try:
        manifest = TrainingInvalidationStore(database_url).provider_checkpoint_deletion_worklist(
            args.tenant
        )
        write_private_manifest(output_path, manifest)
    except Exception as exc:
        parser.error(f"provider checkpoint worklist failed ({type(exc).__name__})")
    encoded = json.dumps(manifest, sort_keys=True, separators=(",", ":")).encode()
    print(json.dumps({
        "status": "worklist_created",
        "checkpoint_count": len(manifest["entries"]),
        "unresolved_checkpoint_job_count": manifest["unresolved_checkpoint_job_count"],
        "external_deletion_verified": False,
        "worklist_sha256": manifest["worklist_sha256"],
        "file_sha256": hashlib.sha256(encoded).hexdigest(),
        "output_mode": "0600",
    }, sort_keys=True, separators=(",", ":")))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
