"""Unit tests for ADR-256 OTel span recorder and cryptographic decision-replay bundle."""

from __future__ import annotations

import copy
import re
import time

import pytest

from packages.core.otel_trace import REDACTED_ATTR, AgentSpanRecorder, SpanRecord
from packages.plane4_surface.decision_replay import (
    EVIDENCE_CLASS,
    EXTERNAL_M5_ACCEPTANCE,
    build_decision_replay_bundle,
    verify_decision_replay_bundle,
)

HEX_32 = re.compile(r"^[0-9a-f]{32}$")
HEX_16 = re.compile(r"^[0-9a-f]{16}$")
HEX_64 = re.compile(r"^[0-9a-f]{64}$")

DIGEST_SOURCE = "a" * 64
DIGEST_POLICY = "b" * 64
DIGEST_VERIFIER = "c" * 64
DIGEST_HUMAN = "d" * 64


def _sample_trace_export(
    *,
    tenant_id: str = "tenant-alpha",
    trace_id: str | None = None,
) -> tuple[AgentSpanRecorder, dict]:
    recorder = AgentSpanRecorder(tenant_id=tenant_id, trace_id=trace_id)
    with recorder.start_span(
        "plane1.plan_and_execute",
        "plane1_execution",
        {
            "cost_usd": 0.0125,
            "kv_cache_hits": 3,
            "kv_cache_misses": 1,
            "prompt_tokens": 512,
        },
    ):
        with recorder.start_span(
            "plane2.verify_proof",
            "plane2_verification",
            {"cost_usd": 0.0025, "verifier": "deterministic_sql"},
        ):
            pass
    return recorder, recorder.export_otlp_json()


def _sample_privacy_audit() -> dict:
    return {
        "allowed": True,
        "destination": "audit_log",
        "scope": "audit",
        "findings": [],
        "payload_sha256": "e" * 64,
    }


def test_w3c_trace_and_span_structure_and_nesting() -> None:
    recorder, otlp = _sample_trace_export()

    assert HEX_32.match(recorder.trace_id)
    assert recorder.trace_id != "0" * 32
    assert len(recorder.spans) == 2

    child_span, parent_span = recorder.spans[0], recorder.spans[1]
    assert child_span.name == "plane2.verify_proof"
    assert parent_span.name == "plane1.plan_and_execute"

    for span in recorder.spans:
        assert span.trace_id == recorder.trace_id
        assert HEX_16.match(span.span_id)
        assert span.span_id != "0" * 16
        assert span.start_ns > 0
        assert span.end_ns >= span.start_ns
        assert span.duration_ms >= 0.0
        assert span.traceparent == f"00-{span.trace_id}-{span.span_id}-01"

    assert parent_span.parent_span_id is None
    assert child_span.parent_span_id == parent_span.span_id

    # OTLP-JSON structure checks
    assert "resourceSpans" in otlp
    assert len(otlp["resourceSpans"]) == 1
    resource_span = otlp["resourceSpans"][0]
    resource_attrs = {
        a["key"]: a["value"]["stringValue"]
        for a in resource_span["resource"]["attributes"]
    }
    assert resource_attrs["tenant.id"] == "tenant-alpha"
    assert resource_attrs["agent_os.trace_id"] == recorder.trace_id

    otlp_spans = resource_span["scopeSpans"][0]["spans"]
    assert len(otlp_spans) == 2
    assert otlp_spans[0]["traceId"] == recorder.trace_id
    assert otlp_spans[0]["parentSpanId"] == parent_span.span_id
    assert "parentSpanId" not in otlp_spans[1]


def test_span_record_rejects_invalid_w3c_ids() -> None:
    now = time.time_ns()
    with pytest.raises(ValueError, match="trace_id"):
        SpanRecord(
            trace_id="0" * 32,
            span_id="1" * 16,
            name="bad",
            plane="plane1_execution",
            start_ns=now,
            end_ns=now,
            duration_ms=0.0,
        )
    with pytest.raises(ValueError, match="span_id"):
        SpanRecord(
            trace_id="1" * 32,
            span_id="NOTHEX",
            name="bad",
            plane="plane1_execution",
            start_ns=now,
            end_ns=now,
            duration_ms=0.0,
        )
    with pytest.raises(ValueError, match="trace_id"):
        AgentSpanRecorder(tenant_id="tenant-alpha", trace_id="A" * 32)


def test_secret_attribute_redaction_fail_closed() -> None:
    recorder = AgentSpanRecorder(tenant_id="tenant-sec")
    with recorder.start_span(
        "plane1.tool_call",
        "plane1_execution",
        {
            "authorization": "Bearer super-secret-jwt-value-12345",
            "api_key": "sk-proj-secretkeyvalue99999999",
            "password": "correct-horse-battery-staple",
            "token": "ghp_1234567890abcdef1234567890",
            "secret": "webhook_signing_secret",
            "http.header.Authorization": "Basic dXNlcjpwYXNz",
            "openai_api_key": "sk-live-anothersecret123456",
            "nested": {"client_secret": "nested-secret", "safe": "ok"},
            "unlabeled_raw": "Bearer raw-unlabeled-token-abcdef1234",
            "prompt_tokens": 256,
            "model": "gpt-test",
        },
    ) as span:
        span.set_attribute("db_password", "hunter2")

    recorded = recorder.spans[0]
    for key in (
        "authorization",
        "api_key",
        "password",
        "token",
        "secret",
        "http.header.Authorization",
        "openai_api_key",
        "unlabeled_raw",
        "db_password",
    ):
        assert recorded.attributes[key] == REDACTED_ATTR

    assert recorded.attributes["nested"]["client_secret"] == REDACTED_ATTR
    assert recorded.attributes["nested"]["safe"] == "ok"
    assert recorded.attributes["prompt_tokens"] == 256
    assert recorded.attributes["model"] == "gpt-test"

    otlp_str = str(recorder.export_otlp_json())
    for leaked in (
        "super-secret-jwt-value-12345",
        "sk-proj-secretkeyvalue99999999",
        "correct-horse-battery-staple",
        "ghp_1234567890abcdef1234567890",
        "webhook_signing_secret",
        "hunter2",
        "nested-secret",
        "raw-unlabeled-token-abcdef1234",
    ):
        assert leaked not in otlp_str


def test_summary_metrics_computation() -> None:
    recorder, _ = _sample_trace_export()
    metrics = recorder.summary_metrics()
    assert metrics["span_count"] == 2
    assert metrics["total_duration_ms"] >= 0.0
    assert metrics["kv_cache_hit_ratio"] == pytest.approx(0.75)
    assert metrics["total_cost_usd"] == pytest.approx(0.015)

    empty_recorder = AgentSpanRecorder(tenant_id="tenant-empty")
    assert empty_recorder.summary_metrics() == {
        "total_duration_ms": 0.0,
        "span_count": 0,
        "kv_cache_hit_ratio": 0.0,
        "total_cost_usd": 0.0,
    }


def test_span_recorder_closes_span_on_exception() -> None:
    recorder = AgentSpanRecorder(tenant_id="tenant-err")
    with pytest.raises(RuntimeError, match="boom"):
        with recorder.start_span("plane1.fail", "plane1_execution"):
            raise RuntimeError("boom")

    assert len(recorder.spans) == 1
    assert recorder.spans[0].attributes["error"] is True
    assert recorder.spans[0].attributes["error.type"] == "RuntimeError"
    otlp = recorder.export_otlp_json()
    assert otlp["resourceSpans"][0]["scopeSpans"][0]["spans"][0]["status"]["code"] == 2


def test_decision_replay_bundle_valid_deterministic_and_adr238_pinned() -> None:
    fixed_trace = "1" * 32
    _, trace_export = _sample_trace_export(trace_id=fixed_trace)
    privacy_audit = _sample_privacy_audit()

    bundle_a = build_decision_replay_bundle(
        tenant_id="tenant-alpha",
        decision_id="dec-001",
        product="vaultops",
        source_span_sha256=DIGEST_SOURCE,
        policy_sha256=DIGEST_POLICY,
        privacy_audit=privacy_audit,
        verifier_proof_sha256=DIGEST_VERIFIER,
        human_approval_digest=DIGEST_HUMAN,
        trace_export=trace_export,
        verified_resolutions_per_hour=14.5,
        unauthorized_actions=0,
    )
    bundle_b = build_decision_replay_bundle(
        tenant_id="tenant-alpha",
        decision_id="dec-001",
        product="vaultops",
        source_span_sha256=DIGEST_SOURCE,
        policy_sha256=DIGEST_POLICY,
        privacy_audit=privacy_audit,
        verifier_proof_sha256=DIGEST_VERIFIER,
        human_approval_digest=DIGEST_HUMAN,
        trace_export=trace_export,
        verified_resolutions_per_hour=14.5,
        unauthorized_actions=0,
    )

    assert HEX_64.match(bundle_a["replay_chain_sha256"])
    assert bundle_a["replay_chain_sha256"] == bundle_b["replay_chain_sha256"]
    assert bundle_a["trace_id"] == fixed_trace
    assert bundle_a["evidence_class"] == EVIDENCE_CLASS == "repository_local_only"
    assert (
        bundle_a["external_m5_acceptance"]
        == EXTERNAL_M5_ACCEPTANCE
        == "not_established"
    )
    assert bundle_a["metrics"] == {
        "verified_resolutions_per_hour": 14.5,
        "unauthorized_actions": 0,
    }
    assert verify_decision_replay_bundle(bundle_a) is True


def test_replay_chain_tamper_detection_on_every_link_and_trace_id() -> None:
    _, trace_a = _sample_trace_export(trace_id="1" * 32)
    _, trace_b = _sample_trace_export(trace_id="2" * 32)
    base_kwargs = {
        "tenant_id": "tenant-alpha",
        "decision_id": "dec-001",
        "product": "vaultops",
        "source_span_sha256": DIGEST_SOURCE,
        "policy_sha256": DIGEST_POLICY,
        "privacy_audit": _sample_privacy_audit(),
        "verifier_proof_sha256": DIGEST_VERIFIER,
        "human_approval_digest": DIGEST_HUMAN,
        "trace_export": trace_a,
    }
    base_bundle = build_decision_replay_bundle(**base_kwargs)
    base_digest = base_bundle["replay_chain_sha256"]

    mutations = [
        {"source_span_sha256": "9" * 64},
        {"policy_sha256": "8" * 64},
        {"privacy_audit": {**_sample_privacy_audit(), "allowed": False}},
        {"verifier_proof_sha256": "7" * 64},
        {"human_approval_digest": "6" * 64},
        {"human_approval_digest": None},
        {"trace_export": trace_b},
        {"tenant_id": "tenant-beta"},
        {"decision_id": "dec-002"},
        {"product": "forgeproof"},
    ]

    for override in mutations:
        mutated_kwargs = dict(base_kwargs)
        mutated_kwargs.update(override)
        mutated = build_decision_replay_bundle(**mutated_kwargs)
        assert mutated["replay_chain_sha256"] != base_digest

    # In-place tampering of an existing bundle must fail verification.
    tampered_link = copy.deepcopy(base_bundle)
    tampered_link["chain"]["policy_sha256"] = "f" * 64
    assert verify_decision_replay_bundle(tampered_link) is False

    tampered_privacy = copy.deepcopy(base_bundle)
    tampered_privacy["privacy_audit"]["allowed"] = False
    assert verify_decision_replay_bundle(tampered_privacy) is False

    tampered_honesty = copy.deepcopy(base_bundle)
    tampered_honesty["external_m5_acceptance"] = "established"
    assert verify_decision_replay_bundle(tampered_honesty) is False

    tampered_evidence = copy.deepcopy(base_bundle)
    tampered_evidence["evidence_class"] = "external_certified"
    assert verify_decision_replay_bundle(tampered_evidence) is False


@pytest.mark.parametrize(
    "field,bad_value",
    [
        ("source_span_sha256", "short"),
        ("source_span_sha256", "A" * 64),
        ("policy_sha256", "g" * 64),
        ("verifier_proof_sha256", "c" * 63),
        ("human_approval_digest", "not-a-digest"),
    ],
)
def test_invalid_digests_rejected_fail_closed(field: str, bad_value: str) -> None:
    _, trace_export = _sample_trace_export()
    kwargs = {
        "tenant_id": "tenant-alpha",
        "decision_id": "dec-001",
        "product": "vaultops",
        "source_span_sha256": DIGEST_SOURCE,
        "policy_sha256": DIGEST_POLICY,
        "privacy_audit": _sample_privacy_audit(),
        "verifier_proof_sha256": DIGEST_VERIFIER,
        "human_approval_digest": DIGEST_HUMAN,
        "trace_export": trace_export,
    }
    kwargs[field] = bad_value
    with pytest.raises(ValueError, match="64-hex"):
        build_decision_replay_bundle(**kwargs)


def test_negative_unauthorized_actions_and_secret_leakage_rejected() -> None:
    _, trace_export = _sample_trace_export()

    with pytest.raises(ValueError, match="unauthorized_actions"):
        build_decision_replay_bundle(
            tenant_id="tenant-alpha",
            decision_id="dec-001",
            product="vaultops",
            source_span_sha256=DIGEST_SOURCE,
            policy_sha256=DIGEST_POLICY,
            privacy_audit=_sample_privacy_audit(),
            verifier_proof_sha256=DIGEST_VERIFIER,
            human_approval_digest=None,
            trace_export=trace_export,
            unauthorized_actions=-1,
        )

    with pytest.raises(ValueError, match="unauthorized_actions"):
        build_decision_replay_bundle(
            tenant_id="tenant-alpha",
            decision_id="dec-001",
            product="vaultops",
            source_span_sha256=DIGEST_SOURCE,
            policy_sha256=DIGEST_POLICY,
            privacy_audit=_sample_privacy_audit(),
            verifier_proof_sha256=DIGEST_VERIFIER,
            human_approval_digest=None,
            trace_export=trace_export,
            unauthorized_actions=True,  # type: ignore[arg-type]
        )

    leaked_privacy_value = {
        "allowed": False,
        "notes": "leaked sk-proj-abcdefghijklmnop",
    }
    with pytest.raises(ValueError, match="privacy_audit"):
        build_decision_replay_bundle(
            tenant_id="tenant-alpha",
            decision_id="dec-001",
            product="vaultops",
            source_span_sha256=DIGEST_SOURCE,
            policy_sha256=DIGEST_POLICY,
            privacy_audit=leaked_privacy_value,
            verifier_proof_sha256=DIGEST_VERIFIER,
            human_approval_digest=None,
            trace_export=trace_export,
        )

    leaked_privacy_key = {
        "allowed": False,
        "raw_secret": "plaintext-credential",
    }
    with pytest.raises(ValueError, match="privacy_audit"):
        build_decision_replay_bundle(
            tenant_id="tenant-alpha",
            decision_id="dec-001",
            product="vaultops",
            source_span_sha256=DIGEST_SOURCE,
            policy_sha256=DIGEST_POLICY,
            privacy_audit=leaked_privacy_key,
            verifier_proof_sha256=DIGEST_VERIFIER,
            human_approval_digest=None,
            trace_export=trace_export,
        )
