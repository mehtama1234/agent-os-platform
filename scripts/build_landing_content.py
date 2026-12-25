#!/usr/bin/env python3
"""Compile canonical docs/LANDING-PAGE.md into apps/web/src/generated/landing-content.json.

ADR-295: Keeps the live React Landing Page (apps/web/src/Landing.tsx) directly synced
with its plain-English Markdown source so every headline, subheading, and concept card
has a single audited Markdown source of truth.
"""

from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SOURCE_MD = ROOT / "docs" / "LANDING-PAGE.md"
OUT_JSON = ROOT / "apps" / "web" / "src" / "generated" / "landing-content.json"


def parse_landing_markdown(text: str) -> dict:
    sections: dict[str, dict] = {}
    current_key: str | None = None
    current_sub: dict | None = None

    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line or line.startswith(">") or line.startswith("# "):
            continue
        if line.startswith("## "):
            heading = line[3:].strip()
            key = heading.split(":", 1)[0].strip().lower().replace(" ", "_").replace("&", "and")
            key = re.sub(r"[^a-z0-9_]+", "_", key).strip("_")
            sections[key] = {"raw_heading": heading, "meta": {}, "cards": []}
            current_key = key
            current_sub = None
            continue
        if line.startswith("### ") and current_key:
            sub_heading = line[4:].strip()
            if " — " in sub_heading:
                label, title = sub_heading.split(" — ", 1)
            else:
                label, title = "", sub_heading
            current_sub = {"label": label.strip(), "title": title.strip(), "body": ""}
            sections[current_key]["cards"].append(current_sub)
            continue
        if line.startswith("- **") and current_key:
            m = re.match(r"^- \*\*([^:*]+):\*\*\s*(.+)$", line)
            if m:
                sections[current_key]["meta"][m.group(1).strip().lower()] = m.group(2).strip()
            continue
        if current_sub is not None:
            current_sub["body"] = (current_sub["body"] + " " + line).strip()

    return {
        "source_path": "docs/LANDING-PAGE.md",
        "source_sha256": hashlib.sha256(text.encode("utf-8")).hexdigest()[:16],
        "sections": sections,
    }


def main() -> None:
    text = SOURCE_MD.read_text(encoding="utf-8")
    payload = parse_landing_markdown(text)
    OUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    OUT_JSON.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Built {OUT_JSON.relative_to(ROOT)} ({len(payload['sections'])} sections, sha256={payload['source_sha256']})")


if __name__ == "__main__":
    main()
