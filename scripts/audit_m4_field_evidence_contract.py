"""Audit the repository-owned M4 signed evidence packet contract."""

from __future__ import annotations

from pathlib import Path
import tomllib

from scripts.verify_m4_field_evidence_packet import (
    CONDITIONAL_M4_GATES,
    GATE_REQUIREMENTS,
    M4_GATE_NAMES,
    PACKET_FORMAT,
    REQUIRED_M4_GATES,
)


ROOT = Path(__file__).resolve().parents[1]
EXPECTED_REQUIRED_GATES = {
    "hosted_postgres_deployment_and_recovery",
    "deployed_route_and_stop_controls",
    "source_authority_and_coverage",
    "alert_receiver_and_on_call",
    "external_copy_deletion",
}
EXPECTED_CONDITIONAL_GATES = {
    "exact_token_inference_qualification",
    "hostile_code_sandbox_qualification",
}


def audit() -> list[str]:
    findings = []
    if REQUIRED_M4_GATES != EXPECTED_REQUIRED_GATES:
        findings.append("required M4 gate set differs from the reviewed field-readiness inventory")
    if CONDITIONAL_M4_GATES != EXPECTED_CONDITIONAL_GATES:
        findings.append("conditional M4 gate set differs from the reviewed field-readiness inventory")
    if M4_GATE_NAMES != EXPECTED_REQUIRED_GATES | EXPECTED_CONDITIONAL_GATES:
        findings.append("M4 gate union is inconsistent")
    if set(GATE_REQUIREMENTS) != M4_GATE_NAMES:
        findings.append("M4 packet requirements do not cover the exact gate set")
    for gate_name, record in GATE_REQUIREMENTS.items():
        owners = record.get("owner")
        evidence = record.get("evidence_required")
        if (
            not isinstance(owners, list)
            or not owners
            or any(not isinstance(role, str) or not role for role in owners)
            or len(set(owners)) != len(owners)
        ):
            findings.append(f"gate {gate_name} has malformed owner roles")
        if (
            not isinstance(evidence, list)
            or not evidence
            or any(not isinstance(item, str) or not item for item in evidence)
            or len(set(evidence)) != len(evidence)
        ):
            findings.append(f"gate {gate_name} has malformed evidence requirements")
        if (gate_name in CONDITIONAL_M4_GATES) != ("conditional" in record):
            findings.append(f"gate {gate_name} has inconsistent conditional status")

    try:
        project = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
        dependencies = project["project"]["dependencies"]
        if not any(dependency.split("[", 1)[0].split(">", 1)[0] == "cryptography" for dependency in dependencies):
            findings.append("Ed25519 verifier dependency is absent from project metadata")
    except (OSError, KeyError, TypeError, tomllib.TOMLDecodeError):
        findings.append("project dependency metadata cannot be audited")

    verifier = (ROOT / "scripts/verify_m4_field_evidence_packet.py").read_text(encoding="utf-8")
    signer = (ROOT / "scripts/sign_m4_field_evidence_packet.py").read_text(encoding="utf-8")
    trust_builder = (ROOT / "scripts/create_m4_field_trust_store.py").read_text(encoding="utf-8")
    template = (ROOT / "scripts/create_m4_field_evidence_template.py").read_text(encoding="utf-8")
    private_manifest_writer = (ROOT / "scripts/import_vaultops_exports.py").read_text(encoding="utf-8")
    rehearsal_runner = (ROOT / "scripts/run_m4_synthetic_rehearsal.py").read_text(encoding="utf-8")
    rehearsal_verifier = (ROOT / "scripts/verify_m4_synthetic_rehearsal_receipt.py").read_text(encoding="utf-8")
    runbook = (ROOT / "docs/runbooks/M4-OWNER-OPERATIONS-REHEARSAL.md").read_text(encoding="utf-8")
    if PACKET_FORMAT not in verifier or "_verify_signatures(packet, keys)" not in verifier:
        findings.append("M4 verifier is missing signed packet verification")
    if "_digest_file(paths[\"evidence root\"], item[\"path\"])" not in verifier:
        findings.append("M4 verifier is missing evidence artifact digest verification")
    for required in (
        "MAX_JSON_BYTES = 2 * 1024 * 1024",
        "source.read(MAX_JSON_BYTES + 1)",
        "def _read_json_with_bytes(path: Path, label: str) -> tuple[dict, bytes]:",
        "object_pairs_hook=_unique_object",
        "parse_constant=_reject_constant",
        "RecursionError",
        "def _trust_store_keys(trust: dict)",
        "hashlib.sha256(trust_store_bytes).hexdigest()",
    ):
        if required not in verifier:
            findings.append(f"M4 verifier lacks bounded, trust-store-bound JSON handling: {required}")
    if 'paths["trust store"].read_bytes()' in verifier:
        findings.append("M4 verifier must hash the trust-store bytes used for verification")
    for source, required, label in (
        (signer, "read_bounded_bytes(paths[\"private key\"], \"private key\", MAX_PEM_BYTES)", "signer private key"),
        (trust_builder, "read_bounded_bytes(key_file, \"public key\", MAX_PEM_BYTES)", "trust-store public key"),
    ):
        if "MAX_PEM_BYTES = 64 * 1024" not in verifier or required not in source:
            findings.append(f"M4 {label} input is not size-bounded")
    if (
        "MAX_RECEIPT_BYTES = 8 * 1024 * 1024" not in rehearsal_verifier
        or "source.read(MAX_RECEIPT_BYTES + 1)" not in rehearsal_verifier
        or "if len(raw) > MAX_RECEIPT_BYTES:" not in rehearsal_verifier
        or "object_pairs_hook=_unique_object" not in rehearsal_verifier
        or "parse_constant=_reject_constant" not in rehearsal_verifier
        or "RecursionError" not in rehearsal_verifier
    ):
        findings.append("M4 synthetic receipt verifier must bound its JSON input")
    if "len(set(actors.values())) != len(actors)" not in verifier:
        findings.append("M4 verifier must require distinct identities for passing gate roles")
    for report_field in (
        "verified_signer_ids", "packet_sha256", "signed_payload_sha256", "trust_store_sha256"
    ):
        if f'"{report_field}"' not in verifier:
            findings.append(f"M4 verifier report omits {report_field}")
    if "load_pem_private_key" not in signer or "getpass(" not in signer:
        findings.append("M4 signer must load an encrypted private key interactively")
    if "load_pem_public_key" not in trust_builder or "Ed25519PublicKey" not in trust_builder:
        findings.append("M4 trust-store builder must accept Ed25519 public keys only")
    if "load_pem_private_key" in trust_builder:
        findings.append("M4 trust-store builder must not read private keys")
    if "write_private_manifest" not in signer or "write_private_manifest" not in template:
        findings.append("M4 packet tools must write protected, create-only manifests")
    if "--report-out" not in verifier or "write_private_manifest" not in verifier:
        findings.append("M4 packet verifier must support protected, create-only report output")
    for required in (
        "report_path = args.report_out.expanduser().resolve()",
        "report_path.relative_to(repo_root)",
        "verification report must be outside the repository",
        "if not report_path.parent.is_dir()",
        "write_private_manifest(report_path, report)",
    ):
        if required not in verifier:
            findings.append(f"M4 report output lacks path or create-only guard: {required}")
    if (
        "os.O_EXCL" not in private_manifest_writer
        or "0o600" not in private_manifest_writer
    ):
        findings.append("M4 verification reports must use an exclusive mode-0600 writer")
    if "--report-out" not in runbook or "mode 0600" not in runbook:
        findings.append("M4 runbook must document protected verifier report preservation")
    if (
        "2 MiB cap" not in runbook
        or "same parsed bytes used to verify" not in runbook
        or "64 KiB" not in runbook
        or "8 MiB before parsing" not in runbook
        or "reject duplicate JSON keys, non-finite number constants, and" not in runbook
    ):
        findings.append("M4 runbook must document bounded JSON and trust-store digest binding")
    for module in (
        "scripts.create_m4_field_trust_store",
        "scripts.create_m4_field_evidence_template",
        "scripts.sign_m4_field_evidence_packet",
        "scripts.verify_m4_field_evidence_packet",
    ):
        if module not in runbook:
            findings.append(f"M4 runbook omits packet tool {module}")
    if "does not satisfy" not in runbook or "M5" not in runbook:
        findings.append("M4 runbook must preserve the separate M5 acceptance boundary")
    if (
        "_workspace_state(" not in rehearsal_runner
        or "source_snapshot_sha256" not in rehearsal_runner
        or "Repository source state changed during" not in rehearsal_runner
    ):
        findings.append("M4 synthetic runner must bind and recheck the full tracked/untracked source state")
    if "requires a clean worktree" in rehearsal_runner:
        findings.append("M4 synthetic runner must support dirty worktrees through source-state binding")
    if (
        "agent-os-m4-synthetic-rehearsal/v5" not in rehearsal_runner
        or "agent-os-m4-synthetic-rehearsal/v5" not in rehearsal_verifier
        or '"workspace_state"' not in rehearsal_verifier
    ):
        findings.append("M4 synthetic receipt v5 must bind and verify workspace source state")
    if "source-state digest does not match its components" not in rehearsal_verifier:
        findings.append("M4 synthetic receipt verifier must recompute the source-state digest")
    if "--check-current-source-state" not in rehearsal_verifier:
        findings.append("M4 receipt verifier must support current-workspace source matching")
    normalized_runbook = " ".join(runbook.split())
    if (
        "different signer identity." not in normalized_runbook
        or "cannot fill more than one actor role" not in normalized_runbook
    ):
        findings.append("M4 runbook must document distinct identities for gate roles")
    return findings


def main() -> int:
    findings = audit()
    if findings:
        print("M4 field evidence contract audit failed:")
        for finding in findings:
            print(f"- {finding}")
        return 1
    print(
        "M4 signed field evidence contract covers "
        f"{len(REQUIRED_M4_GATES)} required and {len(CONDITIONAL_M4_GATES)} conditional gates."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
