"""Print a minimized digest for registering a CiteDesk source-family member.

The input is a protected JSON file containing a top-level ``documents`` array.
The command never prints source text, titles, IDs, or metadata.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import stat

from apps.api.citedesk_evidence import source_snapshot_digest


ROOT = Path(__file__).resolve().parents[1]


def digest_source(path: Path) -> dict:
    source = path.expanduser().resolve(strict=True)
    try:
        source.relative_to(ROOT)
    except ValueError:
        pass
    else:
        raise ValueError("CiteDesk source input must remain outside the repository")
    metadata = source.stat()
    if not stat.S_ISREG(metadata.st_mode):
        raise ValueError("CiteDesk source input must be a regular file")
    if metadata.st_mode & 0o077:
        raise ValueError("CiteDesk source input must not be accessible to group or other users")
    if metadata.st_size > 11_000_000:
        raise ValueError("CiteDesk source input exceeds the 11 MB file limit")
    payload = json.loads(source.read_text(encoding="utf-8"))
    documents = payload.get("documents") if isinstance(payload, dict) else None
    if not isinstance(documents, list):
        raise ValueError("CiteDesk source input must contain a top-level documents array")
    digest = source_snapshot_digest(documents)
    return {"format": "citedesk-source-family-digest/v1", "document_count": len(documents), "source_sha256": digest}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path, help="protected JSON source file outside the repository")
    args = parser.parse_args()
    try:
        report = digest_source(args.input)
    except (OSError, UnicodeError, json.JSONDecodeError, TypeError, ValueError) as exc:
        parser.error(f"unable to digest CiteDesk source ({type(exc).__name__})")
    print(json.dumps(report, sort_keys=True, separators=(",", ":")))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
