import { useState } from "react";
import type { CSSProperties } from "react";
import { Button, ButtonRow } from "./signal-desk-ui/src/components/Button";
import { StatusTag } from "./signal-desk-ui/src/components/Status";

/* ADR-273: Interactive Swarm Governance Workbench (mirrors ADR-265 & ADR-266).
   Deterministic client-side mirror of packages/plane3_flywheel/{pivot_guard,dual_ledger}.py.
   Zero external npm dependencies; responsive light/dark CSS tokens; mobile-safe at 390px. */

type GovernanceTabId = "pivot-guard" | "single-writer" | "dual-ledger";

interface PivotAttempt {
  id: string;
  family: "Recipe A" | "Recipe B";
  score: number;
  tokens: number;
  stalled: boolean;
  action: "ALLOW_ITERATION" | "FORCE_STRUCTURAL_PIVOT";
  note: string;
}

interface TopologyLease {
  agentId: string;
  mode: "single_writer" | "read_only_researcher" | "clean_context_reviewer";
  sharedCoderContext: boolean;
  tools: string[];
}

interface VerifiedFact {
  text: string;
  sha256?: string;
}

const INITIAL_GIVEN_FACTS: VerifiedFact[] = [
  {
    text: "Hosted route matrix holds 69 of 101 operations behind fail-closed 503 gates.",
    sha256: "8f4b2c1d9e7a0356b4c8d1f2e90a7b6c5d4e3f2a1b0c9d8e7f6a5b4c3d2e1f0a",
  },
  {
    text: "Hexagonal AST boundary gate enforces 0 packages/* -> apps.* imports (ADR-271/272).",
    sha256: "3a9c7e5d1b4f8026a1c3e5f7092b4d6f8a0c2e4b6d8f0a2c4e6b8d0f2a4c6e8b",
  },
];

const INITIAL_EDUCATED_GUESSES: { text: string; proofSha256: string }[] = [
  {
    text: "Dedicated worker split (scripts/run_worker.py) eliminates background loop contention on API replicas.",
    proofSha256: "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
  },
  {
    text: "Clean-context review isolation lowers false-positive patch approvals under parallel research fan-out.",
    proofSha256: "4b227777d4dd1fc61c6f884f48641d02b4d121d3fd328cb08b5531fcacdabf8a",
  },
];

const INITIAL_PLAN = [
  "1. Pin repository-local verification evidence with SHA-256 digests.",
  "2. Enforce single-writer serialization before mutating shared files.",
  "3. Re-evaluate progress ledger after each bounded iteration.",
];

const REPLAN_STEPS = [
  "1. Discard stalled Recipe A trajectory and open a fresh-context session.",
  "2. Dispatch read-only researchers to gather missing SHA-256 evidence.",
  "3. Hand off verified facts to a single writer followed by a clean-context reviewer.",
];

const rootStyle: CSSProperties = {
  display: "flex",
  flexDirection: "column",
  gap: "1rem",
  marginTop: "0.75rem",
  minWidth: 0,
  maxWidth: "100%",
  overflowX: "hidden",
  boxSizing: "border-box",
  color: "var(--text)",
};

const honestyStripStyle: CSSProperties = {
  display: "flex",
  flexDirection: "column",
  gap: "0.5rem",
  padding: "0.75rem 0.9rem",
  borderRadius: "8px",
  border: "1px solid var(--line)",
  background: "var(--bg)",
  color: "var(--text)",
  fontSize: "0.84rem",
  lineHeight: 1.45,
  minWidth: 0,
};

const badgeRowStyle: CSSProperties = {
  display: "flex",
  flexWrap: "wrap",
  alignItems: "center",
  gap: "0.4rem 0.55rem",
  minWidth: 0,
};

const tablistStyle: CSSProperties = {
  display: "flex",
  flexWrap: "wrap",
  gap: "0.45rem",
  borderBottom: "1px solid var(--line)",
  paddingBottom: "0.6rem",
  minWidth: 0,
};

const panelStyle: CSSProperties = {
  display: "flex",
  flexDirection: "column",
  gap: "0.9rem",
  padding: "0.95rem",
  borderRadius: "8px",
  border: "1px solid var(--line)",
  background: "var(--paper)",
  minWidth: 0,
  overflowX: "hidden",
};

const metricGridStyle: CSSProperties = {
  display: "grid",
  gridTemplateColumns: "repeat(auto-fit, minmax(min(100%, 150px), 1fr))",
  gap: "0.65rem",
  minWidth: 0,
};

const metricCardStyle: CSSProperties = {
  padding: "0.65rem 0.75rem",
  borderRadius: "6px",
  border: "1px solid var(--line)",
  background: "var(--bg)",
  minWidth: 0,
};

const metricLabelStyle: CSSProperties = {
  fontSize: "0.72rem",
  textTransform: "uppercase",
  letterSpacing: "0.04em",
  color: "var(--sub)",
  margin: 0,
};

const metricValueStyle: CSSProperties = {
  fontSize: "1.05rem",
  fontWeight: 700,
  margin: "0.25rem 0 0",
  fontFamily: "ui-monospace, Consolas, monospace",
  overflowWrap: "anywhere",
};

const alertBlockedStyle: CSSProperties = {
  padding: "0.7rem 0.85rem",
  borderRadius: "6px",
  border: "1.5px solid var(--accent)",
  background: "var(--bg)",
  color: "var(--text)",
  fontSize: "0.85rem",
  lineHeight: 1.45,
  overflowWrap: "anywhere",
};

const alertOkStyle: CSSProperties = {
  padding: "0.65rem 0.85rem",
  borderRadius: "6px",
  border: "1px solid var(--line)",
  background: "var(--bg)",
  color: "var(--text)",
  fontSize: "0.84rem",
  lineHeight: 1.45,
  overflowWrap: "anywhere",
};

const twoColStyle: CSSProperties = {
  display: "grid",
  gridTemplateColumns: "repeat(auto-fit, minmax(min(100%, 240px), 1fr))",
  gap: "0.8rem",
  minWidth: 0,
};

const listStyle: CSSProperties = {
  listStyle: "none",
  margin: "0.45rem 0 0",
  padding: 0,
  display: "flex",
  flexDirection: "column",
  gap: "0.45rem",
  minWidth: 0,
};

const listItemStyle: CSSProperties = {
  padding: "0.55rem 0.7rem",
  borderRadius: "6px",
  border: "1px solid var(--line)",
  background: "var(--bg)",
  fontSize: "0.83rem",
  lineHeight: 1.4,
  overflowWrap: "anywhere",
  minWidth: 0,
};

const monoCodeStyle: CSSProperties = {
  fontFamily: "ui-monospace, Consolas, monospace",
  fontSize: "0.76rem",
  color: "var(--sub)",
  overflowWrap: "anywhere",
  wordBreak: "break-all",
};

export function SwarmGovernancePanel({ tenant = "demo" }: { tenant?: string }) {
  const [activeTab, setActiveTab] = useState<GovernanceTabId>("pivot-guard");

  /* --- Tab A: Anti-Rerun Pivot Guard (ADR-265) --- */
  const [stalledReruns, setStalledReruns] = useState(0);
  const [sameFamilyReruns, setSameFamilyReruns] = useState(0);
  const [structuralPivots, setStructuralPivots] = useState(1);
  const [recipeABlocked, setRecipeABlocked] = useState(false);
  const [freshContextRequired, setFreshContextRequired] = useState(false);
  const [pivotAction, setPivotAction] = useState<
    "ALLOW_ITERATION" | "FORCE_STRUCTURAL_PIVOT"
  >("ALLOW_ITERATION");
  const [pivotAttempts, setPivotAttempts] = useState<PivotAttempt[]>([
    {
      id: "cand-a0",
      family: "Recipe A",
      score: 0.71,
      tokens: 18400,
      stalled: false,
      action: "ALLOW_ITERATION",
      note: "Baseline evaluation for Recipe A.",
    },
  ]);

  const rerunToPivotRatio = sameFamilyReruns / Math.max(1, structuralPivots);

  const handleLogStalledRerun = () => {
    const nextStalled = stalledReruns + 1;
    const nextSameFamily = sameFamilyReruns + 1;
    const triggerPivot = nextStalled > 2;
    const nextAction: "ALLOW_ITERATION" | "FORCE_STRUCTURAL_PIVOT" = triggerPivot
      ? "FORCE_STRUCTURAL_PIVOT"
      : "ALLOW_ITERATION";

    setStalledReruns(nextStalled);
    setSameFamilyReruns(nextSameFamily);
    setPivotAction(nextAction);
    if (triggerPivot) {
      setRecipeABlocked(true);
      setFreshContextRequired(true);
    }

    setPivotAttempts((prev) => [
      ...prev,
      {
        id: `cand-a${nextSameFamily}`,
        family: "Recipe A",
        score: Number((0.71 + nextSameFamily * 0.001).toFixed(3)),
        tokens: 19200,
        stalled: true,
        action: nextAction,
        note: triggerPivot
          ? "Patience cap exceeded (stalled > 2): Recipe A blocked; fresh_context_required: true."
          : `Stalled rerun #${nextStalled} on Recipe A (delta < 0.005).`,
      },
    ]);
  };

  const handleExecuteStructuralPivot = () => {
    const nextPivots = structuralPivots + 1;
    setStructuralPivots(nextPivots);
    setStalledReruns(0);
    setFreshContextRequired(false);
    setPivotAction("ALLOW_ITERATION");
    setPivotAttempts((prev) => [
      ...prev,
      {
        id: `cand-b${nextPivots - 1}`,
        family: "Recipe B",
        score: Number((0.835 + (nextPivots - 2) * 0.015).toFixed(3)),
        tokens: 16800,
        stalled: false,
        action: "ALLOW_ITERATION",
        note: "Structural pivot to Recipe B with fresh context cleared stall counter.",
      },
    ]);
  };

  const handleResetPivotGuard = () => {
    setStalledReruns(0);
    setSameFamilyReruns(0);
    setStructuralPivots(1);
    setRecipeABlocked(false);
    setFreshContextRequired(false);
    setPivotAction("ALLOW_ITERATION");
    setPivotAttempts([
      {
        id: "cand-a0",
        family: "Recipe A",
        score: 0.71,
        tokens: 18400,
        stalled: false,
        action: "ALLOW_ITERATION",
        note: "Baseline evaluation for Recipe A.",
      },
    ]);
  };

  /* --- Tab B: Single-Writer Topology Guard (ADR-266) --- */
  const [leases, setLeases] = useState<TopologyLease[]>([]);
  const [researcherCounter, setResearcherCounter] = useState(0);
  const [topologyFeedback, setTopologyFeedback] = useState<{
    kind: "idle" | "ok" | "blocked";
    message: string;
  }>({
    kind: "idle",
    message: "No active leases yet. Acquire a single writer or dispatch read-only researchers.",
  });

  const activeWriter = leases.find((l) => l.mode === "single_writer")?.agentId ?? null;

  const handleAcquireWriter1 = () => {
    if (leases.some((l) => l.agentId === "Agent-1")) {
      setTopologyFeedback({
        kind: "ok",
        message: "Agent-1 already holds the exclusive single_writer lease.",
      });
      return;
    }
    if (activeWriter) {
      setTopologyFeedback({
        kind: "blocked",
        message: `BLOCKED: Parallel-Writer Swarm Forbidden (${activeWriter} already holds single_writer lock).`,
      });
      return;
    }
    setLeases((prev) => [
      ...prev,
      {
        agentId: "Agent-1",
        mode: "single_writer",
        sharedCoderContext: false,
        tools: ["read_file", "apply_patch", "run_tests"],
      },
    ]);
    setTopologyFeedback({
      kind: "ok",
      message: "Granted single_writer lease to Agent-1. Parallel writers are now fail-closed.",
    });
  };

  const handleAttemptSecondWriter = () => {
    if (activeWriter) {
      setTopologyFeedback({
        kind: "blocked",
        message: `BLOCKED: Parallel-Writer Swarm Forbidden — Agent-2 denied while ${activeWriter} holds single_writer lease.`,
      });
      return;
    }
    setTopologyFeedback({
      kind: "blocked",
      message:
        "BLOCKED: Parallel-Writer Swarm Forbidden — acquire Agent-1 first; concurrent single_writer leases are always rejected.",
    });
  };

  const handleAddResearcher = () => {
    const nextIdx = researcherCounter + 1;
    const id = `Researcher-${nextIdx}`;
    setResearcherCounter(nextIdx);
    setLeases((prev) => [
      ...prev,
      {
        agentId: id,
        mode: "read_only_researcher",
        sharedCoderContext: false,
        tools: ["search_code", "read_file", "inspect_trace"],
      },
    ]);
    setTopologyFeedback({
      kind: "ok",
      message: `Granted parallel read_only_researcher lease to ${id} (0 write-conflict risk).`,
    });
  };

  const handleTestContaminatedReviewer = () => {
    setTopologyFeedback({
      kind: "blocked",
      message:
        "BLOCKED: Clean-Context Reviewer Required — clean_context_reviewer must have shared_coder_context=false.",
    });
  };

  const handleResetLeases = () => {
    setLeases([]);
    setResearcherCounter(0);
    setTopologyFeedback({
      kind: "idle",
      message: "All topology leases released. Board reset to clean state.",
    });
  };

  /* --- Tab C: Dual-Ledger Orchestrator (ADR-266) --- */
  const [givenFacts, setGivenFacts] = useState<VerifiedFact[]>(INITIAL_GIVEN_FACTS);
  const [educatedGuesses, setEducatedGuesses] = useState(INITIAL_EDUCATED_GUESSES);
  const [revision, setRevision] = useState(1);
  const [planSteps, setPlanSteps] = useState<string[]>(INITIAL_PLAN);
  const [stallCount, setStallCount] = useState(2);
  const [replanRequired, setReplanRequired] = useState(true);
  const [ledgerNote, setLedgerNote] = useState(
    "ProgressLedger reached stall_limit=2; outer-loop replan required or promote verified guesses.",
  );

  const handlePromoteGuess = () => {
    if (educatedGuesses.length === 0) {
      setLedgerNote("All educated guesses have already been promoted with SHA-256 proofs.");
      return;
    }
    const [nextGuess, ...rest] = educatedGuesses;
    setEducatedGuesses(rest);
    setGivenFacts((prev) => [
      ...prev,
      { text: nextGuess.text, sha256: nextGuess.proofSha256 },
    ]);
    setLedgerNote(
      `Promoted guess into given_facts with pinned SHA-256 digest ${nextGuess.proofSha256.slice(0, 12)}…`,
    );
  };

  const handleTriggerReplan = () => {
    const nextRevision = revision + 1;
    setRevision(nextRevision);
    setStallCount(0);
    setReplanRequired(false);
    setPlanSteps(REPLAN_STEPS);
    setLedgerNote(
      `Outer-loop replan applied: TaskLedger revision incremented to v${nextRevision}; ProgressLedger stall_count cleared to 0.`,
    );
  };

  const handleResetLedgers = () => {
    setGivenFacts(INITIAL_GIVEN_FACTS);
    setEducatedGuesses(INITIAL_EDUCATED_GUESSES);
    setRevision(1);
    setPlanSteps(INITIAL_PLAN);
    setStallCount(2);
    setReplanRequired(true);
    setLedgerNote(
      "ProgressLedger reached stall_limit=2; outer-loop replan required or promote verified guesses.",
    );
  };

  const tabs: { id: GovernanceTabId; label: string }[] = [
    { id: "pivot-guard", label: "Anti-Rerun Pivot Guard (ADR-265)" },
    { id: "single-writer", label: "Single-Writer Topology Guard (ADR-266)" },
    { id: "dual-ledger", label: "Dual-Ledger Orchestrator (ADR-266)" },
  ];

  return (
    <section
      aria-label="Swarm Governance Control Plane"
      style={rootStyle}
      data-tenant={tenant}
    >
      {/* ADR-238 Honesty Strip */}
      <div role="note" style={honestyStripStyle}>
        <div style={{ fontWeight: 600 }}>
          ADR-238 Honesty Boundary ·{" "}
          <code>
            repository_local_only · deterministic client-side mirror of
            packages/plane3_flywheel/&#123;pivot_guard,dual_ledger&#125;.py
          </code>
        </div>
        <div style={badgeRowStyle}>
          <StatusTag kind="illustrative">repository_local_only</StatusTag>
          <StatusTag kind="reading">external_m5_acceptance: not_established</StatusTag>
          <StatusTag kind="company">hosted_release_authorized: false</StatusTag>
        </div>
      </div>

      {/* 3-Tab Control Bar */}
      <div
        role="tablist"
        aria-label="Swarm Governance Controls"
        style={tablistStyle}
      >
        {tabs.map((tab) => {
          const selected = activeTab === tab.id;
          return (
            <button
              key={tab.id}
              id={`swarm-tab-${tab.id}`}
              type="button"
              role="tab"
              aria-selected={selected}
              aria-controls={`swarm-panel-${tab.id}`}
              onClick={() => setActiveTab(tab.id)}
              style={{
                padding: "0.45rem 0.75rem",
                borderRadius: "6px",
                border: selected ? "1.5px solid var(--accent)" : "1px solid var(--line)",
                background: selected ? "var(--accent)" : "var(--bg)",
                color: selected ? "var(--paper)" : "var(--text)",
                fontWeight: selected ? 600 : 500,
                fontSize: "0.84rem",
                lineHeight: 1.3,
              }}
            >
              {tab.label}
            </button>
          );
        })}
      </div>

      {/* Panel A: Anti-Rerun Pivot Guard (ADR-265) */}
      {activeTab === "pivot-guard" && (
        <div
          id="swarm-panel-pivot-guard"
          role="tabpanel"
          aria-labelledby="swarm-tab-pivot-guard"
          style={panelStyle}
        >
          <div style={badgeRowStyle}>
            <StatusTag kind={pivotAction === "FORCE_STRUCTURAL_PIVOT" ? "company" : "public"}>
              {pivotAction}
            </StatusTag>
            <StatusTag kind={freshContextRequired ? "reading" : "illustrative"}>
              fresh_context_required: {String(freshContextRequired)}
            </StatusTag>
            <StatusTag kind={recipeABlocked ? "company" : "public"}>
              Recipe A: {recipeABlocked ? "BLOCKED" : "OPEN"}
            </StatusTag>
          </div>

          <div style={metricGridStyle}>
            <div style={metricCardStyle}>
              <p style={metricLabelStyle}>Consecutive Stalled</p>
              <p style={metricValueStyle}>{stalledReruns}</p>
            </div>
            <div style={metricCardStyle}>
              <p style={metricLabelStyle}>Rerun : Pivot Ratio</p>
              <p style={metricValueStyle}>{rerunToPivotRatio.toFixed(2)}</p>
            </div>
            <div style={metricCardStyle}>
              <p style={metricLabelStyle}>Structural Pivots</p>
              <p style={metricValueStyle}>{structuralPivots}</p>
            </div>
            <div style={metricCardStyle}>
              <p style={metricLabelStyle}>Blocked Family</p>
              <p style={metricValueStyle}>{recipeABlocked ? "Recipe A" : "none"}</p>
            </div>
          </div>

          <ButtonRow label="Anti-Rerun Pivot Guard Actions">
            <Button
              variant="primary"
              size="sm"
              disabled={recipeABlocked}
              onClick={handleLogStalledRerun}
            >
              Log Stalled Rerun (Recipe A)
            </Button>
            <Button
              variant="secondary"
              size="sm"
              onClick={handleExecuteStructuralPivot}
            >
              Execute Structural Pivot (Recipe B)
            </Button>
            <Button variant="quiet" size="sm" onClick={handleResetPivotGuard}>
              Reset Guard
            </Button>
          </ButtonRow>

          {pivotAction === "FORCE_STRUCTURAL_PIVOT" && (
            <div role="status" style={alertBlockedStyle}>
              <strong>FORCE_STRUCTURAL_PIVOT</strong> triggered —{" "}
              <code>fresh_context_required: true</code>. Hypothesis family{" "}
              <strong>Recipe A</strong> is blocked after exceeding the 2-stall
              patience cap. Execute a structural pivot to <strong>Recipe B</strong>{" "}
              with fresh context to clear the stall.
            </div>
          )}

          <div>
            <p style={metricLabelStyle}>Evaluation Attempt Log ({pivotAttempts.length})</p>
            <ul style={listStyle}>
              {pivotAttempts.map((item) => (
                <li key={item.id} style={listItemStyle}>
                  <strong>{item.id}</strong> · {item.family} · score{" "}
                  <code>{item.score.toFixed(3)}</code> ·{" "}
                  <code>{item.action}</code> — {item.note}
                </li>
              ))}
            </ul>
          </div>
        </div>
      )}

      {/* Panel B: Single-Writer Topology Guard (ADR-266) */}
      {activeTab === "single-writer" && (
        <div
          id="swarm-panel-single-writer"
          role="tabpanel"
          aria-labelledby="swarm-tab-single-writer"
          style={panelStyle}
        >
          <div style={metricGridStyle}>
            <div style={metricCardStyle}>
              <p style={metricLabelStyle}>Active Single Writer</p>
              <p style={metricValueStyle}>{activeWriter ?? "none"}</p>
            </div>
            <div style={metricCardStyle}>
              <p style={metricLabelStyle}>Read-Only Researchers</p>
              <p style={metricValueStyle}>
                {leases.filter((l) => l.mode === "read_only_researcher").length}
              </p>
            </div>
            <div style={metricCardStyle}>
              <p style={metricLabelStyle}>Total Active Leases</p>
              <p style={metricValueStyle}>{leases.length}</p>
            </div>
          </div>

          <ButtonRow label="Single-Writer Topology Guard Actions">
            <Button variant="primary" size="sm" onClick={handleAcquireWriter1}>
              Acquire Writer Lease (Agent-1)
            </Button>
            <Button
              variant="destructive"
              size="sm"
              onClick={handleAttemptSecondWriter}
            >
              Attempt 2nd Writer (Agent-2)
            </Button>
            <Button variant="secondary" size="sm" onClick={handleAddResearcher}>
              Add Read-Only Researcher
            </Button>
            <Button
              variant="secondary"
              size="sm"
              onClick={handleTestContaminatedReviewer}
            >
              Test Contaminated Reviewer
            </Button>
            <Button variant="quiet" size="sm" onClick={handleResetLeases}>
              Reset Leases
            </Button>
          </ButtonRow>

          <div
            role="status"
            style={
              topologyFeedback.kind === "blocked" ? alertBlockedStyle : alertOkStyle
            }
          >
            {topologyFeedback.message}
          </div>

          <div>
            <p style={metricLabelStyle}>Active Lease Board ({leases.length})</p>
            {leases.length === 0 ? (
              <p style={{ margin: "0.45rem 0 0", fontSize: "0.84rem", color: "var(--sub)" }}>
                No active leases. Use the controls above to test single-writer serialization and parallel read-only fan-out.
              </p>
            ) : (
              <ul style={listStyle}>
                {leases.map((lease) => (
                  <li key={lease.agentId} style={listItemStyle}>
                    <div style={badgeRowStyle}>
                      <strong>{lease.agentId}</strong>
                      <StatusTag
                        kind={lease.mode === "single_writer" ? "company" : "public"}
                      >
                        {lease.mode}
                      </StatusTag>
                      <span style={monoCodeStyle}>
                        shared_coder_context: {String(lease.sharedCoderContext)}
                      </span>
                    </div>
                    <div style={{ ...monoCodeStyle, marginTop: "0.25rem" }}>
                      tools: {lease.tools.join(", ")}
                    </div>
                  </li>
                ))}
              </ul>
            )}
          </div>
        </div>
      )}

      {/* Panel C: Dual-Ledger Orchestrator (ADR-266) */}
      {activeTab === "dual-ledger" && (
        <div
          id="swarm-panel-dual-ledger"
          role="tabpanel"
          aria-labelledby="swarm-tab-dual-ledger"
          style={panelStyle}
        >
          <div style={metricGridStyle}>
            <div style={metricCardStyle}>
              <p style={metricLabelStyle}>TaskLedger Revision</p>
              <p style={metricValueStyle}>v{revision}</p>
            </div>
            <div style={metricCardStyle}>
              <p style={metricLabelStyle}>Given Facts</p>
              <p style={metricValueStyle}>{givenFacts.length}</p>
            </div>
            <div style={metricCardStyle}>
              <p style={metricLabelStyle}>Educated Guesses</p>
              <p style={metricValueStyle}>{educatedGuesses.length}</p>
            </div>
            <div style={metricCardStyle}>
              <p style={metricLabelStyle}>ProgressLedger Stall</p>
              <p style={metricValueStyle}>
                stall_count: {stallCount} · replan_required: {String(replanRequired)}
              </p>
            </div>
          </div>

          <ButtonRow label="Dual-Ledger Orchestrator Actions">
            <Button
              variant="primary"
              size="sm"
              disabled={educatedGuesses.length === 0}
              onClick={handlePromoteGuess}
            >
              Promote Guess with SHA-256 Proof
            </Button>
            <Button variant="secondary" size="sm" onClick={handleTriggerReplan}>
              Trigger Outer-Loop Replan
            </Button>
            <Button variant="quiet" size="sm" onClick={handleResetLedgers}>
              Reset Ledgers
            </Button>
          </ButtonRow>

          <div
            role="status"
            style={replanRequired ? alertBlockedStyle : alertOkStyle}
          >
            {ledgerNote}
          </div>

          <div style={twoColStyle}>
            <div style={{ minWidth: 0 }}>
              <p style={metricLabelStyle}>
                TaskLedger · given_facts ({givenFacts.length})
              </p>
              <ul style={listStyle}>
                {givenFacts.map((fact) => (
                  <li key={fact.text} style={listItemStyle}>
                    <div>{fact.text}</div>
                    {fact.sha256 && (
                      <div style={{ ...monoCodeStyle, marginTop: "0.25rem" }}>
                        sha256:{fact.sha256}
                      </div>
                    )}
                  </li>
                ))}
              </ul>
            </div>

            <div style={{ minWidth: 0 }}>
              <p style={metricLabelStyle}>
                TaskLedger · educated_guesses ({educatedGuesses.length})
              </p>
              {educatedGuesses.length === 0 ? (
                <p style={{ margin: "0.45rem 0 0", fontSize: "0.84rem", color: "var(--sub)" }}>
                  No unverified guesses remaining.
                </p>
              ) : (
                <ul style={listStyle}>
                  {educatedGuesses.map((guess) => (
                    <li key={guess.text} style={listItemStyle}>
                      <div>{guess.text}</div>
                      <div style={{ ...monoCodeStyle, marginTop: "0.25rem" }}>
                        pending proof: sha256:{guess.proofSha256.slice(0, 16)}…
                      </div>
                    </li>
                  ))}
                </ul>
              )}
            </div>
          </div>

          <div style={{ minWidth: 0 }}>
            <p style={metricLabelStyle}>Active Plan (Revision v{revision})</p>
            <ul style={listStyle}>
              {planSteps.map((step) => (
                <li key={step} style={listItemStyle}>
                  {step}
                </li>
              ))}
            </ul>
          </div>
        </div>
      )}
    </section>
  );
}

export default SwarmGovernancePanel;
