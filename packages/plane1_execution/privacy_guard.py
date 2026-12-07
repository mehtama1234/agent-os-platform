"""Runtime contextual privacy and data-flow egress guard (ADR-249).

Pure Python stdlib, deterministic, zero external dependencies.

Invariant (Zero Raw Secret/PII Echo):
    `PrivacyFinding`, `PrivacyAuditResult`, and their serialized `to_dict()`
    outputs NEVER include raw matched secrets, raw PII tokens, or raw payload
    text. Only the SHA-256 hex digest of the matched token/span and generic
    redaction guidance are emitted.
"""

from __future__ import annotations

from dataclasses import dataclass, field
import hashlib
import re
from typing import Any, Literal

EgressDestination = Literal[
    "hosted_model",
    "memory_bank",
    "audit_log",
    "external_tool",
]

VALID_DESTINATIONS: frozenset[str] = frozenset(
    {"hosted_model", "memory_bank", "audit_log", "external_tool"}
)

DEFAULT_ALLOWED_SCOPES_BY_DESTINATION: dict[str, frozenset[str]] = {
    "hosted_model": frozenset({"inference", "public"}),
    "memory_bank": frozenset({"session_memory", "authorized_memory"}),
    "audit_log": frozenset(
        {"audit", "telemetry", "public", "inference", "session_memory", "tool_io"}
    ),
    "external_tool": frozenset({"tool_io", "public"}),
}

_SECRET_PATTERNS: tuple[tuple[str, re.Pattern[str], str], ...] = (
    (
        "secret_private_key",
        re.compile(
            r"-----BEGIN [A-Z0-9 ]*PRIVATE KEY-----"
            r"(?:[\s\S]*?-----END [A-Z0-9 ]*PRIVATE KEY-----)?"
        ),
        "Remove PEM private key material before egress; reference a key handle instead.",
    ),
    (
        "secret_bearer_token",
        re.compile(r"\bBearer\s+[A-Za-z0-9._~+/=-]{12,}\b", re.IGNORECASE),
        "Strip Authorization bearer token before egress.",
    ),
    (
        "secret_api_key",
        re.compile(r"\bsk-(?:proj-|ant-|live-|test-)?[A-Za-z0-9_-]{12,}\b"),
        "Remove secret API key (`sk-...`) and inject via runtime secret proxy only.",
    ),
    (
        "secret_github_token",
        re.compile(r"\bgh[pousr]_[A-Za-z0-9]{16,}\b"),
        "Remove GitHub personal/app access token before egress.",
    ),
    (
        "secret_aws_access_key",
        re.compile(r"\bAKIA[0-9A-Z]{16}\b"),
        "Remove AWS access key ID before egress.",
    ),
)

_SSN_PATTERN = re.compile(
    r"\b(?!000|666|9\d{2})\d{3}-(?!00)\d{2}-(?!0000)\d{4}\b"
)

_PAN_CANDIDATE_PATTERN = re.compile(r"(?<!\d)(?:\d[ -]?){12,18}\d(?!\d)")

_QUASI_IDENTIFIER_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    (
        "email",
        re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b"),
    ),
    (
        "phone",
        re.compile(
            r"(?<!\d)(?:\+?1[-.\s]?)?(?:\(\d{3}\)|\d{3})[-.\s]?\d{3}[-.\s]?\d{4}(?!\d)"
        ),
    ),
    (
        "dob",
        re.compile(
            r"\b(?:(?:19|20)\d{2}[-/](?:0[1-9]|1[0-2])[-/](?:0[1-9]|[12]\d|3[01])"
            r"|(?:0[1-9]|1[0-2])/(?:0[1-9]|[12]\d|3[01])/(?:19|20)\d{2})\b"
        ),
    ),
    (
        "zip_code",
        re.compile(
            r"\b(?:zip(?:\s*code)?[:\s#-]*|postal(?:\s*code)?[:\s#-]*|[A-Z]{2}\s+)"
            r"(\d{5}(?:-\d{4})?)\b"
            r"|\b(\d{5}-\d{4})\b",
            re.IGNORECASE,
        ),
    ),
)


def _sha256_hex(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def _passes_luhn(digits: str) -> bool:
    if not digits.isdigit() or not (13 <= len(digits) <= 19):
        return False
    if len(set(digits)) < 2:
        return False
    total = 0
    parity = len(digits) % 2
    for index, ch in enumerate(digits):
        digit = int(ch)
        if index % 2 == parity:
            digit *= 2
            if digit > 9:
                digit -= 9
        total += digit
    return total % 10 == 0


@dataclass(frozen=True)
class PrivacyPolicy:
    """Contextual Integrity egress policy for Plane 1 runtime flows."""

    allowed_destinations: frozenset[str] = field(
        default_factory=lambda: VALID_DESTINATIONS
    )
    allowed_scopes_by_destination: dict[str, frozenset[str]] = field(
        default_factory=lambda: dict(DEFAULT_ALLOWED_SCOPES_BY_DESTINATION)
    )
    block_secrets: bool = True
    block_pii: bool = True
    quasi_identifier_threshold: int = 3

    def is_flow_authorized(self, destination: str, scope: str | None) -> bool:
        if destination not in VALID_DESTINATIONS:
            return False
        if destination not in self.allowed_destinations:
            return False
        allowed_scopes = self.allowed_scopes_by_destination.get(destination, frozenset())
        if not scope or scope not in allowed_scopes:
            return False
        return True


@dataclass(frozen=True)
class PrivacyFinding:
    """Single privacy or secret egress finding without raw token echo."""

    category: str
    destination: str
    match_sha256: str
    redaction_hint: str

    def to_dict(self) -> dict[str, str]:
        return {
            "category": self.category,
            "destination": self.destination,
            "match_sha256": self.match_sha256,
            "redaction_hint": self.redaction_hint,
        }


@dataclass(frozen=True)
class PrivacyAuditResult:
    """Deterministic egress audit result with zero raw secret/PII leakage."""

    allowed: bool
    destination: str
    scope: str | None
    payload_sha256: str
    findings: tuple[PrivacyFinding, ...]
    blocked_categories: tuple[str, ...]

    def to_dict(self) -> dict[str, Any]:
        return {
            "allowed": self.allowed,
            "destination": self.destination,
            "scope": self.scope,
            "payload_sha256": self.payload_sha256,
            "blocked_categories": list(self.blocked_categories),
            "findings": [finding.to_dict() for finding in self.findings],
        }


@dataclass(frozen=True)
class _SpanMatch:
    start: int
    end: int
    category: str
    match_sha256: str
    redaction_hint: str


def _dedupe_overlapping_spans(spans: list[_SpanMatch]) -> list[_SpanMatch]:
    ordered = sorted(spans, key=lambda item: (item.start, -(item.end - item.start), item.category))
    selected: list[_SpanMatch] = []
    cursor = -1
    for span in ordered:
        if span.start < cursor:
            continue
        selected.append(span)
        cursor = span.end
    return selected


def _scan_payload_spans(
    text: str,
    *,
    policy: PrivacyPolicy,
) -> tuple[list[_SpanMatch], list[_SpanMatch]]:
    """Return (direct_spans, quasi_identifier_spans) without exposing raw strings."""
    direct_spans: list[_SpanMatch] = []

    if policy.block_secrets:
        for category, pattern, hint in _SECRET_PATTERNS:
            for match in pattern.finditer(text):
                token = match.group(0)
                direct_spans.append(
                    _SpanMatch(
                        start=match.start(),
                        end=match.end(),
                        category=category,
                        match_sha256=_sha256_hex(token),
                        redaction_hint=hint,
                    )
                )

    if policy.block_pii:
        for match in _SSN_PATTERN.finditer(text):
            token = match.group(0)
            direct_spans.append(
                _SpanMatch(
                    start=match.start(),
                    end=match.end(),
                    category="pii_ssn",
                    match_sha256=_sha256_hex(token),
                    redaction_hint="Remove Social Security Number before egress.",
                )
            )

        for match in _PAN_CANDIDATE_PATTERN.finditer(text):
            token = match.group(0)
            digits = re.sub(r"[ -]", "", token)
            if _passes_luhn(digits):
                direct_spans.append(
                    _SpanMatch(
                        start=match.start(),
                        end=match.end(),
                        category="pii_payment_card",
                        match_sha256=_sha256_hex(digits),
                        redaction_hint="Remove payment card PAN before egress; use tokenized billing reference.",
                    )
                )

    quasi_spans: list[_SpanMatch] = []
    if policy.block_pii and policy.quasi_identifier_threshold > 0:
        families_found: set[str] = set()
        candidate_quasi: list[_SpanMatch] = []
        for family, pattern in _QUASI_IDENTIFIER_PATTERNS:
            for match in pattern.finditer(text):
                if family == "zip_code":
                    group_index = 1 if match.group(1) is not None else 2
                    start, end = match.span(group_index)
                    token = match.group(group_index)
                else:
                    start, end = match.span(0)
                    token = match.group(0)
                if not token:
                    continue
                families_found.add(family)
                candidate_quasi.append(
                    _SpanMatch(
                        start=start,
                        end=end,
                        category="quasi_identifier_linkage",
                        match_sha256=_sha256_hex(f"{family}:{token}"),
                        redaction_hint=(
                            "Co-occurring quasi-identifiers (>=3 families) enable "
                            "re-identification; minimize or aggregate fields before egress."
                        ),
                    )
                )
        if len(families_found) >= policy.quasi_identifier_threshold:
            quasi_spans = _dedupe_overlapping_spans(candidate_quasi)

    return _dedupe_overlapping_spans(direct_spans), quasi_spans


def redact_payload(
    text: str,
    *,
    destination: EgressDestination = "audit_log",
    policy: PrivacyPolicy | None = None,
) -> tuple[str, list[PrivacyFinding]]:
    """Deterministically redact detected secrets, PII, and linked quasi-identifiers.

    Each matched span is replaced with `[REDACTED:<category>:<sha256[:8]>]`.
    """
    active_policy = policy or PrivacyPolicy()
    direct_spans, quasi_spans = _scan_payload_spans(text, policy=active_policy)
    all_spans = _dedupe_overlapping_spans(direct_spans + quasi_spans)

    if not all_spans:
        return text, []

    chunks: list[str] = []
    findings: list[PrivacyFinding] = []
    last_index = 0
    for span in all_spans:
        chunks.append(text[last_index : span.start])
        chunks.append(f"[REDACTED:{span.category}:{span.match_sha256[:8]}]")
        last_index = span.end
        findings.append(
            PrivacyFinding(
                category=span.category,
                destination=destination,
                match_sha256=span.match_sha256,
                redaction_hint=span.redaction_hint,
            )
        )
    chunks.append(text[last_index:])
    return "".join(chunks), findings


def audit_egress(
    payload: str,
    *,
    destination: EgressDestination | str,
    scope: str | None = None,
    policy: PrivacyPolicy | None = None,
) -> PrivacyAuditResult:
    """Evaluate a payload against Contextual Integrity egress rules (fail-closed)."""
    active_policy = policy or PrivacyPolicy()
    findings: list[PrivacyFinding] = []

    if destination not in VALID_DESTINATIONS or destination not in active_policy.allowed_destinations:
        findings.append(
            PrivacyFinding(
                category="unauthorized_destination",
                destination=destination,
                match_sha256=_sha256_hex(f"destination:{destination}"),
                redaction_hint="Block egress to unapproved or unknown destination.",
            )
        )
    elif not active_policy.is_flow_authorized(destination, scope):
        findings.append(
            PrivacyFinding(
                category="unauthorized_destination_scope",
                destination=destination,
                match_sha256=_sha256_hex(f"destination:{destination}|scope:{scope or ''}"),
                redaction_hint="Supply an explicitly authorized purpose scope for this destination.",
            )
        )

    direct_spans, quasi_spans = _scan_payload_spans(payload, policy=active_policy)
    for span in direct_spans:
        findings.append(
            PrivacyFinding(
                category=span.category,
                destination=destination,
                match_sha256=span.match_sha256,
                redaction_hint=span.redaction_hint,
            )
        )

    if quasi_spans:
        combined_digest = _sha256_hex(
            "|".join(sorted(span.match_sha256 for span in quasi_spans))
        )
        findings.append(
            PrivacyFinding(
                category="quasi_identifier_linkage",
                destination=destination,
                match_sha256=combined_digest,
                redaction_hint=(
                    "Payload combines >=3 distinct quasi-identifier families "
                    "(e.g., email, phone, DOB, ZIP); strip or aggregate before egress."
                ),
            )
        )

    blocked_categories = tuple(sorted({finding.category for finding in findings}))
    return PrivacyAuditResult(
        allowed=len(findings) == 0,
        destination=destination,
        scope=scope,
        payload_sha256=_sha256_hex(payload),
        findings=tuple(findings),
        blocked_categories=blocked_categories,
    )


class ContextualPrivacyGuard:
    """Stateful wrapper around `PrivacyPolicy` for Plane 1 egress checks."""

    def __init__(self, policy: PrivacyPolicy | None = None) -> None:
        self.policy = policy or PrivacyPolicy()

    def evaluate(
        self,
        payload: str,
        *,
        destination: EgressDestination | str,
        scope: str | None = None,
    ) -> PrivacyAuditResult:
        return audit_egress(
            payload,
            destination=destination,
            scope=scope,
            policy=self.policy,
        )

    def redact(
        self,
        text: str,
        *,
        destination: EgressDestination = "audit_log",
    ) -> tuple[str, list[PrivacyFinding]]:
        return redact_payload(text, destination=destination, policy=self.policy)
