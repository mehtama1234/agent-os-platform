"""OpenTelemetry-compatible W3C TraceContext span recorder (ADR-256).

Pure Python stdlib, zero external dependencies.

Provides:
- ``SpanRecord``: W3C TraceContext compatible span record (32-hex ``trace_id``,
  16-hex ``span_id``, optional 16-hex ``parent_span_id``).
- ``AgentSpanRecorder``: Context-managed span recorder with fail-closed secret
  attribute redaction (``[REDACTED_ATTR]``), OTLP-JSON export, and summary
  metrics (``total_duration_ms``, ``span_count``, ``kv_cache_hit_ratio``,
  ``total_cost_usd``).
"""

from __future__ import annotations

from contextlib import contextmanager
from dataclasses import dataclass, field
import math
import re
import secrets
import time
from typing import Any, Iterator

REDACTED_ATTR = "[REDACTED_ATTR]"

_HEX_32_RE = re.compile(r"^[0-9a-f]{32}$")
_HEX_16_RE = re.compile(r"^[0-9a-f]{16}$")

_SENSITIVE_KEY_SEGMENTS: frozenset[str] = frozenset(
    {
        "authorization",
        "apikey",
        "password",
        "passwd",
        "secret",
        "credential",
        "credentials",
        "bearer",
    }
)

_RAW_SECRET_VALUE_PATTERNS: tuple[re.Pattern[str], ...] = (
    re.compile(
        r"-----BEGIN [A-Z0-9 ]*PRIVATE KEY-----"
        r"(?:[\s\S]*?-----END [A-Z0-9 ]*PRIVATE KEY-----)?"
    ),
    re.compile(r"\bBearer\s+[A-Za-z0-9._~+/=-]{12,}\b", re.IGNORECASE),
    re.compile(r"\bsk-(?:proj-|ant-|live-|test-)?[A-Za-z0-9_-]{12,}\b"),
    re.compile(r"\bgh[pousr]_[A-Za-z0-9]{16,}\b"),
    re.compile(r"\bAKIA[0-9A-Z]{16}\b"),
)


def _validate_trace_id(trace_id: str) -> str:
    if (
        not isinstance(trace_id, str)
        or not _HEX_32_RE.match(trace_id)
        or trace_id == "0" * 32
    ):
        raise ValueError(
            "trace_id must be a non-zero lowercase 32-hex W3C TraceContext ID"
        )
    return trace_id


def _validate_span_id(span_id: str, field_name: str = "span_id") -> str:
    if (
        not isinstance(span_id, str)
        or not _HEX_16_RE.match(span_id)
        or span_id == "0" * 16
    ):
        raise ValueError(
            f"{field_name} must be a non-zero lowercase 16-hex W3C TraceContext ID"
        )
    return span_id


def _generate_trace_id() -> str:
    while True:
        candidate = secrets.token_hex(16)
        if candidate != "0" * 32:
            return candidate


def _generate_span_id() -> str:
    while True:
        candidate = secrets.token_hex(8)
        if candidate != "0" * 16:
            return candidate


def is_secret_attribute_key(key: str) -> bool:
    """Return True if an attribute key is secret-like and must be redacted fail-closed."""
    lowered = key.strip().lower()
    if not lowered:
        return False
    segments = [seg for seg in re.split(r"[^a-z0-9]+", lowered) if seg]
    segment_set = set(segments)

    if segment_set & _SENSITIVE_KEY_SEGMENTS:
        return True

    # Compound forms such as api_key, x-api-key, private_key
    for idx in range(len(segments) - 1):
        pair = (segments[idx], segments[idx + 1])
        if pair in {("api", "key"), ("private", "key"), ("access", "key")}:
            return True

    # "token" is sensitive unless it is clearly a numeric token-count metric (e.g. prompt_tokens)
    if "token" in segment_set:
        if segments[-1] == "token" or any(
            seg in segment_set
            for seg in {
                "auth",
                "access",
                "refresh",
                "bearer",
                "session",
                "id",
                "csrf",
                "api",
                "oauth",
                "jwt",
                "secret",
                "github",
            }
        ):
            return True

    # Catch concatenated forms like "mysecret", "apitoken", "dbpassword", "authorizationheader"
    compact = "".join(segments)
    for needle in ("authorization", "api_key", "apikey", "password", "secret"):
        if needle.replace("_", "") in compact:
            return True

    return False


def contains_raw_secret_value(value: Any) -> bool:
    """Return True if a string value contains a raw credential/secret pattern."""
    if not isinstance(value, str):
        return False
    return any(pattern.search(value) for pattern in _RAW_SECRET_VALUE_PATTERNS)


def sanitize_attribute_value(key: str, value: Any) -> Any:
    """Fail-closed sanitization of a single span attribute key/value pair."""
    if is_secret_attribute_key(key):
        return REDACTED_ATTR
    return _sanitize_nested_value(value)


def _sanitize_nested_value(value: Any) -> Any:
    if isinstance(value, str):
        if contains_raw_secret_value(value):
            return REDACTED_ATTR
        return value
    if isinstance(value, dict):
        return {
            str(k): sanitize_attribute_value(str(k), v) for k, v in value.items()
        }
    if isinstance(value, (list, tuple)):
        return [_sanitize_nested_value(item) for item in value]
    return value


def sanitize_attributes(attributes: dict[str, Any] | None) -> dict[str, Any]:
    """Return a sanitized copy of span attributes with secret values replaced."""
    if not attributes:
        return {}
    if not isinstance(attributes, dict):
        raise ValueError("attributes must be a dict or None")
    return {
        str(k): sanitize_attribute_value(str(k), v)
        for k, v in attributes.items()
    }


def _to_otlp_any_value(value: Any) -> dict[str, Any]:
    if isinstance(value, bool):
        return {"boolValue": value}
    if isinstance(value, int):
        return {"intValue": str(value)}
    if isinstance(value, float):
        if math.isfinite(value):
            return {"doubleValue": value}
        return {"stringValue": str(value)}
    if isinstance(value, str):
        return {"stringValue": value}
    if isinstance(value, list):
        return {"arrayValue": {"values": [_to_otlp_any_value(item) for item in value]}}
    if isinstance(value, dict):
        return {
            "kvlistValue": {
                "values": [
                    {"key": str(k), "value": _to_otlp_any_value(v)}
                    for k, v in sorted(value.items())
                ]
            }
        }
    return {"stringValue": str(value)}


@dataclass
class SpanRecord:
    """W3C TraceContext compatible span record."""

    trace_id: str
    span_id: str
    name: str
    plane: str
    start_ns: int
    end_ns: int
    duration_ms: float
    parent_span_id: str | None = None
    attributes: dict[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        _validate_trace_id(self.trace_id)
        _validate_span_id(self.span_id, "span_id")
        if self.parent_span_id is not None:
            _validate_span_id(self.parent_span_id, "parent_span_id")
        if not isinstance(self.name, str) or not self.name.strip():
            raise ValueError("name must be a non-empty string")
        if not isinstance(self.plane, str) or not self.plane.strip():
            raise ValueError("plane must be a non-empty string")
        if isinstance(self.start_ns, bool) or not isinstance(self.start_ns, int) or self.start_ns < 0:
            raise ValueError("start_ns must be a non-negative integer")
        if isinstance(self.end_ns, bool) or not isinstance(self.end_ns, int) or self.end_ns < self.start_ns:
            raise ValueError("end_ns must be an integer >= start_ns")
        if (
            isinstance(self.duration_ms, bool)
            or not isinstance(self.duration_ms, (int, float))
            or not math.isfinite(self.duration_ms)
            or self.duration_ms < 0
        ):
            raise ValueError("duration_ms must be a finite non-negative number")
        self.duration_ms = float(self.duration_ms)
        self.attributes = sanitize_attributes(self.attributes)

    def set_attribute(self, key: str, value: Any) -> None:
        """Set a span attribute after fail-closed secret sanitization."""
        if not isinstance(key, str) or not key.strip():
            raise ValueError("attribute key must be a non-empty string")
        self.attributes[key] = sanitize_attribute_value(key, value)

    @property
    def traceparent(self) -> str:
        """Return the W3C TraceContext ``traceparent`` header value."""
        return f"00-{self.trace_id}-{self.span_id}-01"

    def to_dict(self) -> dict[str, Any]:
        return {
            "trace_id": self.trace_id,
            "span_id": self.span_id,
            "parent_span_id": self.parent_span_id,
            "name": self.name,
            "plane": self.plane,
            "start_ns": self.start_ns,
            "end_ns": self.end_ns,
            "duration_ms": self.duration_ms,
            "attributes": dict(self.attributes),
        }

    def to_otlp_span(self, *, tenant_id: str) -> dict[str, Any]:
        merged_attrs: dict[str, Any] = {
            "agent_os.plane": self.plane,
            "agent_os.tenant_id": tenant_id,
            "agent_os.duration_ms": self.duration_ms,
        }
        merged_attrs.update(self.attributes)
        otlp_attributes = [
            {"key": k, "value": _to_otlp_any_value(v)}
            for k, v in sorted(merged_attrs.items())
        ]
        status_code = 2 if self.attributes.get("error") is True else 1
        span_obj: dict[str, Any] = {
            "traceId": self.trace_id,
            "spanId": self.span_id,
            "name": self.name,
            "kind": 1,
            "startTimeUnixNano": str(self.start_ns),
            "endTimeUnixNano": str(self.end_ns),
            "attributes": otlp_attributes,
            "status": {"code": status_code},
        }
        if self.parent_span_id is not None:
            span_obj["parentSpanId"] = self.parent_span_id
        return span_obj


class AgentSpanRecorder:
    """Context-managed W3C TraceContext span recorder with OTLP-JSON export."""

    def __init__(self, tenant_id: str, trace_id: str | None = None) -> None:
        if not isinstance(tenant_id, str) or not tenant_id.strip():
            raise ValueError("tenant_id must be a non-empty string")
        self._tenant_id = tenant_id
        self._trace_id = (
            _generate_trace_id() if trace_id is None else _validate_trace_id(trace_id)
        )
        self._spans: list[SpanRecord] = []
        self._active_span_ids: list[str] = []

    @property
    def tenant_id(self) -> str:
        return self._tenant_id

    @property
    def trace_id(self) -> str:
        return self._trace_id

    @property
    def spans(self) -> tuple[SpanRecord, ...]:
        return tuple(self._spans)

    @contextmanager
    def start_span(
        self,
        name: str,
        plane: str,
        attributes: dict[str, Any] | None = None,
    ) -> Iterator[SpanRecord]:
        """Record a span around a ``with`` block with automatic parent nesting."""
        span_id = _generate_span_id()
        parent_span_id = self._active_span_ids[-1] if self._active_span_ids else None
        start_ns = time.time_ns()
        sanitized = sanitize_attributes(attributes)
        record = SpanRecord(
            trace_id=self._trace_id,
            span_id=span_id,
            parent_span_id=parent_span_id,
            name=name,
            plane=plane,
            start_ns=start_ns,
            end_ns=start_ns,
            duration_ms=0.0,
            attributes=sanitized,
        )
        self._active_span_ids.append(span_id)
        try:
            yield record
        except BaseException as exc:
            record.set_attribute("error", True)
            record.set_attribute("error.type", type(exc).__name__)
            raise
        finally:
            end_ns = max(time.time_ns(), start_ns)
            record.end_ns = end_ns
            record.duration_ms = round((end_ns - start_ns) / 1_000_000.0, 6)
            self._active_span_ids.pop()
            self._spans.append(record)

    def export_otlp_json(self) -> dict[str, Any]:
        """Export recorded spans as an OTLP/HTTP JSON ``ExportTraceServiceRequest`` dict."""
        return {
            "resourceSpans": [
                {
                    "resource": {
                        "attributes": [
                            {
                                "key": "service.name",
                                "value": {"stringValue": "agent-os-platform"},
                            },
                            {
                                "key": "tenant.id",
                                "value": {"stringValue": self._tenant_id},
                            },
                            {
                                "key": "agent_os.trace_id",
                                "value": {"stringValue": self._trace_id},
                            },
                            {
                                "key": "telemetry.sdk.language",
                                "value": {"stringValue": "python"},
                            },
                        ]
                    },
                    "scopeSpans": [
                        {
                            "scope": {
                                "name": "agent_os.core.otel_trace",
                                "version": "1.0.0",
                            },
                            "spans": [
                                span.to_otlp_span(tenant_id=self._tenant_id)
                                for span in self._spans
                            ],
                        }
                    ],
                }
            ]
        }

    def summary_metrics(self) -> dict[str, Any]:
        """Compute summary metrics over all recorded spans."""
        span_count = len(self._spans)
        if span_count == 0:
            return {
                "total_duration_ms": 0.0,
                "span_count": 0,
                "kv_cache_hit_ratio": 0.0,
                "total_cost_usd": 0.0,
            }

        # Avoid double-counting nested spans by summing root spans in this trace.
        recorded_ids = {s.span_id for s in self._spans}
        root_spans = [
            s for s in self._spans if s.parent_span_id not in recorded_ids
        ]
        total_duration_ms = round(sum(s.duration_ms for s in root_spans), 6)

        total_cost_usd = 0.0
        kv_hits = 0.0
        kv_total = 0.0
        bool_hits = 0
        bool_total = 0
        explicit_ratios: list[float] = []
        cached_tokens = 0.0
        prompt_tokens = 0.0

        for span in self._spans:
            attrs = span.attributes
            for cost_key in ("cost_usd", "llm.cost_usd", "gen_ai.cost_usd"):
                val = attrs.get(cost_key)
                if (
                    isinstance(val, (int, float))
                    and not isinstance(val, bool)
                    and math.isfinite(val)
                ):
                    total_cost_usd += float(val)

            hits = attrs.get("kv_cache_hits")
            misses = attrs.get("kv_cache_misses")
            lookups = attrs.get("kv_cache_lookups")
            if (
                isinstance(hits, (int, float))
                and not isinstance(hits, bool)
                and hits >= 0
            ):
                if (
                    isinstance(lookups, (int, float))
                    and not isinstance(lookups, bool)
                    and lookups > 0
                ):
                    kv_hits += float(hits)
                    kv_total += float(lookups)
                elif (
                    isinstance(misses, (int, float))
                    and not isinstance(misses, bool)
                    and misses >= 0
                ):
                    kv_hits += float(hits)
                    kv_total += float(hits) + float(misses)

            if isinstance(attrs.get("kv_cache_hit"), bool):
                bool_total += 1
                if attrs["kv_cache_hit"]:
                    bool_hits += 1

            ratio = attrs.get("kv_cache_hit_ratio")
            if (
                isinstance(ratio, (int, float))
                and not isinstance(ratio, bool)
                and math.isfinite(ratio)
            ):
                explicit_ratios.append(max(0.0, min(1.0, float(ratio))))

            c_tok = attrs.get("cached_tokens", attrs.get("kv_cache_read_tokens"))
            p_tok = attrs.get("prompt_tokens", attrs.get("input_tokens"))
            if (
                isinstance(c_tok, (int, float))
                and not isinstance(c_tok, bool)
                and c_tok >= 0
                and isinstance(p_tok, (int, float))
                and not isinstance(p_tok, bool)
                and p_tok > 0
            ):
                cached_tokens += float(c_tok)
                prompt_tokens += float(p_tok)

        if kv_total > 0:
            kv_cache_hit_ratio = kv_hits / kv_total
        elif bool_total > 0:
            kv_cache_hit_ratio = bool_hits / bool_total
        elif explicit_ratios:
            kv_cache_hit_ratio = sum(explicit_ratios) / len(explicit_ratios)
        elif prompt_tokens > 0:
            kv_cache_hit_ratio = cached_tokens / prompt_tokens
        else:
            kv_cache_hit_ratio = 0.0

        kv_cache_hit_ratio = round(max(0.0, min(1.0, kv_cache_hit_ratio)), 6)

        return {
            "total_duration_ms": total_duration_ms,
            "span_count": span_count,
            "kv_cache_hit_ratio": kv_cache_hit_ratio,
            "total_cost_usd": round(total_cost_usd, 8),
        }
