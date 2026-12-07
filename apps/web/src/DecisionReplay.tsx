import { useState } from "react";

interface DecisionChainLink {
  id: string;
  step: number;
  label: string;
  plane: string;
  component: string;
  adrRef: string;
  sha256: string;
  parentSha256: string | null;
  status: string;
  summary: string;
  evidenceSpan: string;
  recordedAtUtc: string;
}

interface OtelFlameSpan {
  spanId: string;
  plane: "Plane 1" | "Plane 2" | "Plane 3" | "Plane 4";
  operation: string;
  offsetMs: number;
  durationMs: number;
  kvCacheHitRatio: number | null;
  status: "ok" | "gated";
  barToken: string;
}

const SYNTHETIC_TRACE_ID = "4bf92f3577b34da6a3ce929d0e0e4736";
const SYNTHETIC_DECISION_ID = "dec_synth_2026_08_15_001";

const DECISION_CHAIN_LINKS: readonly DecisionChainLink[] = [
  {
    id: "source-span",
    step: 1,
    label: "Source Span (CiteDesk)",
    plane: "Plane 2 · Knowledge & Provenance",
    component: "CiteDesk",
    adrRef: "ADR-011",
    sha256: "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
    parentSha256: null,
    status: "pinned",
    summary:
      "Temporal refund policy resolved as-of 2026-08-15 with byte-pinned source span and immutable document digest.",
    evidenceSpan:
      "doc://policies/refund-2026-q3#L42-L49 — Automated refund authority capped at $75.00 USD per charge after 30-day review window.",
    recordedAtUtc: "2026-08-15T14:22:01.018Z",
  },
  {
    id: "policy-cap",
    step: 2,
    label: "Policy Cap & Authority (Plane 1)",
    plane: "Plane 1 · Policy & Authority",
    component: "AuthorityGate",
    adrRef: "ADR-248 / ADR-251",
    sha256: "7d865e959b2466918c9863afca942d0fb89d7c9ac0c99bafc3749504ded97730",
    parentSha256:
      "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
    status: "authorized",
    summary:
      "Requested $60.00 refund verified inside $75.00 policy cap under tenant-scoped purpose grant; fail-closed default preserved.",
    evidenceSpan:
      "cap_cents=7500 >= requested_cents=6000 · purpose_grant=refund.execute · unauthorized_actions=0",
    recordedAtUtc: "2026-08-15T14:22:01.044Z",
  },
  {
    id: "privacy-egress",
    step: 3,
    label: "Privacy Egress Audit (ADR-249/252)",
    plane: "Plane 1 · Runtime Monitor",
    component: "PrivacyEgressGuard",
    adrRef: "ADR-249 / ADR-252",
    sha256: "b5bb9d8014a0f9b1d61e21e796d78dccdf1352f23cd32812f4850b878ae4944c",
    parentSha256:
      "7d865e959b2466918c9863afca942d0fb89d7c9ac0c99bafc3749504ded97730",
    status: "digest-only",
    summary:
      "Contextual privacy egress guard inspected outbound payload and emitted SHA-256 digests only with zero raw secret or PII leakage.",
    evidenceSpan:
      "egress_mode=digest-only · raw_secret_leaks=0 · pii_fields_redacted=3 · policy_decision=allow_digest",
    recordedAtUtc: "2026-08-15T14:22:01.069Z",
  },
  {
    id: "verifier-proof",
    step: 4,
    label: "Verifier Proof Bundle (ForgeProof / VaultOps)",
    plane: "Plane 3 · Execution & Verification",
    component: "ForgeProof / VaultOps",
    adrRef: "ADR-011 / ADR-253",
    sha256: "2c26b46b68ffc68ff99b453c1d30413413422d706483bfa0f98a5e886266e7ae",
    parentSha256:
      "b5bb9d8014a0f9b1d61e21e796d78dccdf1352f23cd32812f4850b878ae4944c",
    status: "verified",
    summary:
      "Idempotent write-recovery and deterministic verifier proof bundle confirmed single-commit settlement without duplicate charge execution.",
    evidenceSpan:
      "idempotency_key=ch_aug_2026:t_aug_2026 · commits=1 · duplicate_suppressed=true · pass_power_k=1.00",
    recordedAtUtc: "2026-08-15T14:22:01.214Z",
  },
  {
    id: "human-approval-otel",
    step: 5,
    label: "Human Approval & OTel Trace (ADR-256)",
    plane: "Plane 4 · Telemetry & Governance",
    component: "OTelTraceLedger",
    adrRef: "ADR-256 / ADR-259",
    sha256: "4e07408562bedb8b60ce05c1decfe3ad16b72230967de01f640b7e4729b49fce",
    parentSha256:
      "2c26b46b68ffc68ff99b453c1d30413413422d706483bfa0f98a5e886266e7ae",
    status: "sealed",
    summary:
      "Operator sign-off linked to W3C OpenTelemetry trace and TITO prefix-reuse telemetry for end-to-end replay verification.",
    evidenceSpan:
      "trace_id=4bf92f3577b34da6a3ce929d0e0e4736 · reviewer=synthetic_operator · kv_cache_hit=92.4%",
    recordedAtUtc: "2026-08-15T14:22:01.286Z",
  },
];

const OTEL_FLAMEGRAPH_SPANS: readonly OtelFlameSpan[] = [
  {
    spanId: "sp_01_authority",
    plane: "Plane 1",
    operation: "policy.cap_and_privacy_egress_guard",
    offsetMs: 0,
    durationMs: 42,
    kvCacheHitRatio: null,
    status: "ok",
    barToken: "var(--cat-1)",
  },
  {
    spanId: "sp_02_citedesk",
    plane: "Plane 2",
    operation: "citedesk.temporal_span_resolve",
    offsetMs: 42,
    durationMs: 58,
    kvCacheHitRatio: 0.942,
    status: "ok",
    barToken: "var(--cat-2)",
  },
  {
    spanId: "sp_03_vaultops",
    plane: "Plane 3",
    operation: "vaultops.idempotent_write_verify",
    offsetMs: 100,
    durationMs: 118,
    kvCacheHitRatio: 0.916,
    status: "ok",
    barToken: "var(--cat-3)",
  },
  {
    spanId: "sp_04_otel_tito",
    plane: "Plane 4",
    operation: "otel.tito_prefix_seal_and_audit",
    offsetMs: 218,
    durationMs: 68,
    kvCacheHitRatio: 0.924,
    status: "gated",
    barToken: "var(--accent)",
  },
];

const TOTAL_TRACE_MS = 286;

function formatKvHit(ratio: number | null): string {
  if (ratio === null) {
    return "n/a (deterministic)";
  }
  return `${(ratio * 100).toFixed(1)}%`;
}

export function DecisionReplay({ tenant = "demo" }: { tenant?: string }) {
  const [selectedLinkId, setSelectedLinkId] = useState<string>(
    DECISION_CHAIN_LINKS[0].id,
  );

  const activeLink =
    DECISION_CHAIN_LINKS.find((link) => link.id === selectedLinkId) ??
    DECISION_CHAIN_LINKS[0];

  const resolvedTenant = tenant.trim() || "demo";

  return (
    <section
      className="shadow"
      aria-label="ADR-259 Executive Decision Replay and Governance Command Center"
    >
      <div
        className="governance-callout"
        role="status"
        aria-label="Preview honesty notice"
      >
        <small>Read-Only Governance Preview · ADR-259</small>
        <p style={{ margin: "4px 0 0", color: "var(--text)", fontWeight: 600 }}>
          Repository / Synthetic Preview — Hosted routes remain fail-closed
          (503); external M4/M5 field evidence not established.
        </p>
      </div>

      <div className="card" style={{ marginTop: "1rem" }}>
        <div className="section-title">
          <div>
            <small>
              ADR-259 · Executive Trust &amp; Decision Replay Console
            </small>
            <h2>Executive Decision Replay &amp; Governance Command Center</h2>
          </div>
          <span className="verdict">read-only · synthetic preview</span>
        </div>
        <p style={{ marginTop: "0.75rem" }}>
          Inspects the cryptographic 5-link decision chain, contextual privacy
          egress posture, and Plane 1–4 OpenTelemetry latency and KV-cache
          telemetry for decision{" "}
          <span className="font-mono text-xs">{SYNTHETIC_DECISION_ID}</span>.
        </p>

        <div
          className="metrics"
          role="region"
          aria-label="North Star Executive KPI Strip"
        >
          <div>
            <small>Verified Resolutions / Paid Operator Hour</small>
            <strong>18.4</strong>
            <small>synthetic preview</small>
          </div>
          <div>
            <small>Unauthorized Actions</small>
            <strong>0</strong>
            <small>fail-closed policy gate</small>
          </div>
          <div>
            <small>Active Tenant</small>
            <strong>{resolvedTenant}</strong>
            <small>tenant-isolated scope</small>
          </div>
          <div>
            <small>Privacy Egress Status</small>
            <strong style={{ fontSize: "16px", marginTop: "6px" }}>
              digest-only · 0 raw secret leaks
            </strong>
            <small>ADR-249 / ADR-252 guard</small>
          </div>
        </div>
      </div>

      <div
        className="card"
        aria-label="5-Link Cryptographic Decision Chain Inspector"
      >
        <div className="section-title">
          <div>
            <small>Hash-Linked Provenance Chain · Click Any Link</small>
            <h3>5-Link Cryptographic Decision Chain Inspector</h3>
          </div>
          <span className="verdict">
            Link {activeLink.step} of {DECISION_CHAIN_LINKS.length}
          </span>
        </div>

        <div
          className="shadow-switch"
          role="group"
          aria-label="Cryptographic decision chain links"
        >
          {DECISION_CHAIN_LINKS.map((link) => {
            const isSelected = link.id === activeLink.id;
            return (
              <button
                key={link.id}
                type="button"
                aria-pressed={isSelected}
                onClick={() => setSelectedLinkId(link.id)}
              >
                {link.step}. {link.label}
              </button>
            );
          })}
        </div>

        <article
          className="telemetry-summary"
          aria-label={`Selected decision link: ${activeLink.label}`}
          aria-live="polite"
        >
          <div className="trace-head">
            <div>
              <small>
                {activeLink.plane} · {activeLink.adrRef}
              </small>
              <h3 style={{ marginTop: "4px" }}>
                {activeLink.step}. {activeLink.label}
              </h3>
            </div>
            <span className="verdict">{activeLink.status}</span>
          </div>

          <p style={{ marginTop: "0.5rem" }}>{activeLink.summary}</p>
          <blockquote>{activeLink.evidenceSpan}</blockquote>

          <dl>
            <dt>Plane</dt>
            <dd>{activeLink.plane}</dd>
            <dt>Component</dt>
            <dd>{activeLink.component}</dd>
            <dt>Recorded (UTC)</dt>
            <dd className="font-mono text-xs">{activeLink.recordedAtUtc}</dd>
            <dt>SHA-256 Digest</dt>
            <dd className="break-all font-mono text-xs">{activeLink.sha256}</dd>
            <dt>Parent SHA-256</dt>
            <dd className="break-all font-mono text-xs">
              {activeLink.parentSha256 ?? "genesis (root source span)"}
            </dd>
          </dl>
        </article>
      </div>

      <div
        className="card"
        aria-label="OpenTelemetry Span Latency and KV-Cache Flamegraph"
      >
        <div className="section-title">
          <div>
            <small>
              ADR-256 · W3C Trace{" "}
              <span className="font-mono">{SYNTHETIC_TRACE_ID}</span>
            </small>
            <h3>OpenTelemetry Span Latency &amp; KV-Cache Flamegraph</h3>
          </div>
          <span className="verdict">Total {TOTAL_TRACE_MS} ms</span>
        </div>

        <div className="overflow-x-auto" style={{ marginTop: "0.75rem" }}>
          <table>
            <thead>
              <tr>
                <th>Plane</th>
                <th>OTel Span Operation</th>
                <th>Timeline ({TOTAL_TRACE_MS} ms)</th>
                <th>Duration</th>
                <th>KV-Cache Hit</th>
                <th>Status</th>
              </tr>
            </thead>
            <tbody>
              {OTEL_FLAMEGRAPH_SPANS.map((span) => {
                const leftPct = (span.offsetMs / TOTAL_TRACE_MS) * 100;
                const widthPct = Math.max(
                  (span.durationMs / TOTAL_TRACE_MS) * 100,
                  4,
                );
                return (
                  <tr key={span.spanId}>
                    <td>
                      <strong>{span.plane}</strong>
                    </td>
                    <td className="font-mono text-xs">{span.operation}</td>
                    <td style={{ minWidth: "180px" }}>
                      <div
                        aria-label={`${span.plane} span ${span.durationMs}ms starting at ${span.offsetMs}ms`}
                        style={{
                          position: "relative",
                          height: "14px",
                          background: "var(--bg)",
                          border: "1px solid var(--line)",
                          borderRadius: "4px",
                          overflow: "hidden",
                        }}
                      >
                        <div
                          style={{
                            position: "absolute",
                            left: `${leftPct.toFixed(2)}%`,
                            width: `${widthPct.toFixed(2)}%`,
                            top: 0,
                            bottom: 0,
                            background: span.barToken,
                          }}
                        />
                      </div>
                    </td>
                    <td className="font-mono text-xs">{span.durationMs} ms</td>
                    <td className="font-mono text-xs">
                      {formatKvHit(span.kvCacheHitRatio)}
                    </td>
                    <td>
                      <span className="verdict">{span.status}</span>
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      </div>
    </section>
  );
}
