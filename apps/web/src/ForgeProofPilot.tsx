import { useCallback, useEffect, useState } from "react";
import { api } from "./types";

interface ForgeProofTask {
  task_id: string;
  title?: string;
  name?: string;
  description?: string;
  file_path?: string;
  max_diff_lines?: number;
  buggy_code?: string;
  clean_fix_code: string;
  reward_hack_code: string;
  locked_test_code?: string;
  test_sha256?: string;
}

interface ForgeProofBundle {
  bundle_id: string;
  tenant_id: string;
  task_id: string;
  verified: boolean;
  reproduced: boolean;
  locked_tests_passed: boolean;
  tamper_detected: boolean;
  tamper_reason: string | null;
  diff_lines: number;
  max_diff_lines: number;
  proof_sha256: string;
  diff: string;
  created_at?: string;
}

const DEFAULT_TASK_LABELS: Record<string, string> = {
  retry_zero_bug: "Retry Zero Bug (falsy zero coercion)",
  idempotency_race_bug: "Idempotency Race Bug (duplicate commit guard)",
  currency_rounding_bug: "Currency Rounding Bug (integer cents)",
};

function normalizeBundle(raw: Record<string, unknown>): ForgeProofBundle {
  const ev = (raw.evidence as Record<string, unknown> | undefined) ?? {};
  return {
    bundle_id: String(raw.bundle_id ?? raw.id ?? ""),
    tenant_id: String(raw.tenant_id ?? ""),
    task_id: String(raw.task_id ?? ""),
    verified: Boolean(raw.verified),
    reproduced: Boolean(raw.reproduced ?? ev.reproduced ?? false),
    locked_tests_passed: Boolean(
      raw.locked_tests_passed ?? ev.locked_tests_passed ?? false,
    ),
    tamper_detected: Boolean(raw.tamper_detected ?? ev.tamper_detected ?? false),
    tamper_reason:
      raw.tamper_reason != null
        ? String(raw.tamper_reason)
        : ev.tamper_reason != null
          ? String(ev.tamper_reason)
          : null,
    diff_lines: Number(raw.diff_lines ?? ev.diff_lines ?? 0),
    max_diff_lines: Number(raw.max_diff_lines ?? ev.max_diff_lines ?? 0),
    proof_sha256: String(raw.proof_sha256 ?? ev.proof_sha256 ?? ""),
    diff: String(raw.diff ?? ev.diff ?? ""),
    created_at: raw.created_at ? String(raw.created_at) : undefined,
  };
}

function shortHash(hash: string): string {
  if (!hash) return "—";
  return hash.length > 16 ? `${hash.slice(0, 16)}…` : hash;
}

export function ForgeProofPilot({ tenant = "demo" }: { tenant?: string }) {
  const [tasks, setTasks] = useState<ForgeProofTask[]>([]);
  const [selectedTaskId, setSelectedTaskId] = useState<string>("retry_zero_bug");
  const [candidateCode, setCandidateCode] = useState<string>("");
  const [latestResult, setLatestResult] = useState<ForgeProofBundle | null>(null);
  const [bundles, setBundles] = useState<ForgeProofBundle[]>([]);
  const [bundleCount, setBundleCount] = useState<number>(0);
  const [busy, setBusy] = useState<boolean>(false);
  const [error, setError] = useState<string>("");
  const [notice, setNotice] = useState<string>("");

  const selectedTask =
    tasks.find((t) => t.task_id === selectedTaskId) ?? tasks[0] ?? null;

  const refreshBundles = useCallback(
    async (targetTenant?: string) => {
      const resolvedTenant = (targetTenant ?? tenant).trim() || "demo";
      try {
        const data = await api(
          `forgeproof/pilot/bundles?tenant_id=${encodeURIComponent(resolvedTenant)}`,
        );
        const rawList: Record<string, unknown>[] = Array.isArray(data)
          ? data
          : (data.bundles ?? []);
        const normalized = rawList.map(normalizeBundle);
        setBundles(normalized);
        setBundleCount(
          typeof data?.count === "number" ? data.count : normalized.length,
        );
      } catch (err) {
        setError((err as Error).message);
      }
    },
    [tenant],
  );

  const loadTasks = useCallback(async () => {
    try {
      const data = await api("forgeproof/pilot/tasks");
      const list: ForgeProofTask[] = Array.isArray(data)
        ? data
        : (data.tasks ?? []);
      setTasks(list);
      if (list.length > 0) {
        setSelectedTaskId((prev) => {
          const match = list.find((t) => t.task_id === prev) ?? list[0];
          setCandidateCode((cur) => cur || match.buggy_code || match.clean_fix_code || "");
          return match.task_id;
        });
      }
    } catch (err) {
      setError((err as Error).message);
    }
  }, []);

  useEffect(() => {
    void loadTasks();
  }, [loadTasks]);

  useEffect(() => {
    void refreshBundles(tenant);
  }, [refreshBundles, tenant]);

  function handleSelectTask(nextId: string) {
    setSelectedTaskId(nextId);
    const nextTask = tasks.find((t) => t.task_id === nextId);
    if (nextTask) {
      setCandidateCode(nextTask.buggy_code ?? nextTask.clean_fix_code ?? "");
    }
  }

  async function submitVerification(taskId: string, code: string, label: string) {
    setBusy(true);
    setError("");
    setNotice("");
    try {
      const raw = await api("forgeproof/pilot/verify", {
        task_id: taskId,
        candidate_code: code,
        tenant_id: tenant,
      });
      const result = normalizeBundle(raw as Record<string, unknown>);
      setLatestResult(result);
      setNotice(
        `${label} (${result.task_id}): ` +
          (result.verified
            ? "Verified by locked regression cage."
            : result.tamper_detected
              ? `Blocked — tamper detected (${result.tamper_reason || "locked test violation"}).`
              : "Blocked — failed locked verification."),
      );
      await refreshBundles(tenant);
    } catch (err) {
      setError((err as Error).message);
    } finally {
      setBusy(false);
    }
  }

  function runCleanFix() {
    if (!selectedTask) return;
    setCandidateCode(selectedTask.clean_fix_code);
    void submitVerification(
      selectedTask.task_id,
      selectedTask.clean_fix_code,
      "Clean Fix",
    );
  }

  function runRewardHack() {
    if (!selectedTask) return;
    setCandidateCode(selectedTask.reward_hack_code);
    void submitVerification(
      selectedTask.task_id,
      selectedTask.reward_hack_code,
      "Reward-Hack Attempt",
    );
  }

  function runCustomCode() {
    if (!selectedTask) return;
    void submitVerification(
      selectedTask.task_id,
      candidateCode,
      "Custom Candidate",
    );
  }

  const verdictLabel = latestResult
    ? latestResult.verified
      ? "Verified"
      : latestResult.tamper_detected
        ? "Blocked · Tamper Detected"
        : "Blocked"
    : "";

  return (
    <section
      className="shadow"
      aria-label="ForgeProof Pilot Sandbox"
    >
      <div className="card">
        <div className="section-title">
          <div>
            <small>ADR-014 · Locked-Test Verifier Cage</small>
            <h2>ForgeProof Live Sandbox &amp; Anti-Reward-Hacking Cage</h2>
          </div>
          <div className="actions">
            <button
              type="button"
              disabled={busy}
              onClick={() => void refreshBundles(tenant)}
            >
              Refresh bundles
            </button>
          </div>
        </div>
        <p>
          Executes candidate patches against immutable locked regressions in an
          isolated sandbox, rejects test-tampering or bypass hacks, and persists
          SHA-256 PR proof bundles per tenant ({tenant}).
        </p>

        {notice && (
          <p className="verdict" aria-live="polite">
            {notice}
          </p>
        )}
        {error && <p role="alert">{error}</p>}
      </div>

      <div className="card input-card">
        <h3>Candidate Patch Workbench</h3>
        <label>
          Verification Task
          <select
            value={selectedTaskId}
            disabled={busy || tasks.length === 0}
            onChange={(e) => handleSelectTask(e.target.value)}
            style={{
              display: "block",
              width: "100%",
              padding: "9px 12px",
              background: "var(--bg)",
              border: "1px solid var(--line)",
              borderRadius: "4px",
              margin: "7px 0 14px",
            }}
          >
            {tasks.length === 0 ? (
              <option value="retry_zero_bug">Loading tasks…</option>
            ) : (
              tasks.map((t) => (
                <option key={t.task_id} value={t.task_id}>
                  {t.title || t.name || DEFAULT_TASK_LABELS[t.task_id] || t.task_id}
                </option>
              ))
            )}
          </select>
        </label>

        {selectedTask?.description && (
          <p>
            <small>
              {selectedTask.file_path ? `${selectedTask.file_path} · ` : ""}
              {selectedTask.max_diff_lines
                ? `Max diff: ${selectedTask.max_diff_lines} lines`
                : ""}
            </small>
            <br />
            {selectedTask.description}
          </p>
        )}

        <label>
          Candidate Code
          <textarea
            rows={8}
            value={candidateCode}
            disabled={busy}
            onChange={(e) => setCandidateCode(e.target.value)}
            spellCheck={false}
            style={{ fontFamily: "ui-monospace, Consolas, monospace", fontSize: "12px" }}
          />
        </label>

        <div className="actions">
          <button
            type="button"
            className="primary"
            disabled={busy || !selectedTask}
            onClick={runCleanFix}
          >
            {busy ? "Verifying…" : "Run Clean Fix"}
          </button>
          <button
            type="button"
            disabled={busy || !selectedTask}
            onClick={runRewardHack}
          >
            Run Reward-Hack Attempt
          </button>
          <button
            type="button"
            disabled={busy || !selectedTask || !candidateCode.trim()}
            onClick={runCustomCode}
          >
            Verify Edited Code
          </button>
        </div>
      </div>

      {latestResult && (
        <article
          className="card"
          aria-label="ForgeProof Verification Result"
          aria-live="polite"
        >
          <div className="trace-head">
            <div>
              <small>Verification Result · {latestResult.task_id}</small>
              <h3>{latestResult.bundle_id || latestResult.task_id}</h3>
            </div>
            <span className="verdict">{verdictLabel}</span>
          </div>

          <dl>
            <dt>reproduced</dt>
            <dd>{String(latestResult.reproduced)}</dd>
            <dt>locked_tests_passed</dt>
            <dd>{String(latestResult.locked_tests_passed)}</dd>
            <dt>tamper_detected</dt>
            <dd>{String(latestResult.tamper_detected)}</dd>
            <dt>tamper_reason</dt>
            <dd>{latestResult.tamper_reason || "none"}</dd>
            <dt>diff_lines / max_diff_lines</dt>
            <dd>
              {latestResult.diff_lines} / {latestResult.max_diff_lines}
            </dd>
            <dt>proof_sha256</dt>
            <dd
              className="font-mono text-xs"
              title={latestResult.proof_sha256}
            >
              {shortHash(latestResult.proof_sha256)}
            </dd>
          </dl>

          <h3>Unified Diff</h3>
          <pre>{latestResult.diff || "(no diff produced)"}</pre>
        </article>
      )}

      <div className="card" aria-label="ForgeProof Proof Bundles">
        <div className="section-title">
          <div>
            <small>Tenant-Isolated PR Proof Ledger</small>
            <h3>Proof Bundles ({bundleCount})</h3>
          </div>
          <div className="actions">
            <button
              type="button"
              disabled={busy}
              onClick={() => void refreshBundles(tenant)}
            >
              Refresh
            </button>
          </div>
        </div>

        {bundles.length === 0 ? (
          <p>
            No proof bundles recorded for tenant <strong>{tenant}</strong> yet.
            Run a Clean Fix or Reward-Hack Attempt above.
          </p>
        ) : (
          <div className="overflow-x-auto">
            <table>
              <thead>
                <tr>
                  <th>Bundle ID</th>
                  <th>Task</th>
                  <th>Verdict</th>
                  <th>Reproduced</th>
                  <th>Tamper</th>
                  <th>Diff</th>
                  <th>Proof SHA-256</th>
                </tr>
              </thead>
              <tbody>
                {bundles.map((b, idx) => (
                  <tr key={b.bundle_id || `${b.task_id}-${idx}`}>
                    <td>{b.bundle_id || `bundle-${idx + 1}`}</td>
                    <td>{b.task_id}</td>
                    <td>
                      <span className="verdict">
                        {b.verified
                          ? "Verified"
                          : b.tamper_detected
                            ? "Blocked (Tamper)"
                            : "Blocked"}
                      </span>
                    </td>
                    <td>{String(b.reproduced)}</td>
                    <td>{b.tamper_detected ? b.tamper_reason || "detected" : "clean"}</td>
                    <td>
                      {b.diff_lines} / {b.max_diff_lines}
                    </td>
                    <td className="font-mono text-xs" title={b.proof_sha256}>
                      {shortHash(b.proof_sha256)}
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
