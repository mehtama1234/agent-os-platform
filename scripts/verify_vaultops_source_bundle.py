"""Validate a private connected VaultOps source bundle without displaying source rows."""

from __future__ import annotations

import argparse
import json
import stat
from pathlib import Path

from packages.products.vaultops.read_only_connectors import ConnectorError
from scripts.connect_vaultops_sources import verify_connected_bundle


MAX_BUNDLE_BYTES = 64 * 1024 * 1024


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("bundle", type=Path, help="Private connected source bundle")
    args = parser.parse_args()
    path = args.bundle.expanduser().resolve()
    repository_root = Path(__file__).resolve().parents[1]
    if path.is_relative_to(repository_root):
        parser.error("Connected source bundles must be stored outside the repository")
    try:
        metadata = path.stat()
        if not stat.S_ISREG(metadata.st_mode):
            raise ConnectorError("Connected source bundle must be a regular file")
        if metadata.st_mode & 0o077:
            raise ConnectorError("Connected source bundle permissions must exclude group and other access")
        if metadata.st_size > MAX_BUNDLE_BYTES:
            raise ConnectorError("Connected source bundle exceeds the 64 MiB limit")
        with path.open("r", encoding="utf-8") as handle:
            bundle = json.load(handle)
        print(json.dumps(verify_connected_bundle(bundle), sort_keys=True, separators=(",", ":")))
    except (OSError, UnicodeError, json.JSONDecodeError, ConnectorError) as exc:
        parser.error(str(exc) if isinstance(exc, ConnectorError) else "Unable to read connected source bundle")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
