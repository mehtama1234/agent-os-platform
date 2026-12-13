"""Ensure the retention inventory names every tenant-scoped database table."""

from __future__ import annotations

import ast
import io
import re
import tokenize
from pathlib import Path

from packages.core.tenant_guard_inventory import IMMUTABLE_DELETE_GUARDS
from scripts.verify_postgres_backup import _tenant_tables
from apps.api.purpose_consent import PURPOSE_USE_OPERATION_PURPOSES


ROOT = Path(__file__).resolve().parents[1]
INVENTORY_PATH = ROOT / "docs/vision/DATA-RETENTION-AND-REVOCATION-INVENTORY.md"
EXPECTED_PURPOSE_USE_OPERATION_PURPOSES = {
    "citedesk.query": {"evaluation"},
    "citedesk.policy.resolve": {"evaluation"},
    "citedesk.verify": {"evaluation"},
    "citedesk.evidence.persist": {"evaluation", "retention"},
    "vaultops_study_enrollment": {"evaluation", "retention"},
    "supervised_run": {"evaluation", "retention"},
    "training.tito_manifest": {
        "training", "retention", "inference", "provider_processing"
    },
}
RETENTION_GUARD_CONTRACTS = {
    "migrations/versions/5d8a2c7e4f31_add_purpose_use_retention.py": (
        "OLD.retention_until::timestamptz > statement_timestamp()",
    ),
    "migrations/versions/f3a7c2d9e641_reject_malformed_purpose_use_deadlines.py": (
        "julianday(OLD.retention_until) IS NULL",
    ),
    "migrations/versions/b6d4a2e9c173_reject_unbounded_purpose_run_retention.py": (
        "binding->>'retention_until' IS NOT NULL",
        "(binding->>'retention_until')::timestamptz <= statement_timestamp()",
        "json_extract(OLD.document, '$.purpose_binding.retention_until') IS NOT NULL",
        "julianday(json_extract(OLD.document, '$.purpose_binding.retention_until')) IS NOT NULL",
    ),
    "migrations/versions/b8c5d7a2e641_require_withdrawal_cleanup_start_before_finish.py": (
        "CREATE FUNCTION guard_purpose_withdrawal_cleanup_event()",
        "purpose_consent_withdrawals withdrawal",
        "source_family_withdrawals withdrawal",
        "started.status = 'running'",
        "CREATE TRIGGER purpose_withdrawal_cleanup_event_guard",
        'CREATE TRIGGER "purpose_withdrawal_cleanup_event_guard"',
        "BEFORE INSERT ON purpose_withdrawal_cleanup_attempts",
        "finished withdrawal cleanup event requires a matching start event",
    ),
    "migrations/versions/c4d9a7e21b60_owner_configured_cleanup_history_retention.py": (
        "Existing rows deliberately remain without a deadline",
        "guard_expired_withdrawal_cleanup_delete",
        "OLD.retention_until IS NULL",
        "OLD.retention_until::timestamptz > statement_timestamp()",
        "purpose_withdrawal_cleanup_attempt_tombstones",
        "purpose_withdrawal_cleanup_attempts_expiry_guard",
    ),
    "scripts/verify_retention_run_report.py": (
        "MAX_REPORT_BYTES = 8 * 1024 * 1024",
        'RETENTION_RUN_STATUSES = {"complete", "review_required", "partial_failure", "failed"}',
        "status not in RETENTION_RUN_STATUSES",
        "metadata = os.fstat(source.fileno())",
        "stat.S_ISREG(metadata.st_mode)",
        "stat.S_IMODE(metadata.st_mode) & 0o077",
        "source.read(MAX_REPORT_BYTES + 1)",
        "if len(raw) > MAX_REPORT_BYTES:",
        "object_pairs_hook=_unique_object",
        "parse_constant=_reject_constant",
        "RecursionError",
    ),
    "packages/plane3_flywheel/withdrawal_cleanup.py": (
        "def cleanup_event_timestamps_valid(event: dict) -> bool:",
        'datetime.fromisoformat(event["started_at"])',
        'datetime.fromisoformat(completed_at_value)',
        "completed_at >= started_at",
        "and timestamps_valid",
        "def cleanup_component_lists_valid(completed: object, failed: object) -> bool:",
        "len(value) > 64",
        "completed == sorted(set(completed))",
        "failed == sorted(set(failed))",
        "set(completed).isdisjoint(failed)",
        "lists_valid = cleanup_component_lists_valid(completed, failed)",
    ),
    "packages/plane3_flywheel/purpose_consent.py": (
        "cleanup_event_timestamps_valid(event_report)",
        "cleanup_component_lists_valid(completed, failed)",
        "def cleanup_attempt_history_truncated(",
        "COUNT(DISTINCT attempt_id) AS attempt_count",
        "return total > listed_count",
        "def page_cleanup_attempts(",
        "MAX_CLEANUP_HISTORY_PAGE_SIZE = 100",
        "snapshot_count != decoded_cursor[\"snapshot_count\"]",
        "purged_attempt_ids_sha256",
        "purge_expired_cleanup_attempts(",
        "_encode_cleanup_history_cursor(payload)",
    ),
    "apps/api/main.py": (
        "PURPOSE_WITHDRAWAL_CLEANUP_RETENTION_DAYS",
    ),
    "apps/api/routers/consents.py": (
        "page_cleanup_attempts(",
        "cursor=cursor,",
        "except CleanupHistoryChanged as exc:",
    ),
    "scripts/retry_withdrawal_cleanup.py": (
        "MAX_RESPONSE_BYTES = 1024 * 1024",
        "payload = response.read(MAX_RESPONSE_BYTES + 1)",
        "if len(payload) > MAX_RESPONSE_BYTES:",
        "object_pairs_hook=_unique_object",
        "parse_constant=_reject_constant",
        "RecursionError",
        'CLEANUP_STATUSES = {',
        '"complete", "review_required", "failed", "interrupted", "integrity_invalid"',
        'or not isinstance(attempt.get("status"), str)',
        'or attempt["status"] not in CLEANUP_STATUSES',
        'raise RuntimeError("cleanup API returned an invalid attempt history")',
        'statuses = [item["status"] for item in report["attempts"]]',
        "MAX_HISTORY_PAGES = 1000",
        "MAX_HISTORY_ATTEMPTS = HISTORY_PAGE_SIZE * MAX_HISTORY_PAGES",
        '"cleanup API history did not match its snapshot count"',
        '"history_truncated": False',
        '"snapshot_attempt_count": len(attempts)',
        "include_headers=True",
        '"cleanup history did not contain the applied retry attempt"',
        '"action_result_sha256": action_attempt["result_sha256"] if action_attempt else None',
        "elif all(",
        'status = "review_required"',
    ),
    "migrations/versions/c1e8a7d4f209_guard_purpose_use_receipt_inserts.py": (
        "grant_expiry::timestamptz <= NEW.authorized_at::timestamptz",
        "grant_start::timestamptz > NEW.authorized_at::timestamptz",
        "NEW.authorized_at::timestamptz > statement_timestamp()",
        "FOR UPDATE",
        "m.source_ref = family_source_ref",
        "NEW.operation = 'vaultops_study_enrollment'",
        "NEW.operation = 'supervised_run'",
        "NEW.operation = 'training.tito_manifest'",
        "NEW.operation LIKE 'citedesk.%'",
        "NEW.operation IN ('citedesk.query', 'citedesk.policy.resolve', 'citedesk.verify')",
        "NEW.operation = 'citedesk.evidence.persist'",
        "AND grant_purpose IN ('evaluation', 'retention')",
        "grant_purpose = 'evaluation'",
        "grant_purpose IN ('training', 'retention', 'inference', 'provider_processing')",
        "purpose consent use operation does not match the grant purpose",
        "source_family_withdrawals fw",
        'CREATE TRIGGER "purpose_consent_uses_insert_guard"',
        'BEFORE INSERT ON "purpose_consent_uses"',
        'FOR EACH ROW EXECUTE FUNCTION guard_purpose_consent_use_insert()',
        "source_family_source_authorizations a",
        "family-bound purpose consent use requires an active matching source authorization",
        "from migrations.purpose_use_receipt_guard import _SQLITE_TRIGGER",
    ),
    "migrations/purpose_use_receipt_guard.py": (
        "NEW.authorized_at::timestamptz > statement_timestamp() + interval '1 second'",
        "julianday(NEW.authorized_at) <= julianday('now', '+1 second')",
        "julianday(g.expires_at) > julianday(NEW.authorized_at)",
        "julianday(g.granted_at) <= julianday(NEW.authorized_at)",
        "julianday(NEW.retention_until) <= julianday(NEW.authorized_at)",
        "NEW.operation IN ('citedesk.query', 'citedesk.policy.resolve', 'citedesk.verify')",
        "NEW.operation = 'citedesk.evidence.persist'",
        "NEW.operation = 'training.tito_manifest'",
    ),
}
COMPARE_AND_DELETE_CONTRACTS = {
    "packages/plane3_flywheel/purpose_consent.py": (
        'DELETE FROM purpose_consent_uses WHERE tenant_id = ? AND use_id = ? ',
        'AND snapshot_sha256 = ? AND retention_until = ? AND retention_until <= ?',
        'if result.rowcount == 1:',
        'changed_during_purge.append(row["use_id"])',
        'SELECT use_id, snapshot_sha256 FROM purpose_consent_use_tombstones',
    ),
    "packages/plane3_flywheel/retention.py": (
        '.with_for_update()',
        'evaluation_source_ref", "evaluation_source_sha256',
        'sha256(current_payload.encode()).hexdigest() != item["payload_sha256"]',
        'insert(product_artifact_tombstones)',
        '.returning(table.c[item["id_column"]])',
        'vaultops_case_exposures.c.created_at == created_at',
        'trajectory_integrity_receipts.c.receipt_sha256',
        'trajectory_integrity_receipts.c.retention_until',
        'changed += 1',
        'trajectory_integrity_receipt_tombstones.c.receipt_id.in_(purged_ids)',
        'forgeproof_bundles.c.proof_sha256 == row["proof_sha256"]',
        'forgeproof_bundles.c.retention_until == row["retention_until"]',
        'forgeproof_bundle_tombstones.c.bundle_id.in_(purged_ids)',
        'insert(closed_loop_intent_outcome_event_tombstones)',
        'closed_loop_intent_outcome_events.c.event_id == event["event_id"]',
        'closed_loop_intent_outcome_events.c.recorded_at == event["recorded_at"]',
        'raise RuntimeError("Closed-Loop outcome evidence changed during purge")',
    ),
    "packages/plane3_flywheel/integrity_index.py": (
        'raise ValueError("integrity receipt purge requires a withdrawn source family")',
        'trajectory_integrity_receipts.c.receipt_sha256 == row["receipt_sha256"]',
        'trajectory_integrity_receipt_tombstones.c.receipt_id.in_(purged_ids)',
        'set(tombstones) != set(purged_ids)',
    ),
    "packages/plane3_flywheel/source_family_registry.py": (
        '.with_for_update()',
        'digest != member["record_digest"]',
        'version != member["record_version"]',
        'insert(scottystudio_run_tombstones)',
        'records.c.revision == row["revision"]',
    ),
    "packages/plane3_flywheel/vaultops_receipts.py": (
        'async def purge_study_and_delete(',
        'records.c.revision == revision,',
        'vaultops_adjudication_tombstones',
        'vaultops_finance_outcome_tombstones',
        '.returning(records.c.id)',
    ),
    "packages/plane3_flywheel/tito_training.py": (
        'self._validated_storage_row(row, tenant_id=tenant_id)',
        'insert(tito_training_source_tombstones)',
        'tito_training_sources.c.authorization_sha256',
        'if result.rowcount != 1:',
        '"TITO manifest changed during retention purge"',
    ),
    "apps/api/vaultops_write_retention.py": (
        '"SELECT payload_json FROM vaultops_intents WHERE tenant_id = :tenant_id "',
        'fresh[0] != raw_payload',
        'fresh_attempt["lease_expires_at"] != lease_expiry',
        '"DELETE FROM vaultops_recovery_attempts WHERE tenant_id = :tenant_id AND intent_id = :intent_id"',
        '"INSERT INTO vaultops_intent_tombstones "',
        '"AND idempotency_key = :idem_key AND claim_key = :claim_key AND payload_json = :payload"',
        'if deleted.rowcount != 1:',
        '"VaultOps intent changed while purging"',
    ),
    "apps/api/tito_retention.py": (
        'source_family_withdrawals.c.source_family_id == source_family_id',
        '"TITO family payload purge requires a durable source-family withdrawal"',
        'tito_turns.c.purged_at.is_(None)',
        'tito_requests.c.purged_at.is_(None)',
        'tito_provider_calls.c.status == "succeeded"',
        'response_payload=None',
    ),
}


def _inventory_store_names() -> set[str]:
    document = INVENTORY_PATH.read_text(encoding="utf-8")
    match = re.search(
        r"^## Store inventory\s*\n(.*?)(?=^## |\Z)",
        document,
        flags=re.MULTILINE | re.DOTALL,
    )
    if match is None:
        raise RuntimeError(f"missing Store inventory section in {INVENTORY_PATH}")

    names: set[str] = set()
    for line in match.group(1).splitlines():
        if not line.startswith("|"):
            continue
        cells = line.split("|")
        if len(cells) < 3 or not cells[1].strip():
            continue
        names.update(re.findall(r"`([a-z][a-z0-9_]*)`", cells[1]))
    return names


def _inventory_row_findings() -> list[str]:
    """Require every named store to carry the four operational inventory fields."""
    document = INVENTORY_PATH.read_text(encoding="utf-8")
    match = re.search(
        r"^## Store inventory\s*\n(.*?)(?=^## |\Z)",
        document,
        flags=re.MULTILINE | re.DOTALL,
    )
    if match is None:
        return [f"missing Store inventory section in {INVENTORY_PATH}"]

    findings: list[str] = []
    for line_number, line in enumerate(match.group(1).splitlines(), start=1):
        if not line.startswith("|"):
            continue
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        # Header and separator rows have no registered table names.
        if len(cells) < 4 or not re.search(r"`[a-z][a-z0-9_]*`", cells[0]):
            continue
        if len(cells) != 4:
            findings.append(
                f"inventory row {line_number} has {len(cells)} columns; expected 4"
            )
            continue
        labels = ("store", "persistent-data", "retention/revocation", "owner-action")
        for label, value in zip(labels, cells):
            if not value or re.fullmatch(r"[-: ]+", value):
                findings.append(f"inventory row {line_number} has an empty {label} field")
    return findings


def _code_without_comments(path: Path) -> str:
    """Read parseable Python while blanking comments so they cannot satisfy contracts."""
    source = path.read_text(encoding="utf-8")
    ast.parse(source, filename=str(path))
    lines = source.splitlines(keepends=True)
    for token in tokenize.generate_tokens(io.StringIO(source).readline):
        if token.type != tokenize.COMMENT:
            continue
        start_row, start_column = token.start
        end_row, end_column = token.end
        if start_row != end_row:
            continue
        line = lines[start_row - 1]
        lines[start_row - 1] = (
            line[:start_column]
            + " " * (end_column - start_column)
            + line[end_column:]
        )
    return "".join(lines)


def _retention_guard_findings() -> list[str]:
    """Keep malformed and missing deadline guards visible in migration source."""
    findings = []
    for relative_path, required_fragments in RETENTION_GUARD_CONTRACTS.items():
        path = ROOT / relative_path
        if not path.is_file():
            findings.append(f"missing retention guard source: {relative_path}")
            continue
        try:
            source = _code_without_comments(path)
        except (OSError, SyntaxError, tokenize.TokenError) as exc:
            findings.append(f"cannot parse retention guard migration {relative_path}: {type(exc).__name__}")
            continue
        for fragment in required_fragments:
            if fragment not in source:
                findings.append(
                    f"retention guard {relative_path} lacks required clause: {fragment}"
                )
    return findings


def _compare_and_delete_findings() -> list[str]:
    """Pin compare-and-delete and tombstone checks for purpose receipts and product artifacts."""
    findings = []
    inventory = INVENTORY_PATH.read_text(encoding="utf-8")
    if (
        "compare-and-delete and tombstone" not in inventory
        or "ADR-210" not in inventory
        or "ADR-212" not in inventory
        or "durable withdrawal marker" not in inventory
        or "ADR-214" not in inventory
    ):
        findings.append("retention inventory must document the ADR-210/212/214 lifecycle audits")
    for relative_path, required_fragments in COMPARE_AND_DELETE_CONTRACTS.items():
        path = ROOT / relative_path
        if not path.is_file():
            findings.append(f"missing compare-and-delete implementation: {relative_path}")
            continue
        try:
            source = _code_without_comments(path)
        except (OSError, SyntaxError, tokenize.TokenError) as exc:
            findings.append(f"cannot parse compare-and-delete implementation {relative_path}: {type(exc).__name__}")
            continue
        for fragment in required_fragments:
            if fragment not in source:
                findings.append(
                    f"compare-and-delete {relative_path} lacks required clause: {fragment}"
                )
    return findings


def _service_telemetry_findings() -> list[str]:
    """Keep request telemetry labels route-template-only and its expiry worker wired."""
    try:
        main = _code_without_comments(ROOT / "apps/api/main.py")
        telemetry = _code_without_comments(ROOT / "apps/api/service_telemetry.py")
    except (OSError, SyntaxError, tokenize.TokenError) as exc:
        return [f"cannot parse service telemetry source: {type(exc).__name__}"]
    required_main = (
        'route = getattr(request.scope.get("route"), "path", "/unmatched")',
        "service_telemetry.run_retention_worker(list(tokens.keys()))",
        'runtime.environment in {"staging", "production"} and tokens',
    )
    required_telemetry = (
        'route = route[:256] or "/unmatched"',
        "cutoff = now_minute - 30 * 1440",
        "service_request_telemetry.c.minute_bucket < cutoff",
        "vaultops_operational_health.c.recorded_at < cutoff_time",
    )
    findings = [
        f"service telemetry lifecycle lacks {fragment}"
        for fragment in required_main
        if fragment not in main
    ]
    findings.extend(
        f"service telemetry retention lacks {fragment}"
        for fragment in required_telemetry
        if fragment not in telemetry
    )
    try:
        tree = ast.parse(main)
    except SyntaxError as exc:
        return [f"cannot parse API source for service telemetry audit: {exc.msg}"]
    calls = [
        node
        for node in ast.walk(tree)
        if isinstance(node, ast.Call)
        and ast.unparse(node.func) == "service_telemetry.record"
    ]
    if len(calls) != 1 or len(calls[0].args) < 2 or ast.unparse(calls[0].args[1]) != "route":
        findings.append("service telemetry must persist the selected route template, not a request URL")
    if "ADR-211" not in INVENTORY_PATH.read_text(encoding="utf-8"):
        findings.append("retention inventory must document bounded service telemetry labels")
    return findings


def _restore_receipt_findings() -> list[str]:
    """Require restore quarantine to review pre-guard purpose-use rows."""
    try:
        source = _code_without_comments(ROOT / "scripts/verify_postgres_backup.py")
        writer = _code_without_comments(ROOT / "scripts/import_vaultops_exports.py")
        standalone_purge = _code_without_comments(ROOT / "scripts/purge_restored_training_jobs.py")
        custody = _code_without_comments(ROOT / "scripts/register_recovery_manifest_custody.py")
    except (OSError, SyntaxError, tokenize.TokenError) as exc:
        return [f"cannot parse restore receipt source: {type(exc).__name__}"]
    runbook = (ROOT / "docs/runbooks/M4-OWNER-OPERATIONS-REHEARSAL.md").read_text(encoding="utf-8")
    required = (
        "invalid_receipt_integrity_count",
        "invalid_receipt_integrity_ids_sha256",
        "invalid_receipt_candidates",
        "write_private_manifest(",
        "agent-os-purpose-use-integrity-review/v1",
        "--purpose-use-review-out",
        "purpose_use_review_path.relative_to(repository_root)",
        "purpose_use_review_path.parent.is_dir()",
        "purpose_use_review_path in {output_path, manifest_path}",
        "review_out=purpose_use_review_path",
        "if apply and invalid_receipt_pairs:",
        "purpose_grant_intent_matches(grant_intent)",
        "purpose_use_operation_allowed(row[\"operation\"], row[\"purpose\"])",
        "g.granted_at, g.expires_at",
        "granted_at > authorized_at",
        "expires_at <= authorized_at",
        "retention_until <= authorized_at",
        "m.source_ref = g.source_ref",
        "authorized_at > now",
        "withdrawn_at <= authorized_at",
        "family_withdrawn_at <= authorized_at",
        "family_binding_valid",
        "u.operation = 'training.tito_manifest'",
        "u.operation = 'vaultops_study_enrollment'",
        "u.operation = 'supervised_run'",
        "u.operation LIKE 'citedesk.%'",
    )
    findings = [
        f"restore purpose-use receipt quarantine lacks integrity check: {fragment}"
        for fragment in required
        if fragment not in source
    ]
    if "os.O_EXCL" not in writer or "0o600" not in writer:
        findings.append("purpose-use review output must use exclusive mode-0600 creation")
    if (
        "--purpose-use-review-out" not in standalone_purge
        or "review_out=review_path" not in standalone_purge
        or "review_out: Path | None = None" not in source
    ):
        findings.append("standalone restore purge must expose protected purpose-use review output")
    if (
        "--purpose-use-review-out" not in runbook
        or "tenant/use identifiers and" not in runbook
        or "reason codes" not in runbook
    ):
        findings.append("M4 restore runbook must document protected purpose-use review output")
    custody_required = (
        "MAX_MANIFEST_BYTES = 16 * 1024 * 1024",
        "manifest_path.open(\"rb\")",
        "source.read(MAX_MANIFEST_BYTES + 1)",
        "if len(manifest_bytes) > MAX_MANIFEST_BYTES:",
        "object_pairs_hook=_unique_object",
        "parse_constant=_reject_constant",
        "RecursionError",
    )
    findings.extend(
        f"recovery custody manifest input lacks {fragment}"
        for fragment in custody_required
        if fragment not in custody
    )
    if "16 MiB before strict JSON parsing" not in runbook:
        findings.append("M4 restore runbook must document the recovery manifest input limit")
    return findings


def _purpose_use_operation_findings() -> list[str]:
    if PURPOSE_USE_OPERATION_PURPOSES != {
        operation: frozenset(purposes)
        for operation, purposes in EXPECTED_PURPOSE_USE_OPERATION_PURPOSES.items()
    }:
        return ["purpose-use operation/purpose registry differs from the reviewed contract"]
    findings = []
    observed = set()
    for root in (ROOT / "apps/api", ROOT / "packages/plane3_flywheel", ROOT / "packages/products"):
        for path in sorted(root.rglob("*.py")):
            try:
                tree = ast.parse(path.read_text(encoding="utf-8"))
            except (OSError, SyntaxError):
                findings.append(f"cannot audit purpose-use operation caller: {path.relative_to(ROOT)}")
                continue
            parents = {
                child: parent
                for parent in ast.walk(tree)
                for child in ast.iter_child_nodes(parent)
            }

            def enclosing_function(node):
                current = parents.get(node)
                while current is not None:
                    if isinstance(current, (ast.FunctionDef, ast.AsyncFunctionDef)):
                        return current.name
                    current = parents.get(current)
                return None

            for node in ast.walk(tree):
                if not isinstance(node, ast.Call):
                    continue
                function = node.func
                name = (
                    function.id if isinstance(function, ast.Name)
                    else function.attr if isinstance(function, ast.Attribute)
                    else ""
                )
                operation_arg = next(
                    (keyword.value for keyword in node.keywords if keyword.arg == "operation"),
                    None,
                )
                operation_value = (
                    operation_arg.value
                    if isinstance(operation_arg, ast.Constant)
                    and isinstance(operation_arg.value, str)
                    else None
                )
                if name in {"authorize_and_record_use", "authorize_and_record_use_bundle"}:
                    if any(
                        keyword.arg == "record_use"
                        and isinstance(keyword.value, ast.Constant)
                        and keyword.value.value is False
                        for keyword in node.keywords
                    ):
                        continue
                    if operation_value is not None:
                        observed.add(operation_value)
                    elif (
                        isinstance(operation_arg, ast.Name)
                        and operation_arg.id == "operation"
                        and enclosing_function(node) == "authorized_documents"
                    ):
                        # The route call sites below enumerate this helper's fixed operations.
                        continue
                    else:
                        findings.append(
                            f"purpose-use writer has an unmapped operation at "
                            f"{path.relative_to(ROOT)}:{node.lineno}"
                        )
                elif name == "authorized_documents" and operation_value is not None:
                    observed.add(operation_value)
                elif (
                    name == "values"
                    and isinstance(function, ast.Attribute)
                    and "purpose_consent_uses" in ast.unparse(function.value)
                ):
                    if operation_value is None:
                        findings.append(
                            f"purpose-use row has a nonliteral operation at "
                            f"{path.relative_to(ROOT)}:{node.lineno}"
                        )
                    else:
                        observed.add(operation_value)
    unknown = sorted(observed - set(PURPOSE_USE_OPERATION_PURPOSES))
    missing = sorted(set(PURPOSE_USE_OPERATION_PURPOSES) - observed)
    if unknown:
        findings.append("receipt operation callers lack a grant-purpose mapping: " + ", ".join(unknown))
    if missing:
        findings.append("grant-purpose mappings lack a receipt operation caller: " + ", ".join(missing))
    return findings


def _fast_loop_source_findings() -> list[str]:
    try:
        source = _code_without_comments(ROOT / "packages/plane3_flywheel/fast_loop.py")
        api = _code_without_comments(ROOT / "apps/api/fast_loop.py")
        retention = _code_without_comments(ROOT / "packages/plane3_flywheel/retention.py")
    except (OSError, SyntaxError, tokenize.TokenError) as exc:
        return [f"cannot parse Fast-Loop source contract: {type(exc).__name__}"]
    inventory = INVENTORY_PATH.read_text(encoding="utf-8")
    migration = (ROOT / "migrations/versions/d8a2f6c419b0_bind_fast_loop_patches_to_benchmark.py").read_text(encoding="utf-8")
    required = (
        "BENCHMARK_SOURCE_REF = \"platform:fast-loop-heldout-benchmark:v1\"",
        "FAST_LOOP_EVALUATOR_VERSION = \"fast-loop-evaluator:v1\"",
        "def benchmark_source_sha256()",
        "evaluation_source_ref",
        "evaluation_source_sha256",
        "unbound_or_stale",
        "unbound_review_required",
        "stale_review_required",
        "repository_synthetic_only",
    )
    findings = [
        f"Fast-Loop synthetic benchmark lineage lacks {fragment}"
        for fragment in required
        if fragment not in source
    ]
    if "ConfigDict(extra=\"forbid\")" not in api:
        findings.append("Fast-Loop request schemas must reject unmodeled source payload fields")
    if (
        '"evaluation_source_ref", "evaluation_source_sha256"' not in retention
    ):
        findings.append("Fast-Loop retention tombstones must bind benchmark lineage")
    if (
        "evaluation_source_ref" not in migration
        or "evaluation_source_sha256" not in migration
        or "down_revision = \"c1e8a7d4f209\"" not in migration
    ):
        findings.append("Fast-Loop benchmark lineage migration is incomplete")
    if (
        "ADR-209 pins Fast-Loop patch lineage" not in inventory
        or "unbound_review_required" not in inventory
        or "stale_review_required" not in inventory
    ):
        findings.append("retention inventory must describe Fast-Loop benchmark lineage review")
    return findings


def _source_family_withdrawal_findings() -> list[str]:
    try:
        database = _code_without_comments(ROOT / "packages/core/database.py")
        registry = _code_without_comments(
            ROOT / "packages/plane3_flywheel/source_family_registry.py"
        )
        migration = (ROOT / "migrations/versions/e31c6a9b4d20_bind_withdrawals_to_source_registration.py").read_text(encoding="utf-8")
    except (OSError, SyntaxError, tokenize.TokenError) as exc:
        return [f"cannot parse source-family withdrawal lineage: {type(exc).__name__}"]
    findings = []
    declaration = database.split("source_family_withdrawals = Table(", 1)
    withdrawal_table = declaration[1].split("\n\n", 1)[0] if len(declaration) == 2 else ""
    required = (
        "Column(\"registration_sha256\", String(64), nullable=False)",
        'name="ck_source_family_withdrawal_registration_digest_length"',
    )
    if any(fragment not in withdrawal_table for fragment in required):
        findings.append("source-family withdrawal table lacks its registration digest guard")
    if (
        '"registration_sha256": registration["registration_sha256"]' not in registry
        or 'down_revision = "d8a2f6c419b0"' not in migration
        or "SET registration_sha256 = registration.registration_sha256" not in migration
        or "source_family_withdrawal_registration_insert_guard" not in migration
        or "nullable=False" not in migration
    ):
        findings.append("source-family withdrawal migration is missing its digest backfill or guard")
    return findings


def _withdrawal_cleanup_runbook_findings() -> list[str]:
    """Keep owner instructions aligned with ledger integrity classifications."""
    inventory_path = ROOT / "docs/vision/DATA-RETENTION-AND-REVOCATION-INVENTORY.md"
    runbook_path = ROOT / "docs/runbooks/M4-OWNER-OPERATIONS-REHEARSAL.md"
    try:
        inventory = inventory_path.read_text(encoding="utf-8")
        runbook = runbook_path.read_text(encoding="utf-8")
    except OSError as exc:
        return [f"cannot read withdrawal cleanup owner guidance: {type(exc).__name__}"]
    findings = []
    if "ADR-223–241" not in inventory:
        findings.append("retention inventory must enumerate withdrawal cleanup ADRs 223–241")
    for fragment in (
        "integrity_invalid`/`review_required",
        "timezone-naive event",
        "finish earlier than its matching start",
        "the runtime gate closed",
        "sorted, unique, and disjoint",
        "remain quarantined",
        "response parser rejects duplicate keys, non-finite constants, and excessive",
        "1 MiB from each API response",
        "every attempt in the complete returned history is complete",
        "unresolved or integrity-invalid attempt keeps the summary at `review_required`,",
        "cursor pagination",
        "snapshot count",
        "full append-only ledger",
        "history_truncated",
        "truncated",
    ):
        if fragment not in runbook:
            findings.append(f"M4 owner rehearsal lacks withdrawal cleanup guidance: {fragment}")
    return findings


def _retention_report_runbook_findings() -> list[str]:
    path = ROOT / "docs/runbooks/M4-OWNER-OPERATIONS-REHEARSAL.md"
    try:
        runbook = path.read_text(encoding="utf-8")
    except OSError as exc:
        return [f"cannot read retention report runbook: {type(exc).__name__}"]
    required = (
        "scripts.verify_retention_run_report",
        "regular-file mode on the opened report",
        "8 MiB plus one overflow byte before parsing",
        "rejects duplicate JSON keys,",
        "non-finite number constants, and excessive nesting",
        "accepted top-level statuses are `complete`, `review_required`,",
    )
    return [
        f"M4 owner rehearsal lacks retention report guidance: {fragment}"
        for fragment in required
        if fragment not in runbook
    ]


def main() -> int:
    tenant_tables = {table for table, *_ in _tenant_tables()}
    store_names = _inventory_store_names()
    missing_tables = sorted(tenant_tables - store_names)
    unknown_tables = sorted(store_names - tenant_tables)

    guard_tables = {table for table, _trigger in IMMUTABLE_DELETE_GUARDS}
    missing_guard_stores = sorted(guard_tables - store_names)
    row_findings = _inventory_row_findings()
    retention_guard_findings = (
        _retention_guard_findings()
        + _compare_and_delete_findings()
        + _service_telemetry_findings()
        + _restore_receipt_findings()
        + _purpose_use_operation_findings()
        + _fast_loop_source_findings()
        + _source_family_withdrawal_findings()
        + _withdrawal_cleanup_runbook_findings()
        + _retention_report_runbook_findings()
    )
    if (
        missing_tables
        or unknown_tables
        or missing_guard_stores
        or row_findings
        or retention_guard_findings
    ):
        print("Retention inventory does not match the registered tenant stores.")
        if missing_tables:
            print("Tenant tables missing from inventory: " + ", ".join(missing_tables))
        if unknown_tables:
            print("Inventory identifiers absent from tenant tables: " + ", ".join(unknown_tables))
        if missing_guard_stores:
            print(
                "Tables with immutable delete guards missing from inventory: "
                + ", ".join(missing_guard_stores)
            )
        for finding in row_findings:
            print(f"Invalid retention inventory entry: {finding}")
        for finding in retention_guard_findings:
            print(f"Invalid retention database guard: {finding}")
        return 1

    print(
        "Retention inventory covers "
        f"{len(tenant_tables)} tenant tables and "
        f"{len(guard_tables)} immutable-guarded stores; retention deadline guards match."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
