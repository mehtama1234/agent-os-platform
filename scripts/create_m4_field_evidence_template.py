"""Create a protected, fail-closed M4 field evidence packet template."""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
from pathlib import Path
import re

from scripts.import_vaultops_exports import write_private_manifest
from scripts.verify_m4_field_evidence_packet import M4_GATE_NAMES, PACKET_FORMAT


GIT_SHA1 = re.compile(r"^[0-9a-f]{40}$")


def build_template(repository_commit: str, deployed_revision: str, environment: str) -> dict:
    if not isinstance(repository_commit, str) or not GIT_SHA1.fullmatch(repository_commit):
        raise ValueError("repository commit must be a 40-character Git revision")
    if not isinstance(deployed_revision, str) or not GIT_SHA1.fullmatch(deployed_revision):
        raise ValueError("deployed revision must be a 40-character Git revision")
    if not isinstance(environment, str) or environment not in {"staging", "production"}:
        raise ValueError("environment must be staging or production")
    return {
        "format": PACKET_FORMAT,
        "repository_commit": repository_commit,
        "deployed_revision": deployed_revision,
        "environment": environment,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "gates": {
            gate: {
                "status": "not_run",
                "in_scope": True,
                "reason": "Owner evidence has not been collected or reviewed.",
                "actors": {},
                "evidence": [],
            }
            for gate in sorted(M4_GATE_NAMES)
        },
        "field_readiness_reviewer_id": None,
        "field_readiness_reviewed_at": None,
        "signatures": [],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repository-commit", required=True)
    parser.add_argument("--deployed-revision", required=True)
    parser.add_argument("--environment", required=True, choices=("staging", "production"))
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    output = args.out.expanduser().resolve()
    repo_root = Path(__file__).resolve().parents[1]
    try:
        output.relative_to(repo_root)
    except ValueError:
        pass
    else:
        parser.error("field evidence packet must be stored outside the repository")
    if output.exists() or not output.parent.is_dir():
        parser.error("output parent must exist and output must be new")
    try:
        packet = build_template(args.repository_commit, args.deployed_revision, args.environment)
        write_private_manifest(output, packet)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    print("Created fail-closed M4 field evidence template with every gate not_run.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
