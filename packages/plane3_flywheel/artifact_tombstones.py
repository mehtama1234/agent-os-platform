"""Shared stable digests for payload-free application artifact tombstones."""

import json
from hashlib import sha256


def tombstone_digest(kind: str, tenant_id: str, artifact_id: str, purged_at: str) -> str:
    content = json.dumps(
        {
            "kind": kind,
            "tenant_id": tenant_id,
            "artifact_id": artifact_id,
            "purged_at": purged_at,
        },
        sort_keys=True,
        separators=(",", ":"),
    )
    return sha256(content.encode()).hexdigest()
