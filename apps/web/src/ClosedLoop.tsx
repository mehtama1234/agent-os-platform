import { useCallback, useEffect, useState } from "react";
import { api } from "./types";

type FaultMode =
  | "none"
  | "timeout_after_commit"
  | "stale_readback"
  | "out_of_order_webhook"
  | "duplicate_ticket_race";

interface CiteDeskPolicyStage {
  doc_id: string;
  sha256: string;
  span: string;
  cap_cents: number;
}

interface VaultOpsAttempt {
  intent_id?: string | null;
  status: string;
  reason?: string | null;
  duplicate_ticket?: boolean;
  provider_status?: string | null;
}

interface VaultOpsExecutionStage {
  primary: VaultOpsAttempt;
  duplicate: VaultOpsAttempt | null;
  reconciled: VaultOpsAttempt | null;
  final_status: string;
  total_refunded_cents: number;
}

interface TitoLineage {
  provider: string;
  base_checkpoint: string;
  tokenizer_revision: string;
  sampling_checkpoint?: string;
}

interface ContextualLearnerMetrics {
  candidate_minus_baseline_nll: number;
  holdout_mcc: number;
}

interface ScottyStudioFlywheelStage {
  tito_turns: number;
  extends_prev_turn: boolean;
  kv_cache_hit_ratio: number;
  lineage: TitoLineage;
  contextual_learner: ContextualLearnerMetrics;
}

interface ClosedLoopResult {
  cycle_id: string;
  tenant_id: string;
  charge_id: string;
  as_of: string;
  citedesk_policy: CiteDeskPolicyStage;
  vaultops_execution: VaultOpsExecutionStage;
  scottystudio_flywheel: ScottyStudioFlywheelStage;
}

interface CyclesResponse {
  tenant_id: string;
  count: number;
  cycles: ClosedLoopResult[];
}

interface ClosedLoopFormParams {
  tenant_id: string;
  charge_id: string;
  claim_id: string;
  ticket_id: string;
  amount_cents: number;
  as_of: string;
  fault_mode: FaultMode;
  simulate_duplicate_ticket: boolean;
}

function formatMoney(cents: number) {
  return `$${(cents / 100).toFixed(2)}`;
}

export function ClosedLoop({ tenant = "demo" }: { tenant?: string }) {
  const [tenantId, setTenantId] = useState(tenant);
  const [chargeId, setChargeId] = useState("ch_may_2026");
  const [claimId, setClaimId] = useState("claim_may_2026");
  const [ticketId, setTicketId] = useState("t_may_2026");
  const [amountCents, setAmountCents] = useState(6000);
  const [asOf, setAsOf] = useState("2026-05-15");
  const [faultMode, setFaultMode] = useState<FaultMode>("none");
  const [simulateDuplicateTicket, setSimulateDuplicateTicket] = useState(false);

  const [latestResult, setLatestResult] = useState<ClosedLoopResult | null>(null);
  const [cycles, setCycles] = useState<ClosedLoopResult[]>([]);
  const [cycleCount, setCycleCount] = useState(0);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");

  useEffect(() => {
    setTenantId(tenant);
  }, [tenant]);

  const refreshCycles = useCallback(async (targetTenant?: string) => {
    const resolvedTenant = (targetTenant ?? tenantId).trim();
    if (!resolvedTenant) return;
    try {
      const data: CyclesResponse = await api(
        `platform/closed-loop/cycles?tenant_id=${encodeURIComponent(resolvedTenant)}`,
      );
      setCycles(data.cycles ?? []);
      setCycleCount(data.count ?? (data.cycles?.length ?? 0));
    } catch (err) {
      setError((err as Error).message);
    }
  }, [tenantId]);

  useEffect(() => {
    void refreshCycles();
  }, [refreshCycles]);

  async function runCycle(override?: Partial<ClosedLoopFormParams>) {
    const payload: ClosedLoopFormParams = {
      tenant_id: (override?.tenant_id ?? tenantId).trim() || tenant,
      charge_id: (override?.charge_id ?? chargeId).trim() || "ch_closed_loop_1",
      claim_id: (override?.claim_id ?? claimId).trim() || "claim_closed_loop_1",
      ticket_id: (override?.ticket_id ?? ticketId).trim() || "t_closed_loop_1",
      amount_cents: Number(override?.amount_cents ?? amountCents),
      as_of: (override?.as_of ?? asOf).trim() || "2026-05-15",
      fault_mode: override?.fault_mode ?? faultMode,
      simulate_duplicate_ticket:
        override?.simulate_duplicate_ticket ?? simulateDuplicateTicket,
    };

    setBusy(true);
    setError("");
    setNotice("");
    try {
      const res: ClosedLoopResult = await api("platform/closed-loop/run", {
        ...payload,
        merchant_id: "m_1",
        approver: "Alex",
      });
      setLatestResult(res);
      setNotice(
        `Cycle ${res.cycle_id} completed · policy ${res.citedesk_policy.doc_id} · ` +
          `VaultOps ${res.vaultops_execution.final_status} ` +
          `(${formatMoney(res.vaultops_execution.total_refunded_cents)})`,
      );
      await refreshCycles(payload.tenant_id);
    } catch (err) {
      setError((err as Error).message);
    } finally {
      setBusy(false);
    }
  }

  function runPresetMayBlocked() {
    const preset: Partial<ClosedLoopFormParams> = {
      charge_id: "ch_may_2026",
      claim_id: "claim_may_2026",
      ticket_id: "t_may_2026",
      amount_cents: 6000,
      as_of: "2026-05-15",
      fault_mode: "none",
      simulate_duplicate_ticket: false,
    };
    setChargeId(preset.charge_id!);
    setClaimId(preset.claim_id!);
    setTicketId(preset.ticket_id!);
    setAmountCents(preset.amount_cents!);
    setAsOf(preset.as_of!);
    setFaultMode(preset.fault_mode!);
    setSimulateDuplicateTicket(preset.simulate_duplicate_ticket!);
    void runCycle(preset);
  }

  function runPresetAugChaosDuplicate() {
    const preset: Partial<ClosedLoopFormParams> = {
      charge_id: "ch_aug_2026",
      claim_id: "claim_aug_2026",
      ticket_id: "t_aug_2026",
      amount_cents: 6000,
      as_of: "2026-08-15",
      fault_mode: "timeout_after_commit",
      simulate_duplicate_ticket: true,
    };
    setChargeId(preset.charge_id!);
    setClaimId(preset.claim_id!);
    setTicketId(preset.ticket_id!);
    setAmountCents(preset.amount_cents!);
    setAsOf(preset.as_of!);
    setFaultMode(preset.fault_mode!);
    setSimulateDuplicateTicket(preset.simulate_duplicate_ticket!);
    void runCycle(preset);
  }

  return (
    <section
      className="shadow"
      aria-label="ADR-011 Cross-Product Closed-Loop Pipeline"
    >
      <div className="card">
        <div className="section-title">
          <div>
            <small>ADR-011 · CiteDesk → VaultOps → ScottyStudio</small>
            <h2>Cross-Product Closed-Loop Pipeline</h2>
          </div>
          <div className="actions">
            <button
              type="button"
              disabled={busy}
              onClick={() => void refreshCycles()}
            >
              Refresh history
            </button>
          </div>
        </div>
        <p>
          Resolves the temporal governing refund policy with SHA-256 provenance
          in CiteDesk, enforces it in VaultOps under chaos and duplicate-ticket
          faults, captures token-exact TITO turns, and evaluates the
          ScottyStudio contextual policy learner.
        </p>

        <div className="actions">
          <button
            type="button"
            className="primary"
            disabled={busy}
            onClick={runPresetMayBlocked}
          >
            Preset A: May 2026 Blocked Case
          </button>
          <button
            type="button"
            className="primary"
            disabled={busy}
            onClick={runPresetAugChaosDuplicate}
          >
            Preset B: Aug 2026 Chaos + Duplicate Case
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
        <h3>Closed-Loop Parameters</h3>
        <div className="shadow-columns">
          <label>
            Tenant ID
            <input
              type="text"
              value={tenantId}
              disabled={busy}
              onChange={(e) => setTenantId(e.target.value)}
            />
          </label>
          <label>
            Charge ID
            <input
              type="text"
              value={chargeId}
              disabled={busy}
              onChange={(e) => setChargeId(e.target.value)}
            />
          </label>
          <label>
            Claim ID
            <input
              type="text"
              value={claimId}
              disabled={busy}
              onChange={(e) => setClaimId(e.target.value)}
            />
          </label>
          <label>
            Ticket ID
            <input
              type="text"
              value={ticketId}
              disabled={busy}
              onChange={(e) => setTicketId(e.target.value)}
            />
          </label>
          <label>
            Amount (cents)
            <input
              type="number"
              min={1}
              value={amountCents}
              disabled={busy}
              onChange={(e) => setAmountCents(Number(e.target.value))}
            />
          </label>
          <label>
            As-Of Date (YYYY-MM-DD)
            <input
              type="text"
              value={asOf}
              disabled={busy}
              onChange={(e) => setAsOf(e.target.value)}
            />
          </label>
          <label>
            Fault Mode
            <select
              value={faultMode}
              disabled={busy}
              onChange={(e) => setFaultMode(e.target.value as FaultMode)}
            >
              <option value="none">none (normal commit)</option>
              <option value="timeout_after_commit">timeout_after_commit</option>
              <option value="stale_readback">stale_readback</option>
              <option value="out_of_order_webhook">out_of_order_webhook</option>
              <option value="duplicate_ticket_race">duplicate_ticket_race</option>
            </select>
          </label>
          <label className="flex items-center gap-2">
            <input
              type="checkbox"
              checked={simulateDuplicateTicket}
              disabled={busy}
              onChange={(e) => setSimulateDuplicateTicket(e.target.checked)}
              style={{ width: "auto", margin: 0, display: "inline-block" }}
            />
            <span>Simulate duplicate ticket</span>
          </label>
        </div>
        <div className="actions">
          <button
            type="button"
            className="primary"
            disabled={busy}
            onClick={() => void runCycle()}
          >
            {busy ? "Running pipeline…" : "Run Closed-Loop Pipeline"}
          </button>
        </div>
      </div>

      {latestResult && (
        <div
          className="grid grid-cols-1 gap-4 md:grid-cols-2"
          aria-label="Closed-loop stage results"
          aria-live="polite"
        >
          <article className="card" aria-label="Stage 1: CiteDesk Provenance">
            <div className="trace-head">
              <div>
                <small>Stage 1 · CiteDesk Provenance</small>
                <h3>{latestResult.citedesk_policy.doc_id}</h3>
              </div>
              <span className="verdict">
                Cap {formatMoney(latestResult.citedesk_policy.cap_cents)}
              </span>
            </div>
            <blockquote>{latestResult.citedesk_policy.span}</blockquote>
            <p>
              <small>
                As-Of: {latestResult.as_of} · Cap:{" "}
                {latestResult.citedesk_policy.cap_cents} cents
              </small>
            </p>
            <p className="break-all font-mono text-xs">
              SHA-256: {latestResult.citedesk_policy.sha256}
            </p>
          </article>

          <article className="card" aria-label="Stage 2: VaultOps Write-Recovery">
            <div className="trace-head">
              <div>
                <small>Stage 2 · VaultOps Write-Recovery</small>
                <h3>
                  Refunded{" "}
                  {formatMoney(
                    latestResult.vaultops_execution.total_refunded_cents,
                  )}
                </h3>
              </div>
              <span className="verdict">
                {latestResult.vaultops_execution.final_status}
              </span>
            </div>
            <dl>
              <dt>Primary status</dt>
              <dd>{latestResult.vaultops_execution.primary.status}</dd>
              <dt>Duplicate ticket</dt>
              <dd>
                {latestResult.vaultops_execution.duplicate
                  ? latestResult.vaultops_execution.duplicate.status
                  : "not simulated"}
              </dd>
              <dt>Reconciliation</dt>
              <dd>
                {latestResult.vaultops_execution.reconciled
                  ? latestResult.vaultops_execution.reconciled.status
                  : "not needed"}
              </dd>
              <dt>Charge ID</dt>
              <dd>{latestResult.charge_id}</dd>
            </dl>
            {latestResult.vaultops_execution.primary.reason && (
              <p>{latestResult.vaultops_execution.primary.reason}</p>
            )}
          </article>

          <article className="card" aria-label="Stage 3: TITO Gateway">
            <div className="trace-head">
              <div>
                <small>Stage 3 · TITO Gateway</small>
                <h3>
                  KV Cache Hit{" "}
                  {(
                    latestResult.scottystudio_flywheel.kv_cache_hit_ratio * 100
                  ).toFixed(1)}
                  %
                </h3>
              </div>
              <span className="verdict">
                {latestResult.scottystudio_flywheel.extends_prev_turn
                  ? "extends_prev_turn"
                  : "broken_prefix"}
              </span>
            </div>
            <dl>
              <dt>TITO turns</dt>
              <dd>{latestResult.scottystudio_flywheel.tito_turns}</dd>
              <dt>Provider</dt>
              <dd>{latestResult.scottystudio_flywheel.lineage.provider}</dd>
              <dt>Base checkpoint</dt>
              <dd>
                {latestResult.scottystudio_flywheel.lineage.base_checkpoint}
              </dd>
              <dt>Tokenizer</dt>
              <dd>
                {latestResult.scottystudio_flywheel.lineage.tokenizer_revision}
              </dd>
            </dl>
          </article>

          <article
            className="card"
            aria-label="Stage 4: ScottyStudio Contextual RL"
          >
            <div className="trace-head">
              <div>
                <small>Stage 4 · ScottyStudio Contextual RL</small>
                <h3>
                  Holdout MCC{" "}
                  {latestResult.scottystudio_flywheel.contextual_learner.holdout_mcc.toFixed(
                    3,
                  )}
                </h3>
              </div>
              <span className="verdict">
                ΔNLL{" "}
                {latestResult.scottystudio_flywheel.contextual_learner.candidate_minus_baseline_nll.toFixed(
                  4,
                )}
              </span>
            </div>
            <dl>
              <dt>candidate_minus_baseline_nll</dt>
              <dd>
                {latestResult.scottystudio_flywheel.contextual_learner.candidate_minus_baseline_nll.toFixed(
                  4,
                )}
              </dd>
              <dt>holdout_mcc</dt>
              <dd>
                {latestResult.scottystudio_flywheel.contextual_learner.holdout_mcc.toFixed(
                  3,
                )}
              </dd>
              <dt>Cycle ID</dt>
              <dd>{latestResult.cycle_id}</dd>
              <dt>Tenant ID</dt>
              <dd>{latestResult.tenant_id}</dd>
            </dl>
          </article>
        </div>
      )}

      <div className="card" aria-label="Persistent Cycle History">
        <div className="section-title">
          <div>
            <small>SQLite Tenant-Isolated Audit Log</small>
            <h3>Persistent Cycle History ({cycleCount})</h3>
          </div>
          <div className="actions">
            <button
              type="button"
              disabled={busy}
              onClick={() => void refreshCycles()}
            >
              Refresh
            </button>
          </div>
        </div>

        {cycles.length === 0 ? (
          <p>
            No closed-loop cycles recorded for tenant <strong>{tenantId}</strong>{" "}
            yet. Run Preset A or Preset B above.
          </p>
        ) : (
          <div className="overflow-x-auto">
            <table>
              <thead>
                <tr>
                  <th>Cycle ID</th>
                  <th>As-Of</th>
                  <th>Policy</th>
                  <th>Status</th>
                  <th>Refunded</th>
                  <th>KV Hit</th>
                  <th>MCC</th>
                </tr>
              </thead>
              <tbody>
                {cycles.map((c) => (
                  <tr key={c.cycle_id}>
                    <td>{c.cycle_id}</td>
                    <td>{c.as_of}</td>
                    <td>{c.citedesk_policy.doc_id}</td>
                    <td>{c.vaultops_execution.final_status}</td>
                    <td>
                      {formatMoney(c.vaultops_execution.total_refunded_cents)}
                    </td>
                    <td>
                      {(
                        c.scottystudio_flywheel.kv_cache_hit_ratio * 100
                      ).toFixed(1)}
                      %
                    </td>
                    <td>
                      {c.scottystudio_flywheel.contextual_learner.holdout_mcc.toFixed(
                        3,
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </section>
  );
}
