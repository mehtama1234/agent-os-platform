import { useCallback, useEffect, useState } from "react";
import swarmBenchmarkProofRaw from "./generated/swarm-benchmark-proof.json";
import "./guide.css";

/* ADR-270 / ADR-275: Guide-Grade Interactive 4-Plane × 4-Product Platform Blueprint (/platform)
   and Verified Swarm Runtime Proof Sheet (DWG AOS-SWM-01).
   Reuses ./guide.css (Fraunces / Inter Tight / JetBrains Mono architectural drawing aesthetic).
   Issues read-only GET requests to /healthz, /readyz, /v1/session, and /v1/platform/slo. */

type SwarmProofBundle = {
  run_id: string;
  status: "passed" | "blocked_stage_gate";
  total_steps: number;
  forced_pivots_triggered: number;
  rerun_to_pivot_ratio: number;
  blocked_parallel_writers: number;
  blocked_contaminated_reviewers: number;
  facts_promoted_count: number;
  task_ledger_revision: number;
  stage_gate_passed: boolean;
  failed_floors: Record<string, number[]>;
  evidence_class: string;
  bundle_sha256: string;
};

type SwarmBenchmarkProof = {
  schema_version: string;
  evidence_class: string;
  external_m5_acceptance: string;
  scenario_count: number;
  all_invariants_verified: boolean;
  scenarios: {
    id: string;
    title: string;
    invariant: string;
    expected_status: "passed" | "blocked_stage_gate";
    bundle: SwarmProofBundle;
  }[];
  suite_sha256: string;
};

const SWARM_BENCHMARK_PROOF = swarmBenchmarkProofRaw as unknown as SwarmBenchmarkProof;

type Health = { status: string; environment: string };
type Session = { tenant_id: string; skills?: { slug: string }[] };
type Slo = {
  window_minutes: number;
  request_count: number;
  server_error_count: number;
  server_error_rate: number;
  mean_duration_ms: number;
  max_duration_ms: number;
  review_queue_depth: number | null;
  import_age_seconds: number | null;
  alert_evaluation?: { state: string };
};
type Readings = { health: Health; ready: Health; session: Session; slo: Slo };
type ReadingState =
  | { kind: "loading" }
  | { kind: "error"; message: string }
  | { kind: "ready"; data: Readings };

export type BlueprintNodeId =
  | "plane1"
  | "plane2"
  | "plane3"
  | "plane4"
  | "forgeproof"
  | "vaultops"
  | "citedesk"
  | "scottystudio";

type ModuleRef = {
  path: string;
  adr?: string;
  note: string;
};

type BlueprintNode = {
  id: BlueprintNodeId;
  kind: "plane" | "product";
  code: string;
  tabLabel: string;
  title: string;
  hostedHeld: boolean;
  hostedGateNote: string;
  plainRole: string;
  deepWhyQuestion: string;
  deepWhyAnswer: string;
  modules: ModuleRef[];
  workspaceHref: string;
  workspaceLabel: string;
  liveReading: (data: Readings) => string;
};

const HELD_BADGE = "503 held · M4/M5 gate";
const HELD_DISCLOSURE = "69 of 101 ops held pending external M4/M5 field evidence";

const BLUEPRINT_NODES: BlueprintNode[] = [
  {
    id: "plane1",
    kind: "plane",
    code: "01",
    tabLabel: "Plane 1 · Execution Substrate",
    title: "Plane 1 · Execution Substrate",
    hostedHeld: false,
    hostedGateNote: "Active locally for session skill registration and sandboxed tool dispatch; hosted multi-tenant egress routes remain gated behind M4/M5 checks.",
    plainRole: "Runs each agent tool call inside an isolated box and inspects every outbound message before it leaves the boundary.",
    deepWhyQuestion: "Why isolate every tool call and inspect outbound bytes instead of trusting prompt instructions?",
    deepWhyAnswer: "Prompt text cannot stop a compromised tool call from reading secrets or contacting unapproved hosts; only a hard boundary around execution and egress enforces what can leave.",
    modules: [
      { path: "packages/plane1_execution/privacy_guard.py", note: "Contextual Integrity egress check" },
      { path: "packages/plane1_execution/security_proxy.py", note: "Outbound request policy enforcement" },
      { path: "packages/plane1_execution/microvm_sandbox.py", note: "Isolated execution boundary" },
      { path: "packages/plane1_execution/skill_registry.py", note: "Signed skill manifest loading" },
      { path: "packages/plane2_verification/vllm_tito_proxy.py", note: "Exact word-piece history capture proxy (tito_proxy.py)" },
    ],
    workspaceHref: "/workspace",
    workspaceLabel: "Open in Workspace",
    liveReading: (d) =>
      `${d.session.skills?.length ?? 0} skill${(d.session.skills?.length ?? 0) === 1 ? "" : "s"} registered · readyz ${d.ready.status}`,
  },
  {
    id: "plane2",
    kind: "plane",
    code: "02",
    tabLabel: "Plane 2 · Verification & Exact History",
    title: "Plane 2 · Verification & Exact History",
    hostedHeld: true,
    hostedGateNote: "Hosted verifier-cage and distillation trigger endpoints return 503 held until external M4/M5 field evidence is signed off.",
    plainRole: "Checks every proposed change against locked tests in a clean cage and measures whether the same task passes across repeated trials.",
    deepWhyQuestion: "Why require repeated locked-cage passes instead of accepting a single green run?",
    deepWhyAnswer: "A single lucky trial hides brittle steps; measuring balanced pass/fail accuracy and repeat-run reliability (passing several times in a row) exposes flaky policies before they reach live work.",
    modules: [
      { path: "packages/plane2_verification/verifier_cages/base.py", adr: "ADR-014", note: "ForgeProof locked verifier cage" },
      { path: "packages/plane2_verification/macro_mcc.py", note: "Balanced pass/fail verifier calibration" },
      { path: "packages/plane2_verification/reliability.py", note: "Repeat-run (k-in-a-row) consistency check" },
      { path: "packages/plane2_verification/tito_gateway.py", note: "Exact word-piece input/output capture gateway" },
      { path: "packages/plane2_verification/vllm_tito_proxy.py", note: "Model server exact-history proxy (tito_proxy.py)" },
    ],
    workspaceHref: "/workspace",
    workspaceLabel: "Open in Workspace",
    liveReading: (d) =>
      `healthz ${d.health.status} · hosted verifier triggers 503 held`,
  },
  {
    id: "plane3",
    kind: "plane",
    code: "03",
    tabLabel: "Plane 3 · Self-Improving Flywheel",
    title: "Plane 3 · Self-Improving Flywheel",
    hostedHeld: true,
    hostedGateNote: "Hosted training, promotion, and autonomous rollout routes return 503 held pending external M4/M5 field evidence.",
    plainRole: "Turns verified traces into candidate skill and policy updates, while blocking any update that shifts behavior without held-out proof.",
    deepWhyQuestion: "Why split evidence ledgers and guard pivots before promoting a new agent policy?",
    deepWhyAnswer: "Without a separate held-out ledger and a pivot guard, an agent can overfit to yesterday's proxy score and silently break on real tasks.",
    modules: [
      { path: "packages/plane3_flywheel/pivot_guard.py", adr: "ADR-265", note: "Blocks unverified policy pivots" },
      { path: "packages/plane3_flywheel/dual_ledger.py", adr: "ADR-266", note: "Separates training and held-out proof ledgers" },
      { path: "packages/plane3_flywheel/gepa_evolver.py", adr: "ADR-258", note: "Guided prompt and skill evolution" },
      { path: "packages/plane3_flywheel/fast_loop.py", note: "Bounded-staleness rollout loop" },
      { path: "packages/plane3_flywheel/promotion_gate.py", note: "Release gate before traffic shift" },
    ],
    workspaceHref: "/workspace",
    workspaceLabel: "Open in Workspace",
    liveReading: (d) =>
      `Service alerts: ${d.slo.alert_evaluation?.state ?? "not wired"} · hosted flywheel 503 held`,
  },
  {
    id: "plane4",
    kind: "plane",
    code: "04",
    tabLabel: "Plane 4 · Surface & API",
    title: "Plane 4 · Surface & API",
    hostedHeld: false,
    hostedGateNote: "Active web surface serving 32 of 101 operations; the remaining 69 operations answer 503 held behind the external M4/M5 gate.",
    plainRole: "Serves live traces, decision replays, editorial boards, and the research library over a single auditable web surface.",
    deepWhyQuestion: "Why tie the operator interface directly to replayable traces and live service status?",
    deepWhyAnswer: "When operators inspect the exact event log and live service-health counters rather than static slide claims, missing endpoints and stalled queues stay visible.",
    modules: [
      { path: "apps/api/routers/*", adr: "ADR-272", note: "Modular web routers (health, service telemetry, session, shadow pilots, skills)" },
      { path: "apps/api/production_middleware.py", adr: "ADR-272", note: "Live per-tenant and global traffic-limit protection (TenantConcurrencyBulkhead)" },
      { path: "scripts/run_worker.py", adr: "ADR-272", note: "Dedicated background worker split from stateless web servers" },
      { path: "tests/unit/test_architecture_boundaries.py", adr: "ADR-271/272", note: "0-violation code-structure check (core packages never depend on web apps)" },
      { path: "packages/plane4_surface/decision_replay.py", note: "Deterministic trace replay backend" },
      { path: "apps/web/src/DecisionReplay.tsx", note: "Step-by-step trace replay view" },
      { path: "apps/web/src/SignalDeskBoards.tsx", note: "Signal Desk operational boards" },
      { path: "apps/web/src/SwarmGovernancePanel.tsx", adr: "ADR-273", note: "Interactive Swarm Governance Control Plane (ADR-265/266)" },
      { path: "apps/web/src/KnowledgeLibrary.tsx", note: "Courses, briefs, atlas, and labs" },
      { path: "apps/web/src/PlatformBlueprint.tsx", adr: "ADR-270", note: "Interactive 4-Plane × 4-Product blueprint" },
    ],
    workspaceHref: "/workspace",
    workspaceLabel: "Open in Workspace",
    liveReading: (d) =>
      `healthz ${d.health.status} · ${d.slo.request_count} requests (${d.slo.window_minutes}m) · mean ${d.slo.mean_duration_ms.toFixed(1)} ms · traffic limits live`,
  },
  {
    id: "forgeproof",
    kind: "product",
    code: "P1",
    tabLabel: "P1 · ForgeProof",
    title: "P1 · ForgeProof",
    hostedHeld: false,
    hostedGateNote: "Workspace fixture and local verification runs are active; hosted autonomous merge routes remain 503 held behind M4/M5.",
    plainRole: "Repairs software defects inside a locked test cage and attaches a signed proof bundle to every proposed patch.",
    deepWhyQuestion: "Why lock the test suite inside a separate cage from the coding agent?",
    deepWhyAnswer: "If the agent can edit the test suite, it can pass by weakening the check instead of fixing the bug; locking the cage forces the patch to satisfy the original contract.",
    modules: [
      { path: "packages/products/forgeproof/", note: "ForgeProof product vertical" },
      { path: "packages/plane2_verification/verifier_cages/base.py", adr: "ADR-014", note: "Locked verifier cage contract" },
      { path: "apps/web/src/ForgeProofPilot.tsx", note: "ForgeProof operator surface" },
    ],
    workspaceHref: "/workspace?product=forgeproof",
    workspaceLabel: "Open ForgeProof in Workspace",
    liveReading: (d) =>
      `Workspace active · tenant ${d.session.tenant_id} · healthz ${d.health.status}`,
  },
  {
    id: "vaultops",
    kind: "product",
    code: "P2",
    tabLabel: "P2 · VaultOps",
    title: "P2 · VaultOps",
    hostedHeld: true,
    hostedGateNote: "Shadow and blind-study workspace flows are active; live financial write-back remains 503 held pending external M4/M5 field evidence.",
    plainRole: "Evaluates refund and account actions against written policy in a disposable ledger before a human approves any real write.",
    deepWhyQuestion: "Why run operational decisions in shadow and blind-study ledgers before live writes?",
    deepWhyAnswer: "Real account writes are costly to undo; comparing agent proposals against human decisions on a disposable ledger measures disagreement before money moves.",
    modules: [
      { path: "packages/products/vaultops/", note: "VaultOps policy and ledger vertical" },
      { path: "packages/plane3_flywheel/vaultops_receipts.py", note: "Auditable decision receipts" },
      { path: "apps/web/src/ShadowPilot.tsx", note: "Shadow comparison operator view" },
      { path: "apps/web/src/BlindStudy.tsx", note: "Blind human-vs-agent review queue" },
    ],
    workspaceHref: "/workspace?product=vaultops",
    workspaceLabel: "Open VaultOps in Workspace",
    liveReading: (d) =>
      `Review queue: ${d.slo.review_queue_depth == null ? "not wired" : d.slo.review_queue_depth} · live write-back 503 held`,
  },
  {
    id: "citedesk",
    kind: "product",
    code: "P3",
    tabLabel: "P3 · CiteDesk",
    title: "P3 · CiteDesk",
    hostedHeld: false,
    hostedGateNote: "Evidence-traced filing inspection is active in Workspace; hosted batch ingestion routes remain 503 held behind M4/M5.",
    plainRole: "Traces every factual answer back to the exact filing passage and subsidiary exhibit that supports it.",
    deepWhyQuestion: "Why pin every claim to an exact document span instead of trusting a clean summary?",
    deepWhyAnswer: "Fluent summaries can blend numbers from different footnotes; span-level links let a reviewer verify the exact source line in seconds.",
    modules: [
      { path: "packages/products/citedesk/", note: "CiteDesk evidence review vertical" },
      { path: "packages/plane3_flywheel/evidence_verifier.py", note: "Claim-to-span verification" },
      { path: "apps/web/src/CiteDeskPilot.tsx", note: "CiteDesk citation audit view" },
    ],
    workspaceHref: "/workspace?product=citedesk",
    workspaceLabel: "Open CiteDesk in Workspace",
    liveReading: (d) =>
      `Workspace active · readyz ${d.ready.status} · ${d.slo.request_count} API calls`,
  },
  {
    id: "scottystudio",
    kind: "product",
    code: "P4",
    tabLabel: "P4 · ScottyStudio",
    title: "P4 · ScottyStudio",
    hostedHeld: true,
    hostedGateNote: "Judge calibration workspace is active; hosted GPU training and weight promotion jobs remain 503 held pending external M4/M5 field evidence.",
    plainRole: "Calibrates evaluation judges on held-out suites and inspects bounded-staleness rollout queues before updating weights.",
    deepWhyQuestion: "Why calibrate judges and bound rollout staleness before running policy updates?",
    deepWhyAnswer: "An uncalibrated judge rewards the wrong behavior, and stale rollouts push weights toward outdated policies; bounding both keeps updates grounded in current outcomes.",
    modules: [
      { path: "packages/products/scottystudio/", note: "ScottyStudio evaluation vertical" },
      { path: "packages/plane3_flywheel/fast_loop.py", note: "Bounded-staleness rollout queue" },
      { path: "packages/plane3_flywheel/async_grpo_trainer.py", note: "Asynchronous policy update loop" },
      { path: "apps/web/src/FastLoopStudio.tsx", note: "Fast-loop studio interface" },
      { path: "apps/web/src/SwarmGovernancePanel.tsx", adr: "ADR-273", note: "Interactive Swarm Governance Control Plane (ADR-265/266)" },
    ],
    workspaceHref: "/workspace?product=scottystudio",
    workspaceLabel: "Open ScottyStudio in Workspace",
    liveReading: (d) =>
      `Workspace active · hosted training jobs 503 held · healthz ${d.health.status}`,
  },
];

const PLANES = BLUEPRINT_NODES.filter((n) => n.kind === "plane");
const PRODUCTS = BLUEPRINT_NODES.filter((n) => n.kind === "product");

async function getJson<T>(path: string): Promise<T> {
  const r = await fetch(path, { headers: { Accept: "application/json" }, credentials: "same-origin" });
  if (!r.ok) {
    let detail = `${path} answered HTTP ${r.status}`;
    try {
      const body = await r.json();
      if (body?.detail) detail += `: ${String(body.detail)}`;
    } catch {
      /* not JSON */
    }
    throw new Error(detail);
  }
  return r.json() as Promise<T>;
}

function useReadings(windowMinutes: number) {
  const [state, setState] = useState<ReadingState>({ kind: "loading" });
  const load = useCallback(() => {
    setState({ kind: "loading" });
    Promise.all([
      getJson<Health>("/healthz"),
      getJson<Health>("/readyz"),
      getJson<Session>("/v1/session"),
      getJson<Slo>(`/v1/platform/slo?window_minutes=${windowMinutes}`),
    ])
      .then(([health, ready, session, slo]) => setState({ kind: "ready", data: { health, ready, session, slo } }))
      .catch((e: unknown) => setState({ kind: "error", message: e instanceof Error ? e.message : String(e) }));
  }, [windowMinutes]);
  useEffect(load, [load]);
  return { state, retry: load };
}

/* ---------- Isometric Drawing ---------- */
const CO = 0.8660254;
const C = {
  paper: "#fbf8f2",
  sand: "#ece4d5",
  line: "#dccfba",
  ink: "#211a16",
  muted: "#54493f",
  ctl: "#8f7d69",
  rust: "#9b4019",
  tint: "rgba(155,64,25,.14)",
};
const OX = 170;
const OY = 268;
const proj = (x: number, y: number, z: number): [number, number] => [
  OX + (x - y) * CO,
  OY + (x + y) / 2 - z,
];
const poly = (pts: [number, number][]) =>
  "M" + pts.map(([x, y]) => `${x.toFixed(1)} ${y.toFixed(1)}`).join("L") + "Z";

function IsoBox({
  x,
  y,
  z,
  a,
  b,
  h,
  focus,
  ghost,
}: {
  x: number;
  y: number;
  z: number;
  a: number;
  b: number;
  h: number;
  focus?: boolean;
  ghost?: boolean;
}) {
  const top = poly([proj(x, y, z + h), proj(x + a, y, z + h), proj(x + a, y + b, z + h), proj(x, y + b, z + h)]);
  const left = poly([proj(x, y + b, z + h), proj(x + a, y + b, z + h), proj(x + a, y + b, z), proj(x, y + b, z)]);
  const right = poly([proj(x + a, y, z + h), proj(x + a, y + b, z + h), proj(x + a, y + b, z), proj(x + a, y, z)]);
  const stroke = focus ? C.rust : ghost ? C.ctl : C.ink;
  const common = {
    stroke,
    strokeWidth: focus ? 2.2 : 1.5,
    strokeLinejoin: "round" as const,
    strokeDasharray: ghost && !focus ? "4 3" : undefined,
  };
  return (
    <g>
      <path d={left} fill={ghost ? "url(#plt-hatch)" : C.sand} {...common} />
      <path d={right} fill={ghost ? "url(#plt-hatch)" : C.line} {...common} />
      <path d={top} fill={ghost ? "url(#plt-hatch)" : C.paper} {...common} />
      {focus && <path d={top + left + right} fill={C.tint} pointerEvents="none" />}
    </g>
  );
}

function TitleBlock({ dwg, ops, status }: { dwg: string; ops: string; status: string }) {
  const cells: [string, string, number][] = [
    ["DWG", dwg, 0.34],
    ["REV", "A", 0.14],
    ["OPS", ops, 0.22],
    ["STATUS", status, 0.3],
  ];
  let x = 0;
  return (
    <svg
      viewBox="0 0 440 46"
      role="img"
      aria-label={`Title block ${cells.map((c) => `${c[0]} ${c[1]}`).join(", ")}`}
    >
      <rect x="0.75" y="0.75" width="438.5" height="44.5" fill={C.paper} stroke={C.ink} strokeWidth="1.5" />
      {cells.map(([k, v, w], i) => {
        const cx = x;
        x += w * 440;
        return (
          <g key={k}>
            {i > 0 && <path d={`M${cx} 0.75V45.25`} stroke={C.ink} />}
            <text
              x={cx + 8}
              y="17"
              fontFamily="'JetBrains Mono', monospace"
              fontSize="12"
              fill={C.muted}
              letterSpacing="0.8"
            >
              {k}
            </text>
            <text
              x={cx + 8}
              y="37"
              fontFamily="'JetBrains Mono', monospace"
              fontSize="13"
              fontWeight="500"
              fill={k === "STATUS" && (status === "LIVE" || status === "VERIFIED") ? C.rust : C.ink}
            >
              {v}
            </text>
          </g>
        );
      })}
    </svg>
  );
}

function InteractiveBlueprintModel({
  selectedId,
  onSelect,
  data,
}: {
  selectedId: BlueprintNodeId;
  onSelect: (id: BlueprintNodeId) => void;
  data: Readings | null;
}) {
  const A = 260;
  const B = 180;
  const H = 16;
  const GAP = 44;
  const topZ = (PLANES.length - 1) * GAP + H;

  return (
    <svg
      viewBox="0 0 820 500"
      role="img"
      aria-label="Interactive 4-Plane and 4-Product Platform Blueprint"
    >
      <defs>
        <pattern
          id="plt-hatch"
          width="8"
          height="8"
          patternUnits="userSpaceOnUse"
          patternTransform="rotate(45)"
        >
          <rect width="8" height="8" fill={C.paper} />
          <path d="M0 0V8" stroke={C.ctl} strokeWidth="1" />
        </pattern>
      </defs>

      {/* Base shadow */}
      <path
        d={poly([proj(-14, -14, 0), proj(A + 14, -14, 0), proj(A + 14, B + 14, 0), proj(-14, B + 14, 0)])}
        fill="rgba(58,46,38,.08)"
      />

      {/* 4 Planes */}
      {PLANES.map((plane, i) => {
        const z = i * GAP;
        const [ex, ey] = proj(A, 0, z + H / 2);
        const tx = OX + A * CO + 68;
        const isSelected = selectedId === plane.id;
        return (
          <g
            key={plane.id}
            data-node={plane.id}
            className="guide-drop"
            style={{ animationDelay: `${i * 60}ms`, cursor: "pointer" }}
            onClick={() => onSelect(plane.id)}
          >
            <IsoBox x={0} y={0} z={z} a={A} b={B} h={H} focus={isSelected} ghost={plane.hostedHeld} />
            <g className="lbl-wide">
              <path
                d={`M${ex.toFixed(1)} ${ey.toFixed(1)}H${tx - 8}`}
                stroke={isSelected ? C.rust : C.muted}
                strokeWidth={isSelected ? 1.8 : 1}
                fill="none"
              />
              <circle cx={ex} cy={ey} r={isSelected ? 3.5 : 2.5} fill={isSelected ? C.rust : C.muted} />
              <text
                x={tx}
                y={ey - 2}
                fontFamily="'JetBrains Mono', monospace"
                fontSize="13"
                fontWeight="500"
                fill={isSelected ? C.rust : C.ink}
              >
                {`${plane.code}  ${plane.title}`}
              </text>
              {plane.hostedHeld ? (
                <g>
                  <rect
                    x={tx}
                    y={ey + 7}
                    width={24}
                    height={12}
                    fill="url(#plt-hatch)"
                    stroke={isSelected ? C.rust : C.ctl}
                    strokeDasharray="3 2"
                  />
                  <text
                    x={tx + 32}
                    y={ey + 17}
                    fontFamily="'JetBrains Mono', monospace"
                    fontSize="12"
                    fill={C.muted}
                  >
                    {HELD_BADGE}
                  </text>
                </g>
              ) : (
                <text
                  x={tx}
                  y={ey + 17}
                  fontFamily="'Inter Tight', sans-serif"
                  fontSize="14"
                  fill={C.muted}
                >
                  {data ? plane.liveReading(data) : "reading live API…"}
                </text>
              )}
            </g>
          </g>
        );
      })}

      {/* 4 Product Towers */}
      {PRODUCTS.map((prod, i) => {
        const x = 16 + i * 62;
        const y = 24;
        const w = 42;
        const h = 48;
        const [lx, ly] = proj(x + w / 2, y + w / 2, topZ + h);
        const isSelected = selectedId === prod.id;
        return (
          <g
            key={prod.id}
            data-node={prod.id}
            className="guide-drop"
            style={{ animationDelay: `${(PLANES.length + i) * 60}ms`, cursor: "pointer" }}
            onClick={() => onSelect(prod.id)}
          >
            <IsoBox x={x} y={y} z={topZ} a={w} b={w} h={h} focus={isSelected} ghost={prod.hostedHeld} />
            <text
              x={lx}
              y={ly - 12}
              textAnchor="middle"
              fontFamily="'JetBrains Mono', monospace"
              fontSize="13"
              fontWeight="500"
              fill={isSelected ? C.rust : C.ink}
              className="lbl-wide"
            >
              {prod.code}
            </text>
          </g>
        );
      })}

      {/* Architectural Legend */}
      <g className="lbl-wide" transform="translate(462, 434)">
        <rect x="0" y="0" width="340" height="52" fill={C.paper} stroke={C.line} strokeWidth="1" />
        <rect x="12" y="11" width="18" height="10" fill={C.tint} stroke={C.rust} strokeWidth="1.5" />
        <text x="38" y="20" fontFamily="'JetBrains Mono', monospace" fontSize="11.5" fill={C.ink}>
          Selected plane or product tower (#9b4019)
        </text>
        <rect
          x="12"
          y="30"
          width="18"
          height="10"
          fill="url(#plt-hatch)"
          stroke={C.ctl}
          strokeDasharray="3 2"
        />
        <text x="38" y="39" fontFamily="'JetBrains Mono', monospace" fontSize="11.5" fill={C.muted}>
          503 held · external M4/M5 gate
        </text>
      </g>
    </svg>
  );
}

export function PlatformBlueprint() {
  const [selectedId, setSelectedId] = useState<BlueprintNodeId>("plane4");
  const { state, retry } = useReadings(60);
  const data = state.kind === "ready" ? state.data : null;
  const selected = BLUEPRINT_NODES.find((n) => n.id === selectedId) ?? BLUEPRINT_NODES[3];

  useEffect(() => {
    document.title = "Agent OS · Platform Blueprint";
  }, []);

  const titleStatus =
    state.kind === "ready" ? "LIVE" : state.kind === "error" ? "OFFLINE" : "READING";

  return (
    <div className="guide">
      <a className="guide-skip" href="#plt-main">
        Skip to content
      </a>

      <header className="guide-hd dk">
        <div className="guide-wrap">
          <a className="guide-brand" href="/platform">
            AGENT OS · PLATFORM BLUEPRINT
          </a>
          <nav aria-label="Platform Blueprint">
            <ul className="guide-nav">
              <li>
                <a href="/platform" aria-current="page">
                  Platform Blueprint
                </a>
              </li>
              <li>
                <a href="/guide">Drawing Set</a>
              </li>
              <li>
                <a href="/guide/evidence">Evidence</a>
              </li>
              <li>
                <a href="/library">Research Library</a>
              </li>
              <li>
                <a href="/workspace">Workspace</a>
              </li>
              <li>
                <a href="/">Home</a>
              </li>
            </ul>
          </nav>
        </div>
      </header>

      <main id="plt-main">
        {/* Section 1 — Interactive Isometric 4-Plane × 4-Product Scale Model */}
        <section className="guide-sec" style={{ paddingTop: 32, paddingBottom: 32 }} aria-labelledby="plt-h1">
          <div className="guide-wrap">
            <p className="guide-eyebrow">ADR-270 · Interactive Platform Architecture</p>
            <h1 id="plt-h1">
              Four planes and four products, <em>mapped to live code</em>
            </h1>
            <p className="guide-lead">
              Click any slab or product tower below to inspect its plain-language role, real package paths,
              live API readings, and hosted 503 gate boundaries.
            </p>

            <aside
              aria-label="In Plain English"
              style={{
                marginTop: 16,
                marginBottom: 20,
                padding: "16px 20px",
                border: "1px solid var(--ln)",
                borderLeft: "4px solid #9b4019",
                borderRadius: 6,
                background: "var(--pg)",
              }}
            >
              <p className="guide-eyebrow" style={{ margin: 0, color: "#9b4019" }}>
                In Plain English (No Background Needed)
              </p>
              <p style={{ margin: "8px 0 0", color: "var(--ink)", lineHeight: 1.55, maxWidth: "74ch" }}>
                This interactive diagram is a floor plan of how Agent OS keeps AI assistants safe, honest,
                and verifiable—like a factory with a safety box on the bottom floor, a quality-control lab
                in the middle, and a control desk on top. Click any layer or product block below to see what
                it does in everyday words, which real code files run it, and which features stay locked
                until extra field checks pass.
              </p>
            </aside>

            <figure className="guide-sheet" style={{ marginBottom: 0 }}>
              <div className="guide-fighead">
                <p className="guide-lead" style={{ margin: 0, maxWidth: "52ch", fontSize: 16 }}>
                  Drawing <code>AOS-PLT-01</code>. Solid slabs have active local routes; hatched slabs mark
                  hosted boundaries held pending external M4/M5 field evidence.
                </p>
                <div className="guide-tb">
                  <TitleBlock dwg="AOS-PLT-01" ops="32/101" status={titleStatus} />
                </div>
              </div>

              <div className="guide-model" aria-busy={state.kind === "loading"}>
                {state.kind === "loading" ? (
                  <div className="guide-skel" data-state="loading" role="status">
                    <span className="guide-sr">Reading live platform telemetry…</span>
                  </div>
                ) : (
                  <InteractiveBlueprintModel
                    selectedId={selectedId}
                    onSelect={setSelectedId}
                    data={data}
                  />
                )}
              </div>

              {/* Accessible tablist selector for desktop & 390px mobile */}
              <div
                role="tablist"
                aria-label="Inspect Platform Plane or Product"
                style={{
                  display: "flex",
                  flexWrap: "wrap",
                  gap: 8,
                  marginTop: 16,
                  paddingTop: 16,
                  borderTop: "1px solid var(--ln)",
                }}
              >
                {BLUEPRINT_NODES.map((node) => {
                  const active = node.id === selectedId;
                  return (
                    <button
                      key={node.id}
                      id={`tab-${node.id}`}
                      type="button"
                      role="tab"
                      aria-selected={active}
                      aria-controls="plt-depth-inspector"
                      onClick={() => setSelectedId(node.id)}
                      className={active ? "guide-btn" : "guide-btn ghost"}
                      style={
                        active
                          ? {
                              background: "#9b4019",
                              borderColor: "#9b4019",
                              color: "#fbf8f2",
                              fontSize: 14,
                              padding: "0 14px",
                            }
                          : {
                              fontSize: 14,
                              padding: "0 14px",
                              borderColor: node.hostedHeld ? "var(--ctl)" : "var(--ink)",
                              borderStyle: node.hostedHeld ? "dashed" : "solid",
                            }
                      }
                    >
                      {node.tabLabel}
                    </button>
                  );
                })}
              </div>

              <div className="guide-foot">
                <figcaption className="guide-cap">
                  FIG. 1 — Agent OS 4-Plane substrate with 4 Product towers (P1 ForgeProof, P2 VaultOps, P3
                  CiteDesk, P4 ScottyStudio). Rust (#9b4019): active selection. Hatched: 503 held · external
                  M4/M5 gate.
                </figcaption>
                <span className="guide-ghost">{HELD_BADGE}</span>
              </div>
            </figure>
          </div>
        </section>

        {/* Section 2 — Live Depth Inspector Sheet */}
        <section
          className="guide-sec"
          style={{ paddingTop: 0, paddingBottom: 32 }}
          aria-label="Selected Architecture Depth Sheet"
        >
          <div className="guide-wrap">
            <article
              id="plt-depth-inspector"
              role="tabpanel"
              aria-labelledby={`tab-${selected.id}`}
              className="guide-sheet"
              style={{ marginTop: 0 }}
            >
              <div
                style={{
                  display: "flex",
                  flexWrap: "wrap",
                  justifyContent: "space-between",
                  alignItems: "flex-start",
                  gap: "12px 24px",
                  borderBottom: "1px solid var(--ln)",
                  paddingBottom: 16,
                }}
              >
                <div style={{ minWidth: 0 }}>
                  <p className="guide-eyebrow">
                    {selected.kind === "plane" ? "Selected Substrate Plane" : "Selected Product Vertical"} ·{" "}
                    {selected.code}
                  </p>
                  <h2 style={{ marginTop: 4 }}>{selected.title}</h2>
                </div>
                <div style={{ display: "flex", flexWrap: "wrap", gap: 10, alignItems: "center" }}>
                  {selected.hostedHeld && <span className="guide-ghost">{HELD_BADGE}</span>}
                  <button type="button" className="guide-btn ghost" onClick={retry}>
                    Refresh readings
                  </button>
                </div>
              </div>

              {/* Plain-Language Role & Deep Why */}
              <div className="guide-grid" style={{ marginTop: 20 }}>
                <div className="guide-card focus">
                  <p className="guide-eyebrow">Plain-Language Role</p>
                  <p style={{ margin: "10px 0 0", color: "var(--ink)" }}>{selected.plainRole}</p>
                </div>
                <div className="guide-card">
                  <p className="guide-eyebrow">Deep “Why?” Question</p>
                  <p style={{ margin: "10px 0 0", fontWeight: 500, color: "var(--ink)" }}>
                    {selected.deepWhyQuestion}
                  </p>
                  <p style={{ margin: "8px 0 0", color: "var(--mut)" }}>{selected.deepWhyAnswer}</p>
                </div>
              </div>

              {/* Implemented Code Modules & ADRs */}
              <div style={{ marginTop: 24 }}>
                <p className="guide-eyebrow">Implemented Code Modules &amp; ADRs</p>
                <ul
                  style={{
                    listStyle: "none",
                    margin: "12px 0 0",
                    padding: 0,
                    display: "grid",
                    gap: 10,
                    gridTemplateColumns: "repeat(auto-fit, minmax(min(100%, 280px), 1fr))",
                  }}
                >
                  {selected.modules.map((mod) => (
                    <li
                      key={mod.path}
                      style={{
                        border: "1px solid var(--ln)",
                        borderRadius: 6,
                        padding: "12px 14px",
                        background: "var(--pg)",
                        minWidth: 0,
                      }}
                    >
                      <div style={{ display: "flex", flexWrap: "wrap", gap: "4px 10px", alignItems: "center" }}>
                        <code style={{ color: "var(--ink)", fontWeight: 500 }}>{mod.path}</code>
                        {mod.adr && (
                          <span
                            style={{
                              fontFamily: "'JetBrains Mono', monospace",
                              fontSize: 12,
                              color: "#9b4019",
                              fontWeight: 500,
                            }}
                          >
                            {mod.adr}
                          </span>
                        )}
                      </div>
                      <p style={{ margin: "6px 0 0", fontSize: 14, color: "var(--mut)" }}>{mod.note}</p>
                    </li>
                  ))}
                </ul>
              </div>

              {/* Live API Reading vs. Hosted Gate Honesty */}
              <div style={{ marginTop: 24 }} aria-live="polite">
                <p className="guide-eyebrow">Live API Reading vs. Hosted Gate Honesty</p>

                {state.kind === "loading" && (
                  <div
                    className="guide-skel"
                    style={{ minHeight: 84, marginTop: 12 }}
                    data-state="loading"
                    role="status"
                  >
                    <span className="guide-sr">Loading live API readings…</span>
                  </div>
                )}

                {state.kind === "error" && (
                  <div className="guide-notice" role="alert" data-state="error" style={{ marginTop: 12 }}>
                    <p>
                      <strong>Could not read the live API.</strong> {state.message}.
                    </p>
                    <button type="button" className="guide-btn" onClick={retry}>
                      Retry
                    </button>
                  </div>
                )}

                {data && (
                  <div className="guide-grid" data-state="populated" style={{ marginTop: 12 }}>
                    <div className="guide-card">
                      <p className="guide-eyebrow">Selected Node Reading</p>
                      <p style={{ margin: "8px 0 0", color: "var(--ink)" }}>{selected.liveReading(data)}</p>
                      <p className="src">
                        healthz: {data.health.status} · readyz: {data.ready.status} · tenant:{" "}
                        {data.session.tenant_id}
                      </p>
                    </div>
                    <div
                      className="guide-card"
                      style={{
                        borderStyle: "dashed",
                        borderColor: "var(--ctl)",
                        background: "var(--pg)",
                      }}
                    >
                      <p className="guide-eyebrow">Hosted Gate Honesty</p>
                      <div style={{ marginTop: 8 }}>
                        <span className="guide-ghost">{HELD_BADGE}</span>
                      </div>
                      <p style={{ margin: "8px 0 0", fontSize: 14, color: "var(--mut)" }}>
                        {selected.hostedGateNote} {HELD_DISCLOSURE}.
                      </p>
                    </div>
                  </div>
                )}
              </div>

              {/* 1-Click Deep Links */}
              <div
                style={{
                  marginTop: 24,
                  paddingTop: 16,
                  borderTop: "1px solid var(--ln)",
                  display: "flex",
                  flexWrap: "wrap",
                  gap: 12,
                  alignItems: "center",
                }}
              >
                <a className="guide-btn" href={selected.workspaceHref} style={{ textDecoration: "none" }}>
                  {selected.workspaceLabel}
                </a>
                <a
                  className="guide-btn ghost"
                  href="/library?tab=sota"
                  style={{ textDecoration: "none" }}
                >
                  2026 Frontier Research Map
                </a>
                <a
                  className="guide-btn ghost"
                  href="/library?tab=playground"
                  style={{ textDecoration: "none" }}
                >
                  Zero-GPU Lab Playground
                </a>
                <a className="guide-btn ghost" href="/guide" style={{ textDecoration: "none" }}>
                  Drawing Set
                </a>
              </div>
            </article>
          </div>
        </section>

        {/* Section 3 — Platform Breadth & Honesty Matrix (4 Cards) */}
        <section className="guide-sec" style={{ paddingTop: 0 }} aria-labelledby="plt-matrix-h2">
          <div className="guide-wrap">
            <p className="guide-eyebrow">Platform Breadth &amp; Honesty Matrix</p>
            <h2 id="plt-matrix-h2">
              Measured scope, <em>without hiding held gates</em>
            </h2>

            <dl className="guide-grid" style={{ margin: "16px 0 0" }}>
              <div className="guide-card focus">
                <dt>Active Operations</dt>
                <dd>32 / 101</dd>
                <div style={{ marginTop: 8 }}>
                  <span className="guide-ghost">{HELD_BADGE}</span>
                </div>
                <p className="src">{HELD_DISCLOSURE}</p>
              </div>

              <div className="guide-card">
                <dt>Architecture &amp; Modularity Gate</dt>
                <dd style={{ fontSize: 22, lineHeight: 1.25 }}>
                  4 Planes × 4 Products · 0 Structure Violations
                </dd>
                <p className="src">
                  Automated code-structure check (ADR-271/272) · modular <code>apps/api/routers/*</code> · dedicated{" "}
                  <code>scripts/run_worker.py</code> · live <code>TenantConcurrencyBulkhead</code>
                </p>
              </div>

              <div className="guide-card">
                <dt>Research Corpus</dt>
                <dd style={{ fontSize: 22, lineHeight: 1.25 }}>
                  5 Courses · 47 Briefs · 95 Trends · 24 Frontier Topics
                </dd>
                <p className="src">
                  <a href="/library">Open Research Library (/library)</a>
                </p>
              </div>

              <div className="guide-card">
                <dt>Live Service Health</dt>
                <dd style={{ fontSize: 22, lineHeight: 1.25 }}>
                  {data
                    ? `${data.slo.request_count} req · ${data.slo.mean_duration_ms.toFixed(1)} ms`
                    : state.kind === "error"
                      ? "Offline"
                      : "Reading…"}
                </dd>
                <p className="src">
                  {data
                    ? `healthz: ${data.health.status} · readyz: ${data.ready.status} · window: ${data.slo.window_minutes}m`
                    : "GET /healthz · /readyz · /v1/platform/slo"}
                </p>
              </div>
            </dl>
          </div>
        </section>

        {/* Section 4 — Verified Swarm Runtime Proof Sheet (DWG AOS-SWM-01) */}
        <section className="guide-sec" style={{ paddingTop: 0 }} aria-labelledby="plt-swarm-proof">
          <div className="guide-wrap">
            <p className="guide-eyebrow">ADR-275 · Unified Proof-Carrying Swarm Runtime</p>
            <h2 id="plt-swarm-proof">
              Verified Swarm Runtime Proof Sheet, <em>sealed by tamper-proof checksum</em>
            </h2>

            <figure className="guide-sheet" style={{ marginBottom: 0 }}>
              <div className="guide-fighead">
                <div style={{ minWidth: 0, maxWidth: "62ch" }}>
                  <p className="guide-lead" style={{ margin: 0, fontSize: 16 }}>
                    Drawing <code>AOS-SWM-01</code>.{" "}
                    <strong style={{ color: "var(--ink)" }}>
                      {
                        SWARM_BENCHMARK_PROOF.scenarios.filter(
                          (scenario) => scenario.bundle.status === scenario.expected_status,
                        ).length
                      }{" "}
                      / {SWARM_BENCHMARK_PROOF.scenario_count} Deterministic Swarm Scenarios Verified
                    </strong>{" "}
                    · <code>suite_sha256 {SWARM_BENCHMARK_PROOF.suite_sha256.slice(0, 12)}</code>.
                  </p>
                  <p className="guide-cap" style={{ marginTop: 8 }}>
                    Evidence class: <code>{SWARM_BENCHMARK_PROOF.evidence_class}</code> ·{" "}
                    <code>external_m5_acceptance: {SWARM_BENCHMARK_PROOF.external_m5_acceptance}</code>.
                    Deterministic repository-local verification suite; does not establish hosted
                    qualification or external M5 partner acceptance.
                  </p>
                </div>
                <div className="guide-tb">
                  <TitleBlock
                    dwg="AOS-SWM-01"
                    ops={`${
                      SWARM_BENCHMARK_PROOF.scenarios.filter(
                        (scenario) => scenario.bundle.status === scenario.expected_status,
                      ).length
                    }/${SWARM_BENCHMARK_PROOF.scenario_count}`}
                    status={SWARM_BENCHMARK_PROOF.all_invariants_verified ? "VERIFIED" : "CHECK"}
                  />
                </div>
              </div>

              <div className="guide-grid" style={{ marginTop: 20 }}>
                {SWARM_BENCHMARK_PROOF.scenarios.map((scenario) => {
                  const { bundle } = scenario;
                  const isBlockedGate = bundle.status === "blocked_stage_gate";
                  return (
                    <article
                      key={scenario.id}
                      data-scenario-id={scenario.id}
                      className={isBlockedGate ? "guide-card" : "guide-card focus"}
                      style={
                        isBlockedGate
                          ? {
                              borderStyle: "dashed",
                              borderColor: "var(--ctl)",
                              background: "var(--pg)",
                            }
                          : undefined
                      }
                    >
                      <div
                        style={{
                          display: "flex",
                          flexWrap: "wrap",
                          justifyContent: "space-between",
                          alignItems: "center",
                          gap: "6px 10px",
                        }}
                      >
                        <p className="guide-eyebrow">{scenario.id}</p>
                        <code
                          style={{
                            color: isBlockedGate ? "var(--mut)" : "#9b4019",
                            fontWeight: 500,
                          }}
                        >
                          {bundle.status}
                        </code>
                      </div>

                      <h3 style={{ marginTop: 8, fontSize: 20, lineHeight: 1.25 }}>
                        {scenario.title}
                      </h3>
                      <p style={{ margin: "8px 0 0", fontSize: 14, color: "var(--mut)" }}>
                        {scenario.invariant}
                      </p>

                      <dl
                        style={{
                          margin: "14px 0 0",
                          paddingTop: 12,
                          borderTop: "1px solid var(--ln)",
                          display: "grid",
                          gridTemplateColumns: "repeat(2, minmax(0, 1fr))",
                          gap: "8px 12px",
                          overflowWrap: "anywhere",
                        }}
                      >
                        <div>
                          <dt style={{ fontSize: 11.5 }}>status</dt>
                          <dd style={{ fontSize: 13.5, fontFamily: "'JetBrains Mono', monospace" }}>
                            {bundle.status}
                          </dd>
                        </div>
                        <div>
                          <dt style={{ fontSize: 11.5 }}>stage_gate_passed</dt>
                          <dd style={{ fontSize: 13.5, fontFamily: "'JetBrains Mono', monospace" }}>
                            {String(bundle.stage_gate_passed)}
                          </dd>
                        </div>
                        <div>
                          <dt style={{ fontSize: 11.5 }}>forced_pivots_triggered</dt>
                          <dd style={{ fontSize: 15, fontFamily: "'JetBrains Mono', monospace" }}>
                            {bundle.forced_pivots_triggered}
                          </dd>
                        </div>
                        <div>
                          <dt style={{ fontSize: 11.5 }}>blocked_parallel_writers</dt>
                          <dd style={{ fontSize: 15, fontFamily: "'JetBrains Mono', monospace" }}>
                            {bundle.blocked_parallel_writers}
                          </dd>
                        </div>
                        <div>
                          <dt style={{ fontSize: 11.5 }}>blocked_contaminated_reviewers</dt>
                          <dd style={{ fontSize: 15, fontFamily: "'JetBrains Mono', monospace" }}>
                            {bundle.blocked_contaminated_reviewers}
                          </dd>
                        </div>
                        <div>
                          <dt style={{ fontSize: 11.5 }}>bundle_sha256</dt>
                          <dd style={{ fontSize: 13.5, fontFamily: "'JetBrains Mono', monospace" }}>
                            {bundle.bundle_sha256.slice(0, 12)}
                          </dd>
                        </div>
                      </dl>
                    </article>
                  );
                })}
              </div>

              <div
                className="guide-foot"
                style={{
                  alignItems: "center",
                }}
              >
                <div style={{ display: "flex", flexWrap: "wrap", gap: 12, alignItems: "center" }}>
                  <a
                    className="guide-btn"
                    href="/workspace?product=scottystudio"
                    style={{ textDecoration: "none" }}
                  >
                    Open Swarm Governance Control Plane →
                  </a>
                  <a
                    className="guide-btn ghost"
                    href="/library?tab=playground"
                    style={{ textDecoration: "none" }}
                  >
                    Open Zero-GPU Swarm Simulator →
                  </a>
                </div>
                <span className="guide-ghost">{SWARM_BENCHMARK_PROOF.evidence_class}</span>
              </div>
            </figure>
          </div>
        </section>
      </main>

      <footer className="guide-ft dk">
        <div className="guide-wrap">
          <p style={{ margin: 0, maxWidth: "68ch" }}>
            Read-only architectural blueprint. Every live reading arrives via GET from /healthz, /readyz,
            /v1/session, and /v1/platform/slo. {HELD_DISCLOSURE}.
          </p>
          <ul>
            <li>
              <a href="/platform">Platform Blueprint</a>
            </li>
            <li>
              <a href="/guide">Drawing Set</a>
            </li>
            <li>
              <a href="/library">Research Library</a>
            </li>
            <li>
              <a href="/workspace">Workspace</a>
            </li>
          </ul>
        </div>
      </footer>
    </div>
  );
}

export default PlatformBlueprint;
