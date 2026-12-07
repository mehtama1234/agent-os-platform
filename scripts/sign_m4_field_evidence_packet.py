"""Add one trusted Ed25519 signature to an M4 field evidence packet."""

from __future__ import annotations

import argparse
import base64
from getpass import getpass
from pathlib import Path

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from scripts.import_vaultops_exports import write_private_manifest
from scripts.verify_m4_field_evidence_packet import (
    PACKET_FORMAT,
    _canonical_unsigned_packet,
    _load_trust_store,
    _read_json,
    read_bounded_bytes,
    MAX_PEM_BYTES,
)


def sign_packet(packet_path: Path, trust_store_path: Path, signer_id: str,
                private_key_path: Path, output_path: Path) -> None:
    """Sign the canonical packet contents with a trusted encrypted key."""
    repo_root = Path(__file__).resolve().parents[1]
    paths = {
        "packet": packet_path.expanduser().resolve(strict=True),
        "trust store": trust_store_path.expanduser().resolve(strict=True),
        "private key": private_key_path.expanduser().resolve(strict=True),
        "output": output_path.expanduser().resolve(),
    }
    for label, path in paths.items():
        try:
            path.relative_to(repo_root)
        except ValueError:
            continue
        raise ValueError(f"{label} must be outside the repository")
    if paths["output"].exists() or not paths["output"].parent.is_dir():
        raise ValueError("signature output parent must exist and output must be new")

    packet = _read_json(paths["packet"], "evidence packet")
    if packet.get("format") != PACKET_FORMAT or "signatures" not in packet:
        raise ValueError("evidence packet format is unsupported")
    signatures = packet.get("signatures")
    if not isinstance(signatures, list):
        raise ValueError("evidence packet signatures must be a list")
    if any(isinstance(item, dict) and item.get("signer_id") == signer_id for item in signatures):
        raise ValueError("signer has already signed this packet")
    keys = _load_trust_store(paths["trust store"])
    if signer_id not in keys:
        raise ValueError("signer ID is not in the trusted key store")
    password = getpass("Encrypted Ed25519 private-key password: ").encode("utf-8")
    try:
        private_key = serialization.load_pem_private_key(
            read_bounded_bytes(paths["private key"], "private key", MAX_PEM_BYTES),
            password=password,
        )
    except (OSError, TypeError, ValueError):
        raise ValueError("unable to load encrypted Ed25519 private key") from None
    if not isinstance(private_key, Ed25519PrivateKey):
        raise ValueError("private key must use Ed25519")
    public_bytes = private_key.public_key().public_bytes(
        encoding=serialization.Encoding.Raw,
        format=serialization.PublicFormat.Raw,
    )
    trusted_bytes = keys[signer_id][0].public_bytes(
        encoding=serialization.Encoding.Raw,
        format=serialization.PublicFormat.Raw,
    )
    if public_bytes != trusted_bytes:
        raise ValueError("private key does not match the trusted signer ID")
    packet["signatures"].append(
        {
            "signer_id": signer_id,
            "signature_b64": base64.b64encode(
                private_key.sign(_canonical_unsigned_packet(packet))
            ).decode("ascii"),
        }
    )
    write_private_manifest(paths["output"], packet)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--packet", required=True, type=Path)
    parser.add_argument("--trust-store", required=True, type=Path)
    parser.add_argument("--signer-id", required=True)
    parser.add_argument("--private-key", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    try:
        sign_packet(args.packet, args.trust_store, args.signer_id, args.private_key, args.out)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    print("M4 evidence packet signed; keep the new packet in protected custody.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
