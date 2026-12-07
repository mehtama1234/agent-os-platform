"""Cryptographic executive decision-replay aggregator (ADR-256).

Pure Python stdlib, zero external dependencies.

Binds all five decision-replay links plus the W3C TraceContext ``trace_id`` into
a deterministic SHA-256 ``replay_chain_sha256`` while enforcing fail-closed digest
validation, zero raw secret leakage in ``privacy_audit``, and ADR-238 local
honesty labels:
- ``evidence_class = "repository_local_only"``
- ``external_m5_acceptance = "not_established"``
"""

from __future__ import annotations

import copy
import hashlib
import json
import math
import re
from typing import Any

from packages.core.otel_trace import (
    REDACTED_ATTR,
    contains_raw_secret_value,
    is_secret_attribute_key,
)

EVIDENCE_CLASS = "repository_local_only"
EXTERNAL_M5_ACCEPTANCE = "not_established"
SCHEMA_VERSION = "1.0"

_HEX_64_RE = re.compile(r"^[0-9a-f]{64}$")
_HEX_32_RE = re.compile(r"^[0-9a-f]{32}$")
_SSN_RE = re.compile(r"\b(?!000|666|9\d{2})\d{3}-(?!00)\d{2}-(?!0000)\d{4}\b")
_REDACTED_PLACEHOLDER_RE = re.compile(r"^\[REDACTED(?:[:_][A-Za-z0-9:_-]+)?\]$")

_DISALLOWED_RAW_AUDIT_KEYS: frozenset[str] = frozenset(
    {
        "raw_secret",
        "raw_token",
        "raw_payload",
        "raw_pii",
        "matched_secret",
        "matched_text",
        "plaintext_secret",
    }
)


def _canonical_json_bytes(payload: Any) -> bytes:
    return json.dumps(
        payload,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=True,
        allow_nan=False,
    ).encode("utf-8")


def _sha256_canonical(payload: Any) -> str:
    return hashlib.sha256(_canonical_json_bytes(payload)).hexdigest()


def _validate_non_empty_str(value: Any, field_name: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field_name} must be a non-empty string")
    return value


def _validate_sha256_hex(value: Any, field_name: str) -> str:
    if not isinstance(value, str) or not _HEX_64_RE.match(value):
        raise ValueError(f"{field_name} must be a lowercase 64-hex SHA-256 digest")
    return value


def _validate_trace_id(trace_id: Any) -> str:
    if (
        not isinstance(trace_id, str)
        or not _HEX_32_RE.match(trace_id)
        or trace_id == "0" * 32
    ):
        raise ValueError(
            "trace_id must be a non-zero lowercase 32-hex W3C TraceContext ID"
        )
    return trace_id


def _is_redacted_placeholder(value: Any) -> bool:
    return isinstance(value, str) and (
        value == REDACTED_ATTR or bool(_REDACTED_PLACEHOLDER_RE.match(value))
    )


def _assert_no_raw_secret_leakage(obj: Any, *, context: str, path: str = "$") -> None:
    """Fail-closed recursive scan rejecting raw secrets or unredacted secret fields."""
    if isinstance(obj, str):
        if contains_raw_secret_value(obj) or _SSN_RE.search(obj):
            raise ValueError(
                f"{context} contains raw secret or sensitive PII leakage at {path}"
            )
        return

    if isinstance(obj, dict):
        for raw_key, value in obj.items():
            key = str(raw_key)
            key_lower = key.strip().lower()
            child_path = f"{path}.{key}"

            if key_lower in _DISALLOWED_RAW_AUDIT_KEYS and value is not None:
                if not _is_redacted_placeholder(value):
                    raise ValueError(
                        f"{context} contains disallowed raw secret field at {child_path}"
                    )

            if is_secret_attribute_key(key) and value is not None:
                if not _is_redacted_placeholder(value):
                    raise ValueError(
                        f"{context} contains unredacted secret-like key at {child_path}"
                    )

            _assert_no_raw_secret_leakage(value, context=context, path=child_path)
        return

    if isinstance(obj, (list, tuple)):
        for idx, item in enumerate(obj):
            _assert_no_raw_secret_leakage(
                item, context=context, path=f"{path}[{idx}]"
            )


def _extract_trace_id_from_otlp(trace_export: dict[str, Any]) -> str:
    """Extract and validate a single W3C trace_id from an OTLP-JSON trace export."""
    if not isinstance(trace_export, dict):
        raise ValueError("trace_export must be a dict")

    resource_spans = trace_export.get("resourceSpans")
    if not isinstance(resource_spans, list) or not resource_spans:
        raise ValueError("trace_export must contain a non-empty 'resourceSpans' list")

    span_trace_ids: set[str] = set()
    resource_trace_ids: set[str] = set()

    for resource_span in resource_spans:
        if not isinstance(resource_span, dict):
            raise ValueError("each entry in resourceSpans must be a dict")

        resource = resource_span.get("resource")
        if isinstance(resource, dict):
            attrs = resource.get("attributes")
            if isinstance(attrs, list):
                for attr in attrs:
                    if (
                        isinstance(attr, dict)
                        and attr.get("key") == "agent_os.trace_id"
                        and isinstance(attr.get("value"), dict)
                        and isinstance(attr["value"].get("stringValue"), str)
                    ):
                        resource_trace_ids.add(
                            _validate_trace_id(attr["value"]["stringValue"])
                        )

        scope_spans = resource_span.get("scopeSpans")
        if not isinstance(scope_spans, list):
            raise ValueError("each resourceSpan must contain a 'scopeSpans' list")

        for scope_span in scope_spans:
            if not isinstance(scope_span, dict):
                raise ValueError("each entry in scopeSpans must be a dict")
            spans = scope_span.get("spans")
            if not isinstance(spans, list):
                raise ValueError("each scopeSpan must contain a 'spans' list")
            for span in spans:
                if not isinstance(span, dict):
                    raise ValueError("each span in scopeSpans must be a dict")
                span_trace_ids.add(_validate_trace_id(span.get("traceId")))

    if span_trace_ids:
        if len(span_trace_ids) != 1:
            raise ValueError(
                "trace_export spans must all belong to a single trace_id"
            )
        trace_id = next(iter(span_trace_ids))
        if resource_trace_ids and resource_trace_ids != {trace_id}:
            raise ValueError(
                "trace_export resource trace_id does not match span traceId"
            )
        return trace_id

    if len(resource_trace_ids) == 1:
        return next(iter(resource_trace_ids))

    raise ValueError("trace_export does not contain a valid W3C trace_id")


def compute_replay_chain_sha256(
    *,
    tenant_id: str,
    decision_id: str,
    product: str,
    trace_id: str,
    source_span_sha256: str,
    policy_sha256: str,
    privacy_audit_sha256: str,
    verifier_proof_sha256: str,
    human_approval_digest: str | None,
) -> str:
    """Compute the deterministic SHA-256 binding all 5 chain links + trace_id."""
    chain_input = {
        "schema_version": SCHEMA_VERSION,
        "tenant_id": tenant_id,
        "decision_id": decision_id,
        "product": product,
        "trace_id": trace_id,
        "links": {
            "1_source_span_sha256": source_span_sha256,
            "2_policy_sha256": policy_sha256,
            "3_privacy_audit_sha256": privacy_audit_sha256,
            "4_verifier_proof_sha256": verifier_proof_sha256,
            "5_human_approval_digest": human_approval_digest,
        },
        "evidence_class": EVIDENCE_CLASS,
        "external_m5_acceptance": EXTERNAL_M5_ACCEPTANCE,
    }
    return _sha256_canonical(chain_input)


def build_decision_replay_bundle(
    *,
    tenant_id: str,
    decision_id: str,
    product: str,
    source_span_sha256: str,
    policy_sha256: str,
    privacy_audit: dict[str, Any],
    verifier_proof_sha256: str,
    human_approval_digest: str | None,
    trace_export: dict[str, Any],
    verified_resolutions_per_hour: float | None = None,
    unauthorized_actions: int = 0,
) -> dict[str, Any]:
    """Build a cryptographically chained executive decision-replay bundle."""
    _validate_non_empty_str(tenant_id, "tenant_id")
    _validate_non_empty_str(decision_id, "decision_id")
    _validate_non_empty_str(product, "product")

    _validate_sha256_hex(source_span_sha256, "source_span_sha256")
    _validate_sha256_hex(policy_sha256, "policy_sha256")
    _validate_sha256_hex(verifier_proof_sha256, "verifier_proof_sha256")
    if human_approval_digest is not None:
        _validate_sha256_hex(human_approval_digest, "human_approval_digest")

    if (
        isinstance(unauthorized_actions, bool)
        or not isinstance(unauthorized_actions, int)
        or unauthorized_actions < 0
    ):
        raise ValueError("unauthorized_actions must be a non-negative integer")

    if verified_resolutions_per_hour is not None:
        if (
            isinstance(verified_resolutions_per_hour, bool)
            or not isinstance(verified_resolutions_per_hour, (int, float))
            or not math.isfinite(verified_resolutions_per_hour)
            or verified_resolutions_per_hour < 0
        ):
            raise ValueError(
                "verified_resolutions_per_hour must be a finite non-negative number or None"
            )
        verified_resolutions_per_hour = float(verified_resolutions_per_hour)

    if not isinstance(privacy_audit, dict):
        raise ValueError("privacy_audit must be a dict")
    _assert_no_raw_secret_leakage(privacy_audit, context="privacy_audit")

    trace_id = _extract_trace_id_from_otlp(trace_export)
    _assert_no_raw_secret_leakage(trace_export, context="trace_export")

    privacy_audit_copy = copy.deepcopy(privacy_audit)
    trace_export_copy = copy.deepcopy(trace_export)
    privacy_audit_sha256 = _sha256_canonical(privacy_audit_copy)

    replay_chain_sha256 = compute_replay_chain_sha256(
        tenant_id=tenant_id,
        decision_id=decision_id,
        product=product,
        trace_id=trace_id,
        source_span_sha256=source_span_sha256,
        policy_sha256=policy_sha256,
        privacy_audit_sha256=privacy_audit_sha256,
        verifier_proof_sha256=verifier_proof_sha256,
        human_approval_digest=human_approval_digest,
    )

    return {
        "schema_version": SCHEMA_VERSION,
        "tenant_id": tenant_id,
        "decision_id": decision_id,
        "product": product,
        "trace_id": trace_id,
        "chain": {
            "source_span_sha256": source_span_sha256,
            "policy_sha256": policy_sha256,
            "privacy_audit_sha256": privacy_audit_sha256,
            "verifier_proof_sha256": verifier_proof_sha256,
            "human_approval_digest": human_approval_digest,
        },
        "replay_chain_sha256": replay_chain_sha256,
        "privacy_audit": privacy_audit_copy,
        "trace_export": trace_export_copy,
        "metrics": {
            "verified_resolutions_per_hour": verified_resolutions_per_hour,
            "unauthorized_actions": unauthorized_actions,
        },
        "evidence_class": EVIDENCE_CLASS,
        "external_m5_acceptance": EXTERNAL_M5_ACCEPTANCE,
    }


def verify_decision_replay_bundle(bundle: dict[str, Any]) -> bool:
    """Recompute and verify a decision-replay bundle's chain digest and honesty pins."""
    if not isinstance(bundle, dict):
        return False

    if (
        bundle.get("evidence_class") != EVIDENCE_CLASS
        or bundle.get("external_m5_acceptance") != EXTERNAL_M5_ACCEPTANCE
    ):
        return False

    chain = bundle.get("chain")
    if not isinstance(chain, dict):
        return False

    try:
        tenant_id = _validate_non_empty_str(bundle.get("tenant_id"), "tenant_id")
        decision_id = _validate_non_empty_str(bundle.get("decision_id"), "decision_id")
        product = _validate_non_empty_str(bundle.get("product"), "product")
        trace_id = _validate_trace_id(bundle.get("trace_id"))
        source_span_sha256 = _validate_sha256_hex(
            chain.get("source_span_sha256"), "source_span_sha256"
        )
        policy_sha256 = _validate_sha256_hex(
            chain.get("policy_sha256"), "policy_sha256"
        )
        recorded_privacy_sha256 = _validate_sha256_hex(
            chain.get("privacy_audit_sha256"), "privacy_audit_sha256"
        )
        verifier_proof_sha256 = _validate_sha256_hex(
            chain.get("verifier_proof_sha256"), "verifier_proof_sha256"
        )
        human_approval_digest = chain.get("human_approval_digest")
        if human_approval_digest is not None:
            _validate_sha256_hex(human_approval_digest, "human_approval_digest")

        privacy_audit = bundle.get("privacy_audit")
        if not isinstance(privacy_audit, dict):
            return False
        _assert_no_raw_secret_leakage(privacy_audit, context="privacy_audit")
        computed_privacy_sha256 = _sha256_canonical(privacy_audit)
        if computed_privacy_sha256 != recorded_privacy_sha256:
            return False

        trace_export = bundle.get("trace_export")
        extracted_trace_id = _extract_trace_id_from_otlp(trace_export)
        if extracted_trace_id != trace_id:
            return False
        _assert_no_raw_secret_leakage(trace_export, context="trace_export")

        expected_replay_sha256 = compute_replay_chain_sha256(
            tenant_id=tenant_id,
            decision_id=decision_id,
            product=product,
            trace_id=trace_id,
            source_span_sha256=source_span_sha256,
            policy_sha256=policy_sha256,
            privacy_audit_sha256=computed_privacy_sha256,
            verifier_proof_sha256=verifier_proof_sha256,
            human_approval_digest=human_approval_digest,
        )
    except ValueError:
        return False

    return bundle.get("replay_chain_sha256") == expected_replay_sha256
