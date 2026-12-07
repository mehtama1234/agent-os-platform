"""Unit tests for ADR-249 runtime contextual privacy and egress guard."""

from __future__ import annotations

import hashlib
import json

import pytest

from packages.plane1_execution.privacy_guard import (
    ContextualPrivacyGuard,
    PrivacyPolicy,
    audit_egress,
    redact_payload,
)


def _sha256(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


@pytest.mark.parametrize(
    ("secret_token", "expected_category"),
    [
        ("sk-live-9876543210abcdef1234", "secret_api_key"),
        ("Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.payload.sig", "secret_bearer_token"),
        ("ghp_1234567890abcdef1234567890abcdef1234", "secret_github_token"),
        (
            "-----BEGIN RSA PRIVATE KEY-----\nMIIEowIBAAKCAQEAtoken\n-----END RSA PRIVATE KEY-----",
            "secret_private_key",
        ),
        ("AKIAIOSFODNN7EXAMPLE", "secret_aws_access_key"),
    ],
)
def test_blocks_secrets_without_echoing_raw_token(
    secret_token: str,
    expected_category: str,
) -> None:
    payload = f"Forward this header value: {secret_token} to upstream."
    result = audit_egress(payload, destination="hosted_model", scope="inference")

    assert result.allowed is False
    assert expected_category in result.blocked_categories
    assert any(
        f.category == expected_category
        and f.destination == "hosted_model"
        and f.match_sha256 == _sha256(secret_token)
        for f in result.findings
    )

    serialized = json.dumps(result.to_dict(), sort_keys=True)
    assert secret_token not in serialized
    assert payload not in serialized
    for finding in result.to_dict()["findings"]:
        assert set(finding.keys()) == {
            "category",
            "destination",
            "match_sha256",
            "redaction_hint",
        }
        assert len(finding["match_sha256"]) == 64


def test_blocks_ssn_and_luhn_valid_pan_without_echo() -> None:
    ssn = "123-45-6789"
    # Luhn-valid synthetic test PAN (16 digits)
    pan = "4532-0151-1283-0366"
    pan_digits = pan.replace("-", "")
    payload = f"Applicant SSN {ssn} and card {pan}."

    result = audit_egress(payload, destination="memory_bank", scope="session_memory")
    assert result.allowed is False
    assert "pii_ssn" in result.blocked_categories
    assert "pii_payment_card" in result.blocked_categories
    assert any(f.match_sha256 == _sha256(ssn) for f in result.findings)
    assert any(f.match_sha256 == _sha256(pan_digits) for f in result.findings)

    serialized = json.dumps(result.to_dict(), sort_keys=True)
    assert ssn not in serialized
    assert pan not in serialized
    assert pan_digits not in serialized


def test_luhn_invalid_number_does_not_trigger_pan_finding() -> None:
    # Fails Luhn check (last digit altered from valid PAN)
    non_pan = "4532-0151-1283-0367"
    result = audit_egress(
        f"Tracking reference {non_pan} for warehouse batch.",
        destination="hosted_model",
        scope="inference",
    )
    assert result.allowed is True
    assert result.findings == ()


def test_quasi_identifier_linkage_requires_three_distinct_families() -> None:
    # Only 2 families (email + phone) -> below linkage threshold of 3
    two_family_payload = "Contact alice@example.com or 415-555-0199 for scheduling."
    two_result = audit_egress(
        two_family_payload,
        destination="hosted_model",
        scope="inference",
    )
    assert two_result.allowed is True
    assert two_result.findings == ()

    # 3 families (email + phone + DOB) -> blocked for re-identification risk
    three_family_payload = (
        "Record: alice@example.com, phone 415-555-0199, DOB 1991-04-18."
    )
    three_result = audit_egress(
        three_family_payload,
        destination="hosted_model",
        scope="inference",
    )
    assert three_result.allowed is False
    assert three_result.blocked_categories == ("quasi_identifier_linkage",)
    serialized = json.dumps(three_result.to_dict(), sort_keys=True)
    assert "alice@example.com" not in serialized
    assert "415-555-0199" not in serialized
    assert "1991-04-18" not in serialized

    # 3 families (email + phone + ZIP) -> also blocked
    zip_family_payload = (
        "Record: bob@example.org, (650) 555-0142, ZIP 94305."
    )
    zip_result = audit_egress(
        zip_family_payload,
        destination="memory_bank",
        scope="session_memory",
    )
    assert zip_result.allowed is False
    assert zip_result.blocked_categories == ("quasi_identifier_linkage",)
    assert "94305" not in json.dumps(zip_result.to_dict())


def test_unauthorized_destination_and_scope_fail_closed() -> None:
    benign = "Summarize the quarterly latency chart."

    no_scope_model = audit_egress(benign, destination="hosted_model", scope=None)
    assert no_scope_model.allowed is False
    assert no_scope_model.blocked_categories == ("unauthorized_destination_scope",)

    wrong_scope_memory = audit_egress(
        benign, destination="memory_bank", scope="public_export"
    )
    assert wrong_scope_memory.allowed is False
    assert wrong_scope_memory.blocked_categories == ("unauthorized_destination_scope",)

    unknown_dest = audit_egress(benign, destination="untrusted_webhook", scope="public")
    assert unknown_dest.allowed is False
    assert unknown_dest.blocked_categories == ("unauthorized_destination",)

    strict_policy = PrivacyPolicy(allowed_destinations=frozenset({"audit_log"}))
    guard = ContextualPrivacyGuard(policy=strict_policy)
    blocked_model = guard.evaluate(benign, destination="hosted_model", scope="inference")
    assert blocked_model.allowed is False
    assert blocked_model.blocked_categories == ("unauthorized_destination",)


def test_clean_benign_passthrough_across_authorized_destinations() -> None:
    guard = ContextualPrivacyGuard()
    cases = [
        ("hosted_model", "inference"),
        ("memory_bank", "session_memory"),
        ("audit_log", "audit"),
        ("external_tool", "tool_io"),
    ]
    payload = "Compute rolling median of synthetic benchmark latency in milliseconds."
    for destination, scope in cases:
        result = guard.evaluate(payload, destination=destination, scope=scope)
        assert result.allowed is True
        assert result.findings == ()
        assert result.blocked_categories == ()
        assert result.payload_sha256 == _sha256(payload)


def test_redact_payload_is_deterministic_and_strips_raw_values() -> None:
    api_key = "sk-proj-abcdef1234567890xyz"
    ssn = "123-45-6789"
    text = f"Use key {api_key} for user {ssn} in test run."

    redacted_1, findings_1 = redact_payload(text, destination="audit_log")
    redacted_2, findings_2 = redact_payload(text, destination="audit_log")

    assert redacted_1 == redacted_2
    assert findings_1 == findings_2
    assert api_key not in redacted_1
    assert ssn not in redacted_1
    assert f"[REDACTED:secret_api_key:{_sha256(api_key)[:8]}]" in redacted_1
    assert f"[REDACTED:pii_ssn:{_sha256(ssn)[:8]}]" in redacted_1
    assert len(findings_1) == 2

    # Quasi-identifier linkage redaction
    linked_text = "User alice@example.com, 415-555-0199, DOB 1991-04-18, ZIP 94305."
    redacted_linked, linked_findings = redact_payload(linked_text, destination="audit_log")
    assert "alice@example.com" not in redacted_linked
    assert "415-555-0199" not in redacted_linked
    assert "1991-04-18" not in redacted_linked
    assert "94305" not in redacted_linked
    assert "[REDACTED:quasi_identifier_linkage:" in redacted_linked
    assert len(linked_findings) == 4
