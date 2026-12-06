"""Create a PostgreSQL custom backup and verify it in a disposable database.

Both URLs must point to the same PostgreSQL cluster. The target admin account
must be able to create and drop databases. The scratch database name is unique
and is removed even when restore verification fails.
"""

from __future__ import annotations

import argparse
import asyncio
from contextlib import contextmanager
from datetime import datetime, timezone
import hashlib
import json
import os
import shutil
import subprocess
import time
import uuid
from pathlib import Path

from sqlalchemy.engine import make_url


def pg_env(url: str) -> dict[str, str]:
    parsed = make_url(url)
    if parsed.get_backend_name() != "postgresql":
        raise ValueError("backup and restore verification require PostgreSQL URLs")
    # libpq honors many PG* variables; do not let a caller's ambient settings
    # silently redirect a backup/restore command or supply another credential.
    env = {key: value for key, value in os.environ.items() if not key.startswith("PG")}
    if parsed.password is not None:
        env["PGPASSWORD"] = parsed.password
    env["PGSSLMODE"] = str(parsed.query.get("sslmode", "prefer"))
    for url_key, env_key in (
        ("sslrootcert", "PGSSLROOTCERT"),
        ("sslcert", "PGSSLCERT"),
        ("sslkey", "PGSSLKEY"),
        ("sslcrl", "PGSSLCRL"),
    ):
        if parsed.query.get(url_key):
            env[env_key] = str(parsed.query[url_key])
    return env


def pg_connection_args(url: str) -> list[str]:
    parsed = make_url(url)
    args = ["-h", parsed.host or "localhost", "-p", str(parsed.port or 5432)]
    if parsed.username:
        args += ["-U", parsed.username]
    return args


def pg_args(url: str, database: str | None = None) -> list[str]:
    parsed = make_url(url)
    return [*pg_connection_args(url), "-d", database or parsed.database or "postgres"]


def _connection_url(url: str, database: str | None = None) -> str:
    parsed = make_url(url)
    return parsed.set(
        drivername="postgresql", database=database or parsed.database
    ).render_as_string(hide_password=False)


@contextmanager
def _without_ambient_pg_settings():
    saved = {key: value for key, value in os.environ.items() if key.startswith("PG")}
    for key in saved:
        os.environ.pop(key, None)
    try:
        yield
    finally:
        os.environ.update(saved)


def _connect_pg(url: str, database: str | None = None):
    import psycopg

    with _without_ambient_pg_settings():
        return psycopg.connect(_connection_url(url, database))


def _async_url(url: str, database: str) -> str:
    return make_url(url).set(
        drivername="postgresql+asyncpg", database=database
    ).render_as_string(hide_password=False)


def _tenant_tables():
    # Importing the API registers API-owned SQLAlchemy tables on shared metadata.
    import apps.api.main  # noqa: F401
    from packages.core.database import metadata
    # These stores deliberately keep their own metadata registries. Include
    # them explicitly so operational inventories see the same tenant tables
    # that their migrations create. Append each registry's dependency order;
    # callers that delete in reverse order then remove dependent rows first.
    from packages.plane3_flywheel.trajectory_store import metadata as trajectory_metadata
    from packages.plane3_flywheel.split_store import metadata as split_metadata

    tables = []
    all_tables = [*metadata.sorted_tables]
    all_tables.extend(trajectory_metadata.sorted_tables)
    all_tables.extend(split_metadata.sorted_tables)
    seen = set()
    for table in all_tables:
        if table.name in seen:
            raise RuntimeError(f"duplicate tenant table registration: {table.name}")
        seen.add(table.name)
        tenant_column = next(
            (column.name for column in table.columns if column.name in {"tenant", "tenant_id"}),
            None,
        )
        if tenant_column is None:
            continue
        primary_key = [column.name for column in table.primary_key.columns]
        if not primary_key:
            raise RuntimeError(f"tenant table {table.name} has no stable primary key")
        tables.append((table.name, tenant_column, primary_key, [c.name for c in table.columns]))
    if not tables:
        raise RuntimeError("application metadata has no tenant-owned tables")
    return tables


def _migration_heads() -> set[str]:
    from alembic.config import Config
    from alembic.script import ScriptDirectory

    config = Config(str(Path(__file__).resolve().parents[1] / "alembic.ini"))
    return set(ScriptDirectory.from_config(config).get_heads())


def _verify_runtime_role(admin_connection, runtime_url: str, tables) -> dict:
    from sqlalchemy.engine import make_url

    runtime_role = make_url(runtime_url).username
    if not runtime_role:
        raise RuntimeError("application URL must name the restricted runtime role")
    role = admin_connection.execute(
        "SELECT rolsuper, rolcreatedb, rolcreaterole, rolinherit, rolbypassrls "
        "FROM pg_roles WHERE rolname = %s",
        (runtime_role,),
    ).fetchone()
    if role is None or any(role):
        raise RuntimeError("application role is missing or has elevated role attributes")
    if admin_connection.execute(
        "SELECT has_schema_privilege(%s, 'public', 'CREATE') OR "
        "has_table_privilege(%s, 'alembic_version', 'INSERT') OR "
        "has_table_privilege(%s, 'alembic_version', 'UPDATE') OR "
        "has_table_privilege(%s, 'alembic_version', 'DELETE')",
        (runtime_role, runtime_role, runtime_role, runtime_role),
    ).fetchone()[0]:
        raise RuntimeError(
            "application role can create public objects or modify Alembic state"
        )
    memberships = admin_connection.execute(
        "SELECT 1 FROM pg_auth_members m JOIN pg_roles r ON r.oid = m.member "
        "WHERE r.rolname = %s LIMIT 1",
        (runtime_role,),
    ).fetchone()
    if memberships:
        raise RuntimeError("application role has role memberships")
    owns_database = admin_connection.execute(
        "SELECT EXISTS (SELECT 1 FROM pg_database WHERE datname = current_database() "
        "AND datdba = (SELECT oid FROM pg_roles WHERE rolname = %s))",
        (runtime_role,),
    ).fetchone()[0]
    if owns_database:
        raise RuntimeError("application role owns the database")
    for table_name, tenant_column, _, _ in tables:
        policy = admin_connection.execute(
            "SELECT c.relrowsecurity, c.relforcerowsecurity, owner.rolname "
            "FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace "
            "JOIN pg_roles owner ON owner.oid = c.relowner "
            "WHERE n.nspname = 'public' AND c.relname = %s",
            (table_name,),
        ).fetchone()
        if policy is None or not policy[0] or not policy[1]:
            raise RuntimeError(f"tenant table {table_name} does not have forced RLS")
        if policy[2] == runtime_role:
            raise RuntimeError(f"application role owns tenant table {table_name}")
        policies = admin_connection.execute(
            "SELECT qual, with_check FROM pg_policies "
            "WHERE schemaname = 'public' AND tablename = %s",
            (table_name,),
        ).fetchall()
        def binds_tenant(expression):
            if not isinstance(expression, str):
                return False
            normalised = expression.lower().replace('"', "")
            return (
                tenant_column.lower() in normalised
                and "current_setting('app.tenant_id'" in normalised
            )

        if not any(binds_tenant(qual) and binds_tenant(check) for qual, check in policies):
            raise RuntimeError(f"tenant table {table_name} lacks a scoped RLS policy")
    return {"role": runtime_role, "tenant_table_count": len(tables)}


def _verify_schema(admin_connection, expected_heads: set[str]) -> str:
    rows = admin_connection.execute("SELECT version_num FROM alembic_version").fetchall()
    revisions = {row[0] for row in rows}
    if revisions != expected_heads:
        raise RuntimeError("database Alembic revision does not match repository head")
    return ",".join(sorted(revisions))


def _normalise(value):
    if isinstance(value, memoryview):
        return {"bytes_hex": value.tobytes().hex()}
    if isinstance(value, bytes):
        return {"bytes_hex": value.hex()}
    if isinstance(value, dict):
        return {str(k): _normalise(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_normalise(v) for v in value]
    if hasattr(value, "isoformat"):
        return value.isoformat()
    return value


def build_recovery_manifest(
    *,
    archive_name: str,
    archive_sha256: str,
    archive_bytes: int,
    source_database: str,
    application_role: str,
    schema_revision: str,
    tenants: list[str],
    tables,
    fingerprints: dict,
    quarantine_report: dict,
    invariant_report: dict,
    created_at: str | None = None,
) -> dict:
    """Create a minimized protected record of a verified backup/restore rehearsal."""
    created_at = created_at or datetime.now(timezone.utc).isoformat()
    tenant_fingerprints = []
    for tenant in tenants:
        table_report = fingerprints[tenant]
        canonical = json.dumps(
            table_report, sort_keys=True, separators=(",", ":"), ensure_ascii=False
        ).encode("utf-8")
        tenant_fingerprints.append({
            "tenant_id": tenant,
            "table_count": len(table_report),
            "row_count": sum(value["rows"] for value in table_report.values()),
            "fingerprint_sha256": hashlib.sha256(canonical).hexdigest(),
        })
    return {
        "format": "agent-os-postgres-recovery-manifest/v2",
        "created_at": created_at,
        "source_database": source_database,
        "application_role": application_role,
        "schema_revision": schema_revision,
        "archive": {
            "file_name": archive_name,
            "bytes": archive_bytes,
            "sha256": archive_sha256,
        },
        "verification": {
            "archive_restored": True,
            "restricted_runtime_role_checked": True,
            "sanitized_tenant_fingerprints_matched": True,
            "forced_rls_table_count": len(tables),
            "scratch_database_removed": True,
            "fingerprint_exclusions": [
                "training job rows transformed by restore quarantine",
                "dependent release evaluation/state rows transformed by restore quarantine",
                "training invalidation rows added by restore quarantine",
                "trajectory manifests and grouped splits scrubbed for family withdrawal",
                "integrity receipts deleted for withdrawn families with hash tombstones retained",
                "CiteDesk source evidence ciphertext scrubbed for expired retention, inactive exact grants, and unregistered or withdrawn families",
                "ForgeProof bundles deleted to family-withdrawal tombstones",
                "VaultOps adjudication receipts tombstoned and withdrawn-family studies purged",
                "VaultOps study and receipt rows excluded from source/restore comparison",
                "CiteDesk and ForgeProof family-withdrawal rows excluded from source/restore comparison",
                "Closed-Loop cycles deleted to product-artifact tombstones for source-family withdrawal",
                "expired CiteDesk query-use rows and generated digest tombstones",
                "purpose-bound generic run payloads purged for family/grant withdrawal or expiry",
                "restored purpose-bound run lineage revalidated before restricted runtime access",
                "expired Closed-Loop and Fast-Loop artifacts deleted to product-artifact tombstones",
                "TITO turns, completion bindings, and provider responses quarantined for inactive grants or withdrawn families",
            ],
            "intent_count": invariant_report["intent_count"],
            "recovery_attempt_count": invariant_report["recovery_attempt_count"],
            "tenant_fingerprints": tenant_fingerprints,
        },
        "restore_quarantine": {
            "jobs_checked": quarantine_report["jobs_checked"],
            "jobs_purged": quarantine_report["jobs_purged"],
            "family_withdrawal_jobs_purged": quarantine_report.get(
                "family_withdrawal_jobs_purged", 0
            ),
            "family_withdrawal_job_candidates": quarantine_report.get(
                "family_withdrawal_job_candidates", 0
            ),
            "release_evaluations_purged": quarantine_report[
                "release_evaluations_purged"
            ],
            "release_stack_refs_removed": quarantine_report[
                "release_stack_refs_removed"
            ],
            "source_family_splits_checked": quarantine_report[
                "split_count_checked"
            ],
            "withdrawn_families_checked": quarantine_report[
                "withdrawn_family_count"
            ],
            "withdrawn_family_splits_invalidated": quarantine_report[
                "withdrawn_family_split_count"
            ],
            "withdrawn_family_split_ids_sha256": quarantine_report[
                "withdrawn_family_split_ids_sha256"
            ],
            "trajectory_manifests_purged": quarantine_report.get(
                "trajectory_manifests_purged", 0
            ),
            "grouped_splits_purged": quarantine_report.get("grouped_splits_purged", 0),
            "integrity_receipts_purged": quarantine_report.get(
                "integrity_receipts_purged", 0
            ),
            "citedesk_evidence_purged": quarantine_report.get(
                "citedesk_evidence_purged", 0
            ),
            "citedesk_evidence_candidates": quarantine_report.get(
                "citedesk_evidence_candidates", 0
            ),
            "citedesk_evidence_candidate_ids_sha256": quarantine_report.get(
                "citedesk_evidence_candidate_ids_sha256"
            ),
            "citedesk_evidence_candidate_reasons": quarantine_report.get(
                "citedesk_evidence_candidate_reasons", {}
            ),
            "citedesk_evidence_legacy_unbound_candidates": quarantine_report.get(
                "citedesk_evidence_legacy_unbound_candidates", 0
            ),
            "citedesk_evidence_legacy_unbound_candidate_ids_sha256": quarantine_report.get(
                "citedesk_evidence_legacy_unbound_candidate_ids_sha256"
            ),
            "forgeproof_bundles_purged": quarantine_report.get("forgeproof_bundles_purged", 0),
            "forgeproof_bundle_candidates": quarantine_report.get("forgeproof_bundle_candidates", 0),
            "forgeproof_bundle_candidate_ids_sha256": quarantine_report.get(
                "forgeproof_bundle_candidate_ids_sha256"
            ),
            "vaultops_studies_purged": quarantine_report.get("vaultops_studies_purged", 0),
            "vaultops_study_candidates": quarantine_report.get("vaultops_study_candidates", 0),
            "vaultops_study_retention_expired_candidates": quarantine_report.get(
                "vaultops_study_retention_expired_candidates", 0
            ),
            "vaultops_study_consent_invalid_candidates": quarantine_report.get(
                "vaultops_study_consent_invalid_candidates", 0
            ),
            "vaultops_study_candidate_ids_sha256": quarantine_report.get(
                "vaultops_study_candidate_ids_sha256"
            ),
            "vaultops_receipts_purged": quarantine_report.get("vaultops_receipts_purged", 0),
            "vaultops_receipt_candidates": quarantine_report.get("vaultops_receipt_candidates", 0),
            "vaultops_receipt_candidate_ids_sha256": quarantine_report.get(
                "vaultops_receipt_candidate_ids_sha256"
            ),
            "vaultops_finance_outcome_receipts_purged": quarantine_report.get(
                "vaultops_finance_outcome_receipts_purged", 0
            ),
            "vaultops_finance_outcome_candidates": quarantine_report.get(
                "vaultops_finance_outcome_candidates", 0
            ),
            "vaultops_finance_outcome_candidate_ids_sha256": quarantine_report.get(
                "vaultops_finance_outcome_candidate_ids_sha256"
            ),
            "closed_loop_cycles_purged": quarantine_report.get(
                "closed_loop_cycles_purged", 0
            ),
            "closed_loop_retention_purged": quarantine_report.get(
                "closed_loop_retention_purged", 0
            ),
            "closed_loop_retention_candidates": quarantine_report.get(
                "closed_loop_retention_candidates", 0
            ),
            "fast_loop_patches_purged": quarantine_report.get(
                "fast_loop_patches_purged", 0
            ),
            "fast_loop_patch_retention_candidates": quarantine_report.get(
                "fast_loop_patch_retention_candidates", 0
            ),
            "product_artifact_retention_missing_policy": quarantine_report.get(
                "product_artifact_retention_missing_policy", 0
            ),
            "product_artifact_retention_invalid_deadlines": quarantine_report.get(
                "product_artifact_retention_invalid_deadlines", 0
            ),
            "product_artifact_retention_purged_ids_sha256": quarantine_report.get(
                "product_artifact_retention_purged_ids_sha256"
            ),
            "closed_loop_outcome_events_purged": quarantine_report.get(
                "closed_loop_outcome_events_purged", 0
            ),
            "closed_loop_outcome_event_candidate_groups": quarantine_report.get(
                "closed_loop_outcome_event_candidate_groups", 0
            ),
            "closed_loop_outcome_event_review_groups": quarantine_report.get(
                "closed_loop_outcome_event_review_groups", 0
            ),
            "closed_loop_cycle_candidates": quarantine_report.get(
                "closed_loop_cycle_candidates", 0
            ),
            "closed_loop_cycle_candidate_ids_sha256": quarantine_report.get(
                "closed_loop_cycle_candidate_ids_sha256"
            ),
            "closed_loop_execution_intents_quarantined": quarantine_report.get(
                "closed_loop_execution_intents_quarantined", 0
            ),
            "closed_loop_execution_intent_review_candidates": quarantine_report.get(
                "closed_loop_execution_intent_review_candidates", 0
            ),
            "closed_loop_execution_intent_revoked_candidates": quarantine_report.get(
                "closed_loop_execution_intent_revoked_candidates", 0
            ),
            "closed_loop_unbound_candidate_count": quarantine_report.get(
                "closed_loop_unbound_candidate_count", 0
            ),
            "closed_loop_unbound_candidate_ids_sha256": quarantine_report.get(
                "closed_loop_unbound_candidate_ids_sha256"
            ),
            "purpose_use_receipts_purged": quarantine_report.get(
                "purpose_use_receipts_purged", 0
            ),
            "purpose_use_receipt_candidates": quarantine_report.get(
                "expired_candidates", 0
            ),
            "purpose_use_receipt_candidate_ids_sha256": quarantine_report.get(
                "candidate_use_ids_sha256"
            ),
            "purpose_use_receipt_purged_ids_sha256": quarantine_report.get(
                "purged_use_ids_sha256"
            ),
            "purpose_bound_runs_purged": quarantine_report.get(
                "purpose_bound_runs_purged", 0
            ),
            "purpose_bound_run_candidate_count": quarantine_report.get(
                "purpose_bound_run_candidate_count", 0
            ),
            "purpose_bound_run_candidate_ids_sha256": quarantine_report.get(
                "purpose_bound_run_candidate_ids_sha256"
            ),
            "purpose_bound_run_purged_ids_sha256": quarantine_report.get(
                "purpose_bound_run_purged_ids_sha256"
            ),
            "tito_payload_quarantine": {
                key: quarantine_report.get("tito_payload_quarantine", {}).get(key)
                for key in (
                    "status",
                    "turns_checked",
                    "candidate_count",
                    "withdrawn_family_candidate_count",
                    "purged_count",
                    "provider_calls_quarantined",
                    "lineage_review_candidate_count",
                    "candidate_ids_sha256",
                    "purged_ids_sha256",
                )
            },
            "lineage_review_candidate_count": quarantine_report.get(
                "lineage_review_candidate_count", 0
            ),
            "lineage_review_candidate_ids_sha256": quarantine_report.get(
                "lineage_review_candidate_ids_sha256"
            ),
        },
        "external_checkpoint_deletion": "not_verified",
        "external_copies_verified": False,
        "account_owner_review_required": True,
    }


def _tenant_fingerprint(
    runtime_url: str,
    tenant_ids: list[str],
    tables,
    snapshot_id: str | None = None,
    *,
    quarantined_job_ids: dict[str, set[str]] | None = None,
    quarantined_release_ids: dict[str, set[str]] | None = None,
    quarantined_invalidation_keys: dict[str, set[tuple[str, str]]] | None = None,
    quarantined_trajectory_ids: dict[str, set[str]] | None = None,
    quarantined_split_ids: dict[str, set[str]] | None = None,
    quarantined_integrity_receipt_ids: dict[str, set[str]] | None = None,
    quarantined_citedesk_ids: dict[str, set[str]] | None = None,
    quarantined_forgeproof_ids: dict[str, set[str]] | None = None,
    quarantined_vaultops_study_keys: dict[str, set[str]] | None = None,
    quarantined_vaultops_receipt_keys: dict[str, set[tuple[str, str]]] | None = None,
    quarantined_vaultops_outcome_keys: dict[str, set[tuple[str, str]]] | None = None,
    quarantined_closed_loop_intent_ids: dict[str, set[str]] | None = None,
    quarantined_purpose_use_ids: dict[str, set[str]] | None = None,
    quarantined_purpose_run_ids: dict[str, set[str]] | None = None,
    quarantined_product_artifact_ids: dict[str, dict[str, set[str]]] | None = None,
) -> dict:
    from psycopg.errors import InsufficientPrivilege
    from psycopg import sql

    fingerprints = {}
    with _connect_pg(runtime_url) as connection:
        current_user, current_database, ready = connection.execute(
            "SELECT current_user, current_database(), 1"
        ).fetchone()
        if current_user != make_url(runtime_url).username or not current_database or ready != 1:
            raise RuntimeError("restricted application readiness check failed")
        connection.commit()
        for tenant_id in tenant_ids:
            per_table = {}
            with connection.transaction():
                if snapshot_id:
                    connection.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ")
                    connection.execute(
                        sql.SQL("SET TRANSACTION SNAPSHOT {}").format(sql.Literal(snapshot_id))
                    )
                connection.execute(
                    "SELECT set_config('app.tenant_id', %s, true)", (tenant_id,)
                )
                for table_name, tenant_column, primary_key, columns in tables:
                    query = sql.SQL("SELECT {} FROM {} WHERE {} = %s ORDER BY {}").format(
                        sql.SQL(", ").join(map(sql.Identifier, columns)),
                        sql.Identifier("public", table_name),
                        sql.Identifier(tenant_column),
                        sql.SQL(", ").join(map(sql.Identifier, primary_key)),
                    )
                    digest = hashlib.sha256()
                    count = 0
                    cursor = connection.cursor(name=f"restore_{uuid.uuid4().hex[:12]}")
                    cursor.execute(query, (tenant_id,))
                    for row in cursor:
                        if (
                            table_name == "run_journal"
                            and len(row) > 1
                            and row[1] in (
                                (quarantined_job_ids or {}).get(tenant_id, set())
                                | (quarantined_release_ids or {}).get(tenant_id, set())
                            )
                        ):
                            continue
                        if (
                            table_name == "product_artifact_tombstones"
                            and len(row) > 2
                            and row[1] == "purpose_bound_runs"
                            and row[2]
                            in (quarantined_purpose_run_ids or {}).get(tenant_id, set())
                        ):
                            continue
                        quarantined_artifact_ids = (quarantined_product_artifact_ids or {}).get(
                            tenant_id, {}
                        )
                        if table_name in {"closed_loop_cycles", "fast_loop_patches"}:
                            artifact_id_column = (
                                "cycle_id" if table_name == "closed_loop_cycles" else "patch_id"
                            )
                            if row[columns.index(artifact_id_column)] in quarantined_artifact_ids.get(
                                table_name, set()
                            ):
                                continue
                        if (
                            table_name == "product_artifact_tombstones"
                            and len(row) > 2
                            and row[1] in {"closed_loop_cycles", "fast_loop_patches"}
                            and row[2] in quarantined_artifact_ids.get(row[1], set())
                        ):
                            continue
                        if (
                            table_name == "training_invalidations"
                            and len(row) > 2
                            and (row[1], row[2])
                            in (quarantined_invalidation_keys or {}).get(tenant_id, set())
                        ):
                            continue
                        if table_name == "trajectory_manifests" and len(row) > 1 and row[1] in (
                            quarantined_trajectory_ids or {}
                        ).get(tenant_id, set()):
                            continue
                        if table_name == "trajectory_splits" and len(row) > 1 and row[1] in (
                            quarantined_split_ids or {}
                        ).get(tenant_id, set()):
                            continue
                        if (
                            table_name
                            in {"trajectory_integrity_receipts", "trajectory_integrity_receipt_tombstones"}
                            and len(row) > (2 if table_name == "trajectory_integrity_receipts" else 1)
                            and row[2 if table_name == "trajectory_integrity_receipts" else 1]
                            in (quarantined_integrity_receipt_ids or {}).get(tenant_id, set())
                        ):
                            continue
                        if (
                            table_name == "citedesk_evidence"
                            and len(row) > 1
                            and row[1]
                            in (quarantined_citedesk_ids or {}).get(tenant_id, set())
                        ):
                            continue
                        if (
                            table_name
                            in {"forgeproof_bundles", "forgeproof_bundle_tombstones"}
                            and len(row) > 1
                            and row[1]
                            in (quarantined_forgeproof_ids or {}).get(tenant_id, set())
                        ):
                            continue
                        if (
                            table_name == "run_journal"
                            and len(row) > 1
                            and row[1]
                            in (quarantined_vaultops_study_keys or {}).get(tenant_id, set())
                        ):
                            continue
                        if (
                            table_name == "run_journal"
                            and len(row) > 1
                            and row[1]
                            in (quarantined_purpose_run_ids or {}).get(tenant_id, set())
                        ):
                            continue
                        if (
                            table_name in {
                                "vaultops_adjudication_receipts",
                                "vaultops_adjudication_tombstones",
                            }
                            and len(row) > 2
                            and (row[1], row[2])
                            in (quarantined_vaultops_receipt_keys or {}).get(tenant_id, set())
                        ):
                            continue
                        if (
                            table_name in {
                                "vaultops_finance_outcome_receipts",
                                "vaultops_finance_outcome_tombstones",
                            }
                            and len(row) > 2
                            and (row[1], row[2])
                            in (quarantined_vaultops_outcome_keys or {}).get(tenant_id, set())
                        ):
                            continue
                        if (
                            table_name == "closed_loop_execution_intents"
                            and len(row) > 1
                            and row[1]
                            in (quarantined_closed_loop_intent_ids or {}).get(tenant_id, set())
                        ):
                            continue
                        if (
                            table_name
                            in {"purpose_consent_uses", "purpose_consent_use_tombstones"}
                            and len(row) > 1
                            and row[1]
                            in (quarantined_purpose_use_ids or {}).get(tenant_id, set())
                        ):
                            continue
                        payload = json.dumps(
                            _normalise(dict(zip(columns, row))),
                            sort_keys=True,
                            separators=(",", ":"),
                            ensure_ascii=False,
                            default=str,
                        ).encode("utf-8")
                        digest.update(len(payload).to_bytes(8, "big"))
                        digest.update(payload)
                        count += 1
                    cursor.close()
                    per_table[table_name] = {"rows": count, "sha256": digest.hexdigest()}
            if not any(item["rows"] for item in per_table.values()):
                raise RuntimeError("each recovery tenant must have representative persisted data")
            fingerprints[tenant_id] = per_table
        with connection.transaction():
            visible_without_context = connection.execute(
                "SELECT count(*) FROM public.run_journal"
            ).fetchone()[0]
            if visible_without_context:
                raise RuntimeError("tenant context leaked across application transactions")
        if len(tenant_ids) >= 2:
            for tenant_id in tenant_ids:
                other_tenants = [other for other in tenant_ids if other != tenant_id]
                with connection.transaction():
                    connection.execute(
                        "SELECT set_config('app.tenant_id', %s, true)", (tenant_id,)
                    )
                    for table_name, tenant_column, _, _ in tables:
                        for other in other_tenants:
                            query = sql.SQL("SELECT count(*) FROM {} WHERE {} = %s").format(
                                sql.Identifier("public", table_name),
                                sql.Identifier(tenant_column),
                            )
                            visible = connection.execute(query, (other,)).fetchone()[0]
                            if visible:
                                raise RuntimeError(
                                    f"restricted role crossed tenant boundary in {table_name}"
                                )
        if len(tenant_ids) >= 2:
            first, second = tenant_ids[:2]
            with connection.transaction():
                connection.execute(
                    "SELECT set_config('app.tenant_id', %s, true)", (first,)
                )
                try:
                    with connection.transaction():
                        connection.execute(
                            "INSERT INTO public.run_journal (tenant, id, revision, document) "
                            "VALUES (%s, %s, 0, %s::json)",
                            (first, "restore-probe-own-" + uuid.uuid4().hex, '{"synthetic":true}'),
                        )
                        raise _RollbackProbe()
                except _RollbackProbe:
                    pass
                try:
                    with connection.transaction():
                        connection.execute(
                            "INSERT INTO public.run_journal (tenant, id, revision, document) "
                            "VALUES (%s, %s, 0, %s::json)",
                            (second, "restore-probe-" + uuid.uuid4().hex, '{"synthetic":true}'),
                        )
                except InsufficientPrivilege:
                    pass
                else:
                    raise RuntimeError("restricted role wrote another tenant's row after restore")
    return fingerprints


def _verify_recovery_invariants(runtime_url: str, tenant_ids: list[str]) -> dict:
    report = {"intent_count": 0, "recovery_attempt_count": 0}
    with _connect_pg(runtime_url) as connection:
        for tenant_id in tenant_ids:
            with connection.transaction():
                connection.execute(
                    "SELECT set_config('app.tenant_id', %s, true)", (tenant_id,)
                )
                rows = connection.execute(
                    "SELECT intent_id, idempotency_key, claim_key, payload_json "
                    "FROM public.vaultops_intents WHERE tenant_id = %s",
                    (tenant_id,),
                ).fetchall()
                intent_ids = set()
                idempotency_keys = set()
                claim_keys = set()
                for intent_id, idempotency_key, claim_key, payload_json in rows:
                    payload = json.loads(payload_json)
                    expected_claim = [
                        tenant_id,
                        payload.get("merchant_id"),
                        payload.get("charge_id"),
                        payload.get("claim_id"),
                    ]
                    if (
                        payload.get("tenant_id") != tenant_id
                        or payload.get("intent_id") != intent_id
                        or payload.get("idempotency_key") != idempotency_key
                        or json.loads(claim_key) != expected_claim
                    ):
                        raise RuntimeError("restored VaultOps idempotency lineage is inconsistent")
                    if idempotency_key in idempotency_keys or claim_key in claim_keys:
                        raise RuntimeError("restored VaultOps intent uniqueness is inconsistent")
                    intent_ids.add(intent_id)
                    idempotency_keys.add(idempotency_key)
                    claim_keys.add(claim_key)
                attempts = connection.execute(
                    "SELECT intent_id FROM public.vaultops_recovery_attempts "
                    "WHERE tenant_id = %s",
                    (tenant_id,),
                ).fetchall()
                if any(row[0] not in intent_ids for row in attempts):
                    raise RuntimeError("restored recovery attempt has no matching intent")
                report["intent_count"] += len(rows)
                report["recovery_attempt_count"] += len(attempts)
    return report


def _quarantine_scratch_access(
    admin_url: str, database: str, role: str, *, release: bool
) -> int:
    """Keep a restored scratch database closed until lifecycle checks pass."""
    from psycopg import sql

    if release:
        role_ident = sql.Identifier(role)
        with _connect_pg(admin_url, database) as connection:
            connection.execute(
                sql.SQL("GRANT USAGE ON SCHEMA public TO {}").format(role_ident)
            )
            connection.execute(
                sql.SQL(
                    "GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES "
                    "IN SCHEMA public TO {}"
                ).format(role_ident)
            )
            connection.execute(
                sql.SQL(
                    "GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO {}"
                ).format(role_ident)
            )
            connection.execute(
                sql.SQL(
                    "REVOKE INSERT, UPDATE, DELETE, TRUNCATE, REFERENCES, TRIGGER "
                    "ON TABLE public.alembic_version FROM {}"
                ).format(role_ident)
            )
            connection.commit()
        # Restore access only after the restored schema's runtime grants are ready.
        with _connect_pg(admin_url, "postgres") as connection:
            connection.execute(
                sql.SQL("GRANT CONNECT ON DATABASE {} TO {}").format(
                    sql.Identifier(database), role_ident
                )
            )
            connection.commit()
        return 0
    else:
        with _connect_pg(admin_url, "postgres") as connection:
            owner_row = connection.execute(
                "SELECT pg_get_userbyid(datdba) FROM pg_database WHERE datname = %s",
                (database,),
            ).fetchone()
            if owner_row is None:
                raise RuntimeError("restore target database is unavailable")
            keep_roles = {connection.execute("SELECT current_user").fetchone()[0], owner_row[0]}
            role_rows = connection.execute(
                "SELECT rolname FROM pg_roles"
            ).fetchall()
            for (database_role,) in role_rows:
                if database_role in keep_roles:
                    continue
                connection.execute(
                    sql.SQL("REVOKE CONNECT ON DATABASE {} FROM {}").format(
                        sql.Identifier(database), sql.Identifier(database_role)
                    )
                )
            connection.execute(
                sql.SQL("REVOKE CONNECT ON DATABASE {} FROM PUBLIC").format(
                    sql.Identifier(database)
                )
            )
            sessions = connection.execute(
                "SELECT pid FROM pg_stat_activity WHERE datname = %s "
                "AND pid <> pg_backend_pid()",
                (database,),
            ).fetchall()
            for (pid,) in sessions:
                connection.execute("SELECT pg_terminate_backend(%s)", (pid,))
            connection.commit()
        return len(sessions)


def _restored_job_ineligibility(
    tenant,
    key,
    job,
    grants,
    revoked,
    invalidated,
    release_state,
    now,
    family_withdrawn_sources=None,
):
    if not isinstance(job, dict) or job.get("payload_purged"):
        return None, []
    raw_sources = job.get("source_manifest")
    sources = [item for item in raw_sources if isinstance(item, dict)] if isinstance(raw_sources, list) else []
    source_ids = {
        item.get("run_id") for item in sources if isinstance(item.get("run_id"), str)
    }
    if isinstance(job.get("source_run_ids"), list):
        source_ids.update(item for item in job["source_run_ids"] if isinstance(item, str))
    if source_ids.intersection((family_withdrawn_sources or {}).get(tenant, set())):
        return "source_family_withdrawn", sources
    if source_ids.intersection(revoked.get(tenant, set())):
        return "trajectory_revoked", sources
    job_id = job.get("job_id", key.removeprefix("job-"))
    if any((tenant, job_id, source_id) in invalidated for source_id in source_ids):
        return "source_invalidated", sources
    checkpoint_id = (job.get("checkpoint") or {}).get("checkpoint_id")
    if checkpoint_id in release_state.get("revoked_checkpoints", []):
        return "checkpoint_revoked", sources
    if source_ids.intersection(release_state.get("revoked_sources", [])):
        return "trajectory_revoked", sources
    if job.get("checkpoint") and not sources:
        return "checkpoint_lineage_mismatch", sources
    for source in sources:
        grant = grants.get((tenant, source.get("training_grant_id")))
        if not grant:
            return "grant_invalid", sources
        try:
            expired = datetime.fromisoformat(grant["expires_at"]) <= now
        except (TypeError, ValueError):
            expired = True
        if grant["withdrawn"]:
            return "grant_withdrawn", sources
        if expired:
            return "grant_expired", sources
        if not (
            grant["purpose"] == "training"
            and grant["source_ref"] == source.get("run_id")
            and grant["source_sha256"] == source.get("source_sha256")
        ):
            return "grant_invalid", sources
    return None, sources


def _scrub_restored_release_artifacts(
    connection, tenant, job_id, reason, purged_at, *, apply=True
):
    """Tombstone release evaluations and active refs that depend on a purged job."""
    rows = connection.execute(
        "SELECT id, revision, document FROM run_journal "
        "WHERE tenant = %s AND id LIKE 'release-' || chr(37)",
        (tenant,),
    ).fetchall()
    evaluations = {}
    private_ids = {job_id}
    digest_value = lambda value: hashlib.sha256(
        json.dumps(value, sort_keys=True, separators=(",", ":")).encode("utf-8")
    ).hexdigest()
    purged_count = 0
    changed_ids = set()
    for key, revision, document in rows:
        if not isinstance(document, dict):
            continue
        refs = [document.get(name) for name in ("reference", "incumbent")]
        matches = [ref for ref in refs if isinstance(ref, dict) and ref.get("job_id") == job_id]
        if not matches:
            continue
        evaluation_id = document.get("evaluation_id")
        if isinstance(evaluation_id, str):
            evaluations[evaluation_id] = digest_value(matches)
            private_ids.add(evaluation_id)
        if not apply:
            purged_count += 1
            continue
        for ref in matches:
            sources = ref.get("sources") if isinstance(ref.get("sources"), list) else []
            private_ids.update(
                value for value in [ref.get("checkpoint_id"), *sources]
                if isinstance(value, str)
            )
        tombstone = {
            "evaluation_id": evaluation_id,
            "tenant_id": tenant,
            "status": "revoked",
            "payload_purged": True,
            "payload_purged_at": purged_at,
            "purge_reason_code": reason,
            "release_payload_sha256": digest_value(document),
            "job_id_sha256": digest_value(job_id),
            "external_checkpoint_deletion": "not_verified",
        }
        updated = connection.execute(
            "UPDATE run_journal SET revision = revision + 1, document = %s::json "
            "WHERE tenant = %s AND id = %s AND revision = %s",
            (json.dumps(tombstone, sort_keys=True), tenant, key, revision),
        )
        if updated.rowcount != 1:
            raise RuntimeError("restore release scrub lost an evaluation revision race")
        purged_count += 1
        changed_ids.add(key)

    state_row = connection.execute(
        "SELECT revision, document FROM run_journal "
        "WHERE tenant = %s AND id = 'vaultops-routing-state'",
        (tenant,),
    ).fetchone()
    refs_removed = 0
    if state_row and isinstance(state_row[1], dict):
        revision, state = state_row
        stack = state.get("stack", [])
        matching = [ref for ref in stack if isinstance(ref, dict) and ref.get("job_id") == job_id]
        for ref in matching:
            evaluation_id = ref.get("evaluation_id")
            if isinstance(evaluation_id, str):
                evaluations.setdefault(evaluation_id, digest_value(ref))
                private_ids.add(evaluation_id)
            sources = ref.get("sources") if isinstance(ref.get("sources"), list) else []
            private_ids.update(
                value for value in [ref.get("checkpoint_id"), *sources]
                if isinstance(value, str)
            )
        if not apply:
            return purged_count, len(matching), changed_ids
        state_changed = bool(matching)
        state["stack"] = [ref for ref in stack if ref not in matching]
        state.setdefault("invalidations", [])
        existing = {
            item.get("evaluation_id") for item in state["invalidations"]
            if isinstance(item, dict)
        }
        for evaluation_id in sorted(evaluations):
            if evaluation_id in existing:
                continue
            state["invalidations"].append({
                "evaluation_id": evaluation_id,
                "reference_sha256": evaluations[evaluation_id],
                "reason_code": reason,
                "invalidated_at": purged_at,
            })
            state_changed = True
        for event in state.get("history", []):
            if isinstance(event, dict) and event.get("target_id") in private_ids:
                event["target_id"] = "sha256:" + digest_value(event["target_id"])
                event["target_redacted"] = True
                event["reason"] = "revoked_source_invalidated"
                state_changed = True
        if state_changed:
            state["revision"] = int(state.get("revision", 0)) + 1
            updated = connection.execute(
                "UPDATE run_journal SET revision = revision + 1, document = %s::json "
                "WHERE tenant = %s AND id = 'vaultops-routing-state' AND revision = %s",
                (json.dumps(state, sort_keys=True), tenant, revision),
            )
            if updated.rowcount != 1:
                raise RuntimeError("restore release scrub lost a state revision race")
            refs_removed = len(matching)
            changed_ids.add("vaultops-routing-state")
    return purged_count, refs_removed, changed_ids


def _purge_restored_training_jobs(
    admin_url: str,
    database: str,
    *,
    tenant_ids: list[str] | None = None,
    apply: bool = True,
) -> dict:
    """Plan or scrub ineligible derived job payloads in a quarantined database."""
    now = datetime.now(timezone.utc)
    purged_at = now.isoformat()
    selected_tenants = sorted(set(tenant_ids)) if tenant_ids is not None else None
    if selected_tenants is not None and (
        not selected_tenants or any(not value.strip() for value in selected_tenants)
    ):
        raise ValueError("at least one non-empty tenant ID is required")
    purged_job_ids: dict[str, set[str]] = {}
    purged_release_ids: dict[str, set[str]] = {}
    purged_invalidation_keys: dict[str, set[tuple[str, str]]] = {}
    candidates = []
    report = {
        "jobs_checked": 0,
        "jobs_purged": 0,
        "jobs_candidate": 0,
        "release_evaluation_candidates": 0,
        "release_stack_ref_candidates": 0,
        "release_evaluations_purged": 0,
        "release_stack_refs_removed": 0,
        "family_withdrawal_job_candidates": 0,
        "family_withdrawal_jobs_purged": 0,
    }
    with _connect_pg(admin_url, database) as connection:
        grants = {}
        grants_query = (
            "SELECT g.tenant_id, g.grant_id, g.purpose, g.source_ref, "
            "g.source_sha256, g.expires_at, w.grant_id IS NOT NULL "
            "FROM purpose_consent_grants AS g LEFT JOIN purpose_consent_withdrawals AS w "
            "ON w.tenant_id = g.tenant_id AND w.grant_id = g.grant_id"
        )
        grants_query += " WHERE g.tenant_id = ANY(%s)" if selected_tenants else ""
        grant_rows = connection.execute(
            grants_query, (selected_tenants,) if selected_tenants else None
        ).fetchall()
        for row in grant_rows:
            tenant, grant_id, purpose, source_ref, source_sha, expires_at, withdrawn = row
            grants[(tenant, grant_id)] = {
                "purpose": purpose,
                "source_ref": source_ref,
                "source_sha256": source_sha,
                "expires_at": expires_at,
                "withdrawn": withdrawn,
            }
        revoked = {}
        revoked_query = "SELECT tenant_id, trajectory_id FROM trajectory_revocations"
        revoked_query += " WHERE tenant_id = ANY(%s)" if selected_tenants else ""
        for tenant, source_id in connection.execute(
            revoked_query, (selected_tenants,) if selected_tenants else None
        ).fetchall():
            revoked.setdefault(tenant, set()).add(source_id)
        family_withdrawn_sources: dict[str, set[str]] = {}
        withdrawal_query = "SELECT tenant_id, source_family_id FROM source_family_withdrawals"
        withdrawal_query += " WHERE tenant_id = ANY(%s)" if selected_tenants else ""
        withdrawn_by_tenant: dict[str, set[str]] = {}
        for tenant, family_id in connection.execute(
            withdrawal_query, (selected_tenants,) if selected_tenants else None
        ).fetchall():
            withdrawn_by_tenant.setdefault(tenant, set()).add(family_id)
        if withdrawn_by_tenant:
            member_query = "SELECT tenant_id, source_family_id, record_id FROM source_family_members"
            member_query += " WHERE tenant_id = ANY(%s)" if selected_tenants else ""
            for tenant, family_id, record_id in connection.execute(
                member_query, (selected_tenants,) if selected_tenants else None
            ).fetchall():
                if family_id in withdrawn_by_tenant.get(tenant, set()):
                    family_withdrawn_sources.setdefault(tenant, set()).add(record_id)
            manifest_query = (
                "SELECT tenant_id, trajectory_id, manifest_json, purged_at "
                "FROM trajectory_manifests"
            )
            manifest_query += " WHERE tenant_id = ANY(%s)" if selected_tenants else ""
            for tenant, trajectory_id, payload, purged_at in connection.execute(
                manifest_query, (selected_tenants,) if selected_tenants else None
            ).fetchall():
                if (
                    purged_at is None
                    and isinstance(payload, dict)
                    and payload.get("source_family_id")
                    in withdrawn_by_tenant.get(tenant, set())
                ):
                    family_withdrawn_sources.setdefault(tenant, set()).add(trajectory_id)
        invalidation_query = (
            "SELECT tenant_id, job_id, source_run_id FROM training_invalidations"
        )
        invalidation_query += " WHERE tenant_id = ANY(%s)" if selected_tenants else ""
        invalidated = set(
            connection.execute(
                invalidation_query,
                (selected_tenants,) if selected_tenants else None,
            ).fetchall()
        )
        jobs_query = (
            "SELECT tenant, id, revision, document FROM run_journal "
            "WHERE id LIKE 'job-' || chr(37)"
        )
        jobs_query += " AND tenant = ANY(%s)" if selected_tenants else ""
        rows = connection.execute(
            jobs_query, (selected_tenants,) if selected_tenants else None
        ).fetchall()
        release_states = {}
        findings = []
        for tenant, key, revision, job in rows:
            if not isinstance(job, dict) or job.get("payload_purged"):
                continue
            report["jobs_checked"] += 1
            if tenant not in release_states:
                state = connection.execute(
                    "SELECT document FROM run_journal "
                    "WHERE tenant = %s AND id = 'vaultops-routing-state'",
                    (tenant,),
                ).fetchone()
                release_states[tenant] = state[0] if state and isinstance(state[0], dict) else {}
            reason, sources = _restored_job_ineligibility(
                tenant,
                key,
                job,
                grants,
                revoked,
                invalidated,
                release_states[tenant],
                now,
                family_withdrawn_sources,
            )
            if reason:
                findings.append((tenant, key, revision, job, reason, sources))
                if reason == "source_family_withdrawn":
                    report["family_withdrawal_job_candidates"] += 1

        candidates = [
            (tenant, key, job.get("job_id", key.removeprefix("job-")))
            for tenant, key, _, job, _, _ in findings
        ]
        report["jobs_candidate"] = len(candidates)

        for tenant, key, revision, job, reason, sources in findings:
            job_id = job.get("job_id", key.removeprefix("job-"))
            evaluations_purged, refs_removed, changed_release_ids = _scrub_restored_release_artifacts(
                connection, tenant, job_id, reason, purged_at, apply=apply
            )
            if apply:
                report["release_evaluations_purged"] += evaluations_purged
                report["release_stack_refs_removed"] += refs_removed
                purged_release_ids.setdefault(tenant, set()).update(changed_release_ids)
            else:
                report["release_evaluation_candidates"] += evaluations_purged
                report["release_stack_ref_candidates"] += refs_removed
            if not apply:
                continue
            checkpoint = job.get("checkpoint") or {}
            checkpoint_ref = checkpoint.get("checkpoint_id") or checkpoint.get("path")
            bindings = sorted(
                (
                    str(source.get("run_id", "")),
                    str(source.get("source_sha256", "")),
                    str(source.get("training_grant_id", "")),
                )
                for source in sources
            )
            for source in sources:
                if not all(
                    isinstance(source.get(field), str) and source.get(field)
                    for field in ("run_id", "source_sha256", "training_grant_id")
                ):
                    continue
                connection.execute(
                    "INSERT INTO training_invalidations "
                    "(tenant_id, job_id, source_run_id, checkpoint_id, training_grant_id, "
                    "source_sha256, invalidated_at, reason) "
                    "VALUES (%s, %s, %s, %s, %s, %s, %s, %s) ON CONFLICT DO NOTHING",
                    (
                        tenant, job_id, source["run_id"], checkpoint.get("checkpoint_id"),
                        source["training_grant_id"], source["source_sha256"], purged_at, reason,
                    ),
                )
                purged_invalidation_keys.setdefault(tenant, set()).add(
                    (job_id, source["run_id"])
                )
            digest_value = lambda value: hashlib.sha256(
                json.dumps(value, sort_keys=True, separators=(",", ":")).encode("utf-8")
            ).hexdigest()
            tombstone = {
                "job_id": job_id,
                "tenant_id": tenant,
                "status": "revoked",
                "availability": "revoked",
                "checkpoint": None,
                "payload_purged": True,
                "payload_purged_at": purged_at,
                "purge_reason_code": reason,
                "source_bindings_sha256": digest_value(bindings),
                "checkpoint_sha256": digest_value(checkpoint_ref) if checkpoint_ref else None,
                "application_payload_erased": True,
                "external_checkpoint_deletion": "not_verified",
            }
            for nested_key in ("holdout", "vaultops_evaluation"):
                nested = job.get(nested_key)
                candidate_ref = nested.get("candidate_checkpoint") if isinstance(nested, dict) else None
                if candidate_ref:
                    tombstone[nested_key] = {
                        "candidate_checkpoint": "sha256:" + digest_value(candidate_ref)
                    }
            updated = connection.execute(
                "UPDATE run_journal SET revision = revision + 1, document = %s::json "
                "WHERE tenant = %s AND id = %s AND revision = %s",
                (json.dumps(tombstone, sort_keys=True), tenant, key, revision),
            )
            if updated.rowcount != 1:
                raise RuntimeError("restore quarantine lost a job revision race")
            purged_job_ids.setdefault(tenant, set()).add(key)
            report["jobs_purged"] += 1
            if reason == "source_family_withdrawn":
                report["family_withdrawal_jobs_purged"] += 1
        if apply:
            connection.commit()
    report["quarantined_job_ids"] = purged_job_ids
    report["quarantined_release_ids"] = purged_release_ids
    report["quarantined_invalidation_keys"] = purged_invalidation_keys
    report["candidate_job_ids_sha256"] = hashlib.sha256(
        json.dumps(sorted((tenant, key) for tenant, key, _ in candidates), separators=(",", ":")).encode()
    ).hexdigest()
    report["mode"] = "apply" if apply else "dry_run"
    report["tenant_scope"] = selected_tenants
    return report


def run_restored_training_job_purge(
    admin_url: str,
    database: str,
    tenant_ids: list[str],
    *,
    apply: bool,
    runtime_role: str | None = None,
) -> dict:
    """Owner operation for restored targets; apply leaves runtime access revoked."""
    tenants = sorted(set(tenant_ids))
    if not tenants or any(not tenant.strip() for tenant in tenants):
        raise ValueError("at least one non-empty tenant ID is required")
    terminated_sessions = 0
    if apply:
        if not runtime_role or not runtime_role.strip():
            raise ValueError("runtime role is required when applying a restore purge")
        terminated_sessions = _quarantine_scratch_access(
            admin_url, database, runtime_role, release=False
        )
    target_revision = _verify_restore_purge_target(
        admin_url, database, runtime_role=runtime_role
    )
    purge_report = _purge_restored_training_jobs(
        admin_url,
        database,
        tenant_ids=tenants,
        apply=apply,
    )
    if apply:
        lifecycle = _verify_restored_training_lifecycle(
            admin_url, database, tenant_ids=tenants
        )
        if lifecycle["jobs_blocked"]:
            raise RuntimeError("restore purge left ineligible training jobs")
    else:
        lifecycle = {"jobs_checked": purge_report["jobs_checked"]}
    split_quarantine = _verify_restored_source_family_split_quarantine(
        admin_url, database, tenant_ids=tenants, apply=apply
    )
    if apply and split_quarantine.get("closed_loop_execution_intent_review_candidates"):
        raise RuntimeError(
            "restore quarantine marked ambiguous Closed-Loop dispatches for review; "
            "keep runtime access closed until each provider outcome is reconciled"
        )
    if apply and split_quarantine.get("closed_loop_outcome_event_review_groups"):
        raise RuntimeError(
            "restore quarantine found Closed-Loop outcome evidence with unverifiable lineage; "
            "keep runtime access closed until reviewed"
        )
    purpose_use_quarantine = _purge_restored_purpose_use_receipts(
        admin_url, database, tenant_ids=tenants, apply=apply
    )
    tito_quarantine = _purge_restored_tito_payloads(
        admin_url, database, tenant_ids=tenants, apply=apply
    )
    safe_split_quarantine = {
        key: value
        for key, value in split_quarantine.items()
        if key not in {
            "quarantined_trajectory_ids",
            "quarantined_split_ids",
            "quarantined_integrity_receipt_ids",
            "quarantined_citedesk_ids",
            "quarantined_forgeproof_ids",
            "quarantined_vaultops_study_keys",
            "quarantined_vaultops_receipt_keys",
            "quarantined_vaultops_outcome_keys",
            "quarantined_closed_loop_intent_ids",
        }
    }
    return {
        "format": "restored-training-job-purge/v1",
        "mode": "apply" if apply else "dry_run",
        "status": (
            "review_required"
            if purpose_use_quarantine["status"] == "review_required"
            or split_quarantine.get("status") == "review_required"
            or tito_quarantine["status"] == "review_required"
            else "purged"
            if apply and (
                purge_report["jobs_purged"]
                or split_quarantine.get("trajectory_manifests_purged", 0)
                or split_quarantine.get("grouped_splits_purged", 0)
                or split_quarantine.get("integrity_receipts_purged", 0)
                or split_quarantine.get("citedesk_evidence_purged", 0)
                or split_quarantine.get("forgeproof_bundles_purged", 0)
                or split_quarantine.get("vaultops_studies_purged", 0)
                or split_quarantine.get("vaultops_receipts_purged", 0)
                or split_quarantine.get("vaultops_finance_outcome_receipts_purged", 0)
                or split_quarantine.get("closed_loop_execution_intents_quarantined", 0)
                or split_quarantine.get("closed_loop_outcome_events_purged", 0)
                or purpose_use_quarantine["purged"]
                or tito_quarantine["purged_count"]
            )
            else "clean"
            if apply
            else "dry_run_complete"
        ),
        "database": database,
        "schema_revision": target_revision,
        "tenant_scope": tenants,
        "jobs_checked": lifecycle["jobs_checked"],
        "candidate_jobs": purge_report["jobs_candidate"],
        "purged_jobs": purge_report["jobs_purged"],
        "family_withdrawal_jobs_purged": purge_report.get(
            "family_withdrawal_jobs_purged", 0
        ),
        "family_withdrawal_job_candidates": purge_report.get(
            "family_withdrawal_job_candidates", 0
        ),
        "purged_release_evaluations": purge_report["release_evaluations_purged"],
        "removed_release_stack_refs": purge_report["release_stack_refs_removed"],
        "candidate_release_evaluations": purge_report["release_evaluation_candidates"],
        "candidate_release_stack_refs": purge_report["release_stack_ref_candidates"],
        "candidate_job_ids_sha256": purge_report["candidate_job_ids_sha256"],
        "terminated_database_sessions": terminated_sessions,
        "runtime_connect_revoked": bool(apply),
        "runtime_access_released": False,
        "source_family_split_quarantine": safe_split_quarantine,
        "purpose_use_receipt_quarantine": {
            key: value
            for key, value in purpose_use_quarantine.items()
            if key != "quarantined_purpose_use_ids"
        },
        "purpose_use_receipts_purged": purpose_use_quarantine["purged"],
        "tito_payload_quarantine": tito_quarantine,
        "scope": [
            "run_journal training jobs with expired, withdrawn, or mismatched grants",
            "jobs with trajectory/release revocations, invalidation events, or legacy unbound checkpoints",
            "source-family-linked training jobs and release artifacts",
            "CiteDesk encrypted evidence payloads linked to source-family withdrawals",
            "ForgeProof bundles linked to source-family withdrawals, tombstoned on deletion",
            "VaultOps source-family-linked adjudication receipts and study rows",
            "VaultOps studies with expired retention or unavailable exact-purpose grants",
            "Closed-Loop source-family-linked cycles with product-artifact tombstones",
            "unbound legacy Closed-Loop cycles are owner-review candidates",
            "immutable training invalidation rows for exact source bindings",
            "dependent VaultOps release evaluations, stack references, and sensitive history",
            "active grouped splits affected by tenant source-family withdrawals",
            "expired CiteDesk query authorization receipts with digest tombstones",
            "TITO turn and provider payloads with withdrawn or expired exact-purpose grants",
        ],
        "excluded_scope": [
            "tenants not listed in --tenant",
            "remote checkpoints, other product stores, backups, logs, and exports",
        ],
    }


def _verify_restore_purge_target(
    admin_url: str, database: str, *, runtime_role: str | None
) -> str:
    with _connect_pg(admin_url, database) as connection:
        revision = _verify_schema(connection, _migration_heads())
        if runtime_role:
            runtime_url = make_url(admin_url).set(username=runtime_role).render_as_string(
                hide_password=False
            )
            _verify_runtime_role(connection, runtime_url, _tenant_tables())
        return revision


def _purge_restored_purpose_use_receipts(
    admin_url: str,
    database: str,
    *,
    tenant_ids: list[str],
    apply: bool,
) -> dict:
    """Expire audit receipts in quarantine before a restored DB can serve traffic."""
    from apps.api.purpose_consent import PurposeConsentLedger

    now = datetime.now(timezone.utc)
    ledger = PurposeConsentLedger(_connection_url(admin_url, database))
    quarantined_ids: dict[str, set[str]] = {}
    candidate_pairs = []
    scanned = expired_candidates = purged = invalid_deadlines = missing_tombstones = 0
    for tenant in sorted(set(tenant_ids)):
        with ledger.database.connect(tenant) as connection:
            rows = connection.execute(
                "SELECT use_id, retention_until FROM purpose_consent_uses "
                "WHERE tenant_id = ? ORDER BY use_id",
                (tenant,),
            ).fetchall()
        candidates = set()
        for row in rows:
            try:
                deadline = datetime.fromisoformat(row["retention_until"].replace("Z", "+00:00"))
                if deadline.tzinfo is None or deadline.utcoffset() is None:
                    raise ValueError("retention deadline lacks timezone")
            except (AttributeError, TypeError, ValueError):
                continue
            if deadline.astimezone(timezone.utc) <= now:
                candidates.add(row["use_id"])
                candidate_pairs.append((tenant, row["use_id"]))
        scanned += len(rows)
        expired_candidates += len(candidates)
        result = ledger.purge_expired_uses(tenant, now=now, apply=apply)
        invalid_deadlines += result.get("invalid_or_missing_deadline", 0)
        missing_tombstones += result.get("missing_tombstones", 0)
        purged += result["purged"]
        if apply and candidates:
            with ledger.database.connect(tenant) as connection:
                tombstones = connection.execute(
                    "SELECT use_id FROM purpose_consent_use_tombstones WHERE tenant_id = ?",
                    (tenant,),
                ).fetchall()
            deleted_ids = candidates & {row["use_id"] for row in tombstones}
            if len(deleted_ids) != result["purged"]:
                missing_tombstones += len(candidates - deleted_ids)
            if deleted_ids:
                quarantined_ids[tenant] = deleted_ids
    if apply and purged != expired_candidates:
        raise RuntimeError("restore quarantine could not purge all expired purpose-use receipts")
    if apply and (invalid_deadlines or missing_tombstones):
        raise RuntimeError("restore quarantine found purpose-use receipts requiring retention review")
    return {
        "status": (
            "review_required" if invalid_deadlines or missing_tombstones
            else "purged" if apply and purged
            else "clean" if apply
            else "dry_run_complete"
        ),
        "mode": "apply" if apply else "dry_run",
        "tenant_count": len(set(tenant_ids)),
        "scanned": scanned,
        "expired_candidates": expired_candidates,
        "purged": purged,
        "candidate_use_ids_sha256": hashlib.sha256(
            json.dumps(sorted(candidate_pairs), separators=(",", ":")).encode()
        ).hexdigest(),
        "purged_use_ids_sha256": hashlib.sha256(
            json.dumps(
                sorted((tenant, use_id) for tenant, ids in quarantined_ids.items() for use_id in ids),
                separators=(",", ":"),
            ).encode()
        ).hexdigest(),
        "invalid_or_missing_deadlines": invalid_deadlines,
        "missing_tombstones": missing_tombstones,
        "quarantined_purpose_use_ids": quarantined_ids,
    }


def _purge_restored_tito_payloads(
    admin_url: str,
    database: str,
    *,
    tenant_ids: list[str],
    apply: bool,
) -> dict:
    """Quarantine TITO payloads with inactive grants or withdrawn source families."""
    tenants = sorted(set(tenant_ids))
    if not tenants:
        raise ValueError("at least one tenant is required for TITO restore quarantine")
    now = datetime.now(timezone.utc)
    with _connect_pg(admin_url, database) as connection:
        turns = connection.execute(
            "SELECT tenant_id, run_id, turn_index, payload, captured_at "
            "FROM tito_turns WHERE tenant_id = ANY(%s) AND purged_at IS NULL "
            "ORDER BY tenant_id, run_id, turn_index",
            (tenants,),
        ).fetchall()
        requests = connection.execute(
            "SELECT tenant_id, run_id, turn_index, purpose_grant_bindings, "
            "upstream_request_id, status, purged_at FROM tito_completion_requests "
            "WHERE tenant_id = ANY(%s) ORDER BY tenant_id, run_id, turn_index",
            (tenants,),
        ).fetchall()
        grants = connection.execute(
            "SELECT tenant_id, grant_id, purpose, source_ref, source_sha256, expires_at "
            "FROM purpose_consent_grants WHERE tenant_id = ANY(%s)",
            (tenants,),
        ).fetchall()
        withdrawn = set(connection.execute(
            "SELECT tenant_id, grant_id FROM purpose_consent_withdrawals "
            "WHERE tenant_id = ANY(%s)", (tenants,),
        ).fetchall())
        family_registrations = connection.execute(
            "SELECT tenant_id, source_family_id, registration_sha256 "
            "FROM source_family_registrations WHERE tenant_id = ANY(%s)",
            (tenants,),
        ).fetchall()
        family_withdrawals = set(connection.execute(
            "SELECT tenant_id, source_family_id FROM source_family_withdrawals "
            "WHERE tenant_id = ANY(%s)",
            (tenants,),
        ).fetchall())
        family_members = set(connection.execute(
            "SELECT tenant_id, source_family_id, source_ref, source_sha256 "
            "FROM source_family_members WHERE tenant_id = ANY(%s) "
            "AND source_ref IS NOT NULL AND source_sha256 IS NOT NULL",
            (tenants,),
        ).fetchall())
        orphan_provider_calls = connection.execute(
            "SELECT p.tenant_id, p.request_id FROM tito_provider_calls p "
            "LEFT JOIN tito_completion_requests r ON r.tenant_id = p.tenant_id "
            "AND r.upstream_request_id = p.request_id "
            "LEFT JOIN tito_turns t ON t.tenant_id = r.tenant_id "
            "AND t.run_id = r.run_id AND t.turn_index = r.turn_index "
            "WHERE p.tenant_id = ANY(%s) "
            "AND (p.status = 'succeeded' OR p.response_payload IS NOT NULL) "
            "AND (r.status IS DISTINCT FROM 'succeeded' OR r.purged_at IS NOT NULL "
            "OR t.purged_at IS NOT NULL OR t.run_id IS NULL)",
            (tenants,),
        ).fetchall()

    grant_by_id = {(row[0], row[1]): row[2:] for row in grants}
    family_registration_by_id = {
        (row[0], row[1]): row[2] for row in family_registrations
    }
    request_by_key = {(row[0], row[1], row[2]): row for row in requests}
    expected_purposes = {"inference", "provider_processing", "retention"}
    base_binding_fields = {"purpose", "grant_id", "source_ref", "source_sha256"}
    family_binding_fields = base_binding_fields | {
        "source_family_id", "family_registration_sha256"
    }
    purge_candidates = []
    withdrawn_family_candidates = 0
    review_keys = set()
    checked = 0
    for tenant, run_id, turn_index, payload, captured_at in turns:
        key = (tenant, run_id, turn_index)
        checked += 1
        request = request_by_key.get(key)
        bindings = payload.get("purpose_grant_bindings") if isinstance(payload, dict) else None
        request_bindings = request[3] if request else None
        binding_shapes = (
            {frozenset(item) for item in bindings if isinstance(item, dict)}
            if isinstance(bindings, list)
            else set()
        )
        if (
            not isinstance(bindings, list)
            or not isinstance(request_bindings, list)
            or bindings != request_bindings
            or len(bindings) != 3
            or any(
                not isinstance(item, dict)
                or set(item) not in (base_binding_fields, family_binding_fields)
                or item.get("purpose") not in expected_purposes
                or not isinstance(item.get("grant_id"), str)
                or not item["grant_id"]
                or not isinstance(item.get("source_ref"), str)
                or not item["source_ref"]
                or not isinstance(item.get("source_sha256"), str)
                or len(item["source_sha256"]) != 64
                or any(char not in "0123456789abcdef" for char in item["source_sha256"])
                for item in bindings
            )
            or {item["purpose"] for item in bindings} != expected_purposes
            or len({item["grant_id"] for item in bindings}) != 3
            or len({item["source_ref"] for item in bindings}) != 1
            or len({item["source_sha256"] for item in bindings}) != 1
            or binding_shapes not in (
                {frozenset(base_binding_fields)},
                {frozenset(family_binding_fields)},
            )
            or (
                isinstance(payload, dict)
                and payload.get("source_family_binding") is not None
                and binding_shapes != {frozenset(family_binding_fields)}
            )
        ):
            review_keys.add(key)
            continue
        inactive = False
        family_withdrawn = False
        if binding_shapes == {frozenset(family_binding_fields)}:
            family_ids = {item.get("source_family_id") for item in bindings}
            registration_hashes = {
                item.get("family_registration_sha256") for item in bindings
            }
            family_binding = payload.get("source_family_binding")
            source_ref = bindings[0]["source_ref"]
            source_sha256 = bindings[0]["source_sha256"]
            if (
                len(family_ids) != 1
                or len(registration_hashes) != 1
                or not isinstance(next(iter(family_ids)), str)
                or not next(iter(family_ids))
                or not isinstance(next(iter(registration_hashes)), str)
                or len(next(iter(registration_hashes))) != 64
                or any(
                    char not in "0123456789abcdef"
                    for char in next(iter(registration_hashes))
                )
                or family_binding != {
                    "source_family_id": next(iter(family_ids)),
                    "family_registration_sha256": next(iter(registration_hashes)),
                }
                or family_registration_by_id.get((tenant, next(iter(family_ids))))
                != next(iter(registration_hashes))
                or any(
                    char not in "0123456789abcdef"
                    for char in family_registration_by_id.get(
                        (tenant, next(iter(family_ids))), ""
                    )
                )
                or (tenant, next(iter(family_ids)), source_ref, source_sha256)
                not in family_members
            ):
                review_keys.add(key)
                continue
            family_withdrawn = (tenant, next(iter(family_ids))) in family_withdrawals
            inactive = family_withdrawn
        for item in bindings:
            grant = grant_by_id.get((tenant, item["grant_id"]))
            if (
                grant is None
                or grant[:3] != (item["purpose"], item["source_ref"], item["source_sha256"])
            ):
                review_keys.add(key)
                inactive = False
                break
            try:
                deadline = datetime.fromisoformat(grant[3])
            except (TypeError, ValueError):
                review_keys.add(key)
                inactive = False
                break
            if deadline.tzinfo is None or deadline.utcoffset() is None:
                review_keys.add(key)
                inactive = False
                break
            inactive = inactive or (tenant, item["grant_id"]) in withdrawn or (
                deadline.astimezone(timezone.utc) <= now
            )
        else:
            if inactive:
                purge_candidates.append((tenant, run_id, turn_index, captured_at, request[4]))
                if family_withdrawn:
                    withdrawn_family_candidates += 1

    for request in requests:
        tenant, run_id, turn_index, _bindings, _upstream, status, purged_at = request
        key = (tenant, run_id, turn_index)
        if purged_at is None and status == "pending":
            review_keys.add(key)
    candidate_upstream_ids = {
        (tenant, upstream_id)
        for tenant, _run_id, _turn_index, _captured_at, upstream_id in purge_candidates
    }
    for tenant, request_id in orphan_provider_calls:
        if (tenant, request_id) not in candidate_upstream_ids:
            review_keys.add((tenant, "provider-call", request_id))

    if apply and review_keys:
        raise RuntimeError(
            "restore quarantine found TITO payloads with unresolved purpose lineage; "
            "keep application access closed"
        )

    purged_keys = []
    provider_calls_quarantined = 0
    purged_at = now.isoformat()
    if apply:
        with _connect_pg(admin_url, database) as connection:
            for tenant, run_id, turn_index, captured_at, upstream_id in purge_candidates:
                with connection.transaction():
                    result = connection.execute(
                        "UPDATE tito_turns SET payload = '{}'::json, purged_at = %s "
                        "WHERE tenant_id = %s AND run_id = %s AND turn_index = %s "
                        "AND captured_at = %s AND purged_at IS NULL",
                        (purged_at, tenant, run_id, turn_index, captured_at),
                    )
                    if result.rowcount != 1:
                        raise RuntimeError("restore quarantine lost a TITO turn race")
                    provider = connection.execute(
                        "UPDATE tito_provider_calls SET status = CASE "
                        "WHEN status = 'succeeded' THEN 'expired' ELSE status END, "
                        "response_payload = NULL, updated_at = %s "
                        "WHERE tenant_id = %s AND request_id = %s "
                        "AND (status = 'succeeded' OR response_payload IS NOT NULL)",
                        (purged_at, tenant, upstream_id),
                    )
                    provider_calls_quarantined += provider.rowcount or 0
                    request_result = connection.execute(
                        "UPDATE tito_completion_requests SET status = 'failed', "
                        "purpose_grant_bindings = NULL, purged_at = %s, updated_at = %s "
                        "WHERE tenant_id = %s AND run_id = %s AND turn_index = %s "
                        "AND purged_at IS NULL AND status <> 'pending'",
                        (purged_at, purged_at, tenant, run_id, turn_index),
                    )
                    if request_result.rowcount != 1:
                        raise RuntimeError("restore quarantine lost a TITO request race")
                purged_keys.append((tenant, run_id, turn_index))
            for tenant, run_id, turn_index in purged_keys:
                turn = connection.execute(
                    "SELECT payload, purged_at FROM tito_turns WHERE tenant_id = %s "
                    "AND run_id = %s AND turn_index = %s",
                    (tenant, run_id, turn_index),
                ).fetchone()
                request = connection.execute(
                    "SELECT status, purpose_grant_bindings, purged_at, upstream_request_id "
                    "FROM tito_completion_requests WHERE tenant_id = %s "
                    "AND run_id = %s AND turn_index = %s",
                    (tenant, run_id, turn_index),
                ).fetchone()
                if (
                    turn is None or turn[0] != {} or turn[1] is None
                    or request is None or request[0] != "failed"
                    or request[1] is not None or request[2] is None
                ):
                    raise RuntimeError("restore quarantine left TITO turn/request payloads accessible")
                provider_remaining = connection.execute(
                    "SELECT count(*) FROM tito_provider_calls WHERE tenant_id = %s "
                    "AND request_id = %s AND (status = 'succeeded' "
                    "OR response_payload IS NOT NULL)",
                    (tenant, request[3]),
                ).fetchone()[0]
                if provider_remaining:
                    raise RuntimeError("restore quarantine left TITO provider payloads accessible")

    return {
        "status": "review_required" if review_keys else "purged" if apply and purged_keys else "clean" if apply else "dry_run_complete",
        "mode": "apply" if apply else "dry_run",
        "tenant_count": len(tenants),
        "turns_checked": checked,
        "candidate_count": len(purge_candidates),
        "withdrawn_family_candidate_count": withdrawn_family_candidates,
        "purged_count": len(purged_keys),
        "provider_calls_quarantined": provider_calls_quarantined,
        "lineage_review_candidate_count": len(review_keys),
        "candidate_ids_sha256": hashlib.sha256(
            json.dumps(sorted((a, b, c) for a, b, c, *_ in purge_candidates), separators=(",", ":")).encode()
        ).hexdigest(),
        "purged_ids_sha256": hashlib.sha256(
            json.dumps(sorted(purged_keys), separators=(",", ":")).encode()
        ).hexdigest(),
    }


def _purge_restored_purpose_bound_runs(
    admin_url: str,
    database: str,
    *,
    tenant_ids: list[str],
    apply: bool,
) -> dict:
    """Purge inactive/expired generic runs before restored runtime access is released."""
    from sqlalchemy.ext.asyncio import create_async_engine

    from packages.plane3_flywheel.retention import purge_purpose_bound_runs

    url = make_url(admin_url).set(drivername="postgresql+asyncpg", database=database)
    engine = create_async_engine(url)
    reports = []
    quarantined_ids: dict[str, set[str]] = {}

    async def purge_all():
        try:
            for tenant in sorted(set(tenant_ids)):
                report = await purge_purpose_bound_runs(
                    engine, tenant, apply=apply
                )
                if report["status"] == "review_required":
                    raise RuntimeError(
                        "restore quarantine found purpose-bound run lineage requiring owner review"
                    )
                with _connect_pg(admin_url, database) as connection:
                    ids = {
                        row[0]
                        for row in connection.execute(
                            "SELECT artifact_id FROM product_artifact_tombstones "
                            "WHERE tenant_id = %s AND artifact_kind = 'purpose_bound_runs'",
                            (tenant,),
                        ).fetchall()
                    }
                    resurrected = connection.execute(
                        "SELECT 1 FROM run_journal WHERE tenant = %s AND id = ANY(%s) LIMIT 1",
                        (tenant, sorted(ids)),
                    ).fetchone() if ids else None
                if resurrected is not None:
                    raise RuntimeError(
                        "restore quarantine found a purpose-bound run ID already tombstoned"
                    )
                if ids:
                    quarantined_ids[tenant] = ids
                if apply and report["purged_count"] != report["candidate_count"]:
                    raise RuntimeError(
                        "restore quarantine could not purge all ineligible purpose-bound runs"
                    )
                reports.append(report)
        finally:
            await engine.dispose()

    asyncio.run(purge_all())
    candidate_pairs = [
        (report["tenant_sha256"], report["candidate_ids_sha256"])
        for report in reports
    ]
    candidate_ids_digest = hashlib.sha256(
        json.dumps(candidate_pairs, separators=(",", ":")).encode()
    ).hexdigest()
    purged_count = sum(report["purged_count"] for report in reports)
    purged_ids_digest = hashlib.sha256(
        json.dumps(
            sorted(
                (report["tenant_sha256"], report["purged_ids_sha256"])
                for report in reports
            ),
            separators=(",", ":"),
        ).encode()
    ).hexdigest()
    return {
        "purpose_bound_runs_purged": purged_count,
        "purpose_bound_run_candidate_count": sum(
            report["candidate_count"] for report in reports
        ),
        "purpose_bound_run_candidate_ids_sha256": candidate_ids_digest,
        "purpose_bound_run_purged_ids_sha256": purged_ids_digest,
        "quarantined_purpose_run_ids": quarantined_ids,
        "purpose_bound_run_invalid_lineage_count": sum(
            report["invalid_lineage_count"] for report in reports
        ),
    }


def _purge_restored_expired_product_artifacts(
    admin_url: str,
    database: str,
    *,
    tenant_ids: list[str],
    apply: bool,
) -> dict:
    """Reconcile expired Closed-Loop and Fast-Loop artifacts before restore release."""
    from sqlalchemy.ext.asyncio import create_async_engine

    from packages.plane3_flywheel.retention import purge_expired_product_artifacts
    from apps.api.runtime_config import validate_product_artifact_retention_days

    url = make_url(admin_url).set(drivername="postgresql+asyncpg", database=database)
    engine = create_async_engine(url)
    reports = []
    quarantined_ids: dict[str, dict[str, set[str]]] = {}
    try:
        retention_policy = json.loads(os.getenv("PRODUCT_ARTIFACT_RETENTION_DAYS", "{}"))
    except json.JSONDecodeError as exc:
        raise ValueError("PRODUCT_ARTIFACT_RETENTION_DAYS must be valid JSON") from exc
    validate_product_artifact_retention_days(retention_policy, tenant_ids)

    async def purge_all():
        try:
            for tenant in sorted(set(tenant_ids)):
                with _connect_pg(admin_url, database) as connection:
                    before = set(connection.execute(
                        "SELECT artifact_kind, artifact_id FROM product_artifact_tombstones "
                        "WHERE tenant_id = %s AND artifact_kind = ANY(%s)",
                        (tenant, ["closed_loop_cycles", "fast_loop_patches"]),
                    ).fetchall())
                report = await purge_expired_product_artifacts(
                    engine,
                    tenant,
                    retention_days=retention_policy.get(tenant),
                    apply=apply,
                )
                if apply and report["lineage_review"]["status"] == "review_required":
                    raise RuntimeError(
                        "restore quarantine found product artifacts requiring lineage review"
                    )
                if apply and report["purged_count"] != report["candidate_count"]:
                    raise RuntimeError(
                        "restore quarantine could not purge all expired product artifacts"
                    )
                with _connect_pg(admin_url, database) as connection:
                    after = set(connection.execute(
                        "SELECT artifact_kind, artifact_id FROM product_artifact_tombstones "
                        "WHERE tenant_id = %s AND artifact_kind = ANY(%s)",
                        (tenant, ["closed_loop_cycles", "fast_loop_patches"]),
                    ).fetchall())
                created = after - before
                if apply and len(created) != report["purged_count"]:
                    raise RuntimeError(
                        "restore quarantine product-artifact tombstone count did not match purges"
                    )
                for kind, artifact_id in created:
                    quarantined_ids.setdefault(tenant, {}).setdefault(kind, set()).add(
                        artifact_id
                    )
                reports.append(report)
        finally:
            await engine.dispose()

    asyncio.run(purge_all())
    by_kind = {
        kind: sum(report["candidate_kinds"].get(kind, 0) for report in reports)
        for kind in ("closed_loop_cycles", "fast_loop_patches")
    }
    purged_by_kind = {
        kind: sum(
            len(ids.get(kind, set())) for ids in quarantined_ids.values()
        )
        for kind in ("closed_loop_cycles", "fast_loop_patches")
    }
    purged_ids_digest = hashlib.sha256(
        json.dumps(
            sorted(
                (
                    hashlib.sha256(tenant.encode()).hexdigest(),
                    kind,
                    hashlib.sha256(artifact_id.encode()).hexdigest(),
                )
                for tenant, artifacts in quarantined_ids.items()
                for kind, artifact_ids in artifacts.items()
                for artifact_id in artifact_ids
            ),
            separators=(",", ":"),
        ).encode()
    ).hexdigest()
    return {
        "closed_loop_retention_candidates": by_kind["closed_loop_cycles"],
        "closed_loop_retention_purged": purged_by_kind["closed_loop_cycles"],
        "fast_loop_patch_retention_candidates": by_kind["fast_loop_patches"],
        "fast_loop_patches_purged": purged_by_kind["fast_loop_patches"],
        "product_artifact_retention_missing_policy": sum(
            report["missing_policy"] for report in reports
        ),
        "product_artifact_retention_invalid_deadlines": sum(
            report["invalid_deadline_or_created_at"] for report in reports
        ),
        "product_artifact_retention_purged_ids_sha256": purged_ids_digest,
        "quarantined_product_artifact_ids": quarantined_ids,
    }


def _verify_restored_training_lifecycle(
    admin_url: str, database: str, *, tenant_ids: list[str] | None = None
) -> dict:
    """Fail closed if a restored job still carries known revoked training payloads."""
    report = {
        "jobs_checked": 0,
        "jobs_blocked": 0,
        "release_evaluations_checked": 0,
        "release_payloads_blocked": 0,
        "release_stack_refs_blocked": 0,
    }
    now = datetime.now(timezone.utc)
    selected_tenants = sorted(set(tenant_ids)) if tenant_ids is not None else None
    with _connect_pg(admin_url, database) as connection:
        grants_query = (
            "SELECT g.tenant_id, g.grant_id, g.purpose, g.source_ref, "
            "g.source_sha256, g.expires_at, w.grant_id IS NOT NULL "
            "FROM purpose_consent_grants AS g LEFT JOIN purpose_consent_withdrawals AS w "
            "ON w.tenant_id = g.tenant_id AND w.grant_id = g.grant_id"
        )
        grants_query += " WHERE g.tenant_id = ANY(%s)" if selected_tenants else ""
        grants = {}
        for row in connection.execute(
            grants_query, (selected_tenants,) if selected_tenants else None
        ).fetchall():
            tenant, grant_id, purpose, source_ref, source_sha, expires_at, withdrawn = row
            try:
                expired = datetime.fromisoformat(expires_at) <= now
            except (TypeError, ValueError):
                expired = True
            grants[(tenant, grant_id)] = {
                "active": not withdrawn and not expired,
                "purpose": purpose,
                "source_ref": source_ref,
                "source_sha256": source_sha,
            }
        revoked = {}
        revoked_query = "SELECT tenant_id, trajectory_id FROM trajectory_revocations"
        revoked_query += " WHERE tenant_id = ANY(%s)" if selected_tenants else ""
        for tenant, source_id in connection.execute(
            revoked_query, (selected_tenants,) if selected_tenants else None
        ).fetchall():
            revoked.setdefault(tenant, set()).add(source_id)
        invalidation_query = (
            "SELECT tenant_id, job_id, source_run_id FROM training_invalidations"
        )
        invalidation_query += " WHERE tenant_id = ANY(%s)" if selected_tenants else ""
        invalidated = set(
            connection.execute(
                invalidation_query,
                (selected_tenants,) if selected_tenants else None,
            ).fetchall()
        )
        jobs_query = "SELECT tenant, id, document FROM run_journal WHERE id LIKE 'job-%'"
        jobs_query += " AND tenant = ANY(%s)" if selected_tenants else ""
        rows = connection.execute(
            jobs_query, (selected_tenants,) if selected_tenants else None
        ).fetchall()
        for tenant, key, job in rows:
            if not isinstance(job, dict) or job.get("payload_purged"):
                continue
            report["jobs_checked"] += 1
            sources = job.get("source_manifest")
            sources = [item for item in sources if isinstance(item, dict)] if isinstance(sources, list) else []
            source_ids = {
                item.get("run_id") for item in sources if isinstance(item.get("run_id"), str)
            }
            if not sources and isinstance(job.get("source_run_ids"), list):
                source_ids.update(item for item in job["source_run_ids"] if isinstance(item, str))
            reasons = bool(source_ids.intersection(revoked.get(tenant, set())))
            reasons = reasons or any(
                (tenant, job.get("job_id", key.removeprefix("job-")), source_id) in invalidated
                for source_id in source_ids
            )
            state = connection.execute(
                "SELECT document FROM run_journal "
                "WHERE tenant = %s AND id = 'vaultops-routing-state'",
                (tenant,),
            ).fetchone()
            release_state = state[0] if state and isinstance(state[0], dict) else {}
            checkpoint_id = (job.get("checkpoint") or {}).get("checkpoint_id")
            reasons = reasons or checkpoint_id in release_state.get("revoked_checkpoints", [])
            reasons = reasons or bool(source_ids.intersection(release_state.get("revoked_sources", [])))
            if job.get("checkpoint") and not sources:
                # Legacy checkpoint payloads have no exact grant binding to revalidate.
                reasons = True
            for source in sources:
                grant_id = source.get("training_grant_id")
                grant = grants.get((tenant, grant_id))
                if not grant or not (
                    grant["active"]
                    and grant["purpose"] == "training"
                    and grant["source_ref"] == source.get("run_id")
                    and grant["source_sha256"] == source.get("source_sha256")
                ):
                    reasons = True
            if reasons:
                report["jobs_blocked"] += 1
        if report["jobs_blocked"]:
            raise RuntimeError(
                f"restore quarantine blocked {report['jobs_blocked']} derived training job(s); "
                "keep application access closed and run the tenant lifecycle purge before retrying"
            )
        purged_jobs = {}
        for tenant, key, job in rows:
            if isinstance(job, dict) and job.get("payload_purged"):
                purged_jobs.setdefault(tenant, set()).add(key.removeprefix("job-"))
        release_query = "SELECT tenant, id, document FROM run_journal WHERE id LIKE 'release-' || chr(37)"
        release_query += " AND tenant = ANY(%s)" if selected_tenants else ""
        release_rows = connection.execute(
            release_query, (selected_tenants,) if selected_tenants else None
        ).fetchall()
        for tenant, _key, evaluation in release_rows:
            if not isinstance(evaluation, dict):
                continue
            refs = [evaluation.get(name) for name in ("reference", "incumbent")]
            if any(
                isinstance(ref, dict)
                and ref.get("job_id") in purged_jobs.get(tenant, set())
                for ref in refs
            ):
                report["release_evaluations_checked"] += 1
                if not evaluation.get("payload_purged"):
                    report["release_payloads_blocked"] += 1
        state_query = (
            "SELECT tenant, document FROM run_journal "
            "WHERE id = 'vaultops-routing-state'"
        )
        state_query += " AND tenant = ANY(%s)" if selected_tenants else ""
        for tenant, state in connection.execute(
            state_query, (selected_tenants,) if selected_tenants else None
        ).fetchall():
            if not isinstance(state, dict):
                continue
            for invalidation in state.get("invalidations", []):
                evaluation_id = (
                    invalidation.get("evaluation_id")
                    if isinstance(invalidation, dict)
                    else None
                )
                if not isinstance(evaluation_id, str):
                    continue
                evaluation_row = connection.execute(
                    "SELECT document FROM run_journal WHERE tenant = %s AND id = %s",
                    (tenant, "release-" + evaluation_id),
                ).fetchone()
                if evaluation_row:
                    report["release_evaluations_checked"] += 1
                    if not isinstance(evaluation_row[0], dict) or not evaluation_row[0].get("payload_purged"):
                        report["release_payloads_blocked"] += 1
            if any(
                isinstance(ref, dict)
                and ref.get("job_id") in purged_jobs.get(tenant, set())
                for ref in state.get("stack", [])
            ):
                report["release_stack_refs_blocked"] += 1
        if report["release_payloads_blocked"] or report["release_stack_refs_blocked"]:
            raise RuntimeError(
                "restore quarantine left release evaluations or active references "
                "for a purged training job; keep application access closed"
            )
    return report


def _verify_restored_source_family_split_quarantine(
    admin_url: str,
    database: str,
    *,
    tenant_ids: list[str] | None = None,
    apply: bool = False,
) -> dict:
    """Purge withdrawn-family lineage from a restored database before access release."""
    now = datetime.now(timezone.utc)
    selected_tenants = sorted(set(tenant_ids)) if tenant_ids is not None else None
    if selected_tenants is not None and (
        not selected_tenants or any(not value.strip() for value in selected_tenants)
    ):
        raise ValueError("at least one non-empty tenant ID is required")
    with _connect_pg(admin_url, database) as connection:
        withdrawal_query = (
            "SELECT tenant_id, source_family_id FROM source_family_withdrawals"
        )
        if selected_tenants:
            withdrawal_query += " WHERE tenant_id = ANY(%s)"
        withdrawn = set(connection.execute(
            withdrawal_query, (selected_tenants,) if selected_tenants else None
        ).fetchall())
        registration_query = (
            "SELECT tenant_id, source_family_id FROM source_family_registrations"
        )
        if selected_tenants:
            registration_query += " WHERE tenant_id = ANY(%s)"
        registered = set(connection.execute(
            registration_query, (selected_tenants,) if selected_tenants else None
        ).fetchall())
        citedesk_member_query = (
            "SELECT tenant_id, source_family_id, source_ref, source_sha256 "
            "FROM source_family_members WHERE product = 'citedesk' "
            "AND source_ref IS NOT NULL AND source_sha256 IS NOT NULL"
        )
        if selected_tenants:
            citedesk_member_query += " AND tenant_id = ANY(%s)"
        citedesk_family_members = set(connection.execute(
            citedesk_member_query, (selected_tenants,) if selected_tenants else None
        ).fetchall())
        member_query = (
            "SELECT tenant_id, source_family_id, source_ref, source_sha256 "
            "FROM source_family_members WHERE product = 'vaultops' "
            "AND source_ref IS NOT NULL AND source_sha256 IS NOT NULL"
        )
        if selected_tenants:
            member_query += " AND tenant_id = ANY(%s)"
        family_members = {}
        for tenant_id, family_id, source_ref, source_sha256 in connection.execute(
            member_query, (selected_tenants,) if selected_tenants else None
        ).fetchall():
            family_members.setdefault((tenant_id, family_id), set()).add(
                (source_ref, source_sha256)
            )
        forgeproof_member_query = (
            "SELECT tenant_id, source_family_id, source_ref, source_sha256 "
            "FROM source_family_members WHERE product = 'forgeproof' "
            "AND source_ref IS NOT NULL AND source_sha256 IS NOT NULL"
        )
        if selected_tenants:
            forgeproof_member_query += " AND tenant_id = ANY(%s)"
        forgeproof_family_members = {}
        for tenant_id, family_id, source_ref, source_sha256 in connection.execute(
            forgeproof_member_query, (selected_tenants,) if selected_tenants else None
        ).fetchall():
            forgeproof_family_members.setdefault((tenant_id, family_id), set()).add(
                (source_ref, source_sha256)
            )
        grant_withdrawal_query = (
            "SELECT tenant_id, grant_id FROM purpose_consent_withdrawals"
        )
        if selected_tenants:
            grant_withdrawal_query += " WHERE tenant_id = ANY(%s)"
        withdrawn_purpose_grants = set(connection.execute(
            grant_withdrawal_query, (selected_tenants,) if selected_tenants else None
        ).fetchall())
        grant_query = (
            "SELECT tenant_id, grant_id, purpose, source_ref, source_sha256, expires_at "
            "FROM purpose_consent_grants"
        )
        if selected_tenants:
            grant_query += " WHERE tenant_id = ANY(%s)"
        purpose_grants = {
            (row[0], row[1]): row[2:]
            for row in connection.execute(
                grant_query, (selected_tenants,) if selected_tenants else None
            ).fetchall()
        }

    def active_exact_grant(tenant_id, purpose, source_ref, source_sha256):
        for (grant_tenant, grant_id), grant in purpose_grants.items():
            if (
                grant_tenant != tenant_id
                or grant[0] != purpose
                or grant[1] != source_ref
                or grant[2] != source_sha256
                or (tenant_id, grant_id) in withdrawn_purpose_grants
            ):
                continue
            try:
                expires_at = datetime.fromisoformat(grant[3])
            except (TypeError, ValueError):
                continue
            if (
                expires_at.tzinfo is not None
                and expires_at.utcoffset() is not None
                and expires_at.astimezone(timezone.utc) > now
            ):
                return True
        return False

    def closed_loop_grant_state(tenant_id, payload):
        """Return active/inactive/unknown for a cycle's exact persisted grant bindings."""
        if not isinstance(payload, dict):
            return None
        source_bindings = payload.get("source_bindings")
        grants = payload.get("grant_bindings")
        if (
            not isinstance(source_bindings, list)
            or len(source_bindings) != 2
            or any(
                not isinstance(source, dict)
                or set(source) != {"source_ref", "source_sha256"}
                or not isinstance(source.get("source_ref"), str)
                or not source["source_ref"]
                or len(source["source_ref"]) > 256
                or not isinstance(source.get("source_sha256"), str)
                or len(source["source_sha256"]) != 64
                or any(char not in "0123456789abcdef" for char in source["source_sha256"])
                for source in source_bindings
            )
            or len({(source["source_ref"], source["source_sha256"]) for source in source_bindings}) != 2
            or not isinstance(grants, list)
            or len(grants) != 4
        ):
            return None
        expected = {
            (purpose, source["source_ref"], source["source_sha256"])
            for purpose in ("evaluation", "retention")
            for source in source_bindings
        }
        observed = set()
        grant_ids = []
        for binding in grants:
            if (
                not isinstance(binding, dict)
                or set(binding) != {"purpose", "source_ref", "source_sha256", "grant_ids"}
                or binding.get("purpose") not in {"evaluation", "retention"}
                or not isinstance(binding.get("source_ref"), str)
                or not isinstance(binding.get("source_sha256"), str)
                or not isinstance(binding.get("grant_ids"), list)
                or not binding["grant_ids"]
                or any(
                    not isinstance(grant_id, str)
                    or len(grant_id) != 32
                    or any(char not in "0123456789abcdef" for char in grant_id)
                    for grant_id in binding["grant_ids"]
                )
                or binding["grant_ids"] != sorted(set(binding["grant_ids"]))
            ):
                return None
            key = (binding["purpose"], binding["source_ref"], binding["source_sha256"])
            if key in observed:
                return None
            observed.add(key)
            grant_ids.extend((grant_id, *key) for grant_id in binding["grant_ids"])
        if observed != expected or len({item[0] for item in grant_ids}) != len(grant_ids):
            return None
        inactive = False
        for grant_id, purpose, source_ref, source_sha256 in grant_ids:
            grant = purpose_grants.get((tenant_id, grant_id))
            if grant is None or grant[:3] != (purpose, source_ref, source_sha256):
                return None
            if (tenant_id, grant_id) in withdrawn_purpose_grants:
                inactive = True
                continue
            try:
                expires_at = datetime.fromisoformat(grant[3])
            except (TypeError, ValueError):
                return None
            if expires_at.tzinfo is None or expires_at.utcoffset() is None:
                return None
            inactive = inactive or expires_at.astimezone(timezone.utc) <= now
        return not inactive

    intent_query = (
        "SELECT tenant_id, cycle_id, source_bindings_json, grant_bindings_json, status "
        "FROM closed_loop_execution_intents"
    )
    if selected_tenants:
        intent_query += " WHERE tenant_id = ANY(%s)"
    with _connect_pg(admin_url, database) as connection:
        closed_loop_intents = connection.execute(
            intent_query, (selected_tenants,) if selected_tenants else None
        ).fetchall()
    intent_review_candidates = []
    intent_grant_revoked_candidates = []

    for tenant_id, cycle_id, sources_json, bindings_json, status in closed_loop_intents:
        if status != "dispatching":
            continue
        try:
            grant_state = closed_loop_grant_state(
                tenant_id,
                {
                    "source_bindings": json.loads(sources_json),
                    "grant_bindings": json.loads(bindings_json),
                },
            )
        except (TypeError, json.JSONDecodeError):
            grant_state = None
        if grant_state is False:
            intent_grant_revoked_candidates.append((tenant_id, cycle_id))
        else:
            intent_review_candidates.append((tenant_id, cycle_id))

    def receipt_grant_state(tenant_id, payload, study):
        """Check receipt grant lineage against its sealed study and grant ledger."""
        if not isinstance(payload, dict) or not isinstance(study, dict):
            return None
        source_bindings = study.get("source_bindings")
        if (
            not isinstance(source_bindings, list)
            or len(source_bindings) != 2
            or any(
                not isinstance(binding, dict)
                or set(binding) != {"source_ref", "source_sha256"}
                or not isinstance(binding.get("source_ref"), str)
                or not binding["source_ref"]
                or not isinstance(binding.get("source_sha256"), str)
                or len(binding["source_sha256"]) != 64
                or any(char not in "0123456789abcdef" for char in binding["source_sha256"])
                for binding in source_bindings
            )
        ):
            return None
        expected = {
            (purpose, source["source_ref"], source["source_sha256"])
            for purpose in ("evaluation", "retention")
            for source in source_bindings
        }
        raw_bindings = payload.get("grant_bindings")
        if not isinstance(raw_bindings, list) or not raw_bindings:
            return None
        normalized = []
        observed = set()
        for binding in raw_bindings:
            if (
                not isinstance(binding, dict)
                or set(binding) != {"purpose", "source_ref", "source_sha256", "grant_ids"}
                or binding.get("purpose") not in {"evaluation", "retention"}
                or not isinstance(binding.get("source_ref"), str)
                or not isinstance(binding.get("source_sha256"), str)
                or not isinstance(binding.get("grant_ids"), list)
                or not binding["grant_ids"]
                or any(not isinstance(grant_id, str) for grant_id in binding["grant_ids"])
                or binding["grant_ids"] != sorted(set(binding["grant_ids"]))
            ):
                return None
            key = (binding["purpose"], binding["source_ref"], binding["source_sha256"])
            if key in observed:
                return None
            observed.add(key)
            normalized.extend((grant_id, *key) for grant_id in binding["grant_ids"])
        if observed != expected or len({item[0] for item in normalized}) != len(normalized):
            return None
        for grant_id, purpose, source_ref, source_sha256 in normalized:
            grant = purpose_grants.get((tenant_id, grant_id))
            if grant is None:
                return None
            if (tenant_id, grant_id) in withdrawn_purpose_grants:
                return False
            if grant[:3] != (purpose, source_ref, source_sha256):
                return None
            try:
                expires_at = datetime.fromisoformat(grant[3])
            except (TypeError, ValueError):
                return None
            if expires_at.tzinfo is None or expires_at.utcoffset() is None:
                return None
            if expires_at.astimezone(timezone.utc) <= now:
                return False
        return True

    with _connect_pg(admin_url, database) as connection:
        manifest_query = (
            "SELECT tenant_id, trajectory_id, manifest_sha256, manifest_json, purged_at "
            "FROM trajectory_manifests"
        )
        if selected_tenants:
            manifest_query += " WHERE tenant_id = ANY(%s)"
        manifests = connection.execute(
            manifest_query, (selected_tenants,) if selected_tenants else None
        ).fetchall()

        split_query = (
            "SELECT tenant_id, split_id, manifest_sha256, split_json, purged_at "
            "FROM trajectory_splits"
        )
        if selected_tenants:
            split_query += " WHERE tenant_id = ANY(%s)"
        rows = connection.execute(
            split_query, (selected_tenants,) if selected_tenants else None
        ).fetchall()

        receipt_query = (
            "SELECT tenant_id, trajectory_id, receipt_id, receipt_sha256, receipt_json "
            "FROM trajectory_integrity_receipts"
        )
        if selected_tenants:
            receipt_query += " WHERE tenant_id = ANY(%s)"
        receipts = connection.execute(
            receipt_query, (selected_tenants,) if selected_tenants else None
        ).fetchall()
        citedesk_query = (
            "SELECT tenant_id, evidence_id, source_ref, source_sha256, source_family_id, receipt_sha256, "
            "payload_ciphertext, purged_at, authorization_sha256, schema_version, "
            "evaluation_grant_id, retention_grant_id, retention_until "
            "FROM citedesk_evidence"
        )
        if selected_tenants:
            citedesk_query += " WHERE tenant_id = ANY(%s)"
        citedesk_rows = connection.execute(
            citedesk_query, (selected_tenants,) if selected_tenants else None
        ).fetchall()
        forgeproof_query = (
            "SELECT tenant_id, bundle_id, proof_sha256, payload_json "
            "FROM forgeproof_bundles"
        )
        if selected_tenants:
            forgeproof_query += " WHERE tenant_id = ANY(%s)"
        forgeproof_rows = connection.execute(
            forgeproof_query, (selected_tenants,) if selected_tenants else None
        ).fetchall()
        vaultops_study_query = (
            "SELECT tenant, id, revision, document FROM run_journal "
            "WHERE id LIKE 'blind-study-' || chr(37)"
        )
        if selected_tenants:
            vaultops_study_query += " AND tenant = ANY(%s)"
        vaultops_study_rows = connection.execute(
            vaultops_study_query, (selected_tenants,) if selected_tenants else None
        ).fetchall()
        vaultops_receipt_query = (
            "SELECT tenant_id, study_id, case_id, receipt_sha256, receipt_json "
            "FROM vaultops_adjudication_receipts"
        )
        if selected_tenants:
            vaultops_receipt_query += " WHERE tenant_id = ANY(%s)"
        vaultops_receipt_rows = connection.execute(
            vaultops_receipt_query, (selected_tenants,) if selected_tenants else None
        ).fetchall()
        vaultops_outcome_query = (
            "SELECT tenant_id, study_id, case_id, receipt_sha256, receipt_json "
            "FROM vaultops_finance_outcome_receipts"
        )
        if selected_tenants:
            vaultops_outcome_query += " WHERE tenant_id = ANY(%s)"
        vaultops_outcome_rows = connection.execute(
            vaultops_outcome_query,
            (selected_tenants,) if selected_tenants else None,
        ).fetchall()
        closed_loop_query = (
            "SELECT tenant_id, cycle_id, source_family_id, payload_json, retention_until "
            "FROM closed_loop_cycles"
        )
        if selected_tenants:
            closed_loop_query += " WHERE tenant_id = ANY(%s)"
        closed_loop_rows = connection.execute(
            closed_loop_query, (selected_tenants,) if selected_tenants else None
        ).fetchall()

    affected = []
    manifest_candidates = []
    split_candidates = []
    receipt_candidates = []
    citedesk_candidates = []
    forgeproof_candidates = []
    forgeproof_lineage_review_candidates = []
    vaultops_study_candidates = []
    vaultops_study_documents = {}
    vaultops_study_revisions = {}
    vaultops_receipt_candidates = []
    vaultops_outcome_candidates = []
    closed_loop_candidates = []
    closed_loop_unbound_candidates = []
    closed_loop_lineage_review_candidates = []
    review_candidates = []
    active_split_count = 0
    active_manifest_count = 0
    manifest_family_by_trajectory = {}
    manifest_by_trajectory = {}
    for tenant_id, trajectory_id, manifest_digest, payload, purged_at in manifests:
        if purged_at is not None:
            if payload != {}:
                review_candidates.append((tenant_id, "trajectory", trajectory_id))
            continue
        active_manifest_count += 1
        if not isinstance(payload, dict) or not isinstance(payload.get("source_family_id"), str):
            review_candidates.append((tenant_id, "trajectory", trajectory_id))
            continue
        family_id = payload["source_family_id"]
        manifest_family_by_trajectory[(tenant_id, trajectory_id)] = family_id
        manifest_by_trajectory[(tenant_id, trajectory_id)] = payload
        canonical_manifest = json.dumps(payload, sort_keys=True, separators=(",", ":"))
        digest_mismatch = (
            hashlib.sha256(canonical_manifest.encode()).hexdigest() != manifest_digest
        )
        if digest_mismatch and (tenant_id, family_id) not in withdrawn:
            review_candidates.append((tenant_id, "trajectory", trajectory_id))
        if (tenant_id, family_id) in withdrawn:
            manifest_candidates.append((tenant_id, trajectory_id, manifest_digest))

    from packages.plane3_flywheel.split_registry import GroupedSplit

    for tenant_id, split_id, manifest_sha256, payload, purged_at in rows:
        if purged_at is not None:
            if payload != {}:
                review_candidates.append((tenant_id, "split", split_id))
            continue
        active_split_count += 1
        try:
            split = GroupedSplit.model_validate(payload)
        except (TypeError, ValueError):
            # Older splits cannot prove current manifest identity. Still allow
            # restore cleanup when their declared family side identifies a
            # withdrawn family; otherwise quarantine them for owner review.
            legacy_families = set()
            if isinstance(payload, dict):
                legacy_families = set(payload.get("train_source_families", [])) | set(
                    payload.get("holdout_source_families", [])
                )
            if any((tenant_id, family) in withdrawn for family in legacy_families):
                affected.append((tenant_id, split_id))
                split_candidates.append((tenant_id, split_id, manifest_sha256))
                continue
            review_candidates.append((tenant_id, "split", split_id))
            continue
        if (
            split.tenant_id != tenant_id
            or split.split_id != split_id
            or split.manifest_sha256 != manifest_sha256
        ):
            raise RuntimeError(
                "restore quarantine found inconsistent grouped split identity; keep application access closed"
            )
        families = set(split.train_source_families) | set(split.holdout_source_families)
        withdrawn_split = any((tenant_id, family) in withdrawn for family in families)
        stale_lineage = False
        from packages.plane3_flywheel.trajectory_manifest import TrajectoryManifest
        from packages.plane3_flywheel.split_registry import freeze_grouped_split
        manifests_for_split = []
        for trajectory_id, expected_digest in split.trajectory_manifest_sha256.items():
            manifest_payload = manifest_by_trajectory.get((tenant_id, trajectory_id))
            if manifest_payload is None:
                stale_lineage = True
                break
            try:
                manifest = TrajectoryManifest.model_validate(manifest_payload)
            except (TypeError, ValueError):
                stale_lineage = True
                break
            actual_digest = hashlib.sha256(
                json.dumps(manifest_payload, sort_keys=True, separators=(",", ":")).encode()
            ).hexdigest()
            if (
                actual_digest != expected_digest
                or manifest.tenant_id != tenant_id
                or manifest.retention_until <= now
            ):
                stale_lineage = True
                break
            manifests_for_split.append(manifest)
        if not stale_lineage:
            try:
                recomputed = freeze_grouped_split(
                    tenant_id=tenant_id,
                    split_id=split_id,
                    manifests=manifests_for_split,
                    holdout_source_families=set(split.holdout_source_families),
                )
                stale_lineage = recomputed.model_dump(mode="json") != split.model_dump(mode="json")
            except (TypeError, ValueError):
                stale_lineage = True
        if stale_lineage:
            if withdrawn_split:
                affected.append((tenant_id, split_id))
                split_candidates.append((tenant_id, split_id, manifest_sha256))
                continue
            review_candidates.append((tenant_id, "split", split_id))
            continue
        if withdrawn_split:
            affected.append((tenant_id, split_id))
            split_candidates.append((tenant_id, split_id, manifest_sha256))

    for tenant_id, trajectory_id, receipt_id, receipt_digest, payload in receipts:
        payload_family_id = (
            payload.get("source_family_id")
            if isinstance(payload, dict)
            else None
        )
        manifest_family_id = manifest_family_by_trajectory.get((tenant_id, trajectory_id))
        if (
            isinstance(payload_family_id, str)
            and isinstance(manifest_family_id, str)
            and payload_family_id != manifest_family_id
        ):
            review_candidates.append((tenant_id, "integrity_receipt", receipt_id))
            continue
        # The PostgreSQL delete trigger permits receipt deletion only when the
        # receipt itself carries the withdrawn family binding. A manifest-only
        # inference cannot authorize that delete and needs owner review.
        if not isinstance(payload_family_id, str):
            review_candidates.append((tenant_id, "integrity_receipt", receipt_id))
            continue
        family_id = payload_family_id or manifest_family_id
        if not isinstance(family_id, str):
            review_candidates.append((tenant_id, "integrity_receipt", receipt_id))
        elif (tenant_id, family_id) in withdrawn:
            receipt_candidates.append((tenant_id, trajectory_id, receipt_id, receipt_digest))

    for (
        tenant_id, evidence_id, source_ref, source_digest, family_id, receipt_digest, ciphertext,
        purged_at, authorization_digest, schema_version, evaluation_grant_id,
        retention_grant_id, retention_until,
    ) in citedesk_rows:
        if purged_at is not None and ciphertext is not None:
            review_candidates.append((tenant_id, "citedesk_evidence", evidence_id))
            continue
        elif ciphertext is not None and authorization_digest is None:
            citedesk_candidates.append(
                (
                    tenant_id, evidence_id, family_id, receipt_digest,
                    authorization_digest, schema_version, "legacy_snapshot_unbound",
                    evaluation_grant_id, retention_grant_id, retention_until,
                )
            )
            continue
        elif ciphertext is not None and (
            not isinstance(authorization_digest, str)
            or len(authorization_digest) != 64
            or any(char not in "0123456789abcdef" for char in authorization_digest)
            or schema_version != "citedesk-evidence.v2"
        ):
            review_candidates.append((tenant_id, "citedesk_evidence", evidence_id))
            continue
        elif ciphertext is not None:
            try:
                evidence_deadline = datetime.fromisoformat(
                    retention_until.replace("Z", "+00:00")
                )
                if (
                    evidence_deadline.tzinfo is None
                    or evidence_deadline.utcoffset() is None
                ):
                    raise ValueError("CiteDesk evidence retention deadline lacks timezone")
            except (AttributeError, TypeError, ValueError):
                review_candidates.append((tenant_id, "citedesk_evidence", evidence_id))
                continue
            if evidence_deadline.astimezone(timezone.utc) <= now:
                citedesk_candidates.append(
                    (
                        tenant_id, evidence_id, family_id, receipt_digest,
                        authorization_digest, schema_version, "retention_expired",
                        evaluation_grant_id, retention_grant_id, retention_until,
                    )
                )
                continue
            grant_problem = None
            for grant_id, purpose in (
                (evaluation_grant_id, "evaluation"),
                (retention_grant_id, "retention"),
            ):
                grant = purpose_grants.get((tenant_id, grant_id))
                if (
                    grant is None
                    or grant[0] != purpose
                    or grant[1] != source_ref
                    or grant[2] != authorization_digest
                ):
                    grant_problem = "purpose_grant_mismatch"
                    break
                if (tenant_id, grant_id) in withdrawn_purpose_grants:
                    grant_problem = "consent_withdrawn"
                    break
                try:
                    grant_deadline = datetime.fromisoformat(
                        grant[3].replace("Z", "+00:00")
                    )
                    if grant_deadline.tzinfo is None or grant_deadline.utcoffset() is None:
                        raise ValueError("grant deadline lacks timezone")
                except (AttributeError, TypeError, ValueError):
                    review_candidates.append(
                        (tenant_id, "citedesk_evidence", evidence_id)
                    )
                    grant_problem = "review"
                    break
                if grant_deadline.astimezone(timezone.utc) <= now:
                    grant_problem = (
                        "evaluation_grant_expired"
                        if purpose == "evaluation"
                        else "retention_grant_expired"
                    )
                    break
            if grant_problem == "review":
                continue
            if grant_problem:
                citedesk_candidates.append(
                    (
                        tenant_id, evidence_id, family_id, receipt_digest,
                        authorization_digest, schema_version, grant_problem,
                        evaluation_grant_id, retention_grant_id, retention_until,
                    )
                )
                continue
        if ciphertext is not None and (tenant_id, family_id) not in registered:
            citedesk_candidates.append(
                (
                    tenant_id, evidence_id, family_id, receipt_digest,
                    authorization_digest, schema_version, "source_family_unregistered",
                    evaluation_grant_id, retention_grant_id, retention_until,
                )
            )
        elif ciphertext is not None and (tenant_id, family_id) in withdrawn:
            citedesk_candidates.append(
                (
                    tenant_id, evidence_id, family_id, receipt_digest,
                    authorization_digest, schema_version, "source_family_withdrawn",
                    evaluation_grant_id, retention_grant_id, retention_until,
                )
            )
        elif ciphertext is not None and (
            tenant_id, family_id, source_ref, source_digest
        ) not in citedesk_family_members:
            citedesk_candidates.append(
                (
                    tenant_id, evidence_id, family_id, receipt_digest,
                    authorization_digest, schema_version,
                    "source_family_member_mismatch",
                    evaluation_grant_id, retention_grant_id, retention_until,
                )
            )

    from packages.products.forgeproof.pilot_cage import PROOF_SCHEMA_VERSION

    for tenant_id, bundle_id, proof_digest, payload_json in forgeproof_rows:
        try:
            payload = json.loads(payload_json)
        except (TypeError, json.JSONDecodeError):
            forgeproof_lineage_review_candidates.append((tenant_id, bundle_id))
            review_candidates.append((tenant_id, "forgeproof_bundle", bundle_id))
            continue
        if not isinstance(payload, dict):
            forgeproof_lineage_review_candidates.append((tenant_id, bundle_id))
            review_candidates.append((tenant_id, "forgeproof_bundle", bundle_id))
            continue
        family_id = payload.get("source_family_id")
        source_ref = payload.get("source_ref")
        source_sha = payload.get("source_sha256")
        bindings = payload.get("purpose_grant_bindings")
        has_linkage = family_id is not None or any((source_ref, source_sha, bindings))
        if not has_linkage:
            continue
        if (
            not isinstance(family_id, str)
            or not family_id.strip()
            or len(family_id) > 256
            or (tenant_id, family_id) not in registered
        ):
            forgeproof_lineage_review_candidates.append((tenant_id, bundle_id))
            review_candidates.append((tenant_id, "forgeproof_bundle", bundle_id))
            continue
        if (
            not isinstance(source_ref, str)
            or not isinstance(source_sha, str)
            or (source_ref, source_sha)
            not in forgeproof_family_members.get((tenant_id, family_id), set())
        ):
            forgeproof_lineage_review_candidates.append((tenant_id, bundle_id))
            review_candidates.append((tenant_id, "forgeproof_bundle", bundle_id))
            continue
        if (tenant_id, family_id) in withdrawn:
            forgeproof_candidates.append(
                (tenant_id, bundle_id, proof_digest, family_id, "source_family_withdrawn")
            )
            continue
        binding_shape_valid = (
            payload.get("proof_schema_version") == PROOF_SCHEMA_VERSION
            and isinstance(source_ref, str)
            and bool(source_ref)
            and isinstance(source_sha, str)
            and len(source_sha) == 64
            and all(char in "0123456789abcdef" for char in source_sha)
            and isinstance(bindings, list)
            and len(bindings) == 2
            and all(isinstance(binding, dict) for binding in bindings)
            and {binding.get("purpose") for binding in bindings}
            == {"evaluation", "retention"}
            and all(
                binding.get("source_ref") == source_ref
                and binding.get("source_sha256") == source_sha
                and isinstance(binding.get("grant_id"), str)
                and bool(binding["grant_id"])
                for binding in bindings
            )
        )
        if not binding_shape_valid:
            forgeproof_lineage_review_candidates.append((tenant_id, bundle_id))
            review_candidates.append((tenant_id, "forgeproof_bundle", bundle_id))
            continue
        active_exact_grants = True
        withdrawn_exact_grant = False
        for binding in bindings:
            grant_id = binding["grant_id"]
            grant = purpose_grants.get((tenant_id, grant_id))
            if (
                grant is None
                or grant[0] != binding["purpose"]
                or grant[1] != source_ref
                or grant[2] != source_sha
            ):
                active_exact_grants = False
                break
            try:
                grant_expiry = datetime.fromisoformat(grant[3])
                if (
                    grant_expiry.tzinfo is None
                    or grant_expiry.utcoffset() is None
                    or grant_expiry.astimezone(timezone.utc) <= datetime.now(timezone.utc)
                ):
                    active_exact_grants = False
                    break
            except (TypeError, ValueError):
                active_exact_grants = False
                break
            if (tenant_id, grant_id) in withdrawn_purpose_grants:
                withdrawn_exact_grant = True
        if not active_exact_grants:
            forgeproof_lineage_review_candidates.append((tenant_id, bundle_id))
            review_candidates.append((tenant_id, "forgeproof_bundle", bundle_id))
            continue
        if withdrawn_exact_grant:
            forgeproof_candidates.append(
                (tenant_id, bundle_id, proof_digest, family_id, "purpose_grant_withdrawn")
            )

    for tenant_id, key, revision, document in vaultops_study_rows:
        study_id = key.removeprefix("blind-study-")
        if not isinstance(document, dict) or document.get("study_id") != study_id:
            review_candidates.append((tenant_id, "vaultops_study", key))
            continue
        vaultops_study_documents[(tenant_id, study_id)] = document
        vaultops_study_revisions[(tenant_id, study_id)] = revision
        protocol = document.get("protocol")
        family_id = protocol.get("cohort_ref") if isinstance(protocol, dict) else None
        family_valid = (
            isinstance(family_id, str) and bool(family_id.strip()) and len(family_id) <= 256
        )
        if not family_valid:
            review_candidates.append((tenant_id, "vaultops_study_lineage", study_id))
        purge_reason = None
        if family_valid and (tenant_id, family_id) in withdrawn:
            purge_reason = "source_family_withdrawn"
        consent_invalid = False
        source_bindings = document.get("source_bindings")
        bindings_valid = (
            isinstance(source_bindings, list)
            and len(source_bindings) == 2
            and all(
                isinstance(binding, dict)
                and set(binding) == {"source_ref", "source_sha256"}
                and isinstance(binding.get("source_ref"), str)
                and bool(binding["source_ref"])
                and isinstance(binding.get("source_sha256"), str)
                and len(binding["source_sha256"]) == 64
                and all(char in "0123456789abcdef" for char in binding["source_sha256"])
                for binding in source_bindings
            )
        )
        if purge_reason is None:
            if not bindings_valid:
                review_candidates.append((tenant_id, "vaultops_study_lineage", study_id))
                consent_invalid = True
            elif any(
                not active_exact_grant(tenant_id, purpose, binding["source_ref"], binding["source_sha256"])
                for binding in source_bindings
                for purpose in ("evaluation", "retention")
            ):
                consent_invalid = True
            if consent_invalid and purge_reason is None:
                purge_reason = "consent_invalid"
        deadline = document.get("retention_until")
        retention_expired = False
        try:
            expires_at = datetime.fromisoformat(deadline)
            if expires_at.tzinfo is None or expires_at.utcoffset() is None:
                raise ValueError("study deadline lacks timezone")
        except (TypeError, ValueError):
            review_candidates.append((tenant_id, "vaultops_study_retention", study_id))
        else:
            if expires_at.astimezone(timezone.utc) <= now:
                retention_expired = True
                if purge_reason is None:
                    purge_reason = "retention_expired"
        if purge_reason is not None:
            vaultops_study_candidates.append(
                (
                    tenant_id,
                    key,
                    revision,
                    study_id,
                    family_id if family_valid else "",
                    purge_reason,
                    retention_expired,
                    consent_invalid,
                )
            )

    withdrawn_studies = {
        (tenant_id, study_id): (family_id, purge_reason)
        for tenant_id, _key, _revision, study_id, family_id, purge_reason, *_flags
        in vaultops_study_candidates
    }
    for tenant_id, study_id, case_id, receipt_digest, payload in vaultops_receipt_rows:
        if (
            not isinstance(payload, dict)
            or payload.get("tenant_id") != tenant_id
            or payload.get("study_id") != study_id
            or payload.get("case_id") != case_id
            or hashlib.sha256(
                json.dumps(
                    payload,
                    sort_keys=True,
                    separators=(",", ":"),
                    ensure_ascii=False,
                ).encode("utf-8")
            ).hexdigest() != receipt_digest
        ):
            review_candidates.append((tenant_id, "vaultops_receipt", study_id + "/" + case_id))
            continue
        payload_family = payload.get("source_family_id") if isinstance(payload, dict) else None
        study_candidate = withdrawn_studies.get((tenant_id, study_id))
        _study_family, study_reason = study_candidate if study_candidate else (None, None)
        study = vaultops_study_documents.get((tenant_id, study_id))
        purge_reason = study_reason
        receipt_family_is_withdrawn = (
            isinstance(payload_family, str) and (tenant_id, payload_family) in withdrawn
        )
        if study is None:
            review_candidates.append((tenant_id, "vaultops_receipt", study_id + "/" + case_id))
            purge_reason = purge_reason or "consent_invalid"
        else:
            protocol = study.get("protocol")
            family_id = protocol.get("cohort_ref") if isinstance(protocol, dict) else None
            cases = study.get("cases")
            case = cases.get(case_id) if isinstance(cases, dict) else None
            study_row_revision = vaultops_study_revisions.get((tenant_id, study_id))
            if (
                not isinstance(family_id, str)
                or (tenant_id, family_id) not in registered
                or payload_family != family_id
                or payload.get("receipt_version") != "vaultops-adjudication.v1"
                or study_row_revision != study.get("sealed_revision")
                or payload.get("study_revision") != study_row_revision
                or payload.get("snapshot_sha256") != study.get("snapshot_sha256")
                or payload.get("retention_until") != study.get("retention_until")
                or not isinstance(case, dict)
                or payload.get("evidence_hash") != case.get("evidence_hash")
            ):
                review_candidates.append((tenant_id, "vaultops_receipt", study_id + "/" + case_id))
                purge_reason = purge_reason or "consent_invalid"
            grant_state = receipt_grant_state(tenant_id, payload, study)
            if grant_state is None:
                review_candidates.append((tenant_id, "vaultops_receipt", study_id + "/" + case_id))
                purge_reason = purge_reason or "consent_invalid"
            elif not grant_state:
                purge_reason = purge_reason or "consent_invalid"
        if receipt_family_is_withdrawn:
            purge_reason = "source_family_withdrawn"
        if purge_reason is not None:
            vaultops_receipt_candidates.append(
                (
                    tenant_id,
                    study_id,
                    case_id,
                    receipt_digest,
                    payload_family if isinstance(payload_family, str) else "",
                    (
                        payload.get("receipt_version", "")
                        if isinstance(payload, dict)
                        and isinstance(payload.get("receipt_version", ""), str)
                        else ""
                    ),
                    purge_reason,
                )
            )

    for tenant_id, study_id, case_id, receipt_digest, payload in vaultops_outcome_rows:
        if (
            not isinstance(payload, dict)
            or payload.get("tenant_id") != tenant_id
            or payload.get("study_id") != study_id
            or payload.get("case_id") != case_id
            or hashlib.sha256(
                json.dumps(
                    payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False
                ).encode("utf-8")
            ).hexdigest() != receipt_digest
        ):
            review_candidates.append(
                (tenant_id, "vaultops_finance_outcome", study_id + "/" + case_id)
            )
            continue
        payload_family = payload.get("source_family_id")
        study_candidate = withdrawn_studies.get((tenant_id, study_id))
        _study_family, study_reason = study_candidate if study_candidate else (None, None)
        study = vaultops_study_documents.get((tenant_id, study_id))
        purge_reason = study_reason
        if study is None:
            review_candidates.append(
                (tenant_id, "vaultops_finance_outcome", study_id + "/" + case_id)
            )
            purge_reason = purge_reason or "consent_invalid"
        else:
            protocol = study.get("protocol")
            family_id = protocol.get("cohort_ref") if isinstance(protocol, dict) else None
            cases = study.get("cases")
            case = cases.get(case_id) if isinstance(cases, dict) else None
            study_row_revision = vaultops_study_revisions.get((tenant_id, study_id))
            if (
                not isinstance(family_id, str)
                or (tenant_id, family_id) not in registered
                or payload_family != family_id
                or payload.get("receipt_version") != "vaultops-finance-outcome.v1"
                or study_row_revision != study.get("sealed_revision")
                or payload.get("study_revision") != study_row_revision
                or payload.get("snapshot_sha256") != study.get("snapshot_sha256")
                or payload.get("retention_until") != study.get("retention_until")
                or not isinstance(case, dict)
                or payload.get("case_evidence_sha256") != case.get("evidence_hash")
            ):
                review_candidates.append(
                    (tenant_id, "vaultops_finance_outcome", study_id + "/" + case_id)
                )
                purge_reason = purge_reason or "consent_invalid"
            grant_state = receipt_grant_state(tenant_id, payload, study)
            if grant_state is None:
                review_candidates.append(
                    (tenant_id, "vaultops_finance_outcome", study_id + "/" + case_id)
                )
                purge_reason = purge_reason or "consent_invalid"
            elif not grant_state:
                purge_reason = purge_reason or "consent_invalid"
        if isinstance(payload_family, str) and (tenant_id, payload_family) in withdrawn:
            purge_reason = "source_family_withdrawn"
        if purge_reason is not None:
            vaultops_outcome_candidates.append(
                (
                    tenant_id,
                    study_id,
                    case_id,
                    receipt_digest,
                    payload_family if isinstance(payload_family, str) else "",
                    payload.get("receipt_version", "")
                    if isinstance(payload.get("receipt_version", ""), str)
                    else "",
                    purge_reason,
                )
            )

    for tenant_id, cycle_id, family_id, payload_json, retention_until in closed_loop_rows:
        if not isinstance(family_id, str) or not family_id.strip():
            closed_loop_unbound_candidates.append((tenant_id, cycle_id))
            closed_loop_lineage_review_candidates.append((tenant_id, cycle_id))
            review_candidates.append((tenant_id, "closed_loop_cycle", cycle_id))
            continue
        if len(family_id) > 256:
            closed_loop_lineage_review_candidates.append((tenant_id, cycle_id))
            review_candidates.append((tenant_id, "closed_loop_cycle", cycle_id))
            continue
        try:
            payload = json.loads(payload_json)
        except (TypeError, json.JSONDecodeError):
            closed_loop_lineage_review_candidates.append((tenant_id, cycle_id))
            review_candidates.append((tenant_id, "closed_loop_cycle", cycle_id))
            continue
        if not isinstance(payload, dict) or payload.get("source_family_id") != family_id:
            closed_loop_lineage_review_candidates.append((tenant_id, cycle_id))
            review_candidates.append((tenant_id, "closed_loop_cycle", cycle_id))
            continue
        payload_sources = payload.get("source_bindings")
        if (
            not isinstance(payload_sources, list)
            or len(payload_sources) != 2
            or any(
                not isinstance(source, dict)
                or set(source) != {"source_ref", "source_sha256"}
                or not isinstance(source.get("source_ref"), str)
                or not source["source_ref"]
                or not isinstance(source.get("source_sha256"), str)
                or len(source["source_sha256"]) != 64
                or any(char not in "0123456789abcdef" for char in source["source_sha256"])
                for source in payload_sources
            )
            or family_members.get((tenant_id, family_id), set())
            != {
                (source.get("source_ref"), source.get("source_sha256"))
                for source in payload_sources
                if isinstance(source, dict)
            }
        ):
            closed_loop_lineage_review_candidates.append((tenant_id, cycle_id))
            review_candidates.append((tenant_id, "closed_loop_cycle", cycle_id))
            continue
        if (tenant_id, family_id) not in registered:
            closed_loop_lineage_review_candidates.append((tenant_id, cycle_id))
            review_candidates.append((tenant_id, "closed_loop_cycle", cycle_id))
            continue
        grant_state = closed_loop_grant_state(tenant_id, payload)
        if grant_state is None:
            closed_loop_lineage_review_candidates.append((tenant_id, cycle_id))
            review_candidates.append((tenant_id, "closed_loop_cycle", cycle_id))
            continue
        if grant_state is False or (tenant_id, family_id) in withdrawn:
            closed_loop_candidates.append(
                (
                    tenant_id,
                    cycle_id,
                    family_id,
                    hashlib.sha256(payload_json.encode("utf-8")).hexdigest(),
                    retention_until,
                    payload_json,
                )
            )

    if apply and review_candidates:
        raise RuntimeError(
            "restore quarantine found artifacts with unresolved source-family lineage; "
            "keep application access closed"
        )

    quarantined_trajectory_ids: dict[str, set[str]] = {}
    quarantined_split_ids: dict[str, set[str]] = {}
    quarantined_receipt_ids: dict[str, set[str]] = {}
    quarantined_citedesk_ids: dict[str, set[str]] = {}
    quarantined_forgeproof_ids: dict[str, set[str]] = {}
    quarantined_vaultops_study_keys: dict[str, set[str]] = {}
    quarantined_vaultops_receipt_keys: dict[str, set[tuple[str, str]]] = {}
    quarantined_vaultops_outcome_keys: dict[str, set[tuple[str, str]]] = {}
    quarantined_closed_loop_ids: dict[str, set[str]] = {}
    quarantined_closed_loop_intents: dict[str, set[str]] = {}
    if apply:
        from packages.plane3_flywheel.artifact_tombstones import tombstone_digest

        purged_at = datetime.now(timezone.utc).isoformat()
        with _connect_pg(admin_url, database) as connection:
            for tenant_id, trajectory_id, previous_digest in manifest_candidates:
                result = connection.execute(
                    "UPDATE trajectory_manifests SET manifest_json = '{}'::json, "
                    "manifest_sha256 = %s, purged_at = %s WHERE tenant_id = %s "
                    "AND trajectory_id = %s AND manifest_sha256 = %s AND purged_at IS NULL",
                    (
                        tombstone_digest("trajectory", tenant_id, trajectory_id, purged_at),
                        purged_at,
                        tenant_id,
                        trajectory_id,
                        previous_digest,
                    ),
                )
                if result.rowcount != 1:
                    raise RuntimeError("restore quarantine lost a trajectory manifest race")
                quarantined_trajectory_ids.setdefault(tenant_id, set()).add(trajectory_id)
            for tenant_id, split_id, previous_digest in split_candidates:
                result = connection.execute(
                    "UPDATE trajectory_splits SET split_json = '{}'::json, "
                    "manifest_sha256 = %s, purged_at = %s WHERE tenant_id = %s "
                    "AND split_id = %s AND manifest_sha256 = %s AND purged_at IS NULL",
                    (
                        tombstone_digest("split", tenant_id, split_id, purged_at),
                        purged_at,
                        tenant_id,
                        split_id,
                        previous_digest,
                    ),
                )
                if result.rowcount != 1:
                    raise RuntimeError("restore quarantine lost a grouped split race")
                quarantined_split_ids.setdefault(tenant_id, set()).add(split_id)
            for tenant_id, trajectory_id, receipt_id, receipt_digest in receipt_candidates:
                result = connection.execute(
                    "DELETE FROM trajectory_integrity_receipts WHERE tenant_id = %s "
                    "AND trajectory_id = %s AND receipt_id = %s AND receipt_sha256 = %s",
                    (tenant_id, trajectory_id, receipt_id, receipt_digest),
                )
                if result.rowcount != 1:
                    raise RuntimeError("restore quarantine lost an integrity receipt race")
                quarantined_receipt_ids.setdefault(tenant_id, set()).add(receipt_id)
            for (
                tenant_id, evidence_id, family_id, receipt_digest,
                authorization_digest, schema_version, purge_reason,
                evaluation_grant_id, retention_grant_id, retention_until,
            ) in citedesk_candidates:
                result = connection.execute(
                    "UPDATE citedesk_evidence SET payload_ciphertext = NULL, "
                    "purged_at = %s, purged_reason = %s "
                    "WHERE tenant_id = %s AND evidence_id = %s "
                    "AND source_family_id = %s AND receipt_sha256 = %s "
                    "AND authorization_sha256 IS NOT DISTINCT FROM %s "
                    "AND schema_version = %s AND evaluation_grant_id = %s "
                    "AND retention_grant_id = %s AND retention_until = %s "
                    "AND payload_ciphertext IS NOT NULL AND purged_at IS NULL",
                    (
                        purged_at,
                        purge_reason,
                        tenant_id,
                        evidence_id,
                        family_id,
                        receipt_digest,
                        authorization_digest,
                        schema_version,
                        evaluation_grant_id,
                        retention_grant_id,
                        retention_until,
                    ),
                )
                if result.rowcount != 1:
                    raise RuntimeError("restore quarantine lost a CiteDesk evidence race")
                quarantined_citedesk_ids.setdefault(tenant_id, set()).add(evidence_id)
            for tenant_id, receipt_ids in quarantined_receipt_ids.items():
                found = connection.execute(
                    "SELECT receipt_id FROM trajectory_integrity_receipt_tombstones "
                    "WHERE tenant_id = %s AND receipt_id = ANY(%s)",
                    (tenant_id, sorted(receipt_ids)),
                ).fetchall()
                if {row[0] for row in found} != receipt_ids:
                    raise RuntimeError("restore quarantine left missing integrity receipt tombstones")
            for tenant_id, evidence_ids in quarantined_citedesk_ids.items():
                remaining = connection.execute(
                    "SELECT evidence_id FROM citedesk_evidence WHERE tenant_id = %s "
                    "AND evidence_id = ANY(%s) AND payload_ciphertext IS NOT NULL",
                    (tenant_id, sorted(evidence_ids)),
                ).fetchall()
                if remaining:
                    raise RuntimeError("restore quarantine left CiteDesk evidence payloads")
            for tenant_id, bundle_id, proof_digest, family_id, _purge_reason in forgeproof_candidates:
                result = connection.execute(
                    "DELETE FROM forgeproof_bundles WHERE tenant_id = %s "
                    "AND bundle_id = %s AND proof_sha256 = %s "
                    "AND payload_json::jsonb->>'source_family_id' = %s",
                    (tenant_id, bundle_id, proof_digest, family_id),
                )
                if result.rowcount != 1:
                    raise RuntimeError("restore quarantine lost a ForgeProof bundle race")
                quarantined_forgeproof_ids.setdefault(tenant_id, set()).add(bundle_id)
            for tenant_id, bundle_ids in quarantined_forgeproof_ids.items():
                found = connection.execute(
                    "SELECT bundle_id, proof_sha256, source_family_id, purge_reason "
                    "FROM forgeproof_bundle_tombstones WHERE tenant_id = %s "
                    "AND bundle_id = ANY(%s)",
                    (tenant_id, sorted(bundle_ids)),
                ).fetchall()
                expected = {
                    (bundle_id, proof_digest, family_id, purge_reason)
                    for candidate_tenant, bundle_id, proof_digest, family_id, purge_reason
                    in forgeproof_candidates
                    if candidate_tenant == tenant_id
                }
                if set(found) != expected:
                    raise RuntimeError("restore quarantine left missing ForgeProof family tombstones")
            for tenant_id, study_id, case_id, receipt_digest, family_id, version, purge_reason in vaultops_receipt_candidates:
                connection.execute(
                    "INSERT INTO vaultops_adjudication_tombstones "
                    "(tenant_id, study_id, case_id, receipt_sha256, source_family_id, "
                    "receipt_version, purge_reason, purged_at) "
                    "VALUES (%s, %s, %s, %s, %s, %s, %s, %s) "
                    "ON CONFLICT (tenant_id, study_id, case_id) DO NOTHING",
                    (
                        tenant_id,
                        study_id,
                        case_id,
                        receipt_digest,
                        family_id,
                        version,
                        purge_reason,
                        purged_at,
                    ),
                )
                deleted = connection.execute(
                    "DELETE FROM vaultops_adjudication_receipts WHERE tenant_id = %s "
                    "AND study_id = %s AND case_id = %s AND receipt_sha256 = %s",
                    (tenant_id, study_id, case_id, receipt_digest),
                )
                if deleted.rowcount != 1:
                    raise RuntimeError("restore quarantine lost a VaultOps receipt race")
                quarantined_vaultops_receipt_keys.setdefault(tenant_id, set()).add(
                    (study_id, case_id)
                )
            for candidate in vaultops_receipt_candidates:
                tenant_id, study_id, case_id, receipt_digest, family_id, version, purge_reason = candidate
                tombstone = connection.execute(
                    "SELECT receipt_sha256, source_family_id, receipt_version, purge_reason "
                    "FROM vaultops_adjudication_tombstones WHERE tenant_id = %s "
                    "AND study_id = %s AND case_id = %s",
                    (tenant_id, study_id, case_id),
                ).fetchone()
                if tombstone != (
                    receipt_digest,
                    family_id,
                    version,
                    purge_reason,
                ):
                    raise RuntimeError("restore quarantine left missing VaultOps receipt tombstones")
            for tenant_id, study_id, case_id, receipt_digest, family_id, version, purge_reason in vaultops_outcome_candidates:
                connection.execute(
                    "INSERT INTO vaultops_finance_outcome_tombstones "
                    "(tenant_id, study_id, case_id, receipt_sha256, source_family_id, "
                    "receipt_version, purge_reason, purged_at) "
                    "VALUES (%s, %s, %s, %s, %s, %s, %s, %s) "
                    "ON CONFLICT (tenant_id, study_id, case_id) DO NOTHING",
                    (
                        tenant_id,
                        study_id,
                        case_id,
                        receipt_digest,
                        family_id,
                        version,
                        purge_reason,
                        purged_at,
                    ),
                )
                deleted = connection.execute(
                    "DELETE FROM vaultops_finance_outcome_receipts WHERE tenant_id = %s "
                    "AND study_id = %s AND case_id = %s AND receipt_sha256 = %s",
                    (tenant_id, study_id, case_id, receipt_digest),
                )
                if deleted.rowcount != 1:
                    raise RuntimeError("restore quarantine lost a VaultOps finance outcome race")
                quarantined_vaultops_outcome_keys.setdefault(tenant_id, set()).add(
                    (study_id, case_id)
                )
            for candidate in vaultops_outcome_candidates:
                tenant_id, study_id, case_id, receipt_digest, family_id, version, purge_reason = candidate
                tombstone = connection.execute(
                    "SELECT receipt_sha256, source_family_id, receipt_version, purge_reason "
                    "FROM vaultops_finance_outcome_tombstones WHERE tenant_id = %s "
                    "AND study_id = %s AND case_id = %s",
                    (tenant_id, study_id, case_id),
                ).fetchone()
                if tombstone != (
                    receipt_digest,
                    family_id,
                    version,
                    purge_reason,
                ):
                    raise RuntimeError(
                        "restore quarantine left missing VaultOps finance outcome tombstones"
                    )
            for tenant_id, key, revision, study_id, _family_id, _purge_reason, *_flags in vaultops_study_candidates:
                deleted = connection.execute(
                    "DELETE FROM run_journal WHERE tenant = %s AND id = %s "
                    "AND revision = %s",
                    (tenant_id, key, revision),
                )
                if deleted.rowcount != 1:
                    raise RuntimeError("restore quarantine lost a VaultOps study race")
                quarantined_vaultops_study_keys.setdefault(tenant_id, set()).add(key)
            for tenant_id, keys in quarantined_vaultops_study_keys.items():
                remaining = connection.execute(
                    "SELECT id FROM run_journal WHERE tenant = %s AND id = ANY(%s)",
                    (tenant_id, sorted(keys)),
                ).fetchall()
                if remaining:
                    raise RuntimeError("restore quarantine left withdrawn VaultOps studies")
            for (
                tenant_id,
                cycle_id,
                family_id,
                payload_digest,
                previous_deadline,
                payload_json,
            ) in closed_loop_candidates:
                connection.execute(
                    "INSERT INTO product_artifact_tombstones "
                    "(tenant_id, artifact_kind, artifact_id, payload_sha256, purged_at) "
                    "VALUES (%s, 'closed_loop_cycles', %s, %s, %s)",
                    (tenant_id, cycle_id, payload_digest, purged_at),
                )
                deleted = connection.execute(
                    "DELETE FROM closed_loop_cycles WHERE tenant_id = %s AND cycle_id = %s "
                    "AND source_family_id = %s AND payload_json = %s "
                    "AND retention_until IS NOT DISTINCT FROM %s",
                    (tenant_id, cycle_id, family_id, payload_json, previous_deadline),
                )
                if deleted.rowcount != 1:
                    raise RuntimeError("restore quarantine lost a Closed-Loop cycle delete race")
                quarantined_closed_loop_ids.setdefault(tenant_id, set()).add(cycle_id)
            for tenant_id, cycle_ids in quarantined_closed_loop_ids.items():
                tombstones = connection.execute(
                    "SELECT artifact_id, payload_sha256 FROM product_artifact_tombstones "
                    "WHERE tenant_id = %s AND artifact_kind = 'closed_loop_cycles' "
                    "AND artifact_id = ANY(%s)",
                    (tenant_id, sorted(cycle_ids)),
                ).fetchall()
                expected = {
                    (cycle_id, payload_digest)
                    for candidate_tenant, cycle_id, _family_id, payload_digest, _deadline, _payload
                    in closed_loop_candidates
                    if candidate_tenant == tenant_id
                }
                if set(tombstones) != expected:
                    raise RuntimeError(
                        "restore quarantine left missing Closed-Loop cycle tombstones"
                    )
                remaining = connection.execute(
                    "SELECT cycle_id FROM closed_loop_cycles WHERE tenant_id = %s "
                    "AND cycle_id = ANY(%s)",
                    (tenant_id, sorted(cycle_ids)),
                ).fetchall()
                if remaining:
                    raise RuntimeError("restore quarantine left withdrawn Closed-Loop cycles")
            for status, candidates in (
                ("grant_revoked", intent_grant_revoked_candidates),
                ("review_required", intent_review_candidates),
            ):
                for tenant_id, cycle_id in candidates:
                    updated = connection.execute(
                        "UPDATE closed_loop_execution_intents SET status = %s, updated_at = %s "
                        "WHERE tenant_id = %s AND cycle_id = %s AND status = 'dispatching'",
                        (status, purged_at, tenant_id, cycle_id),
                    )
                    if updated.rowcount != 1:
                        raise RuntimeError(
                            "restore quarantine lost a Closed-Loop execution intent race"
                        )
                    quarantined_closed_loop_intents.setdefault(tenant_id, set()).add(cycle_id)
            remaining_intents = connection.execute(
                "SELECT tenant_id, cycle_id FROM closed_loop_execution_intents "
                "WHERE status = 'dispatching'"
                + (" AND tenant_id = ANY(%s)" if selected_tenants else ""),
                (selected_tenants,) if selected_tenants else None,
            ).fetchall()
            if remaining_intents:
                raise RuntimeError(
                    "restore quarantine left ambiguous Closed-Loop execution intents"
                )
            connection.commit()

    outcome_tenants = selected_tenants
    if outcome_tenants is None:
        with _connect_pg(admin_url, database) as connection:
            outcome_tenants = [row[0] for row in connection.execute(
                "SELECT DISTINCT tenant_id FROM closed_loop_intent_outcome_events ORDER BY tenant_id"
            ).fetchall()]
    outcome_evidence_reports = _purge_restored_closed_loop_outcome_evidence(
        admin_url, database, outcome_tenants, apply=apply
    )

    affected_digest = hashlib.sha256(
        json.dumps(sorted(affected), separators=(",", ":")).encode()
    ).hexdigest()
    legacy_citedesk_candidates = [
        candidate for candidate in citedesk_candidates
        if candidate[6] == "legacy_snapshot_unbound"
    ]
    review_digest = hashlib.sha256(
        json.dumps(sorted(review_candidates), separators=(",", ":")).encode()
    ).hexdigest()
    return {
        "split_count_checked": active_split_count,
        "trajectory_count_checked": active_manifest_count,
        "withdrawn_family_count": len(withdrawn),
        "withdrawn_family_split_count": len(affected),
        "withdrawn_family_split_ids_sha256": affected_digest,
        "trajectory_manifests_purged": sum(map(len, quarantined_trajectory_ids.values())),
        "trajectory_manifest_candidates": len(manifest_candidates),
        "integrity_receipts_purged": sum(map(len, quarantined_receipt_ids.values())),
        "integrity_receipt_candidates": len(receipt_candidates),
        "citedesk_evidence_purged": sum(map(len, quarantined_citedesk_ids.values())),
        "citedesk_evidence_candidates": len(citedesk_candidates),
        "citedesk_evidence_candidate_ids_sha256": hashlib.sha256(
            json.dumps(
                sorted((tenant, evidence_id) for tenant, evidence_id, *_ in citedesk_candidates),
                separators=(",", ":"),
            ).encode()
        ).hexdigest(),
        "citedesk_evidence_candidate_reasons": {
            reason: sum(1 for candidate in citedesk_candidates if candidate[6] == reason)
            for reason in sorted({candidate[6] for candidate in citedesk_candidates})
        },
        "citedesk_evidence_legacy_unbound_candidates": len(legacy_citedesk_candidates),
        "citedesk_evidence_legacy_unbound_candidate_ids_sha256": hashlib.sha256(
            json.dumps(
                sorted((tenant, evidence_id) for tenant, evidence_id, *_ in legacy_citedesk_candidates),
                separators=(",", ":"),
            ).encode()
        ).hexdigest(),
        "forgeproof_bundles_purged": sum(map(len, quarantined_forgeproof_ids.values())),
        "forgeproof_bundle_candidates": len(forgeproof_candidates),
        "forgeproof_bundle_candidate_ids_sha256": hashlib.sha256(
            json.dumps(
                sorted((tenant, bundle_id) for tenant, bundle_id, *_ in forgeproof_candidates),
                separators=(",", ":"),
            ).encode()
        ).hexdigest(),
        "forgeproof_lineage_review_candidate_count": len(
            forgeproof_lineage_review_candidates
        ),
        "forgeproof_lineage_review_candidate_ids_sha256": hashlib.sha256(
            json.dumps(
                sorted(forgeproof_lineage_review_candidates), separators=(",", ":")
            ).encode()
        ).hexdigest(),
        "vaultops_studies_purged": sum(map(len, quarantined_vaultops_study_keys.values())),
        "vaultops_study_candidates": len(vaultops_study_candidates),
        "vaultops_study_retention_expired_candidates": sum(
            1 for candidate in vaultops_study_candidates if candidate[6]
        ),
        "vaultops_study_consent_invalid_candidates": sum(
            1 for candidate in vaultops_study_candidates if candidate[7]
        ),
        "vaultops_study_candidate_ids_sha256": hashlib.sha256(
            json.dumps(
                sorted((tenant, key) for tenant, key, *_ in vaultops_study_candidates),
                separators=(",", ":"),
            ).encode()
        ).hexdigest(),
        "vaultops_receipts_purged": sum(
            map(len, quarantined_vaultops_receipt_keys.values())
        ),
        "vaultops_receipt_candidates": len(vaultops_receipt_candidates),
        "vaultops_receipt_candidate_ids_sha256": hashlib.sha256(
            json.dumps(
                sorted(
                    (tenant, study_id, case_id)
                    for tenant, study_id, case_id, *_ in vaultops_receipt_candidates
                ),
                separators=(",", ":"),
            ).encode()
        ).hexdigest(),
        "vaultops_finance_outcome_receipts_purged": sum(
            map(len, quarantined_vaultops_outcome_keys.values())
        ),
        "vaultops_finance_outcome_candidates": len(vaultops_outcome_candidates),
        "vaultops_finance_outcome_candidate_ids_sha256": hashlib.sha256(
            json.dumps(
                sorted(
                    (tenant, study_id, case_id)
                    for tenant, study_id, case_id, *_ in vaultops_outcome_candidates
                ),
                separators=(",", ":"),
            ).encode()
        ).hexdigest(),
        "closed_loop_cycles_purged": sum(map(len, quarantined_closed_loop_ids.values())),
        "closed_loop_execution_intents_quarantined": sum(
            map(len, quarantined_closed_loop_intents.values())
        ),
        "closed_loop_outcome_events_purged": sum(
            report.get("purged_events", 0) for report in outcome_evidence_reports
        ),
        "closed_loop_outcome_event_candidate_groups": sum(
            report.get("candidate_groups", 0) for report in outcome_evidence_reports
        ),
        "closed_loop_outcome_event_review_groups": sum(
            report.get("lineage_review_groups", 0) for report in outcome_evidence_reports
        ),
        "quarantined_closed_loop_intent_ids": quarantined_closed_loop_intents,
        "closed_loop_execution_intent_review_candidates": len(intent_review_candidates),
        "closed_loop_execution_intent_review_ids_sha256": hashlib.sha256(
            json.dumps(sorted(intent_review_candidates), separators=(",", ":")).encode()
        ).hexdigest(),
        "closed_loop_execution_intent_revoked_candidates": len(
            intent_grant_revoked_candidates
        ),
        "closed_loop_execution_intent_revoked_ids_sha256": hashlib.sha256(
            json.dumps(sorted(intent_grant_revoked_candidates), separators=(",", ":")).encode()
        ).hexdigest(),
        "closed_loop_cycle_candidates": len(closed_loop_candidates),
        "closed_loop_cycle_candidate_ids_sha256": hashlib.sha256(
            json.dumps(
                sorted((tenant, cycle_id) for tenant, cycle_id, *_ in closed_loop_candidates),
                separators=(",", ":"),
            ).encode()
        ).hexdigest(),
        "closed_loop_unbound_candidate_count": len(closed_loop_unbound_candidates),
        "closed_loop_unbound_candidate_ids_sha256": hashlib.sha256(
            json.dumps(sorted(closed_loop_unbound_candidates), separators=(",", ":")).encode()
        ).hexdigest(),
        "closed_loop_lineage_review_candidate_count": len(
            closed_loop_lineage_review_candidates
        ),
        "closed_loop_lineage_review_candidate_ids_sha256": hashlib.sha256(
            json.dumps(
                sorted(closed_loop_lineage_review_candidates), separators=(",", ":")
            ).encode()
        ).hexdigest(),
        "grouped_splits_purged": sum(map(len, quarantined_split_ids.values())),
        "lineage_review_candidate_count": len(review_candidates),
        "lineage_review_candidate_ids_sha256": review_digest,
        "status": (
            "review_required"
            if review_candidates or intent_review_candidates or any(
                report.get("lineage_review_groups", 0)
                or report.get("invalid_or_missing_timestamps", 0)
                for report in outcome_evidence_reports
            )
            else "purged"
            if apply
            and (
                (
                    len(quarantined_trajectory_ids)
                    + len(quarantined_split_ids)
                    + len(quarantined_receipt_ids)
                    + len(quarantined_citedesk_ids)
                    + len(quarantined_forgeproof_ids)
                    + len(quarantined_vaultops_study_keys)
                    + len(quarantined_vaultops_receipt_keys)
                    + len(quarantined_vaultops_outcome_keys)
                    + len(quarantined_closed_loop_ids)
                    + len(quarantined_closed_loop_intents)
                ) > 0
                or sum(report.get("purged_events", 0) for report in outcome_evidence_reports) > 0
            )
            else "clean"
            if apply
            else "dry_run_complete"
        ),
        "invalidated_on_read": bool(not apply and affected),
        "quarantined_trajectory_ids": quarantined_trajectory_ids,
        "quarantined_split_ids": quarantined_split_ids,
        "quarantined_integrity_receipt_ids": quarantined_receipt_ids,
        "quarantined_citedesk_ids": quarantined_citedesk_ids,
        "quarantined_forgeproof_ids": quarantined_forgeproof_ids,
        "quarantined_vaultops_study_keys": quarantined_vaultops_study_keys,
        "quarantined_vaultops_receipt_keys": quarantined_vaultops_receipt_keys,
        "quarantined_vaultops_outcome_keys": quarantined_vaultops_outcome_keys,
        "quarantined_closed_loop_intent_ids": quarantined_closed_loop_intents,
    }


def _purge_restored_closed_loop_outcome_evidence(
    admin_url: str, database: str, tenant_ids: list[str], *, apply: bool
) -> list[dict]:
    """Reconcile withdrawn/expired outcome attestations before restore access release."""
    if not tenant_ids:
        return []
    from sqlalchemy.ext.asyncio import create_async_engine

    from packages.plane3_flywheel.retention import purge_closed_loop_outcome_evidence

    url = make_url(admin_url).set(drivername="postgresql+asyncpg", database=database)
    engine = create_async_engine(url)

    async def purge_all():
        reports = []
        try:
            for tenant_id in sorted(set(tenant_ids)):
                reports.append(await purge_closed_loop_outcome_evidence(
                    engine,
                    tenant_id,
                    retention_days=None,
                    apply=apply,
                ))
        finally:
            await engine.dispose()
        return reports

    return asyncio.run(purge_all())


class _RollbackProbe(Exception):
    """Abort a successful scratch-only write after proving tenant write access."""


def _lock_source_tables(connection, tables) -> None:
    from psycopg import sql

    for table_name, _, _, _ in tables:
        connection.execute(
            sql.SQL("LOCK TABLE {} IN ACCESS SHARE MODE").format(
                sql.Identifier("public", table_name)
            )
        )


def _export_snapshot(connection) -> str:
    connection.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ")
    return connection.execute("SELECT pg_export_snapshot()").fetchone()[0]


def run(args: list[str], env: dict[str, str], *, stdout: object = None) -> None:
    subprocess.run(args, env=env, stdout=stdout, check=True)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-url", required=True, help="URL for the database to back up")
    parser.add_argument("--admin-url", required=True, help="URL with CREATEDB and DROP DATABASE rights")
    parser.add_argument(
        "--application-url", required=True,
        help="Restricted runtime-role URL for the source database",
    )
    parser.add_argument(
        "--tenant", action="append", required=True,
        help="Tenant to verify; supply at least two synthetic tenants",
    )
    parser.add_argument("--output", required=True, type=Path, help="New custom-format archive path")
    parser.add_argument(
        "--manifest-out",
        type=Path,
        help="Optional new mode-0600 restore manifest path outside this repository",
    )
    args = parser.parse_args()

    source = make_url(args.source_url)
    admin = make_url(args.admin_url)
    application = make_url(args.application_url)
    if any(url.get_backend_name() != "postgresql" for url in (source, admin, application)):
        parser.error("all URLs must use a PostgreSQL scheme")
    if not source.database or not admin.database or not application.database:
        parser.error("all URLs must include an explicit database name")
    if (source.host, source.port) != (admin.host, admin.port):
        parser.error("source and admin URLs must point to the same cluster")
    if (source.host, source.port) != (application.host, application.port):
        parser.error("source and application URLs must point to the same cluster")
    if source.database != admin.database or source.database != application.database:
        parser.error("all URLs must initially point to the same source database")
    tenants = list(dict.fromkeys(args.tenant))
    if len(tenants) < 2 or any(not tenant.strip() for tenant in tenants):
        parser.error("supply at least two distinct, non-empty tenant IDs")
    if application.username == source.username or application.username == admin.username:
        parser.error("application URL must use a distinct restricted runtime role")
    repository_root = Path(__file__).resolve().parents[1]
    output_path = args.output.expanduser().resolve()
    try:
        output_path.relative_to(repository_root)
    except ValueError:
        pass
    else:
        parser.error("--output must be outside the repository")
    if not output_path.parent.exists() or output_path.exists():
        parser.error("output parent must exist and output file must not already exist")
    manifest_path = None
    if args.manifest_out is not None:
        manifest_path = args.manifest_out.expanduser().resolve()
        try:
            manifest_path.relative_to(repository_root)
        except ValueError:
            pass
        else:
            parser.error("--manifest-out must be outside the repository")
        if manifest_path == output_path:
            parser.error("--manifest-out must differ from --output")
        if not manifest_path.parent.is_dir() or manifest_path.exists():
            parser.error("manifest parent must exist and manifest file must not already exist")
    missing = [tool for tool in ("pg_dump", "pg_restore", "createdb", "dropdb") if shutil.which(tool) is None]
    if missing:
        parser.error(f"PostgreSQL client tools are missing: {', '.join(missing)}")

    tables = _tenant_tables()
    expected_heads = _migration_heads()
    scratch = f"restore_verify_{uuid.uuid4().hex[:16]}"
    source_env, admin_env = pg_env(args.source_url), pg_env(args.admin_url)
    backup_complete = False
    scratch_may_exist = False
    started = time.monotonic()
    try:
        import psycopg

        # Keep one exported source snapshot across both fingerprints and pg_dump.
        # Access-share locks prevent schema changes without pausing row writes.
        with _connect_pg(args.source_url) as source_guard:
            source_snapshot = _export_snapshot(source_guard)
            _lock_source_tables(source_guard, tables)
            source_revision = _verify_schema(source_guard, expected_heads)
            _verify_runtime_role(source_guard, args.application_url, tables)
            with args.output.open("xb") as archive:
                os.chmod(args.output, 0o600)
                run(
                    [
                        "pg_dump", "--format=custom", "--no-owner",
                        "--snapshot", source_snapshot, *pg_args(args.source_url),
                    ],
                    source_env,
                    stdout=archive,
                )
            backup_complete = True
            # A connection failure can obscure whether createdb reached the server.
            # Attempt cleanup after any create attempt, even if its client exits nonzero.
            scratch_may_exist = True
            run(
                ["createdb", *pg_connection_args(args.admin_url), "--maintenance-db=postgres", scratch],
                admin_env,
            )
            _quarantine_scratch_access(
                args.admin_url, scratch, application.username, release=False
            )
            run(
                ["pg_restore", "--exit-on-error", "--no-owner", "--no-acl", *pg_args(args.admin_url, scratch), str(args.output)],
                admin_env,
            )
            # pg_restore must not inherit source-database CONNECT grants.
            _quarantine_scratch_access(
                args.admin_url, scratch, application.username, release=False
            )
            run(["pg_restore", "--list", str(args.output)], admin_env, stdout=subprocess.DEVNULL)

            scratch_admin_url = _connection_url(args.admin_url, scratch)
            with _connect_pg(args.admin_url, scratch) as restored_admin:
                restored_revision = _verify_schema(restored_admin, expected_heads)
                if restored_revision != source_revision:
                    raise RuntimeError("restored migration revision differs from the source")
                _verify_runtime_role(restored_admin, args.application_url, tables)

            quarantine_report = _purge_restored_training_jobs(
                args.admin_url, scratch
            )
            family_quarantine = _verify_restored_source_family_split_quarantine(
                args.admin_url, scratch, tenant_ids=tenants, apply=True
            )
            quarantine_report.update(family_quarantine)
            purpose_use_quarantine = _purge_restored_purpose_use_receipts(
                args.admin_url, scratch, tenant_ids=tenants, apply=True
            )
            quarantine_report.update(purpose_use_quarantine)
            quarantine_report["purpose_use_receipts_purged"] = purpose_use_quarantine[
                "purged"
            ]
            tito_quarantine = _purge_restored_tito_payloads(
                args.admin_url, scratch, tenant_ids=tenants, apply=True
            )
            quarantine_report["tito_payload_quarantine"] = tito_quarantine
            purpose_run_quarantine = _purge_restored_purpose_bound_runs(
                args.admin_url, scratch, tenant_ids=tenants, apply=True
            )
            quarantine_report.update(purpose_run_quarantine)
            product_artifact_quarantine = _purge_restored_expired_product_artifacts(
                args.admin_url, scratch, tenant_ids=tenants, apply=True
            )
            quarantine_report.update(product_artifact_quarantine)
            lifecycle_report = _verify_restored_training_lifecycle(
                args.admin_url, scratch
            )
            quarantine_report["jobs_checked"] = lifecycle_report["jobs_checked"]
            expected_state = _tenant_fingerprint(
                args.application_url,
                tenants,
                tables,
                source_snapshot,
                quarantined_job_ids=quarantine_report["quarantined_job_ids"],
                quarantined_release_ids=quarantine_report["quarantined_release_ids"],
                quarantined_invalidation_keys=quarantine_report[
                    "quarantined_invalidation_keys"
                ],
                quarantined_trajectory_ids=quarantine_report.get(
                    "quarantined_trajectory_ids", {}
                ),
                quarantined_split_ids=quarantine_report.get(
                    "quarantined_split_ids", {}
                ),
                quarantined_integrity_receipt_ids=quarantine_report.get(
                    "quarantined_integrity_receipt_ids", {}
                ),
                quarantined_citedesk_ids=quarantine_report.get(
                    "quarantined_citedesk_ids", {}
                ),
                quarantined_forgeproof_ids=quarantine_report.get(
                    "quarantined_forgeproof_ids", {}
                ),
                quarantined_vaultops_study_keys=quarantine_report.get(
                    "quarantined_vaultops_study_keys", {}
                ),
                quarantined_vaultops_receipt_keys=quarantine_report.get(
                    "quarantined_vaultops_receipt_keys", {}
                ),
                quarantined_vaultops_outcome_keys=quarantine_report.get(
                    "quarantined_vaultops_outcome_keys", {}
                ),
                quarantined_closed_loop_intent_ids=quarantine_report.get(
                    "quarantined_closed_loop_intent_ids", {}
                ),
                quarantined_purpose_use_ids=quarantine_report.get(
                    "quarantined_purpose_use_ids", {}
                ),
                quarantined_purpose_run_ids=quarantine_report.get(
                    "quarantined_purpose_run_ids", {}
                ),
                quarantined_product_artifact_ids=quarantine_report.get(
                    "quarantined_product_artifact_ids", {}
                ),
            )
            _quarantine_scratch_access(
                args.admin_url, scratch, application.username, release=True
            )

            scratch_application_url = _connection_url(args.application_url, scratch)
            restored_state = _tenant_fingerprint(
                scratch_application_url,
                tenants,
                tables,
                quarantined_job_ids=quarantine_report["quarantined_job_ids"],
                quarantined_release_ids=quarantine_report["quarantined_release_ids"],
                quarantined_invalidation_keys=quarantine_report[
                    "quarantined_invalidation_keys"
                ],
                quarantined_trajectory_ids=quarantine_report.get(
                    "quarantined_trajectory_ids", {}
                ),
                quarantined_split_ids=quarantine_report.get(
                    "quarantined_split_ids", {}
                ),
                quarantined_integrity_receipt_ids=quarantine_report.get(
                    "quarantined_integrity_receipt_ids", {}
                ),
                quarantined_citedesk_ids=quarantine_report.get(
                    "quarantined_citedesk_ids", {}
                ),
                quarantined_forgeproof_ids=quarantine_report.get(
                    "quarantined_forgeproof_ids", {}
                ),
                quarantined_vaultops_study_keys=quarantine_report.get(
                    "quarantined_vaultops_study_keys", {}
                ),
                quarantined_vaultops_receipt_keys=quarantine_report.get(
                    "quarantined_vaultops_receipt_keys", {}
                ),
                quarantined_vaultops_outcome_keys=quarantine_report.get(
                    "quarantined_vaultops_outcome_keys", {}
                ),
                quarantined_closed_loop_intent_ids=quarantine_report.get(
                    "quarantined_closed_loop_intent_ids", {}
                ),
                quarantined_purpose_use_ids=quarantine_report.get(
                    "quarantined_purpose_use_ids", {}
                ),
                quarantined_purpose_run_ids=quarantine_report.get(
                    "quarantined_purpose_run_ids", {}
                ),
                quarantined_product_artifact_ids=quarantine_report.get(
                    "quarantined_product_artifact_ids", {}
                ),
            )
            if restored_state != expected_state:
                raise RuntimeError("restored tenant row counts or digests differ from the source")
            invariant_report = _verify_recovery_invariants(
                scratch_application_url, tenants
            )

            from packages.core.database import Journal

            async def check_application_startup():
                journal = Journal(_async_url(args.application_url, scratch))
                try:
                    await journal.open()
                    async with journal.engine.connect() as connection:
                        await connection.exec_driver_sql("SELECT 1")
                finally:
                    await journal.engine.dispose()

            asyncio.run(check_application_startup())
    finally:
        cleanup_error = None
        try:
            if scratch_may_exist:
                run(
                    [
                        "dropdb", "--if-exists", *pg_connection_args(args.admin_url),
                        "--maintenance-db=postgres", scratch,
                    ],
                    admin_env,
                )
        except Exception as exc:
            cleanup_error = exc
        finally:
            if not backup_complete and args.output.exists():
                args.output.unlink()
        if cleanup_error is not None:
            raise RuntimeError(
                f"failed to remove scratch database {scratch}; operator cleanup is required"
            ) from cleanup_error
    with args.output.open("rb") as archive:
        checksum = hashlib.file_digest(archive, "sha256").hexdigest()
    manifest_sha256 = None
    if manifest_path is not None:
        from scripts.import_vaultops_exports import write_private_manifest

        recovery_manifest = build_recovery_manifest(
            archive_name=args.output.name,
            archive_sha256=checksum,
            archive_bytes=args.output.stat().st_size,
            source_database=source.database,
            application_role=application.username,
            schema_revision=source_revision,
            tenants=tenants,
            tables=tables,
            fingerprints=expected_state,
            quarantine_report=quarantine_report,
            invariant_report=invariant_report,
        )
        write_private_manifest(manifest_path, recovery_manifest)
        manifest_sha256 = hashlib.sha256(
            json.dumps(
                recovery_manifest, sort_keys=True, separators=(",", ":")
            ).encode("utf-8")
        ).hexdigest()
    print("Application backup restored and verified successfully.")
    print(f"Scratch database: {scratch} (removed)")
    print(f"Schema revision: {source_revision}")
    print(f"Tenant checks: {len(tenants)} tenants, {len(tables)} forced-RLS tables each")
    print(
        "Intent/recovery checks: "
        f"{invariant_report['intent_count']} intents, "
        f"{invariant_report['recovery_attempt_count']} linked attempts"
    )
    print(
        "Restore quarantine: "
        f"{quarantine_report['jobs_checked']} jobs checked, "
        f"{quarantine_report['jobs_purged']} ineligible job payloads scrubbed, "
        f"{quarantine_report['release_evaluations_purged']} release evaluations purged, "
        f"{quarantine_report['release_stack_refs_removed']} active stack references removed, "
        f"{quarantine_report['withdrawn_family_split_count']} splits invalidated by source-family withdrawal, "
        f"{quarantine_report['purpose_use_receipts_purged']} expired query-use receipts purged, "
        f"{quarantine_report.get('purpose_bound_runs_purged', 0)} inactive/expired generic runs purged, "
        "0 ineligible payloads exposed"
    )
    print(f"Archive: {args.output} ({args.output.stat().st_size} bytes, sha256 {checksum})")
    if manifest_sha256 is not None:
        print(f"Recovery manifest sha256: {manifest_sha256}")
    print(f"Elapsed: {time.monotonic() - started:.2f}s")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
