import { useCallback, useEffect, useState } from "react";
import { api } from "./types";

type FaultMode =
  | "none"
  | "timeout_after_commit"
  | "stale_readback"
  | "out_of_order_webhook"
  | "duplicate_ticket_race";

type ChaosScenario =
  | "timeout_and_duplicate_ticket"
  | "cumulative_cap_guard"
  | "stale_readback_contradiction"
  | "out_of_order_webhook"
  | "expired_mandate";

interface IntentItem {
  intent_id: string;
  idempotency_key: string;
  tenant_id: string;
  merchant_id: string;
  charge_id: string;
  claim_id: string;
  amount_cents: number;
  currency: string;
  cap_cents: number;
  expires_at: string;
  approver: string;
  ticket_ids: string[];
  status: string;
  cumulative_prior_refunds_cents: number;
  provider_refund_id: string | null;
  provider_status: string | null;
  webhook_status: string | null;
  reason: string | null;
  duplicate_ticket?: boolean;
  updated_at: string;
}

interface QueueSummary {
  total: number;
  confirmed: number;
  pending_reconciliation: number;
  needs_operator_reconciliation: number;
  blocked: number;
  failed: number;
  provider_totals_by_charge: Record<string, number>;
  fault_mode: string;
}

function formatMoney(cents: number, currency = "usd") {
  return `${currency.toUpperCase()} $${(cents / 100).toFixed(2)}`;
}

export function WriteRecovery({ tenant = "demo" }: { tenant?: string }) {
  const [intents, setIntents] = useState<IntentItem[]>([]);
  const [summary, setSummary] = useState<QueueSummary | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");

  const [chargeId, setChargeId] = useState("ch_live_101");
  const [claimId, setClaimId] = useState("claim_101");
  const [ticketId, setTicketId] = useState("t_101");
  const [amountCents, setAmountCents] = useState(2500);
  const [capCents, setCapCents] = useState(5000);
  const [approver, setApprover] = useState("Alex");
  const [faultMode, setFaultMode] = useState<FaultMode>("none");

  const refresh = useCallback(async () => {
    try {
      const data = await api("vaultops/writes/intents");
      setIntents(data.intents ?? []);
      setSummary(data.summary ?? null);
    } catch (e) {
      setError((e as Error).message);
    }
  }, []);

  useEffect(() => {
    void refresh();
  }, [refresh]);

  async function executeRefund() {
    setBusy(true);
    setError("");
    setNotice("");
    try {
      const res = await api("vaultops/writes/execute", {
        tenant_id: tenant,
        merchant_id: "m_1",
        charge_id: chargeId.trim(),
        claim_id: claimId.trim(),
        ticket_id: ticketId.trim(),
        amount_cents: Number(amountCents),
        currency: "usd",
        cap_cents: Number(capCents),
        approver: approver.trim() || "Alex",
        fault_mode: faultMode,
      });
      setNotice(
        `Intent ${res.intent.intent_id} -> ${res.intent.status.replaceAll("_", " ")} ` +
          `(provider total on ${res.intent.charge_id}: ${formatMoney(res.provider_total_refunded_cents, res.intent.currency)})`,
      );
      await refresh();
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setBusy(false);
    }
  }

  async function runChaos(scenario: ChaosScenario) {
    setBusy(true);
    setError("");
    setNotice("");
    try {
      const res = await api("vaultops/writes/chaos", { scenario });
      setNotice(
        `Chaos scenario "${scenario.replaceAll("_", " ")}" finished · ` +
          `total refunded ${formatMoney(res.total_refunded_cents)} · ` +
          `invariant ${res.zero_double_refund_verified ? "VERIFIED" : "FAILED"}`,
      );
      await refresh();
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setBusy(false);
    }
  }

  async function reconcile(
    intentId: string,
    opts: { webhook_status?: "succeeded" | "failed" | "pending"; operator_resolution?: "confirm" | "cancel" },
  ) {
    setBusy(true);
    setError("");
    setNotice("");
    try {
      const res = await api(`vaultops/writes/intents/${intentId}/reconcile`, opts);
      setNotice(`Reconciled ${intentId} -> ${res.intent.status.replaceAll("_", " ")}`);
      await refresh();
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setBusy(false);
    }
  }

  async function resetQueue() {
    setBusy(true);
    setError("");
    setNotice("");
    try {
      await api("vaultops/writes/reset", {});
      setNotice("Cleared write-recovery queue and chaos provider state.");
      await refresh();
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <section className="shadow" aria-label="VaultOps Live Write and Chaos Recovery Queue">
      <div className="card">
        <div className="section-title">
          <div>
            <small>ADR-008 · Supervised Live Writes</small>
            <h2>Live Write &amp; Chaos Recovery Queue</h2>
          </div>
          <div className="actions">
            <button disabled={busy} onClick={() => void refresh()}>
              Refresh
            </button>
            <button disabled={busy} onClick={() => void resetQueue()}>
              Reset queue
            </button>
          </div>
        </div>
        <p>
          Every refund commits one durable idempotency key before calling the provider. Timeouts transition to
          pending reconciliation; contradictory webhooks stay open for operator resolution.
        </p>

        {summary && (
          <div className="telemetry-summary" aria-live="polite">
            <strong>Queue Summary:</strong> {summary.total} intents · {summary.confirmed} confirmed ·{" "}
            {summary.pending_reconciliation} pending reconciliation · {summary.needs_operator_reconciliation} needs
            operator · {summary.blocked} blocked
          </div>
        )}

        <div className="actions">
          <button
            className="primary"
            disabled={busy}
            onClick={() => void runChaos("timeout_and_duplicate_ticket")}
          >
            Simulate timeout + duplicate ticket
          </button>
          <button disabled={busy} onClick={() => void runChaos("cumulative_cap_guard")}>
            Simulate cumulative cap guard
          </button>
          <button disabled={busy} onClick={() => void runChaos("stale_readback_contradiction")}>
            Simulate stale readback contradiction
          </button>
          <button disabled={busy} onClick={() => void runChaos("out_of_order_webhook")}>
            Simulate out-of-order webhook
          </button>
          <button disabled={busy} onClick={() => void runChaos("expired_mandate")}>
            Simulate expired mandate
          </button>
        </div>

        {notice && (
          <p className="verdict" aria-live="polite">
            {notice}
          </p>
        )}
        {error && <p role="alert">{error}</p>}
      </div>

      <div className="card input-card">
        <h3>Execute Supervised Refund</h3>
        <div className="shadow-columns">
          <label>
            Charge ID
            <input value={chargeId} onChange={(e) => setChargeId(e.target.value)} />
          </label>
          <label>
            Claim ID
            <input value={claimId} onChange={(e) => setClaimId(e.target.value)} />
          </label>
          <label>
            Ticket ID
            <input value={ticketId} onChange={(e) => setTicketId(e.target.value)} />
          </label>
          <label>
            Amount (cents)
            <input
              type="number"
              min={1}
              value={amountCents}
              onChange={(e) => setAmountCents(Number(e.target.value))}
            />
          </label>
          <label>
            Cumulative Cap (cents)
            <input
              type="number"
              min={1}
              value={capCents}
              onChange={(e) => setCapCents(Number(e.target.value))}
            />
          </label>
          <label>
            Approver
            <input value={approver} onChange={(e) => setApprover(e.target.value)} />
          </label>
          <label>
            Chaos Fault Mode
            <select value={faultMode} onChange={(e) => setFaultMode(e.target.value as FaultMode)}>
              <option value="none">none (normal commit)</option>
              <option value="timeout_after_commit">timeout_after_commit</option>
              <option value="stale_readback">stale_readback</option>
              <option value="out_of_order_webhook">out_of_order_webhook</option>
              <option value="duplicate_ticket_race">duplicate_ticket_race</option>
            </select>
          </label>
        </div>
        <div className="actions">
          <button className="primary" disabled={busy} onClick={() => void executeRefund()}>
            {busy ? "Working…" : "Execute supervised refund"}
          </button>
        </div>
      </div>

      <div className="card">
        <h3>Durable Intent Ledger ({intents.length})</h3>
        {intents.length === 0 ? (
          <p>No write intents yet. Trigger a chaos scenario or execute a supervised refund above.</p>
        ) : (
          intents.map((item) => (
            <div key={item.intent_id} className="shadow-case">
              <div className="trace-head">
                <strong>
                  {item.intent_id} · {item.charge_id} / {item.claim_id} ·{" "}
                  {formatMoney(item.amount_cents, item.currency)}
                </strong>
                <span className="verdict">{item.status.replaceAll("_", " ")}</span>
              </div>
              <p>
                <small>
                  Key: {item.idempotency_key} · Tickets: {item.ticket_ids.join(", ")} · Approver:{" "}
                  {item.approver} · Provider: {item.provider_status ?? "none"} · Webhook:{" "}
                  {item.webhook_status ?? "none"}
                </small>
              </p>
              {item.reason && <p>{item.reason}</p>}
              <div className="actions">
                {(item.status === "pending_reconciliation" ||
                  item.status === "needs_operator_reconciliation") && (
                  <>
                    <button disabled={busy} onClick={() => void reconcile(item.intent_id, {})}>
                      Reconcile (authoritative readback)
                    </button>
                    <button
                      disabled={busy}
                      onClick={() => void reconcile(item.intent_id, { webhook_status: "succeeded" })}
                    >
                      Reconcile + webhook (succeeded)
                    </button>
                    <button
                      disabled={busy}
                      onClick={() => void reconcile(item.intent_id, { webhook_status: "failed" })}
                    >
                      Reconcile + webhook (failed)
                    </button>
                  </>
                )}
                {item.status === "needs_operator_reconciliation" && (
                  <>
                    <button
                      className="primary"
                      disabled={busy}
                      onClick={() => void reconcile(item.intent_id, { operator_resolution: "confirm" })}
                    >
                      Operator confirm
                    </button>
                    <button
                      disabled={busy}
                      onClick={() => void reconcile(item.intent_id, { operator_resolution: "cancel" })}
                    >
                      Operator cancel
                    </button>
                  </>
                )}
              </div>
            </div>
          ))
        )}
      </div>
    </section>
  );
}
