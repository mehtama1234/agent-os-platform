import { useCallback, useEffect, useState } from "react";
import { Button } from "./signal-desk-ui/src/components/Button";
import { api } from "./types";

type StopControl = {
  disabled: boolean;
  updated_at: string | null;
  updated_by: string | null;
  reason: string | null;
  in_flight_requests_may_finish?: boolean;
  events?: { event_id: string; disabled: boolean; created_at: string; actor: string; reason: string }[];
};
type OperationsSnapshot = {
  window_minutes: number;
  request_count: number;
  server_error_count: number;
  server_error_rate: number;
  mean_duration_ms: number;
  max_duration_ms: number;
  last_observed_minute: number | null;
  tickets_import_age_seconds: number | null;
  billing_import_age_seconds: number | null;
  import_age_seconds: number | null;
  review_queue_depth: number | null;
  oldest_review_age_seconds: number | null;
  operational_snapshot_at: string | null;
  alert_evaluation: { state: "unconfigured" | "ok" | "firing"; violations: { metric: string; observed: number | null; threshold: number }[] };
  alert_delivery: { configured: boolean; state: string; pending_events: number; last_delivery: string; last_error_code: string | null };
};

async function putControl(path: string, disabled: boolean, reason: string): Promise<StopControl> {
  const response = await fetch(`/v1/${path}`, {
    method: "PUT",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ disabled, reason }),
  });
  const body = await response.json();
  if (!response.ok) throw new Error(body.detail || "Could not update control");
  return body;
}

function timeAgo(seconds: number | null) {
  if (seconds === null) return "No import snapshot";
  if (seconds < 60) return `${seconds}s ago`;
  if (seconds < 3600) return `${Math.floor(seconds / 60)}m ago`;
  return `${Math.floor(seconds / 3600)}h ${Math.floor((seconds % 3600) / 60)}m ago`;
}

function Metric({ label, value, detail }: { label: string; value: string; detail?: string }) {
  return <article className="ops-metric"><small>{label}</small><strong>{value}</strong>{detail && <span>{detail}</span>}</article>;
}

function StopControlCard({
  title,
  path,
  control,
  manager,
  operator,
  busy,
  save,
  run,
}: {
  title: string;
  path: string;
  control: StopControl | null;
  manager: boolean;
  operator?: string;
  busy: boolean;
  save: (control: StopControl) => void;
  run: (operation: () => Promise<StopControl>, saved: (control: StopControl) => void) => void;
}) {
  const [reason, setReason] = useState("");
  if (!control) return <section className="card ops-control"><h2>{title}</h2><p>Control state is unavailable.</p></section>;
  const shouldDisable = !control.disabled;
  const buttonLabel = control.disabled ? "Resume" : "Stop";
  const allowed = shouldDisable || manager;
  return <section className="card ops-control">
    <div className="ops-control-heading"><div><small>Tenant control</small><h2>{title}</h2></div><strong className={control.disabled ? "ops-badge ops-stopped" : "ops-badge ops-enabled"}>{control.disabled ? "Stopped" : "Running"}</strong></div>
    <p>{control.updated_at ? `Last changed by ${control.updated_by || "unknown"} at ${control.updated_at}.` : "No previous change is recorded; backend reports the default state."}</p>
    {control.reason && <p>Recorded reason: {control.reason}</p>}
    {control.in_flight_requests_may_finish && <p role="note">Stopping blocks new writes; requests already in flight may finish.</p>}
    <label>Change reason<textarea maxLength={512} value={reason} onChange={(event) => setReason(event.target.value)} placeholder={control.disabled ? "Reason to resume" : "Reason to stop"} /></label>
    <Button variant={shouldDisable ? "secondary" : "primary"} disabled={busy || !reason.trim() || !operator || !allowed} onClick={() => run(() => putControl(path, shouldDisable, reason.trim()), (next) => { save(next); setReason(""); })}>{buttonLabel} {title.toLowerCase()}</Button>
    {!operator && <p role="note">A named operator credential is required to change this control.</p>}
    {!shouldDisable && !manager && <p role="note">Only a configured release operator can resume this control.</p>}
  </section>;
}

export function PlatformOperations({
  operator,
  releaseManager,
}: {
  operator?: string;
  releaseManager: boolean;
}) {
  const [windowMinutes, setWindowMinutes] = useState(60);
  const [slo, setSlo] = useState<OperationsSnapshot | null>(null);
  const [learning, setLearning] = useState<StopControl | null>(null);
  const [writes, setWrites] = useState<StopControl | null>(null);
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");

  const refresh = useCallback(async () => {
    setLoading(true); setError("");
    try {
      const [snapshot, learningControl, writeControl] = await Promise.all([
        api(`platform/slo?window_minutes=${windowMinutes}`),
        api("rl/kill-switch"),
        api("vaultops/writes/kill-switch"),
      ]);
      setSlo(snapshot); setLearning(learningControl); setWrites(writeControl);
    } catch (cause) { setError(cause instanceof Error ? cause.message : "Could not load operational state"); }
    finally { setLoading(false); }
  }, [windowMinutes]);

  useEffect(() => { void refresh(); }, [refresh]);

  async function changeControl(operation: () => Promise<StopControl>, saved: (control: StopControl) => void) {
    setBusy(true); setError(""); setNotice("");
    try { const control = await operation(); saved(control); setNotice("Control updated by the backend."); }
    catch (cause) { setError(cause instanceof Error ? cause.message : "Control update failed"); }
    finally { setBusy(false); }
  }

  return <section className="ops-page" aria-labelledby="operations-title">
    <div className="heading"><div><small>Live tenant telemetry · durable stop controls</small><h1 id="operations-title">Platform operations</h1></div>
      <label className="ops-window">SLO window<select value={windowMinutes} onChange={(event) => setWindowMinutes(Number(event.target.value))}><option value={15}>15 minutes</option><option value={60}>60 minutes</option><option value={360}>6 hours</option><option value={1440}>24 hours</option></select></label>
      <Button variant="secondary" size="sm" disabled={loading} onClick={() => void refresh()}>Refresh</Button>
    </div>
    <p className="ops-boundary">These are live, tenant-scoped backend readings. “Unconfigured” or missing data does not mean healthy. This operational view is not hosted field-readiness evidence.</p>
    {error && <p className="notice" role="alert">{error}</p>}{notice && <p className="ops-notice" role="status">{notice}</p>}
    {loading && !slo ? <p>Loading backend operations state…</p> : slo && <>
      <section className="ops-section" aria-label="Service health">
        <div className="ops-section-heading"><div><small>Service level indicators</small><h2>Health over {slo.window_minutes} minutes</h2></div><span className={`ops-badge ops-${slo.alert_evaluation.state}`}>{slo.alert_evaluation.state.replaceAll("_", " ")}</span></div>
        <div className="ops-metrics">
          <Metric label="Requests" value={String(slo.request_count)} detail={`${slo.server_error_count} server errors`} />
          <Metric label="Server error rate" value={`${(slo.server_error_rate * 100).toFixed(2)}%`} />
          <Metric label="Mean duration" value={`${slo.mean_duration_ms.toFixed(0)} ms`} detail={`${slo.max_duration_ms} ms maximum`} />
          <Metric label="Latest signal" value={slo.last_observed_minute === null ? "No traffic" : new Date(slo.last_observed_minute * 60_000).toLocaleString()} />
          <Metric label="Tickets export age" value={timeAgo(slo.tickets_import_age_seconds)} />
          <Metric label="Billing export age" value={timeAgo(slo.billing_import_age_seconds)} />
          <Metric label="Review queue" value={slo.review_queue_depth === null ? "No snapshot" : String(slo.review_queue_depth)} detail={slo.oldest_review_age_seconds === null ? "" : `Oldest item ${timeAgo(slo.oldest_review_age_seconds)}`} />
          <Metric label="Alert receiver" value={slo.alert_delivery.configured ? "Configured" : "Not configured"} detail={`${slo.alert_delivery.pending_events} pending · last ${slo.alert_delivery.last_delivery}`} />
        </div>
        {!!slo.alert_evaluation.violations.length && <div className="ops-violations"><strong>Threshold violations</strong><ul>{slo.alert_evaluation.violations.map((violation) => <li key={violation.metric}>{violation.metric}: observed {violation.observed ?? "missing"}, threshold {violation.threshold}</li>)}</ul></div>}
        {slo.alert_delivery.last_error_code && <p role="alert">Last alert delivery error code: <code>{slo.alert_delivery.last_error_code}</code></p>}
        <p className="ops-caption">Operational snapshot: {slo.operational_snapshot_at || "not available"}. Threshold state: {slo.alert_evaluation.state}. Alert transition state: {slo.alert_delivery.state}.</p>
      </section>
    </>}
    <section className="ops-section" aria-label="Durable stop controls">
      <div className="ops-section-heading"><div><small>Stop and recovery</small><h2>Durable tenant controls</h2></div></div>
      <div className="ops-controls">
        <StopControlCard title="Learning publication" path="rl/kill-switch" control={learning} manager={releaseManager} operator={operator} busy={busy} save={setLearning} run={changeControl} />
        <StopControlCard title="VaultOps writes" path="vaultops/writes/kill-switch" control={writes} manager={releaseManager} operator={operator} busy={busy} save={setWrites} run={changeControl} />
      </div>
      <p className="ops-caption">Stopping is available to a named tenant operator. Resuming requires a configured release operator; the backend enforces both rules.</p>
      <p className="ops-caption">Change reasons are stored in durable audit history. Keep them brief and do not include customer data or credentials.</p>
    </section>
  </section>;
}
