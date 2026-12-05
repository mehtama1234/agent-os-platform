import { useRef, useState } from "react";
import { api } from "./types";

type Release = { job_id: string; evaluation_id: string; checkpoint_id: string };
type ReleaseState = {
  revision: number;
  stack: Release[];
  history: {
    action: string;
    actor: string;
    reason: string;
    at: string;
    target_redacted?: boolean;
  }[];
  invalidations?: { evaluation_id: string; reason_code: string; invalidated_at: string }[];
};
type Evaluation = {
  evaluation_id: string;
  status: string;
  revision: number;
  candidate?: { macro_mcc: number };
  incumbent_score?: { macro_mcc: number };
};
type Prediction = {
  source: string;
  reason?: string;
  decisions: Record<string, string>;
};
const prefix = "vaultops/routing/";
const id = () => crypto.randomUUID().replaceAll("-", "");

export function RoutingRelease({
  manager,
  snapshots,
  labels,
}: {
  manager: boolean;
  snapshots: { tickets: unknown; billing: unknown };
  labels: Record<string, string>;
}) {
  const [state, setState] = useState<ReleaseState>();
  const [prediction, setPrediction] = useState<Prediction>();
  const [proof, setProof] = useState<Evaluation>();
  const [job, setJob] = useState("");
  const [evaluationId, setEvaluationId] = useState(id);
  const [action, setAction] = useState("promote");
  const [target, setTarget] = useState("");
  const [reason, setReason] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const lastChange = useRef({ intent: "", requestId: "" });
  const active = state?.stack.at(-1);
  const selected =
    action === "promote"
      ? proof?.evaluation_id
      : action === "rollback"
        ? active?.evaluation_id
        : target.trim();
  function changeRequestId() {
    const intent = JSON.stringify([state?.revision, action, selected, reason.trim()]);
    if (lastChange.current.intent !== intent) {
      lastChange.current = { intent, requestId: id() };
    }
    return lastChange.current.requestId;
  }
  async function perform(work: () => Promise<void>) {
    setError("");
    setBusy(true);
    try {
      await work();
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setBusy(false);
    }
  }
  return (
    <details
      className="shadow-case"
      onToggle={(e) => {
        if (e.currentTarget.open && !state && !busy)
          void perform(async () => setState(await api(prefix + "state")));
      }}
    >
      <summary>Deployed routing</summary>
      {state && (
        <p>
          {active
            ? "Active checkpoint " + active.checkpoint_id
            : "VaultOps rules are active."}{" "}
          · Revision {state.revision}
        </p>
      )}
      {state?.invalidations?.length ? (
        <section aria-label="Revoked release evaluations">
          <h3>Revoked releases</h3>
          <ul>
            {state.invalidations.map((item) => (
              <li key={item.evaluation_id}>
                Evaluation {item.evaluation_id} · {item.reason_code} · {item.invalidated_at}
              </li>
            ))}
          </ul>
        </section>
      ) : null}
      <div className="actions">
        <button
          disabled={busy}
          onClick={() =>
            perform(async () => {
              setPrediction(undefined);
              setPrediction(await api(prefix + "predict", snapshots));
            })
          }
        >
          Check routing for this import
        </button>
        {manager && (
          <button
            disabled={busy}
            onClick={() =>
              perform(async () => setState(await api(prefix + "state")))
            }
          >
            Refresh release state
          </button>
        )}
      </div>
      {prediction && (
        <section aria-label="Deployed routing decisions">
          <h3>
            {prediction.source === "rules"
              ? "VaultOps rule decisions"
              : "Checkpoint decisions"}
          </h3>
          {prediction.reason && (
            <p>
              {prediction.reason === "release_reviews_changed"
                ? "A release review changed. Showing rule decisions."
                : prediction.reason === "release_changed"
                  ? "The active release changed during inference. Showing rule decisions."
                  : "The sampler is unavailable. Showing rule decisions."}
            </p>
          )}
          <ul>
            {Object.entries(prediction.decisions).map(([key, value]) => (
              <li key={key}>
                {labels[key]} · {value}
              </li>
            ))}
          </ul>
        </section>
      )}
      {manager && (
        <fieldset disabled={busy}>
          <legend>Manage release</legend>
          <p>
            Evaluate a saved training job on a fresh import. Each case needs a
            named operator judgment. Submitting reserves these cases for this
            evaluation.
          </p>
          <label>
            Candidate job ID
            <input
              value={job}
              onChange={(e) => {
                setJob(e.target.value);
                setProof(undefined);
                setEvaluationId(id());
              }}
            />
          </label>
          <label>
            Release evaluation ID
            <input
              value={evaluationId}
              onChange={(e) => {
                setEvaluationId(e.target.value);
                setProof(undefined);
              }}
            />
          </label>
          <div className="actions">
            <button
              disabled={!job.trim() || !evaluationId.trim()}
              onClick={() =>
                perform(async () => {
                  setProof(
                    await api(prefix + "evaluations", {
                      request_id: evaluationId.trim(),
                      job_id: job.trim(),
                      snapshots,
                    }),
                  );
                })
              }
            >
              Evaluate release cohort
            </button>
            <button
              disabled={!evaluationId.trim()}
              onClick={() =>
                perform(async () =>
                  setProof(
                    await api(
                      prefix +
                        "evaluations/" +
                        encodeURIComponent(evaluationId.trim()),
                    ),
                  ),
                )
              }
            >
              Load evaluation
            </button>
          </div>
          {proof && (
            <p>
              Release evaluation {proof.status} · revision {proof.revision}
              {proof.candidate &&
                proof.incumbent_score &&
                ` · Candidate MCC ${proof.candidate.macro_mcc.toFixed(2)} · Incumbent MCC ${proof.incumbent_score.macro_mcc.toFixed(2)}`}
            </p>
          )}
          <label>
            Release action
            <select
              aria-label="Release action"
              value={action}
              onChange={(e) => {
                setAction(e.target.value);
                setTarget("");
              }}
            >
              <option value="promote">Promote evaluated checkpoint</option>
              <option value="rollback">Roll back active release</option>
              <option value="revoke_checkpoint">
                Revoke checkpoint by job ID
              </option>
              <option value="revoke_source">Withdraw training source</option>
            </select>
          </label>
          {action.startsWith("revoke") && (
            <label>
              {action === "revoke_source"
                ? "Training source run ID"
                : "Checkpoint job ID"}
              <input
                value={target}
                onChange={(e) => setTarget(e.target.value)}
              />
            </label>
          )}
          <label>
            Release change reason
            <input value={reason} onChange={(e) => setReason(e.target.value)} />
          </label>
          <div className="actions">
            <button
              disabled={
                !state ||
                !selected ||
                !reason.trim() ||
                (action === "promote" &&
                  (proof?.status !== "eligible" ||
                    proof.revision !== state?.revision))
              }
              onClick={() =>
                perform(async () => {
                  setState(
                    await api(prefix + "changes", {
                      request_id: changeRequestId(),
                      expected_revision: state!.revision,
                      action,
                      target_id: selected,
                      reason: reason.trim(),
                    }),
                  );
                  setReason("");
                  setPrediction(undefined);
                })
              }
            >
              Apply release action
            </button>
          </div>
          {state && state.history.length > 0 && (
            <details>
              <summary>Release history</summary>
              <ul>
                {[...state.history].reverse().map((item) => (
                  <li key={item.at}>
                    {item.action} · {item.actor} · {item.reason}
                    {item.target_redacted ? " · target removed after source revocation" : ""} · {item.at}
                  </li>
                ))}
              </ul>
            </details>
          )}
        </fieldset>
      )}
      {error && <p role="alert">{error}</p>}
    </details>
  );
}
