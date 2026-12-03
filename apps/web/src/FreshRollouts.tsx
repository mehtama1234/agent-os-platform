import { useState } from "react";
import { api } from "./types";

type Trace = {
  index: number;
  policy_version: number;
  consumed_at_version?: number;
  disposition?: string;
  samples: { choice: string | null; reward: number }[];
};

type Job = {
  status: string;
  checkpoint_version?: number;
  rollouts: Trace[];
  error?: string;
  availability?: string;
};

export function FreshRollouts({ tenant, model, run }: { tenant: string; model: string; run: string }) {
  const [job, setJob] = useState<Job>();
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const key = "rollouts/" + tenant + "/" + run;
  async function interrupt() {
    setBusy(true);
    setError("");
    try {
      setJob(await api("rl/jobs/" + sessionStorage.getItem(key) + "/interrupt", {}));
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setBusy(false);
    }
  }
  async function train() {
    setBusy(true);
    setError("");
    try {
      const id = sessionStorage.getItem(key) || crypto.randomUUID().replaceAll("-", "");
      sessionStorage.setItem(key, id);
      setJob(await api("rl/jobs", {
        tenant_id: tenant, base_model: model, algorithm: "async_grpo",
        source_run_ids: [run], group_size_g: 64,
        fresh_rollouts: { request_id: id, groups: 8, seed: 0 },
      }));
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setBusy(false);
    }
  }
  return (
    <section className="card">
      <h2>Fresh rollout training</h2>
      <p>Sample 512 single-token answers from the configured learner for this run. The product verifier grades each selected artifact.</p>
      <button disabled={busy} onClick={train}>
        {busy ? "Sampling…" : sessionStorage.getItem(key) ? "Reload training result" : "Sample 8 groups of 64"}
      </button>
      {error && <p role="alert">{error}</p>}
      {job && <div aria-live="polite">
        <p>Training {job.status.replaceAll("_", " ")} · {job.rollouts.length} groups · checkpoint version {job.checkpoint_version ?? 0}</p>
        {job.error && <p>{job.error}</p>}
        {job.availability === "revoked" && <p>Checkpoint withdrawn</p>}
        {job.status === "sampling" && <button disabled={busy} onClick={interrupt}>Interrupt training</button>}
        {["failed", "interrupted"].includes(job.status) && <button disabled={busy} onClick={() => {
          sessionStorage.removeItem(key);
          void train();
        }}>Start a new training attempt</button>}
        <ul>{[...job.rollouts].sort((a, b) => a.index - b.index).map(g => (
          <li key={g.index}>Group {g.index + 1} · sampled v{g.policy_version} · {g.disposition?.replaceAll("_", " ") ?? "queued"} · {g.samples.filter(s => s.reward === 1).length}/{g.samples.length} verified</li>
        ))}</ul>
      </div>}
    </section>
  );
}
