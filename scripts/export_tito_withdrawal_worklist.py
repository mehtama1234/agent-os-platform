"""Write a protected worklist for pending or ambiguous TITO reconciliation.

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

from sqlalchemy import and_, or_, select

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


def _has_source_family_binding(bindings, source_family_id: str) -> bool:
    return (
        isinstance(bindings, list)
        and any(
            isinstance(binding, dict)
            and binding.get("source_family_id") == source_family_id
            for binding in bindings
        )
    )


_BASE_BINDING_FIELDS = {"purpose", "grant_id", "source_ref", "source_sha256"}
_FAMILY_BINDING_FIELDS = _BASE_BINDING_FIELDS | {
    "source_family_id", "family_registration_sha256"
}


async def build_worklist(
    database_url: str,
    tenant_id: str,
    *,
    grant_id: str | None = None,
    source_family_id: str | None = None,
) -> dict:
    if bool(grant_id) == bool(source_family_id):
        raise ValueError("specify exactly one of grant_id or source_family_id")
    journal = Journal(database_url)
    try:
        await journal.open()
        async with journal.engine.connect() as connection:
            async with connection.begin():
                await set_tenant_context(connection, tenant_id)
                unresolved_request_ids = select(tito_provider_calls.c.request_id).where(
                    tito_provider_calls.c.tenant_id == tenant_id,
                    or_(
                        tito_provider_calls.c.status.in_(("dispatching", "ambiguous")),
                        and_(
                            tito_provider_calls.c.status == "abandoned",
                            tito_provider_calls.c.review_disposition.is_(None),
                        ),
                    ),
                )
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
                            or_(
                                and_(
                                    tito_requests.c.status == "pending",
                                    tito_requests.c.purged_at.is_(None),
                                ),
                                tito_requests.c.upstream_request_id.in_(
                                    unresolved_request_ids
                                ),
                            ),
                        ).order_by(tito_requests.c.run_id, tito_requests.c.turn_index)
                    )
                ).all()
                entries = []
                for request in requests:
                    bindings = request.purpose_grant_bindings
                    has_target = (
                        _has_exact_grant_binding(bindings, grant_id)
                        if grant_id is not None
                        else _has_source_family_binding(bindings, source_family_id)
                    )
                    binding_shapes = (
                        {frozenset(binding) for binding in bindings if isinstance(binding, dict)}
                        if isinstance(bindings, list)
                        else set()
                    )
                    family_binding_malformed = (
                        binding_shapes == {frozenset(_FAMILY_BINDING_FIELDS)}
                        and (
                            not all(isinstance(binding, dict) for binding in bindings)
                            or len({binding.get("source_family_id") for binding in bindings}) != 1
                            or len({binding.get("family_registration_sha256") for binding in bindings}) != 1
                            or any(
                                not isinstance(binding.get("source_family_id"), str)
                                or not binding.get("source_family_id")
                                or not isinstance(binding.get("family_registration_sha256"), str)
                                or len(binding.get("family_registration_sha256", "")) != 64
                                or any(
                                    char not in "0123456789abcdef"
                                    for char in binding.get("family_registration_sha256", "")
                                )
                                for binding in bindings
                            )
                        )
                    )
                    binding_unknown = (
                        not isinstance(bindings, list)
                        or len(bindings) != 3
                        or binding_shapes not in (
                            {frozenset(_BASE_BINDING_FIELDS)},
                            {frozenset(_FAMILY_BINDING_FIELDS)},
                        )
                        or family_binding_malformed
                        or not all(
                            isinstance(binding, dict)
                            and set(binding) in (_BASE_BINDING_FIELDS, _FAMILY_BINDING_FIELDS)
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
                                tito_provider_calls.c.review_disposition,
                            ).where(
                                tito_provider_calls.c.tenant_id == tenant_id,
                                tito_provider_calls.c.request_id
                                == request.upstream_request_id,
                            )
                        )
                    ).mappings().one_or_none()
                    provider_unresolved = bool(
                        provider_call is not None
                        and (
                            provider_call["status"] in {"dispatching", "ambiguous"}
                            or (
                                provider_call["status"] == "abandoned"
                                and provider_call["review_disposition"] is None
                            )
                        )
                    )
                    if (
                        request.status != "pending"
                        and not provider_unresolved
                    ):
                        continue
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
                            "provider_reconciliation_required": provider_unresolved,
                            "lineage_status": (
                                "exact_target_match"
                                if has_target and not binding_unknown
                                else "owner_review_required"
                            ),
                            "external_outcome_verified": False,
                        }
                    )
        digest_payload = {
            "format": "tito-withdrawal-worklist/v2",
            "tenant_id": tenant_id,
            "selector_type": "grant" if grant_id is not None else "source_family",
            "grant_id_sha256": (
                sha256(grant_id.encode()).hexdigest() if grant_id is not None else None
            ),
            "source_family_id_sha256": (
                sha256(source_family_id.encode()).hexdigest()
                if source_family_id is not None
                else None
            ),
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
    parser.add_argument("--grant-id", help="Withdrawn TITO grant ID")
    parser.add_argument(
        "--source-family-id",
        help="Withdrawn source-family ID for linked TITO reconciliation",
    )
    parser.add_argument(
        "--out",
        required=True,
        type=Path,
        help="New protected worklist path outside this repository (mode 0600)",
    )
    args = parser.parse_args()
    if not args.tenant.strip():
        parser.error("--tenant must be non-empty")
    if bool(args.grant_id) == bool(args.source_family_id):
        parser.error("specify exactly one of --grant-id or --source-family-id")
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
        manifest = asyncio.run(
            build_worklist(
                database_url,
                args.tenant,
                grant_id=args.grant_id,
                source_family_id=args.source_family_id,
            )
        )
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
