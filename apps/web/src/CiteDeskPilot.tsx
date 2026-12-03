import { useState } from "react";
import { api } from "./types";

interface PinnedCitation {
  claim_id: number;
  doc_id: string;
  source_id: string;
  sha256: string;
  span: string;
  claim: string;
  hop: number;
}

interface HopStep {
  hop: number;
  doc_id: string;
  sha256: string;
  reason: string;
  reference?: string;
  from_doc_id?: string;
}

interface ClaimRecord {
  claim_id: number;
  claim: string;
  citations: PinnedCitation[];
}

interface GroundingVerdict {
  verified: boolean;
  verified_claims: Array<{ index: number; claim: string }>;
  ungrounded_claims: Array<{ index: number; claim: string; reason: string }>;
  total_claims: number;
  ungrounded_rate: number;
}

interface MultiHopResponse {
  question: string;
  answer: string;
  hops_executed: number;
  hop_trace: HopStep[];
  claims: ClaimRecord[];
  citations: PinnedCitation[];
  total_usd_millions: number | null;
  grounding_verdict: GroundingVerdict;
}

interface PolicyRevisionSummary {
  doc_id: string;
  sha256: string;
  effective_from?: string | null;
  effective_until?: string | null;
  active_at_as_of: boolean;
}

interface GoverningPolicyResponse {
  topic: string;
  as_of: string;
  doc_id: string;
  sha256: string;
  effective_from?: string | null;
  effective_until?: string | null;
  span: string;
  text: string;
  vaultops_case_id?: string;
  other_revisions: PolicyRevisionSummary[];
}

const DEFAULT_QUESTION =
  "What is Acme Corp's total off-balance-sheet debt including subsidiary guarantees?";

export function CiteDeskPilot() {
  const [question, setQuestion] = useState(DEFAULT_QUESTION);
  const [queryResult, setQueryResult] = useState<MultiHopResponse | null>(null);
  const [selectedCitationIndex, setSelectedCitationIndex] = useState<number>(0);
  const [queryBusy, setQueryBusy] = useState(false);
  const [queryError, setQueryError] = useState("");

  const [policyTopic, setPolicyTopic] = useState("refund_cap");
  const [caseId, setCaseId] = useState("vaultops-case-2026-0815");
  const [asOf, setAsOf] = useState("2026-05-15T12:00:00Z");
  const [policyResult, setPolicyResult] = useState<GoverningPolicyResponse | null>(null);
  const [policyBusy, setPolicyBusy] = useState(false);
  const [policyError, setPolicyError] = useState("");

  const [probeClaim, setProbeClaim] = useState("Helios guarantees $999M in debt.");
  const [probeVerdict, setProbeVerdict] = useState<GoverningPolicyResponse | GroundingVerdict | null>(
    null,
  );
  const [probeBusy, setProbeBusy] = useState(false);
  const [probeError, setProbeError] = useState("");

  async function runMultiHopQuery() {
    setQueryBusy(true);
    setQueryError("");
    try {
      const res: MultiHopResponse = await api("citedesk/pilot/query", {
        question,
      });
      setQueryResult(res);
      setSelectedCitationIndex(0);
    } catch (err) {
      setQueryError((err as Error).message);
    } finally {
      setQueryBusy(false);
    }
  }

  async function runPolicyResolve(overrideAsOf?: string) {
    const targetAsOf = overrideAsOf ?? asOf;
    if (overrideAsOf) {
      setAsOf(overrideAsOf);
    }
    setPolicyBusy(true);
    setPolicyError("");
    try {
      const res: GoverningPolicyResponse = await api("citedesk/pilot/policy/resolve", {
        topic: policyTopic,
        as_of: targetAsOf,
        case_id: caseId || undefined,
      });
      setPolicyResult(res);
    } catch (err) {
      setPolicyResult(null);
      setPolicyError((err as Error).message);
    } finally {
      setPolicyBusy(false);
    }
  }

  async function runGroundingCheck() {
    setProbeBusy(true);
    setProbeError("");
    try {
      const res: GroundingVerdict = await api("citedesk/pilot/verify", {
        claims: [{ claim: probeClaim, citations: [] }],
      });
      setProbeVerdict(res);
    } catch (err) {
      setProbeError((err as Error).message);
    } finally {
      setProbeBusy(false);
    }
  }

  const activeCitation: PinnedCitation | null =
    queryResult && queryResult.citations.length > 0
      ? queryResult.citations[Math.min(selectedCitationIndex, queryResult.citations.length - 1)]
      : null;

  const verdictData =
    probeVerdict && "verified" in probeVerdict ? (probeVerdict as GroundingVerdict) : null;

  return (
    <section className="space-y-6" aria-label="CiteDesk Split-Pane Evidence Dossier">
      <div
        className="rounded-lg border p-5"
        style={{ background: "var(--paper)", borderColor: "var(--line)" }}
      >
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <small>CiteDesk Policy-Provenance Pilot · ADR-010</small>
            <h1 className="mt-1 text-xl font-semibold">Split-Pane Evidence Dossier</h1>
          </div>
          {queryResult && (
            <div className="flex flex-wrap gap-2 text-xs font-mono">
              <span
                className="rounded px-2.5 py-1"
                style={{ background: "var(--tint)", color: "var(--accent)" }}
              >
                Hops: {queryResult.hops_executed}
              </span>
              <span
                className="rounded px-2.5 py-1"
                style={{ background: "var(--tint)", color: "var(--accent)" }}
              >
                {queryResult.grounding_verdict.verified
                  ? "100% SHA-256 Grounded"
                  : "Ungrounded Claim Detected"}
              </span>
              {queryResult.total_usd_millions !== null && (
                <span
                  className="rounded px-2.5 py-1 font-semibold"
                  style={{ background: "var(--tint)", color: "var(--accent)" }}
                >
                  Total: ${queryResult.total_usd_millions}M
                </span>
              )}
            </div>
          )}
        </div>
      </div>

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        {/* Left Pane: Claim-Numbered Answer & Grounding Verifier */}
        <div className="space-y-6">
          <div
            className="rounded-lg border p-5 space-y-4"
            style={{ background: "var(--paper)", borderColor: "var(--line)" }}
          >
            <div>
              <small>Left Pane · Multi-Hop Claim-Numbered Answer</small>
              <h2 className="mt-1 text-base font-semibold">Cross-Document Query</h2>
            </div>

            <div className="space-y-2">
              <label className="block text-xs font-medium" htmlFor="citedesk-question">
                Research Question
              </label>
              <textarea
                id="citedesk-question"
                rows={2}
                value={question}
                onChange={(e) => setQuestion(e.target.value)}
                className="w-full rounded border p-2.5 text-sm"
                style={{
                  background: "var(--bg)",
                  borderColor: "var(--line)",
                  color: "var(--text)",
                }}
              />
              <div className="flex flex-wrap gap-2">
                <button
                  type="button"
                  disabled={queryBusy || !question.trim()}
                  onClick={() => void runMultiHopQuery()}
                  className="rounded px-3.5 py-2 text-sm font-medium"
                  style={{ background: "var(--accent)", color: "var(--paper)" }}
                >
                  {queryBusy ? "Resolving hops…" : "Run Multi-Hop Provenance"}
                </button>
              </div>
            </div>

            {queryError && (
              <p role="alert" className="text-sm text-red-600">
                {queryError}
              </p>
            )}

            {queryResult ? (
              <div className="space-y-3" aria-live="polite">
                <p className="text-xs font-mono" style={{ color: "var(--sub)" }}>
                  Click any claim to inspect its pinned SHA-256 primary source span on the right.
                </p>
                <ol className="space-y-2">
                  {queryResult.claims.map((item) => {
                    const primaryDocId = item.citations[0]?.doc_id;
                    const matchIdx = queryResult.citations.findIndex(
                      (c) => c.doc_id === primaryDocId,
                    );
                    const isSelected = matchIdx === selectedCitationIndex;
                    return (
                      <li key={item.claim_id}>
                        <button
                          type="button"
                          onClick={() => {
                            if (matchIdx >= 0) setSelectedCitationIndex(matchIdx);
                          }}
                          className="w-full rounded border p-3 text-left text-sm transition"
                          style={{
                            background: isSelected ? "var(--tint)" : "var(--bg)",
                            borderColor: isSelected ? "var(--accent)" : "var(--line)",
                          }}
                        >
                          <span
                            className="mr-2 inline-block rounded px-1.5 py-0.5 font-mono text-xs font-semibold"
                            style={{ background: "var(--accent)", color: "var(--paper)" }}
                          >
                            [{item.claim_id}]
                          </span>
                          <span>{item.claim}</span>
                          <div
                            className="mt-1.5 flex flex-wrap gap-2 font-mono text-[11px]"
                            style={{ color: "var(--sub)" }}
                          >
                            {item.citations.map((c) => (
                              <span key={`${item.claim_id}-${c.doc_id}`}>
                                {c.doc_id} · {c.sha256.slice(0, 12)}…
                              </span>
                            ))}
                          </div>
                        </button>
                      </li>
                    );
                  })}
                </ol>
              </div>
            ) : (
              <p className="text-sm" style={{ color: "var(--sub)" }}>
                Run a multi-hop query to resolve cross-references (for example, Note 4 to Exhibit
                21.4) and pin every claim to an exact SHA-256 source span.
              </p>
            )}
          </div>

          <div
            className="rounded-lg border p-5 space-y-3"
            style={{ background: "var(--paper)", borderColor: "var(--line)" }}
          >
            <div>
              <small>0% Ungrounded Citation Gate</small>
              <h2 className="mt-1 text-base font-semibold">Claim Grounding Verifier</h2>
            </div>
            <div className="flex flex-col gap-2 sm:flex-row">
              <input
                type="text"
                aria-label="Claim to verify"
                value={probeClaim}
                onChange={(e) => setProbeClaim(e.target.value)}
                className="flex-1 rounded border px-3 py-2 text-sm"
                style={{
                  background: "var(--bg)",
                  borderColor: "var(--line)",
                  color: "var(--text)",
                }}
              />
              <button
                type="button"
                disabled={probeBusy || !probeClaim.trim()}
                onClick={() => void runGroundingCheck()}
                className="rounded border px-3.5 py-2 text-sm font-medium"
                style={{ borderColor: "var(--accent)", color: "var(--accent)" }}
              >
                {probeBusy ? "Checking…" : "Verify Claim"}
              </button>
            </div>
            {probeError && (
              <p role="alert" className="text-sm text-red-600">
                {probeError}
              </p>
            )}
            {verdictData && (
              <div
                className="rounded border p-3 text-xs font-mono space-y-1"
                style={{ background: "var(--bg)", borderColor: "var(--line)" }}
                aria-live="polite"
              >
                <p className="font-semibold">
                  Verdict: {verdictData.verified ? "VERIFIED" : "REJECTED (UNGROUNDED)"}
                </p>
                {verdictData.ungrounded_claims.map((u) => (
                  <p key={u.index} style={{ color: "var(--sub)" }}>
                    Reason: {u.reason}
                  </p>
                ))}
              </div>
            )}
          </div>
        </div>

        {/* Right Pane: Pinned SHA-256 Primary Source Span + Temporal Policy Resolver */}
        <div className="space-y-6">
          <div
            className="rounded-lg border p-5 space-y-4"
            style={{ background: "var(--paper)", borderColor: "var(--line)" }}
          >
            <div>
              <small>Right Pane · Primary Source Evidence</small>
              <h2 className="mt-1 text-base font-semibold">Pinned SHA-256 Source Span</h2>
            </div>

            {activeCitation ? (
              <div className="space-y-3">
                <div className="flex flex-wrap gap-2">
                  {queryResult?.citations.map((cite, idx) => (
                    <button
                      key={cite.doc_id}
                      type="button"
                      onClick={() => setSelectedCitationIndex(idx)}
                      className="rounded border px-2.5 py-1 font-mono text-xs"
                      style={{
                        background: idx === selectedCitationIndex ? "var(--tint)" : "var(--bg)",
                        borderColor:
                          idx === selectedCitationIndex ? "var(--accent)" : "var(--line)",
                        color: idx === selectedCitationIndex ? "var(--accent)" : "var(--text)",
                      }}
                    >
                      Hop {cite.hop} · {cite.doc_id}
                    </button>
                  ))}
                </div>

                <dl className="space-y-2 text-xs">
                  <div>
                    <dt className="font-mono uppercase" style={{ color: "var(--sub)" }}>
                      Document ID
                    </dt>
                    <dd className="font-mono font-semibold">{activeCitation.doc_id}</dd>
                  </div>
                  <div>
                    <dt className="font-mono uppercase" style={{ color: "var(--sub)" }}>
                      Pinned SHA-256 (64-char)
                    </dt>
                    <dd className="break-all font-mono">{activeCitation.sha256}</dd>
                  </div>
                </dl>

                <blockquote
                  className="rounded border-l-4 p-3 text-sm"
                  style={{
                    background: "var(--tint)",
                    borderLeftColor: "var(--accent)",
                  }}
                >
                  {activeCitation.span}
                </blockquote>

                {queryResult && queryResult.hop_trace.length > 0 && (
                  <div className="space-y-1">
                    <small>Hop Traversal Provenance</small>
                    <ul className="space-y-1 font-mono text-xs" style={{ color: "var(--sub)" }}>
                      {queryResult.hop_trace.map((step) => (
                        <li key={`${step.hop}-${step.doc_id}`}>
                          Hop {step.hop}: {step.doc_id} ({step.reason}
                          {step.reference ? ` via "${step.reference}" from ${step.from_doc_id}` : ""}
                          )
                        </li>
                      ))}
                    </ul>
                  </div>
                )}
              </div>
            ) : (
              <p className="text-sm" style={{ color: "var(--sub)" }}>
                No primary source selected yet. Execute a multi-hop query on the left to inspect
                exact verbatim spans and SHA-256 digests.
              </p>
            )}
          </div>

          <div
            className="rounded-lg border p-5 space-y-4"
            style={{ background: "var(--paper)", borderColor: "var(--line)" }}
          >
            <div>
              <small>VaultOps Cross-Product Bridge · Temporal Policy Resolver</small>
              <h2 className="mt-1 text-base font-semibold">Governing Policy As-Of Case Date</h2>
            </div>

            <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
              <div>
                <label className="block text-xs font-medium" htmlFor="citedesk-topic">
                  Policy Topic
                </label>
                <input
                  id="citedesk-topic"
                  type="text"
                  value={policyTopic}
                  onChange={(e) => setPolicyTopic(e.target.value)}
                  className="mt-1 w-full rounded border px-2.5 py-1.5 text-sm"
                  style={{
                    background: "var(--bg)",
                    borderColor: "var(--line)",
                    color: "var(--text)",
                  }}
                />
              </div>
              <div>
                <label className="block text-xs font-medium" htmlFor="citedesk-case-id">
                  VaultOps Case ID
                </label>
                <input
                  id="citedesk-case-id"
                  type="text"
                  value={caseId}
                  onChange={(e) => setCaseId(e.target.value)}
                  className="mt-1 w-full rounded border px-2.5 py-1.5 text-sm"
                  style={{
                    background: "var(--bg)",
                    borderColor: "var(--line)",
                    color: "var(--text)",
                  }}
                />
              </div>
            </div>

            <div>
              <label className="block text-xs font-medium" htmlFor="citedesk-as-of">
                Case Timestamp (ISO-8601 UTC)
              </label>
              <input
                id="citedesk-as-of"
                type="text"
                value={asOf}
                onChange={(e) => setAsOf(e.target.value)}
                className="mt-1 w-full rounded border px-2.5 py-1.5 font-mono text-sm"
                style={{
                  background: "var(--bg)",
                  borderColor: "var(--line)",
                  color: "var(--text)",
                }}
              />
            </div>

            <div className="flex flex-wrap gap-2">
              <button
                type="button"
                disabled={policyBusy}
                onClick={() => void runPolicyResolve()}
                className="rounded px-3.5 py-2 text-sm font-medium"
                style={{ background: "var(--accent)", color: "var(--paper)" }}
              >
                {policyBusy ? "Resolving…" : "Resolve Governing Policy"}
              </button>
              <button
                type="button"
                disabled={policyBusy}
                onClick={() => void runPolicyResolve("2026-05-15T12:00:00Z")}
                className="rounded border px-3 py-2 text-xs font-mono"
                style={{ borderColor: "var(--line)" }}
              >
                May 15, 2026 (H1)
              </button>
              <button
                type="button"
                disabled={policyBusy}
                onClick={() => void runPolicyResolve("2026-08-15T12:00:00Z")}
                className="rounded border px-3 py-2 text-xs font-mono"
                style={{ borderColor: "var(--line)" }}
              >
                Aug 15, 2026 (H2)
              </button>
            </div>

            {policyError && (
              <p role="alert" className="text-sm text-red-600">
                {policyError}
              </p>
            )}

            {policyResult && (
              <div
                className="rounded border p-3.5 space-y-2 text-xs"
                style={{ background: "var(--bg)", borderColor: "var(--line)" }}
                aria-live="polite"
              >
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <span className="font-mono font-semibold text-sm">{policyResult.doc_id}</span>
                  <span
                    className="rounded px-2 py-0.5 font-mono"
                    style={{ background: "var(--tint)", color: "var(--accent)" }}
                  >
                    Active @ {policyResult.as_of}
                  </span>
                </div>
                <p className="text-sm">{policyResult.text}</p>
                <p className="font-mono" style={{ color: "var(--sub)" }}>
                  Effective: {policyResult.effective_from ?? "unbounded"} →{" "}
                  {policyResult.effective_until ?? "unbounded"}
                </p>
                <p className="break-all font-mono" style={{ color: "var(--sub)" }}>
                  SHA-256: {policyResult.sha256}
                </p>
              </div>
            )}
          </div>
        </div>
      </div>
    </section>
  );
}
