"""Dry-run or erase one tenant's application rows from an offline PostgreSQL DB.

Configure OFFBOARD_ADMIN_DATABASE_URL with a PostgreSQL superuser maintenance
role. Apply requires the tenant credential to be revoked, all API
and worker writers stopped, a recovery backup reviewed, and the exact tenant ID
repeated as confirmation. External copies and credentials are out of scope.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os

from sqlalchemy.engine import make_url

from scripts.verify_postgres_backup import (
    _connect_pg,
    _migration_heads,
    _tenant_tables,
    _verify_schema,
)


IMMUTABLE_DELETE_GUARDS = (
    ("purpose_consent_withdrawals", "purpose_consent_withdrawals_immutable"),
    ("purpose_consent_grants", "purpose_consent_grants_immutable"),
    ("training_invalidations", "training_invalidations_immutable"),
    ("provider_deletion_evidence", "provider_deletion_evidence_immutable"),
    (
        "closed_loop_intent_outcome_events",
        "closed_loop_intent_outcome_events_retention_delete",
    ),
    (
        "closed_loop_intent_outcome_event_tombstones",
        "closed_loop_intent_outcome_event_tombstones_immutable",
    ),
    ("trajectory_integrity_receipts", "trajectory_integrity_receipts_immutable"),
    (
        "trajectory_integrity_receipt_tombstones",
        "trajectory_integrity_receipt_tombstones_immutable_delete",
    ),
    ("forgeproof_bundles", "forgeproof_bundles_retention_delete"),
    ("closed_loop_cycles", "closed_loop_cycles_retention_delete"),
    ("fast_loop_patches", "fast_loop_patches_retention_delete"),
    ("product_artifact_tombstones", "product_artifact_tombstones_immutable_delete"),
    ("forgeproof_bundle_tombstones", "forgeproof_bundle_tombstones_immutable_delete"),
    ("vaultops_adjudication_tombstones", "vaultops_adjudication_tombstones_immutable_delete"),
    ("vaultops_intent_tombstones", "vaultops_intent_tombstones_immutable"),
    (
        "vaultops_finance_outcome_tombstones",
        "vaultops_finance_outcome_tombstones_immutable_delete",
    ),
    (
        "vaultops_finance_outcome_receipts",
        "vaultops_finance_outcome_receipts_tombstone_before_delete",
    ),
    ("citedesk_evidence", "citedesk_evidence_immutable"),
    ("purpose_consent_uses", "purpose_consent_uses_expiry_guard"),
    ("purpose_consent_uses", "purpose_consent_uses_tombstone"),
    (
        "purpose_consent_use_tombstones",
        "purpose_consent_use_tombstones_immutable",
    ),
    ("source_family_registrations", "source_family_registrations_append_only"),
    ("source_family_members", "source_family_members_append_only"),
    ("source_family_withdrawals", "source_family_withdrawals_append_only"),
    ("run_journal", "run_journal_purpose_bound_delete"),
)


def run_tenant_database_offboarding(
    admin_url: str,
    database: str,
    tenant: str,
    *,
    apply: bool = False,
    confirm_tenant: str | None = None,
    writers_stopped: bool = False,
    recovery_backup_verified: bool = False,
) -> dict:
    """Count or transactionally remove one tenant's rows from modeled tables."""
    if not isinstance(tenant, str) or not tenant.strip():
        raise ValueError("tenant ID must be a non-empty string")
    if apply and confirm_tenant != tenant:
        raise ValueError("apply requires exact tenant confirmation")
    if apply and not writers_stopped:
        raise ValueError("apply requires API and worker writers to be stopped")
    if apply and not recovery_backup_verified:
        raise ValueError("apply requires a verified recovery backup")

    from psycopg import sql
    from packages.core.database import metadata

    tenant_tables = _tenant_tables()
    model_tables = set(metadata.tables)
    rows_by_table = {}
    deleted_by_table = {}
    with _connect_pg(admin_url, database) as connection:
        with connection.transaction():
            revision = _verify_schema(connection, _migration_heads())
            privileged = connection.execute(
                "SELECT rolsuper FROM pg_roles WHERE rolname = current_user"
            ).fetchone()
            if not privileged or not privileged[0]:
                raise RuntimeError("offboarding requires a PostgreSQL superuser maintenance connection")

            actual_tables = {
                row[0]
                for row in connection.execute(
                    "SELECT table_name FROM information_schema.tables "
                    "WHERE table_schema = 'public' AND table_type = 'BASE TABLE'"
                ).fetchall()
            }
            # Runtime-owned tables are declared by several product modules,
            # not all of which register with the shared SQLAlchemy metadata.
            # Require every public tenant table to be present in the explicit
            # tenant-table inventory and reject undeclared public tables that
            # are not tenant scoped. Keep model metadata as a completeness
            # check for its own declared tables.
            actual_tenant_tables = {
                row[0]
                for row in connection.execute(
                    "SELECT DISTINCT table_name FROM information_schema.columns "
                    "WHERE table_schema = 'public' AND column_name IN ('tenant', 'tenant_id')"
                ).fetchall()
            }
            inventoried_tenant_tables = {table for table, *_ in tenant_tables}
            unmanaged = actual_tables - actual_tenant_tables - {"alembic_version"}
            missing = model_tables - actual_tables
            unaccounted_tenant_tables = actual_tenant_tables - inventoried_tenant_tables
            missing_tenant_tables = inventoried_tenant_tables - actual_tables
            if unmanaged or missing or unaccounted_tenant_tables or missing_tenant_tables:
                raise RuntimeError(
                    "database table inventory differs from current application schema: "
                    f"unmanaged={sorted(unmanaged)}, missing_models={sorted(missing)}, "
                    f"unaccounted_tenant={sorted(unaccounted_tenant_tables)}, "
                    f"missing_tenant={sorted(missing_tenant_tables)}"
                )

            for table, tenant_column, _primary_key, _columns in tenant_tables:
                count = connection.execute(
                    sql.SQL("SELECT count(*) FROM {} WHERE {} = %s").format(
                        sql.Identifier("public", table), sql.Identifier(tenant_column)
                    ),
                    (tenant,),
                ).fetchone()[0]
                rows_by_table[table] = int(count)

            if apply:
                # Consent ledgers are normally immutable. The owner-approved
                # offboarding transaction temporarily disables only their
                # deletion guards and re-enables them before commit.
                immutable_delete_guards = IMMUTABLE_DELETE_GUARDS
                tenant_table_names = sorted(inventoried_tenant_tables)
                installed_delete_guards = {
                    (table, trigger): state
                    for table, trigger, state in connection.execute(
                        "SELECT c.relname, t.tgname, t.tgenabled FROM pg_trigger t "
                        "JOIN pg_class c ON c.oid = t.tgrelid "
                        "JOIN pg_namespace n ON n.oid = c.relnamespace "
                        "WHERE n.nspname = 'public' AND NOT t.tgisinternal "
                        "AND c.relname = ANY(%s) AND (t.tgtype & 2) = 2 "
                        "AND (t.tgtype & 8) = 8",
                        (tenant_table_names,),
                    ).fetchall()
                }
                unclassified_delete_guards = installed_delete_guards - set(
                    immutable_delete_guards
                )
                if unclassified_delete_guards:
                    raise RuntimeError(
                        "tenant offboarding found unclassified BEFORE DELETE triggers: "
                        f"{sorted(unclassified_delete_guards)}"
                    )
                unexpectedly_configured_guards = sorted(
                    (table, trigger, state)
                    for (table, trigger), state in installed_delete_guards.items()
                    if state != "O"
                )
                if unexpectedly_configured_guards:
                    raise RuntimeError(
                        "tenant offboarding requires all BEFORE DELETE triggers "
                        "to be enabled in origin mode: "
                        f"{unexpectedly_configured_guards}"
                    )
                for table, trigger in immutable_delete_guards:
                    connection.execute(
                        sql.SQL("ALTER TABLE {} DISABLE TRIGGER {}").format(
                            sql.Identifier("public", table),
                            sql.Identifier(trigger),
                        )
                    )
                # _tenant_tables follows SQLAlchemy's dependency order; children go first.
                for table, tenant_column, _primary_key, _columns in reversed(tenant_tables):
                    result = connection.execute(
                        sql.SQL("DELETE FROM {} WHERE {} = %s").format(
                            sql.Identifier("public", table), sql.Identifier(tenant_column)
                        ),
                        (tenant,),
                    )
                    deleted_by_table[table] = result.rowcount
                for table, trigger in reversed(immutable_delete_guards):
                    connection.execute(
                        sql.SQL("ALTER TABLE {} ENABLE TRIGGER {}").format(
                            sql.Identifier("public", table),
                            sql.Identifier(trigger),
                        )
                    )
                disabled_triggers = connection.execute(
                    "SELECT count(*) FROM pg_trigger t "
                    "JOIN pg_class c ON c.oid = t.tgrelid "
                    "JOIN pg_namespace n ON n.oid = c.relnamespace "
                    "WHERE n.nspname = 'public' AND t.tgname = ANY(%s) "
                    "AND t.tgenabled <> 'O'",
                    ([trigger for _table, trigger in immutable_delete_guards],),
                ).fetchone()[0]
                if disabled_triggers:
                    raise RuntimeError("consent immutability triggers were not restored")
                remaining = []
                for table, tenant_column, _primary_key, _columns in tenant_tables:
                    count = connection.execute(
                        sql.SQL("SELECT count(*) FROM {} WHERE {} = %s").format(
                            sql.Identifier("public", table), sql.Identifier(tenant_column)
                        ),
                        (tenant,),
                    ).fetchone()[0]
                    if count:
                        remaining.append(table)
                if remaining:
                    raise RuntimeError("tenant rows remain after offboarding transaction")

    scope_material = json.dumps(
        sorted(rows_by_table.items()), separators=(",", ":")
    ).encode()
    return {
        "format": "tenant-database-offboarding/v1",
        "mode": "apply" if apply else "dry_run",
        "status": "database_rows_purged" if apply else "dry_run_complete",
        "database": database,
        "schema_revision": revision,
        "tenant_sha256": hashlib.sha256(tenant.encode()).hexdigest(),
        "tables_scanned": len(rows_by_table),
        "rows_by_table": rows_by_table,
        "candidate_rows": sum(rows_by_table.values()),
        "deleted_by_table": deleted_by_table,
        "deleted_rows": sum(deleted_by_table.values()),
        "scope_sha256": hashlib.sha256(scope_material).hexdigest(),
        "external_cleanup_verified": False,
        "excluded_scope": [
            "tenant credentials and deployment secret-manager entries",
            "remote inference/sandbox providers and checkpoints",
            "database backups, logs, exports, object stores, and monitoring systems",
        ],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--database", required=True, help="PostgreSQL database name")
    parser.add_argument("--tenant", required=True, help="Exact tenant ID to inspect or offboard")
    parser.add_argument("--apply", action="store_true", help="Erase tenant rows in the current database")
    parser.add_argument("--confirm-tenant", help="Must exactly match --tenant when applying")
    parser.add_argument(
        "--writers-stopped",
        action="store_true",
        help="Attest that tenant credentials are revoked and all API/worker writers are stopped",
    )
    parser.add_argument(
        "--recovery-backup-verified",
        action="store_true",
        help="Attest that an owner-reviewed recovery backup exists before deletion",
    )
    args = parser.parse_args()
    admin_url = os.getenv("OFFBOARD_ADMIN_DATABASE_URL", "")
    if not admin_url:
        parser.error("OFFBOARD_ADMIN_DATABASE_URL is required")
    if args.apply and args.confirm_tenant != args.tenant:
        parser.error("--confirm-tenant must exactly match --tenant with --apply")
    if args.apply and not args.writers_stopped:
        parser.error("--writers-stopped is required with --apply")
    if args.apply and not args.recovery_backup_verified:
        parser.error("--recovery-backup-verified is required with --apply")
    try:
        if make_url(admin_url).get_backend_name() != "postgresql":
            parser.error("OFFBOARD_ADMIN_DATABASE_URL must use PostgreSQL")
        report = run_tenant_database_offboarding(
            admin_url,
            args.database,
            args.tenant,
            apply=args.apply,
            confirm_tenant=args.confirm_tenant,
            writers_stopped=args.writers_stopped,
            recovery_backup_verified=args.recovery_backup_verified,
        )
    except Exception as exc:
        parser.error(f"tenant database offboarding failed ({type(exc).__name__})")
    print(json.dumps(report, sort_keys=True, separators=(",", ":")))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
