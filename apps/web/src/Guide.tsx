import { useCallback, useEffect, useState, type ReactNode } from "react";
import "./guide.css";

/* drawing-set pages at /guide and /guide/evidence.
   Every reading comes from the running API: /healthz, /readyz, /v1/session and /v1/platform/slo.
   A value the API does not expose is drawn as a hatched ghost and labelled "not wired". */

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
type State =
  | { kind: "loading" }
  | { kind: "error"; message: string }
  | { kind: "ready"; data: Readings };

const NOT_WIRED = "— · not wired";

async function getJson<T>(path: string): Promise<T> {
  const r = await fetch(path, { headers: { Accept: "application/json" }, credentials: "same-origin" });
  if (!r.ok) {
    let detail = `${path} answered HTTP ${r.status}`;
    try { const body = await r.json(); if (body?.detail) detail += `: ${String(body.detail)}`; } catch { /* not JSON */ }
    throw new Error(detail);
  }
  return r.json() as Promise<T>;
}

function useReadings(windowMinutes: number) {
  const [state, setState] = useState<State>({ kind: "loading" });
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

/* ---------- drawing ---------- */
const CO = 0.8660254;
const C = { paper: "#fbf8f2", sand: "#ece4d5", line: "#dccfba", ink: "#211a16", muted: "#54493f", ctl: "#8f7d69", rust: "#9b4019", tint: "rgba(155,64,25,.12)" };
const OX = 170, OY = 268;
const p = (x: number, y: number, z: number): [number, number] => [OX + (x - y) * CO, OY + (x + y) / 2 - z];
const d = (pts: [number, number][]) => "M" + pts.map(([x, y]) => `${x.toFixed(1)} ${y.toFixed(1)}`).join("L") + "Z";

function Box({ x, y, z, a, b, h, focus, ghost }: { x: number; y: number; z: number; a: number; b: number; h: number; focus?: boolean; ghost?: boolean }) {
  const top = d([p(x, y, z + h), p(x + a, y, z + h), p(x + a, y + b, z + h), p(x, y + b, z + h)]);
  const left = d([p(x, y + b, z + h), p(x + a, y + b, z + h), p(x + a, y + b, z), p(x, y + b, z)]);
  const right = d([p(x + a, y, z + h), p(x + a, y + b, z + h), p(x + a, y + b, z), p(x + a, y, z)]);
  const stroke = ghost ? C.ctl : focus ? C.rust : C.ink;
  const common = { stroke, strokeWidth: focus ? 2 : 1.5, strokeLinejoin: "round" as const, strokeDasharray: ghost ? "4 3" : undefined };
  return (
    <g>
      <path d={left} fill={ghost ? "url(#guide-hatch)" : C.sand} {...common} />
      <path d={right} fill={ghost ? "url(#guide-hatch)" : C.line} {...common} />
      <path d={top} fill={ghost ? "url(#guide-hatch)" : C.paper} {...common} />
      {focus && <path d={top + left + right} fill={C.tint} />}
    </g>
  );
}

type Layer = { key: string; name: string; value: string | null; focus?: boolean };

function Model({ layers }: { layers: Layer[] }) {
  const A = 260, B = 180, H = 16, GAP = 44;
  const products = ["ForgeProof", "VaultOps", "CiteDesk", "ScottyStudio"];
  const topZ = (layers.length - 1) * GAP + H;
  return (
    <svg viewBox="0 0 820 500" role="img" aria-labelledby="guide-model-title">
      <title id="guide-model-title">
        {`Isometric scale model: ${layers.map((l) => `${l.name}, ${l.value ?? "not wired"}`).join("; ")}; four product towers on top.`}
      </title>
      <defs>
        <pattern id="guide-hatch" width="8" height="8" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">
          <rect width="8" height="8" fill={C.paper} />
          <path d="M0 0V8" stroke={C.ctl} strokeWidth="1" />
        </pattern>
      </defs>
      <path d={d([p(-14, -14, 0), p(A + 14, -14, 0), p(A + 14, B + 14, 0), p(-14, B + 14, 0)])} fill="rgba(58,46,38,.08)" />
      {layers.map((l, i) => {
        const z = i * GAP;
        const [ex, ey] = p(A, 0, z + H / 2);
        const tx = OX + A * CO + 74;
        const unknown = l.value == null;
        return (
          <g key={l.key} className="guide-drop" style={{ animationDelay: `${i * 70}ms` }}>
            <Box x={0} y={0} z={z} a={A} b={B} h={H} focus={l.focus} ghost={unknown} />
            <g className="lbl-wide">
            <path d={`M${ex.toFixed(1)} ${ey.toFixed(1)}H${tx - 8}`} stroke={l.focus ? C.rust : C.muted} strokeWidth={l.focus ? 1.5 : 1} fill="none" />
            <circle cx={ex} cy={ey} r={2.5} fill={l.focus ? C.rust : C.muted} />
            <text x={tx} y={ey - 2} fontFamily="'JetBrains Mono', monospace" fontSize="13" fontWeight="500" fill={l.focus ? C.rust : C.ink}>
              {`${String(i + 1).padStart(2, "0")}  ${l.name}`}
            </text>
            {unknown ? (
              <g>
                <rect x={tx} y={ey + 7} width={26} height={12} fill="url(#guide-hatch)" stroke={C.ctl} strokeDasharray="3 2" />
                <text x={tx + 34} y={ey + 17} fontFamily="'JetBrains Mono', monospace" fontSize="13" fill={C.muted}>{NOT_WIRED}</text>
              </g>
            ) : (
              <text x={tx} y={ey + 17} fontFamily="'Inter Tight', sans-serif" fontSize="15" fill={C.muted}>{l.value}</text>
            )}
            </g>
          </g>
        );
      })}
      {products.map((name, i) => {
        const x = 16 + i * 62, y = 24, w = 42;
        const [lx, ly] = p(x, y, topZ + 44);
        return (
          <g key={name} className="guide-drop" style={{ animationDelay: `${(layers.length + i) * 70}ms` }}>
            <Box x={x} y={y} z={topZ} a={w} b={w} h={44} />
            <text x={lx} y={ly - 10} textAnchor="middle" dy="-8" fontFamily="'JetBrains Mono', monospace" fontSize="13" fontWeight="500" fill={C.ink} className="lbl-wide">{`P${i + 1}`}</text>
          </g>
        );
      })}
    </svg>
  );
}

function TitleBlock({ dwg, status }: { dwg: string; status: string }) {
  const cells: [string, string, number][] = [["DWG", dwg, 0.34], ["REV", "A", 0.14], ["SCALE", "NTS", 0.2], ["STATUS", status, 0.32]];
  let x = 0;
  return (
    <svg viewBox="0 0 440 46" role="img" aria-label={`Title block ${cells.map((c) => `${c[0]} ${c[1]}`).join(", ")}`}>
      <rect x="0.75" y="0.75" width="438.5" height="44.5" fill={C.paper} stroke={C.ink} strokeWidth="1.5" />
      {cells.map(([k, v, w], i) => {
        const cx = x; x += w * 440;
        return (
          <g key={k}>
            {i > 0 && <path d={`M${cx} 0.75V45.25`} stroke={C.ink} />}
            <text x={cx + 8} y="17" fontFamily="'JetBrains Mono', monospace" fontSize="13" fill={C.muted} letterSpacing="0.8">{k}</text>
            <text x={cx + 8} y="37" fontFamily="'JetBrains Mono', monospace" fontSize="13" fontWeight="500" fill={C.ink}>{v}</text>
          </g>
        );
      })}
    </svg>
  );
}

/* ---------- chrome ---------- */
function Chrome({ current, children }: { current: "model" | "evidence"; children: ReactNode }) {
  useEffect(() => {
    document.title = current === "model" ? "Agent OS scale model" : "Agent OS README check";
  }, [current]);
  return (
    <div className="guide">
      <a className="guide-skip" href="#guide-main">Skip to content</a>
      <header className="guide-hd dk">
        <div className="guide-wrap">
          <a className="guide-brand" href="/guide">AGENT OS · DRAWING SET</a>
          <nav aria-label="Guide">
            <ul className="guide-nav">
              <li><a href="/guide" aria-current={current === "model" ? "page" : undefined}>Scale model</a></li>
              <li><a href="/guide/evidence" aria-current={current === "evidence" ? "page" : undefined}>Evidence</a></li>
              <li><a href="/platform">Platform Blueprint</a></li>
              <li><a href="/library">Library</a></li>
              <li><a href="/">Platform home</a></li>
              <li><a href="/workspace">Workspace</a></li>
            </ul>
          </nav>
        </div>
      </header>
      <main id="guide-main">{children}</main>
      <footer className="guide-ft dk">
        <div className="guide-wrap">
          <p style={{ margin: 0, maxWidth: "64ch" }}>Read-only page. It only issues GET requests to this API; no form here sends anything — nothing sent.</p>
          <ul>
            <li><a href="/guide">Scale model</a></li>
            <li><a href="/guide/evidence">Evidence</a></li>
            <li><a href="/guide/fonts/OFL-Fraunces.txt">Font licences (OFL)</a></li>
            <li><a href="https://mehtama1234.github.io/stanford-cs146s-modern-software-dev-concepts-research/guide/index.html" target="_blank" rel="noopener">ForgeOS Guide ↗</a></li>
            <li><a href="https://mehtama1234.github.io/stanford-cs329a-self-improving-ai-agents-concepts-research/guide/index.html" target="_blank" rel="noopener">VeriLoopOS Guide ↗</a></li>
            <li><a href="https://mehtama1234.github.io/frontier-signal-atlas/guide/index.html" target="_blank" rel="noopener">Signal Atlas Guide ↗</a></li>
          </ul>
        </div>
      </footer>
    </div>
  );
}

function Ghost() {
  return <span className="guide-ghost">{NOT_WIRED}</span>;
}

function ModelPage() {
  const [windowMinutes, setWindowMinutes] = useState(60);
  const { state, retry } = useReadings(windowMinutes);
  const data = state.kind === "ready" ? state.data : null;
  const layers: Layer[] = [
    { key: "db", name: "Journal database", value: data ? `readyz: ${data.ready.status}` : null },
    { key: "p1", name: "Plane 1 · Execution", value: data ? `${data.session.skills?.length ?? 0} skill${(data.session.skills?.length ?? 0) === 1 ? "" : "s"} registered` : null },
    { key: "p2", name: "Plane 2 · Verification", value: null },
    { key: "p3", name: "Plane 3 · Flywheel", value: null },
    { key: "p4", name: "Plane 4 · Surface / API", value: data ? `healthz: ${data.health.status} · ${data.slo.request_count} requests` : null, focus: true },
  ];
  return (
    <Chrome current="model">
      <section className="guide-sec" style={{ paddingTop: 32 }} aria-labelledby="guide-h1">
        <div className="guide-wrap">
          <p className="guide-eyebrow">Agent OS platform · live readings</p>
          <h1 id="guide-h1">Four planes and four products, <em>as a scale model</em></h1>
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
              This page is a live health dashboard showing whether the platform is awake, how fast it responds, and which internal layers are actually connected right now. Solid blocks show live numbers from the running server, while striped blocks mark parts that are not wired up yet so nothing is faked.
            </p>
          </aside>
          <figure className="guide-sheet" style={{ marginBottom: 0 }}>
            <div className="guide-fighead">
              <p className="guide-lead" style={{ margin: 0, maxWidth: "52ch" }}>Each slab is a code module under <code>packages/</code>. Live readings are fetched from this server as the page opens.</p>
              <div className="guide-tb"><TitleBlock dwg="AOS-Guide-01" status={state.kind === "ready" ? "LIVE" : state.kind === "error" ? "OFFLINE" : "READING"} /></div>
            </div>
            <div className="guide-model" aria-busy={state.kind === "loading"}>
              {state.kind === "loading" ? <div className="guide-skel" data-state="loading" role="status"><span className="guide-sr">Reading the API…</span></div> : <Model layers={layers} />}
            </div>
            <ol className="guide-layers" aria-label="Layers and readings">
              {[...layers].reverse().map((l) => (
                <li key={l.key} className={l.focus ? "focus" : undefined}><span className="nm">{l.name}</span>{l.value == null ? <Ghost /> : <span>{l.value}</span>}</li>
              ))}
            </ol>
            <ol className="guide-cap" style={{ display: "flex", flexWrap: "wrap", gap: "4px 20px", paddingLeft: 0, listStyle: "none", margin: "8px 0 0" }}>
              {["ForgeProof", "VaultOps", "CiteDesk", "ScottyStudio"].map((n, i) => <li key={n}>{`P${i + 1} ${n}`}</li>)}
            </ol>
            <div className="guide-foot">
              <figcaption className="guide-cap">FIG. 1 — Agent OS layers, journal database at the base, product towers on top. Highlighted in rust: Plane 4, the web server layer every live reading arrives through. Hatched: layers with no public read endpoint — · not wired.</figcaption>
            </div>
          </figure>
        </div>
      </section>
      <section className="guide-sec" style={{ paddingTop: 0 }} aria-labelledby="guide-h2">
        <div className="guide-wrap">
          <h2 id="guide-h2">Readings, <em>from the live server</em></h2>
          <div style={{ display: "flex", flexWrap: "wrap", gap: 16, alignItems: "flex-end", marginTop: 16 }}>
            <div className="guide-field">
              <label htmlFor="guide-window">Telemetry window</label>
              <select id="guide-window" value={windowMinutes} onChange={(e) => setWindowMinutes(Number(e.target.value))}>
                <option value={1}>Last minute</option>
                <option value={15}>Last 15 minutes</option>
                <option value={60}>Last hour</option>
                <option value={1440}>Last day</option>
              </select>
            </div>
            <button type="button" className="guide-btn ghost" onClick={retry}>Refresh readings</button>
          </div>
          <div style={{ marginTop: 16 }} aria-live="polite">
            {state.kind === "loading" && <div className="guide-skel" style={{ minHeight: 160 }} data-state="loading" role="status"><span className="guide-sr">Loading readings…</span></div>}
            {state.kind === "error" && (
              <div className="guide-notice" role="alert" data-state="error">
                <p><strong>Could not read the API.</strong> {state.message}. If tenant credentials are configured, sign in at <a href="/workspace">the workspace</a> first.</p>
                <button type="button" className="guide-btn" onClick={retry}>Retry</button>
              </div>
            )}
            {data && <ReadingCards data={data} />}
          </div>
        </div>
      </section>
    </Chrome>
  );
}

function ReadingCards({ data }: { data: Readings }) {
  const { slo } = data;
  return (
    <div data-state="populated">
      {slo.request_count === 0 && (
        <div className="guide-notice ghostbox" data-state="empty" role="status" style={{ marginBottom: 16 }}>
          <p>No requests recorded for tenant <code>{data.session.tenant_id}</code> in the last {slo.window_minutes} minute{slo.window_minutes === 1 ? "" : "s"}. Speed and error figures need traffic first.</p>
        </div>
      )}
      <dl className="guide-grid" style={{ margin: "0" }}>
        <Card label="Service health" value={`${data.health.status} · ${data.health.environment}`} src="GET /healthz" />
        <Card label="Journal database" value={data.ready.status} src="GET /readyz" />
        <Card label="Skills registered" value={String(data.session.skills?.length ?? 0)} src="GET /v1/session" />
        <Card label={`Requests · ${slo.window_minutes} min`} value={String(slo.request_count)} src="GET /v1/platform/slo" focus />
        <Card label="Server error rate" value={slo.request_count ? `${(slo.server_error_rate * 100).toFixed(1)}%` : null} src="GET /v1/platform/slo" />
        <Card label="Mean response time" value={slo.request_count ? `${slo.mean_duration_ms.toFixed(1)} ms` : null} src="GET /v1/platform/slo" />
        <Card label="Service health alerting" value={slo.alert_evaluation?.state ?? null} src="GET /v1/platform/slo" />
        <Card label="Review queue depth" value={slo.review_queue_depth == null ? null : String(slo.review_queue_depth)} src="GET /v1/platform/slo" />
        <Card label="Last import age" value={slo.import_age_seconds == null ? null : `${slo.import_age_seconds} s`} src="GET /v1/platform/slo" />
      </dl>
    </div>
  );
}

function Card({ label, value, src, focus }: { label: string; value: string | null; src: string; focus?: boolean }) {
  return (
    <div className={"guide-card" + (focus ? " focus" : "")}>
      <dt>{label}</dt>
      <dd>{value == null ? <Ghost /> : value}</dd>
      <p className="src">{src}</p>
    </div>
  );
}

function EvidencePage() {
  return (
    <Chrome current="evidence">
      <section className="guide-sec" style={{ paddingTop: 32 }} aria-labelledby="guide-h1">
        <div className="guide-wrap">
          <p className="guide-eyebrow">Honesty check · Documentation against the real files</p>
          <h1 id="guide-h1">Two claims, <em>checked against the files</em></h1>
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
              This page compares what the project overview document claims against the actual files stored in the repository. Whenever a summary drifts from what is really on disk, we record the exact mismatch here and fix the documentation.
            </p>
          </aside>
          <p className="guide-lead">Source inspection only. Each catch cites the README line and the files it disagrees with. This is not live evidence and not an owner approval.</p>
          <article className="guide-catch">
            <p className="guide-eyebrow">Catch 1 · README.md:104 vs knowledge/</p>
            <h3>“cmu-11768/, stanford-cs146s/, stanford-cs329a/”</h3>
            <p>The repository map names three course folders. <code>knowledge/</code> holds five: it also has <code>stanford-cs329z/</code> and <code>google-advent-of-agents/</code>, both listed in <a href="https://github.com/mehtama1234/agent-os-platform/blob/main/knowledge/README.md">knowledge/README.md</a>.</p>
          </article>
          <article className="guide-catch">
            <p className="guide-eyebrow">Catch 2 · README.md:103 vs specs/</p>
            <h3>“OpenAPI 3.1 + SSE &amp; Proof-Bundle JSON Schemas”</h3>
            <p><code>specs/contracts/</code> also ships <code>vaultops-pilot-economics-ledger-v1.schema.json</code>, and <code>specs/</code> also has a <code>goals/</code> folder. The map lists neither.</p>
          </article>
          <h2 style={{ marginTop: 48 }}>Corrected</h2>
          <p className="guide-lead">Docs-only fixes in the commit “docs: correct README claims to match code”. No code changed.</p>
          <ul style={{ lineHeight: 1.8, maxWidth: "80ch" }}>
            <li>README.md:103 now lists the pilot economics ledger schema and <code>goals/</code>.</li>
            <li>README.md:104 now lists all five course folders under <code>knowledge/</code>.</li>
          </ul>
        </div>
      </section>
    </Chrome>
  );
}

export function GuideApp({ path }: { path: string }) {
  return path.replace(/\/+$/, "") === "/guide/evidence" ? <EvidencePage /> : <ModelPage />;
}
