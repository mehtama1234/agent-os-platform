"""Verify a signed M4 owner-evidence packet against trusted keys and artifacts.

This verifier checks signatures, packet structure, evidence file digests, and
the canonical M4 gate inventory. Trust keys and evidence custody are supplied
outside the repository; this tool does not manufacture provider or owner proof.
"""

from __future__ import annotations

import argparse
import base64
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import sys

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

from scripts.run_m4_synthetic_rehearsal import EXTERNAL_GATES
from scripts.import_vaultops_exports import write_private_manifest


PACKET_FORMAT = "agent-os-m4-field-evidence-packet/v1"
MAX_JSON_BYTES = 2 * 1024 * 1024
MAX_PEM_BYTES = 64 * 1024
SHA256 = re.compile(r"^[0-9a-f]{64}$")
GIT_SHA1 = re.compile(r"^[0-9a-f]{40}$")
REQUIRED_M4_GATES = frozenset(
    {
        "hosted_postgres_deployment_and_recovery",
        "deployed_route_and_stop_controls",
        "source_authority_and_coverage",
        "alert_receiver_and_on_call",
        "external_copy_deletion",
    }
)
CONDITIONAL_M4_GATES = frozenset(
    {"exact_token_inference_qualification", "hostile_code_sandbox_qualification"}
)
M4_GATE_NAMES = REQUIRED_M4_GATES | CONDITIONAL_M4_GATES
GATE_REQUIREMENTS = {
    gate["gate"]: gate
    for gate in EXTERNAL_GATES
    if gate["gate"] in M4_GATE_NAMES
}
if set(GATE_REQUIREMENTS) != M4_GATE_NAMES:
    raise RuntimeError("M4 gate requirements do not match the canonical gate inventory")
TRUST_STORE_ROLES = {
    role for gate in GATE_REQUIREMENTS.values() for role in gate["owner"]
} | {"evidence_custodian", "field_readiness_reviewer"}


def _unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("JSON object contains duplicate keys")
        result[key] = value
    return result


def _reject_constant(value: str):
    raise ValueError(f"JSON constant {value} is unsupported")


def _read_json_with_bytes(path: Path, label: str) -> tuple[dict, bytes]:
    try:
        with path.open("rb") as source:
            raw = source.read(MAX_JSON_BYTES + 1)
    except OSError as exc:
        raise ValueError(f"{label} is unreadable JSON ({type(exc).__name__})") from None
    if len(raw) > MAX_JSON_BYTES:
        raise ValueError(f"{label} exceeds the 2 MiB limit")
    try:
        value = json.loads(
            raw,
            object_pairs_hook=_unique_object,
            parse_constant=_reject_constant,
        )
    except (UnicodeDecodeError, json.JSONDecodeError, RecursionError, ValueError) as exc:
        raise ValueError(f"{label} is unreadable JSON ({type(exc).__name__})") from None
    if not isinstance(value, dict):
        raise ValueError(f"{label} must be a JSON object")
    return value, raw


def _read_json(path: Path, label: str) -> dict:
    return _read_json_with_bytes(path, label)[0]


def read_bounded_bytes(path: Path, label: str, limit: int) -> bytes:
    """Read a small key file without materializing an unbounded input."""
    try:
        with path.open("rb") as source:
            raw = source.read(limit + 1)
    except OSError:
        raise ValueError(f"{label} is unreadable") from None
    if len(raw) > limit:
        raise ValueError(f"{label} exceeds the {limit}-byte limit")
    return raw


def _aware_timestamp(value, field: str) -> datetime:
    if not isinstance(value, str):
        raise ValueError(f"{field} must be an ISO-8601 timestamp")
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        raise ValueError(f"{field} must be an ISO-8601 timestamp") from None
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise ValueError(f"{field} must include a timezone")
    return parsed


def _digest_file(root: Path, relative_path: object) -> str:
    if not isinstance(relative_path, str) or not relative_path or "\\" in relative_path:
        raise ValueError("evidence artifact path is malformed")
    artifact_root = root.resolve(strict=True)
    artifact = (artifact_root / relative_path).resolve(strict=True)
    try:
        artifact.relative_to(artifact_root)
    except ValueError:
        raise ValueError("evidence artifact escapes the evidence root") from None
    if not artifact.is_file():
        raise ValueError("evidence artifact is not a regular file")
    digest = hashlib.sha256()
    with artifact.open("rb") as source:
        while chunk := source.read(1024 * 1024):
            digest.update(chunk)
    return digest.hexdigest()


def _trust_store_keys(trust: dict) -> dict[str, tuple[Ed25519PublicKey, set[str]]]:
    if set(trust) != {"format", "signers"} or trust.get("format") != "agent-os-m4-trust-store/v1":
        raise ValueError("trust store schema is unsupported")
    signers = trust.get("signers")
    if not isinstance(signers, list) or not signers:
        raise ValueError("trust store has no signers")
    keys = {}
    key_fingerprints = set()
    for entry in signers:
        if not isinstance(entry, dict) or set(entry) != {"signer_id", "roles", "public_key_b64"}:
            raise ValueError("trust store signer record is malformed")
        signer_id = entry["signer_id"]
        roles = entry["roles"]
        encoded = entry["public_key_b64"]
        if (
            not isinstance(signer_id, str)
            or not signer_id.strip()
            or signer_id != signer_id.strip()
            or len(signer_id) > 128
            or signer_id in keys
            or not isinstance(roles, list)
            or not roles
            or any(not isinstance(role, str) or role not in TRUST_STORE_ROLES for role in roles)
            or len(set(roles)) != len(roles)
            or not isinstance(encoded, str)
        ):
            raise ValueError("trust store signer record is malformed")
        try:
            public_bytes = base64.b64decode(encoded, validate=True)
            public_key = Ed25519PublicKey.from_public_bytes(public_bytes)
        except (ValueError, TypeError):
            raise ValueError("trust store contains a malformed Ed25519 public key") from None
        fingerprint = hashlib.sha256(public_bytes).hexdigest()
        if fingerprint in key_fingerprints:
            raise ValueError("trust store assigns one public key to multiple signer IDs")
        key_fingerprints.add(fingerprint)
        keys[signer_id] = (public_key, set(roles))
    return keys


def _load_trust_store(path: Path) -> dict[str, tuple[Ed25519PublicKey, set[str]]]:
    return _trust_store_keys(_read_json(path, "trust store"))


def _canonical_unsigned_packet(packet: dict) -> bytes:
    unsigned = {key: value for key, value in packet.items() if key != "signatures"}
    try:
        return json.dumps(
            unsigned,
            sort_keys=True,
            separators=(",", ":"),
            ensure_ascii=False,
            allow_nan=False,
        ).encode("utf-8")
    except (TypeError, ValueError, UnicodeError):
        raise ValueError("packet cannot be canonically encoded") from None


def _verify_signatures(packet: dict, keys: dict[str, tuple[Ed25519PublicKey, set[str]]]) -> set[str]:
    signatures = packet.get("signatures")
    if not isinstance(signatures, list) or not signatures:
        raise ValueError("packet has no trusted signatures")
    message = _canonical_unsigned_packet(packet)
    verified = set()
    for entry in signatures:
        if not isinstance(entry, dict) or set(entry) != {"signer_id", "signature_b64"}:
            raise ValueError("packet signature record is malformed")
        signer_id = entry["signer_id"]
        encoded = entry["signature_b64"]
        if not isinstance(signer_id, str) or signer_id in verified or signer_id not in keys or not isinstance(encoded, str):
            raise ValueError("packet has a duplicate or untrusted signer")
        try:
            signature = base64.b64decode(encoded, validate=True)
            keys[signer_id][0].verify(signature, message)
        except (ValueError, TypeError, InvalidSignature):
            raise ValueError("packet signature verification failed") from None
        verified.add(signer_id)
    return verified


def verify_packet(packet_path: Path, evidence_root: Path, trust_store_path: Path) -> dict:
    """Verify a signed M4 evidence packet and return a minimized status report."""
    repo_root = Path(__file__).resolve().parents[1]
    paths = {
        "evidence packet": packet_path.expanduser().resolve(strict=True),
        "evidence root": evidence_root.expanduser().resolve(strict=True),
        "trust store": trust_store_path.expanduser().resolve(strict=True),
    }
    for label, path in paths.items():
        try:
            path.relative_to(repo_root)
        except ValueError:
            continue
        raise ValueError(f"{label} must be outside the repository")
    if not paths["evidence root"].is_dir():
        raise ValueError("evidence root must be a directory")
    packet = _read_json(paths["evidence packet"], "evidence packet")
    expected_fields = {
        "format", "repository_commit", "deployed_revision", "environment",
        "created_at", "gates", "field_readiness_reviewer_id",
        "field_readiness_reviewed_at", "signatures",
    }
    if set(packet) != expected_fields or packet.get("format") != PACKET_FORMAT:
        raise ValueError("evidence packet schema is unsupported")
    for field in ("repository_commit", "deployed_revision"):
        if not isinstance(packet.get(field), str) or not GIT_SHA1.fullmatch(packet[field]):
            raise ValueError(f"{field} must be a 40-character Git revision")
    environment = packet.get("environment")
    if not isinstance(environment, str) or environment not in {"staging", "production"}:
        raise ValueError("evidence packet environment is unsupported")
    now = datetime.now(timezone.utc)
    packet_created = _aware_timestamp(packet.get("created_at"), "packet.created_at")
    if packet_created.astimezone(timezone.utc) > now:
        raise ValueError("packet creation time cannot be in the future")

    trust_store, trust_store_bytes = _read_json_with_bytes(
        paths["trust store"], "trust store"
    )
    keys = _trust_store_keys(trust_store)
    verified_signers = _verify_signatures(packet, keys)
    gates = packet.get("gates")
    if not isinstance(gates, dict) or set(gates) != M4_GATE_NAMES:
        raise ValueError("packet gate inventory does not match the canonical M4 gates")
    readiness = {}
    all_gate_actors = set()
    all_evidence_custodians = set()
    for gate_name in sorted(M4_GATE_NAMES):
        gate = gates[gate_name]
        if not isinstance(gate, dict) or set(gate) != {
            "status", "in_scope", "reason", "actors", "evidence"
        }:
            raise ValueError(f"gate {gate_name} has a malformed record")
        status = gate["status"]
        if not isinstance(status, str):
            raise ValueError(f"gate {gate_name} has an invalid status")
        conditional = gate_name in CONDITIONAL_M4_GATES
        if type(gate["in_scope"]) is not bool or (not conditional and gate["in_scope"] is not True):
            raise ValueError(f"gate {gate_name} has an invalid scope declaration")
        if conditional and not gate["in_scope"]:
            if status != "out_of_scope" or not isinstance(gate["reason"], str) or not gate["reason"].strip():
                raise ValueError(f"out-of-scope gate {gate_name} requires a reason")
            if gate["evidence"] != []:
                raise ValueError(f"out-of-scope gate {gate_name} cannot claim evidence")
            if gate["actors"] != {}:
                raise ValueError(f"out-of-scope gate {gate_name} cannot claim owner actors")
            readiness[gate_name] = "out_of_scope"
            continue
        if status not in {"pass", "stop", "not_run"}:
            raise ValueError(f"gate {gate_name} has an unsupported status")
        if status != "pass" and (not isinstance(gate["reason"], str) or not gate["reason"].strip()):
            raise ValueError(f"incomplete gate {gate_name} requires an owner-action reason")
        if gate["reason"] is not None and not isinstance(gate["reason"], str):
            raise ValueError(f"gate {gate_name} reason must be text or null")
        actors = gate["actors"]
        evidence = gate["evidence"]
        if not isinstance(actors, dict) or not isinstance(evidence, list):
            raise ValueError(f"gate {gate_name} has malformed actors or evidence")
        expected_roles = set(GATE_REQUIREMENTS[gate_name]["owner"])
        if status == "pass" and set(actors) != expected_roles:
            raise ValueError(f"passing gate {gate_name} lacks its canonical owner roles")
        for role, signer_id in actors.items():
            if (
                role not in expected_roles
                or not isinstance(signer_id, str)
                or signer_id not in keys
                or role not in keys[signer_id][1]
                or signer_id not in verified_signers
            ):
                raise ValueError(f"gate {gate_name} contains an untrusted owner role")
            all_gate_actors.add(signer_id)
        if status == "pass":
            if len(set(actors.values())) != len(actors):
                raise ValueError(f"gate {gate_name} owner roles require distinct signer identities")
            independent_id = actors.get("independent_reviewer")
            if independent_id is not None and independent_id in {
                actor_id for role, actor_id in actors.items() if role != "independent_reviewer"
            }:
                raise ValueError(f"gate {gate_name} reviewer is not independent")
        required_items = set(GATE_REQUIREMENTS[gate_name]["evidence_required"])
        seen_items = set()
        gate_custodians = set()
        for item in evidence:
            if not isinstance(item, dict) or set(item) != {
                "item", "path", "sha256", "captured_at", "custodian_id"
            }:
                raise ValueError(f"gate {gate_name} has a malformed evidence reference")
            name = item["item"]
            digest = item["sha256"]
            custodian = item["custodian_id"]
            if not isinstance(name, str) or name not in required_items or name in seen_items:
                raise ValueError(f"gate {gate_name} has an unexpected or duplicate evidence item")
            if not isinstance(digest, str) or not SHA256.fullmatch(digest):
                raise ValueError(f"gate {gate_name} evidence digest is malformed")
            if not isinstance(custodian, str) or custodian not in keys or custodian not in verified_signers:
                raise ValueError(f"gate {gate_name} evidence custodian is not trusted")
            if not (keys[custodian][1] & (expected_roles | {"evidence_custodian"})):
                raise ValueError(f"gate {gate_name} evidence custodian has no custody role")
            captured_at = _aware_timestamp(item["captured_at"], f"{gate_name}.{name}.captured_at")
            if captured_at.astimezone(timezone.utc) > packet_created.astimezone(timezone.utc):
                raise ValueError(f"gate {gate_name} evidence capture postdates the packet")
            if _digest_file(paths["evidence root"], item["path"]) != digest:
                raise ValueError(f"gate {gate_name} evidence artifact digest does not match")
            seen_items.add(name)
            gate_custodians.add(custodian)
        if status == "pass" and seen_items != required_items:
            raise ValueError(f"passing gate {gate_name} has incomplete evidence coverage")
        independent_id = actors.get("independent_reviewer")
        if status == "pass" and independent_id is not None and independent_id in gate_custodians:
            raise ValueError(f"gate {gate_name} independent reviewer also holds evidence custody")
        all_evidence_custodians.update(gate_custodians)
        readiness[gate_name] = status

    mandatory_ready = all(readiness[name] == "pass" for name in REQUIRED_M4_GATES)
    conditional_ready = all(
        readiness[name] in {"pass", "out_of_scope"} for name in CONDITIONAL_M4_GATES
    )
    ready = mandatory_ready and conditional_ready
    reviewer_id = packet.get("field_readiness_reviewer_id")
    reviewed_at = packet.get("field_readiness_reviewed_at")
    if ready:
        if (
            not isinstance(reviewer_id, str)
            or reviewer_id not in keys
            or "field_readiness_reviewer" not in keys[reviewer_id][1]
            or reviewer_id not in verified_signers
            or reviewer_id in all_gate_actors
            or reviewer_id in all_evidence_custodians
        ):
            raise ValueError("field-readiness decision lacks a distinct trusted reviewer signature")
        reviewed = _aware_timestamp(reviewed_at, "field_readiness_reviewed_at")
        if reviewed.astimezone(timezone.utc) > now:
            raise ValueError("field-readiness review time cannot be in the future")
        if reviewed.astimezone(timezone.utc) < packet_created.astimezone(timezone.utc):
            raise ValueError("field-readiness review predates the packet")
    elif reviewer_id is not None and (
        not isinstance(reviewer_id, str)
        or reviewer_id not in keys
        or "field_readiness_reviewer" not in keys[reviewer_id][1]
        or reviewer_id not in verified_signers
    ):
        raise ValueError("field-readiness reviewer signature is untrusted")
    elif reviewed_at is not None:
        reviewed = _aware_timestamp(reviewed_at, "field_readiness_reviewed_at")
        if reviewed.astimezone(timezone.utc) > now:
            raise ValueError("field-readiness review time cannot be in the future")
        if reviewed.astimezone(timezone.utc) < packet_created.astimezone(timezone.utc):
            raise ValueError("field-readiness review predates the packet")
    if reviewer_id is None and reviewed_at is not None:
        raise ValueError("review time requires a named field-readiness reviewer")

    unsigned_payload = _canonical_unsigned_packet(packet)
    try:
        complete_packet = json.dumps(
            packet,
            sort_keys=True,
            separators=(",", ":"),
            ensure_ascii=False,
            allow_nan=False,
        ).encode("utf-8")
    except (TypeError, ValueError, UnicodeError):
        raise ValueError("complete packet cannot be canonically encoded") from None
    packet_digest = hashlib.sha256(complete_packet).hexdigest()
    trust_store_digest = hashlib.sha256(trust_store_bytes).hexdigest()
    return {
        "format": PACKET_FORMAT,
        "environment": packet["environment"],
        "repository_commit": packet["repository_commit"],
        "deployed_revision": packet["deployed_revision"],
        "gate_statuses": readiness,
        "verified_signer_ids": sorted(verified_signers),
        "field_readiness": "accepted" if ready else "incomplete",
        "packet_sha256": packet_digest,
        "signed_payload_sha256": hashlib.sha256(unsigned_payload).hexdigest(),
        "trust_store_sha256": trust_store_digest,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--packet", required=True, type=Path)
    parser.add_argument("--evidence-root", required=True, type=Path)
    parser.add_argument("--trust-store", required=True, type=Path)
    parser.add_argument(
        "--report-out",
        type=Path,
        help="Optional protected path for a minimized report (mode 0600, create only, outside the repository)",
    )
    args = parser.parse_args()
    try:
        report = verify_packet(args.packet.expanduser(), args.evidence_root.expanduser(), args.trust_store.expanduser())
        if args.report_out is not None:
            report_path = args.report_out.expanduser().resolve()
            repo_root = Path(__file__).resolve().parents[1]
            try:
                report_path.relative_to(repo_root)
            except ValueError:
                pass
            else:
                raise ValueError("verification report must be outside the repository")
            if not report_path.parent.is_dir():
                raise ValueError("verification report parent directory must already exist")
            write_private_manifest(report_path, report)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    print(json.dumps(report, indent=2, sort_keys=True))
    return 0 if report["field_readiness"] == "accepted" else 1


if __name__ == "__main__":
    raise SystemExit(main())
