"""Write a protected TITO withdrawal/reconciliation worklist.

The worklist contains opaque run/request IDs for an authorized operator. It is
not evidence of provider-side deletion or authorization to replay a request.
"""

from __future__ import annotations

import argparse
from hashlib import sha256
import json
import os
from pathlib import Path

from packages.core.database import PilotDatabase
from packages.plane3_flywheel.tito_deletion_worklist import (
    build_tito_withdrawal_worklist,
)
from scripts.import_vaultops_exports import write_private_manifest


def build_worklist(
    database_url: str,
    tenant_id: str,
    *,
    grant_id: str | None = None,
    source_family_id: str | None = None,
) -> dict:
    database = PilotDatabase(database_url)
    return build_tito_withdrawal_worklist(
        database,
        tenant_id,
        grant_id=grant_id,
        source_family_id=source_family_id,
    )


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tenant", required=True, help="Tenant to inventory")
    parser.add_argument("--grant-id", help="Withdrawn TITO grant ID")
    parser.add_argument(
        "--source-family-id",
        help="Withdrawn source-family ID for linked TITO reconciliation",
    )
    parser.add_argument(
        "--out",
        required=True,
        type=Path,
        help="New protected worklist path outside this repository (mode 0600)",
    )
    args = parser.parse_args()
    if not args.tenant.strip():
        parser.error("--tenant must be non-empty")
    if bool(args.grant_id) == bool(args.source_family_id):
        parser.error("specify exactly one of --grant-id or --source-family-id")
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
        manifest = build_worklist(
            database_url,
            args.tenant,
            grant_id=args.grant_id,
            source_family_id=args.source_family_id,
        )
        write_private_manifest(output_path, manifest)
    except Exception as exc:
        parser.error(f"TITO withdrawal worklist failed ({type(exc).__name__})")
    canonical = json.dumps(manifest, sort_keys=True, separators=(",", ":")).encode()
    print(
        json.dumps(
            {
                "status": "worklist_created",
                "entry_count": len(manifest["entries"]),
                "grant_id_sha256": manifest["grant_id_sha256"],
                "source_family_id_sha256": manifest["source_family_id_sha256"],
                "worklist_sha256": manifest["worklist_sha256"],
                "file_sha256": sha256(canonical).hexdigest(),
                "external_outcome_verified": False,
                "output_mode": "0600",
            },
            sort_keys=True,
            separators=(",", ":"),
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
