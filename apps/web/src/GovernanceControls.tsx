import { useState } from "react";
import { api } from "./types";

type Grant = {
  tenant_id: string;
  grant_id: string;
  purpose: string;
  source_ref: string;
  source_sha256: string;
  agreement_ref: string;
  granted_by: string;
  granted_at: string;
  expires_at: string;
  status: string;
  withdrawal: { withdrawn_at: string; withdrawn_by: string; reason: string } | null;
};
type CleanupAttempt = {
  attempt_id: string;
  status: string;
  started_at: string;
  completed_at: string | null;
  completed_components: string[];
  failed_components: string[];
  result_sha256: string;
};
type CleanupHistory = {
  attempts: CleanupAttempt[];
  history_truncated: boolean;
  next_cursor: string | null;
  snapshot_count: number;
  purged_attempt_count: number;
  purged_attempt_ids_sha256: string;
};

function JsonField({
  label,
  value,
  onChange,
  rows = 6,
}: {
  label: string;
  value: string;
  onChange: (value: string) => void;
  rows?: number;
}) {
  return (
    <label className="governance-field">
      {label}
      <textarea spellCheck={false} rows={rows} value={value} onChange={(event) => onChange(event.target.value)} />
    </label>
  );
}

export function GovernanceControls() {
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [cleanupResult, setCleanupResult] = useState("");
  const [purpose, setPurpose] = useState("evaluation");
  const [sourceRef, setSourceRef] = useState("");
  const [sourceHash, setSourceHash] = useState("");
  const [agreementRef, setAgreementRef] = useState("");
  const [expiresAt, setExpiresAt] = useState("");
  const [grants, setGrants] = useState<Grant[]>([]);
  const [grantId, setGrantId] = useState("");
  const [withdrawReason, setWithdrawReason] = useState("");
  const [grantHistory, setGrantHistory] = useState<CleanupHistory | null>(null);
  const [familyId, setFamilyId] = useState("");
  const [authorityRef, setAuthorityRef] = useState("");
  const [authorityHash, setAuthorityHash] = useState("");
  const [membersJson, setMembersJson] = useState("[]");
  const [sourcesJson, setSourcesJson] = useState("[]");
  const [family, setFamily] = useState<Record<string, unknown> | null>(null);
  const [familyReason, setFamilyReason] = useState("");
  const [familyHistory, setFamilyHistory] = useState<CleanupHistory | null>(null);

  async function act<T>(operation: () => Promise<T>, success: string, done?: (value: T) => void) {
    setBusy(true);
    setError("");
    setNotice("");
    setCleanupResult("");
    try {
      const result = await operation();
      done?.(result);
      setNotice(success);
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "Request failed");
    } finally {
      setBusy(false);
    }
  }

  const loadGrants = () => act(
    async () => api(`consents/grants?purpose=${encodeURIComponent(purpose)}&source_ref=${encodeURIComponent(sourceRef)}`),
    "Purpose grants loaded.",
    (result: { grants: Grant[] }) => setGrants(result.grants),
  );
  const createGrant = () => act(
    async () => {
      const grant_id = crypto.randomUUID().replaceAll("-", "").toLowerCase();
      return api("consents/grants", {
        grant_id,
        purpose,
        source_ref: sourceRef,
        source_sha256: sourceHash,
        agreement_ref: agreementRef,
        expires_at: new Date(expiresAt).toISOString(),
      });
    },
    "Purpose grant recorded.",
    (result: Grant) => { setGrantId(result.grant_id); setGrants((current) => [result, ...current.filter((item) => item.grant_id !== result.grant_id)]); },
  );
  const loadGrantHistory = (cursor?: string | null) => act(
    async () => api(`consents/grants/${encodeURIComponent(grantId)}/cleanup-attempts?limit=20${cursor ? `&cursor=${encodeURIComponent(cursor)}` : ""}`),
    "Grant cleanup history loaded.",
    (result: CleanupHistory) => setGrantHistory(result),
  );

  const loadFamily = () => act(
    async () => api(`source-families/${encodeURIComponent(familyId)}`),
    "Source-family record loaded.",
    (result: Record<string, unknown>) => setFamily(result),
  );
  const registerFamily = () => act(
    async () => api(`source-families/${encodeURIComponent(familyId)}`, {
      authority_ref: authorityRef,
      authority_sha256: authorityHash,
      members: JSON.parse(membersJson),
    }),
    "Source-family owner claim recorded.",
    (result: Record<string, unknown>) => setFamily(result),
  );
  const authorizeSources = () => act(
    async () => api(`source-families/${encodeURIComponent(familyId)}/authorization`, {
      authority_ref: authorityRef,
      authority_sha256: authorityHash,
      sources: JSON.parse(sourcesJson),
    }),
    "Exact source authorization recorded.",
    (result: Record<string, unknown>) => setFamily(result),
  );
  const loadFamilyHistory = (cursor?: string | null) => act(
    async () => api(`source-families/${encodeURIComponent(familyId)}/cleanup-attempts?limit=20${cursor ? `&cursor=${encodeURIComponent(cursor)}` : ""}`),
    "Source-family cleanup history loaded.",
    (result: CleanupHistory) => setFamilyHistory(result),
  );
  const reloadFamily = async () => {
    const result = await api(`source-families/${encodeURIComponent(familyId)}`);
    setFamily(result);
  };

  return (
    <section className="governance-page" aria-labelledby="governance-title">
      <div className="heading">
        <div><small>Exact-purpose authorization · retention · lineage</small><h1 id="governance-title">Governance controls</h1></div>
      </div>
      <p className="governance-callout">These controls record owner-authorized declarations. Enter only opaque identifiers and digests; this screen does not validate external agreements or independently establish source ownership. Hosted operations remain subject to the backend’s configured authority and fail-closed policy.</p>
      {error && <p role="alert" className="governance-error">{error}</p>}
      {notice && <p role="status" className="governance-notice">{notice}</p>}
      {cleanupResult && <p role="status" className="governance-cleanup-result">{cleanupResult}</p>}

      <details className="card" open>
        <summary><strong>Purpose consent grants</strong></summary>
        <div className="governance-grid">
          <label>Purpose<select value={purpose} onChange={(event) => setPurpose(event.target.value)}>
            <option value="inference">Inference</option><option value="evaluation">Evaluation</option><option value="training">Training</option><option value="retention">Retention</option><option value="provider_processing">Provider processing</option>
          </select></label>
          <label>Opaque source reference<input maxLength={256} value={sourceRef} onChange={(event) => setSourceRef(event.target.value)} /></label>
          <label>Source SHA-256<input minLength={64} maxLength={64} pattern="[a-f0-9]{64}" value={sourceHash} onChange={(event) => setSourceHash(event.target.value)} /></label>
          <label>Agreement reference<input maxLength={256} value={agreementRef} onChange={(event) => setAgreementRef(event.target.value)} /></label>
          <label>Expires at<input type="datetime-local" value={expiresAt} onChange={(event) => setExpiresAt(event.target.value)} /></label>
        </div>
        <div className="governance-actions">
          <button disabled={busy || !sourceRef || !sourceHash || !agreementRef || !expiresAt} onClick={createGrant}>Create purpose grant</button>
          <button disabled={busy || !sourceRef} onClick={loadGrants}>Find grants for source</button>
        </div>
        {!!grants.length && <div className="governance-list">{grants.map((grant) => <article key={grant.grant_id}>
          <strong>{grant.purpose} · {grant.status}</strong><p>Grant <code>{grant.grant_id}</code></p><p>Source <code>{grant.source_ref}</code> · {grant.source_sha256}</p><p>Agreement ref: {grant.agreement_ref} · Expires {grant.expires_at}</p><p>Recorded by {grant.granted_by} at {grant.granted_at}</p>{grant.withdrawal && <p>Withdrawn by {grant.withdrawal.withdrawn_by}: {grant.withdrawal.reason}</p>}
          <button disabled={busy || grant.status !== "active"} onClick={() => { setGrantId(grant.grant_id); setWithdrawReason(""); }}>Select for withdrawal/history</button>
        </article>)}</div>}
        {grantId && <div className="governance-subpanel"><h3>Grant <code>{grantId}</code></h3>
          <label>Withdrawal reason<input maxLength={512} value={withdrawReason} onChange={(event) => setWithdrawReason(event.target.value)} /></label>
          <div className="governance-actions"><button disabled={busy || !withdrawReason.trim()} onClick={() => act(async () => {
            const response = await fetch(`/v1/consents/grants/${encodeURIComponent(grantId)}/withdraw`, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ reason: withdrawReason.trim() }) });
            const result = await response.json();
            if (!response.ok) throw new Error(result.detail || "Withdrawal failed");
            setCleanupResult(`Withdrawal returned HTTP ${response.status} (${response.status === 202 ? "review required" : "accepted"}). Cleanup components needing review: ${response.headers.get("X-Cleanup-Needs-Review-Components") || "none reported"}. Attempt ${response.headers.get("X-Withdrawal-Cleanup-Attempt-ID") || "not returned"}; result digest ${response.headers.get("X-Withdrawal-Cleanup-Result-SHA256") || "not returned"}.`);
            return result;
          }, "Grant withdrawn; inspect cleanup status and attempt history.", (result: Grant) => setGrants((current) => current.map((item) => item.grant_id === result.grant_id ? result : item)))}>Withdraw grant and clean up</button>
            <button disabled={busy} onClick={() => loadGrantHistory(null)}>Load cleanup attempts</button></div>
          {grantHistory && <CleanupView history={grantHistory} busy={busy} next={(cursor) => loadGrantHistory(cursor)} />}
        </div>}
      </details>

      <details className="card">
        <summary><strong>Source-family registration, exact-source authorization, and withdrawal</strong></summary>
        <div className="governance-grid">
          <label>Source-family ID<input maxLength={256} value={familyId} onChange={(event) => setFamilyId(event.target.value)} /></label>
          <label>Owner authority reference<input maxLength={512} value={authorityRef} onChange={(event) => setAuthorityRef(event.target.value)} /></label>
          <label>Authority artifact SHA-256<input maxLength={64} pattern="[a-f0-9]{64}" value={authorityHash} onChange={(event) => setAuthorityHash(event.target.value)} /></label>
        </div>
        <JsonField label="Immutable product members (four product records; optional two VaultOps source records)" value={membersJson} onChange={setMembersJson} />
        <div className="governance-actions"><button disabled={busy || !familyId || !authorityRef || !authorityHash} onClick={registerFamily}>Register source family</button><button disabled={busy || !familyId} onClick={loadFamily}>Load source family</button></div>
        <JsonField label="Exact source bindings to authorize" value={sourcesJson} onChange={setSourcesJson} rows={4} />
        <div className="governance-actions"><button disabled={busy || !familyId || !authorityRef || !authorityHash} onClick={authorizeSources}>Authorize exact sources</button><button disabled={busy || !familyId} onClick={() => loadFamilyHistory(null)}>Load cleanup attempts</button></div>
        {family && <div className="governance-subpanel"><h3>Current source-family record</h3><pre>{JSON.stringify(family, null, 2)}</pre>
          <label>Withdrawal reason<input maxLength={1024} value={familyReason} onChange={(event) => setFamilyReason(event.target.value)} /></label>
          <button disabled={busy || !familyReason.trim()} onClick={() => act(async () => {
            const response = await fetch(`/v1/source-families/${encodeURIComponent(familyId)}/withdraw`, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ reason: familyReason.trim() }) });
            const result = await response.json();
            if (!response.ok) throw new Error(result.detail || "Withdrawal failed");
            setCleanupResult(`Source-family withdrawal returned HTTP ${response.status} (${response.status === 202 ? "review required" : "accepted"}). Cleanup components needing review: ${response.headers.get("X-Cleanup-Needs-Review-Components") || "none reported"}. Attempt ${response.headers.get("X-Withdrawal-Cleanup-Attempt-ID") || "not returned"}; result digest ${response.headers.get("X-Withdrawal-Cleanup-Result-SHA256") || "not returned"}.`);
            await reloadFamily();
            return result;
          }, "Source family withdrawn; inspect cleanup status and attempt history.")}>Withdraw source family and clean up</button>
        </div>}
        {familyHistory && <CleanupView history={familyHistory} busy={busy} next={(cursor) => loadFamilyHistory(cursor)} />}
      </details>
    </section>
  );
}

function CleanupView({ history, busy, next }: { history: CleanupHistory; busy: boolean; next: (cursor: string) => void }) {
  return <section className="cleanup-history" aria-label="Immutable cleanup-attempt history">
    <h3>Cleanup attempt history</h3>
    <p>{history.snapshot_count} attempts in this snapshot · {history.purged_attempt_count} expired entries summarized · purged ID digest <code>{history.purged_attempt_ids_sha256}</code></p>
    {history.history_truncated && <p>This page is truncated. Continue with the server-issued cursor.</p>}
    {!history.attempts.length && <p>No cleanup attempts recorded.</p>}
    {history.attempts.map((attempt) => <article key={attempt.attempt_id}>
      <strong>{attempt.status}</strong> · {attempt.started_at} · Attempt <code>{attempt.attempt_id}</code>
      <p>Completed: {attempt.completed_at || "not complete"} · components: {attempt.completed_components.join(", ") || "none"}</p>
      {attempt.failed_components.length > 0 && <p role="alert">Needs review: {attempt.failed_components.join(", ")}</p>}
      <p>Result digest: <code>{attempt.result_sha256}</code></p>
    </article>)}
    {history.next_cursor && <button disabled={busy} onClick={() => next(history.next_cursor!)}>Load next history page</button>}
  </section>;
}
