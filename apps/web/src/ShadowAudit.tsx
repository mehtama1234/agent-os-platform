import { useEffect, useState } from "react";

export interface AuditEntry {
  case_id: string;
  revision: number;
  merchant_id: string;
  charge_id: string | null;
  recorded_at: string;
  operator: string;
  operator_source: "self_reported" | "credential";
  reason: string;
  decision: "review_complete" | "follow_up";
  expected_disposition?: "review" | "matched" | "uncertain";
  vaultops_disposition?: "review" | "matched";
  evidence_hash: string;
  flags: string[];
  ticket_ids: string[];
  refund_ids: string[];
  tickets_source: string;
  billing_source: string;
  tickets_as_of: string;
  billing_as_of: string;
}
export type DecisionFields = Pick<
  AuditEntry,
  "decision" | "operator" | "reason" | "expected_disposition"
>;
export const routingLabel = (
  value: NonNullable<AuditEntry["expected_disposition"]>,
) =>
  ({
    review: "Review needed",
    matched: "Matched",
    uncertain: "More evidence needed",
  })[value];
export const decisionLabel = (value: AuditEntry["decision"]) =>
  value === "review_complete" ? "Review complete" : "Follow-up required";

export function DecisionForm({
  operatorName,
  current,
  busy,
  save,
}: {
  busy: boolean;
  operatorName?: string;
  current?: AuditEntry;
  save: (fields: DecisionFields) => Promise<boolean>;
}) {
  const [decision, setDecision] = useState<DecisionFields["decision"]>(
    current?.decision ?? "follow_up",
  );
  const [assessment, setAssessment] = useState<
    NonNullable<AuditEntry["expected_disposition"]>
  >(current?.expected_disposition ?? "uncertain");
  const [operator, setOperator] = useState(operatorName || ""),
    [reason, setReason] = useState("");
  return (
    <form
      onSubmit={async (e) => {
        e.preventDefault();
        if (
          await save({
            decision,
            expected_disposition: assessment,
            operator: operator.trim(),
            reason: reason.trim(),
          })
        )
          setReason("");
      }}
    >
      <h3>Operator decision</h3>
      <label>
        How should VaultOps have routed this case?
        <select
          value={assessment}
          onChange={(e) => setAssessment(e.target.value as typeof assessment)}
        >
          <option value="uncertain">More evidence needed</option>
          <option value="review">Flag for review</option>
          <option value="matched">Mark as matched</option>
        </select>
      </label>
      <label>
        Decision
        <select
          aria-label="Decision"
          value={decision}
          onChange={(e) =>
            setDecision(e.target.value as DecisionFields["decision"])
          }
        >
          <option value="follow_up">Keep in queue for follow-up</option>
          <option value="review_complete">Mark review complete</option>
        </select>
      </label>
      <label>
        Operator name
        <input
          value={operator}
          readOnly={!!operatorName}
          maxLength={160}
          required
          onChange={(e) => setOperator(e.target.value)}
        />
      </label>
      <label>
        Reason
        <textarea
          required
          value={reason}
          maxLength={2000}
          onChange={(e) => setReason(e.target.value)}
        />
      </label>
      <button
        className="primary"
        disabled={busy || !operator.trim() || !reason.trim()}
      >
        Record decision
      </button>
    </form>
  );
}

export function ShadowAudit({
  caseId,
  version,
}: {
  caseId?: string;
  version: number;
}) {
  const [entries, setEntries] = useState<AuditEntry[]>([]),
    [next, setNext] = useState<number | null>(null);
  const [before, setBefore] = useState<number | null>(null),
    [error, setError] = useState(""),
    [loading, setLoading] = useState(true);
  useEffect(() => {
    const controller = new AbortController();
    const params = new URLSearchParams();
    if (caseId) params.set("case_id", caseId);
    if (before) params.set("before", String(before));
    setLoading(true);
    setError("");
    (async () => {
      const r = await fetch("/v1/vaultops/shadow/audit?" + params, {
        signal: controller.signal,
      });
      if (!r.ok) throw new Error("Could not load decision history.");
      const data = await r.json();
      if (!controller.signal.aborted) {
        setEntries(data.entries);
        setNext(data.next_before);
        setLoading(false);
      }
    })().catch((e) => {
      if (!controller.signal.aborted) {
        setError(e.message);
        setLoading(false);
      }
    });
    return () => controller.abort();
  }, [caseId, before, version]);
  return (
    <section aria-label="Decision history">
      <h3>Decision history</h3>
      {loading ? (
        <p>Loading history…</p>
      ) : error ? (
        <p role="alert">{error}</p>
      ) : (
        <>
          {!entries.length && <p>No recorded decisions.</p>}
          {entries.map((e) => (
            <article key={e.case_id + ":" + e.revision}>
              <b>
                {decisionLabel(e.decision)} · {e.merchant_id} /{" "}
                {e.charge_id || e.ticket_ids[0]}
              </b>
              <p>{e.reason}</p>
              {e.expected_disposition && e.vaultops_disposition && (
                <p>
                  VaultOps: {routingLabel(e.vaultops_disposition)} · Operator:{" "}
                  {routingLabel(e.expected_disposition)}
                </p>
              )}
              <p>
                {e.operator} (
                {e.operator_source === "credential"
                  ? "authenticated"
                  : "self-reported"}
                ) · <time>{e.recorded_at}</time> · Revision {e.revision}
              </p>
              <details>
                <summary>Evidence at decision</summary>
                <p>
                  {e.tickets_source} · {e.tickets_as_of} ·{" "}
                  {e.ticket_ids.join(", ") || "No tickets"}
                </p>
                <p>
                  {e.billing_source} · {e.billing_as_of} ·{" "}
                  {e.refund_ids.join(", ") || "No refunds"}
                </p>
                <ul>
                  {e.flags.map((f) => (
                    <li key={f}>{f}</li>
                  ))}
                </ul>
                <code>{e.evidence_hash}</code>
              </details>
            </article>
          ))}
          {before && (
            <button onClick={() => setBefore(null)}>Newest entries</button>
          )}
          {next && (
            <button onClick={() => setBefore(next)}>Older entries</button>
          )}
        </>
      )}
    </section>
  );
}
