import { useState, type FormEvent } from "react";
import { api } from "./types";

type Routing = "matched" | "review";
type Calibration = {
  macro_mcc: number;
  constant_predictions: boolean;
  per_family: {
    review: { fn: number; fp: number; insufficient_support: boolean };
  };
};
type Result = {
  job_id: string;
  vaultops_evaluation: {
    status:
      | "awaiting_reviews"
      | "awaiting_checkpoint"
      | "scoring_failed"
      | "scored";
    eligible: number;
    total: number;
    manifest: {
      case_id: string;
      incumbent: Routing;
      expected?: Routing;
      excluded_reason?: string;
    }[];
    decisions?: { case_id: string; disposition: Routing }[];
    incumbent?: Calibration;
    candidate?: Calibration;
  };
};

export function CheckpointComparison({
  tenant,
  model,
  snapshots,
  labels,
  initialRun,
}: {
  tenant: string;
  model: string;
  snapshots: { tickets: unknown; billing: unknown };
  labels: Record<string, string>;
  initialRun?: string;
}) {
  const [source, setSource] = useState(initialRun ?? "");
  const [result, setResult] = useState<Result | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  async function compare(event: FormEvent) {
    event.preventDefault();
    if (busy) return;
    setBusy(true);
    setError("");
    setResult(null);
    try {
      setResult(
        await api("rl/jobs", {
          tenant_id: tenant,
          base_model: model,
          algorithm: "sft_masked",
          source_run_ids: [source.trim()],
          vaultops_evaluation: snapshots,
        }),
      );
    } catch (cause) {
      setError((cause as Error).message);
    } finally {
      setBusy(false);
    }
  }
  const report = result?.vaultops_evaluation;
  const predictions = new Map(
    report?.decisions?.map((row) => [row.case_id, row.disposition]),
  );
  return (
    <details className="shadow-case">
      <summary>Compare a candidate checkpoint</summary>
      <form onSubmit={compare}>
        <p>
          Train on one verified ForgeProof, CiteDesk or ScottyStudio run. The
          configured learner evaluates the resulting checkpoint on this import
          using current operator judgments.
        </p>
        <label>
          Training run ID
          <input
            required
            type="text"
            value={source}
            disabled={busy}
            onChange={(event) => {
              setSource(event.target.value);
              setResult(null);
              setError("");
            }}
          />
        </label>
        <div className="actions">
          <button disabled={busy || !source.trim()}>Train and compare</button>
        </div>
      </form>
      {busy && <p role="status">Training and evaluating the candidate…</p>}
      {error && <p role="alert">{error}</p>}
      {result && report && (
        <section aria-label="Checkpoint comparison">
          <h3>Checkpoint comparison</h3>
          <p>
            Training job <code>{result.job_id}</code>
          </p>
          {report.status === "scored" ? (
            <>
              <p>
                {report.eligible} of {report.total} cases evaluated against
                operator judgments.
              </p>
              {(
                [
                  ["VaultOps rules", report.incumbent!],
                  ["Candidate", report.candidate!],
                ] as const
              ).map(([name, stats]) => (
                <p key={name}>
                  <strong>{name}</strong> · Routing MCC{" "}
                  {stats.macro_mcc.toFixed(2)} · Missed exceptions{" "}
                  {stats.per_family.review.fn} · Unnecessary flags{" "}
                  {stats.per_family.review.fp}
                  {stats.per_family.review.insufficient_support &&
                    " · Only one operator routing class observed"}
                  {stats.constant_predictions &&
                    " · Same routing decision for every evaluated case"}
                </p>
              ))}
            </>
          ) : (
            <p>
              {
                {
                  awaiting_reviews:
                    "No current operator routing judgments are available for this import.",
                  awaiting_checkpoint:
                    "The training selection produced no checkpoint.",
                  scoring_failed:
                    "Candidate scoring failed. The training job retains its checkpoint.",
                }[report.status]
              }
            </p>
          )}
          <ul>
            {report.manifest.map((row) => (
              <li key={row.case_id}>
                <b>{labels[row.case_id]}</b> ·{" "}
                {row.excluded_reason ||
                  [
                    `Operator ${row.expected}`,
                    `VaultOps rules ${row.incumbent}`,
                    predictions.has(row.case_id) &&
                      `candidate ${predictions.get(row.case_id)}`,
                  ]
                    .filter(Boolean)
                    .join(" · ")}
              </li>
            ))}
          </ul>
        </section>
      )}
    </details>
  );
}
