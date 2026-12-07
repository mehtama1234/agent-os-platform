"""Dry-run or apply tenant-scoped training-job cleanup on a restored database.

Set RESTORE_ADMIN_DATABASE_URL to a PostgreSQL maintenance/admin URL. Dry-run
reports candidate counts and a digest without changing database access or rows.
Apply revokes CONNECT from PUBLIC and all non-admin/non-owner roles, terminates
current database sessions, scrubs invalid derived training jobs and release artifacts,
and purges trajectory manifests, grouped splits, and integrity receipts linked to
withdrawn source families. It leaves runtime access revoked; an operator must
separately review the report and release the service.
"""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path

from sqlalchemy.engine import make_url

from scripts.verify_postgres_backup import run_restored_training_job_purge


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--database", required=True, help="Restored PostgreSQL database name")
    parser.add_argument(
        "--tenant",
        action="append",
        required=True,
        help="Tenant to reconcile; repeat for each tenant that will be checked",
    )
    parser.add_argument(
        "--runtime-role",
        help="Restricted application role; required with --apply",
    )
    parser.add_argument(
        "--apply",
        action="store_true",
        help="Revoke runtime access, terminate sessions, and scrub withdrawn or ineligible artifacts",
    )
    parser.add_argument(
        "--purpose-use-review-out",
        type=Path,
        help="Optional mode-0600 receipt-integrity review file, created only if invalid rows are found",
    )
    args = parser.parse_args()
    tenants = args.tenant
    if len(set(tenants)) != len(tenants) or any(not tenant.strip() for tenant in tenants):
        parser.error("--tenant values must be non-empty and unique")
    if args.apply and not args.runtime_role:
        parser.error("--runtime-role is required with --apply")
    review_path = None
    if args.purpose_use_review_out is not None:
        review_path = args.purpose_use_review_out.expanduser().resolve()
        repository_root = Path(__file__).resolve().parents[1]
        try:
            review_path.relative_to(repository_root)
        except ValueError:
            pass
        else:
            parser.error("--purpose-use-review-out must be outside the repository")
        if not review_path.parent.is_dir() or review_path.exists():
            parser.error("review parent must exist and review file must not already exist")
    admin_url = os.getenv("RESTORE_ADMIN_DATABASE_URL", "")
    if not admin_url:
        parser.error("RESTORE_ADMIN_DATABASE_URL is required")
    try:
        if make_url(admin_url).get_backend_name() != "postgresql":
            parser.error("RESTORE_ADMIN_DATABASE_URL must use PostgreSQL")
        report = run_restored_training_job_purge(
            admin_url,
            args.database,
            tenants,
            apply=args.apply,
            runtime_role=args.runtime_role,
            review_out=review_path,
        )
    except Exception as exc:
        parser.error(f"training-job restore purge failed ({type(exc).__name__})")
    print(json.dumps(report, sort_keys=True, separators=(",", ":")))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
