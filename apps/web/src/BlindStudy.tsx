import { useRef, useState } from "react";
import { api } from "./types";
import { readFile, amount, type Ticket, type Refund } from "./ShadowPilot";

type Header = {
  study_id: string;
  revision: number;
  enrolled: number;
  reviewed: number;
  status: string;
};
type Judgment = {
  routing: string;
  reason: string;
  at: string;
  actor: string;
  revision: number;
};
type Case = {
  case_id: string;
  evidence_hash: string;
  reference: string;
  merchant_id: string;
  tickets: Ticket[];
  refunds: Refund[];
  revision: number;
  editable: boolean;
  own_judgment: Judgment | null;
};
type Evidence = Header & {
  tickets_as_of: string;
  billing_as_of: string;
  cases: Case[];
};
type Rate = { value: number; lower: number; upper: number; n: number } | null;
type Score = {
  tp: number;
  tn: number;
  fp: number;
  fn: number;
  mcc: number;
  insufficient_support: boolean;
  precision: Rate;
  recall: Rate;
};
type Time = {
  support_seconds: number;
  finance_seconds: number;
  total_seconds: number;
};
type Stats = {
  enrolled: number;
  pending: number;
  uncertain: number;
  missing_incumbent: number;
  paired: number;
  paired_exceptions: number;
  timed_exceptions: number;
  incumbent: Score | null;
  vaultops: Score | null;
  time: {
    incumbent: Time;
    vaultops: Time;
    saved_seconds: number;
    reduction: number | null;
  } | null;
};
type Result = {
  overall: Stats;
  merchants: Record<string, Stats>;
  protocol: { workflow: string; eligibility: string; cohort_ref: string };
  seal_reason: string;
  cases: {
    case_id: string;
    reference: string;
    merchant_id: string;
    incumbent: string | null;
    vaultops: string;
    judgment: string | null;
    observation_reference: string | null;
    adjudication_receipt: {
      record_id: string;
      digest: string;
      version: "vaultops-adjudication.v1";
      source_family_id: string;
    } | null;
    history: Judgment[];
  }[];
};
type Telemetry = {
  enrollments: number;
  evidence_opened: number;
  judgments_recorded: number;
  seals: number;
  exports: number;
  rejections: number;
};
const endpoint = "vaultops/studies";
function rate(value: Rate) {
  return value
    ? `${(value.value * 100).toFixed(1)}% (95% interval ${(value.lower * 100).toFixed(1)}–${(value.upper * 100).toFixed(1)}%, n=${value.n})`
    : "Insufficient observations";
}

function Comparison({ s }: { s: Stats }) {
  return (
    <section>
      <p>
        Compared both workflows on {s.paired} of {s.enrolled} enrolled cases · {s.pending} awaiting
        judgment · {s.uncertain} uncertain · {s.missing_incumbent} missing
        workflow decisions
      </p>
      {(
        [
          ["Existing workflow", s.incumbent],
          ["VaultOps rules", s.vaultops],
        ] as const
      ).map(([label, score]) => (
        <div key={label}>
          <h4>{label}</h4>
          {score ? (
            <>
              <p>
                Missed exceptions {score.fn} · Unnecessary flags {score.fp} ·
                MCC {score.mcc.toFixed(3)}
                {score.insufficient_support && " (limited class support)"}
              </p>
              <p>
                Precision {rate(score.precision)} · Recall {rate(score.recall)}
              </p>
            </>
          ) : (
            <p>No paired judgments yet.</p>
          )}
        </div>
      ))}
      <p>
        Handling time recorded for {s.timed_exceptions} of {s.paired_exceptions}{" "}
        paired exceptions.
      </p>
      {s.time && (
        <>
          <p>
            Existing workflow: support {s.time.incumbent.support_seconds}s +
            finance {s.time.incumbent.finance_seconds}s. VaultOps: support{" "}
            {s.time.vaultops.support_seconds}s + finance{" "}
            {s.time.vaultops.finance_seconds}s.
          </p>
          <p>
            {s.time.saved_seconds === 0 ? "Both workflows took the same total time." :
              `VaultOps took ${Math.abs(s.time.saved_seconds)}s ${s.time.saved_seconds > 0 ? "less" : "more"} active handling time` +
              (s.time.reduction === null ? "." : ` (${Math.abs(100 * s.time.reduction).toFixed(1)}%).`)}
          </p>
        </>
      )}
    </section>
  );
}

function ReviewCase({
  item,
  busy,
  save,
}: {
  item: Case;
  busy: boolean;
  save: (c: Case, routing: string, reason: string) => void;
}) {
  const [routing, setRouting] = useState(item.own_judgment?.routing ?? "");
  const [reason, setReason] = useState(item.own_judgment?.reason ?? "");
  return (
    <details className="shadow-case">
      <summary>
        {item.merchant_id} / {item.reference} ·{" "}
        {item.revision ? "Judgment recorded" : "Needs judgment"}
      </summary>
      <h3>Support evidence</h3>
      {!item.tickets.length && <p>No linked ticket.</p>}
      {item.tickets.map((t) => (
        <p key={t.ticket_id}>
          <b>{t.ticket_id}</b> · {t.status} · {t.promise} · {amount(t)} ·{" "}
          {t.updated_at}
          <br />
          Charge {t.charge_id ?? "unlinked"} · Claim {t.claim_id ?? "unlinked"}
          <br />
          {t.summary}
        </p>
      ))}
      <h3>Billing evidence</h3>
      {!item.refunds.length && <p>No linked refund.</p>}
      {item.refunds.map((r) => (
        <p key={r.refund_id}>
          <b>{r.refund_id}</b> · {r.status} · {amount(r)} · {r.updated_at}
          <br />
          Charge {r.charge_id} · Claim {r.claim_id ?? "unlinked"}
        </p>
      ))}
      {item.editable ? (
        <fieldset disabled={busy}>
          <label>
            Independent judgment
            <select
              value={routing}
              onChange={(e) => setRouting(e.target.value)}
            >
              <option value="">Select a judgment</option>
              <option value="matched">Obligation matched</option>
              <option value="review">Needs review</option>
              <option value="uncertain">Insufficient evidence</option>
            </select>
          </label>
          <label>
            Evidence and rationale
            <textarea
              maxLength={1200}
              value={reason}
              onChange={(e) => setReason(e.target.value)}
            />
          </label>
          <button
            disabled={!routing || !reason.trim()}
            onClick={() => save(item, routing, reason.trim())}
          >
            Record independent judgment
          </button>
        </fieldset>
      ) : (
        item.own_judgment && (
          <p>
            Your judgment: {item.own_judgment.routing} ·{" "}
            {item.own_judgment.reason}
          </p>
        )
      )}
    </details>
  );
}

export function BlindStudy({ reviewer }: { reviewer: boolean }) {
  const [id, setId] = useState(""),
    [studies, setStudies] = useState<{ study_id: string; status: string }[]>(
      [],
    ),
    [cursor, setCursor] = useState<string | null>(null);
  const [header, setHeader] = useState<Header>(),
    [evidence, setEvidence] = useState<Evidence>(),
    [result, setResult] = useState<Result>(),
    [telemetry, setTelemetry] = useState<Telemetry>();
  const [tickets, setTickets] = useState<File>(),
    [billing, setBilling] = useState<File>(),
    [protocol, setProtocol] = useState<File>();
  const [sealReason, setSealReason] = useState(""),
    [busy, setBusy] = useState(false),
    [error, setError] = useState("");
  const intent = useRef("");
  async function act(work: () => Promise<void>) {
    setBusy(true);
    setError("");
    try {
      await work();
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setBusy(false);
    }
  }
  const readSnapshots = async () => ({
    tickets: await readFile(tickets!),
    billing: await readFile(billing!),
  });
  async function list(after: string | null = null) {
    const page = await api(
      endpoint + (after ? "?after=" + encodeURIComponent(after) : ""),
    );
    setStudies(after ? [...studies, ...page.studies] : page.studies);
    setCursor(page.next_after);
  }
  function reset() {
    setHeader(undefined);
    setEvidence(undefined);
    setResult(undefined);
    setSealReason("");
    setTelemetry(undefined);
  }
  async function select(value: string) {
    reset();
    setId(value);
    if (value) setHeader(await api(endpoint + "/" + value));
  }
  async function enroll() {
    const snapshots = await readSnapshots(),
      plan = await readFile(protocol!);
    if (!intent.current)
      intent.current = crypto.randomUUID().replaceAll("-", "");
    const study = await api(endpoint, {
      study_id: intent.current,
      snapshots,
      protocol: plan,
    });
    reset();
    setId(study.study_id);
    setHeader(study);
    await list();
  }
  async function reopen() {
    const value = await api(
      endpoint + "/" + id + "/evidence",
      await readSnapshots(),
    );
    setEvidence(value);
    setHeader(value);
  }
  function save(c: Case, routing: string, reason: string) {
    void act(async () => {
      await api(endpoint + "/" + id + "/judgments", {
        case_id: c.case_id,
        evidence_hash: c.evidence_hash,
        expected_revision: c.revision,
        routing,
        reason,
      });
      await reopen();
    });
  }
  return (
    <section className="card shadow">
      <h2>
        {reviewer ? "Independent case review" : "Blinded pilot comparison"}
      </h2>
      <fieldset disabled={busy}>
        <div className="actions">
          <button onClick={() => act(() => list())}>List studies</button>
          {cursor && (
            <button onClick={() => act(() => list(cursor))}>
              More studies
            </button>
          )}
        </div>
        <label>
          Study
          <select
            aria-label="Study"
            value={id}
            onChange={(e) => act(() => select(e.target.value))}
          >
            <option value="">Select a study</option>
            {id && !studies.some((s) => s.study_id === id) && (
              <option value={id}>{id}</option>
            )}
            {studies.map((s) => (
              <option key={s.study_id} value={s.study_id}>
                {s.study_id} · {s.status}
              </option>
            ))}
          </select>
        </label>
        <p>
          {reviewer
            ? "Open the original enrolled exports to inspect the source records."
            : "Enroll every case in the supplied exports. The protocol file supplies eligibility, recorded workflow decisions and measured handling times."}
        </p>
        <label>
          Study support export
          <input
            type="file"
            accept=".json"
            onChange={(e) => {
              setTickets(e.target.files?.[0]);
              setEvidence(undefined);
              intent.current = "";
            }}
          />
        </label>
        <label>
          Study billing export
          <input
            type="file"
            accept=".json"
            onChange={(e) => {
              setBilling(e.target.files?.[0]);
              setEvidence(undefined);
              intent.current = "";
            }}
          />
        </label>
        {!reviewer && (
          <>
            <label>
              Study protocol and observations
              <input
                type="file"
                accept=".json"
                onChange={(e) => {
                  setProtocol(e.target.files?.[0]);
                  intent.current = "";
                }}
              />
            </label>
            <a href="/shadow/study-protocol.json" download>
              Download synthetic protocol example
            </a>
            <button
              disabled={!tickets || !billing || !protocol}
              onClick={() => act(enroll)}
            >
              Enroll cohort
            </button>
          </>
        )}
        {reviewer && (
          <button
            disabled={!id || !tickets || !billing}
            onClick={() => act(reopen)}
          >
            Open blinded evidence
          </button>
        )}
        {header && (
          <>
            <p>
              {header.enrolled} enrolled · {header.reviewed} judged ·{" "}
              {header.status}
            </p>
            {!reviewer && (
              <button
                onClick={() =>
                  act(async () => setHeader(await api(endpoint + "/" + id)))
                }
              >
                Refresh cohort counts
              </button>
            )}
            {!reviewer && (
              <button
                onClick={() =>
                  act(async () =>
                    setTelemetry(await api(endpoint + "/" + id + "/telemetry")),
                  )
                }
              >
                View pilot telemetry
              </button>
            )}
            {!reviewer && header.status === "open" && (
              <>
                <label>
                  Reason for closing enrollment and judgments
                  <input
                    value={sealReason}
                    maxLength={1200}
                    onChange={(e) => setSealReason(e.target.value)}
                  />
                </label>
                <button
                  disabled={!sealReason.trim()}
                  onClick={() =>
                    act(async () => {
                      setHeader(
                        await api(endpoint + "/" + id + "/seal", {
                          expected_revision: header.revision,
                          reason: sealReason.trim(),
                        }),
                      );
                      setResult(await api(endpoint + "/" + id + "/results"));
                    })
                  }
                >
                  Seal judgments and compare
                </button>
              </>
            )}
            {!reviewer && header.status === "sealed" && (
              <button
                onClick={() =>
                  act(async () =>
                    setResult(await api(endpoint + "/" + id + "/results")),
                  )
                }
              >
                View sealed results
              </button>
            )}
          </>
        )}
      </fieldset>
      {error && <p role="alert">{error}</p>}
      {telemetry && (
        <section aria-label="Pilot telemetry" className="telemetry-summary">
          <h3>Pilot operations</h3>
          <p>
            {telemetry.enrollments} enrollments · {telemetry.evidence_opened} evidence opens ·{" "}
            {telemetry.judgments_recorded} judgments · {telemetry.seals} seals ·{" "}
            {telemetry.exports} exports · {telemetry.rejections} rejected requests
          </p>
        </section>
      )}
      {evidence && (
        <>
          <p>
            Support as of {evidence.tickets_as_of} · Billing as of{" "}
            {evidence.billing_as_of}
          </p>
          {evidence.cases.map((c) => (
            <ReviewCase
              key={id + c.case_id + c.revision}
              item={c}
              busy={busy}
              save={save}
            />
          ))}
        </>
      )}
      {result && (
        <section>
          <h3>Paired workflow results</h3>
          <p>
            {result.protocol.workflow} · {result.protocol.cohort_ref} ·{" "}
            {result.protocol.eligibility}
          </p>
          <Comparison s={result.overall} />
          <p>
            Intervals assume independent cases. Merchant-level results help
            identify concentration. Times are paired observations; they do not
            establish a causal saving.
          </p>
          {Object.entries(result.merchants).map(([m, s]) => (
            <details key={m}>
              <summary>Merchant {m}</summary>
              <Comparison s={s} />
            </details>
          ))}
          <p>Sealed because: {result.seal_reason}</p>
          {result.cases.map((c) => (
            <details key={c.case_id}>
              <summary>
                {c.merchant_id} / {c.reference} ·{" "}
                {c.judgment ?? "Needs judgment"}
              </summary>
              <p>
                Existing workflow: {c.incumbent ?? "Missing"} · VaultOps:{" "}
                {c.vaultops} · Independent judgment: {c.judgment ?? "Pending"}
              </p>
              {c.observation_reference && (
                <p>Observation {c.observation_reference}</p>
              )}
              {c.adjudication_receipt && (
                <p>
                  Independently reviewed receipt: {c.adjudication_receipt.record_id} ·{" "}
                  {c.adjudication_receipt.digest}
                </p>
              )}
              {c.history.map((j) => (
                <p key={j.revision}>
                  {j.actor} · {j.at} · {j.routing} · {j.reason}
                </p>
              ))}
            </details>
          ))}
        </section>
      )}
    </section>
  );
}
