# ADR-252: Enforce `ContextualPrivacyGuard` inside live Plane 1 runtime monitor and tool dispatch

- Status: Accepted
- Date: 2026-12-07

## Context

ADR-249 introduced `ContextualPrivacyGuard`, `audit_egress`, and `redact_payload`
in `packages/plane1_execution/privacy_guard.py` as a standalone deterministic
egress gate. However, the live Plane 1 observation and read-tool boundaries in
`packages/plane1_execution/runtime_monitor.py` and
`packages/plane1_execution/tool_dispatch.py` did not yet enforce privacy checks
on tool outputs before they enter model prompts or downstream runtime flows.
Without wiring the guard into the live monitor and tool dispatch layer, raw API
keys, bearer tokens, Social Security numbers, payment card PANs, or linked
quasi-identifiers returned by read tools could pass straight into hosted model
prompts.

## Decision

Wire `ContextualPrivacyGuard` directly into Plane 1 runtime monitoring and
read-tool dispatch while preserving 100% backwards compatibility with existing
callers:

1. In `packages/plane1_execution/runtime_monitor.py`:
   - Preserve `SUSPICIOUS` and `inspect_observation(text, classifier=None)`
     unchanged.
   - Add `inspect_tool_output_egress(payload, *, destination="hosted_model", policy=None, scope=None)`
     which deterministically serializes non-string payloads (`sort_keys=True`,
     compact JSON) and evaluates them with `ContextualPrivacyGuard(policy)`,
     returning `PrivacyAuditResult.to_dict()` (digest-only findings, zero raw
     secrets or PII).
   - Add `sanitize_observation_for_prompt(payload, *, destination="hosted_model", policy=None, scope=None)`
     which returns `{"allowed": bool, "redacted_text": str, "audit": dict}`.
     When content findings occur, it deterministically redacts matched spans via
     `redact_payload`; when the destination or scope itself is unauthorized, it
     fails closed by replacing the payload with a digest-tagged `[BLOCKED:...]`
     marker so raw content never crosses an unauthorized boundary.
2. In `packages/plane1_execution/tool_dispatch.py`:
   - Preserve `digest`, `simulate_refund`, and `dispatch_reads(calls)` when
     `privacy_policy is None` (returning the exact existing `{"result": ...}`
     shape and `{"error": "read_unavailable", "retryable": True}` on transient
     read failures).
   - Extend `dispatch_reads(calls, *, privacy_policy=None, destination="hosted_model", scope=None)`
     so that whenever `privacy_policy is not None`, every successful tool read
     result is audited and sanitized through `sanitize_observation_for_prompt`.
     Clean benign reads pass through unaltered (`{"result": raw_result}`).
     Blocked reads return
     `{"result": redacted_text, "privacy_redacted": True, "privacy_audit": audit}`
     with zero raw secret or PII leakage in either `result` or `privacy_audit`.

## Consequences

Plane 1 tool-read pipelines gain opt-in, policy-driven enforcement of contextual
privacy egress checks and deterministic prompt redaction without breaking any
existing caller of `runtime_monitor.py` or `tool_dispatch.py`. Unit tests verify
backwards compatibility, secret/PII/quasi-identifier redaction with zero raw
echo, unauthorized destination/scope fail-closed blocking, and clean benign
pass-through. This strengthens local Plane 1 runtime defense-in-depth without
claiming hosted-provider privacy guarantees, cryptographic DLP, or external
compliance certification.
