"""Owner-run, tenant-scoped purge for expired study and derived evidence.

The default mode is a dry run. Pass --apply only from the approved operations
job after reviewing its output. This command does not delete backups or copies
outside application stores. VaultOps intent cleanup preserves replay tombstones
and cumulative charge-cap state.
"""

from __future__ import annotations

import argparse
import asyncio
from datetime import datetime, timedelta, timezone
import json
import os

from apps.api.purpose_consent import PurposeConsentLedger
from apps.api.citedesk_evidence import CiteDeskEvidenceStore
from apps.api.vaultops_releases import (
    purge_expired_release_evaluations,
    purge_expired_release_history,
)
from apps.api.shadow_reviews import purge_review_events
from apps.api.tito_retention import (
    purge_expired_tito_turns,
    purge_tito_turns_for_inactive_grants,
)
from apps.api.vaultops_studies import purge_expired_studies
from apps.api.telemetry import purge_legacy_study_telemetry
from packages.plane3_flywheel.retention import purge_expired_vaultops_case_exposures
from apps.api.vaultops_write_retention import (
    purge_vaultops_intents,
    purge_vaultops_recovery_attempts,
)
from packages.core.database import Journal
from packages.plane3_flywheel.vaultops_receipts import VaultOpsReceiptStore
from packages.plane3_flywheel.retention import purge_expired_trajectory_artifacts
from packages.plane3_flywheel.retention import purge_expired_integrity_receipts
from packages.plane3_flywheel.retention import purge_expired_forgeproof_bundles
from packages.plane3_flywheel.retention import (
    purge_expired_product_artifacts,
    purge_closed_loop_outcome_evidence,
    purge_purpose_bound_runs,
)


async def run_purge(
    database_url: str,
    tenant_ids: list[str],
    *,
    apply: bool,
    review_event_retention_days: dict[str, int] | None = None,
    tito_turn_retention_days: dict[str, int] | None = None,
    forgeproof_retention_days: dict[str, int] | None = None,
    product_artifact_retention_days: dict[str, int] | None = None,
    closed_loop_outcome_retention_days: dict[str, int] | None = None,
    legacy_study_telemetry_retention_days: dict[str, int] | None = None,
    vaultops_recovery_retention_days: dict[str, int] | None = None,
    vaultops_intent_retention_days: dict[str, int] | None = None,
    vaultops_case_exposure_retention_days: dict[str, int] | None = None,
    vaultops_release_retention_days: dict[str, int] | None = None,
    vaultops_routing_history_retention_days: dict[str, int] | None = None,
) -> dict:
    journal = Journal(database_url)
    purpose_consents = PurposeConsentLedger(database_url)
    citedesk_artifact_key = os.environ.get("CITEDESK_ARTIFACT_KEY")
    citedesk_evidence = None
    citedesk_evidence_error = None
    if citedesk_artifact_key:
        try:
            citedesk_evidence = CiteDeskEvidenceStore(
                database_url, citedesk_artifact_key, purpose_consents
            )
        except Exception as exc:
            citedesk_evidence_error = type(exc).__name__
    receipts = VaultOpsReceiptStore(journal.engine)
    review_event_retention_days = review_event_retention_days or {}
    tito_turn_retention_days = tito_turn_retention_days or {}
    forgeproof_retention_days = forgeproof_retention_days or {}
    product_artifact_retention_days = product_artifact_retention_days or {}
    closed_loop_outcome_retention_days = closed_loop_outcome_retention_days or {}
    legacy_study_telemetry_retention_days = legacy_study_telemetry_retention_days or {}
    vaultops_recovery_retention_days = vaultops_recovery_retention_days or {}
    vaultops_intent_retention_days = vaultops_intent_retention_days or {}
    vaultops_case_exposure_retention_days = vaultops_case_exposure_retention_days or {}
    vaultops_release_retention_days = vaultops_release_retention_days or {}
    vaultops_routing_history_retention_days = vaultops_routing_history_retention_days or {}
    reports = []
    try:
        await journal.open()
        for tenant_id in sorted(set(tenant_ids)):
            try:
                report = await purge_expired_studies(
                    journal,
                    tenant_id,
                    purpose_consents=purpose_consents,
                    receipt_store=receipts,
                    apply=apply,
                )
                report["trajectory_artifacts"] = await purge_expired_trajectory_artifacts(
                    journal.engine,
                    tenant_id,
                    apply=apply,
                )
                report["integrity_receipts"] = await purge_expired_integrity_receipts(
                    journal.engine,
                    tenant_id,
                    apply=apply,
                )
                report["forgeproof_bundles"] = await purge_expired_forgeproof_bundles(
                    journal.engine,
                    tenant_id,
                    retention_days=forgeproof_retention_days.get(tenant_id),
                    apply=apply,
                )
                report["product_artifacts"] = await purge_expired_product_artifacts(
                    journal.engine,
                    tenant_id,
                    retention_days=product_artifact_retention_days.get(tenant_id),
                    apply=apply,
                )
                report["purpose_bound_runs"] = await purge_purpose_bound_runs(
                    journal.engine,
                    tenant_id,
                    apply=apply,
                )
                report["vaultops_release_evaluations"] = (
                    await purge_expired_release_evaluations(
                        journal.engine,
                        tenant_id,
                        retention_days=vaultops_release_retention_days.get(tenant_id),
                        apply=apply,
                    )
                )
                report["vaultops_routing_history"] = await purge_expired_release_history(
                    journal.engine,
                    tenant_id,
                    retention_days=vaultops_routing_history_retention_days.get(tenant_id),
                    apply=apply,
                )
                if citedesk_evidence_error:
                    report["citedesk_evidence_expired"] = {
                        "status": "review_required",
                        "error": citedesk_evidence_error,
                    }
                    report["citedesk_evidence_inactive_grants"] = {
                        "status": "review_required",
                        "error": citedesk_evidence_error,
                    }
                elif citedesk_evidence is None:
                    report["citedesk_evidence_expired"] = {
                        "status": "not_configured",
                        "detail": "CITEDESK_ARTIFACT_KEY is required to run the CiteDesk evidence purge",
                    }
                    report["citedesk_evidence_inactive_grants"] = {
                        "status": "not_configured",
                        "detail": "CITEDESK_ARTIFACT_KEY is required to run the CiteDesk evidence purge",
                    }
                else:
                    for name, result in (
                        (
                            "citedesk_evidence_expired",
                            citedesk_evidence.purge_expired(tenant_id, apply=apply),
                        ),
                        (
                            "citedesk_evidence_inactive_grants",
                            citedesk_evidence.purge_inactive_grants(
                                tenant_id, apply=apply
                            ),
                        ),
                    ):
                        result.pop("evidence_ids", None)
                        report[name] = result
                report["vaultops_case_exposures"] = (
                    await purge_expired_vaultops_case_exposures(
                        journal.engine,
                        tenant_id,
                        retention_days=vaultops_case_exposure_retention_days.get(tenant_id),
                        apply=apply,
                    )
                )
                report["closed_loop_outcome_evidence"] = await purge_closed_loop_outcome_evidence(
                    journal.engine,
                    tenant_id,
                    retention_days=closed_loop_outcome_retention_days.get(tenant_id),
                    apply=apply,
                )
                legacy_telemetry_retention = legacy_study_telemetry_retention_days.get(tenant_id)
                report["legacy_study_telemetry"] = await purge_legacy_study_telemetry(
                    journal.engine,
                    tenant_id,
                    retention_days=legacy_telemetry_retention,
                    apply=apply,
                )
                retention_days = review_event_retention_days.get(tenant_id)
                if retention_days is None:
                    report["legacy_shadow_audit"] = {
                        "status": "not_configured",
                        "detail": "Tenant-specific audit retention is required",
                    }
                elif type(retention_days) is not int or not 1 <= retention_days <= 36500:
                    report["legacy_shadow_audit"] = {
                        "status": "review_required",
                        "error": "invalid_retention_days",
                    }
                else:
                    cutoff = datetime.now(timezone.utc) - timedelta(days=retention_days)
                    report["legacy_shadow_audit"] = await purge_review_events(
                        journal.engine,
                        tenant_id,
                        before=cutoff,
                        apply=apply,
                    )
                tito_retention = tito_turn_retention_days.get(tenant_id)
                if tito_retention is None:
                    report["tito_turn_payloads"] = {
                        "status": "not_configured",
                        "detail": "Tenant-specific token-exact payload retention is required",
                    }
                else:
                    try:
                        report["tito_turn_payloads"] = await purge_expired_tito_turns(
                            journal.engine,
                            tenant_id,
                            tito_retention,
                            apply=apply,
                        )
                    except ValueError:
                        report["tito_turn_payloads"] = {
                            "status": "review_required",
                            "error": "invalid_retention_days",
                        }
                report["tito_inactive_grant_payloads"] = (
                    await purge_tito_turns_for_inactive_grants(
                        journal.engine,
                        tenant_id,
                        purpose_consents,
                        apply=apply,
                    )
                )
                recovery_retention = vaultops_recovery_retention_days.get(tenant_id)
                if recovery_retention is None:
                    report["vaultops_recovery_attempts"] = {
                        "status": "not_configured",
                        "detail": "Tenant-specific recovery telemetry retention is required",
                    }
                else:
                    report["vaultops_recovery_attempts"] = (
                        await purge_vaultops_recovery_attempts(
                            journal.engine,
                            tenant_id,
                            retention_days=recovery_retention,
                            apply=apply,
                        )
                    )
                intent_retention = vaultops_intent_retention_days.get(tenant_id)
                if intent_retention is None:
                    report["vaultops_intents"] = {
                        "status": "not_configured",
                        "detail": "Tenant-specific intent payload retention is required",
                    }
                else:
                    report["vaultops_intents"] = await purge_vaultops_intents(
                        journal.engine,
                        tenant_id,
                        retention_days=intent_retention,
                        apply=apply,
                    )
                reports.append(report)
            except Exception as exc:
                # Do not include database URLs, credentials, or row content in output.
                reports.append({"tenant_id": tenant_id, "error": type(exc).__name__})
    finally:
        await journal.engine.dispose()
    failed = any("error" in report for report in reports)
    review_required = any(
        report.get("invalid_or_missing_deadline", 0)
        or report.get("consent_check_errors", 0)
        or report.get("changed_during_purge", 0)
        or report.get("trajectory_artifacts", {}).get("status") == "review_required"
        or report.get("integrity_receipts", {}).get("status") == "review_required"
        or report.get("forgeproof_bundles", {}).get("status") == "review_required"
        or report.get("forgeproof_bundles", {}).get("lineage_review", {}).get("status")
        == "review_required"
        or report.get("product_artifacts", {}).get("missing_policy", 0) > 0
        or report.get("product_artifacts", {}).get("invalid_deadline_or_created_at", 0) > 0
        or report.get("product_artifacts", {}).get("lineage_review", {}).get("status")
        == "review_required"
        or report.get("purpose_bound_runs", {}).get("status") == "review_required"
        or report.get("vaultops_release_evaluations", {}).get("status")
        in {"review_required", "not_configured"}
        or report.get("vaultops_routing_history", {}).get("status")
        in {"review_required", "not_configured"}
        or report.get("citedesk_evidence_expired", {}).get("status")
        in {"review_required", "not_configured"}
        or report.get("citedesk_evidence_inactive_grants", {}).get("status")
        in {"review_required", "not_configured"}
        or report.get("vaultops_case_exposures", {}).get("status")
        in {"review_required", "not_configured"}
        or report.get("closed_loop_outcome_evidence", {}).get("status")
        in {"review_required", "not_configured"}
        or report.get("legacy_study_telemetry", {}).get("status")
        in {"review_required", "not_configured"}
        or report.get("legacy_shadow_audit", {}).get("status")
        in {"review_required", "not_configured"}
        or report.get("tito_turn_payloads", {}).get("status")
        in {"review_required", "not_configured"}
        or report.get("tito_inactive_grant_payloads", {}).get("status")
        == "review_required"
        or report.get("vaultops_recovery_attempts", {}).get("status")
        in {"review_required", "not_configured"}
        or report.get("vaultops_intents", {}).get("status")
        in {"review_required", "not_configured"}
        for report in reports
    )
    return {
        "format": "vaultops-retention-purge/v1",
        "scope": [
            "tenant run_journal keys with prefix blind-study-",
            "expired trajectory manifests and dependent split payloads, scrubbed to no-reuse tombstones",
            "expired trajectory integrity receipts deleted to hash-only immutable tombstones",
            "expired ForgeProof bundles deleted to hash-only immutable tombstones",
            "legacy ForgeProof deadlines assigned only from explicit tenant retention policy",
            "ForgeProof bundles with source-linkage fields but missing exact v2 grant bindings listed for protected owner review",
            "expired Closed-Loop and Fast-Loop product artifacts deleted to immutable hash tombstones",
            "generic source-bound run payloads purged after exact family/grant withdrawal or retention expiry, with digest tombstones",
            "expired or inactive-grant CiteDesk ciphertext scrubbed to existing evidence tombstones; candidate and deletion identities are digest-only in the report",
            "legacy product artifact deadlines assigned only from explicit tenant retention policy",
            "Closed-Loop cycles with missing or malformed family bindings listed for protected owner review",
            "Closed-Loop outcome evidence purged to immutable digest tombstones after an approved per-tenant horizon or exact grant/family revocation",
            "tenant vaultops_review_events rows older than an explicitly configured per-tenant cutoff",
            "expired tenant TITO turns scrubbed to no-resample tombstones using an explicit per-tenant cutoff",
            "TITO turn/provider payloads scrubbed when exact inference, provider-processing, or retention grants are withdrawn or expired",
            "unbound or malformed TITO purpose lineage listed for review and left untouched",
            "successful local provider-call response payloads linked to expired TITO turns by exact upstream request ID",
            "unbound legacy VaultOps telemetry totals older than an explicit per-tenant horizon from migration time",
            "terminal VaultOps recovery-attempt telemetry older than an explicit per-tenant horizon",
            "terminal VaultOps intent payloads older than an explicit per-tenant horizon, replaced with no-replay identity tombstones while charge-cap counters are preserved",
            "tenant VaultOps case exposure reservations older than an explicit per-tenant horizon; after expiry the no-resample reservation is removed",
            "terminal VaultOps release evaluations older than an explicit per-tenant horizon are compacted to no-reuse tombstones; active releases and pending evaluations remain reviewable",
            "VaultOps routing history events older than an explicit per-tenant horizon are removed while request IDs remain as hash-only no-reuse tombstones; malformed metadata remains for review",
        ],
        "excluded_scope": [
            "other run_journal keys and application tables",
            "upstream provider systems, backups, logs, and operator exports",
        ],
        "status_applies_to_scope_only": True,
        "run_at": datetime.now(timezone.utc).isoformat(),
        "mode": "apply" if apply else "dry_run",
        "status": (
            "partial_failure"
            if failed
            else "review_required"
            if review_required
            else "complete"
        ),
        "tenants": reports,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--apply",
        action="store_true",
        help="Scrub expired and inactive-grant study/trajectory/TITO payloads and delete expired receipts plus configured audit events. Without this flag, only report candidates.",
    )
    parser.add_argument(
        "--review-event-retention-days",
        action="append",
        metavar="TENANT=DAYS",
        help=(
            "Approved per-tenant retention for legacy shadow audit events; may be repeated. "
            "Without a tenant value, that audit store is reported as not configured."
        ),
    )
    parser.add_argument(
        "--tito-turn-retention-days",
        action="append",
        metavar="TENANT=DAYS",
        help=(
            "Approved per-tenant retention for token-exact TITO turn payloads; may be repeated. "
            "The payload is scrubbed while the run/turn key and completion intent remain to prevent resampling."
        ),
    )
    parser.add_argument(
        "--product-artifact-retention-days",
        action="append",
        metavar="TENANT=DAYS",
        help="Approved tenant retention for Closed-Loop and Fast-Loop artifacts; may be repeated.",
    )
    parser.add_argument(
        "--closed-loop-outcome-retention-days",
        action="append",
        metavar="TENANT=DAYS",
        help="Approved per-tenant horizon for Closed-Loop outcome evidence; withdrawn or expired exact grants purge immediately.",
    )
    parser.add_argument(
        "--legacy-study-telemetry-retention-days",
        action="append",
        metavar="TENANT=DAYS",
        help=(
            "Approved per-tenant horizon for unbound legacy telemetry, measured from "
            "migration adoption time; may be repeated."
        ),
    )
    parser.add_argument(
        "--vaultops-recovery-retention-days",
        action="append",
        metavar="TENANT=DAYS",
        help=(
            "Approved per-tenant age horizon for terminal recovery-attempt telemetry; "
            "pending intent, idempotency, and charge-cap state is preserved."
        ),
    )
    parser.add_argument(
        "--vaultops-intent-retention-days",
        action="append",
        metavar="TENANT=DAYS",
        help="Approved per-tenant horizon for terminal VaultOps intent payloads; replay identity tombstones and charge-cap counters are retained.",
    )
    parser.add_argument(
        "--vaultops-case-exposure-retention-days",
        action="append",
        metavar="TENANT=DAYS",
        help="Approved per-tenant horizon for case-family no-resample reservations; may be repeated.",
    )
    parser.add_argument(
        "--vaultops-release-retention-days",
        action="append",
        metavar="TENANT=DAYS",
        help="Approved per-tenant horizon for terminal VaultOps release evaluations; active and pending evaluations are retained for review.",
    )
    parser.add_argument(
        "--vaultops-routing-history-retention-days",
        action="append",
        metavar="TENANT=DAYS",
        help="Approved per-tenant horizon for VaultOps routing history; request IDs remain as hash-only no-reuse tombstones.",
    )
    args = parser.parse_args()
    raw_tenants = os.getenv("AGENT_TENANT_KEYS", "")
    database_url = os.getenv("DATABASE_URL", "")
    if not database_url:
        parser.error("DATABASE_URL is required")
    try:
        audit_retention = {}
        for item in args.review_event_retention_days or []:
            tenant_id, separator, raw_days = item.partition("=")
            if not separator or not tenant_id.strip() or not raw_days.isdigit():
                parser.error("--review-event-retention-days must use TENANT=DAYS")
            if tenant_id in audit_retention:
                parser.error("--review-event-retention-days cannot repeat a tenant")
            audit_retention[tenant_id] = int(raw_days)
        tito_retention = {}
        for item in args.tito_turn_retention_days or []:
            tenant_id, separator, raw_days = item.partition("=")
            if not separator or not tenant_id.strip() or not raw_days.isdigit():
                parser.error("--tito-turn-retention-days must use TENANT=DAYS")
            if tenant_id in tito_retention:
                parser.error("--tito-turn-retention-days cannot repeat a tenant")
            tito_retention[tenant_id] = int(raw_days)
        product_retention = {}
        for item in args.product_artifact_retention_days or []:
            tenant_id, separator, raw_days = item.partition("=")
            if not separator or not tenant_id.strip() or not raw_days.isdigit():
                parser.error("--product-artifact-retention-days must use TENANT=DAYS")
            if tenant_id in product_retention:
                parser.error("--product-artifact-retention-days cannot repeat a tenant")
            product_retention[tenant_id] = int(raw_days)
        closed_loop_outcome_retention = {}
        for item in args.closed_loop_outcome_retention_days or []:
            tenant_id, separator, raw_days = item.partition("=")
            if not separator or not tenant_id.strip() or not raw_days.isdigit():
                parser.error("--closed-loop-outcome-retention-days must use TENANT=DAYS")
            if tenant_id in closed_loop_outcome_retention:
                parser.error("--closed-loop-outcome-retention-days cannot repeat a tenant")
            closed_loop_outcome_retention[tenant_id] = int(raw_days)
        legacy_telemetry_retention = {}
        for item in args.legacy_study_telemetry_retention_days or []:
            tenant_id, separator, raw_days = item.partition("=")
            if not separator or not tenant_id.strip() or not raw_days.isdigit():
                parser.error("--legacy-study-telemetry-retention-days must use TENANT=DAYS")
            if tenant_id in legacy_telemetry_retention:
                parser.error("--legacy-study-telemetry-retention-days cannot repeat a tenant")
            legacy_telemetry_retention[tenant_id] = int(raw_days)
        recovery_retention = {}
        for item in args.vaultops_recovery_retention_days or []:
            tenant_id, separator, raw_days = item.partition("=")
            if not separator or not tenant_id.strip() or not raw_days.isdigit():
                parser.error("--vaultops-recovery-retention-days must use TENANT=DAYS")
            if tenant_id in recovery_retention:
                parser.error("--vaultops-recovery-retention-days cannot repeat a tenant")
            recovery_retention[tenant_id] = int(raw_days)
        intent_retention = {}
        for item in args.vaultops_intent_retention_days or []:
            tenant_id, separator, raw_days = item.partition("=")
            if not separator or not tenant_id.strip() or not raw_days.isdigit():
                parser.error("--vaultops-intent-retention-days must use TENANT=DAYS")
            if tenant_id in intent_retention:
                parser.error("--vaultops-intent-retention-days cannot repeat a tenant")
            intent_retention[tenant_id] = int(raw_days)
        case_exposure_retention = {}
        for item in args.vaultops_case_exposure_retention_days or []:
            tenant_id, separator, raw_days = item.partition("=")
            if not separator or not tenant_id.strip() or not raw_days.isdigit():
                parser.error("--vaultops-case-exposure-retention-days must use TENANT=DAYS")
            if tenant_id in case_exposure_retention:
                parser.error("--vaultops-case-exposure-retention-days cannot repeat a tenant")
            case_exposure_retention[tenant_id] = int(raw_days)
        release_retention = {}
        for item in args.vaultops_release_retention_days or []:
            tenant_id, separator, raw_days = item.partition("=")
            if not separator or not tenant_id.strip() or not raw_days.isdigit():
                parser.error("--vaultops-release-retention-days must use TENANT=DAYS")
            if tenant_id in release_retention:
                parser.error("--vaultops-release-retention-days cannot repeat a tenant")
            release_retention[tenant_id] = int(raw_days)
        routing_history_retention = {}
        for item in args.vaultops_routing_history_retention_days or []:
            tenant_id, separator, raw_days = item.partition("=")
            if not separator or not tenant_id.strip() or not raw_days.isdigit():
                parser.error("--vaultops-routing-history-retention-days must use TENANT=DAYS")
            if tenant_id in routing_history_retention:
                parser.error("--vaultops-routing-history-retention-days cannot repeat a tenant")
            routing_history_retention[tenant_id] = int(raw_days)
        try:
            forgeproof_retention = json.loads(
                os.getenv("FORGEPROOF_RETENTION_DAYS", "{}")
            )
        except json.JSONDecodeError:
            parser.error("FORGEPROOF_RETENTION_DAYS must be valid JSON")
        if not isinstance(forgeproof_retention, dict) or any(
            not isinstance(tenant_id, str)
            or not tenant_id.strip()
            or type(days) is not int
            or not 1 <= days <= 36500
            for tenant_id, days in forgeproof_retention.items()
        ):
            parser.error(
                "FORGEPROOF_RETENTION_DAYS must map tenant IDs to integer day counts from 1 to 36500"
            )
        tenants = json.loads(raw_tenants)
    except json.JSONDecodeError:
        parser.error("AGENT_TENANT_KEYS must be valid JSON")
    if not isinstance(tenants, dict) or not tenants or any(
        not isinstance(tenant_id, str) or not tenant_id.strip()
        for tenant_id in tenants
    ):
        parser.error("AGENT_TENANT_KEYS must define at least one tenant")
    if (
        set(audit_retention) - set(tenants)
        or set(tito_retention) - set(tenants)
        or set(forgeproof_retention) - set(tenants)
        or set(product_retention) - set(tenants)
        or set(closed_loop_outcome_retention) - set(tenants)
        or set(legacy_telemetry_retention) - set(tenants)
        or set(recovery_retention) - set(tenants)
        or set(intent_retention) - set(tenants)
        or set(case_exposure_retention) - set(tenants)
        or set(release_retention) - set(tenants)
        or set(routing_history_retention) - set(tenants)
    ):
        parser.error(
            "retention tenant keys must exist in AGENT_TENANT_KEYS"
        )
    try:
        report = asyncio.run(
            run_purge(
                database_url,
                list(tenants),
                apply=args.apply,
                review_event_retention_days=audit_retention,
                tito_turn_retention_days=tito_retention,
                forgeproof_retention_days=forgeproof_retention,
                product_artifact_retention_days=product_retention,
                closed_loop_outcome_retention_days=closed_loop_outcome_retention,
                legacy_study_telemetry_retention_days=legacy_telemetry_retention,
                vaultops_recovery_retention_days=recovery_retention,
                vaultops_intent_retention_days=intent_retention,
                vaultops_case_exposure_retention_days=case_exposure_retention,
                vaultops_release_retention_days=release_retention,
                vaultops_routing_history_retention_days=routing_history_retention,
            )
        )
    except Exception as exc:
        parser.error(
            f"retention purge could not connect or verify schema ({type(exc).__name__})"
        )
    print(json.dumps(report, sort_keys=True, separators=(",", ":")))
    return 2 if report["status"] != "complete" else 0


if __name__ == "__main__":
    raise SystemExit(main())
