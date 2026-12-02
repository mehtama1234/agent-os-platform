import { useState } from "react";
import "./shadow.css";

type Evidence = {
  merchant_id: string;
  charge_id: string | null;
  claim_id: string | null;
  currency: string;
  amount_minor: number | null;
  updated_at: string;
  status: string;
};
type Ticket = Evidence & {
  ticket_id: string;
  summary: string;
  promise: string;
};
type Refund = Evidence & { refund_id: string };
type Case = {
  merchant_id: string;
  charge_id: string | null;
  disposition: "review" | "matched";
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
  cases: Case[];
}

function amount(row: Evidence) {
  if (row.amount_minor === null) return "Amount unspecified";
  const money = new Intl.NumberFormat(undefined, {
    style: "currency",
    currency: row.currency,
    currencyDisplay: "code",
  });
  const precision = money.resolvedOptions().maximumFractionDigits ?? 2;
  return money.format(row.amount_minor / 10 ** precision);
}

async function readFile(file: File) {
  if (file.size > 4 * 1024 * 1024)
    throw new Error(file.name + " exceeds the 4 MiB import limit.");
  try {
    return JSON.parse(await file.text());
  } catch {
    throw new Error(file.name + " must contain a JSON export.");
  }
}

function CaseEvidence({ item }: { item: Case }) {
  return (
    <details className="shadow-case">
      <summary>
        <b>{item.charge_id || item.tickets[0].ticket_id}</b> ·{" "}
        {item.merchant_id}
        <span>
          {item.reasons[0] ||
            "Closed support promise matches successful provider refunds."}
        </span>
      </summary>
      {item.reasons.length > 0 && (
        <>
          <h3>Decision needed</h3>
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
    </details>
  );
}

export function ShadowPilot({ tenant }: { tenant: string }) {
  const [tickets, setTickets] = useState<File | null>(null),
    [billing, setBilling] = useState<File | null>(null);
  const [report, setReport] = useState<Report | null>(null),
    [busy, setBusy] = useState(false),
    [error, setError] = useState("");
  const [view, setView] = useState<"review" | "matched">("review"),
    [sample, setSample] = useState(false);
  async function run(demo: boolean) {
    setBusy(true);
    setError("");
    setReport(null);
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
      setReport(result);
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setBusy(false);
    }
  }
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
        </div>
        {busy && <p role="status">Reconciling snapshots…</p>}
        {error && <p role="alert">{error}</p>}
      </section>
      {report && (
        <section className="card shadow-results">
          <small>{sample ? "Sample results" : "Import results"}</small>
          <h2>Decision queue</h2>
          <p>
            {report.tickets_source} · {report.tickets_as_of}
            <br />
            {report.billing_source} · {report.billing_as_of}
          </p>
          <div className="shadow-switch">
            {(["review", "matched"] as const).map((tab) => (
              <button
                key={tab}
                aria-pressed={view === tab}
                onClick={() => setView(tab)}
              >
                {tab === "review" ? "Needs decision" : "Matched"} (
                {tab === "review"
                  ? report.review_count
                  : report.cases.length - report.review_count}
                )
              </button>
            ))}
          </div>
          {report.cases
            .filter((c) => c.disposition === view)
            .map((c) => (
              <CaseEvidence
                key={JSON.stringify([
                  c.merchant_id,
                  c.charge_id,
                  c.tickets[0]?.ticket_id,
                ])}
                item={c}
              />
            ))}
          {!report.cases.some((c) => c.disposition === view) && (
            <p>
              {view === "review"
                ? "No cases need a decision in these snapshots."
                : "No cases matched in these snapshots."}
            </p>
          )}
        </section>
      )}
    </div>
  );
}
