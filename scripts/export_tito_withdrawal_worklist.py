"""Write a protected worklist for pending TITO completion reconciliation.

The worklist contains opaque run/request IDs for an authorized operator. It is
not evidence of provider-side deletion or authorization to replay a request.
"""

from __future__ import annotations

import argparse
import asyncio
from datetime import datetime, timezone
from hashlib import sha256
import json
import os
from pathlib import Path

from sqlalchemy import select

from packages.core.database import (
    Journal,
    set_tenant_context,
    tito_provider_calls,
    tito_requests,
)
from scripts.import_vaultops_exports import write_private_manifest


def _has_exact_grant_binding(bindings, grant_id: str) -> bool:
    return (
        isinstance(bindings, list)
        and any(
            isinstance(binding, dict)
            and binding.get("grant_id") == grant_id
            for binding in bindings
        )
    )


async def build_worklist(database_url: str, tenant_id: str, grant_id: str) -> dict:
    journal = Journal(database_url)
    try:
        await journal.open()
        async with journal.engine.connect() as connection:
            async with connection.begin():
                await set_tenant_context(connection, tenant_id)
                requests = (
                    await connection.execute(
                        select(
                            tito_requests.c.run_id,
                            tito_requests.c.turn_index,
                            tito_requests.c.upstream_request_id,
                            tito_requests.c.status,
                            tito_requests.c.purpose_grant_bindings,
                        ).where(
                            tito_requests.c.tenant_id == tenant_id,
                            tito_requests.c.status == "pending",
                            tito_requests.c.purged_at.is_(None),
                        ).order_by(tito_requests.c.run_id, tito_requests.c.turn_index)
                    )
                ).all()
                entries = []
                for request in requests:
                    bindings = request.purpose_grant_bindings
                    has_target = _has_exact_grant_binding(bindings, grant_id)
                    binding_unknown = (
                        not isinstance(bindings, list)
                        or len(bindings) != 3
                        or not all(
                            isinstance(binding, dict)
                            and set(binding)
                            == {"purpose", "grant_id", "source_ref", "source_sha256"}
                            and isinstance(binding.get("purpose"), str)
                            and isinstance(binding.get("grant_id"), str)
                            and len(binding.get("grant_id", "")) == 32
                            and all(char in "0123456789abcdef" for char in binding.get("grant_id", ""))
                            and isinstance(binding.get("source_ref"), str)
                            and bool(binding.get("source_ref"))
                            and isinstance(binding.get("source_sha256"), str)
                            and len(binding.get("source_sha256", "")) == 64
                            and all(char in "0123456789abcdef" for char in binding.get("source_sha256", ""))
                            for binding in bindings
                        )
                        or {binding["purpose"] for binding in bindings}
                        != {"inference", "provider_processing", "retention"}
                        or len({binding["grant_id"] for binding in bindings}) != 3
                        or len({binding["source_ref"] for binding in bindings}) != 1
                        or len({binding["source_sha256"] for binding in bindings}) != 1
                    )
                    if not has_target and not binding_unknown:
                        continue
                    provider_call = (
                        await connection.execute(
                            select(
                                tito_provider_calls.c.status,
                                tito_provider_calls.c.response_payload,
                            ).where(
                                tito_provider_calls.c.tenant_id == tenant_id,
                                tito_provider_calls.c.request_id
                                == request.upstream_request_id,
                            )
                        )
                    ).mappings().one_or_none()
                    entries.append(
                        {
                            "run_id": request.run_id,
                            "turn_index": request.turn_index,
                            "request_id": request.upstream_request_id,
                            "completion_status": request.status,
                            "provider_call_status": (
                                provider_call["status"]
                                if provider_call is not None
                                else "not_found"
                            ),
                            "provider_response_present": bool(
                                provider_call is not None
                                and provider_call["response_payload"] is not None
                            ),
                            "grant_binding_status": (
                                "exact_target_match"
                                if has_target and not binding_unknown
                                else "owner_review_required"
                            ),
                            "external_outcome_verified": False,
                        }
                    )
        digest_payload = {
            "format": "tito-withdrawal-worklist/v1",
            "tenant_id": tenant_id,
            "grant_id_sha256": sha256(grant_id.encode()).hexdigest(),
            "entries": entries,
            "external_outcome_verified": False,
        }
        worklist_sha256 = sha256(
            json.dumps(
                digest_payload,
                sort_keys=True,
                separators=(",", ":"),
                ensure_ascii=False,
            ).encode("utf-8")
        ).hexdigest()
        return {
            **digest_payload,
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "worklist_sha256": worklist_sha256,
        }
    finally:
        await journal.engine.dispose()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tenant", required=True, help="Tenant to inventory")
    parser.add_argument("--grant-id", required=True, help="Withdrawn TITO grant ID")
    parser.add_argument(
        "--out",
        required=True,
        type=Path,
        help="New protected worklist path outside this repository (mode 0600)",
    )
    args = parser.parse_args()
    if not args.tenant.strip() or not args.grant_id.strip():
        parser.error("--tenant and --grant-id must be non-empty")
    database_url = os.getenv("APP_DATABASE_URL", "")
    if not database_url:
        parser.error("APP_DATABASE_URL is required")
    repository_root = Path(__file__).resolve().parents[1]
    output_path = args.out.expanduser().resolve()
    try:
        output_path.relative_to(repository_root)
    except ValueError:
        pass
    else:
        parser.error("--out must be outside the repository")
    if not output_path.parent.is_dir():
        parser.error("--out parent directory must already exist")
    try:
        manifest = asyncio.run(build_worklist(database_url, args.tenant, args.grant_id))
        write_private_manifest(output_path, manifest)
    except Exception as exc:
        parser.error(f"TITO withdrawal worklist failed ({type(exc).__name__})")
    canonical = json.dumps(manifest, sort_keys=True, separators=(",", ":")).encode()
    print(
        json.dumps(
            {
                "status": "worklist_created",
                "entry_count": len(manifest["entries"]),
                "grant_id_sha256": manifest["grant_id_sha256"],
                "worklist_sha256": manifest["worklist_sha256"],
                "file_sha256": sha256(canonical).hexdigest(),
                "external_outcome_verified": False,
                "output_mode": "0600",
            },
            sort_keys=True,
            separators=(",", ":"),
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
