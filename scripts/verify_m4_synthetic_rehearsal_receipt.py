"""Verify the structure and evidence digest of a protected M4 receipt."""

from __future__ import annotations

import argparse
from copy import deepcopy
from datetime import datetime
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys

from scripts.run_m4_synthetic_rehearsal import (
    EXPECTED_STAGE_NAMES,
    EXPECTED_STAGE_SCOPES,
    EXTERNAL_GATES,
    _git_value,
    _workspace_snapshot_sha256,
    _workspace_state,
)


SHA256 = re.compile(r"^[0-9a-f]{64}$")
GIT_SHA1 = re.compile(r"^[0-9a-f]{40}$")
TOOLCHAIN_DIGEST_FIELDS = {
    "project_manifest_sha256",
    "lockfile_sha256",
    "installed_distributions_sha256",
}
MAX_RECEIPT_BYTES = 8 * 1024 * 1024


def _unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("JSON object contains duplicate keys")
        result[key] = value
    return result


def _reject_constant(value: str):
    raise ValueError(f"JSON constant {value} is unsupported")


def _aware_timestamp(value, field: str) -> datetime:
    if not isinstance(value, str):
        raise ValueError(f"receipt field {field} is malformed")
    try:
        timestamp = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        raise ValueError(f"receipt field {field} is malformed") from None
    if timestamp.tzinfo is None or timestamp.utcoffset() is None:
        raise ValueError(f"receipt field {field} lacks a timezone")
    return timestamp


def verify_receipt(path: Path, *, check_current_source_state: bool = False) -> dict:
    """Validate a stored M4 receipt and return its parsed report."""
    try:
        with path.open("rb") as source:
            raw = source.read(MAX_RECEIPT_BYTES + 1)
    except OSError:
        raise ValueError("receipt is unreadable JSON") from None
    if len(raw) > MAX_RECEIPT_BYTES:
        raise ValueError("receipt exceeds the 8 MiB limit")
    try:
        report = json.loads(
            raw, object_pairs_hook=_unique_object, parse_constant=_reject_constant
        )
    except (UnicodeDecodeError, json.JSONDecodeError, RecursionError, ValueError):
        raise ValueError("receipt is unreadable JSON") from None
    if not isinstance(report, dict):
        raise ValueError("receipt must be a JSON object")
    expected_report_fields = {
        "format",
        "mode",
        "repository_commit",
        "branch",
        "workspace_state",
        "toolchain",
        "alembic_heads",
        "expected_stage_names",
        "stages",
        "repo_synthetic_status",
        "hosted_field_readiness",
        "external_gates",
        "created_at",
        "evidence_sha256",
    }
    if set(report) != expected_report_fields:
        raise ValueError("receipt fields do not match the supported v5 schema")
    evidence_digest = report.get("evidence_sha256")
    if not isinstance(evidence_digest, str) or not SHA256.fullmatch(evidence_digest):
        raise ValueError("receipt evidence digest is malformed")
    digest_input = dict(report)
    del digest_input["evidence_sha256"]
    canonical = json.dumps(digest_input, sort_keys=True, separators=(",", ":"))
    if hashlib.sha256(canonical.encode("utf-8")).hexdigest() != evidence_digest:
        raise ValueError("receipt evidence digest does not match its contents")

    if report.get("format") != "agent-os-m4-synthetic-rehearsal/v5":
        raise ValueError("receipt format is not supported")
    if report.get("mode") != "repo_synthetic_only":
        raise ValueError("receipt mode is not repo-synthetic")
    if not isinstance(report.get("repository_commit"), str) or not GIT_SHA1.fullmatch(
        report["repository_commit"]
    ):
        raise ValueError("receipt repository commit is malformed")
    if not isinstance(report.get("branch"), str):
        raise ValueError("receipt branch is malformed")
    workspace_state = report.get("workspace_state")
    expected_workspace_fields = {
        "worktree_dirty",
        "git_status_sha256",
        "tracked_diff_sha256",
        "untracked_file_count",
        "untracked_files_sha256",
        "source_snapshot_sha256",
    }
    if not isinstance(workspace_state, dict) or set(workspace_state) != expected_workspace_fields:
        raise ValueError("receipt workspace source-state fingerprint is malformed")
    if not isinstance(workspace_state.get("worktree_dirty"), bool):
        raise ValueError("receipt workspace dirty-state flag is malformed")
    if (
        not isinstance(workspace_state.get("untracked_file_count"), int)
        or isinstance(workspace_state.get("untracked_file_count"), bool)
        or workspace_state["untracked_file_count"] < 0
    ):
        raise ValueError("receipt untracked source count is malformed")
    workspace_digest_fields = (
        "git_status_sha256",
        "tracked_diff_sha256",
        "untracked_files_sha256",
        "source_snapshot_sha256",
    )
    if any(
        not isinstance(workspace_state.get(field), str)
        or not SHA256.fullmatch(workspace_state[field])
        for field in workspace_digest_fields
    ):
        raise ValueError("receipt workspace source-state digest is malformed")
    expected_snapshot_sha256 = _workspace_snapshot_sha256(
        report["repository_commit"], report["branch"], workspace_state
    )
    if workspace_state["source_snapshot_sha256"] != expected_snapshot_sha256:
        raise ValueError("receipt workspace source-state digest does not match its components")
    empty_sha256 = hashlib.sha256(b"").hexdigest()
    if workspace_state["worktree_dirty"] != (
        workspace_state["git_status_sha256"] != empty_sha256
        or workspace_state["untracked_file_count"] > 0
    ):
        raise ValueError("receipt workspace dirty-state flag disagrees with its inventory")
    if not workspace_state["worktree_dirty"] and (
        workspace_state["tracked_diff_sha256"] != empty_sha256
        or workspace_state["untracked_files_sha256"]
        != hashlib.sha256(b"[]").hexdigest()
    ):
        raise ValueError("clean receipt workspace contains source changes")
    if check_current_source_state:
        try:
            current_commit = _git_value("rev-parse", "HEAD")
            current_branch = _git_value("branch", "--show-current")
            current_state = _workspace_state(
                commit=current_commit,
                branch=current_branch,
            )
        except (OSError, RuntimeError, subprocess.CalledProcessError):
            raise ValueError("current repository source state is unavailable") from None
        if (
            current_commit != report["repository_commit"]
            or current_branch != report["branch"]
            or current_state != workspace_state
        ):
            raise ValueError("receipt source snapshot does not match the current repository")
    heads = report.get("alembic_heads")
    if not isinstance(heads, list) or not heads or any(
        not isinstance(head, str) or not head for head in heads
    ):
        raise ValueError("receipt Alembic heads are malformed")
    _aware_timestamp(report.get("created_at"), "created_at")

    toolchain = report.get("toolchain")
    expected_toolchain_fields = TOOLCHAIN_DIGEST_FIELDS | {
        "python_implementation",
        "python_version",
    }
    if not isinstance(toolchain, dict) or set(toolchain) != expected_toolchain_fields:
        raise ValueError("receipt toolchain fingerprint is malformed")
    if any(
        not isinstance(toolchain.get(key), str) or not toolchain[key]
        for key in ("python_implementation", "python_version")
    ) or any(
        not isinstance(toolchain.get(key), str) or not SHA256.fullmatch(toolchain[key])
        for key in TOOLCHAIN_DIGEST_FIELDS
    ):
        raise ValueError("receipt toolchain fingerprint is malformed")

    expected_names = list(EXPECTED_STAGE_NAMES)
    if report.get("expected_stage_names") != expected_names:
        raise ValueError("receipt expected-stage inventory is not canonical")
    stages = report.get("stages")
    if not isinstance(stages, list) or [
        stage.get("name") if isinstance(stage, dict) else None for stage in stages
    ] != expected_names:
        raise ValueError("receipt stages do not match the canonical inventory")
    all_stages_pass = True
    expected_stage_fields = {
        "name",
        "scope",
        "command_sha256",
        "status",
        "exit_code",
        "summary",
        "output_sha256",
        "started_at",
        "finished_at",
    }
    for stage in stages:
        if not isinstance(stage, dict) or set(stage) != expected_stage_fields:
            raise ValueError("receipt contains a malformed stage record")
        if (
            not isinstance(stage.get("scope"), list)
            or any(not isinstance(scope_item, str) for scope_item in stage["scope"])
            or stage["scope"] != list(EXPECTED_STAGE_SCOPES[stage["name"]])
            or not isinstance(stage.get("status"), str)
            or stage["status"] not in {"pass", "fail"}
            or not isinstance(stage.get("exit_code"), int)
            or isinstance(stage.get("exit_code"), bool)
            or not isinstance(stage.get("command_sha256"), str)
            or not SHA256.fullmatch(stage["command_sha256"])
            or not isinstance(stage.get("output_sha256"), str)
            or not SHA256.fullmatch(stage["output_sha256"])
            or (stage.get("summary") is not None and not isinstance(stage["summary"], str))
        ):
            raise ValueError("receipt contains a malformed stage record")
        started = _aware_timestamp(stage.get("started_at"), "stage.started_at")
        finished = _aware_timestamp(stage.get("finished_at"), "stage.finished_at")
        if finished < started:
            raise ValueError("receipt stage finishes before it starts")
        stage_passed = stage["exit_code"] == 0
        if (stage["status"] == "pass") != stage_passed:
            raise ValueError("receipt stage status disagrees with its exit code")
        all_stages_pass &= stage_passed

    expected_status = "pass" if all_stages_pass else "fail"
    if report.get("repo_synthetic_status") != expected_status:
        raise ValueError("receipt summary status disagrees with its stage results")
    if report.get("hosted_field_readiness") != "not_assessed":
        raise ValueError("repo-synthetic receipt cannot establish hosted readiness")
    if report.get("external_gates") != deepcopy(list(EXTERNAL_GATES)):
        raise ValueError("receipt external-gate inventory is not canonical")
    if any(gate.get("status") != "not_run" for gate in report["external_gates"]):
        raise ValueError("repo-synthetic receipt cannot mark external gates as run")
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("receipt", type=Path, help="Protected M4 synthetic receipt JSON")
    parser.add_argument(
        "--check-current-source-state",
        action="store_true",
        help="also require the current checkout to match the receipt's source snapshot",
    )
    args = parser.parse_args()
    try:
        report = verify_receipt(
            args.receipt.expanduser(),
            check_current_source_state=args.check_current_source_state,
        )
    except ValueError as exc:
        parser.error(str(exc))
    print(
        "M4 receipt integrity verified: "
        f"repo_synthetic_status={report['repo_synthetic_status']}; "
        f"evidence_sha256={report['evidence_sha256']}"
        + (
            "; current_source_state=matched"
            if args.check_current_source_state
            else ""
        )
    )
    return 0 if report["repo_synthetic_status"] == "pass" else 1


if __name__ == "__main__":
    raise SystemExit(main())
