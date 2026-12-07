"""Keep local VaultOps economics from being mistaken for M5 acceptance."""

from __future__ import annotations

import ast
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
EXPECTED_EVIDENCE_ASSURANCE = {
    "source_authority": "owner_attested_unverified",
    "sampling_completeness": "owner_attested_unverified",
    "finance_outcomes": "adjudicator_attested_unverified",
    "cost_and_reviewer_time": "operator_attested_unverified",
    "independent_external_review": "not_run",
    "external_m5_acceptance": "not_established",
}


def _assignment_dict(tree: ast.AST, name: str) -> dict[str, object] | None:
    for node in ast.walk(tree):
        if not isinstance(node, (ast.Assign, ast.AnnAssign)):
            continue
        targets = node.targets if isinstance(node, ast.Assign) else [node.target]
        value = node.value
        if not any(isinstance(target, ast.Name) and target.id == name for target in targets):
            continue
        if not isinstance(value, ast.Dict):
            return None
        result = {}
        for key, item in zip(value.keys, value.values, strict=True):
            if not isinstance(key, ast.Constant) or not isinstance(key.value, str):
                return None
            if not isinstance(item, ast.Constant):
                return None
            result[key.value] = item.value
        return result
    return None


def _return_dicts(tree: ast.AST) -> list[dict[str, object]]:
    found = []
    for node in ast.walk(tree):
        if not isinstance(node, ast.Return) or not isinstance(node.value, ast.Dict):
            continue
        result = {}
        for key, value in zip(node.value.keys, node.value.values, strict=True):
            if not isinstance(key, ast.Constant) or not isinstance(key.value, str):
                continue
            if isinstance(value, ast.Constant):
                result[key.value] = value.value
        found.append(result)
    return found


def audit() -> list[str]:
    findings = []
    handoff_path = ROOT / "scripts/verify_vaultops_economics_handoff.py"
    economics_path = ROOT / "scripts/pilot_economics.py"
    try:
        handoff_tree = ast.parse(handoff_path.read_text(encoding="utf-8"))
        economics_tree = ast.parse(economics_path.read_text(encoding="utf-8"))
        economics_source = economics_path.read_text(encoding="utf-8")
        template = (ROOT / "docs/vision/VAULTOPS-M5-STUDY-REPORT-TEMPLATE.md").read_text(
            encoding="utf-8"
        )
        runbook = (ROOT / "docs/vision/VAULTOPS-PILOT-RUNBOOK.md").read_text(
            encoding="utf-8"
        )
        intake = (ROOT / "docs/partners/DESIGN-PARTNER-INTAKE-AND-STUDY-TEMPLATE.md").read_text(
            encoding="utf-8"
        )
        ci = (ROOT / ".github/workflows/ci.yml").read_text(encoding="utf-8")
    except (OSError, SyntaxError) as exc:
        return [f"cannot audit M5 acceptance boundary: {type(exc).__name__}"]

    if _assignment_dict(handoff_tree, "EXPECTED_EVIDENCE_ASSURANCE") != EXPECTED_EVIDENCE_ASSURANCE:
        findings.append("VaultOps handoff assurance must remain explicitly unverified")
    handoff_returns = _return_dicts(handoff_tree)
    if not any(
        result.get("external_m5_acceptance") == "not_established"
        and result.get("validation_basis") == "local_digest_consistency_and_one_to_one_case_join"
        for result in handoff_returns
    ):
        findings.append("VaultOps handoff must not establish external M5 acceptance")
    economics_returns = _return_dicts(economics_tree)
    if not any(
        result.get("external_m5_acceptance") == "not_established"
        and result.get("outcome_verification_basis")
        == "operator_attested_not_independently_verified"
        for result in economics_returns
    ):
        findings.append("pilot economics must not label operator outcomes as independent M5 proof")
    for required in (
        "MAX_INPUT_BYTES = 4 * 1024 * 1024",
        "source.read(MAX_INPUT_BYTES + 1)",
        "stat.S_IMODE(metadata.st_mode) & 0o077",
        "object_pairs_hook=_unique_object",
        "parse_constant=_reject_constant",
        "RecursionError",
        "os.O_EXCL",
        "os.fchmod(descriptor, stat.S_IRUSR | stat.S_IWUSR)",
        "parser.add_argument(\"--report-out\", required=True",
        "report_sha256={report_sha256}",
    ):
        if required not in economics_source:
            findings.append(f"pilot economics protected I/O contract lacks {required}")
    if "print(json.dumps(report" in economics_source:
        findings.append("pilot economics must not write per-case evidence to stdout")
    for required in (
        "MAX_INPUT_BYTES = 16 * 1024 * 1024",
        "source.read(MAX_INPUT_BYTES + 1)",
        "stat.S_IMODE(metadata.st_mode) & 0o077",
        "object_pairs_hook=_unique_object",
        "parse_constant=_reject_constant",
        'parser.add_argument("--output", required=True',
        "os.O_EXCL",
        "os.fchmod(descriptor, stat.S_IRUSR | stat.S_IWUSR)",
        "report_sha256={report_sha256}",
    ):
        if required not in handoff_path.read_text(encoding="utf-8"):
            findings.append(f"VaultOps handoff protected I/O contract lacks {required}")
    handoff_source = handoff_path.read_text(encoding="utf-8")
    if "sys.stdout.write(rendered)" in handoff_source or "if path is None" in handoff_source:
        findings.append("VaultOps handoff must not print protected report content to stdout")

    normalized_template = " ".join(template.split()).lower()
    normalized_runbook = " ".join(runbook.split()).lower()
    required_template = (
        "external_m5_acceptance: not_established",
        "independent_external_review",
        "not_run",
        "external acceptance requires the independent partner-study decision",
    )
    for fragment in required_template:
        if fragment not in normalized_template:
            findings.append(f"M5 report template omits acceptance limitation: {fragment}")
    if (
        "external_m5_acceptance: not_established" not in normalized_runbook
        or "only independent review of real partner-authorized evidence can clear it" not in normalized_runbook
    ):
        findings.append("VaultOps pilot runbook must keep local handoff below M5 acceptance")
    normalized_intake = " ".join(intake.split())
    for fragment in (
        "--report-out /secure-output/pilot-economics-report.json",
        "mode-0600 report outside the repository",
        "stdout contains only the report digest",
        "Duplicate keys, non-finite constants, and excessive nesting are rejected.",
    ):
        if fragment not in normalized_intake:
            findings.append(f"M5 intake guide lacks protected economics handling: {fragment}")
    for text, label in ((normalized_template, "report template"), (normalized_runbook, "pilot runbook")):
        for fragment in (
            "--output handoff.json",
            "mode-0600",
            "outside the repository",
            "standard output",
            "duplicate json keys",
        ):
            if fragment not in text:
                findings.append(f"M5 {label} omits protected handoff handling: {fragment}")
    if "python3 -m scripts.audit_m5_acceptance_boundary" not in ci:
        findings.append("backend CI must audit the M5 acceptance boundary")
    return findings


def main() -> int:
    findings = audit()
    if findings:
        print("M5 acceptance-boundary audit failed:")
        for finding in findings:
            print(f"- {finding}")
        return 1
    print("VaultOps local evidence remains explicitly below external M5 acceptance.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
