# ADR-249: Runtime contextual privacy and data-flow egress guard

- Status: Accepted
- Date: 2026-12-07

## Context

Plane 1 execution flows send prompts, tool outputs, and audit records toward
hosted models, memory banks, audit logs, and external tools. Without a
deterministic egress check, raw credentials, payment card numbers, Social
Security numbers, or co-occurring quasi-identifiers can leave the runtime
boundary, and diagnostic logs can accidentally echo the sensitive tokens they
were meant to block.

## Decision

Add a pure-stdlib, deterministic contextual privacy guard in
`packages/plane1_execution/privacy_guard.py` modeled around explicit egress
destinations (`hosted_model`, `memory_bank`, `audit_log`, `external_tool`) and
destination-scoped authorization policies (`PrivacyPolicy`, `PrivacyFinding`,
`PrivacyAuditResult`, `ContextualPrivacyGuard`, `audit_egress`, and
`redact_payload`).

By default, the guard detects and blocks:
- Raw credentials and secrets (`sk-...`, `Bearer ...`, `ghp_...`, PEM
  `-----BEGIN ... PRIVATE KEY-----` blocks, and AWS `AKIA...` access keys).
- Sensitive PII: Social Security numbers (`###-##-####`), Luhn-valid payment
  card PANs (13–19 digits), and quasi-identifier linkage when 3 or more
  distinct quasi-identifier families (email, phone, date of birth, ZIP code)
  co-occur in the same payload.
- Unauthorized destination or scope flows (failing closed when a destination is
  not permitted or lacks a matching allowed scope).

Every `PrivacyFinding` emits only `category`, `destination`, `match_sha256`,
and a generic `redaction_hint`. Raw matched secrets, raw PII tokens, and raw
payload text are never echoed in `PrivacyFinding`, `PrivacyAuditResult`, or
`to_dict()`. `redact_payload` deterministically replaces matched spans with
`[REDACTED:<category>:<sha256[:8]>]`.

## Consequences

Plane 1 callers gain a zero-dependency egress gate and deterministic redactor
that can be audited without leaking secrets into logs or telemetry. Unit tests
verify credential, PAN, SSN, quasi-identifier linkage, destination-scope
blocking, clean benign pass-through, and zero raw token echo. This establishes
a local runtime privacy defense without claiming hosted qualification, provider
deletion guarantees, or external compliance certification.
