import { useState } from "react";
import { CheckpointComparison } from "./CheckpointComparison";
import { RoutingRelease } from "./RoutingRelease";
import "./shadow.css";
import {
  DecisionForm,
  ShadowAudit,
  decisionLabel,
  routingLabel,
  type DecisionFields,
  type AuditEntry,
} from "./ShadowAudit";

type Evidence = {
  merchant_id: string;
  charge_id: string | null;
  claim_id: string | null;
  currency: string;
  amount_minor: number | null;
  updated_at: string;
  status: string;
};
export type Ticket = Evidence & {
  ticket_id: string;
  summary: string;
  promise: string;
};
export type Refund = Evidence & { refund_id: string };
type Outcome = "agreed" | "wrong" | "needs_review";
type Case = {
  case_id: string;
  evidence_hash: string;
  revision: number;
  latest_decision: AuditEntry | null;
  queue_state: "review" | "matched" | "reviewed";
  merchant_id: string;
  charge_id: string | null;
  disposition: "review" | "matched";
  assessment: { outcome: Outcome; detail: string };
  reasons: string[];
  tickets: Ticket[];
  refunds: Refund[];
};
interface Report {
  tickets_source: string;
  billing_source: string;
  tickets_as_of: string;
  billing_as_of: string;
  review_count: number;
  scorecard: Record<Outcome, number> & {
    scored: number;
    total: number;
    routing_metrics: {
      macro_mcc: number;
      macro_accuracy: number;
      constant_predictions: boolean;
      per_family: { review: { insufficient_support: boolean } };
    } | null;
  };
  cases: Case[];
}

export function amount(row: Evidence) {
  if (row.amount_minor === null) return "Amount unspecified";
  const money = new Intl.NumberFormat(undefined, {
    style: "currency",
    currency: row.currency,
    currencyDisplay: "code",
  });
  const precision = money.resolvedOptions().maximumFractionDigits ?? 2;
  return money.format(row.amount_minor / 10 ** precision);
}

export async function readFile(file: File) {
  if (file.size > 4 * 1024 * 1024)
    throw new Error(file.name + " exceeds the 4 MiB import limit.");
  try {
    return JSON.parse(await file.text());
  } catch {
    throw new Error(file.name + " must contain a JSON export.");
  }
}

function CaseEvidence({
  operator,
  item,
  scoring,
  busy,
  save,
}: {
  item: Case;
  scoring: boolean;
  operator?: string;
  busy: boolean;
  save: (item: Case, fields: DecisionFields) => Promise<boolean>;
}) {
  const [history, setHistory] = useState(false);
  return (
    <details className="shadow-case">
      <summary>
        <b>{item.charge_id || item.tickets[0].ticket_id}</b> ·{" "}
        {item.merchant_id}
        {scoring && (
          <span>
            <strong>{item.assessment.detail}</strong> VaultOps:{" "}
            {routingLabel(item.disposition)}
          </span>
        )}
        <span>
          {item.reasons[0] ||
            "Closed support promise matches successful provider refunds."}
        </span>
      </summary>
      {item.reasons.length > 0 && (
        <>
          <h3>Reconciliation findings</h3>
          <ul>
            {item.reasons.map((reason) => (
              <li key={reason}>{reason}</li>
            ))}
          </ul>
        </>
      )}
      <div className="shadow-columns">
        <section>
          <h3>Support tickets</h3>
          {item.tickets.length === 0 && <p>No linked ticket in this export.</p>}
          {item.tickets.map((t) => (
            <article key={t.ticket_id}>
              <b>
                {t.ticket_id} · {t.status}
              </b>
              <p>{t.summary}</p>
              <p>
                {t.promise.replaceAll("_", " ")} · {amount(t)} · Claim{" "}
                {t.claim_id || "unknown"}
              </p>
              <time>{t.updated_at}</time>
            </article>
          ))}
        </section>
        <section>
          <h3>Billing records</h3>
          {item.refunds.length === 0 && <p>No linked refund in this export.</p>}
          {item.refunds.map((r) => (
            <article key={r.refund_id}>
              <b>
                {r.refund_id} · {r.status}
              </b>
              <p>
                {amount(r)} · Claim {r.claim_id || "unknown"}
              </p>
              <time>{r.updated_at}</time>
            </article>
          ))}
        </section>
      </div>
      {item.latest_decision && (
        <aside>
          <b>
            {decisionLabel(item.latest_decision.decision)} ·{" "}
            {item.latest_decision.operator}
          </b>
          <p>{item.latest_decision.reason}</p>
          {item.latest_decision.expected_disposition && (
            <p>
              Operator assessment:{" "}
              {routingLabel(item.latest_decision.expected_disposition)}
            </p>
          )}
          {item.latest_decision.evidence_hash !== item.evidence_hash && (
            <p>The evidence has changed since this decision.</p>
          )}
          <button onClick={() => setHistory(!history)}>
            {history ? "Hide case history" : "Show case history"}
          </button>
          {history && (
            <ShadowAudit caseId={item.case_id} version={item.revision} />
          )}
        </aside>
      )}
      <DecisionForm
        operatorName={operator}
        current={
          item.latest_decision?.evidence_hash === item.evidence_hash
            ? item.latest_decision
            : undefined
        }
        busy={busy}
        save={(fields) => save(item, fields)}
      />
    </details>
  );
}

export function ShadowPilot({
  tenant,
  operator,
  model,
  initialTrainingRun,
  releaseManager,
}: {
  tenant: string;
  operator?: string;
  model: string;
  initialTrainingRun?: string;
  releaseManager: boolean;
}) {
  const [tickets, setTickets] = useState<File | null>(null),
    [billing, setBilling] = useState<File | null>(null);
  const [report, setReport] = useState<Report | null>(null),
    [busy, setBusy] = useState(false),
    [error, setError] = useState("");
  const [snapshots, setSnapshots] = useState<{
    tickets: unknown;
    billing: unknown;
  } | null>(null);
  const [audit, setAudit] = useState(false),
    [auditVersion, setAuditVersion] = useState(0),
    [notice, setNotice] = useState("");
  const [view, setView] = useState<Case["queue_state"]>("review"),
    [sample, setSample] = useState(false);
  const [scoring, setScoring] = useState(false);
  const [outcome, setOutcome] = useState<Outcome>("needs_review");
  async function run(demo: boolean) {
    setBusy(true);
    setError("");
    setReport(null);
    setNotice("");
    setSnapshots(null);
    setView("review");
    try {
      const exports = demo
        ? await Promise.all(
            ["tickets", "billing"].map(async (name) => {
              const response = await fetch("/shadow/" + name + ".json");
              if (!response.ok)
                throw new Error("Could not load sample exports.");
              return { ...(await response.json()), tenant_id: tenant };
            }),
          )
        : await Promise.all([readFile(tickets!), readFile(billing!)]);
      const response = await fetch("/v1/vaultops/shadow/reconcile", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ tickets: exports[0], billing: exports[1] }),
      });
      const result = await response.json();
      if (!response.ok) {
        const detail = result.detail;
        throw new Error(
          Array.isArray(detail)
            ? detail
                .slice(0, 3)
                .map((e) => e.loc.slice(1).join(".") + " — " + e.msg)
                .join("; ")
            : String(detail || "Reconciliation failed."),
        );
      }
      setSample(demo);
      setSnapshots({ tickets: exports[0], billing: exports[1] });
      setReport(result);
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setBusy(false);
    }
  }
  async function save(item: Case, fields: DecisionFields) {
    if (!snapshots || busy) return false;
    setBusy(true);
    setError("");
    setNotice("");
    try {
      const response = await fetch(
        "/v1/vaultops/shadow/cases/" + item.case_id + "/decisions",
        {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            ...fields,
            snapshots,
            evidence_hash: item.evidence_hash,
            expected_revision: item.revision,
          }),
        },
      );
      const result = await response.json();
      if (response.ok || response.status === 409) {
        const refresh = await fetch("/v1/vaultops/shadow/reconcile", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(snapshots),
        });
        if (!refresh.ok)
          throw new Error(
            "Queue refresh failed. Reconcile the exports to check the latest decision.",
          );
        setReport(await refresh.json());
        setAuditVersion((n) => n + 1);
      }
      if (!response.ok)
        throw new Error(
          typeof result.detail === "string"
            ? result.detail
            : "Decision could not be recorded.",
        );
      setNotice(
        decisionLabel(result.decision) +
          " recorded for " +
          (item.charge_id || item.tickets[0].ticket_id) +
          ".",
      );
      return true;
    } catch (e) {
      setError((e as Error).message);
      return false;
    } finally {
      setBusy(false);
    }
  }
  const visibleCases =
    report?.cases.filter((c) =>
      scoring ? c.assessment.outcome === outcome : c.queue_state === view,
    ) ?? [];
  const score = report?.scorecard;
  const caseLabels = Object.fromEntries((report?.cases ?? []).map(c => [
    c.case_id, c.merchant_id + " / " + (c.charge_id || c.tickets[0].ticket_id),
  ]));
  return (
    <div className="shadow">
      <section className="card">
        <small>Read-only pilot</small>
        <h2>Refund reconciliation</h2>
        <p>
          Compare redacted support and billing snapshots. Results describe the
          supplied exports. Reviewing a case leaves both source systems
          unchanged.
        </p>
        <div className="shadow-columns">
          {(["tickets", "billing"] as const).map((name) => (
            <div key={name}>
              <label>
                {name === "tickets" ? "Support tickets" : "Billing records"}{" "}
                (JSON)
                <input
                  type="file"
                  accept=".json,application/json"
                  disabled={busy}
                  onChange={(e) => {
                    (name === "tickets" ? setTickets : setBilling)(
                      e.target.files?.[0] || null,
                    );
                    setReport(null);
                    setError("");
                  }}
                />
              </label>
              <a href={"/shadow/" + name + ".json"} download>
                Download {name} example
              </a>
            </div>
          ))}
        </div>
        <div className="actions">
          <button
            className="primary"
            disabled={busy || !tickets || !billing}
            onClick={() => run(false)}
          >
            Reconcile exports
          </button>
          <button disabled={busy} onClick={() => run(true)}>
            Try sample exports
          </button>
          <button onClick={() => setAudit(!audit)}>
            {audit ? "Hide audit trail" : "View audit trail"}
          </button>
        </div>
        {busy && <p role="status">Reconciling snapshots…</p>}
        {error && <p role="alert">{error}</p>}
        {notice && <p role="status">{notice}</p>}
      </section>
      {audit && (
        <section className="card">
          <ShadowAudit key={auditVersion} version={auditVersion} />
        </section>
      )}
      {report && (
        <section className="card shadow-results">
          <small>{sample ? "Sample results" : "Import results"}</small>
          <div className="shadow-switch" role="group" aria-label="Pilot view">
            <button aria-pressed={!scoring} onClick={() => setScoring(false)}>
              Decision queue
            </button>
            <button aria-pressed={scoring} onClick={() => setScoring(true)}>
              Pilot scorecard
            </button>
          </div>
          <h2>{scoring ? "Pilot scorecard" : "Decision queue"}</h2>
          <p>
            {report.tickets_source} · {report.tickets_as_of}
            <br />
            {report.billing_source} · {report.billing_as_of}
          </p>
          {scoring && score ? (
            <>
              <p>
                <strong>
                  {score.scored} of {score.total} cases scored
                </strong>{" "}
                against the latest operator assessment for this evidence.
              </p>
              {score.routing_metrics && (
                <p>
                  Agreement {Math.round((100 * score.agreed) / score.scored)}% (
                  {score.agreed}/{score.scored}){" · "}Routing MCC{" "}
                  {score.routing_metrics.macro_mcc.toFixed(2)}{" · "}
                  Routing accuracy {Math.round(score.routing_metrics.macro_accuracy * 100)}%
                  {score.routing_metrics.per_family.review.insufficient_support &&
                    " · Only one adjudicated routing class observed"}
                  {score.routing_metrics.constant_predictions &&
                    " · Router prediction was constant across cases"}
                </p>
              )}
              <p>
                Probability calibration: not measured. The current router emits a discrete
                review/match decision without a confidence score.
              </p>
              <div
                className="shadow-switch"
                role="group"
                aria-label="Scorecard results"
              >
                {(["agreed", "wrong", "needs_review"] as const).map((key) => (
                  <button
                    key={key}
                    aria-pressed={outcome === key}
                    onClick={() => setOutcome(key)}
                  >
                    {
                      {
                        agreed: "Agreed",
                        wrong: "Wrong",
                        needs_review: "Needs assessment",
                      }[key]
                    }{" "}
                    ({score[key]})
                  </button>
                ))}
              </div>
            </>
          ) : (
            <div className="shadow-switch">
              {(["review", "reviewed", "matched"] as const).map((tab) => (
                <button
                  key={tab}
                  aria-pressed={view === tab}
                  onClick={() => setView(tab)}
                >
                  {tab === "review"
                    ? "Needs decision"
                    : tab === "reviewed"
                      ? "Reviewed"
                      : "Matched"}{" "}
                  ({report.cases.filter((c) => c.queue_state === tab).length})
                </button>
              ))}
            </div>
          )}
          {visibleCases.map((c) => (
            <CaseEvidence
              operator={operator}
              key={c.case_id}
              scoring={scoring}
              item={c}
              busy={busy}
              save={save}
            />
          ))}
          {!visibleCases.length && (
            <p>
              {scoring
                ? "No cases in this scorecard group."
                : view === "review"
                  ? "No cases need a decision in these snapshots."
                  : view === "reviewed"
                    ? "No completed reviews for this evidence."
                    : "No cases matched in these snapshots."}
            </p>
          )}
          {scoring && snapshots && (
            <CheckpointComparison
              key={"comparison-" + auditVersion}
              tenant={tenant}
              model={model}
              snapshots={snapshots}
              initialRun={initialTrainingRun}
              labels={caseLabels}
            />
          )}
          {snapshots && (
            <RoutingRelease key={"release-" + auditVersion} manager={releaseManager} snapshots={snapshots} labels={caseLabels} />
          )}
        </section>
      )}
    </div>
  );
}
