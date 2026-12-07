"""Build a protected M4 trust store from externally authenticated PEM public keys."""

from __future__ import annotations

import argparse
import base64
import hashlib
from pathlib import Path

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

from scripts.import_vaultops_exports import write_private_manifest
from scripts.verify_m4_field_evidence_packet import (
    GATE_REQUIREMENTS,
    MAX_PEM_BYTES,
    read_bounded_bytes,
)


TRUST_STORE_FORMAT = "agent-os-m4-trust-store/v1"
ALLOWED_ROLES = {
    role
    for gate in GATE_REQUIREMENTS.values()
    for role in gate["owner"]
} | {"evidence_custodian", "field_readiness_reviewer"}


def build_trust_store(
    signer_ids: list[str], role_specs: list[str], public_key_paths: list[Path]
) -> dict:
    if not signer_ids or not (len(signer_ids) == len(role_specs) == len(public_key_paths)):
        raise ValueError("provide matching --signer, --roles, and --public-key entries")
    if any(
        not isinstance(signer_id, str)
        or not signer_id.strip()
        or len(signer_id) > 128
        or signer_id != signer_id.strip()
        for signer_id in signer_ids
    ) or len(set(signer_ids)) != len(signer_ids):
        raise ValueError("signer IDs must be unique canonical values of at most 128 characters")

    signers = []
    key_fingerprints = set()
    for signer_id, role_spec, key_path in zip(
        signer_ids, role_specs, public_key_paths, strict=True
    ):
        roles = role_spec.split(",")
        if (
            not roles
            or any(not role or role not in ALLOWED_ROLES for role in roles)
            or len(set(roles)) != len(roles)
        ):
            raise ValueError(f"signer {signer_id} has unsupported or duplicate M4 roles")
        key_file = key_path.expanduser().resolve(strict=True)
        try:
            public_key = serialization.load_pem_public_key(
                read_bounded_bytes(key_file, "public key", MAX_PEM_BYTES)
            )
        except (OSError, ValueError, TypeError):
            raise ValueError(f"signer {signer_id} public key is unreadable PEM") from None
        if not isinstance(public_key, Ed25519PublicKey):
            raise ValueError(f"signer {signer_id} public key must be Ed25519")
        raw_key = public_key.public_bytes(
            encoding=serialization.Encoding.Raw,
            format=serialization.PublicFormat.Raw,
        )
        fingerprint = hashlib.sha256(raw_key).hexdigest()
        if fingerprint in key_fingerprints:
            raise ValueError("one public key cannot represent multiple signer IDs")
        key_fingerprints.add(fingerprint)
        signers.append(
            {
                "signer_id": signer_id,
                "roles": sorted(roles),
                "public_key_b64": base64.b64encode(raw_key).decode("ascii"),
            }
        )
    return {
        "format": TRUST_STORE_FORMAT,
        "signers": sorted(signers, key=lambda signer: signer["signer_id"]),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--signer", action="append", required=True, dest="signers")
    parser.add_argument("--roles", action="append", required=True, dest="role_specs")
    parser.add_argument("--public-key", action="append", required=True, type=Path, dest="key_paths")
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    output = args.out.expanduser().resolve()
    repository_root = Path(__file__).resolve().parents[1]
    try:
        protected_paths = [
            (output, "trust store"),
            *((item.expanduser().resolve(strict=True), "public key") for item in args.key_paths),
        ]
    except OSError as exc:
        parser.error(f"cannot resolve public key input: {type(exc).__name__}")
    for path, label in protected_paths:
        try:
            path.relative_to(repository_root)
        except ValueError:
            continue
        parser.error(f"{label} must be outside the repository")
    if output.exists() or not output.parent.is_dir():
        parser.error("output parent must exist and trust store output must be new")
    try:
        trust_store = build_trust_store(args.signers, args.role_specs, args.key_paths)
        write_private_manifest(output, trust_store)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    print(f"Created protected M4 trust store with {len(trust_store['signers'])} unique public keys.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
