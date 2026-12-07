"""Run the repo-owned synthetic M4 readiness checks and write a protected receipt.

This runner deliberately excludes live database and provider credentials. Its
result is local software evidence only; it cannot qualify hosted operations.
"""

from __future__ import annotations

import argparse
import copy
from datetime import datetime, timezone
import hashlib
import importlib.metadata
import json
import os
import platform
from pathlib import Path
import re
import stat
import subprocess
import sys
import time

from scripts.import_vaultops_exports import write_private_manifest


ROOT = Path(__file__).resolve().parents[1]
STAGES = (
    (
        "runner_receipt_contract",
        "tests/unit/test_m4_synthetic_rehearsal.py",
    ),
    (
        "source_import_and_provisioning",
        "tests/unit/test_vaultops_read_only_connectors.py",
        "tests/unit/test_vaultops_export_import.py",
        "tests/unit/test_tenant_provisioning.py",
    ),
    (
        "slo_kill_and_pilot_smoke",
        "tests/unit/test_service_slo.py",
        "tests/integration/test_pilot_smoke.py",
        "tests/integration/test_vaultops_writes.py",
        "tests/integration/test_vaultops_outbox.py",
    ),
    (
        "consent_withdrawal_retention_and_restore",
        "tests/unit/test_tito_retention.py",
        "tests/unit/test_vaultops_retention_report.py",
        "tests/unit/test_retention_run_report_verifier.py",
        "tests/unit/test_backup_verification.py",
        "tests/integration/test_purpose_consent.py",
        "tests/integration/test_api.py::test_hosted_citedesk_query_requires_live_exact_snapshot_grant",
        "tests/integration/test_api.py::test_hosted_data_route_gate_matrix_covers_every_registered_operation",
        "tests/integration/test_api.py::test_hosted_purpose_gates_are_documented_in_openapi_and_contract",
        "tests/integration/test_training_purpose.py",
        "tests/integration/test_shadow_decisions.py",
        "tests/integration/test_product_artifact_retention.py",
        "tests/integration/test_trajectory_retention.py",
        "tests/integration/test_forgeproof_retention.py",
        "tests/integration/test_vaultops_releases.py",
    ),
)
EXPECTED_STAGE_NAMES = (
    "fresh_offline_schema_sqlite",
    "fresh_offline_schema_postgresql",
    "hosted_route_matrix_staging",
    "hosted_route_matrix_production",
    "tenant_retention_inventory",
    "tito_request_contract",
    "m4_field_evidence_contract",
    "runner_receipt_contract",
    "source_import_and_provisioning",
    "slo_kill_and_pilot_smoke",
    "consent_withdrawal_retention_and_restore",
    "pilot_preflight_dry_run",
)
EXPECTED_STAGE_SCOPES = {
    "fresh_offline_schema_sqlite": ("fresh offline Alembic DDL rendering", "sqlite"),
    "fresh_offline_schema_postgresql": ("fresh offline Alembic DDL rendering", "postgresql"),
    "hosted_route_matrix_staging": ("live OpenAPI and checked-in contract parity", "staging"),
    "hosted_route_matrix_production": ("live OpenAPI and checked-in contract parity", "production"),
    "tenant_retention_inventory": (
        "registered tenant tables", "immutable-guarded stores", "retention inventory"
    ),
    "tito_request_contract": (
        "TITO capture schemas", "training source manifest", "outcome reference", "OpenAPI contract"
    ),
    "m4_field_evidence_contract": (
        "signed field packet schema", "external trusted keys", "artifact digest and role verification"
    ),
    **{stage[0]: tuple(stage[1:]) for stage in STAGES},
    "pilot_preflight_dry_run": ("scripts/pilot_smoke.py --mode dry-run",),
}
if tuple(EXPECTED_STAGE_SCOPES) != EXPECTED_STAGE_NAMES:
    raise RuntimeError("M4 stage names and canonical stage scopes are inconsistent")
SUMMARY = re.compile(r"(?P<summary>(?:\d+ (?:passed|failed|error|skipped|xfailed|xpassed|warning)s?[, ]*)+)")
EXTERNAL_GATES = (
    {
        "gate": "hosted_postgres_deployment_and_recovery",
        "status": "not_run",
        "owner": ["account_owner", "platform_operator"],
        "owner_action": "Account owner provisions an approved disposable PostgreSQL target with restricted service/operator roles; operator applies migrations and demonstrates forced RLS, cross-tenant denial, backup custody, and restore on the deployed revision.",
        "evidence_required": ["deployed_revision", "restricted_role_inventory", "forced_rls_and_cross_tenant_denial_results", "migration_receipt", "backup_custody_record", "restore_verification_report"],
    },
    {
        "gate": "deployed_route_and_stop_controls",
        "status": "not_run",
        "owner": ["account_owner", "platform_operator"],
        "owner_action": "Account owner deploys the reviewed revision; operator captures live positive/negative route matrix results, no-store behavior, held-route denials, and stop/recovery/escalation evidence.",
        "evidence_required": ["deployed_revision", "live_positive_negative_route_matrix", "no_store_and_held_route_denials", "stop_recovery_escalation_exercise"],
    },
    {
        "gate": "source_authority_and_coverage",
        "status": "not_run",
        "owner": ["account_owner", "source_provider"],
        "owner_action": "Account owner authorizes exact read-only provider scopes and supplies export/completeness evidence for the eligible and consecutive source populations, including extraction windows and freshness.",
        "evidence_required": ["approved_read_only_scope", "source_export_digests", "eligible_and_consecutive_population_counts", "extraction_windows", "freshness_and_pagination_completion"],
    },
    {
        "gate": "alert_receiver_and_on_call",
        "status": "not_run",
        "owner": ["account_owner", "named_on_call"],
        "owner_action": "Account owner supplies an approved receiver and secret custody; named on-call owner acknowledges a live alert and records the stop/escalation and recovery exercise.",
        "evidence_required": ["approved_receiver_identity", "secret_custody_attestation", "live_delivery_receipt", "on_call_acknowledgment", "stop_escalation_recovery_record"],
    },
    {
        "gate": "external_copy_deletion",
        "status": "not_run",
        "owner": ["account_owner", "copy_custodians", "independent_reviewer"],
        "owner_action": "Account owner inventories source providers, backups, logs, exports, and derived artifacts; each custodian returns deletion or retention evidence and an independent reviewer reconciles it against the inventory.",
        "evidence_required": ["copy_inventory", "per_custodian_deletion_or_retention_evidence", "derived_artifact_reconciliation", "independent_review_record"],
    },
    {
        "gate": "exact_token_inference_qualification",
        "status": "not_run",
        "owner": ["platform_operator", "inference_provider"],
        "conditional": "Required only when a TITO learning workflow is proposed.",
        "owner_action": "Operator pins the provider/model and records exact sampled token IDs/logprobs, retry and no-resample behavior, latency, cost, and retention evidence.",
        "evidence_required": ["pinned_provider_model", "exact_token_id_logprob_receipt", "retry_no_resample_results", "latency_and_cost_report", "retention_terms"],
    },
    {
        "gate": "hostile_code_sandbox_qualification",
        "status": "not_run",
        "owner": ["platform_operator", "security_reviewer", "sandbox_provider"],
        "conditional": "Required only when ForgeProof executes untrusted code.",
        "owner_action": "Operator runs an approved hostile-code qualification covering privilege, egress, credentials, resource limits, timeout, cleanup, identity, and artifact handling, with security signoff.",
        "evidence_required": ["pinned_sandbox_image_and_configuration", "hostile_code_test_results", "egress_and_credential_denial_results", "resource_timeout_cleanup_results", "security_signoff"],
    },
    {
        "gate": "partner_study",
        "status": "not_run",
        "owner": ["partner_owner", "independent_finance_adjudicator", "platform_operator"],
        "owner_action": "Partner owner authorizes purpose and retention terms and names an independent finance adjudicator; operator freezes the consecutive cohort and protocol, then records held-out baseline comparison, denominator, reviewer time, cost, deletion rehearsal, and continue/stop decision.",
        "evidence_required": ["signed_purpose_and_retention_terms", "consecutive_cohort_and_frozen_protocol", "independent_outcome_adjudication", "held_out_baseline_comparison", "denominator_reviewer_time_and_cost_accounting", "deletion_rehearsal", "continue_or_stop_decision"],
    },
)


def _run(args: list[str], env: dict[str, str], *, timeout: int = 900) -> tuple[int, str, str]:
    result = subprocess.run(
        args,
        cwd=ROOT,
        env=env,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        timeout=timeout,
        check=False,
    )
    return result.returncode, result.stdout, result.stderr


def _safe_test_environment() -> dict[str, str]:
    env = {
        key: value
        for key, value in os.environ.items()
        if key in {"PATH", "VIRTUAL_ENV", "TMPDIR", "TEMP", "LANG", "LC_ALL"}
    }
    # Keep this rehearsal offline from customer/provider state even when the
    # invoking shell has production credentials configured.
    return env


def _summary(output: str) -> str | None:
    matches = list(SUMMARY.finditer(output))
    return matches[-1].group("summary").strip() if matches else None


def _sha256(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def _git_value(*args: str) -> str:
    result = subprocess.run(
        ["git", *args], cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
        text=True, check=True,
    )
    return result.stdout.strip()


def _git_bytes(*args: str) -> bytes:
    result = subprocess.run(
        ["git", *args], cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
        check=True,
    )
    return result.stdout


def _untracked_source_entries() -> list[dict[str, str | int]]:
    entries = []
    for raw_path in _git_bytes(
        "ls-files", "--others", "--exclude-standard", "-z"
    ).split(b"\0"):
        if not raw_path:
            continue
        relative = Path(os.fsdecode(raw_path))
        if relative.is_absolute() or ".." in relative.parts:
            raise RuntimeError("Git returned an invalid untracked source path")
        path = ROOT / relative
        info = path.lstat()
        if stat.S_ISLNK(info.st_mode):
            kind = "symlink"
            content = os.fsencode(os.readlink(path))
            content_sha256 = _sha256(content)
        elif stat.S_ISREG(info.st_mode):
            kind = "file"
            hasher = hashlib.sha256()
            with path.open("rb") as source:
                for chunk in iter(lambda: source.read(1024 * 1024), b""):
                    hasher.update(chunk)
            content_sha256 = hasher.hexdigest()
        else:
            raise RuntimeError("Untracked source path is not a regular file or symlink")
        entries.append(
            {
                "path": relative.as_posix(),
                "kind": kind,
                "mode": stat.S_IMODE(info.st_mode),
                "content_sha256": content_sha256,
            }
        )
    return sorted(entries, key=lambda entry: entry["path"])


def _workspace_snapshot_sha256(commit: str, branch: str, workspace_state: dict) -> str:
    payload = {
        "repository_commit": commit,
        "branch": branch,
        "worktree_dirty": workspace_state["worktree_dirty"],
        "git_status_sha256": workspace_state["git_status_sha256"],
        "tracked_diff_sha256": workspace_state["tracked_diff_sha256"],
        "untracked_file_count": workspace_state["untracked_file_count"],
        "untracked_files_sha256": workspace_state["untracked_files_sha256"],
    }
    canonical = json.dumps(payload, sort_keys=True, separators=(",", ":"))
    return _sha256(canonical.encode("utf-8"))


def _workspace_state(*, commit: str, branch: str) -> dict:
    """Hash tracked and untracked source state without copying source into the receipt."""
    status = _git_bytes(
        "status", "--porcelain=v1", "-z", "--untracked-files=all",
        "--ignore-submodules=none",
    )
    tracked_diff = _git_bytes(
        "diff", "--no-ext-diff", "--no-textconv", "--binary",
        "--submodule=diff", "HEAD", "--",
    )
    untracked = _untracked_source_entries()
    untracked_canonical = json.dumps(
        untracked, sort_keys=True, separators=(",", ":")
    )
    state = {
        "worktree_dirty": bool(status),
        "git_status_sha256": _sha256(status),
        "tracked_diff_sha256": _sha256(tracked_diff),
        "untracked_file_count": len(untracked),
        "untracked_files_sha256": _sha256(untracked_canonical.encode("utf-8")),
    }
    state["source_snapshot_sha256"] = _workspace_snapshot_sha256(
        commit, branch, state
    )
    return state


def _schema_heads() -> list[str]:
    code, stdout, _stderr = _run([sys.executable, "-m", "alembic", "heads"], _safe_test_environment(), timeout=60)
    if code != 0:
        raise RuntimeError("Unable to determine Alembic schema heads")
    return sorted(line.split()[0] for line in stdout.splitlines() if line.strip())


def _toolchain_fingerprint() -> dict[str, str]:
    """Return a credential-free fingerprint of inputs that affect execution."""
    lockfile = ROOT / "uv.lock"
    if not lockfile.is_file():
        raise RuntimeError("M4 rehearsal requires the checked-in uv.lock")
    installed = sorted(
        f"{distribution.metadata.get('Name', '').lower()}=={distribution.version}"
        for distribution in importlib.metadata.distributions()
        if distribution.metadata.get("Name")
    )
    return {
        "python_implementation": platform.python_implementation(),
        "python_version": platform.python_version(),
        "project_manifest_sha256": _sha256((ROOT / "pyproject.toml").read_bytes()),
        "lockfile_sha256": _sha256(lockfile.read_bytes()),
        "installed_distributions_sha256": _sha256("\n".join(installed).encode("utf-8")),
    }


def _protected_output_path(value: Path) -> Path:
    output = value.expanduser().resolve()
    try:
        output.relative_to(ROOT)
    except ValueError:
        pass
    else:
        raise ValueError("M4 rehearsal evidence must be written outside the repository")
    if not output.parent.is_dir() or output.exists():
        raise ValueError("Evidence parent must exist and output must not already exist")
    return output


def _stage_record(
    name: str,
    command: list[str],
    env: dict[str, str],
    *,
    scope: list[str],
) -> dict:
    started = datetime.now(timezone.utc).isoformat()
    try:
        code, stdout, stderr = _run(command, env)
    except subprocess.TimeoutExpired as exc:
        stdout = exc.stdout.decode(errors="replace") if isinstance(exc.stdout, bytes) else (exc.stdout or "")
        stderr = exc.stderr.decode(errors="replace") if isinstance(exc.stderr, bytes) else (exc.stderr or "")
        code = 124
    except OSError as exc:
        stdout = ""
        stderr = type(exc).__name__
        code = 127
    combined = (stdout + "\n" + stderr).encode("utf-8", errors="replace")
    return {
        "name": name,
        "scope": scope,
        "command_sha256": _sha256(
            json.dumps(command, separators=(",", ":")).encode("utf-8")
        ),
        "status": "pass" if code == 0 else "fail",
        "exit_code": code,
        "summary": _summary(stdout + "\n" + stderr),
        "output_sha256": _sha256(combined),
        "started_at": started,
        "finished_at": datetime.now(timezone.utc).isoformat(),
    }


def build_rehearsal_report(
    *,
    commit: str,
    branch: str,
    heads: list[str],
    stages: list[dict],
    expected_stage_names: tuple[str, ...] | None = None,
    toolchain: dict[str, str] | None = None,
    workspace_state: dict | None = None,
) -> dict:
    actual_stage_names = tuple(
        stage.get("name") if isinstance(stage, dict) else None for stage in stages
    )
    expected_names = EXPECTED_STAGE_NAMES
    if expected_stage_names is not None and tuple(expected_stage_names) != EXPECTED_STAGE_NAMES:
        raise ValueError("M4 rehearsal cannot override the canonical stage inventory")
    stage_inventory_complete = bool(expected_names) and actual_stage_names == expected_names
    workspace_state = workspace_state or _workspace_state(commit=commit, branch=branch)
    report = {
        "format": "agent-os-m4-synthetic-rehearsal/v5",
        "mode": "repo_synthetic_only",
        "repository_commit": commit,
        "branch": branch,
        "workspace_state": copy.deepcopy(workspace_state),
        "toolchain": dict(toolchain or _toolchain_fingerprint()),
        "alembic_heads": list(heads),
        "expected_stage_names": list(expected_names),
        "stages": copy.deepcopy(stages),
        "repo_synthetic_status": (
            "pass"
            if stage_inventory_complete
            and all(
                isinstance(stage, dict) and stage.get("status") == "pass"
                for stage in stages
            )
            else "fail"
        ),
        "hosted_field_readiness": "not_assessed",
        "external_gates": copy.deepcopy(EXTERNAL_GATES),
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    canonical = json.dumps(report, sort_keys=True, separators=(",", ":"))
    report["evidence_sha256"] = _sha256(canonical.encode("utf-8"))
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True, help="New protected evidence JSON path outside the repository")
    args = parser.parse_args()
    try:
        output = _protected_output_path(args.out)
        commit = _git_value("rev-parse", "HEAD")
        branch = _git_value("branch", "--show-current")
        workspace_state = _workspace_state(commit=commit, branch=branch)
        heads = _schema_heads()
        toolchain = _toolchain_fingerprint()
    except (OSError, subprocess.CalledProcessError, ValueError, RuntimeError) as exc:
        parser.error(str(exc))

    env = _safe_test_environment()
    stage_results = []
    for dialect in ("sqlite", "postgresql"):
        command = [
            sys.executable,
            "-m",
            "alembic",
            "-x",
            f"offline_dialect={dialect}",
            "upgrade",
            "head",
            "--sql",
        ]
        stage_results.append(
            _stage_record(
                f"fresh_offline_schema_{dialect}",
                command,
                env,
                scope=list(EXPECTED_STAGE_SCOPES[f"fresh_offline_schema_{dialect}"]),
            )
        )
    for hosted_environment in ("staging", "production"):
        command = [
            sys.executable,
            "-m",
            "scripts.audit_hosted_route_matrix",
            "--environment",
            hosted_environment,
        ]
        stage_results.append(
            _stage_record(
                f"hosted_route_matrix_{hosted_environment}",
                command,
                env,
                scope=list(EXPECTED_STAGE_SCOPES[f"hosted_route_matrix_{hosted_environment}"]),
            )
        )
    for name, module, scope in (
        (
            "tenant_retention_inventory",
            "scripts.audit_retention_inventory",
            list(EXPECTED_STAGE_SCOPES["tenant_retention_inventory"]),
        ),
        (
            "tito_request_contract",
            "scripts.audit_tito_request_contract",
            list(EXPECTED_STAGE_SCOPES["tito_request_contract"]),
        ),
        (
            "m4_field_evidence_contract",
            "scripts.audit_m4_field_evidence_contract",
            list(EXPECTED_STAGE_SCOPES["m4_field_evidence_contract"]),
        ),
    ):
        stage_results.append(
            _stage_record(
                name,
                [sys.executable, "-m", module],
                env,
                scope=list(EXPECTED_STAGE_SCOPES[name]),
            )
        )
    for stage in STAGES:
        stage_results.append(
            _stage_record(
                stage[0],
                [sys.executable, "-m", "pytest", "-q", *stage[1:]],
                env,
                scope=list(EXPECTED_STAGE_SCOPES[stage[0]]),
            )
        )
    stage_results.append(
        _stage_record(
            "pilot_preflight_dry_run",
            [sys.executable, "scripts/pilot_smoke.py", "--mode", "dry-run"],
            env,
            scope=list(EXPECTED_STAGE_SCOPES["pilot_preflight_dry_run"]),
        )
    )
    try:
        stage_names = tuple(stage.get("name") for stage in stage_results)
        if stage_names != EXPECTED_STAGE_NAMES:
            raise RuntimeError("M4 rehearsal did not execute its complete declared stage inventory")
        if (
            _git_value("rev-parse", "HEAD") != commit
            or _git_value("branch", "--show-current") != branch
            or _workspace_state(commit=commit, branch=branch) != workspace_state
        ):
            raise RuntimeError("Repository source state changed during the M4 synthetic rehearsal")
        if _schema_heads() != heads:
            raise RuntimeError("Alembic schema heads changed during the M4 synthetic rehearsal")
        if _toolchain_fingerprint() != toolchain:
            raise RuntimeError("Python toolchain or locked dependencies changed during the M4 synthetic rehearsal")
        report = build_rehearsal_report(
            commit=commit,
            branch=branch,
            heads=heads,
            stages=stage_results,
            expected_stage_names=EXPECTED_STAGE_NAMES,
            toolchain=toolchain,
            workspace_state=workspace_state,
        )
        write_private_manifest(output, report)
    except (OSError, RuntimeError, subprocess.CalledProcessError) as exc:
        parser.error(str(exc))
    print(
        f"M4 repo-synthetic status: {report['repo_synthetic_status']}; "
        f"evidence_sha256={report['evidence_sha256']}"
    )
    return 0 if report["repo_synthetic_status"] == "pass" else 1


if __name__ == "__main__":
    raise SystemExit(main())
