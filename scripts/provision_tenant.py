"""Generate credentials for one tenant without printing or overwriting secrets."""

import argparse
import json
import os
from pathlib import Path
import re
import secrets
import sys


REPOSITORY_ROOT = Path(__file__).resolve().parents[1]
IDENTIFIER = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$")


def build_payload(
    tenant_id: str,
    operators: list[str],
    release_operators: list[str],
    cohort_source_owners: list[str] | None = None,
):
    if not IDENTIFIER.fullmatch(tenant_id):
        raise ValueError("Tenant ID must be 1–64 safe letters, digits, dots, underscores, or hyphens")
    if not operators or len(operators) != len(set(operators)):
        raise ValueError("At least one unique named operator is required")
    if any(not IDENTIFIER.fullmatch(name) for name in operators):
        raise ValueError("Operator names must be 1–64 safe letters, digits, dots, underscores, or hyphens")
    if not release_operators or len(release_operators) != len(set(release_operators)):
        raise ValueError("At least one unique release operator is required")
    if not set(release_operators).issubset(operators):
        raise ValueError("Release operators must also be provisioned tenant operators")
    cohort_source_owners = cohort_source_owners or []
    if (
        len(cohort_source_owners) != len(set(cohort_source_owners))
        or any(not IDENTIFIER.fullmatch(name) for name in cohort_source_owners)
        or not set(cohort_source_owners).issubset(operators)
    ):
        raise ValueError("Cohort source owners must be unique provisioned tenant operators")
    return {
        "tenant_id": tenant_id,
        "tenant_keys": {
            name: secrets.token_urlsafe(32) for name in operators
        },
        "release_operators": release_operators,
        "cohort_source_owners": cohort_source_owners,
    }


def write_secret_file(destination: Path, payload: dict) -> Path:
    path = destination.expanduser().resolve()
    if path == REPOSITORY_ROOT or REPOSITORY_ROOT in path.parents:
        raise ValueError("Credential output must be outside the repository")
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL
    descriptor = os.open(path, flags, 0o600)
    try:
        os.fchmod(descriptor, 0o600)
        with os.fdopen(descriptor, "w", encoding="utf-8") as output:
            descriptor = -1
            json.dump(payload, output, indent=2)
            output.write("\n")
            output.flush()
            os.fsync(output.fileno())
    except Exception:
        if descriptor >= 0:
            os.close(descriptor)
        path.unlink(missing_ok=True)
        raise
    return path


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tenant-id", required=True)
    parser.add_argument("--operator", action="append", required=True, dest="operators")
    parser.add_argument(
        "--release-operator", action="append", required=True, dest="release_operators"
    )
    parser.add_argument(
        "--cohort-source-owner",
        action="append",
        default=[],
        dest="cohort_source_owners",
        help="Named tenant operator authorized to attest the M5 source denominator",
    )
    parser.add_argument(
        "--output",
        required=True,
        type=Path,
        help="New credential JSON file outside this repository (created mode 0600; must not exist)",
    )
    args = parser.parse_args(argv)
    try:
        payload = build_payload(
            args.tenant_id,
            args.operators,
            args.release_operators,
            args.cohort_source_owners,
        )
        path = write_secret_file(args.output, payload)
    except (OSError, ValueError) as exc:
        print(f"Provisioning failed: {exc}", file=sys.stderr)
        return 2
    print(f"Credentials generated at {path}; add them to the approved secret store, then securely delete this file.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
