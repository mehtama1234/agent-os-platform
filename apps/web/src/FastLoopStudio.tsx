import { useCallback, useEffect, useState } from "react";
import { api } from "./types";

interface FastLoopPatch {
  patch_id: string;
  tenant_id: string;
  product: string;
  failure_family: string;
  base_model: string;
  status: string;
  promoted: boolean;
  delta_mcc: number;
  regressions: string[];
  reason: string | null;
  rule_text?: string;
  pruned_on_model?: string | null;
  created_at?: string;
}

interface PruningRow {
  patch_id: string;
  product: string;
  failure_family: string;
  marginal_lift: number;
  decision: string;
  reason: string | null;
}

interface PruningReport {
  tenant_id: string;
  upgraded_model: string;
  min_marginal_lift: number;
  pruned_count: number;
  kept_count: number;
  rows: PruningRow[];
}

interface GepaEvolutionResult {
  candidate_id: string;
  scenario: string;
  admitted: boolean;
  on_pareto_frontier: boolean;
  pass_at_k: number;
  pass_power_k: number;
  blocking_reasons: string[];
  external_m5_acceptance: string;
}

function normalizePatch(raw: Record<string, unknown>): FastLoopPatch {
  const nested = (raw.patch as Record<string, unknown> | undefined) ?? {};
  const merged = { ...nested, ...raw };
  const statusRaw = merged.status ? String(merged.status) : "";
  const promoted =
    typeof merged.promoted === "boolean"
      ? merged.promoted
      : typeof merged.promote === "boolean"
        ? merged.promote
        : statusRaw === "promoted" || statusRaw === "active" || statusRaw === "kept";
  const status = statusRaw || (promoted ? "promoted" : "rejected");
  const regressions = Array.isArray(merged.regressions)
    ? merged.regressions.map(String)
    : typeof merged.regressions === "number" && merged.regressions > 0
      ? [`${merged.regressions} held-out regression(s)`]
      : [];
  const deltaMcc =
    merged.delta_mcc != null
      ? Number(merged.delta_mcc)
      : merged.candidate_mcc != null && merged.baseline_mcc != null
        ? Number(merged.candidate_mcc) - Number(merged.baseline_mcc)
        : Number(merged.marginal_lift ?? 0);

  return {
    patch_id: String(merged.patch_id ?? merged.id ?? ""),
    tenant_id: String(merged.tenant_id ?? ""),
    product: String(merged.product ?? ""),
    failure_family: String(merged.failure_family ?? ""),
    base_model: String(merged.base_model ?? merged.promoted_on_model ?? "model-v1"),
    status,
    promoted,
    delta_mcc: deltaMcc,
    regressions,
    reason:
      merged.decision_reason != null
        ? String(merged.decision_reason)
        : merged.reason != null
          ? String(merged.reason)
          : null,
    rule_text:
      merged.skill_rule != null
        ? String(merged.skill_rule)
        : merged.rule_text != null
          ? String(merged.rule_text)
          : merged.patch_text != null
            ? String(merged.patch_text)
            : undefined,
    pruned_on_model:
      merged.pruned_on_model != null ? String(merged.pruned_on_model) : null,
    created_at: merged.created_at ? String(merged.created_at) : undefined,
  };
}

function normalizePruningReport(raw: Record<string, unknown>): PruningReport {
  const rawRows = (
    (Array.isArray(raw.results) && raw.results) ||
    (Array.isArray(raw.ablations) && raw.ablations) ||
    (Array.isArray(raw.decisions) && raw.decisions) ||
    (Array.isArray(raw.evaluated) && raw.evaluated) ||
    (Array.isArray(raw.patches) && raw.patches) ||
    []
  ) as Record<string, unknown>[];

  const rows: PruningRow[] = rawRows.map((r) => {
    const decisionRaw = String(
      r.action ?? r.decision ?? r.status ?? (r.pruned ? "pruned" : "kept"),
    );
    return {
      patch_id: String(r.patch_id ?? r.id ?? ""),
      product: String(r.product ?? ""),
      failure_family: String(r.failure_family ?? ""),
      marginal_lift: Number(r.marginal_lift ?? r.delta_mcc ?? 0),
      decision: decisionRaw,
      reason: r.reason != null ? String(r.reason) : null,
    };
  });

  const prunedCount =
    typeof raw.pruned_count === "number"
      ? raw.pruned_count
      : rows.filter((r) => r.decision === "pruned").length;
  const keptCount =
    typeof raw.kept_count === "number"
      ? raw.kept_count
      : rows.filter((r) => r.decision === "kept" || r.decision === "active").length;

  return {
    tenant_id: String(raw.tenant_id ?? ""),
    upgraded_model: String(raw.upgraded_model ?? "model-v2"),
    min_marginal_lift: Number(raw.min_marginal_lift ?? 0.02),
    pruned_count: prunedCount,
    kept_count: keptCount,
    rows,
  };
}

function normalizeGepaResult(
  raw: Record<string, unknown>,
  fallbackScenario: string,
): GepaEvolutionResult {
  const gate =
    (raw.promotion_gate as Record<string, unknown> | undefined) ?? {};
  const blockingRaw = Array.isArray(raw.blocking_reasons)
    ? raw.blocking_reasons
    : Array.isArray(gate.blocking_reasons)
      ? gate.blocking_reasons
      : [];
  const admitted =
    typeof raw.admitted === "boolean"
      ? raw.admitted
      : typeof gate.promotion_allowed === "boolean"
        ? gate.promotion_allowed
        : false;
  const passAtK = Number(raw.pass_at_k ?? gate.pass_at_k ?? 0);
  const passPowerK = Number(raw.pass_power_k ?? gate.pass_power_k ?? 0);

  return {
    candidate_id: String(raw.candidate_id ?? gate.candidate_id ?? fallbackScenario),
    scenario: String(raw.scenario ?? fallbackScenario),
    admitted,
    on_pareto_frontier: Boolean(raw.on_pareto_frontier),
    pass_at_k: Number.isFinite(passAtK) ? passAtK : 0,
    pass_power_k: Number.isFinite(passPowerK) ? passPowerK : 0,
    blocking_reasons: blockingRaw.map(String),
    external_m5_acceptance: String(
      raw.external_m5_acceptance ??
        gate.external_m5_acceptance ??
        "not_established",
    ),
  };
}

function formatDelta(val: number): string {
  const sign = val > 0 ? "+" : "";
  return `${sign}${val.toFixed(4)}`;
}

export function FastLoopStudio({ tenant = "demo" }: { tenant?: string }) {
  const [latestProposal, setLatestProposal] = useState<FastLoopPatch | null>(null);
  const [pruningReport, setPruningReport] = useState<PruningReport | null>(null);
  const [gepaResult, setGepaResult] = useState<GepaEvolutionResult | null>(null);
  const [patches, setPatches] = useState<FastLoopPatch[]>([]);
  const [patchCount, setPatchCount] = useState<number>(0);
  const [busy, setBusy] = useState<boolean>(false);
  const [error, setError] = useState<string>("");
  const [notice, setNotice] = useState<string>("");

  const refreshPatches = useCallback(
    async (targetTenant?: string) => {
      const resolvedTenant = (targetTenant ?? tenant).trim() || "demo";
      try {
        const data = await api(
          `flywheel/fast-loop/patches?tenant_id=${encodeURIComponent(resolvedTenant)}`,
        );
        const rawList: Record<string, unknown>[] = Array.isArray(data)
          ? data
          : (data.patches ?? []);
        const normalized = rawList.map(normalizePatch);
        setPatches(normalized);
        setPatchCount(
          typeof data?.count === "number" ? data.count : normalized.length,
        );
      } catch (err) {
        setError((err as Error).message);
      }
    },
    [tenant],
  );

  useEffect(() => {
    void refreshPatches(tenant);
  }, [refreshPatches, tenant]);

  async function proposePatch(
    product: string,
    failureFamily: string,
    baseModel: string,
    label: string,
  ) {
    setBusy(true);
    setError("");
    setNotice("");
    try {
      const raw = await api("flywheel/fast-loop/propose", {
        tenant_id: tenant,
        product,
        failure_family: failureFamily,
        base_model: baseModel,
      });
      const result = normalizePatch(raw as Record<string, unknown>);
      setLatestProposal(result);
      setNotice(
        `${label}: ${result.status} (ΔMCC ${formatDelta(result.delta_mcc)})`,
      );
      await refreshPatches(tenant);
    } catch (err) {
      setError((err as Error).message);
    } finally {
      setBusy(false);
    }
  }

  async function runModelUpgradePruning() {
    setBusy(true);
    setError("");
    setNotice("");
    try {
      const raw = await api("flywheel/fast-loop/prune", {
        tenant_id: tenant,
        upgraded_model: "model-v2",
        min_marginal_lift: 0.02,
      });
      const report = normalizePruningReport(raw as Record<string, unknown>);
      setPruningReport(report);
      setNotice(
        `Model-upgrade pruning on ${report.upgraded_model}: ` +
          `${report.pruned_count} pruned, ${report.kept_count} kept.`,
      );
      await refreshPatches(tenant);
    } catch (err) {
      setError((err as Error).message);
    } finally {
      setBusy(false);
    }
  }

  async function runGepaEvolution(
    scenario: "passing_candidate" | "low_pass_power_k",
  ) {
    setBusy(true);
    setError("");
    setNotice("");
    try {
      const raw = await api("flywheel/fast-loop/evolve", {
        tenant_id: tenant,
        scenario,
      });
      const result = normalizeGepaResult(
        raw as Record<string, unknown>,
        scenario,
      );
      setGepaResult(result);
      setNotice(
        `GEPA Pareto Evolution (${scenario}): ${result.admitted ? "admitted" : "blocked"} ` +
          `(pass@k=${result.pass_at_k.toFixed(3)}, pass^k=${result.pass_power_k.toFixed(3)})`,
      );
    } catch (err) {
      setError((err as Error).message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <section className="shadow" aria-label="Fast-Loop Harness Studio">
      <div className="card">
        <div className="section-title">
          <div>
            <small>ADR-015 · Fast-Loop Harness Optimizer &amp; Bitter-Lesson Pruning</small>
            <h2>Fast-Loop Harness Optimizer &amp; Model-Upgrade Pruning</h2>
          </div>
          <div className="actions">
            <button
              type="button"
              disabled={busy}
              onClick={() => void refreshPatches(tenant)}
            >
              Refresh registry
            </button>
          </div>
        </div>
        <p>
          Proposes targeted harness rules against held-out Macro-MCC regression
          gates, rejects harmful bypasses, and prunes redundant scaffolds when
          upgrading to a stronger base model ({tenant}).
        </p>

        <div className="actions">
          <button
            type="button"
            className="primary"
            disabled={busy}
            onClick={() =>
              void proposePatch(
                "forgeproof",
                "falsy_zero_coercion",
                "model-v1",
                "Falsy-Zero Rule",
              )
            }
          >
            Propose: Falsy-Zero Rule (ForgeProof)
          </button>
          <button
            type="button"
            className="primary"
            disabled={busy}
            onClick={() =>
              void proposePatch(
                "vaultops",
                "stale_policy_cap",
                "model-v1",
                "Stale-Policy Rule",
              )
            }
          >
            Propose: Stale-Policy Rule (VaultOps)
          </button>
          <button
            type="button"
            disabled={busy}
            onClick={() =>
              void proposePatch(
                "citedesk",
                "rubber_stamp_bypass",
                "model-v1",
                "Harmful Bypass",
              )
            }
          >
            Propose: Harmful Bypass (Regression Gate)
          </button>
          <button
            type="button"
            disabled={busy}
            onClick={() => void runModelUpgradePruning()}
          >
            Run Model-Upgrade Pruning (model-v2)
          </button>
          <button
            type="button"
            className="primary"
            disabled={busy}
            onClick={() => void runGepaEvolution("passing_candidate")}
          >
            Run GEPA Pareto Evolution (Pass^k Gate)
          </button>
          <button
            type="button"
            disabled={busy}
            onClick={() => void runGepaEvolution("low_pass_power_k")}
          >
            Test Pass^k Gate Rejection
          </button>
        </div>

        {notice && (
          <p className="verdict" aria-live="polite">
            {notice}
          </p>
        )}
        {error && <p role="alert">{error}</p>}
      </div>

      {gepaResult && (
        <article
          className="card"
          aria-label="GEPA Pareto Evolution Result"
          aria-live="polite"
        >
          <div className="trace-head">
            <div>
              <small>
                ADR-253 / ADR-258 · GEPA Pareto Evolution ({gepaResult.scenario})
              </small>
              <h3 className="break-all">{gepaResult.candidate_id}</h3>
            </div>
            <span className="verdict">
              {gepaResult.admitted ? "admitted" : "blocked"}
            </span>
          </div>

          <dl>
            <dt>pass@k</dt>
            <dd className="font-mono text-xs">
              {gepaResult.pass_at_k.toFixed(3)}
            </dd>
            <dt>pass^k</dt>
            <dd className="font-mono text-xs">
              {gepaResult.pass_power_k.toFixed(3)}
            </dd>
            <dt>on_pareto_frontier</dt>
            <dd className="font-mono text-xs">
              {String(gepaResult.on_pareto_frontier)}
            </dd>
            <dt>blocking_reasons</dt>
            <dd className="font-mono text-xs">
              {gepaResult.blocking_reasons.length > 0
                ? gepaResult.blocking_reasons.join(", ")
                : "none"}
            </dd>
          </dl>

          <p className="font-mono text-xs" style={{ marginTop: "0.5rem" }}>
            external_m5_acceptance: {gepaResult.external_m5_acceptance}
          </p>
        </article>
      )}

      {latestProposal && (
        <article
          className="card"
          aria-label="Fast-Loop Gate Result"
          aria-live="polite"
        >
          <div className="trace-head">
            <div>
              <small>
                Latest Proposal Gate · {latestProposal.product} /{" "}
                {latestProposal.failure_family}
              </small>
              <h3>{latestProposal.patch_id || latestProposal.failure_family}</h3>
            </div>
            <span className="verdict">
              {latestProposal.promoted ? "promoted" : "rejected"}
            </span>
          </div>

          <dl>
            <dt>Status</dt>
            <dd>{latestProposal.status}</dd>
            <dt>Base model</dt>
            <dd>{latestProposal.base_model}</dd>
            <dt>Δ Macro-MCC</dt>
            <dd>{formatDelta(latestProposal.delta_mcc)}</dd>
            <dt>Regressions</dt>
            <dd>
              {latestProposal.regressions.length > 0
                ? latestProposal.regressions.join(", ")
                : "none"}
            </dd>
          </dl>

          {latestProposal.rule_text && <blockquote>{latestProposal.rule_text}</blockquote>}
          {latestProposal.reason && <p>{latestProposal.reason}</p>}
        </article>
      )}

      {pruningReport && (
        <article
          className="card"
          aria-label="Model-Upgrade Pruning Report"
          aria-live="polite"
        >
          <div className="trace-head">
            <div>
              <small>
                Model-Upgrade Ablation · {pruningReport.upgraded_model}
              </small>
              <h3>
                Pruning Report ({pruningReport.pruned_count} pruned ·{" "}
                {pruningReport.kept_count} kept)
              </h3>
            </div>
            <span className="verdict">
              min lift {pruningReport.min_marginal_lift.toFixed(2)}
            </span>
          </div>

          {pruningReport.rows.length === 0 ? (
            <p>No active patches were available to ablate.</p>
          ) : (
            <div className="overflow-x-auto">
              <table>
                <thead>
                  <tr>
                    <th>Patch ID</th>
                    <th>Product</th>
                    <th>Failure Family</th>
                    <th>Marginal Lift</th>
                    <th>Decision</th>
                    <th>Reason</th>
                  </tr>
                </thead>
                <tbody>
                  {pruningReport.rows.map((row, idx) => (
                    <tr key={row.patch_id || `${row.failure_family}-${idx}`}>
                      <td>{row.patch_id || `patch-${idx + 1}`}</td>
                      <td>{row.product}</td>
                      <td>{row.failure_family}</td>
                      <td>{formatDelta(row.marginal_lift)}</td>
                      <td>
                        <span className="verdict">{row.decision}</span>
                      </td>
                      <td>{row.reason || "—"}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </article>
      )}

      <div className="card" aria-label="Harness Patch Registry">
        <div className="section-title">
          <div>
            <small>Tenant-Isolated Fast-Loop Patch Ledger</small>
            <h3>Harness Patch Registry ({patchCount})</h3>
          </div>
          <div className="actions">
            <button
              type="button"
              disabled={busy}
              onClick={() => void refreshPatches(tenant)}
            >
              Refresh
            </button>
          </div>
        </div>

        {patches.length === 0 ? (
          <p>
            No harness patches recorded for tenant <strong>{tenant}</strong>{" "}
            yet. Propose a rule above.
          </p>
        ) : (
          <div className="overflow-x-auto">
            <table>
              <thead>
                <tr>
                  <th>Patch ID</th>
                  <th>Product</th>
                  <th>Failure Family</th>
                  <th>Base Model</th>
                  <th>Status</th>
                  <th>ΔMCC</th>
                  <th>Regressions</th>
                </tr>
              </thead>
              <tbody>
                {patches.map((p, idx) => (
                  <tr key={p.patch_id || `${p.failure_family}-${idx}`}>
                    <td>{p.patch_id || `patch-${idx + 1}`}</td>
                    <td>{p.product}</td>
                    <td>{p.failure_family}</td>
                    <td>{p.base_model}</td>
                    <td>
                      <span className="verdict">{p.status}</span>
                    </td>
                    <td>{formatDelta(p.delta_mcc)}</td>
                    <td>
                      {p.regressions.length > 0 ? p.regressions.join(", ") : "none"}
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
