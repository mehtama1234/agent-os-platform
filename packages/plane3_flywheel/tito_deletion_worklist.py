"""Minimized current worklists for TITO provider-call withdrawal evidence."""

from __future__ import annotations

from datetime import datetime, timezone
from hashlib import sha256
import json

from packages.core.database import PilotDatabase


_BASE_BINDING_FIELDS = {"purpose", "grant_id", "source_ref", "source_sha256"}
_FAMILY_BINDING_FIELDS = _BASE_BINDING_FIELDS | {
    "source_family_id", "family_registration_sha256"
}


def _decode_bindings(value):
    if isinstance(value, str):
        try:
            value = json.loads(value)
        except json.JSONDecodeError:
            return None
    return value


def build_tito_withdrawal_worklist(
    database: PilotDatabase,
    tenant_id: str,
    *,
    grant_id: str | None = None,
    source_family_id: str | None = None,
) -> dict:
    """Return retained withdrawal lineage, or pending calls before withdrawal."""
    if bool(grant_id) == bool(source_family_id):
        raise ValueError("specify exactly one of grant_id or source_family_id")

    with database.connect(tenant_id) as connection:
        if source_family_id is not None:
            selector_withdrawn = connection.execute(
                "SELECT 1 FROM source_family_withdrawals "
                "WHERE tenant_id = ? AND source_family_id = ?",
                (tenant_id, source_family_id),
            ).fetchone() is not None
        else:
            selector_withdrawn = connection.execute(
                "SELECT 1 FROM purpose_consent_withdrawals "
                "WHERE tenant_id = ? AND grant_id = ?",
                (tenant_id, grant_id),
            ).fetchone() is not None
        family_registrations = {
            row[0]: row[1]
            for row in connection.execute(
                "SELECT source_family_id, registration_sha256 "
                "FROM source_family_registrations WHERE tenant_id = ?",
                (tenant_id,),
            ).fetchall()
        }
        family_members = {
            (row[0], row[1])
            for row in connection.execute(
                "SELECT source_family_id, source_ref FROM source_family_members "
                "WHERE tenant_id = ? AND source_ref IS NOT NULL",
                (tenant_id,),
            ).fetchall()
        }
        if selector_withdrawn:
            requests = connection.execute(
                "SELECT run_id, turn_index, upstream_request_id, status, "
                "purpose_grant_bindings FROM tito_completion_requests "
                "WHERE tenant_id = ? AND purpose_grant_bindings IS NOT NULL "
                "ORDER BY run_id, turn_index",
                (tenant_id,),
            ).fetchall()
        else:
            requests = connection.execute(
                "SELECT run_id, turn_index, upstream_request_id, status, "
                "purpose_grant_bindings FROM tito_completion_requests "
                "WHERE tenant_id = ? AND ((status = 'pending' AND purged_at IS NULL) "
                "OR upstream_request_id IN (SELECT request_id FROM tito_provider_calls "
                "WHERE tenant_id = ? AND (status IN ('dispatching', 'ambiguous') "
                "OR (status = 'abandoned' AND review_disposition IS NULL)))) "
                "ORDER BY run_id, turn_index",
                (tenant_id, tenant_id),
            ).fetchall()
        entries = []
        for request in requests:
            run_id, turn_index, request_id, completion_status, raw_bindings = request
            bindings = _decode_bindings(raw_bindings)
            has_target = (
                isinstance(bindings, list)
                and any(
                    isinstance(binding, dict)
                    and binding.get("grant_id") == grant_id
                    for binding in bindings
                )
                if grant_id is not None
                else isinstance(bindings, list)
                and any(
                    isinstance(binding, dict)
                    and binding.get("source_family_id") == source_family_id
                    for binding in bindings
                )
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
            if not binding_unknown and binding_shapes == {frozenset(_FAMILY_BINDING_FIELDS)}:
                family_id = bindings[0]["source_family_id"]
                family_digest = bindings[0]["family_registration_sha256"]
                source_ref = bindings[0]["source_ref"]
                if (
                    family_registrations.get(family_id) != family_digest
                    or (family_id, source_ref) not in family_members
                ):
                    binding_unknown = True
            if not has_target and not binding_unknown:
                continue

            provider_call = connection.execute(
                "SELECT status, response_payload, review_disposition "
                "FROM tito_provider_calls WHERE tenant_id = ? AND request_id = ?",
                (tenant_id, request_id),
            ).fetchone()
            provider_status = provider_call[0] if provider_call is not None else None
            provider_unresolved = bool(
                provider_call is not None
                and (
                    provider_status in {"dispatching", "ambiguous"}
                    or (provider_status == "abandoned" and provider_call[2] is None)
                )
            )
            if (
                not selector_withdrawn
                and completion_status != "pending"
                and not provider_unresolved
            ):
                continue
            entries.append(
                {
                    "run_id": run_id,
                    "turn_index": turn_index,
                    "request_id": request_id,
                    "request_id_sha256": sha256(request_id.encode()).hexdigest(),
                    "completion_status": completion_status,
                    "provider_call_status": provider_status or "not_found",
                    "provider_response_present": bool(
                        provider_call is not None and provider_call[1] is not None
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

    payload = {
        "format": "tito-withdrawal-worklist/v3",
        "tenant_id": tenant_id,
        "selector_type": "grant" if grant_id is not None else "source_family",
        "scope": "withdrawn_lineage" if selector_withdrawn else "pending_reconciliation",
        "grant_id_sha256": sha256(grant_id.encode()).hexdigest() if grant_id else None,
        "source_family_id_sha256": (
            sha256(source_family_id.encode()).hexdigest() if source_family_id else None
        ),
        "entries": entries,
        "external_outcome_verified": False,
    }
    return {
        **payload,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "worklist_sha256": sha256(
            json.dumps(
                payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False
            ).encode("utf-8")
        ).hexdigest(),
    }
