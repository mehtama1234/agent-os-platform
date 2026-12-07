"""Collect and inventory M4 field-evidence artifacts with fail-closed custody checks.

Pure Python stdlib CLI and importable module. This tool inventories local M4
evidence files, enforces regular-file (no symlinks), mode-0600, and 8 MiB
bounded-read custody checks, computes deterministic SHA-256 digests, and reports
missing required gates.

Governance boundary:
- NEVER fabricates signatures, credentials, or external approvals.
- ALWAYS emits ``"m4_field_gate_cleared": False``. Clearing M4 requires external
  Ed25519 signing and distinct reviewer verification via the canonical verifier
  (``scripts/verify_m4_field_evidence_packet.py``).
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import stat
import sys
from typing import Any


INVENTORY_FORMAT = "agent-os-m4-evidence-inventory/v1"
MAX_EVIDENCE_BYTES = 8 * 1024 * 1024  # 8 MiB bounded read
REQUIRED_FILE_MODE = 0o600
CANONICAL_VERIFIER = "scripts/verify_m4_field_evidence_packet.py"

# Canonical 5 required + 2 conditional M4 gates (matches audit_m4_field_evidence_contract.py)
REQUIRED_M4_GATES: tuple[str, ...] = (
    "hosted_postgres_deployment_and_recovery",
    "deployed_route_and_stop_controls",
    "source_authority_and_coverage",
    "alert_receiver_and_on_call",
    "external_copy_deletion",
)
CONDITIONAL_M4_GATES: tuple[str, ...] = (
    "exact_token_inference_qualification",
    "hostile_code_sandbox_qualification",
)
ALL_M4_GATES: tuple[str, ...] = REQUIRED_M4_GATES + CONDITIONAL_M4_GATES


def _discover_gate_candidates(root: Path, gate: str) -> list[Path]:
    """Return deterministic sorted candidate paths for a given M4 gate."""
    candidates: list[Path] = []
    seen: set[str] = set()

    gate_path = root / gate
    if os.path.lexists(gate_path):
        st = os.lstat(gate_path)
        if stat.S_ISLNK(st.st_mode):
            candidates.append(gate_path)
            seen.add(gate_path.name)
        elif stat.S_ISDIR(st.st_mode):
            for entry in sorted(gate_path.iterdir(), key=lambda p: p.name):
                rel = entry.relative_to(root).as_posix()
                if rel not in seen:
                    candidates.append(entry)
                    seen.add(rel)
        else:
            candidates.append(gate_path)
            seen.add(gate_path.name)

    prefix = f"{gate}."
    for entry in sorted(root.iterdir(), key=lambda p: p.name):
        if entry.name.startswith(prefix):
            rel = entry.relative_to(root).as_posix()
            if rel not in seen:
                candidates.append(entry)
                seen.add(rel)

    return candidates


def _bounded_read_and_digest(path: Path) -> tuple[int | None, str | None, str | None]:
    """Read a regular file without following symlinks up to MAX_EVIDENCE_BYTES."""
    flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0)
    try:
        fd = os.open(path, flags)
    except OSError as exc:
        return None, None, f"open_failed:{type(exc).__name__}"

    try:
        fd_stat = os.fstat(fd)
        if not stat.S_ISREG(fd_stat.st_mode):
            return None, None, "non_regular_file_violation"

        hasher = hashlib.sha256()
        total = 0
        with os.fdopen(fd, "rb", closefd=True) as handle:
            while True:
                remaining = (MAX_EVIDENCE_BYTES + 1) - total
                chunk = handle.read(min(65536, remaining))
                if not chunk:
                    break
                total += len(chunk)
                if total > MAX_EVIDENCE_BYTES:
                    return total, None, "size_limit_violation"
                hasher.update(chunk)
        return total, hasher.hexdigest(), None
    except OSError as exc:
        return None, None, f"read_failed:{type(exc).__name__}"


def _inspect_artifact(root: Path, path: Path, gate: str) -> dict[str, Any]:
    """Inspect one evidence artifact file without following symlinks."""
    rel_path = path.relative_to(root).as_posix()
    violations: list[str] = []

    try:
        st = os.lstat(path)
    except OSError as exc:
        return {
            "gate": gate,
            "relative_path": rel_path,
            "mode": None,
            "size_bytes": None,
            "sha256": None,
            "valid": False,
            "violations": [f"stat_failed:{type(exc).__name__}"],
        }

    mode = stat.S_IMODE(st.st_mode)
    mode_str = f"{mode:04o}"

    if stat.S_ISLNK(st.st_mode):
        return {
            "gate": gate,
            "relative_path": rel_path,
            "mode": mode_str,
            "size_bytes": None,
            "sha256": None,
            "valid": False,
            "violations": ["symlink_violation"],
        }

    if not stat.S_ISREG(st.st_mode):
        return {
            "gate": gate,
            "relative_path": rel_path,
            "mode": mode_str,
            "size_bytes": None,
            "sha256": None,
            "valid": False,
            "violations": ["non_regular_file_violation"],
        }

    if mode != REQUIRED_FILE_MODE:
        violations.append("permission_violation")

    size_bytes, digest, read_error = _bounded_read_and_digest(path)
    if read_error is not None:
        violations.append(read_error)

    return {
        "gate": gate,
        "relative_path": rel_path,
        "mode": mode_str,
        "size_bytes": size_bytes,
        "sha256": digest,
        "valid": len(violations) == 0,
        "violations": violations,
    }


def collect_evidence_inventory(
    evidence_dir: Path,
    required_gates: list[str] | None = None,
) -> dict[str, Any]:
    """Scan ``evidence_dir`` for M4 gate artifacts and return a fail-closed inventory.

    Always sets ``"m4_field_gate_cleared": False`` because external Ed25519
    signature verification and distinct reviewer signoff are performed separately
    by ``scripts/verify_m4_field_evidence_packet.py``.
    """
    root = Path(evidence_dir)
    target_required = (
        list(required_gates) if required_gates is not None else list(REQUIRED_M4_GATES)
    )
    conditional_list = [g for g in CONDITIONAL_M4_GATES if g not in target_required]

    evidence_dir_violations: list[dict[str, Any]] = []
    if not os.path.lexists(root):
        evidence_dir_violations.append(
            {
                "gate": None,
                "relative_path": ".",
                "code": "evidence_dir_missing",
                "detail": "evidence directory does not exist",
            }
        )
    else:
        root_stat = os.lstat(root)
        if stat.S_ISLNK(root_stat.st_mode):
            evidence_dir_violations.append(
                {
                    "gate": None,
                    "relative_path": ".",
                    "code": "symlink_violation",
                    "detail": "evidence directory must not be a symlink",
                }
            )
        elif not stat.S_ISDIR(root_stat.st_mode):
            evidence_dir_violations.append(
                {
                    "gate": None,
                    "relative_path": ".",
                    "code": "evidence_dir_not_directory",
                    "detail": "evidence path is not a directory",
                }
            )

    gates_report: dict[str, dict[str, Any]] = {}
    missing_gates: list[str] = []
    permission_violations: list[dict[str, Any]] = []
    all_violations: list[dict[str, Any]] = list(evidence_dir_violations)

    if evidence_dir_violations:
        for gate in target_required:
            missing_gates.append(gate)
            gates_report[gate] = {
                "required": True,
                "status": "missing",
                "artifacts": [],
                "violations": ["evidence_dir_unavailable"],
            }
        for gate in conditional_list:
            gates_report[gate] = {
                "required": False,
                "status": "absent_conditional",
                "artifacts": [],
                "violations": [],
            }
    else:
        ordered_gates = target_required + conditional_list
        required_set = set(target_required)
        for gate in ordered_gates:
            is_required = gate in required_set
            candidates = _discover_gate_candidates(root, gate)
            if not candidates:
                if is_required:
                    missing_gates.append(gate)
                    gates_report[gate] = {
                        "required": True,
                        "status": "missing",
                        "artifacts": [],
                        "violations": ["missing_gate_evidence"],
                    }
                else:
                    gates_report[gate] = {
                        "required": False,
                        "status": "absent_conditional",
                        "artifacts": [],
                        "violations": [],
                    }
                continue

            artifacts: list[dict[str, Any]] = []
            gate_violation_codes: list[str] = []
            for candidate in candidates:
                record = _inspect_artifact(root, candidate, gate)
                artifacts.append(record)
                for code in record["violations"]:
                    gate_violation_codes.append(code)
                    detail = (
                        f"expected mode 0600, got {record['mode']}"
                        if code == "permission_violation"
                        else code
                    )
                    violation_entry = {
                        "gate": gate,
                        "relative_path": record["relative_path"],
                        "code": code,
                        "detail": detail,
                    }
                    all_violations.append(violation_entry)
                    if code == "permission_violation":
                        permission_violations.append(
                            {
                                "gate": gate,
                                "relative_path": record["relative_path"],
                                "mode": record["mode"],
                                "expected_mode": "0600",
                                "code": "permission_violation",
                            }
                        )

            status = "collected" if not gate_violation_codes else "invalid"
            gates_report[gate] = {
                "required": is_required,
                "status": status,
                "artifacts": artifacts,
                "violations": gate_violation_codes,
            }

    inventory_complete = (
        len(evidence_dir_violations) == 0
        and len(missing_gates) == 0
        and len(all_violations) == 0
    )

    return {
        "format": INVENTORY_FORMAT,
        "evidence_dir": str(root),
        "required_file_mode": f"{REQUIRED_FILE_MODE:04o}",
        "max_evidence_bytes": MAX_EVIDENCE_BYTES,
        "required_gates": target_required,
        "conditional_gates": conditional_list,
        "missing_gates": missing_gates,
        "permission_violations": permission_violations,
        "violations": all_violations,
        "gates": gates_report,
        "inventory_complete": inventory_complete,
        # Honest boundary: local file inventory NEVER clears M4 without external
        # Ed25519 signature verification and distinct reviewer signoff.
        "m4_field_gate_cleared": False,
        "verification_boundary": "inventory_only_requires_external_ed25519_verification",
        "canonical_verifier": CANONICAL_VERIFIER,
    }


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Inventory M4 field-evidence artifacts under mode-0600 custody without "
            "fabricating signatures or clearing M4."
        )
    )
    parser.add_argument(
        "--evidence-dir",
        required=True,
        type=Path,
        help="Path to the out-of-repo M4 evidence directory.",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        dest="as_json",
        help="Emit the complete inventory report as canonical JSON.",
    )
    parser.add_argument(
        "--include-conditional",
        action="store_true",
        help="Also require the 2 conditional M4 gates in addition to the 5 required gates.",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = _build_parser()
    args = parser.parse_args(argv)
    required = list(ALL_M4_GATES) if args.include_conditional else list(REQUIRED_M4_GATES)
    report = collect_evidence_inventory(args.evidence_dir, required_gates=required)

    if args.as_json:
        print(json.dumps(report, indent=2, sort_keys=True))
    else:
        status_label = "COMPLETE" if report["inventory_complete"] else "INCOMPLETE"
        print(
            f"M4 evidence inventory: {status_label} "
            f"(missing_gates={len(report['missing_gates'])}, "
            f"violations={len(report['violations'])}, "
            f"m4_field_gate_cleared={report['m4_field_gate_cleared']})"
        )
        if report["missing_gates"]:
            print("Missing required gates:", ", ".join(report["missing_gates"]))
        for violation in report["violations"]:
            print(
                f"Violation [{violation['code']}] "
                f"gate={violation['gate']} path={violation['relative_path']}: "
                f"{violation['detail']}"
            )

    return 0 if report["inventory_complete"] else 1


if __name__ == "__main__":
    sys.exit(main())
