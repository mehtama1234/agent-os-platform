import { useState } from "react";
import { api } from "./types";

interface TitoLineage {
  provider: string;
  base_checkpoint: string;
  tokenizer_revision: string;
  sampling_checkpoint: string;
}

interface TitoTurnRecord {
  run_id: string;
  turn_index: number;
  policy_version: number;
  prompt_token_ids: number[];
  output_token_ids: number[];
  sampling_logprobs: number[];
  extends_prev_turn: boolean;
  lcp_tokens: number;
  kv_cache_hit_ratio: number;
  lineage: TitoLineage;
}

interface RunTelemetry {
  run_id: string;
  turn_count: number;
  mean_kv_cache_hit_ratio: number;
  latest_kv_cache_hit_ratio: number;
  all_extensions_valid: boolean;
  lineage: TitoLineage;
  turns: TitoTurnRecord[];
}

interface PredictionRow {
  index: number;
  label: string;
  predicted_label: string;
  candidate_nll: number;
  baseline_nll: number;
  correct: boolean;
}

interface LearnerReport {
  seed: number;
  train_size: number;
  holdout_size: number;
  baseline_nll: number;
  candidate_nll: number;
  candidate_minus_baseline_nll: number;
  holdout_mcc: number;
  holdout_accuracy: number;
  predictions: PredictionRow[];
}

export function TitoGateway() {
  const [runId, setRunId] = useState("run-tito-demo-1");
  const [telemetry, setTelemetry] = useState<RunTelemetry | null>(null);
  const [rejectionNotice, setRejectionNotice] = useState("");
  const [learnerReport, setLearnerReport] = useState<LearnerReport | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  async function recordSampleSequence() {
    setBusy(true);
    setError("");
    setRejectionNotice("");
    try {
      const targetRun = runId.trim() || "run-tito-demo-1";
      await api("tito/turns", {
        run_id: targetRun,
        turn_index: 0,
        policy_version: 1,
        prompt_token_ids: [10, 20, 30, 40],
        output_token_ids: [50, 60],
        sampling_logprobs: [-0.2, -0.3],
      });
      await api("tito/turns", {
        run_id: targetRun,
        turn_index: 1,
        policy_version: 1,
        prompt_token_ids: [10, 20, 30, 40, 50, 60, 70, 80],
        output_token_ids: [90],
        sampling_logprobs: [-0.1],
      });
      const summary: RunTelemetry = await api(
        `tito/runs/${encodeURIComponent(targetRun)}`,
      );
      setTelemetry(summary);
    } catch (cause) {
      setError((cause as Error).message);
    } finally {
      setBusy(false);
    }
  }

  async function testTextOnlyRejection() {
    setBusy(true);
    setError("");
    setRejectionNotice("");
    try {
      await api("tito/ingest", {
        run_id: "run-text-only-probe",
        payload: { choices: [{ message: { content: "hi" } }] },
      });
      setError("Unexpectedly accepted a text-only response.");
    } catch (cause) {
      setRejectionNotice(`Rejected as required: ${(cause as Error).message}`);
    } finally {
      setBusy(false);
    }
  }

  async function runContextualLearner() {
    setBusy(true);
    setError("");
    try {
      const report: LearnerReport = await api(
        "tito/contextual-learner/evaluate",
        { seed: 42, use_demo_dataset: true },
      );
      setLearnerReport(report);
    } catch (cause) {
      setError((cause as Error).message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <section className="card" aria-label="TITO Gateway and Contextual Learner">
      <h2>TITO Gateway &amp; Contextual Policy Learner</h2>
      <p>
        Enforces exact Tokens-In, Tokens-Out capture with immutable sampler
        lineage, token-exact KV-cache prefix overlap, and deterministic held-out
        NLL/MCC evaluation.
      </p>

      <div className="actions">
        <label>
          Run ID
          <input
            type="text"
            value={runId}
            disabled={busy}
            onChange={(event) => setRunId(event.target.value)}
          />
        </label>
        <button type="button" disabled={busy} onClick={recordSampleSequence}>
          Record 2-turn TITO sequence
        </button>
        <button type="button" disabled={busy} onClick={testTextOnlyRejection}>
          Verify text-only rejection
        </button>
        <button type="button" disabled={busy} onClick={runContextualLearner}>
          Evaluate contextual learner
        </button>
      </div>

      {error && <p role="alert">{error}</p>}
      {rejectionNotice && <p role="status">{rejectionNotice}</p>}

      {telemetry && (
        <section aria-label="TITO capture telemetry">
          <h3>TITO Capture &amp; KV-Cache Telemetry</h3>
          <p>
            <strong>Run</strong> <code>{telemetry.run_id}</code> ·{" "}
            <strong>Provider</strong> {telemetry.lineage.provider} ·{" "}
            <strong>Checkpoint</strong> {telemetry.lineage.base_checkpoint} ·{" "}
            <strong>Tokenizer</strong> {telemetry.lineage.tokenizer_revision}
          </p>
          <p>
            <strong>KV-Cache Prefix Hit Ratio</strong>{" "}
            {(telemetry.mean_kv_cache_hit_ratio * 100).toFixed(1)}% ·{" "}
            <strong>Sequence Extension</strong>{" "}
            {telemetry.all_extensions_valid ? "Continuous (extends_prev_turn)" : "Broken prefix"} ·{" "}
            <strong>Turns</strong> {telemetry.turn_count}
          </p>
          <ul>
            {telemetry.turns.map((turn) => (
              <li key={`${turn.run_id}-${turn.turn_index}`}>
                Turn {turn.turn_index} · v{turn.policy_version} · prompt{" "}
                {turn.prompt_token_ids.length} tok / output{" "}
                {turn.output_token_ids.length} tok · LCP {turn.lcp_tokens} tok ·
                KV hit {(turn.kv_cache_hit_ratio * 100).toFixed(1)}% ·{" "}
                {turn.extends_prev_turn ? "extends previous turn" : "new sequence root"}
              </li>
            ))}
          </ul>
        </section>
      )}

      {learnerReport && (
        <section aria-label="Contextual learner uplift">
          <h3>Contextual Learner Holdout Uplift</h3>
          <p>
            <strong>Baseline NLL</strong> {learnerReport.baseline_nll.toFixed(4)} ·{" "}
            <strong>Candidate NLL</strong> {learnerReport.candidate_nll.toFixed(4)} ·{" "}
            <strong>Delta NLL</strong>{" "}
            {learnerReport.candidate_minus_baseline_nll.toFixed(4)} ·{" "}
            <strong>Holdout MCC</strong> {learnerReport.holdout_mcc.toFixed(3)} ·{" "}
            <strong>Accuracy</strong> {(learnerReport.holdout_accuracy * 100).toFixed(1)}%
          </p>
          <ul>
            {learnerReport.predictions.map((row) => (
              <li key={row.index}>
                Case #{row.index + 1} · expected <code>{row.label}</code> ·
                predicted <code>{row.predicted_label}</code> · candidate NLL{" "}
                {row.candidate_nll.toFixed(4)} vs baseline{" "}
                {row.baseline_nll.toFixed(4)} · {row.correct ? "correct" : "missed"}
              </li>
            ))}
          </ul>
        </section>
      )}
    </section>
  );
}
