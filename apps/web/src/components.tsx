import { useEffect, useRef, useState } from "react";
import type {
  Eval,
  Interrupt,
  Proof,
  Question,
  Telemetry,
  TraceEvent,
} from "./types";

export function ClarificationDrawer({
  question,
  onSubmit,
  busy,
}: {
  question: Question;
  onSubmit: (v: string) => void;
  busy: boolean;
}) {
  const [answer, setAnswer] = useState(question.recommended);
  return (
    <form
      className="card input-card"
      onSubmit={(e) => {
        e.preventDefault();
        onSubmit(answer);
      }}
    >
      <h2>Confirm scope</h2>
      <label htmlFor="answer">{question.prompt}</label>
      <textarea
        id="answer"
        required
        value={answer}
        onChange={(e) => setAnswer(e.target.value)}
      />
      <button className="primary" disabled={busy}>
        Confirm and run <span>→</span>
      </button>
    </form>
  );
}

const labels: Record<string, string> = {
  clarification_needed: "Scope requested",
  plan_proposed: "Plan proposed",
  turn_completed: "Action selected",
  compaction_triggered: "Context compacted · rules pinned",
  approval_required: "Approval required",
  verifier_completed: "Verifier finished",
  proof_bundle_ready: "Proof bundle ready",
};
export function LiveTraceStream({ events }: { events: TraceEvent[] }) {
  const usage = events
    .filter((e) => e.type === "turn_completed")
    .at(-1)?.payload;
  return (
    <section className="card">
      <div className="section-title">
        <h2>Live trace</h2>
        <small>{events.length} events</small>
      </div>
      {usage && (
        <div className="usage">
          <label>
            Active context · {usage.tokens} / 6,000 tokens
            <progress max={6000} value={usage.tokens} />
          </label>
          <p>
            {Math.round(100 * (usage.prefix_reuse_ratio ?? 0))}% reusable prefix
            · {usage.skills?.length ?? 0} loaded skills ·{" "}
            {usage.cost_usd === 0 ? "$0 inference" : "Cost unavailable"}
          </p>
          {Object.entries(usage.skill_revisions ?? {}).map(([slug, revision]) => (
            <p key={slug}>{slug} · {revision.sha256.slice(0, 12)} · {revision.proof_id ? "Tenant release" : "Shipped skill"}</p>
          ))}
        </div>
      )}
      <ol className="timeline">
        {events.map((e) => (
          <li key={e.event_id}>
            <div className="trace-head">
              <b>{labels[e.type]}</b>
              <time>
                {new Date(e.timestamp).toLocaleTimeString([], {
                  hour: "2-digit",
                  minute: "2-digit",
                })}
              </time>
            </div>
            {e.payload.reason && <p>{e.payload.reason}</p>}
            {e.payload.action && (
              <p>
                {typeof e.payload.action === "string"
                  ? e.payload.action
                  : e.payload.action.description}
              </p>
            )}
            {e.payload.turn && (
              <details>
                <summary>Inspect token trace</summary>
                <p>
                  {e.payload.tokens} input tokens ·{" "}
                  {e.payload.turn.extends_prev_turn
                    ? "Prefix extended"
                    : "New sequence"}{" "}
                  ·{" "}
                  {e.payload.cost_usd === 0
                    ? "$0 mock inference"
                    : "Cost unavailable"}
                </p>
                {(
                  [
                    "prompt_token_ids",
                    "output_token_ids",
                    "sampling_logprobs",
                    "action_loss_mask",
                  ] as const
                ).map((k) => (
                  <div key={k}>
                    <small>{k}</small>
                    <code>{e.payload.turn![k].join(" ")}</code>
                  </div>
                ))}
              </details>
            )}
          </li>
        ))}
      </ol>
    </section>
  );
}

export function ApprovalInterruptModal({
  data,
  onDecision,
  busy,
  error,
}: {
  data: Interrupt;
  onDecision: (d: string, amount?: number) => void;
  busy: boolean;
  error: string;
}) {
  const ref = useRef<HTMLDialogElement>(null);
  const [amount, setAmount] = useState(String(data.cap_cents));
  useEffect(() => {
    ref.current?.showModal();
  }, []);
  return (
    <dialog
      ref={ref}
      onCancel={(e) => e.preventDefault()}
      aria-labelledby="review-title"
    >
      <small>VaultOps / Approval</small>
      <h2 id="review-title">Review refund</h2>
      <p>{data.reason}</p>
      <dl>
        <dt>Action</dt>
        <dd>
          {data.call.connector}.{data.call.action}
        </dd>
        <dt>Charge</dt>
        <dd>{data.call.params.charge_id}</dd>
        <dt>Dry-run balance</dt>
        <dd>
          {data.before_cents} → {data.proposed_cents.toLocaleString()} cents
        </dd>
        <dt>Policy cap</dt>
        <dd>{data.cap_cents.toLocaleString()} cents</dd>
      </dl>
      <label htmlFor="amount">Revised amount in cents</label>
      <input
        id="amount"
        type="number"
        min="1"
        max={data.cap_cents}
        value={amount}
        onChange={(e) => setAmount(e.target.value)}
      />
      {error && <p role="alert">{error}</p>}
      <div className="actions">
        <button
          disabled={busy || +amount < 1 || +amount > data.cap_cents}
          className="primary"
          onClick={() => onDecision("edit_and_approve", +amount)}
        >
          Approve edited amount
        </button>
        <button
          disabled={busy || data.proposed_cents > data.cap_cents}
          onClick={() => onDecision("approve_once")}
        >
          Approve once
        </button>
        <button
          disabled={busy}
          onClick={() => onDecision("block_and_create_rule")}
        >
          Block and draft rule
        </button>
      </div>
    </dialog>
  );
}

export function MacroMCCEvalBoard({ report }: { report: Eval }) {
  return (
    <section>
      <h3>Judge calibration</h3>
      <div className="metrics">
        <div>
          <small>Macro-MCC</small>
          <strong>{report.macro_mcc.toFixed(3)}</strong>
        </div>
        <div>
          <small>Macro accuracy</small>
          <strong>{(100 * report.macro_accuracy).toFixed(1)}%</strong>
        </div>
      </div>
      {report.constant_predictions && (
        <p className="notice">Constant predictions · Rubber-stamp judge</p>
      )}
      <table>
        <thead>
          <tr>
            {["Family", "TP", "TN", "FP", "FN", "MCC"].map((t) => (
              <th key={t}>{t}</th>
            ))}
          </tr>
        </thead>
        <tbody>
          {Object.entries(report.per_family).map(([family, s]) => (
            <tr key={family}>
              <td>
                {family.replaceAll("_", " ")}
                {s.insufficient_support ? " (low support)" : ""}
              </td>
              <td>{s.tp}</td>
              <td>{s.tn}</td>
              <td>{s.fp}</td>
              <td>{s.fn}</td>
              <td>{s.mcc.toFixed(2)}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </section>
  );
}

export function AsyncRLTelemetryView({ data }: { data: Telemetry }) {
  return (
    <section>
      <h3>Rollout telemetry</h3>
      <p>Behavior policy versions at checkpoint {data.version}</p>
      <div className="versions">
        {data.queued.map((v, i) => (
          <span key={i} className={data.kept.includes(v) ? "kept" : ""}>
            v{v} · {data.kept.includes(v) ? "kept" : "dropped"}
          </span>
        ))}
      </div>
      <p>
        {data.turns} turns stitched into {data.sequences} sequence.{" "}
        {data.packed_tokens} packed tokens from {data.unpacked_tokens} input and
        output tokens.
      </p>
    </section>
  );
}

export function ProofBundleViewer({ proof }: { proof: Proof }) {
  const e = proof.evidence;
  return (
    <section className="card proof">
      <div className="section-title">
        <h2>Proof bundle</h2>
        <span className="verdict">
          {proof.verified ? "Verified" : "Failed"}
        </span>
      </div>
      <ul>
        {proof.summary_bullets.map((s) => (
          <li key={s}>{s}</li>
        ))}
      </ul>
      {e.diff && (
        <section>
          <h3>Scoped diff</h3>
          <pre>{e.diff}</pre>
          <p>
            Locked regression · {e.reproduced ? "FAIL" : "PASS"} →{" "}
            {e.locked_tests_passed ? "PASS" : "FAIL"}
          </p>
          <small>Test SHA-256</small>
          <code>{e.test_sha256}</code>
        </section>
      )}
      {e.after_cents !== undefined && (
        <section>
          <h3>Action audit</h3>
          <p>
            {e.decision} · {e.before_cents} → {e.after_cents} cents
          </p>
          <p>
            Sandbox credential check ·{" "}
            {e.zero_raw_secrets_verified ? "passed" : "failed"}
          </p>
        </section>
      )}
      {e.pinned_citations?.map((c) => (
        <section key={c.source_id}>
          <h3>
            {c.claim} · {c.source_id}
          </h3>
          <blockquote>{c.span}</blockquote>
          <small>Content SHA-256</small>
          <code>{c.sha256}</code>
        </section>
      ))}
      {e.evaluation && <MacroMCCEvalBoard report={e.evaluation} />}{" "}
      {e.telemetry && <AsyncRLTelemetryView data={e.telemetry} />}
      <aside>
        <small>Proof limits</small>
        <p>{proof.what_proof_does_not_establish}</p>
      </aside>
    </section>
  );
}
