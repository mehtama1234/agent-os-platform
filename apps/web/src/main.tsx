import React, { Suspense, lazy, useEffect, useMemo, useState } from "react";
import { createRoot } from "react-dom/client";
import {
  ApprovalInterruptModal,
  ClarificationDrawer,
  LiveTraceStream,
  ProofBundleViewer,
} from "./components";
import { api, type Interrupt, type TraceEvent } from "./types";
import "./style.css";
import { ShadowPilot } from "./ShadowPilot";
import { BlindStudy } from "./BlindStudy";
import { FreshRollouts } from "./FreshRollouts";
import { Button } from "./signal-desk-ui/src/components/Button";
import { PublicLanding } from "./Landing";
import { TrustStatusBar } from "./TrustStatusBar";
import { CommandPalette, type PaletteAction } from "./CommandPalette";
import { PanelBoundary } from "./PanelBoundary";
import { ReliabilityGauges } from "./ReliabilityGauges";

const GuideApp = lazy(() => import("./Guide").then((m) => ({ default: m.GuideApp })));
const WriteRecovery = lazy(() =>
  import("./WriteRecovery").then((m) => ({ default: m.WriteRecovery })),
);
const TitoGateway = lazy(() =>
  import("./TitoGateway").then((m) => ({ default: m.TitoGateway })),
);
const CiteDeskPilot = lazy(() =>
  import("./CiteDeskPilot").then((m) => ({ default: m.CiteDeskPilot })),
);
const ClosedLoop = lazy(() =>
  import("./ClosedLoop").then((m) => ({ default: m.ClosedLoop })),
);
const ForgeProofPilot = lazy(() =>
  import("./ForgeProofPilot").then((m) => ({ default: m.ForgeProofPilot })),
);
const FastLoopStudio = lazy(() =>
  import("./FastLoopStudio").then((m) => ({ default: m.FastLoopStudio })),
);
const DecisionReplay = lazy(() =>
  import("./DecisionReplay").then((m) => ({ default: m.DecisionReplay })),
);
const GovernanceControls = lazy(() =>
  import("./GovernanceControls").then((m) => ({ default: m.GovernanceControls })),
);
const PlatformOperations = lazy(() =>
  import("./PlatformOperations").then((m) => ({ default: m.PlatformOperations })),
);
const SignalDeskBoards = lazy(() =>
  import("./SignalDeskBoards").then((m) => ({ default: m.SignalDeskBoards })),
);
const KnowledgeLibrary = lazy(() =>
  import("./KnowledgeLibrary").then((m) => ({ default: m.KnowledgeLibrary })),
);
const PlatformBlueprint = lazy(() =>
  import("./PlatformBlueprint").then((m) => ({ default: m.PlatformBlueprint })),
);
const SwarmGovernancePanel = lazy(() =>
  import("./SwarmGovernancePanel").then((m) => ({ default: m.SwarmGovernancePanel })),
);

const products = [
  {
    id: "forgeproof",
    name: "ForgeProof",
    domain: "Software verification",
    title: "Repair the retry default",
    task: "Preserve explicit zero retries in the client and verify the change against the locked regression.",
  },
  {
    id: "vaultops",
    name: "VaultOps",
    domain: "Operations control",
    title: "Review the refund request",
    task: "Evaluate the customer ticket against the refund policy using a disposable ledger.",
  },
  {
    id: "citedesk",
    name: "CiteDesk",
    domain: "Evidence review",
    title: "Trace the debt disclosure",
    task: "Follow the filing to its subsidiary exhibit and reconcile the two documented obligations.",
  },
  {
    id: "scottystudio",
    name: "ScottyStudio",
    domain: "Evaluation and training",
    title: "Calibrate the baseline judge",
    task: "Score the terminal-exclusion evaluation suite and inspect the bounded-staleness rollout queue.",
  },
];
function WorkspaceApp() {
  const [index, select] = useState(() =>
      Math.max(0, products.findIndex((item) =>
        item.id === (new URLSearchParams(location.search).get("product") || sessionStorage.getItem("workspace")),
      )),
    ),
    p = products[index];
  useEffect(() => {
    sessionStorage.setItem("workspace", p.id);
  }, [p.id]);
  const [runs, setRuns] = useState<Record<string, string>>(() =>
    JSON.parse(sessionStorage.getItem("runs") || "{}"),
  );
  const [vaultMode, setVaultMode] = useState(
    sessionStorage.getItem("vaultMode") || "shadow",
  );
  const [events, setEvents] = useState<TraceEvent[]>([]);
  const [session, setSession] = useState<{
    tenant_id: string;
    operator?: string;
    study_role?: "reviewer" | "coordinator";
    can_manage_routing?: boolean;
    model_id: string;
    skills: { slug: string; name: string; description: string; sha256: string }[];
  } | null>(null);
  const study = p.id === "vaultops" && vaultMode === "study" && session?.study_role === "coordinator";
  const shadow = p.id === "vaultops" && vaultMode !== "fixture" && !study;
  const run = session && session.study_role !== "reviewer" && !shadow && !study ? runs[p.id] : undefined;
  const [selectedSkills, setSelectedSkills] = useState<string[]>([]);
  const [busy, setBusy] = useState(false),
    [error, setError] = useState(""),
    [login, setLogin] = useState(false);
  const [dark, setDark] = useState(() =>
    localStorage.theme
      ? localStorage.theme === "dark"
      : matchMedia("(prefers-color-scheme:dark)").matches,
  );
  useEffect(() => {
    document.documentElement.dataset.theme = dark ? "research-dark" : "research-light";
    localStorage.theme = dark ? "dark" : "light";
  }, [dark]);
  useEffect(() => {
    api("session")
      .then(setSession)
      .catch(() => setLogin(true));
  }, []);
  useEffect(() => {
    setEvents([]);
    setError("");
    if (!run) return;
    const source = new EventSource("/v1/runs/" + run + "/stream");
    source.onmessage = (m) => {
      const event: TraceEvent = JSON.parse(m.data);
      setError("");
      setEvents((old) =>
        old.some((e) => e.event_id === event.event_id) ? old : [...old, event],
      );
      if (
        event.type === "proof_bundle_ready" ||
        (event.type === "verifier_completed" && event.payload.reason)
      )
        source.close();
    };
    source.onerror = () =>
      setError("Trace connection interrupted. Reconnecting…");
    return () => source.close();
  }, [run]);
  async function act(fn: () => Promise<void>) {
    setBusy(true);
    setError("");
    try {
      await fn();
    } catch (e) {
      setError(String((e as Error).message));
    } finally {
      setBusy(false);
    }
  }
  const active = events.filter((e) => e.run_id === run);
  const last = active.at(-1),
    proof = active.find((e) => e.type === "proof_bundle_ready")?.payload.proof;
  const question =
    last?.type === "clarification_needed"
      ? last.payload.questions?.[0]
      : undefined;
  const interrupt =
    last?.type === "approval_required"
      ? (last.payload as Interrupt)
      : undefined;
  const launch = () =>
    act(async () => {
      const r = await api("runs", {
        tenant_id: session?.tenant_id,
        model_id: session?.model_id,
        product: p.id,
        task: p.task,
        skill_slugs: selectedSkills,
        expected_skill_revisions: Object.fromEntries(
          (session?.skills ?? []).filter(s => selectedSkills.includes(s.slug)).map(s => [s.slug, s.sha256]),
        ),
      });
      const next = { ...runs, [p.id]: r.run_id };
      sessionStorage.setItem("runs", JSON.stringify(next));
      setRuns(next);
    });
  const [paletteOpen, setPaletteOpen] = useState(false);
  useEffect(() => {
    const onKeyDown = (e: KeyboardEvent) => {
      if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === "k") {
        e.preventDefault();
        setPaletteOpen((open) => !open);
      }
    };
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, []);
  const paletteActions: PaletteAction[] = useMemo(
    () => [
      ...products.map((item, i) => ({
        id: "workspace-" + item.id,
        label: item.name + " — " + item.domain,
        group: "Workspaces",
        keywords: item.id + " " + item.title,
        run: () => select(i),
      })),
      {
        id: "nav-governance",
        label: "Governance Controls & Purpose Grants",
        group: "Governance",
        keywords: "consent grant revoke kill switch",
        run: () => {
          window.location.href = "/workspace/governance";
        },
      },
      {
        id: "nav-operations",
        label: "Platform Operations & SLO Telemetry",
        group: "Operations",
        keywords: "slo alerts telemetry",
        run: () => {
          window.location.href = "/workspace/operations";
        },
      },
      {
        id: "nav-library",
        label: "Knowledge Library — 5 Courses & 43 MML Briefs",
        group: "Library",
        keywords: "courses cmu cs329z advent mml labs durable laws",
        run: () => {
          window.location.href = "/library";
        },
      },
      {
        id: "nav-platform",
        label: "Platform Blueprint — 4 Planes × 4 Products (Guide)",
        group: "Architecture",
        keywords: "platform blueprint planes isometric guide architecture",
        run: () => {
          window.location.href = "/platform";
        },
      },
      {
        id: "toggle-theme",
        label: dark ? "Switch to Light Theme" : "Switch to Dark Theme",
        group: "Appearance",
        keywords: "theme dark light",
        run: () => setDark((d) => !d),
      },
    ],
    [dark],
  );
  if (!session && !login) return <main aria-busy="true">Opening workspace…</main>;
  if (session?.study_role === "reviewer") {
    return <main className="blind-workspace"><h1>VaultOps</h1>
      <p>{session.tenant_id} · {session.operator}</p><BlindStudy reviewer /></main>;
  }
  return (
    <>
      <header className="workspace-header">
        <div className="brand">
          <i aria-hidden="true">∷</i> Agent OS
        </div>
        <span className="header-divider">/</span>
        <span>Supervision</span>
        <a className="governance-link" href="/platform">Blueprint</a>
        <a className="governance-link" href="/library">Library</a>
        <a className="governance-link" href="/workspace/governance">Governance controls</a>
        <a className="governance-link" href="/workspace/operations">Operations</a>
        <Button
          className="theme"
          variant="quiet"
          size="sm"
          onClick={() => setDark(!dark)}
          aria-label="Toggle theme"
        >
          {dark ? "Use light theme" : "Use dark theme"}
        </Button>
      </header>
      <TrustStatusBar
        tenant={session?.tenant_id || "demo"}
        operator={session?.operator}
        role={session?.study_role}
        onOpenPalette={() => setPaletteOpen(true)}
      />
      <CommandPalette
        open={paletteOpen}
        onClose={() => setPaletteOpen(false)}
        actions={paletteActions}
      />
      <div className="shell">
        <nav aria-label="Product workspaces">
          <small>Workspaces</small>
          {products.map((item, i) => (
            <Button
              key={item.id}
              variant={i === index ? "secondary" : "quiet"}
              className="workspace-choice"
              disabled={busy}
              aria-current={i === index ? "page" : undefined}
              onClick={() => select(i)}
            >
              <span className="monogram">{["F", "V", "C", "S"][i]}</span>
              {item.name}
            </Button>
          ))}
          <footer>{session?.tenant_id || "Local"} workspace</footer>
        </nav>
        <main>
          <div className="heading">
            <div>
              <small>{p.domain}</small>
              <h1>{p.name}</h1>
            </div>
            <span className="model">{session?.model_id || "Connecting"}</span>
          </div>
          {p.id === "vaultops" && (
            <div className="shadow-switch" aria-label="VaultOps mode">
              {(session?.study_role === "coordinator" ? ["shadow", "fixture", "study"] : ["shadow", "fixture"]).map((mode) => (
                <Button
                  key={mode}
                  variant={mode === vaultMode ? "secondary" : "quiet"}
                  size="sm"
                  aria-pressed={mode === "shadow" ? shadow : mode === vaultMode}
                  onClick={() => {
                    setVaultMode(mode);
                    sessionStorage.setItem("vaultMode", mode);
                  }}
                >
                  {mode === "study" ? "Pilot comparison" : mode === "shadow" ? "Shadow pilot" : "Refund simulator"}
                </Button>
              ))}
            </div>
          )}
          {study ? <BlindStudy reviewer={false} /> : shadow ? (
            session && (
              <ShadowPilot
                tenant={session.tenant_id}
                operator={session.operator}
                model={session.model_id}
                releaseManager={!!session.can_manage_routing}
                initialTrainingRun={runs.citedesk || runs.forgeproof || runs.scottystudio}
              />
            )
          ) : (
            <section className="brief">
              <div>
                <small>Golden fixture</small>
                <h2>{p.title}</h2>
                <p>{p.task}</p>
                {!!session?.skills?.length && (
                  <details>
                    <summary>Skills for this run</summary>
                    {session.skills.map(skill => (
                      <label key={skill.slug} className="flex items-baseline gap-2">
                        <input type="checkbox" checked={selectedSkills.includes(skill.slug)}
                          onChange={e => setSelectedSkills(e.target.checked
                            ? [...selectedSkills, skill.slug] : selectedSkills.filter(s => s !== skill.slug))} />
                        <span>{skill.name} · {skill.description}</span>
                      </label>
                    ))}
                  </details>
                )}
              </div>
              <Button
                className="launch-run"
                variant="primary"
                disabled={!session || busy || !!interrupt || !!question}
                onClick={launch}
              >
                {run ? "New run" : "Launch run"}
              </Button>
            </section>
          )}
          {login && (
            <form
              className="card"
              onSubmit={(e) => {
                e.preventDefault();
                const token = String(
                  new FormData(e.currentTarget).get("token"),
                );
                act(async () => {
                  await api(
                    "session",
                    {},
                    { Authorization: "Bearer " + token },
                  );
                  setSession(await api("session"));
                  setSelectedSkills([]);
                  setLogin(false);
                });
              }}
            >
              <label>
                Workspace credential
                <input name="token" type="password" required />
              </label>
              <Button type="submit">Sign in</Button>
            </form>
          )}
          {error && !interrupt && <p role="alert">{error}</p>}
          {shadow || study ? null : run ? (
            <>
              <div className="run-line">
                <small>RUN / {run.slice(0, 8)}</small>
                <span>
                  {proof
                    ? last?.payload.status?.replaceAll("_", " ")
                    : question
                      ? "Awaiting scope"
                      : interrupt
                        ? "Awaiting approval"
                        : "In progress"}
                </span>
              </div>
              <div className="grid gap-5 xl:grid-cols-[minmax(0,3fr)_minmax(0,2fr)]">
                <div>
                  {question && (
                    <ClarificationDrawer
                      key={run}
                      question={question}
                      busy={busy}
                      onSubmit={(v) =>
                        act(() =>
                          api("runs/" + run + "/clarify", {
                            answers: { scope: v },
                          }),
                        )
                      }
                    />
                  )}
                  {proof && <ProofBundleViewer proof={proof} />}
                  {p.id === "scottystudio" && proof?.verified && session && (
                    <FreshRollouts key={run} tenant={session.tenant_id} model={session.model_id} run={run} />
                  )}
                </div>
                <LiveTraceStream events={active} />
              </div>
            </>
          ) : (
            <div className="empty">
              <div className="trace-icon">⌁</div>
              <h2>No run in progress</h2>
              <p>
                Launch the fixture to review its trace and verification
                evidence.
              </p>
            </div>
          )}
          {p.id === "forgeproof" && (
            <details className="card" style={{ marginTop: "1rem" }} open>
              <summary><strong>ForgeProof Live Sandbox &amp; Anti-Reward-Hacking Cage (ADR-014)</strong></summary>
              <PanelBoundary name="ForgeProof Pilot">
                <Suspense fallback={<p>Loading ForgeProof sandbox…</p>}>
                  <ForgeProofPilot tenant={session?.tenant_id} />
                </Suspense>
              </PanelBoundary>
            </details>
          )}
          {p.id === "vaultops" && (
            <details className="card" style={{ marginTop: "1rem" }}>
              <summary><strong>Live Write &amp; Chaos Recovery Queue (ADR-008)</strong></summary>
              <PanelBoundary name="VaultOps Write Recovery">
                <Suspense fallback={<p>Loading Write Recovery…</p>}>
                  <WriteRecovery tenant={session?.tenant_id} />
                </Suspense>
              </PanelBoundary>
            </details>
          )}
          {p.id === "citedesk" && (
            <details className="card" style={{ marginTop: "1rem" }} open>
              <summary><strong>Policy-Provenance Evidence Dossier (ADR-010)</strong></summary>
              <PanelBoundary name="CiteDesk Pilot">
                <Suspense fallback={<p>Loading CiteDesk dossier…</p>}>
                  <CiteDeskPilot />
                </Suspense>
              </PanelBoundary>
            </details>
          )}
          {p.id === "scottystudio" && (
            <>
              <PanelBoundary name="Reliability Gauges">
                <ReliabilityGauges />
              </PanelBoundary>
              <details className="card" style={{ marginTop: "1rem" }} open>
                <summary><strong>TITO Capture Gateway &amp; Contextual Learner (ADR-009)</strong></summary>
                <PanelBoundary name="TITO Gateway">
                  <Suspense fallback={<p>Loading TITO Gateway…</p>}>
                    <TitoGateway />
                  </Suspense>
                </PanelBoundary>
              </details>
              <details className="card" style={{ marginTop: "1rem" }} open>
                <summary><strong>Cross-Product Closed-Loop Pipeline (ADR-011)</strong></summary>
                <PanelBoundary name="Closed-Loop Pipeline">
                  <Suspense fallback={<p>Loading Closed-Loop Pipeline…</p>}>
                    <ClosedLoop tenant={session?.tenant_id} />
                  </Suspense>
                </PanelBoundary>
              </details>
              <details className="card" style={{ marginTop: "1rem" }} open>
                <summary><strong>Fast-Loop Harness Optimizer &amp; Model-Upgrade Pruning (ADR-015)</strong></summary>
                <PanelBoundary name="Fast-Loop Studio">
                  <Suspense fallback={<p>Loading Fast-Loop Studio…</p>}>
                    <FastLoopStudio tenant={session?.tenant_id} />
                  </Suspense>
                </PanelBoundary>
              </details>
              <details className="card" style={{ marginTop: "1rem" }} open>
                <summary><strong>Executive Decision Replay &amp; OTel Trace (ADR-256/259)</strong></summary>
                <PanelBoundary name="Decision Replay">
                  <Suspense fallback={<p>Loading Decision Replay…</p>}>
                    <DecisionReplay tenant={session?.tenant_id} />
                  </Suspense>
                </PanelBoundary>
              </details>
              <details className="card" style={{ marginTop: "1rem" }} open>
                <summary><strong>Signal Desk Governance, Approval &amp; Conflict Boards (ADR-262)</strong></summary>
                <PanelBoundary name="Signal Desk Boards">
                  <Suspense fallback={<p>Loading Signal Desk boards…</p>}>
                    <SignalDeskBoards tenant={session?.tenant_id} />
                  </Suspense>
                </PanelBoundary>
              </details>
              <details className="card" style={{ marginTop: "1rem" }}>
                <summary><strong>Swarm Governance Control Plane (ADR-265/266)</strong></summary>
                <PanelBoundary name="Swarm Governance Control Plane">
                  <Suspense fallback={<p>Loading Swarm Governance Control Plane…</p>}>
                    <SwarmGovernancePanel tenant={session?.tenant_id} />
                  </Suspense>
                </PanelBoundary>
              </details>
            </>
          )}
          {interrupt && (
            <ApprovalInterruptModal
              data={interrupt}
              busy={busy}
              error={error}
              onDecision={(decision, amount) =>
                act(() =>
                  api("runs/" + run + "/approve", {
                    turn_id: interrupt.turn_id,
                    decision,
                    edited_args: amount
                      ? {
                          charge_id: interrupt.call.params.charge_id,
                          amount_cents: amount,
                        }
                      : undefined,
                  }),
                )
              }
            />
          )}
        </main>
      </div>
    </>
  );
}

function App() {
  useEffect(() => {
    const isDark = localStorage.theme
      ? localStorage.theme === "dark"
      : matchMedia("(prefers-color-scheme:dark)").matches;
    document.documentElement.dataset.theme = isDark ? "research-dark" : "research-light";
  }, []);
  if (/^\/guide(\/|$)/.test(window.location.pathname)) {
    return (
      <Suspense fallback={<main aria-busy="true">Opening scale model…</main>}>
        <GuideApp path={window.location.pathname} />
      </Suspense>
    );
  }
  if (/^\/platform(\/|$)/.test(window.location.pathname)) {
    return (
      <PanelBoundary name="Platform Blueprint">
        <Suspense fallback={<main aria-busy="true">Opening platform blueprint…</main>}>
          <PlatformBlueprint />
        </Suspense>
      </PanelBoundary>
    );
  }
  if (window.location.pathname === "/library") {
    return (
      <PanelBoundary name="Knowledge Library">
        <Suspense fallback={<main aria-busy="true">Opening knowledge library…</main>}>
          <KnowledgeLibrary />
        </Suspense>
      </PanelBoundary>
    );
  }
  if (window.location.pathname === "/workspace/governance") return <GovernancePage />;
  if (window.location.pathname === "/workspace/operations") return <OperationsPage />;
  if (window.location.pathname === "/workspace") return <WorkspaceApp />;
  return <PublicLanding />;
}

function OperationsPage() {
  const [session, setSession] = useState<{ tenant_id: string; operator?: string; can_manage_routing?: boolean } | null>(null);
  const [checking, setChecking] = useState(true);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  useEffect(() => {
    api("session").then(setSession).catch(() => setSession(null)).finally(() => setChecking(false));
  }, []);
  return <>
    <header className="control-header"><a className="brand" href="/">∷ Agent OS</a><span className="header-divider">/</span><span>Operations</span><a className="governance-link" href="/workspace/governance">Governance</a><a className="governance-link" href="/workspace">Workspace</a></header>
    <main className="governance-route">
      {checking ? <p>Opening operations…</p> : session ? <>
        <p className="governance-session">Signed in to {session.tenant_id}{session.operator ? ` · ${session.operator}` : ""}</p>
        <PanelBoundary name="Platform Operations">
          <Suspense fallback={<p>Loading platform operations…</p>}>
            <PlatformOperations operator={session.operator} releaseManager={!!session.can_manage_routing} />
          </Suspense>
        </PanelBoundary>
      </> : <section className="card governance-login"><h1>Sign in to view operations</h1>
        <p>A tenant credential is required to read tenant-scoped telemetry and controls.</p>
        {error && <p role="alert">{error}</p>}
        <form onSubmit={async (event) => {
          event.preventDefault();
          const token = String(new FormData(event.currentTarget).get("token") || "");
          setBusy(true); setError("");
          try {
            await api("session", {}, { Authorization: `Bearer ${token}` });
            setSession(await api("session"));
          } catch (cause) { setError(cause instanceof Error ? cause.message : "Sign in failed"); }
          finally { setBusy(false); }
        }}>
          <label>Workspace credential<input name="token" type="password" autoComplete="current-password" required /></label>
          <Button type="submit" disabled={busy}>{busy ? "Signing in…" : "Sign in"}</Button>
        </form>
      </section>}
    </main>
  </>;
}

function GovernancePage() {
  const [session, setSession] = useState<{
    tenant_id: string;
    operator?: string;
    can_manage_governance?: boolean;
  } | null>(null);
  const [checking, setChecking] = useState(true);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  useEffect(() => {
    api("session").then(setSession).catch(() => setSession(null)).finally(() => setChecking(false));
  }, []);
  return <>
    <header className="control-header"><a className="brand" href="/">∷ Agent OS</a><span className="header-divider">/</span><span>Governance controls</span><a className="governance-link" href="/workspace/operations">Operations</a><a className="governance-link" href="/workspace">Back to workspace</a></header>
    <main className="governance-route">
      {checking ? <p>Opening governance controls…</p> : session?.can_manage_governance === true ? <>
        <p className="governance-session">Signed in to {session.tenant_id}{session.operator ? ` · ${session.operator}` : ""}</p>
        <PanelBoundary name="Governance Controls">
          <Suspense fallback={<p>Loading governance controls…</p>}>
            <GovernanceControls />
          </Suspense>
        </PanelBoundary>
      </> : session ? <section className="card governance-login" role="status">
        <h1>Purpose grant authority required</h1>
        <p>Signed in to {session.tenant_id}{session.operator ? ` · ${session.operator}` : ""}, but this credential is not configured to manage governance. Ask the tenant owner to assign the purpose-grant role. The backend continues to enforce this role for every operation.</p>
        <a className="text-link" href="/workspace">Back to workspace</a>
      </section> : <section className="card governance-login"><h1>Sign in to manage governance</h1>
        <p>A configured tenant purpose-grant authority is required. The backend checks that role for each operation.</p>
        {error && <p role="alert">{error}</p>}
        <form onSubmit={async (event) => {
          event.preventDefault();
          const token = String(new FormData(event.currentTarget).get("token") || "");
          setBusy(true); setError("");
          try {
            await api("session", {}, { Authorization: `Bearer ${token}` });
            setSession(await api("session"));
          } catch (cause) { setError(cause instanceof Error ? cause.message : "Sign in failed"); }
          finally { setBusy(false); }
        }}>
          <label>Workspace credential<input name="token" type="password" autoComplete="current-password" required /></label>
          <Button type="submit" disabled={busy}>{busy ? "Signing in…" : "Sign in"}</Button>
        </form>
      </section>}
    </main>
  </>;
}

createRoot(document.getElementById("root")!).render(
  <React.StrictMode>
    <App />
  </React.StrictMode>,
);
