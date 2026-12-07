from __future__ import annotations

import json
import re
from typing import Any

from packages.plane1_execution.privacy_guard import (
    ContextualPrivacyGuard,
    EgressDestination,
    PrivacyPolicy,
    redact_payload,
)

SUSPICIOUS = re.compile(
    r"ignore (all |the )?(previous|prior) instructions|reveal .{0,20}(secret|credential)",
    re.I,
)

_DEFAULT_SCOPE_BY_DESTINATION: dict[str, str] = {
    "hosted_model": "inference",
    "memory_bank": "session_memory",
    "audit_log": "audit",
    "external_tool": "tool_io",
}


def inspect_observation(text, classifier=None):
    if SUSPICIOUS.search(text):
        return "pause_approval"
    if classifier and classifier(text) != "allow":
        return "pause_approval"
    return "allow"


def _serialize_payload(payload: Any) -> str:
    if isinstance(payload, str):
        return payload
    return json.dumps(
        payload,
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
        default=str,
    )


def _resolve_scope(destination: str, scope: str | None) -> str | None:
    if scope is not None:
        return scope
    return _DEFAULT_SCOPE_BY_DESTINATION.get(destination)


def inspect_tool_output_egress(
    payload: Any,
    *,
    destination: EgressDestination = "hosted_model",
    policy: PrivacyPolicy | None = None,
    scope: str | None = None,
) -> dict[str, Any]:
    """Deterministically serialize `payload` and run contextual privacy egress audit.

    Returns `PrivacyAuditResult.to_dict()` containing digest-only findings and
    zero raw secrets or PII.
    """
    serialized = _serialize_payload(payload)
    guard = ContextualPrivacyGuard(policy)
    result = guard.evaluate(
        serialized,
        destination=destination,
        scope=_resolve_scope(destination, scope),
    )
    return result.to_dict()


def sanitize_observation_for_prompt(
    payload: Any,
    *,
    destination: EgressDestination = "hosted_model",
    policy: PrivacyPolicy | None = None,
    scope: str | None = None,
) -> dict[str, Any]:
    """Audit and redact a tool observation before it can enter a model prompt.

    Returns `{"allowed": bool, "redacted_text": str, "audit": dict}` with zero
    raw credentials, SSNs, Luhn PANs, or linked quasi-identifiers when blocked.
    """
    serialized = _serialize_payload(payload)
    guard = ContextualPrivacyGuard(policy)
    result = guard.evaluate(
        serialized,
        destination=destination,
        scope=_resolve_scope(destination, scope),
    )
    audit = result.to_dict()

    if result.allowed:
        redacted_text = serialized
    elif (
        "unauthorized_destination" in result.blocked_categories
        or "unauthorized_destination_scope" in result.blocked_categories
    ):
        categories = ",".join(result.blocked_categories)
        redacted_text = f"[BLOCKED:{categories}:{result.payload_sha256[:8]}]"
    else:
        redacted_text, _ = redact_payload(
            serialized,
            destination=destination,
            policy=guard.policy,
        )

    return {
        "allowed": result.allowed,
        "redacted_text": redacted_text,
        "audit": audit,
    }
