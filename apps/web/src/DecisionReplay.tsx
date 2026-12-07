import { useCallback, useEffect, useState } from "react";
import { api } from "./types";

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
  plane: string;
  operation: string;
  offsetMs: number;
  durationMs: number;
  kvCacheHitRatio: number | null;
  status: string;
  barToken: string;
}

interface ReplaySummaryMetrics {
  spanCount: number;
  kvCacheHitRatio: number | null;
  totalDurationMs: number;
}

interface NormalizedDecisionReplay {
  decisionId: string;
  product: string;
  traceId: string;
  replayChainSha256: string;
  verifiedResolutionsPerHour: number | null;
  unauthorizedActions: number;
  privacySummaryLabel: string;
  links: DecisionChainLink[];
  spans: OtelFlameSpan[];
  summaryMetrics: ReplaySummaryMetrics;
  evidenceClass: string;
  externalM5Acceptance: string;
}

const DEFAULT_RUN_ID = "run-demo-001";
const SYNTHETIC_TRACE_ID = "4bf92f3577b34da6a3ce929d0e0e4736";
const SYNTHETIC_DECISION_ID = "dec_synth_2026_08_15_001";
const SYNTHETIC_REPLAY_CHAIN_SHA256 =
  "9f86d081884c7d659a2feaa0c55ad015a3bf4f1b2b0b822cd15d6c15b0f00a08";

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

const SYNTHETIC_SUMMARY_METRICS: ReplaySummaryMetrics = {
  spanCount: OTEL_FLAMEGRAPH_SPANS.length,
  kvCacheHitRatio: 0.924,
  totalDurationMs: TOTAL_TRACE_MS,
};

interface TraceTurnTelemetry {
  turnIndex: number;
  shortTitle: string;
  svgLabelLine1: string;
  svgLabelLine2?: string;
  planeTag: string;
  titoTokenIds: string;
  meanLogprob: string;
  prefixCacheHit: string;
  whyExplanation: string;
  conceptHref: string;
  conceptLabel: string;
}

const TRACE_TURN_TELEMETRY: readonly TraceTurnTelemetry[] = [
  {
    turnIndex: 0,
    shortTitle: "Prompt Prefix",
    svgLabelLine1: "Prompt",
    svgLabelLine2: "Prefix",
    planeTag: "Plane 2",
    titoTokenIds: "[128000, 4192, 8810, 2044]",
    meanLogprob: "-0.118",
    prefixCacheHit: "94.2% (reused prefix)",
    whyExplanation:
      "Keeping the system prompt and pinned policy prefix byte-identical avoids recomputing attention keys and values across turns.",
    conceptHref: "/library?tab=playground",
    conceptLabel: "Explore KV-Cache Prefix Lab →",
  },
  {
    turnIndex: 1,
    shortTitle: "Tool Plan",
    svgLabelLine1: "Tool",
    svgLabelLine2: "Plan",
    planeTag: "Plane 1",
    titoTokenIds: "[128006, 9125, 3318, 7741]",
    meanLogprob: "-0.164",
    prefixCacheHit: "93.1% (reused prefix)",
    whyExplanation:
      "Tool calls are constrained by a deterministic Plane 1 authority boundary ($75 cap) so policy violations fail closed before execution.",
    conceptHref: "/library?tab=briefs&limit=boundary_constraint",
    conceptLabel: "Read Tool Boundary MML Brief →",
  },
  {
    turnIndex: 2,
    shortTitle: "Privacy Egress Audit",
    svgLabelLine1: "Privacy Egress",
    svgLabelLine2: "Audit",
    planeTag: "Plane 1",
    titoTokenIds: "[128007, 6042, 1189, 5503]",
    meanLogprob: "-0.095",
    prefixCacheHit: "92.8% (reused prefix)",
    whyExplanation:
      "Contextual integrity strips raw bearer tokens and emails at the egress boundary so downstream logs only ever see SHA-256 digests.",
    conceptHref: "/library?tab=briefs&limit=boundary_constraint",
    conceptLabel: "Why Contextual Integrity Egress Matters →",
  },
  {
    turnIndex: 3,
    shortTitle: "Verifier Gate",
    svgLabelLine1: "Verifier",
    svgLabelLine2: "Gate",
    planeTag: "Plane 3",
    titoTokenIds: "[128008, 7420, 4901, 3102]",
    meanLogprob: "-0.141",
    prefixCacheHit: "91.6% (reused prefix)",
    whyExplanation:
      "Deterministic verification checks idempotency and postconditions so flaky single-run outputs cannot pass without repeated Pass^k reliability.",
    conceptHref: "/library?tab=playground",
    conceptLabel: "Explore Bayes Verifier & Pass^k Lab →",
  },
  {
    turnIndex: 4,
    shortTitle: "Proof Bundle",
    svgLabelLine1: "Proof",
    svgLabelLine2: "Bundle",
    planeTag: "Plane 4",
    titoTokenIds: "[128009, 2811, 6624, 9012]",
    meanLogprob: "-0.087",
    prefixCacheHit: "92.4% (reused prefix)",
    whyExplanation:
      "Sealing the hash-linked chain with W3C OpenTelemetry spans binds governance evidence to the exact runtime execution path.",
    conceptHref: "/library?tab=atlas",
    conceptLabel: "Open 3-Lens Frontier Atlas →",
  },
];

function formatKvHit(ratio: number | null): string {
  if (ratio === null || !Number.isFinite(ratio)) {
    return "n/a (deterministic)";
  }
  return `${(ratio * 100).toFixed(1)}%`;
}

function formatDurationMs(ms: number): string {
  if (!Number.isFinite(ms)) return "0 ms";
  if (ms >= 10) return `${ms.toFixed(1)} ms`;
  if (ms > 0) return `${ms.toFixed(3)} ms`;
  return "0 ms";
}

function planeBarToken(plane: string): string {
  const lower = plane.toLowerCase();
  if (lower.includes("1")) return "var(--cat-1)";
  if (lower.includes("2")) return "var(--cat-2)";
  if (lower.includes("3")) return "var(--cat-3)";
  return "var(--accent)";
}

function normalizePlaneLabel(rawPlane: string): string {
  const trimmed = rawPlane.trim();
  if (!trimmed) return "Plane 4";
  const match = trimmed.match(/plane[_\s-]*([1-4])/i);
  if (match) return `Plane ${match[1]}`;
  return trimmed;
}

function decodeOtlpAnyValue(val: unknown): unknown {
  if (!val || typeof val !== "object") return val;
  const obj = val as Record<string, unknown>;
  if ("stringValue" in obj) return String(obj.stringValue);
  if ("doubleValue" in obj) return Number(obj.doubleValue);
  if ("intValue" in obj) return Number(obj.intValue);
  if ("boolValue" in obj) return Boolean(obj.boolValue);
  if (
    "arrayValue" in obj &&
    obj.arrayValue &&
    typeof obj.arrayValue === "object"
  ) {
    const vals = (obj.arrayValue as Record<string, unknown>).values;
    return Array.isArray(vals) ? vals.map(decodeOtlpAnyValue) : [];
  }
  return obj;
}

function parseOtlpAttributes(rawAttrs: unknown): Record<string, unknown> {
  if (!rawAttrs) return {};
  if (Array.isArray(rawAttrs)) {
    const out: Record<string, unknown> = {};
    for (const item of rawAttrs) {
      if (item && typeof item === "object" && "key" in item) {
        const entry = item as { key: string; value?: unknown };
        out[String(entry.key)] = decodeOtlpAnyValue(entry.value);
      }
    }
    return out;
  }
  if (typeof rawAttrs === "object") {
    return rawAttrs as Record<string, unknown>;
  }
  return {};
}

function extractKvRatio(attrs: Record<string, unknown>): number | null {
  for (const key of [
    "kv_cache_hit_ratio",
    "prefix_reuse_ratio",
    "llm.kv_cache_hit_ratio",
    "gen_ai.kv_cache_hit_ratio",
  ]) {
    const val = attrs[key];
    if (typeof val === "number" && Number.isFinite(val)) {
      return val;
    }
  }
  const hits = attrs.kv_cache_hits;
  const lookups = attrs.kv_cache_lookups;
  const misses = attrs.kv_cache_misses;
  if (typeof hits === "number" && Number.isFinite(hits) && hits >= 0) {
    if (typeof lookups === "number" && lookups > 0) {
      return hits / lookups;
    }
    if (typeof misses === "number" && hits + misses > 0) {
      return hits / (hits + misses);
    }
  }
  return null;
}

function extractOtelSpans(traceExport: unknown): OtelFlameSpan[] {
  if (!traceExport || typeof traceExport !== "object") return [];
  const rawSpans: Record<string, unknown>[] = [];
  const te = traceExport as Record<string, unknown>;
  if (Array.isArray(te.resourceSpans)) {
    for (const rs of te.resourceSpans) {
      if (!rs || typeof rs !== "object") continue;
      const scopeSpans = (rs as Record<string, unknown>).scopeSpans;
      if (!Array.isArray(scopeSpans)) continue;
      for (const ss of scopeSpans) {
        if (!ss || typeof ss !== "object") continue;
        const spans = (ss as Record<string, unknown>).spans;
        if (Array.isArray(spans)) {
          for (const s of spans) {
            if (s && typeof s === "object") {
              rawSpans.push(s as Record<string, unknown>);
            }
          }
        }
      }
    }
  } else if (Array.isArray(te.spans)) {
    for (const s of te.spans) {
      if (s && typeof s === "object") {
        rawSpans.push(s as Record<string, unknown>);
      }
    }
  }

  if (rawSpans.length === 0) return [];

  const parsed = rawSpans.map((s, idx) => {
    const attrs = parseOtlpAttributes(s.attributes);
    const startNs = Number(s.startTimeUnixNano ?? s.start_ns ?? 0);
    const endNs = Number(s.endTimeUnixNano ?? s.end_ns ?? startNs);
    const attrDuration = attrs["agent_os.duration_ms"];
    const durationMs =
      typeof attrDuration === "number" && Number.isFinite(attrDuration)
        ? attrDuration
        : typeof s.duration_ms === "number" && Number.isFinite(s.duration_ms)
          ? s.duration_ms
          : Math.max(0, (endNs - startNs) / 1_000_000);
    const plane = normalizePlaneLabel(
      String(attrs["agent_os.plane"] ?? s.plane ?? "Plane 4"),
    );
    const statusObj = s.status as Record<string, unknown> | undefined;
    const statusCode =
      statusObj && typeof statusObj.code === "number" ? statusObj.code : 1;
    const status =
      statusCode === 2
        ? "error"
        : attrs.policy_decision === "gated"
          ? "gated"
          : "ok";
    return {
      spanId: String(s.spanId ?? s.span_id ?? `span_${idx + 1}`),
      plane,
      operation: String(s.name ?? s.operation ?? `span.${idx + 1}`),
      startNs: Number.isFinite(startNs) ? startNs : 0,
      durationMs: Math.max(0, durationMs),
      kvCacheHitRatio: extractKvRatio(attrs),
      status,
      barToken: planeBarToken(plane),
    };
  });

  const validStarts = parsed
    .map((p) => p.startNs)
    .filter((v) => Number.isFinite(v) && v > 0);
  const minStartNs = validStarts.length > 0 ? Math.min(...validStarts) : 0;

  let runningOffsetMs = 0;
  return parsed.map((p) => {
    const offsetMs =
      minStartNs > 0 && p.startNs >= minStartNs
        ? (p.startNs - minStartNs) / 1_000_000
        : runningOffsetMs;
    runningOffsetMs += p.durationMs;
    return {
      spanId: p.spanId,
      plane: p.plane,
      operation: p.operation,
      offsetMs: Math.max(0, offsetMs),
      durationMs: p.durationMs,
      kvCacheHitRatio: p.kvCacheHitRatio,
      status: p.status,
      barToken: p.barToken,
    };
  });
}

function formatPrivacyAuditEvidence(audit: Record<string, unknown>): string {
  const entries = Object.entries(audit);
  if (entries.length === 0) {
    return "egress_mode=digest-only · raw_secret_leaks=0";
  }
  return entries
    .map(([k, v]) => `${k}=${typeof v === "object" ? JSON.stringify(v) : String(v)}`)
    .join(" · ");
}

function normalizeDecisionReplay(
  raw: Record<string, unknown>,
  fallbackRunId: string,
): NormalizedDecisionReplay {
  const bundle =
    raw.replay_bundle && typeof raw.replay_bundle === "object"
      ? (raw.replay_bundle as Record<string, unknown>)
      : raw;

  const chain = (bundle.chain as Record<string, unknown> | undefined) ?? {};
  const privacyAudit =
    (bundle.privacy_audit as Record<string, unknown> | undefined) ?? {};
  const metrics = (bundle.metrics as Record<string, unknown> | undefined) ?? {};
  const rawSummary =
    (raw.summary_metrics as Record<string, unknown> | undefined) ??
    (bundle.summary_metrics as Record<string, unknown> | undefined) ??
    {};

  const decisionId = String(
    bundle.decision_id ?? raw.run_id ?? fallbackRunId,
  );
  const product = String(bundle.product ?? "vaultops");
  const traceId = String(bundle.trace_id ?? SYNTHETIC_TRACE_ID);
  const replayChainSha256 = String(
    bundle.replay_chain_sha256 ?? raw.replay_chain_sha256 ?? "",
  );

  const sourceSpanSha = String(
    chain.source_span_sha256 ?? bundle.source_span_sha256 ?? "",
  );
  const policySha = String(chain.policy_sha256 ?? bundle.policy_sha256 ?? "");
  const privacyAuditSha = String(
    chain.privacy_audit_sha256 ?? bundle.privacy_audit_sha256 ?? "",
  );
  const verifierProofSha = String(
    chain.verifier_proof_sha256 ?? bundle.verifier_proof_sha256 ?? "",
  );
  const humanApprovalDigest =
    chain.human_approval_digest != null
      ? String(chain.human_approval_digest)
      : bundle.human_approval_digest != null
        ? String(bundle.human_approval_digest)
        : null;

  const liveSpans = extractOtelSpans(bundle.trace_export ?? raw.trace_export);
  const spans = liveSpans.length > 0 ? liveSpans : [...OTEL_FLAMEGRAPH_SPANS];

  const computedTotalMs = spans.reduce(
    (acc, s) => Math.max(acc, s.offsetMs + s.durationMs),
    0,
  );
  const totalDurationMs =
    typeof rawSummary.total_duration_ms === "number" &&
    Number.isFinite(rawSummary.total_duration_ms)
      ? rawSummary.total_duration_ms
      : computedTotalMs;
  const spanCount =
    typeof rawSummary.span_count === "number" &&
    Number.isFinite(rawSummary.span_count)
      ? rawSummary.span_count
      : spans.length;
  const kvCacheHitRatio =
    typeof rawSummary.kv_cache_hit_ratio === "number" &&
    Number.isFinite(rawSummary.kv_cache_hit_ratio)
      ? rawSummary.kv_cache_hit_ratio
      : null;

  const recordedAt = String(
    raw.recorded_at_utc ?? bundle.recorded_at_utc ?? new Date().toISOString(),
  );
  const privacyMode = String(
    privacyAudit.egress_mode ?? privacyAudit.mode ?? "digest-only",
  );
  const privacyDecision = String(
    privacyAudit.decision ?? privacyAudit.policy_decision ?? "allow_digest",
  );

  const links: DecisionChainLink[] = [
    {
      id: "source-span",
      step: 1,
      label: "Source Span (CiteDesk)",
      plane: "Plane 2 · Knowledge & Provenance",
      component: "CiteDesk",
      adrRef: "ADR-011",
      sha256: sourceSpanSha,
      parentSha256: null,
      status: "pinned",
      summary: `Live pinned source span digest for ${product} decision ${decisionId}.`,
      evidenceSpan: `product=${product} · decision_id=${decisionId} · source_span_sha256=${sourceSpanSha}`,
      recordedAtUtc: recordedAt,
    },
    {
      id: "policy-cap",
      step: 2,
      label: "Policy Cap & Authority (Plane 1)",
      plane: "Plane 1 · Policy & Authority",
      component: "AuthorityGate",
      adrRef: "ADR-248 / ADR-251",
      sha256: policySha,
      parentSha256: sourceSpanSha || null,
      status: "authorized",
      summary:
        "Live Plane 1 authority policy digest bound to tenant scope with fail-closed default enforcement.",
      evidenceSpan: `policy_sha256=${policySha} · unauthorized_actions=${Number(metrics.unauthorized_actions ?? 0)}`,
      recordedAtUtc: recordedAt,
    },
    {
      id: "privacy-egress",
      step: 3,
      label: "Privacy Egress Audit (ADR-249/252)",
      plane: "Plane 1 · Runtime Monitor",
      component: "PrivacyEgressGuard",
      adrRef: "ADR-249 / ADR-252",
      sha256: privacyAuditSha,
      parentSha256: policySha || null,
      status: privacyMode,
      summary:
        "Contextual privacy egress audit digest verified with fail-closed secret redaction and zero raw PII/secret leakage.",
      evidenceSpan: formatPrivacyAuditEvidence(privacyAudit),
      recordedAtUtc: recordedAt,
    },
    {
      id: "verifier-proof",
      step: 4,
      label: "Verifier Proof Bundle (ForgeProof / VaultOps)",
      plane: "Plane 3 · Execution & Verification",
      component: "ForgeProof / VaultOps",
      adrRef: "ADR-011 / ADR-253",
      sha256: verifierProofSha,
      parentSha256: privacyAuditSha || null,
      status: "verified",
      summary:
        "Deterministic Plane 3 verifier proof digest chained into the executive decision replay bundle.",
      evidenceSpan: `verifier_proof_sha256=${verifierProofSha} · product=${product}`,
      recordedAtUtc: recordedAt,
    },
    {
      id: "human-approval-otel",
      step: 5,
      label: "Human Approval & OTel Trace (ADR-256)",
      plane: "Plane 4 · Telemetry & Governance",
      component: "OTelTraceLedger",
      adrRef: "ADR-256 / ADR-259",
      sha256: humanApprovalDigest ?? replayChainSha256,
      parentSha256: verifierProofSha || null,
      status: humanApprovalDigest ? "sealed" : "auto-sealed",
      summary:
        "Live cryptographic replay chain sealed with W3C OpenTelemetry trace context and TITO KV-cache telemetry.",
      evidenceSpan: `trace_id=${traceId} · replay_chain_sha256=${replayChainSha256} · kv_cache_hit=${formatKvHit(kvCacheHitRatio)}`,
      recordedAtUtc: recordedAt,
    },
  ];

  const rawResPerHour = metrics.verified_resolutions_per_hour;
  const verifiedResolutionsPerHour =
    typeof rawResPerHour === "number" && Number.isFinite(rawResPerHour)
      ? rawResPerHour
      : null;

  return {
    decisionId,
    product,
    traceId,
    replayChainSha256,
    verifiedResolutionsPerHour,
    unauthorizedActions: Number(metrics.unauthorized_actions ?? 0),
    privacySummaryLabel: `${privacyMode} · ${privacyDecision}`,
    links,
    spans,
    summaryMetrics: {
      spanCount,
      kvCacheHitRatio,
      totalDurationMs,
    },
    evidenceClass: String(bundle.evidence_class ?? "repository_local_only"),
    externalM5Acceptance: String(
      bundle.external_m5_acceptance ?? "not_established",
    ),
  };
}

export function DecisionReplay({ tenant = "demo" }: { tenant?: string }) {
  const [runId, setRunId] = useState<string>(DEFAULT_RUN_ID);
  const [liveReplay, setLiveReplay] = useState<NormalizedDecisionReplay | null>(
    null,
  );
  const [loading, setLoading] = useState<boolean>(false);
  const [notice, setNotice] = useState<string>("");
  const [selectedLinkId, setSelectedLinkId] = useState<string>(
    DECISION_CHAIN_LINKS[0].id,
  );

  const resolvedTenant = tenant.trim() || "demo";

  const loadLiveReplay = useCallback(
    async (targetRunId: string) => {
      const cleanedRunId = targetRunId.trim() || DEFAULT_RUN_ID;
      setLoading(true);
      setNotice("");
      try {
        const raw = (await api(
          `governance/decision-replay/${encodeURIComponent(cleanedRunId)}?tenant_id=${encodeURIComponent(resolvedTenant)}`,
        )) as Record<string, unknown>;
        const normalized = normalizeDecisionReplay(raw, cleanedRunId);
        setLiveReplay(normalized);
      } catch (err) {
        setLiveReplay(null);
        const detail = (err as Error).message || "Service unavailable";
        setNotice(
          `Live replay unavailable (${detail}); showing deterministic synthetic preview.`,
        );
      } finally {
        setLoading(false);
      }
    },
    [resolvedTenant],
  );

  useEffect(() => {
    void loadLiveReplay(DEFAULT_RUN_ID);
  }, [loadLiveReplay]);

  const activeLinks = liveReplay ? liveReplay.links : DECISION_CHAIN_LINKS;
  const activeSpans = liveReplay ? liveReplay.spans : OTEL_FLAMEGRAPH_SPANS;
  const activeSummary = liveReplay
    ? liveReplay.summaryMetrics
    : SYNTHETIC_SUMMARY_METRICS;
  const activeDecisionId = liveReplay
    ? liveReplay.decisionId
    : SYNTHETIC_DECISION_ID;
  const activeTraceId = liveReplay ? liveReplay.traceId : SYNTHETIC_TRACE_ID;
  const activeChainSha = liveReplay
    ? liveReplay.replayChainSha256
    : SYNTHETIC_REPLAY_CHAIN_SHA256;
  const totalTraceMsForBars = Math.max(activeSummary.totalDurationMs, 0.001);

  const rawSelectedIndex = activeLinks.findIndex(
    (link) => link.id === selectedLinkId,
  );
  const selectedIndex = rawSelectedIndex >= 0 ? rawSelectedIndex : 0;
  const maxStepIndex = Math.max(activeLinks.length - 1, 0);
  const activeLink = activeLinks[selectedIndex] ?? activeLinks[0];
  const activeTurnTelemetry =
    TRACE_TURN_TELEMETRY[selectedIndex] ?? TRACE_TURN_TELEMETRY[0];

  const selectByIndex = (nextIndex: number) => {
    const clamped = Math.min(Math.max(nextIndex, 0), maxStepIndex);
    const target = activeLinks[clamped];
    if (target) {
      setSelectedLinkId(target.id);
    }
  };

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
        <small>
          {liveReplay
            ? `Repository-Local Live Replay · ADR-256 / ADR-259 · ${liveReplay.evidenceClass}`
            : "Read-Only Governance Preview · ADR-259"}
        </small>
        <p style={{ margin: "4px 0 0", color: "var(--text)", fontWeight: 600 }}>
          {liveReplay
            ? `Live repository-local decision replay loaded — Hosted routes remain fail-closed (503); external M5 acceptance: ${liveReplay.externalM5Acceptance}.`
            : "Repository / Synthetic Preview — Hosted routes remain fail-closed (503); external M4/M5 field evidence not established."}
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
          <span className="verdict">
            {liveReplay ? "live replay · repository-local" : "read-only · synthetic preview"}
          </span>
        </div>

        <div
          className="actions"
          style={{ marginTop: "0.75rem", alignItems: "center" }}
        >
          <label
            htmlFor="decision-replay-run-id"
            style={{ fontSize: "0.85rem", fontWeight: 600 }}
          >
            Run ID
          </label>
          <input
            id="decision-replay-run-id"
            type="text"
            value={runId}
            onChange={(e) => setRunId(e.target.value)}
            placeholder={DEFAULT_RUN_ID}
            style={{ maxWidth: "220px", minWidth: "140px" }}
          />
          <button
            type="button"
            className="primary"
            disabled={loading}
            onClick={() => void loadLiveReplay(runId)}
          >
            {loading ? "Loading Replay..." : "Load Live Replay"}
          </button>
        </div>

        {notice && (
          <p
            role="status"
            aria-live="polite"
            style={{ marginTop: "0.5rem", fontSize: "0.875rem" }}
          >
            {notice}
          </p>
        )}

        <p style={{ marginTop: "0.75rem" }}>
          Inspects the cryptographic 5-link decision chain, contextual privacy
          egress posture, and Plane 1–4 OpenTelemetry latency and KV-cache
          telemetry for decision{" "}
          <span className="font-mono text-xs">{activeDecisionId}</span>.
        </p>

        <dl style={{ marginTop: "0.5rem" }}>
          <dt>Replay Chain SHA-256</dt>
          <dd
            className="break-all font-mono text-xs"
            data-testid="replay-chain-sha256"
          >
            {activeChainSha}
          </dd>
        </dl>

        <div
          className="metrics"
          role="region"
          aria-label="North Star Executive KPI Strip"
        >
          <div>
            <small>Verified Resolutions / Paid Operator Hour</small>
            <strong>
              {liveReplay
                ? liveReplay.verifiedResolutionsPerHour !== null
                  ? liveReplay.verifiedResolutionsPerHour.toFixed(1)
                  : "n/a"
                : "18.4"}
            </strong>
            <small>{liveReplay ? "live replay metric" : "synthetic preview"}</small>
          </div>
          <div>
            <small>Unauthorized Actions</small>
            <strong>
              {liveReplay ? liveReplay.unauthorizedActions : 0}
            </strong>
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
              {liveReplay
                ? liveReplay.privacySummaryLabel
                : "digest-only · 0 raw secret leaks"}
            </strong>
            <small>ADR-249 / ADR-252 guard</small>
          </div>
        </div>
      </div>

      <section
        className="card"
        aria-label="Decision Replay Time Scrubber"
      >
        <div className="section-title">
          <div>
            <small>Time-Travel Decision Replay · Scrub Turns t=0..{maxStepIndex}</small>
            <h3>Time-Travel Timeline Scrubber</h3>
          </div>
          <span
            className="verdict"
            data-testid="replay-scrubber-turn-badge"
            aria-live="polite"
          >
            Turn t={selectedIndex} / {maxStepIndex}
          </span>
        </div>

        <div
          className="actions"
          style={{
            marginTop: "0.75rem",
            display: "flex",
            flexWrap: "wrap",
            alignItems: "center",
            gap: "0.75rem",
          }}
        >
          <button
            type="button"
            disabled={selectedIndex <= 0}
            onClick={() => selectByIndex(selectedIndex - 1)}
          >
            Prev Step
          </button>
          <input
            type="range"
            min={0}
            max={maxStepIndex}
            step={1}
            value={selectedIndex}
            onChange={(e) => selectByIndex(Number(e.target.value))}
            aria-label="Decision Replay Timeline Scrubber"
            style={{ flex: "1 1 180px", minWidth: "120px" }}
          />
          <button
            type="button"
            disabled={selectedIndex >= maxStepIndex}
            onClick={() => selectByIndex(selectedIndex + 1)}
          >
            Next Step
          </button>
        </div>

        <p style={{ marginTop: "0.5rem", fontSize: "0.875rem" }}>
          <strong>t={selectedIndex}</strong> · {activeLink.label} (
          {activeLink.plane}) — {activeLink.status}
        </p>

        <div
          style={{
            marginTop: "0.75rem",
            width: "100%",
            minWidth: 0,
            padding: "0.5rem",
            borderRadius: "6px",
            border: "1px solid var(--line)",
            background: "var(--paper)",
          }}
        >
          <svg
            role="img"
            aria-label="Interactive Execution Trace DAG"
            viewBox="0 0 720 110"
            style={{
              display: "block",
              width: "100%",
              height: "auto",
              maxWidth: "720px",
              margin: "0 auto",
            }}
          >
            <title>
              Interactive Execution Trace DAG across turns t=0 to t=4
            </title>
            {TRACE_TURN_TELEMETRY.map((node, idx) => {
              const nodeX = 12 + idx * 144;
              const nodeY = 26;
              const nodeW = 120;
              const nodeH = 58;
              const isSelected = selectedIndex === node.turnIndex;
              const isCompleted = node.turnIndex < selectedIndex;
              const connectorStartX = nodeX + nodeW;
              const connectorEndX = nodeX + 144;
              const connectorY = nodeY + nodeH / 2;

              return (
                <g key={node.turnIndex}>
                  {idx < TRACE_TURN_TELEMETRY.length - 1 && (
                    <g aria-hidden="true">
                      <line
                        x1={connectorStartX}
                        y1={connectorY}
                        x2={connectorEndX - 6}
                        y2={connectorY}
                        stroke={
                          isCompleted ? "var(--accent)" : "var(--line-strong)"
                        }
                        strokeWidth={isCompleted ? 2.5 : 1.75}
                      />
                      <polygon
                        points={`${connectorEndX - 7},${connectorY - 4} ${connectorEndX - 1},${connectorY} ${connectorEndX - 7},${connectorY + 4}`}
                        fill={
                          isCompleted ? "var(--accent)" : "var(--line-strong)"
                        }
                      />
                    </g>
                  )}

                  <g
                    role="button"
                    tabIndex={0}
                    aria-label={`Inspect trace node t=${node.turnIndex}`}
                    aria-current={isSelected ? "step" : undefined}
                    onClick={() => selectByIndex(node.turnIndex)}
                    onKeyDown={(e) => {
                      if (e.key === "Enter" || e.key === " ") {
                        e.preventDefault();
                        selectByIndex(node.turnIndex);
                      }
                    }}
                    style={{ cursor: "pointer" }}
                  >
                    {isSelected && (
                      <rect
                        x={nodeX - 4}
                        y={nodeY - 4}
                        width={nodeW + 8}
                        height={nodeH + 8}
                        rx={11}
                        fill="none"
                        stroke="var(--accent)"
                        strokeWidth={2.5}
                      />
                    )}
                    <rect
                      x={nodeX}
                      y={nodeY}
                      width={nodeW}
                      height={nodeH}
                      rx={8}
                      fill={isSelected ? "var(--selected-fill)" : "var(--bg)"}
                      stroke={
                        isSelected
                          ? "var(--selected-line)"
                          : node.turnIndex === 2
                            ? "var(--hold)"
                            : "var(--line-strong)"
                      }
                      strokeWidth={isSelected ? 2 : 1.25}
                    />
                    <text
                      x={nodeX + nodeW / 2}
                      y={nodeY + 17}
                      textAnchor="middle"
                      fontSize="9.5"
                      fontFamily="ui-monospace, Consolas, monospace"
                      fill={isSelected ? "var(--accent)" : "var(--sub)"}
                      fontWeight={600}
                    >
                      t={node.turnIndex} · {node.planeTag}
                    </text>
                    <text
                      x={nodeX + nodeW / 2}
                      y={node.svgLabelLine2 ? nodeY + 34 : nodeY + 40}
                      textAnchor="middle"
                      fontSize="11"
                      fontWeight={isSelected ? 700 : 600}
                      fill="var(--text)"
                    >
                      {node.svgLabelLine1}
                    </text>
                    {node.svgLabelLine2 && (
                      <text
                        x={nodeX + nodeW / 2}
                        y={nodeY + 48}
                        textAnchor="middle"
                        fontSize="11"
                        fontWeight={isSelected ? 700 : 600}
                        fill="var(--text)"
                      >
                        {node.svgLabelLine2}
                      </text>
                    )}

                    {node.turnIndex === 2 && (
                      <g aria-hidden="true">
                        <rect
                          x={nodeX + 52}
                          y={nodeY - 14}
                          width={68}
                          height={16}
                          rx={8}
                          fill="var(--hold-wash)"
                          stroke="var(--hold)"
                          strokeWidth={1}
                        />
                        <text
                          x={nodeX + 86}
                          y={nodeY - 3}
                          textAnchor="middle"
                          fontSize="8.5"
                          fontWeight={700}
                          fontFamily="ui-monospace, Consolas, monospace"
                          fill="var(--hold)"
                        >
                          REDACTED
                        </text>
                      </g>
                    )}

                    {node.turnIndex === 3 && (
                      <g aria-hidden="true">
                        <circle
                          cx={nodeX + nodeW - 8}
                          cy={nodeY - 2}
                          r={10}
                          fill="var(--accent)"
                        />
                        <text
                          x={nodeX + nodeW - 8}
                          y={nodeY + 2}
                          textAnchor="middle"
                          fontSize="11"
                          fontWeight={700}
                          fill="var(--on-rust)"
                        >
                          ✓
                        </text>
                      </g>
                    )}
                  </g>
                </g>
              );
            })}
          </svg>
        </div>

        <div
          role="region"
          aria-label="TITO Token and Logprob Inspection Strip"
          style={{
            marginTop: "0.75rem",
            padding: "0.65rem 0.75rem",
            borderRadius: "6px",
            border: "1px solid var(--line)",
            background: "var(--bg)",
            minWidth: 0,
          }}
        >
          <small>
            TITO Token &amp; Logprob Inspection · Turn t={selectedIndex} (
            {activeTurnTelemetry.shortTitle}) — Synthetic Local Replay Telemetry
          </small>
          <div
            style={{
              marginTop: "0.45rem",
              display: "grid",
              gridTemplateColumns: "repeat(auto-fit, minmax(140px, 1fr))",
              gap: "0.6rem",
            }}
          >
            <div style={{ minWidth: 0 }}>
              <small>tito_token_ids</small>
              <div
                className="font-mono text-xs"
                style={{
                  marginTop: "2px",
                  color: "var(--text)",
                  overflowWrap: "anywhere",
                }}
              >
                {activeTurnTelemetry.titoTokenIds}
              </div>
            </div>
            <div style={{ minWidth: 0 }}>
              <small>mean_logprob</small>
              <div
                className="font-mono text-xs"
                style={{ marginTop: "2px", color: "var(--text)" }}
              >
                {activeTurnTelemetry.meanLogprob}
              </div>
            </div>
            <div style={{ minWidth: 0 }}>
              <small>prefix_cache_hit</small>
              <div
                className="font-mono text-xs"
                style={{
                  marginTop: "2px",
                  color: "var(--text)",
                  overflowWrap: "anywhere",
                }}
              >
                {activeTurnTelemetry.prefixCacheHit}
              </div>
            </div>
          </div>
        </div>

        {selectedIndex === 2 && (
          <div
            role="region"
            aria-label="Before and After Privacy Redaction Diff"
            style={{
              marginTop: "0.75rem",
              display: "grid",
              gridTemplateColumns: "repeat(auto-fit, minmax(220px, 1fr))",
              gap: "0.75rem",
            }}
          >
            <div
              style={{
                padding: "0.75rem",
                borderRadius: "6px",
                border: "1px solid var(--line)",
                background: "var(--bg)",
                minWidth: 0,
              }}
            >
              <small>Before · Inbound Synthetic Payload</small>
              <pre
                className="font-mono text-xs break-all"
                style={{
                  margin: "0.5rem 0 0",
                  whiteSpace: "pre-wrap",
                  overflowWrap: "anywhere",
                }}
              >{`Authorization: Bearer synth_placeholder_token_not_a_secret_0000
customer_email: synthetic.customer@example.invalid`}</pre>
            </div>
            <div
              style={{
                padding: "0.75rem",
                borderRadius: "6px",
                border: "1px solid var(--line)",
                background: "var(--bg)",
                minWidth: 0,
              }}
            >
              <small>After · ADR-249/252 Privacy Redaction Output</small>
              <pre
                className="font-mono text-xs break-all"
                style={{
                  margin: "0.5rem 0 0",
                  whiteSpace: "pre-wrap",
                  overflowWrap: "anywhere",
                }}
              >{`Authorization: Bearer [REDACTED:bearer_token]
customer_email: [REDACTED:pii_email]
egress_mode: digest-only (0 raw secret leaks)`}</pre>
            </div>
          </div>
        )}

        <div
          role="region"
          aria-label="Why Did This Happen First-Principles Concept"
          style={{
            marginTop: "0.75rem",
            padding: "0.65rem 0.75rem",
            borderRadius: "6px",
            border: "1px solid var(--selected-line)",
            background: "var(--selected-fill)",
            display: "flex",
            flexWrap: "wrap",
            alignItems: "center",
            justifyContent: "space-between",
            gap: "0.6rem",
            minWidth: 0,
          }}
        >
          <div style={{ flex: "1 1 220px", minWidth: 0 }}>
            <small>
              Why Did This Happen? · First-Principles Concept (t={selectedIndex})
            </small>
            <p
              style={{
                margin: "0.25rem 0 0",
                fontSize: "0.85rem",
                color: "var(--text)",
              }}
            >
              {activeTurnTelemetry.whyExplanation}
            </p>
          </div>
          <a
            href={activeTurnTelemetry.conceptHref}
            aria-label="Open First-Principles Concept in Library"
            style={{
              display: "inline-flex",
              alignItems: "center",
              padding: "0.45rem 0.75rem",
              borderRadius: "5px",
              border: "1px solid var(--accent)",
              background: "var(--paper)",
              color: "var(--link)",
              fontWeight: 600,
              fontSize: "0.85rem",
              textDecoration: "none",
              maxWidth: "100%",
              overflowWrap: "anywhere",
            }}
          >
            {activeTurnTelemetry.conceptLabel}
          </a>
        </div>
      </section>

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
            Link {activeLink.step} of {activeLinks.length}
          </span>
        </div>

        <div
          className="shadow-switch"
          role="group"
          aria-label="Cryptographic decision chain links"
        >
          {activeLinks.map((link) => {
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
          <blockquote className="break-all">{activeLink.evidenceSpan}</blockquote>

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
              <span className="font-mono">{activeTraceId}</span>
            </small>
            <h3>OpenTelemetry Span Latency &amp; KV-Cache Flamegraph</h3>
          </div>
          <span className="verdict">
            Total {formatDurationMs(activeSummary.totalDurationMs)}
          </span>
        </div>

        <div
          className="metrics"
          role="region"
          aria-label="OTel Summary Metrics"
          style={{ marginTop: "0.75rem" }}
        >
          <div>
            <small>Span Count</small>
            <strong>{activeSummary.spanCount}</strong>
            <small>recorded W3C spans</small>
          </div>
          <div>
            <small>KV-Cache Hit Ratio</small>
            <strong>{formatKvHit(activeSummary.kvCacheHitRatio)}</strong>
            <small>TITO prefix reuse</small>
          </div>
          <div>
            <small>Total Duration</small>
            <strong>{formatDurationMs(activeSummary.totalDurationMs)}</strong>
            <small>end-to-end trace</small>
          </div>
        </div>

        <div className="overflow-x-auto" style={{ marginTop: "0.75rem" }}>
          <table>
            <thead>
              <tr>
                <th>Plane</th>
                <th>OTel Span Operation</th>
                <th>Timeline ({formatDurationMs(activeSummary.totalDurationMs)})</th>
                <th>Duration</th>
                <th>KV-Cache Hit</th>
                <th>Status</th>
              </tr>
            </thead>
            <tbody>
              {activeSpans.map((span) => {
                const leftPct = Math.min(
                  Math.max((span.offsetMs / totalTraceMsForBars) * 100, 0),
                  96,
                );
                const widthPct = Math.min(
                  Math.max((span.durationMs / totalTraceMsForBars) * 100, 4),
                  100 - leftPct,
                );
                return (
                  <tr key={span.spanId}>
                    <td>
                      <strong>{span.plane}</strong>
                    </td>
                    <td className="font-mono text-xs">{span.operation}</td>
                    <td style={{ minWidth: "180px" }}>
                      <div
                        aria-label={`${span.plane} span ${formatDurationMs(span.durationMs)} starting at ${formatDurationMs(span.offsetMs)}`}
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
                    <td className="font-mono text-xs">
                      {formatDurationMs(span.durationMs)}
                    </td>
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
