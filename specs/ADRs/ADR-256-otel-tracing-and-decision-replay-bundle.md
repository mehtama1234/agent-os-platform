# ADR-256: OpenTelemetry-Compatible Span Recorder and Cryptographic Executive Decision-Replay Aggregator

- Status: Accepted
- Date: 2026-12-07

## Context

Executive decision review across the four planes of Agent OS requires tracing
every execution step across Plane 1–4 with standard W3C TraceContext identifiers
and binding the resulting trace to the full five-link governance chain:
1. Source span digest (`source_span_sha256`),
2. Policy digest (`policy_sha256`),
3. Privacy egress audit (`privacy_audit` / `privacy_audit_sha256`),
4. Plane 2 verifier proof digest (`verifier_proof_sha256`), and
5. Optional human approval digest (`human_approval_digest`).

Without a zero-dependency span recorder and deterministic chain aggregator,
telemetry risks leaking raw credentials in span attributes, traces cannot be
cryptographically bound to verifier proofs, and local replay bundles risk being
misread as external M5 partner acceptance (violating ADR-238).

## Decision

1. Add a pure-stdlib, zero-dependency W3C TraceContext span recorder in
   `packages/core/otel_trace.py`:
   - `SpanRecord` validates lowercase 32-hex non-zero `trace_id`, lowercase
     16-hex non-zero `span_id`, optional 16-hex `parent_span_id`, `name`,
     `plane`, `start_ns`, `end_ns`, `duration_ms`, and sanitized `attributes`.
   - `AgentSpanRecorder(tenant_id, trace_id=None)` provides context-managed
     nested span recording (`start_span(name, plane, attributes)`), exports an
     OTLP/HTTP JSON compatible `export_otlp_json() -> dict`, and computes
     `summary_metrics() -> dict` (`total_duration_ms`, `span_count`,
     `kv_cache_hit_ratio`, `total_cost_usd`).
   - Secret-like attribute keys (`authorization`, `api_key`, `password`,
     `token`, `secret`, and compound/prefixed variants) and raw credential
     values are sanitized fail-closed to `[REDACTED_ATTR]` while preserving
     non-secret token-count metrics such as `prompt_tokens`.

2. Add the Plane 4 cryptographic executive decision-replay aggregator in
   `packages/plane4_surface/decision_replay.py`:
   - `build_decision_replay_bundle(...)` validates all lowercase 64-hex
     SHA-256 digests (`source_span_sha256`, `policy_sha256`,
     `verifier_proof_sha256`, and optional `human_approval_digest`), enforces
     integer `unauthorized_actions >= 0`, rejects raw secret or SSN leakage in
     `privacy_audit` and `trace_export` fail-closed, extracts and verifies a
     consistent W3C `trace_id` from `trace_export`, and computes a deterministic
     SHA-256 `replay_chain_sha256` binding all five chain links plus `trace_id`,
     `tenant_id`, `decision_id`, and `product`.
   - `verify_decision_replay_bundle(bundle)` independently recomputes the
     canonical privacy digest and `replay_chain_sha256` to detect tampering on
     any link, trace, or honesty label.
   - Every bundle unconditionally pins ADR-238 honesty boundaries:
     - `"evidence_class": "repository_local_only"`
     - `"external_m5_acceptance": "not_established"`

## Non-Goals and Scope Boundaries

- These modules establish **repository-local tracing and replay integrity only**
  (`evidence_class = "repository_local_only"`).
- They do **NOT** claim external OTLP collector delivery, hosted qualification,
  external compliance certification, or external M5 partner acceptance
  (`external_m5_acceptance = "not_established"`).

## Consequences

Plane 1–4 callers gain zero-dependency, W3C TraceContext / OTLP-JSON compatible
span recording with fail-closed secret redaction and a tamper-evident executive
decision-replay bundle. Unit tests in `tests/unit/test_decision_replay_otel.py`
verify W3C trace/span structure, OTLP JSON export, secret-attribute redaction,
summary metrics, five-link + `trace_id` tamper detection, invalid digest and
raw-secret rejection, and ADR-238 honesty pins.
