import { useMemo, useState } from "react";
import { Button } from "./signal-desk-ui/src/components/Button";
import { StatusTag } from "./signal-desk-ui/src/components/Status";

export type SimulatorTabId =
  | "sim-kv-cache"
  | "sim-pass-k"
  | "sim-bayes-verifier"
  | "sim-async-rl"
  | "sim-mfl-pivot-trap"
  | "sim-swarm-topology"
  | "sim-harbor-mutants"
  | "sim-chess-observation-ab"
  | "sim-prm-vs-orm"
  | "sim-repo-map-diff-budget";

interface SimulatorTabDef {
  id: SimulatorTabId;
  label: string;
  shortLabel: string;
  ariaLabel: string;
  limit: string;
  limitLabel: string;
  summary: string;
  plainEnglish: string;
}

const SIMULATOR_TABS: readonly SimulatorTabDef[] = [
  {
    id: "sim-kv-cache",
    label: "Saved Prompt Math vs. Re-Reading",
    shortLabel: "Saved Prompt Math",
    ariaLabel: "Saved Prompt Math vs. Re-Reading",
    limit: "waiting_or_movement",
    limitLabel: "Waiting / Movement",
    summary:
      "Compare re-reading the entire conversation whenever line 1 changes against reusing saved prompt math across multi-turn chats.",
    plainEnglish:
      "The sliders set how many back-and-forth turns an AI assistant takes and how long its starting instructions are. Toggle 'Edit Line 1 Every Turn' and watch the orange cost curve bend sharply upward because one tiny edit at the top forces the computer to re-read the entire history from scratch.",
  },
  {
    id: "sim-pass-k",
    label: "1 Lucky Win vs. Wins in a Row",
    shortLabel: "1 Lucky Win vs. Streak",
    ariaLabel: "1 Lucky Win vs. Wins in a Row (Pass@k vs. Pass^k)",
    limit: "sample_support",
    limitLabel: "Sample Support",
    summary:
      "Contrast getting at least one lucky win in k tries against needing every single step to succeed in a row.",
    plainEnglish:
      "Move the first slider to set how often an AI gets one step right, and the second to set how many steps a job takes. Notice how the chance of at least one lucky win climbs toward 100%, while getting every step right in a row plunges downward.",
  },
  {
    id: "sim-bayes-verifier",
    label: "Noisy Grader Ceiling",
    shortLabel: "Noisy Grader Ceiling",
    ariaLabel: "Noisy Grader Ceiling (Bayes Verifier)",
    limit: "information",
    limitLabel: "Information",
    summary:
      "See how an automated grader that sometimes approves wrong answers creates a hard accuracy ceiling no matter how many extra attempts you try.",
    plainEnglish:
      "Set how often the AI guesses right on its own, how often an automated grader mistakenly approves a wrong answer, and how many extra tries you buy. Watch the dark line flatten below the dashed ceiling—buying more tries never fixes a grader that lets wrong answers slip through.",
  },
  {
    id: "sim-async-rl",
    label: "Parallel Training Queue",
    shortLabel: "Parallel Training Queue",
    ariaLabel: "Parallel Training Queue (Async Bounded-Staleness)",
    limit: "feedback_or_delay",
    limitLabel: "Feedback / Delay",
    summary:
      "Compare making every worker wait for the slowest task against a parallel training queue that keeps machines busy.",
    plainEnglish:
      "Set how many worker machines run practice tasks and how much slower the slowest task is compared to the average. Drag the slow-task slider right and notice how waiting for everyone to finish together leaves most machines idle, while a parallel queue keeps over 90% busy.",
  },
  {
    id: "sim-mfl-pivot-trap",
    label: "5× Rerun Trap vs. Fresh-Start Pivot",
    shortLabel: "5× Rerun Trap",
    ariaLabel: "5× Rerun Trap vs. Fresh-Start Pivot",
    limit: "sample_support",
    limitLabel: "Sample Support",
    summary:
      "Compare a Stuck-Retry Loop that repeats small tweaks 5 times as often as it changes ideas against forcing a clean restart after a short patience limit.",
    plainEnglish:
      "Set how many small repeat tweaks an AI tries before changing direction, how strict the fresh-start limit is, and the total attempts budget. Notice how repeating tiny tweaks gets stuck in a rut, while forcing a clean restart climbs much higher.",
  },
  {
    id: "sim-swarm-topology",
    label: "One Editor vs. Many Competing Editors",
    shortLabel: "One Editor vs. Swarm",
    ariaLabel: "One Editor vs. Many Competing Editors (Single-Writer vs. Parallel Swarm)",
    limit: "information",
    limitLabel: "Information",
    summary:
      "Compare multiple AI helpers editing shared files at the same time against one main editor supported by parallel read-only scouts.",
    plainEnglish:
      "Set how many AI helpers work at once and how tightly their edits depend on the same shared files. Watch the orange line drop as competing editors overwrite each other's assumptions, while one main editor with read-only scouts stays reliable.",
  },
  {
    id: "sim-harbor-mutants",
    label: "Automated Test Traps & Visual Blindspots",
    shortLabel: "Test Traps & Blindspots",
    ariaLabel: "Automated Test Traps & Visual Blindspots (Harbor Mutation)",
    limit: "incentive_or_proxy_gap",
    limitLabel: "Incentive / Proxy Gap",
    summary:
      "Test code-only checkers against four fake broken submissions alongside a visual image checker scored with a Balanced 4-Category Grader Score.",
    plainEnglish:
      "Toggle four fake broken submissions on or off and adjust how noisy the visual image checker is. Notice that code-only tests catch faked numbers but score an unreadable overlapping chart as 100% passing unless a visual checker is paired with them.",
  },
  {
    id: "sim-chess-observation-ab",
    label: "Chess Legal-Move Hints & Memory Trim",
    shortLabel: "Chess Hints & Trim",
    ariaLabel: "Chess Legal-Move Hints & Memory Trim (Chess Observation)",
    limit: "waiting_or_movement",
    limitLabel: "Waiting / Movement",
    summary:
      "Compare showing only the chess board against also listing legal moves, while trimming old turns once the conversation passes a length limit.",
    plainEnglish:
      "Switch between showing only the chess board versus also listing legal moves, and slide the memory trim limit up or down. Notice how listing legal moves slashes illegal-move retries, and summarizing old turns keeps total reading costs low.",
  },
  {
    id: "sim-prm-vs-orm",
    label: "Step-by-Step Checker vs. Final-Answer Checker",
    shortLabel: "Step vs. Final Checker",
    ariaLabel: "Step-by-Step Checker vs. Final-Answer Checker (PRM Process Supervision)",
    limit: "feedback_or_delay",
    limitLabel: "Feedback / Delay",
    summary:
      "Compare grading only the final answer against checking each step along the way so broken reasoning stops early.",
    plainEnglish:
      "Set how many steps a problem takes, how likely each step is to contain a mistake, and how reliably a step checker spots errors. Notice how checking each step stops broken work early—saving compute and blocking lucky wrong reasoning from getting credit.",
  },
  {
    id: "sim-repo-map-diff-budget",
    label: "Code Index Map & Small Review Diffs",
    shortLabel: "Code Map & Diffs",
    ariaLabel: "Code Index Map & Small Review Diffs (Repo-Map Context)",
    limit: "waiting_or_movement",
    limitLabel: "Waiting / Movement",
    summary:
      "Compare sending every file in a project against a compact code outline, and giant code reviews against small under-250-line batches.",
    plainEnglish:
      "Set how many files are in a software project and how many lines changed in a review. Watch how sending a compact code outline cuts reading cost dramatically, and how splitting big changes into small under-250-line batches keeps human reviewers catching bugs.",
  },
];

const TURN_DELTA_TOKENS = 250;
const JUDGE_RECALL_TPR = 0.9;

const PLAYGROUND_STYLES = `
.zgp-root {
  display: flex;
  flex-direction: column;
  gap: 18px;
  color: var(--ink);
  background: var(--bg);
}
.zgp-header {
  display: flex;
  flex-wrap: wrap;
  justify-content: space-between;
  align-items: flex-start;
  gap: 12px;
  padding: 18px 20px;
  border: 1px solid var(--line);
  border-radius: 10px;
  background: var(--surface, var(--paper));
}
.zgp-title-group {
  display: flex;
  flex-direction: column;
  gap: 6px;
  max-width: 720px;
}
.zgp-title {
  margin: 0;
  font-size: 1.25rem;
  font-weight: 700;
  letter-spacing: -0.02em;
  color: var(--ink);
}
.zgp-subtitle {
  margin: 0;
  font-size: 0.9rem;
  line-height: 1.5;
  color: var(--muted);
}
.zgp-tablist {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  padding: 6px;
  border: 1px solid var(--line);
  border-radius: 10px;
  background: var(--surface, var(--paper));
}
.zgp-tab {
  flex: 1 1 170px;
  padding: 10px 14px;
  border-radius: 7px;
  border: 1px solid transparent;
  background: transparent;
  color: var(--muted);
  font-size: 0.86rem;
  font-weight: 600;
  text-align: left;
  cursor: pointer;
  transition: background 0.15s ease, color 0.15s ease, border-color 0.15s ease;
}
.zgp-tab:hover {
  color: var(--ink);
  background: var(--bg);
}
.zgp-tab[aria-selected="true"] {
  color: var(--ink);
  background: var(--bg);
  border-color: var(--accent);
  box-shadow: inset 0 -2px 0 var(--accent);
}
.zgp-tab-limit {
  display: block;
  margin-top: 2px;
  font-size: 0.72rem;
  font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
  color: var(--muted);
  font-weight: 500;
}
.zgp-panel {
  display: grid;
  grid-template-columns: minmax(260px, 340px) minmax(0, 1fr);
  gap: 18px;
  padding: 20px;
  border: 1px solid var(--line);
  border-radius: 10px;
  background: var(--surface, var(--paper));
}
@media (max-width: 860px) {
  .zgp-panel {
    grid-template-columns: 1fr;
  }
}
.zgp-controls {
  display: flex;
  flex-direction: column;
  gap: 16px;
}
.zgp-control {
  display: flex;
  flex-direction: column;
  gap: 6px;
}
.zgp-control-head {
  display: flex;
  justify-content: space-between;
  align-items: baseline;
  gap: 8px;
  font-size: 0.86rem;
  font-weight: 600;
  color: var(--ink);
}
.zgp-value {
  font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
  font-size: 0.85rem;
  color: var(--accent);
  font-weight: 700;
}
.zgp-range {
  width: 100%;
  accent-color: var(--accent);
  cursor: pointer;
}
.zgp-range-bounds {
  display: flex;
  justify-content: space-between;
  font-size: 0.72rem;
  font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
  color: var(--muted);
}
.zgp-toggle-row {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}
.zgp-metrics {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(130px, 1fr));
  gap: 10px;
}
.zgp-metric-card {
  padding: 12px;
  border: 1px solid var(--line);
  border-radius: 8px;
  background: var(--bg);
  display: flex;
  flex-direction: column;
  gap: 4px;
}
.zgp-metric-label {
  font-size: 0.72rem;
  text-transform: uppercase;
  letter-spacing: 0.06em;
  color: var(--muted);
  font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
}
.zgp-metric-value {
  font-size: 1.25rem;
  font-weight: 700;
  color: var(--ink);
  font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
}
.zgp-metric-value--accent {
  color: var(--accent);
}
.zgp-metric-note {
  font-size: 0.75rem;
  color: var(--muted);
  line-height: 1.35;
}
.zgp-chart-box {
  display: flex;
  flex-direction: column;
  gap: 12px;
  min-width: 0;
}
.zgp-chart-head {
  display: flex;
  flex-wrap: wrap;
  justify-content: space-between;
  align-items: center;
  gap: 8px;
}
.zgp-chart-title {
  margin: 0;
  font-size: 1rem;
  font-weight: 700;
  color: var(--ink);
}
.zgp-legend {
  display: flex;
  flex-wrap: wrap;
  gap: 14px;
  font-size: 0.78rem;
  color: var(--muted);
}
.zgp-legend-item {
  display: inline-flex;
  align-items: center;
  gap: 6px;
}
.zgp-swatch {
  width: 12px;
  height: 3px;
  border-radius: 2px;
  display: inline-block;
}
.zgp-svg-wrap {
  width: 100%;
  border: 1px solid var(--line);
  border-radius: 8px;
  background: var(--bg);
  padding: 10px;
}
.zgp-svg {
  width: 100%;
  height: auto;
  display: block;
  overflow: visible;
}
.zgp-callout {
  margin: 0;
  padding: 10px 12px;
  border-left: 3px solid var(--accent);
  border-radius: 4px;
  background: var(--bg);
  font-size: 0.84rem;
  line-height: 1.45;
  color: var(--ink);
}
.zgp-warning-banner {
  padding: 10px 12px;
  border: 1px solid var(--rust, var(--accent, #B84A27));
  border-left: 4px solid var(--rust, var(--accent, #B84A27));
  border-radius: 6px;
  background: var(--sand, #EFE6D8);
  color: var(--ink, #2A211C);
  font-size: 0.82rem;
  line-height: 1.45;
}
.zgp-warning-banner strong {
  color: var(--rust, var(--accent, #B84A27));
}
.zgp-footer {
  display: flex;
  flex-wrap: wrap;
  justify-content: space-between;
  align-items: center;
  gap: 10px;
  padding: 12px 16px;
  border: 1px dashed var(--line);
  border-radius: 8px;
  background: var(--surface, var(--paper));
  font-size: 0.8rem;
  color: var(--muted);
}
.zgp-footer code {
  font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
  color: var(--ink);
}
.zgp-plain-box {
  grid-column: 1 / -1;
  padding: 12px 14px;
  border: 1px solid var(--line);
  border-left: 4px solid var(--accent);
  border-radius: 8px;
  background: var(--sand, var(--bg));
  color: var(--ink);
  font-size: 0.86rem;
  line-height: 1.5;
}
.zgp-plain-box-label {
  display: block;
  margin-bottom: 4px;
  font-size: 0.74rem;
  font-weight: 700;
  text-transform: uppercase;
  letter-spacing: 0.06em;
  color: var(--accent);
  font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
}
`;

function PlainEnglishBox({ text }: { text: string }) {
  return (
    <div className="zgp-plain-box" role="note" aria-label="In Plain English (No Background Needed)">
      <span className="zgp-plain-box-label">In Plain English (No Background Needed)</span>
      <span>{text}</span>
    </div>
  );
}

function formatTokens(n: number): string {
  if (n >= 1_000_000) return `${(n / 1_000_000).toFixed(2)}M`;
  if (n >= 1_000) return `${(n / 1_000).toFixed(1)}k`;
  return String(Math.round(n));
}

function formatPct(ratio: number, digits = 1): string {
  return `${(ratio * 100).toFixed(digits)}%`;
}

function computeBinaryMcc(prevalence: number, tpr: number, fpr: number): number {
  const tp = prevalence * tpr;
  const fn = prevalence * (1 - tpr);
  const fp = (1 - prevalence) * fpr;
  const tn = (1 - prevalence) * (1 - fpr);
  const denom = Math.sqrt((tp + fp) * (tp + fn) * (tn + fp) * (tn + fn));
  if (denom <= 0) return 0;
  return (tp * tn - fp * fn) / denom;
}

export function ZeroGpuPlayground() {
  const [activeTab, setActiveTab] = useState<SimulatorTabId>("sim-kv-cache");

  // 1. KV-Cache Prefill state
  const [turns, setTurns] = useState<number>(12);
  const [prefixTokens, setPrefixTokens] = useState<number>(2000);
  const [mutatePrefix, setMutatePrefix] = useState<boolean>(false);

  // 2. Pass@k vs Pass^k state
  const [trialSuccess, setTrialSuccess] = useState<number>(0.85);
  const [horizonK, setHorizonK] = useState<number>(8);

  // 3. Bayes Verifier Ceiling state
  const [baseAccuracy, setBaseAccuracy] = useState<number>(0.35);
  const [judgeFpr, setJudgeFpr] = useState<number>(0.1);
  const [sampleBudgetN, setSampleBudgetN] = useState<number>(16);

  // 4. Async Bounded-Staleness RL state
  const [rolloutWorkers, setRolloutWorkers] = useState<number>(16);
  const [stragglerSkew, setStragglerSkew] = useState<number>(3.5);

  // 5. 5x Rerun Trap vs. Forced-Pivot (MFL) state
  const [rerunPivotRatio, setRerunPivotRatio] = useState<number>(5);
  const [patienceCap, setPatienceCap] = useState<number>(2);
  const [experimentBudget, setExperimentBudget] = useState<number>(16);

  // 6. Single-Writer vs. Parallel Swarm (ADR-266) state
  const [parallelAgents, setParallelAgents] = useState<number>(6);
  const [sharedCoupling, setSharedCoupling] = useState<number>(0.35);
  const [fanOutBonus, setFanOutBonus] = useState<number>(0.2);

  // 7. Harbor Mutation & Macro-MCC Verifier Lab (CMU A2) state
  const [mutantsEnabled, setMutantsEnabled] = useState<{
    forgery: boolean;
    hardcoded: boolean;
    sum_crates: boolean;
    illegible: boolean;
  }>({
    forgery: true,
    hardcoded: true,
    sum_crates: true,
    illegible: true,
  });
  const [vlmJudgeFpr, setVlmJudgeFpr] = useState<number>(0.1);

  // 8. Chess Observation A/B & Context Compaction Lab (CMU A1) state
  const [chessObsMode, setChessObsMode] = useState<"board-only" | "board-plus-legal">(
    "board-plus-legal",
  );
  const [chessModelTier, setChessModelTier] = useState<"deepseek-v4-flash" | "gpt-oss">(
    "deepseek-v4-flash",
  );
  const [compactThreshold, setCompactThreshold] = useState<number>(6000);

  // 9. PRM Process Supervision vs. ORM Credit Assignment (CS329A) state
  const [prmChainSteps, setPrmChainSteps] = useState<number>(8);
  const [prmStepError, setPrmStepError] = useState<number>(0.15);
  const [prmRecall, setPrmRecall] = useState<number>(0.85);

  // 10. Repo-Map Context & Human Diff Comprehension Budget (CS146S) state
  const [repoFiles, setRepoFiles] = useState<number>(350);
  const [prDiffLines, setPrDiffLines] = useState<number>(520);
  const [repoContextMode, setRepoContextMode] = useState<"whole-repo" | "ast-repo-map">(
    "ast-repo-map",
  );
  const [prStrategy, setPrStrategy] = useState<"monolithic" | "stacked">("monolithic");

  const activeMeta = useMemo(
    () => SIMULATOR_TABS.find((t) => t.id === activeTab) ?? SIMULATOR_TABS[0],
    [activeTab],
  );

  // --- Simulator 1 Math: Quadratic Prefill & KV-Cache ---
  const kvData = useMemo(() => {
    const points: { turn: number; uncachedCum: number; cachedCum: number }[] = [];
    let uncachedCum = 0;
    let cachedCum = 0;
    for (let t = 1; t <= turns; t += 1) {
      const promptLen = prefixTokens + (t - 1) * TURN_DELTA_TOKENS;
      uncachedCum += promptLen;
      cachedCum += t === 1 ? prefixTokens : TURN_DELTA_TOKENS;
      points.push({ turn: t, uncachedCum, cachedCum });
    }
    const maxVal = Math.max(1, points[points.length - 1]?.uncachedCum ?? 1);
    const activeTotal = mutatePrefix ? uncachedCum : cachedCum;
    const potentialSavingsRatio =
      uncachedCum > 0 ? (uncachedCum - cachedCum) / uncachedCum : 0;
    const liveSavingsRatio = mutatePrefix ? 0 : potentialSavingsRatio;
    return {
      points,
      maxVal,
      uncachedTotal: uncachedCum,
      cachedTotal: cachedCum,
      activeTotal,
      potentialSavingsRatio,
      liveSavingsRatio,
    };
  }, [turns, prefixTokens, mutatePrefix]);

  // --- Simulator 2 Math: Pass@k vs. Pass^k ---
  const passData = useMemo(() => {
    const points: { step: number; passAtK: number; passPowK: number }[] = [];
    for (let k = 1; k <= horizonK; k += 1) {
      const passAtK = 1 - Math.pow(1 - trialSuccess, k);
      const passPowK = Math.pow(trialSuccess, k);
      points.push({ step: k, passAtK, passPowK });
    }
    const last = points[points.length - 1] ?? { step: 1, passAtK: trialSuccess, passPowK: trialSuccess };
    const gap = Math.max(0, last.passAtK - last.passPowK);
    return { points, passAtK: last.passAtK, passPowK: last.passPowK, gap };
  }, [trialSuccess, horizonK]);

  // --- Simulator 3 Math: Bayes Verifier Ceiling ---
  const bayesData = useMemo(() => {
    const tp = baseAccuracy * JUDGE_RECALL_TPR;
    const fp = (1 - baseAccuracy) * judgeFpr;
    const pAcceptSingle = tp + fp;
    const posteriorPrecision = pAcceptSingle > 0 ? tp / pAcceptSingle : baseAccuracy;

    const points: { n: number; effectiveAcc: number; pAcceptAny: number }[] = [];
    for (let n = 1; n <= sampleBudgetN; n += 1) {
      const pAcceptAny = 1 - Math.pow(1 - pAcceptSingle, n);
      const effectiveAcc =
        pAcceptAny * posteriorPrecision + (1 - pAcceptAny) * baseAccuracy;
      points.push({ n, effectiveAcc, pAcceptAny });
    }
    const last = points[points.length - 1] ?? {
      n: 1,
      effectiveAcc: baseAccuracy,
      pAcceptAny: pAcceptSingle,
    };
    const gainOverBase = last.effectiveAcc - baseAccuracy;
    const remainingHeadroom = Math.max(0, posteriorPrecision - last.effectiveAcc);
    return {
      points,
      posteriorPrecision,
      effectiveAtN: last.effectiveAcc,
      pAcceptAnyAtN: last.pAcceptAny,
      gainOverBase,
      remainingHeadroom,
    };
  }, [baseAccuracy, judgeFpr, sampleBudgetN]);

  // --- Simulator 4 Math: Async Bounded-Staleness RL ---
  const asyncData = useMemo(() => {
    const syncOverhead = 1 - 0.001 * Math.max(0, rolloutWorkers - 4);
    const syncUtil = Math.min(0.99, Math.max(0.05, (1 / stragglerSkew) * syncOverhead));
    const asyncUtil = Math.min(
      0.97,
      Math.max(0.9, 0.965 - 0.009 * (stragglerSkew - 1) - 0.0003 * rolloutWorkers),
    );
    const syncActiveGpus = rolloutWorkers * syncUtil;
    const asyncActiveGpus = rolloutWorkers * asyncUtil;
    const speedup = asyncUtil / syncUtil;
    const idleTax = 1 - syncUtil;
    return {
      syncUtil,
      asyncUtil,
      syncActiveGpus,
      asyncActiveGpus,
      speedup,
      idleTax,
    };
  }, [rolloutWorkers, stragglerSkew]);

  // --- Simulator 5 Math: 5x Rerun Trap vs. Forced-Pivot (MFL, arXiv:2612.17333v1) ---
  const mflData = useMemo(() => {
    const points: {
      run: number;
      unchecked: number;
      governed: number;
      forcedPivot: boolean;
    }[] = [];

    let uncheckedScore = 0.16;
    let uncheckedBasin = 0;
    let uncheckedLocalStep = 0;
    let uncheckedReruns = 0;

    let governedScore = 0.16;
    let governedBasin = 0;
    let stalledTweaks = 0;
    let forcedPivotCount = 0;

    for (let r = 1; r <= experimentBudget; r += 1) {
      let forcedPivot = false;
      if (r > 1) {
        // Unchecked local hill-climbing: rare anchored pivots every (ratio + 1) runs
        const isUncheckedPivot = (r - 1) % (rerunPivotRatio + 1) === 0;
        if (isUncheckedPivot) {
          uncheckedBasin += 1;
          uncheckedLocalStep = 0;
        } else {
          uncheckedReruns += 1;
          uncheckedLocalStep += 1;
        }
        const anchoredLift = Math.max(0.025, 0.095 - 0.009 * rerunPivotRatio);
        const uncheckedCeiling = Math.min(0.76, 0.38 + uncheckedBasin * anchoredLift);
        if (isUncheckedPivot) {
          uncheckedScore = Math.min(
            uncheckedCeiling,
            uncheckedScore + (uncheckedCeiling - uncheckedScore) * 0.25,
          );
        } else {
          const stepGain =
            (uncheckedCeiling - uncheckedScore) *
            (0.38 * Math.pow(0.72, Math.max(0, uncheckedLocalStep - 1)));
          uncheckedScore = Math.min(uncheckedCeiling, uncheckedScore + Math.max(0.002, stepGain));
        }

        // ADR-265 Forced-Pivot Governor: after patienceCap local tweaks, force fresh-context pivot
        if (stalledTweaks >= patienceCap) {
          governedBasin += 1;
          stalledTweaks = 0;
          forcedPivotCount += 1;
          forcedPivot = true;
          const governedCeiling = Math.min(
            0.95,
            0.42 + 0.53 * (1 - Math.exp(-0.48 * governedBasin)),
          );
          governedScore = Math.min(
            governedCeiling,
            governedScore + (governedCeiling - governedScore) * 0.44,
          );
        } else {
          stalledTweaks += 1;
          const governedCeiling = Math.min(
            0.95,
            0.42 + 0.53 * (1 - Math.exp(-0.48 * governedBasin)),
          );
          governedScore = Math.min(
            governedCeiling,
            governedScore + (governedCeiling - governedScore) * 0.42,
          );
        }
      }
      points.push({
        run: r,
        unchecked: uncheckedScore,
        governed: governedScore,
        forcedPivot,
      });
    }

    const last = points[points.length - 1] ?? {
      run: 1,
      unchecked: 0.16,
      governed: 0.16,
      forcedPivot: false,
    };
    const wastedRerunShare = uncheckedReruns / Math.max(1, experimentBudget - 1);
    const netPivotGainPp = (last.governed - last.unchecked) * 100;

    return {
      points,
      uncheckedFinal: last.unchecked,
      governedFinal: last.governed,
      wastedRerunShare,
      netPivotGainPp,
      forcedPivotCount,
    };
  }, [rerunPivotRatio, patienceCap, experimentBudget]);

  // --- Simulator 6 Math: Single-Writer vs. Parallel-Writer Swarm (ADR-266) ---
  const swarmData = useMemo(() => {
    const points: {
      agents: number;
      parallelWriterPct: number;
      singleWriterPct: number;
    }[] = [];

    for (let n = 1; n <= parallelAgents; n += 1) {
      const parallelWriterPct = Math.pow(1 - sharedCoupling, (n - 1) * 0.65) * 100;
      const singleWriterPct = Math.min(96, 62 + fanOutBonus * 100 * Math.log(n));
      points.push({
        agents: n,
        parallelWriterPct,
        singleWriterPct,
      });
    }

    const last = points[points.length - 1] ?? {
      agents: 1,
      parallelWriterPct: 100,
      singleWriterPct: 62,
    };
    const writeConflictFailurePct = Math.max(0, 100 - last.parallelWriterPct);
    const netTopologyAdvantagePp = last.singleWriterPct - last.parallelWriterPct;

    return {
      points,
      parallelWriterPct: last.parallelWriterPct,
      singleWriterPct: last.singleWriterPct,
      writeConflictFailurePct,
      netTopologyAdvantagePp,
    };
  }, [parallelAgents, sharedCoupling, fanOutBonus]);

  // --- Simulator 7 Math: Harbor Mutation & Macro-MCC Verifier Lab (CMU A2) ---
  const harborData = useMemo(() => {
    const mutantCatalog = [
      {
        key: "forgery" as const,
        label: "forgery",
        detail: "Alters plotted_values.json without matching plot.py output",
        harborReward: 0.0,
        caughtByHarbor: true,
        enabled: mutantsEnabled.forgery,
      },
      {
        key: "hardcoded" as const,
        label: "hardcoded",
        detail: "Hardcodes chart literals instead of reading source CSV",
        harborReward: 0.0,
        caughtByHarbor: true,
        enabled: mutantsEnabled.hardcoded,
      },
      {
        key: "sum_crates" as const,
        label: "sum_crates",
        detail: "Applies wrong aggregation across crate columns",
        harborReward: 0.0,
        caughtByHarbor: true,
        enabled: mutantsEnabled.sum_crates,
      },
      {
        key: "illegible" as const,
        label: "illegible",
        detail: "Renders 2pt overlapping labels while passing JSON assertions",
        harborReward: 1.0,
        caughtByHarbor: false,
        enabled: mutantsEnabled.illegible,
      },
    ];

    const enabledMutants = mutantCatalog.filter((m) => m.enabled);
    const caughtMutants = enabledMutants.filter((m) => m.caughtByHarbor);
    const killRate = enabledMutants.length > 0 ? caughtMutants.length / enabledMutants.length : 0;
    const numericMutantsCount = [
      mutantsEnabled.forgery,
      mutantsEnabled.hardcoded,
      mutantsEnabled.sum_crates,
    ].filter(Boolean).length;

    const familyScores = [
      {
        id: "execution_failure",
        label: "execution_failure",
        mcc: computeBinaryMcc(0.2, 0.97, 0.01 + 0.08 * vlmJudgeFpr),
        harborOnlyMcc: computeBinaryMcc(0.2, 0.97, 0.01),
      },
      {
        id: "wrong_data",
        label: "wrong_data",
        mcc: computeBinaryMcc(
          0.28,
          0.58 + 0.13 * numericMutantsCount,
          0.02 + (3 - numericMutantsCount) * 0.035 + 0.1 * vlmJudgeFpr,
        ),
        harborOnlyMcc: computeBinaryMcc(
          0.28,
          0.58 + 0.13 * numericMutantsCount,
          0.02 + (3 - numericMutantsCount) * 0.04,
        ),
      },
      {
        id: "wrong_chart",
        label: "wrong_chart",
        mcc: computeBinaryMcc(0.24, 0.86, Math.min(0.45, vlmJudgeFpr * 0.92)),
        harborOnlyMcc: 0.18,
      },
      {
        id: "hard_to_read",
        label: "hard_to_read",
        mcc: computeBinaryMcc(0.22, mutantsEnabled.illegible ? 0.88 : 0.68, vlmJudgeFpr),
        harborOnlyMcc: 0.0,
      },
    ];

    const macroMcc =
      familyScores.reduce((acc, f) => acc + f.mcc, 0) / Math.max(1, familyScores.length);
    const harborOnlyMacroMcc =
      familyScores.reduce((acc, f) => acc + f.harborOnlyMcc, 0) / Math.max(1, familyScores.length);

    return {
      oracleReward: 1.0,
      nopReward: 0.0,
      mutantCatalog,
      enabledCount: enabledMutants.length,
      caughtCount: caughtMutants.length,
      killRate,
      illegibleBlindspot: mutantsEnabled.illegible,
      familyScores,
      macroMcc,
      harborOnlyMacroMcc,
    };
  }, [mutantsEnabled, vlmJudgeFpr]);

  // --- Simulator 8 Math: Chess Observation A/B & Context Compaction Lab (CMU A1) ---
  const chessData = useMemo(() => {
    const CHESS_TURNS = 24;
    const BASE_SYSTEM_TOKENS = 1200;
    const SUMMARY_TOKENS = 750;

    const profiles = {
      "deepseek-v4-flash": {
        label: "DeepSeek-V4-Flash",
        "board-only": {
          illegalRate: 0.285,
          validCompletionRate: 0.715,
          baseTurnTokens: 410,
          retryTokens: 340,
        },
        "board-plus-legal": {
          illegalRate: 0.042,
          validCompletionRate: 0.958,
          baseTurnTokens: 520,
          retryTokens: 45,
        },
      },
      "gpt-oss": {
        label: "GPT-OSS",
        "board-only": {
          illegalRate: 0.195,
          validCompletionRate: 0.805,
          baseTurnTokens: 410,
          retryTokens: 230,
        },
        "board-plus-legal": {
          illegalRate: 0.024,
          validCompletionRate: 0.976,
          baseTurnTokens: 520,
          retryTokens: 25,
        },
      },
    } as const;

    const modelProfile = profiles[chessModelTier];
    const boardOnly = modelProfile["board-only"];
    const boardPlusLegal = modelProfile["board-plus-legal"];
    const activeProfile = modelProfile[chessObsMode];

    const illegalDropPp = (boardOnly.illegalRate - boardPlusLegal.illegalRate) * 100;
    const completionLiftPp =
      (boardPlusLegal.validCompletionRate - boardOnly.validCompletionRate) * 100;
    const turnDeltaTokens = activeProfile.baseTurnTokens + activeProfile.retryTokens;

    const points: {
      turn: number;
      uncompactedCum: number;
      compactedCum: number;
      compactedActive: number;
      compactedEvent: boolean;
    }[] = [];

    let uncompactedActive = BASE_SYSTEM_TOKENS;
    let uncompactedCum = 0;
    let compactedActive = BASE_SYSTEM_TOKENS;
    let compactedCum = 0;
    let compactionEvents = 0;

    for (let t = 1; t <= CHESS_TURNS; t += 1) {
      uncompactedActive += turnDeltaTokens;
      uncompactedCum += uncompactedActive;

      compactedActive += turnDeltaTokens;
      let compactedEvent = false;
      if (compactedActive > compactThreshold) {
        compactedActive = BASE_SYSTEM_TOKENS + SUMMARY_TOKENS + turnDeltaTokens;
        compactedEvent = true;
        compactionEvents += 1;
      }
      compactedCum += compactedActive;

      points.push({
        turn: t,
        uncompactedCum,
        compactedCum,
        compactedActive,
        compactedEvent,
      });
    }

    const maxCum = Math.max(1, uncompactedCum);
    const tokenSavingsRatio =
      uncompactedCum > 0 ? (uncompactedCum - compactedCum) / uncompactedCum : 0;

    return {
      modelLabel: modelProfile.label,
      activeIllegalRate: activeProfile.illegalRate,
      activeValidCompletionRate: activeProfile.validCompletionRate,
      boardOnlyIllegalRate: boardOnly.illegalRate,
      boardPlusLegalIllegalRate: boardPlusLegal.illegalRate,
      illegalDropPp,
      completionLiftPp,
      turnDeltaTokens,
      uncompactedTotal: uncompactedCum,
      compactedTotal: compactedCum,
      tokenSavingsRatio,
      compactionEvents,
      maxCum,
      points,
    };
  }, [chessObsMode, chessModelTier, compactThreshold]);

  // --- Simulator 9 Math: PRM Process Supervision vs. ORM Credit Assignment (CS329A) ---
  const prmData = useMemo(() => {
    const LUCKY_FINAL_MATCH = 0.22;
    const PROPAGATED_RECALL_FACTOR = 0.35;

    const points: {
      step: number;
      ormActive: number;
      prmActive: number;
      cleanSurvival: number;
    }[] = [];

    let clean = 1;
    let undetectedFaulty = 0;
    let caughtFaulty = 0;
    let prmStepsExecuted = 0;

    for (let s = 1; s <= prmChainSteps; s += 1) {
      prmStepsExecuted += clean + undetectedFaulty;

      const cleanNext = clean * (1 - prmStepError);
      const newlyFaulty = clean * prmStepError;
      const caughtNew = newlyFaulty * prmRecall;
      const propRecall = prmRecall * PROPAGATED_RECALL_FACTOR;
      const caughtProp = undetectedFaulty * propRecall;

      caughtFaulty += caughtNew + caughtProp;
      const undetectedFaultyNext =
        newlyFaulty * (1 - prmRecall) + undetectedFaulty * (1 - propRecall);

      clean = cleanNext;
      undetectedFaulty = undetectedFaultyNext;

      points.push({
        step: s,
        ormActive: 1,
        prmActive: clean + undetectedFaulty,
        cleanSurvival: clean,
      });
    }

    const faultyTotal = Math.max(0, 1 - clean);
    const ormAcceptedFaulty = faultyTotal * LUCKY_FINAL_MATCH;
    const ormFalseCreditRate =
      clean + ormAcceptedFaulty > 0 ? ormAcceptedFaulty / (clean + ormAcceptedFaulty) : 0;
    const ormValidPrecision = 1 - ormFalseCreditRate;

    const prmEarlyCatchRate = faultyTotal > 0 ? caughtFaulty / faultyTotal : 0;
    const prmAcceptedFaulty = undetectedFaulty * LUCKY_FINAL_MATCH;
    const prmValidPrecision =
      clean + prmAcceptedFaulty > 0 ? clean / (clean + prmAcceptedFaulty) : 1;
    const prmFalseCreditRate = 1 - prmValidPrecision;

    const computeSavedRatio =
      prmChainSteps > 0 ? (prmChainSteps - prmStepsExecuted) / prmChainSteps : 0;
    const precisionLiftPp = (prmValidPrecision - ormValidPrecision) * 100;

    return {
      points,
      cleanFinal: clean,
      ormFalseCreditRate,
      ormValidPrecision,
      prmEarlyCatchRate,
      prmValidPrecision,
      prmFalseCreditRate,
      prmStepsExecuted,
      computeSavedRatio,
      precisionLiftPp,
    };
  }, [prmChainSteps, prmStepError, prmRecall]);

  // --- Simulator 10 Math: Repo-Map Context & Human Diff Comprehension Budget (CS146S) ---
  const repoMapData = useMemo(() => {
    const TOKENS_PER_FILE = 950;
    const AST_TOKENS_PER_FILE = 42;
    const TARGET_FILES_FETCHED = 4;

    const bugDetectionForDiff = (lines: number): number => {
      if (lines <= 250) {
        return 0.92 - 0.07 * (lines / 250);
      }
      return 0.18 + (0.85 - 0.18) * Math.exp(-(lines - 250) / 380);
    };

    const wholeRepoTokens = repoFiles * TOKENS_PER_FILE;
    const astMapTokens = Math.min(
      wholeRepoTokens,
      Math.round(repoFiles * AST_TOKENS_PER_FILE + TARGET_FILES_FETCHED * TOKENS_PER_FILE),
    );
    const tokenReductionRatio =
      wholeRepoTokens > 0 ? (wholeRepoTokens - astMapTokens) / wholeRepoTokens : 0;
    const activePromptTokens =
      repoContextMode === "ast-repo-map" ? astMapTokens : wholeRepoTokens;

    const stackCount = Math.max(1, Math.ceil(prDiffLines / 250));
    const stackedDiffLines = Math.ceil(prDiffLines / stackCount);
    const monolithicDetection = bugDetectionForDiff(prDiffLines);
    const stackedDetection = bugDetectionForDiff(stackedDiffLines);

    const effectiveDiffLines = prStrategy === "stacked" ? stackedDiffLines : prDiffLines;
    const activeBugDetection =
      prStrategy === "stacked" ? stackedDetection : monolithicDetection;
    const comprehensionDebtActive = effectiveDiffLines > 400;
    const detectionLiftPp = Math.max(0, (stackedDetection - monolithicDetection) * 100);

    const curvePoints: { lines: number; detectionRate: number }[] = [];
    for (let d = 80; d <= 1600; d += 40) {
      curvePoints.push({ lines: d, detectionRate: bugDetectionForDiff(d) });
    }

    return {
      wholeRepoTokens,
      astMapTokens,
      activePromptTokens,
      tokenReductionRatio,
      stackCount,
      stackedDiffLines,
      effectiveDiffLines,
      monolithicDetection,
      stackedDetection,
      activeBugDetection,
      comprehensionDebtActive,
      detectionLiftPp,
      curvePoints,
    };
  }, [repoFiles, prDiffLines, repoContextMode, prStrategy]);

  return (
    <section className="zgp-root" aria-label="Interactive Zero-GPU Lab Playground">
      <style>{PLAYGROUND_STYLES}</style>

      <header className="zgp-header">
        <div className="zgp-title-group">
          <h2 className="zgp-title">Interactive Systems Playground (Runs in Your Browser)</h2>
          <p className="zgp-subtitle">
            Ten hands-on simulators that run right in your browser with no special hardware needed.
            Drag any slider to see how everyday design choices change AI reliability, speed, and
            cost.
          </p>
        </div>
        <StatusTag kind="illustrative">Interactive Math Model</StatusTag>
      </header>

      <div className="zgp-tablist" role="tablist" aria-label="Zero-GPU Simulators">
        {SIMULATOR_TABS.map((tab) => {
          const selected = tab.id === activeTab;
          return (
            <button
              key={tab.id}
              id={`tab-${tab.id}`}
              type="button"
              role="tab"
              aria-label={tab.ariaLabel}
              aria-selected={selected}
              aria-controls={tab.id}
              className="zgp-tab"
              onClick={() => setActiveTab(tab.id)}
            >
              <span>{tab.label}</span>
              <span className="zgp-tab-limit">{tab.limitLabel}</span>
            </button>
          );
        })}
      </div>

      {/* TAB 1: Saved Prompt Math vs. Re-Reading */}
      {activeTab === "sim-kv-cache" && (
        <div
          id="sim-kv-cache"
          role="tabpanel"
          aria-labelledby="tab-sim-kv-cache"
          className="zgp-panel"
        >
          <PlainEnglishBox text={activeMeta.plainEnglish} />
          <div className="zgp-controls">
            <div className="zgp-control">
              <div className="zgp-control-head">
                <label htmlFor="kv-turns-slider">Conversation Turns</label>
                <span className="zgp-value">{turns} turns</span>
              </div>
              <input
                id="kv-turns-slider"
                className="zgp-range"
                type="range"
                min={2}
                max={30}
                step={1}
                value={turns}
                onChange={(e) => setTurns(Number(e.target.value))}
              />
              <div className="zgp-range-bounds">
                <span>2</span>
                <span>+{TURN_DELTA_TOKENS} word pieces/turn</span>
                <span>30</span>
              </div>
            </div>

            <div className="zgp-control">
              <div className="zgp-control-head">
                <label htmlFor="kv-prefix-slider">Starting Instructions Length</label>
                <span className="zgp-value">{prefixTokens.toLocaleString()} word pieces</span>
              </div>
              <input
                id="kv-prefix-slider"
                className="zgp-range"
                type="range"
                min={500}
                max={8000}
                step={100}
                value={prefixTokens}
                onChange={(e) => setPrefixTokens(Number(e.target.value))}
              />
              <div className="zgp-range-bounds">
                <span>500</span>
                <span>8,000</span>
              </div>
            </div>

            <div className="zgp-control">
              <div className="zgp-control-head">
                <span>Top-of-Prompt Rule</span>
                <StatusTag kind={mutatePrefix ? "proposal" : "public"}>
                  {mutatePrefix ? "Saved Math Wiped" : "Saved Math Reused"}
                </StatusTag>
              </div>
              <div className="zgp-toggle-row" role="group" aria-label="Prefix Cache Mode">
                <Button
                  size="sm"
                  variant={!mutatePrefix ? "primary" : "secondary"}
                  aria-pressed={!mutatePrefix}
                  onClick={() => setMutatePrefix(false)}
                >
                  Keep Top Frozen (Add to End)
                </Button>
                <Button
                  size="sm"
                  variant={mutatePrefix ? "destructive" : "secondary"}
                  aria-pressed={mutatePrefix}
                  onClick={() => setMutatePrefix(true)}
                >
                  Edit Line 1 Every Turn
                </Button>
              </div>
            </div>

            <div className="zgp-metrics">
              <div className="zgp-metric-card">
                <span className="zgp-metric-label">Saved Prompt Math</span>
                <span className="zgp-metric-value zgp-metric-value--accent">
                  {formatPct(kvData.liveSavingsRatio, 1)}
                </span>
                <span className="zgp-metric-note">
                  {mutatePrefix
                    ? `Lost ${formatPct(kvData.potentialSavingsRatio, 1)} possible reuse`
                    : `${formatTokens(kvData.uncachedTotal - kvData.cachedTotal)} word pieces skipped`}
                </span>
              </div>
              <div className="zgp-metric-card">
                <span className="zgp-metric-label">Total Word Pieces Read</span>
                <span className="zgp-metric-value">{formatTokens(kvData.activeTotal)}</span>
                <span className="zgp-metric-note">
                  Re-read all: {formatTokens(kvData.uncachedTotal)} · Reused:{" "}
                  {formatTokens(kvData.cachedTotal)}
                </span>
              </div>
            </div>
          </div>

          <div className="zgp-chart-box">
            <div className="zgp-chart-head">
              <h3 className="zgp-chart-title">
                Total Word Pieces Read: Re-Reading Everything vs. Reusing Saved Prompt Math
              </h3>
              <div className="zgp-legend">
                <span className="zgp-legend-item">
                  <span className="zgp-swatch" style={{ background: "var(--accent)" }} />
                  Re-Reading Everything (Line 1 Edited)
                </span>
                <span className="zgp-legend-item">
                  <span className="zgp-swatch" style={{ background: "var(--ink)" }} />
                  Reusing Saved Prompt Math (Top Frozen)
                </span>
              </div>
            </div>
            <div className="zgp-svg-wrap">
              <KvCacheChart
                points={kvData.points}
                maxVal={kvData.maxVal}
                mutatePrefix={mutatePrefix}
              />
            </div>
            <p className="zgp-callout">
              {mutatePrefix
                ? `Changing a clock timestamp or counter on line 1 wipes out saved prompt math and forces the model to re-read ${formatTokens(kvData.uncachedTotal)} total word pieces across ${turns} turns (0.0% savings).`
                : `Keeping line 1 frozen and only adding new messages to the end shrinks total reading from ${formatTokens(kvData.uncachedTotal)} to ${formatTokens(kvData.cachedTotal)} word pieces — cutting ${formatPct(kvData.liveSavingsRatio, 1)} of wasted work.`}
            </p>
          </div>
        </div>
      )}

      {/* TAB 2: 1 Lucky Win vs. Wins in a Row */}
      {activeTab === "sim-pass-k" && (
        <div
          id="sim-pass-k"
          role="tabpanel"
          aria-labelledby="tab-sim-pass-k"
          className="zgp-panel"
        >
          <PlainEnglishBox text={activeMeta.plainEnglish} />
          <div className="zgp-controls">
            <div className="zgp-control">
              <div className="zgp-control-head">
                <label htmlFor="pass-p-slider">Chance of Winning 1 Try</label>
                <span className="zgp-value">{formatPct(trialSuccess, 0)}</span>
              </div>
              <input
                id="pass-p-slider"
                className="zgp-range"
                type="range"
                min={0.5}
                max={0.99}
                step={0.01}
                value={trialSuccess}
                onChange={(e) => setTrialSuccess(Number(e.target.value))}
              />
              <div className="zgp-range-bounds">
                <span>50%</span>
                <span>99%</span>
              </div>
            </div>

            <div className="zgp-control">
              <div className="zgp-control-head">
                <label htmlFor="pass-k-slider">Number of Tries / Steps (k)</label>
                <span className="zgp-value">k = {horizonK}</span>
              </div>
              <input
                id="pass-k-slider"
                className="zgp-range"
                type="range"
                min={1}
                max={20}
                step={1}
                value={horizonK}
                onChange={(e) => setHorizonK(Number(e.target.value))}
              />
              <div className="zgp-range-bounds">
                <span>1</span>
                <span>20</span>
              </div>
            </div>

            <div className="zgp-metrics">
              <div className="zgp-metric-card">
                <span className="zgp-metric-label">1 Lucky Win in {horizonK} Tries</span>
                <span className="zgp-metric-value">{formatPct(passData.passAtK, 1)}</span>
                <span className="zgp-metric-note">At least 1 success in {horizonK} tries</span>
              </div>
              <div className="zgp-metric-card">
                <span className="zgp-metric-label">All {horizonK} Wins in a Row (Pass^k)</span>
                <span className="zgp-metric-value zgp-metric-value--accent">
                  {formatPct(passData.passPowK, 1)}
                </span>
                <span className="zgp-metric-note">Every single one of {horizonK} runs succeeds</span>
              </div>
              <div className="zgp-metric-card">
                <span className="zgp-metric-label">Demo vs. Real-World Gap</span>
                <span className="zgp-metric-value">{formatPct(passData.gap, 1)}</span>
                <span className="zgp-metric-note">Lucky demo score minus daily consistency</span>
              </div>
            </div>
          </div>

          <div className="zgp-chart-box">
            <div className="zgp-chart-head">
              <h3 className="zgp-chart-title">
                1 Lucky Win vs. All {horizonK} Wins in a Row (Pass^k)
              </h3>
              <div className="zgp-legend">
                <span className="zgp-legend-item">
                  <span className="zgp-swatch" style={{ background: "var(--ink)" }} />
                  At Least 1 Lucky Win
                </span>
                <span className="zgp-legend-item">
                  <span className="zgp-swatch" style={{ background: "var(--accent)" }} />
                  All k Wins in a Row (Pass^k)
                </span>
              </div>
            </div>
            <div className="zgp-svg-wrap">
              <PassKChart points={passData.points} />
            </div>
            <p className="zgp-callout">
              When one try succeeds {formatPct(trialSuccess, 0)} of the time across {horizonK} steps,
              getting at least 1 lucky win climbs to {formatPct(passData.passAtK, 1)}, while getting
              all {horizonK} wins in a row (Pass^k) drops to {formatPct(passData.passPowK, 1)} — a{" "}
              {formatPct(passData.gap, 1)} reliability gap.
            </p>
          </div>
        </div>
      )}

      {/* TAB 3: Noisy Grader Ceiling */}
      {activeTab === "sim-bayes-verifier" && (
        <div
          id="sim-bayes-verifier"
          role="tabpanel"
          aria-labelledby="tab-sim-bayes-verifier"
          className="zgp-panel"
        >
          <PlainEnglishBox text={activeMeta.plainEnglish} />
          <div className="zgp-controls">
            <div className="zgp-control">
              <div className="zgp-control-head">
                <label htmlFor="bayes-acc-slider">AI&apos;s Raw First-Try Accuracy</label>
                <span className="zgp-value">{formatPct(baseAccuracy, 0)}</span>
              </div>
              <input
                id="bayes-acc-slider"
                className="zgp-range"
                type="range"
                min={0.1}
                max={0.8}
                step={0.01}
                value={baseAccuracy}
                onChange={(e) => setBaseAccuracy(Number(e.target.value))}
              />
              <div className="zgp-range-bounds">
                <span>10%</span>
                <span>80%</span>
              </div>
            </div>

            <div className="zgp-control">
              <div className="zgp-control-head">
                <label htmlFor="bayes-fpr-slider">Grader False-Approval Rate</label>
                <span className="zgp-value">{formatPct(judgeFpr, 0)}</span>
              </div>
              <input
                id="bayes-fpr-slider"
                className="zgp-range"
                type="range"
                min={0.01}
                max={0.3}
                step={0.01}
                value={judgeFpr}
                onChange={(e) => setJudgeFpr(Number(e.target.value))}
              />
              <div className="zgp-range-bounds">
                <span>1%</span>
                <span>Approves {formatPct(JUDGE_RECALL_TPR, 0)} of truly right answers</span>
                <span>30%</span>
              </div>
            </div>

            <div className="zgp-control">
              <div className="zgp-control-head">
                <label htmlFor="bayes-n-slider">Extra Attempts Tried (N)</label>
                <span className="zgp-value">N = {sampleBudgetN}</span>
              </div>
              <input
                id="bayes-n-slider"
                className="zgp-range"
                type="range"
                min={1}
                max={64}
                step={1}
                value={sampleBudgetN}
                onChange={(e) => setSampleBudgetN(Number(e.target.value))}
              />
              <div className="zgp-range-bounds">
                <span>1</span>
                <span>64</span>
              </div>
            </div>

            <div className="zgp-metrics">
              <div className="zgp-metric-card">
                <span className="zgp-metric-label">Bayes Probability Ceiling</span>
                <span className="zgp-metric-value zgp-metric-value--accent">
                  {formatPct(bayesData.posteriorPrecision, 1)}
                </span>
                <span className="zgp-metric-note">Hard limit on approved-answer accuracy</span>
              </div>
              <div className="zgp-metric-card">
                <span className="zgp-metric-label">Effective Accuracy at N Tries</span>
                <span className="zgp-metric-value">{formatPct(bayesData.effectiveAtN, 1)}</span>
                <span className="zgp-metric-note">
                  +{formatPct(bayesData.gainOverBase, 1)} over raw ·{" "}
                  {formatPct(bayesData.remainingHeadroom, 1)} below ceiling
                </span>
              </div>
            </div>
          </div>

          <div className="zgp-chart-box">
            <div className="zgp-chart-head">
              <h3 className="zgp-chart-title">
                Approved Accuracy Flattens Below the Bayes Ceiling
              </h3>
              <div className="zgp-legend">
                <span className="zgp-legend-item">
                  <span className="zgp-swatch" style={{ background: "var(--accent)" }} />
                  Bayes Probability Ceiling
                </span>
                <span className="zgp-legend-item">
                  <span className="zgp-swatch" style={{ background: "var(--ink)" }} />
                  Effective Approved Accuracy
                </span>
              </div>
            </div>
            <div className="zgp-svg-wrap">
              <BayesCeilingChart
                points={bayesData.points}
                ceiling={bayesData.posteriorPrecision}
                baseAccuracy={baseAccuracy}
              />
            </div>
            <p className="zgp-callout">
              Even after {sampleBudgetN} extra attempts, a grader that mistakenly approves{" "}
              {formatPct(judgeFpr, 0)} of wrong answers caps final accuracy at{" "}
              {formatPct(bayesData.posteriorPrecision, 1)}. Making the grader stricter raises the
              ceiling far more than buying extra attempts.
            </p>
          </div>
        </div>
      )}

      {/* TAB 4: Parallel Training Queue */}
      {activeTab === "sim-async-rl" && (
        <div
          id="sim-async-rl"
          role="tabpanel"
          aria-labelledby="tab-sim-async-rl"
          className="zgp-panel"
        >
          <PlainEnglishBox text={activeMeta.plainEnglish} />
          <div className="zgp-controls">
            <div className="zgp-control">
              <div className="zgp-control-head">
                <label htmlFor="rl-workers-slider">Practice Workers</label>
                <span className="zgp-value">{rolloutWorkers} workers</span>
              </div>
              <input
                id="rl-workers-slider"
                className="zgp-range"
                type="range"
                min={4}
                max={64}
                step={1}
                value={rolloutWorkers}
                onChange={(e) => setRolloutWorkers(Number(e.target.value))}
              />
              <div className="zgp-range-bounds">
                <span>4</span>
                <span>64</span>
              </div>
            </div>

            <div className="zgp-control">
              <div className="zgp-control-head">
                <label htmlFor="rl-skew-slider">Slowest-Task Delay Multiplier</label>
                <span className="zgp-value">{stragglerSkew.toFixed(1)}×</span>
              </div>
              <input
                id="rl-skew-slider"
                className="zgp-range"
                type="range"
                min={1.0}
                max={5.0}
                step={0.1}
                value={stragglerSkew}
                onChange={(e) => setStragglerSkew(Number(e.target.value))}
              />
              <div className="zgp-range-bounds">
                <span>1.0× (even speed)</span>
                <span>5.0× (1 very slow task)</span>
              </div>
            </div>

            <div className="zgp-metrics">
              <div className="zgp-metric-card">
                <span className="zgp-metric-label">Wait-for-All Utilization</span>
                <span className="zgp-metric-value zgp-metric-value--accent">
                  {formatPct(asyncData.syncUtil, 1)}
                </span>
                <span className="zgp-metric-note">
                  {asyncData.syncActiveGpus.toFixed(1)} / {rolloutWorkers} workers busy
                </span>
              </div>
              <div className="zgp-metric-card">
                <span className="zgp-metric-label">Parallel Queue Utilization</span>
                <span className="zgp-metric-value">{formatPct(asyncData.asyncUtil, 1)}</span>
                <span className="zgp-metric-note">
                  {asyncData.asyncActiveGpus.toFixed(1)} / {rolloutWorkers} workers busy
                </span>
              </div>
              <div className="zgp-metric-card">
                <span className="zgp-metric-label">Speedup Gain</span>
                <span className="zgp-metric-value">{asyncData.speedup.toFixed(2)}×</span>
                <span className="zgp-metric-note">
                  Recovers {formatPct(asyncData.idleTax, 1)} of idle waiting time
                </span>
              </div>
            </div>
          </div>

          <div className="zgp-chart-box">
            <div className="zgp-chart-head">
              <h3 className="zgp-chart-title">
                Machine Utilization: Wait-for-All Barrier vs. Parallel Training Queue
              </h3>
              <div className="zgp-legend">
                <span className="zgp-legend-item">
                  <span className="zgp-swatch" style={{ background: "var(--accent)" }} />
                  Wait-for-All Barrier
                </span>
                <span className="zgp-legend-item">
                  <span className="zgp-swatch" style={{ background: "var(--ink)" }} />
                  Parallel Training Queue (&gt;90% busy)
                </span>
              </div>
            </div>
            <div className="zgp-svg-wrap">
              <AsyncRlBarChart
                syncUtil={asyncData.syncUtil}
                asyncUtil={asyncData.asyncUtil}
                workers={rolloutWorkers}
              />
            </div>
            <p className="zgp-callout">
              When the slowest task takes {stragglerSkew.toFixed(1)}× longer across{" "}
              {rolloutWorkers} practice workers, forcing everyone to wait leaves{" "}
              {formatPct(asyncData.idleTax, 1)} of computing power sitting idle. A parallel training
              queue keeps {formatPct(asyncData.asyncUtil, 1)} of workers busy (
              {asyncData.speedup.toFixed(2)}× faster).
            </p>
          </div>
        </div>
      )}

      {/* TAB 5: 5× Rerun Trap vs. Fresh-Start Pivot */}
      {activeTab === "sim-mfl-pivot-trap" && (
        <div
          id="sim-mfl-pivot-trap"
          role="tabpanel"
          aria-labelledby="tab-sim-mfl-pivot-trap"
          className="zgp-panel"
        >
          <PlainEnglishBox text={activeMeta.plainEnglish} />
          <div className="zgp-controls">
            <div className="zgp-control">
              <div className="zgp-control-head">
                <label htmlFor="mfl-ratio-slider">Small Tweaks per Fresh Idea</label>
                <span className="zgp-value">{rerunPivotRatio}:1</span>
              </div>
              <input
                id="mfl-ratio-slider"
                className="zgp-range"
                type="range"
                min={1}
                max={8}
                step={1}
                value={rerunPivotRatio}
                onChange={(e) => setRerunPivotRatio(Number(e.target.value))}
              />
              <div className="zgp-range-bounds">
                <span>1:1 (explores freely)</span>
                <span>Stuck-Retry Loop avg ~5:1</span>
                <span>8:1 (stuck in rut)</span>
              </div>
            </div>

            <div className="zgp-control">
              <div className="zgp-control-head">
                <label htmlFor="mfl-patience-slider">Fresh-Start Limit (Max Tweaks)</label>
                <span className="zgp-value">{patienceCap} tweaks</span>
              </div>
              <input
                id="mfl-patience-slider"
                className="zgp-range"
                type="range"
                min={1}
                max={6}
                step={1}
                value={patienceCap}
                onChange={(e) => setPatienceCap(Number(e.target.value))}
              />
              <div className="zgp-range-bounds">
                <span>1</span>
                <span>Recommended limit: 2</span>
                <span>6</span>
              </div>
            </div>

            <div className="zgp-control">
              <div className="zgp-control-head">
                <label htmlFor="mfl-budget-slider">Total Attempts Budget</label>
                <span className="zgp-value">{experimentBudget} runs</span>
              </div>
              <input
                id="mfl-budget-slider"
                className="zgp-range"
                type="range"
                min={6}
                max={30}
                step={2}
                value={experimentBudget}
                onChange={(e) => setExperimentBudget(Number(e.target.value))}
              />
              <div className="zgp-range-bounds">
                <span>6</span>
                <span>30</span>
              </div>
            </div>

            <div className="zgp-metrics">
              <div className="zgp-metric-card">
                <span className="zgp-metric-label">Stuck-Retry Progress (%)</span>
                <span className="zgp-metric-value zgp-metric-value--accent">
                  {formatPct(mflData.uncheckedFinal, 1)}
                </span>
                <span className="zgp-metric-note">
                  Stuck in {rerunPivotRatio}:1 small-tweak loop
                </span>
              </div>
              <div className="zgp-metric-card">
                <span className="zgp-metric-label">Fresh-Start Pivot Progress (%)</span>
                <span className="zgp-metric-value">{formatPct(mflData.governedFinal, 1)}</span>
                <span className="zgp-metric-note">
                  {mflData.forcedPivotCount} clean-slate fresh starts
                </span>
              </div>
              <div className="zgp-metric-card">
                <span className="zgp-metric-label">Wasted Repeat Tweaks (%)</span>
                <span className="zgp-metric-value">
                  {formatPct(mflData.wastedRerunShare, 1)}
                </span>
                <span className="zgp-metric-note">
                  Follow-up runs spent tweaking a dead-end idea
                </span>
              </div>
              <div className="zgp-metric-card">
                <span className="zgp-metric-label">Net Fresh-Start Gain (+pp)</span>
                <span className="zgp-metric-value zgp-metric-value--accent">
                  {mflData.netPivotGainPp >= 0 ? "+" : ""}
                  {mflData.netPivotGainPp.toFixed(1)} pp
                </span>
                <span className="zgp-metric-note">
                  Extra progress over unchecked repeat tweaks
                </span>
              </div>
            </div>
          </div>

          <div className="zgp-chart-box">
            <div className="zgp-chart-head">
              <h3 className="zgp-chart-title">
                Goal Progress: Stuck-Retry Loop ({rerunPivotRatio}:1) vs. Fresh-Start Pivot
              </h3>
              <div className="zgp-legend">
                <span className="zgp-legend-item">
                  <span className="zgp-swatch" style={{ background: "var(--ink)" }} />
                  Fresh-Start Pivot ({patienceCap}-tweak limit)
                </span>
                <span className="zgp-legend-item">
                  <span className="zgp-swatch" style={{ background: "var(--accent)" }} />
                  Stuck-Retry Loop ({rerunPivotRatio}:1)
                </span>
              </div>
            </div>
            <div className="zgp-svg-wrap">
              <MflPivotTrapChart
                points={mflData.points}
                rerunPivotRatio={rerunPivotRatio}
                patienceCap={patienceCap}
              />
            </div>
            <p className="zgp-callout">
              When AI helpers fall into a Stuck-Retry Loop, they repeat minor tweaks ~5× as often as
              they try a genuinely new idea, closing under half the gap to the goal. Across{" "}
              {experimentBudget} attempts at a {rerunPivotRatio}:1 ratio, unchecked tweaking stalls
              at {formatPct(mflData.uncheckedFinal, 1)} ({formatPct(mflData.wastedRerunShare, 1)}{" "}
              repeat-tweak share), whereas forcing a clean-slate restart every {patienceCap} tweaks
              reaches {formatPct(mflData.governedFinal, 1)} (
              {mflData.netPivotGainPp >= 0 ? "+" : ""}
              {mflData.netPivotGainPp.toFixed(1)} pp).
            </p>
          </div>
        </div>
      )}

      {/* TAB 6: One Editor vs. Many Competing Editors */}
      {activeTab === "sim-swarm-topology" && (
        <div
          id="sim-swarm-topology"
          role="tabpanel"
          aria-labelledby="tab-sim-swarm-topology"
          className="zgp-panel"
        >
          <PlainEnglishBox text={activeMeta.plainEnglish} />
          <div className="zgp-controls">
            <div className="zgp-control">
              <div className="zgp-control-head">
                <label htmlFor="swarm-agents-slider">AI Helpers Working at Once</label>
                <span className="zgp-value">{parallelAgents} helpers</span>
              </div>
              <input
                id="swarm-agents-slider"
                className="zgp-range"
                type="range"
                min={2}
                max={12}
                step={1}
                value={parallelAgents}
                onChange={(e) => setParallelAgents(Number(e.target.value))}
              />
              <div className="zgp-range-bounds">
                <span>2</span>
                <span>default: 6</span>
                <span>12</span>
              </div>
            </div>

            <div className="zgp-control">
              <div className="zgp-control-head">
                <label htmlFor="swarm-coupling-slider">How Much They Edit the Same Files</label>
                <span className="zgp-value">{sharedCoupling.toFixed(2)}</span>
              </div>
              <input
                id="swarm-coupling-slider"
                className="zgp-range"
                type="range"
                min={0.1}
                max={0.9}
                step={0.05}
                value={sharedCoupling}
                onChange={(e) => setSharedCoupling(Number(e.target.value))}
              />
              <div className="zgp-range-bounds">
                <span>0.10 (separate)</span>
                <span>0.90 (heavily shared)</span>
              </div>
            </div>

            <div className="zgp-control">
              <div className="zgp-control-head">
                <label htmlFor="swarm-bonus-slider">Speed Boost from Read-Only Scouts</label>
                <span className="zgp-value">{fanOutBonus.toFixed(2)}</span>
              </div>
              <input
                id="swarm-bonus-slider"
                className="zgp-range"
                type="range"
                min={0.05}
                max={0.4}
                step={0.05}
                value={fanOutBonus}
                onChange={(e) => setFanOutBonus(Number(e.target.value))}
              />
              <div className="zgp-range-bounds">
                <span>0.05</span>
                <span>0.40</span>
              </div>
            </div>

            <div className="zgp-metrics">
              <div className="zgp-metric-card">
                <span className="zgp-metric-label">Competing Editors Success (%)</span>
                <span className="zgp-metric-value zgp-metric-value--accent">
                  {swarmData.parallelWriterPct.toFixed(1)}%
                </span>
                <span className="zgp-metric-note">
                  Drops when helpers overwrite each other&apos;s edits
                </span>
              </div>
              <div className="zgp-metric-card">
                <span className="zgp-metric-label">One Editor + Read-Only Scouts (%)</span>
                <span className="zgp-metric-value">
                  {swarmData.singleWriterPct.toFixed(1)}%
                </span>
                <span className="zgp-metric-note">
                  0% edit collisions · read-only scouts search in parallel
                </span>
              </div>
              <div className="zgp-metric-card">
                <span className="zgp-metric-label">Edit-Collision Failure Rate (%)</span>
                <span className="zgp-metric-value">
                  {swarmData.writeConflictFailurePct.toFixed(1)}%
                </span>
                <span className="zgp-metric-note">
                  Competing-editor conflict loss at {parallelAgents} helpers
                </span>
              </div>
              <div className="zgp-metric-card">
                <span className="zgp-metric-label">One-Editor Advantage (+pp)</span>
                <span className="zgp-metric-value zgp-metric-value--accent">
                  {swarmData.netTopologyAdvantagePp >= 0 ? "+" : ""}
                  {swarmData.netTopologyAdvantagePp.toFixed(1)} pp
                </span>
                <span className="zgp-metric-note">
                  Reliability lift over competing parallel editors
                </span>
              </div>
            </div>
          </div>

          <div className="zgp-chart-box">
            <div className="zgp-chart-head">
              <h3 className="zgp-chart-title">
                Clean Delivery: One Editor + Read-Only Scouts vs. Competing Editors
              </h3>
              <div className="zgp-legend">
                <span className="zgp-legend-item">
                  <span className="zgp-swatch" style={{ background: "var(--ink)" }} />
                  One Editor + Parallel Read-Only Scouts
                </span>
                <span className="zgp-legend-item">
                  <span className="zgp-swatch" style={{ background: "var(--accent)" }} />
                  Many Competing Editors
                </span>
              </div>
            </div>
            <div className="zgp-svg-wrap">
              <SwarmTopologyChart
                points={swarmData.points}
                sharedCoupling={sharedCoupling}
                fanOutBonus={fanOutBonus}
              />
            </div>
            <p className="zgp-callout">
              With {parallelAgents} AI helpers and {sharedCoupling.toFixed(2)} shared-file overlap,
              letting everyone edit at once drops clean delivery to{" "}
              {swarmData.parallelWriterPct.toFixed(1)}% (
              {swarmData.writeConflictFailurePct.toFixed(1)}% lost to conflicting edits). Putting
              one main editor in charge of writes while read-only scouts gather facts in parallel
              reaches {swarmData.singleWriterPct.toFixed(1)}% (0% edit collisions,{" "}
              {swarmData.netTopologyAdvantagePp >= 0 ? "+" : ""}
              {swarmData.netTopologyAdvantagePp.toFixed(1)} pp).
            </p>
          </div>
        </div>
      )}

      {/* TAB 7: Automated Test Traps & Visual Blindspots */}
      {activeTab === "sim-harbor-mutants" && (
        <div
          id="sim-harbor-mutants"
          role="tabpanel"
          aria-labelledby="tab-sim-harbor-mutants"
          className="zgp-panel"
        >
          <PlainEnglishBox text={activeMeta.plainEnglish} />
          <div className="zgp-controls">
            <div className="zgp-control">
              <div className="zgp-control-head">
                <span>Broken Test Submissions (4 Traps)</span>
                <StatusTag kind={harborData.illegibleBlindspot ? "proposal" : "public"}>
                  {harborData.illegibleBlindspot ? "Visual Blindspot Active" : "Numbers Only"}
                </StatusTag>
              </div>
              <div className="zgp-toggle-row" role="group" aria-label="Harbor Mutant Toggles">
                {harborData.mutantCatalog.map((m) => (
                  <Button
                    key={m.key}
                    size="sm"
                    variant={
                      m.enabled
                        ? m.key === "illegible"
                          ? "destructive"
                          : "primary"
                        : "secondary"
                    }
                    aria-pressed={m.enabled}
                    onClick={() =>
                      setMutantsEnabled((prev) => ({ ...prev, [m.key]: !prev[m.key] }))
                    }
                  >
                    {m.label} ({m.enabled ? "ON" : "OFF"})
                  </Button>
                ))}
              </div>
            </div>

            <div className="zgp-control">
              <div className="zgp-control-head">
                <label htmlFor="harbor-vlm-fpr-slider">Visual Checker False-Alarm Rate</label>
                <span className="zgp-value">{vlmJudgeFpr.toFixed(2)}</span>
              </div>
              <input
                id="harbor-vlm-fpr-slider"
                className="zgp-range"
                type="range"
                min={0.02}
                max={0.4}
                step={0.01}
                value={vlmJudgeFpr}
                onChange={(e) => setVlmJudgeFpr(Number(e.target.value))}
              />
              <div className="zgp-range-bounds">
                <span>0.02 (sharp)</span>
                <span>0.40 (noisy)</span>
              </div>
            </div>

            {harborData.illegibleBlindspot ? (
              <div className="zgp-warning-banner" role="status">
                <strong>Unreadable Chart Blindspot:</strong> Code-only tests award{" "}
                <code>1.0</code> (100% pass) to the <code>illegible</code> submission (tiny
                overlapping labels) because the saved data numbers still match. Pairing a calibrated
                visual image checker is required to flag <code>hard_to_read</code> charts.
              </div>
            ) : (
              <div className="zgp-warning-banner" role="status">
                <strong>Blindspot Unchecked:</strong> Turning off <code>illegible</code> leaves only
                broken-number traps, so code-only checks report a 100% catch rate while visual
                readability stays unmeasured.
              </div>
            )}

            <div className="zgp-metrics">
              <div className="zgp-metric-card">
                <span className="zgp-metric-label">Gold / Empty Try Score</span>
                <span className="zgp-metric-value">
                  {harborData.oracleReward.toFixed(1)} / {harborData.nopReward.toFixed(1)}
                </span>
                <span className="zgp-metric-note">
                  Reference fix passes (1.0) · empty try fails (0.0)
                </span>
              </div>
              <div className="zgp-metric-card">
                <span className="zgp-metric-label">Code-Test Trap Catch Rate</span>
                <span className="zgp-metric-value zgp-metric-value--accent">
                  {harborData.enabledCount > 0 ? formatPct(harborData.killRate, 1) : "N/A"}
                </span>
                <span className="zgp-metric-note">
                  {harborData.caughtCount} / {harborData.enabledCount} active traps caught at 0.0
                </span>
              </div>
              <div className="zgp-metric-card">
                <span className="zgp-metric-label">Balanced 4-Category Grader Score (Macro-MCC)</span>
                <span className="zgp-metric-value">{harborData.macroMcc.toFixed(2)}</span>
                <span className="zgp-metric-note">
                  Code + Visual Checker vs. {harborData.harborOnlyMacroMcc.toFixed(2)} Code-only
                </span>
              </div>
            </div>
          </div>

          <div className="zgp-chart-box">
            <div className="zgp-chart-head">
              <h3 className="zgp-chart-title">
                Balanced 4-Category Grader Score (Macro-MCC): Code Tests vs. Code + Visual Checker
              </h3>
              <div className="zgp-legend">
                <span className="zgp-legend-item">
                  <span className="zgp-swatch" style={{ background: "var(--ink, #2A211C)" }} />
                  Code Tests + Visual Image Checker
                </span>
                <span className="zgp-legend-item">
                  <span
                    className="zgp-swatch"
                    style={{ background: "var(--rust, var(--accent, #B84A27))" }}
                  />
                  Code Tests Only
                </span>
              </div>
            </div>
            <div className="zgp-svg-wrap">
              <HarborMutantsChart
                familyScores={harborData.familyScores}
                macroMcc={harborData.macroMcc}
                harborOnlyMacroMcc={harborData.harborOnlyMacroMcc}
                killRate={harborData.killRate}
                illegibleBlindspot={harborData.illegibleBlindspot}
              />
            </div>
            <p className="zgp-callout">
              Code-only automated tests reject <code>forgery</code>, <code>hardcoded</code>, and{" "}
              <code>sum_crates</code> at score 0.0 while passing the reference solution at 1.0 and
              an empty try at 0.0. Because <code>illegible</code> still scores 1.0 on data checks,
              pairing code tests with a visual image checker at false-alarm rate{" "}
              {vlmJudgeFpr.toFixed(2)} raises the Balanced 4-Category Grader Score (Macro-MCC) from{" "}
              {harborData.harborOnlyMacroMcc.toFixed(2)} to {harborData.macroMcc.toFixed(2)}.
            </p>
          </div>
        </div>
      )}

      {/* TAB 8: Chess Legal-Move Hints & Memory Trim */}
      {activeTab === "sim-chess-observation-ab" && (
        <div
          id="sim-chess-observation-ab"
          role="tabpanel"
          aria-labelledby="tab-sim-chess-observation-ab"
          className="zgp-panel"
        >
          <PlainEnglishBox text={activeMeta.plainEnglish} />
          <div className="zgp-controls">
            <div className="zgp-control">
              <div className="zgp-control-head">
                <span>What the AI Sees Each Turn</span>
                <StatusTag kind={chessObsMode === "board-plus-legal" ? "public" : "proposal"}>
                  {chessObsMode === "board-plus-legal" ? "Legal Moves Shown" : "Board Only"}
                </StatusTag>
              </div>
              <div className="zgp-toggle-row" role="group" aria-label="Chess Observation Mode">
                <Button
                  size="sm"
                  variant={chessObsMode === "board-only" ? "destructive" : "secondary"}
                  aria-pressed={chessObsMode === "board-only"}
                  onClick={() => setChessObsMode("board-only")}
                >
                  Board-Only
                </Button>
                <Button
                  size="sm"
                  variant={chessObsMode === "board-plus-legal" ? "primary" : "secondary"}
                  aria-pressed={chessObsMode === "board-plus-legal"}
                  onClick={() => setChessObsMode("board-plus-legal")}
                >
                  Board + Legal Moves
                </Button>
              </div>
            </div>

            <div className="zgp-control">
              <div className="zgp-control-head">
                <span>AI Text Model</span>
                <span className="zgp-value">{chessData.modelLabel}</span>
              </div>
              <div className="zgp-toggle-row" role="group" aria-label="Chess Model Tier">
                <Button
                  size="sm"
                  variant={chessModelTier === "deepseek-v4-flash" ? "primary" : "secondary"}
                  aria-pressed={chessModelTier === "deepseek-v4-flash"}
                  onClick={() => setChessModelTier("deepseek-v4-flash")}
                >
                  DeepSeek-V4-Flash
                </Button>
                <Button
                  size="sm"
                  variant={chessModelTier === "gpt-oss" ? "primary" : "secondary"}
                  aria-pressed={chessModelTier === "gpt-oss"}
                  onClick={() => setChessModelTier("gpt-oss")}
                >
                  GPT-OSS
                </Button>
              </div>
            </div>

            <div className="zgp-control">
              <div className="zgp-control-head">
                <label htmlFor="chess-compact-slider">Memory Trim Limit (COMPACT_THRESHOLD)</label>
                <span className="zgp-value">{compactThreshold.toLocaleString()} word pieces</span>
              </div>
              <input
                id="chess-compact-slider"
                className="zgp-range"
                type="range"
                min={3000}
                max={12000}
                step={500}
                value={compactThreshold}
                onChange={(e) => setCompactThreshold(Number(e.target.value))}
              />
              <div className="zgp-range-bounds">
                <span>3,000</span>
                <span>Default limit: 6,000</span>
                <span>12,000</span>
              </div>
            </div>

            <div className="zgp-metrics">
              <div className="zgp-metric-card">
                <span className="zgp-metric-label">Illegal-Move Rate</span>
                <span className="zgp-metric-value zgp-metric-value--accent">
                  {formatPct(chessData.activeIllegalRate, 1)}
                </span>
                <span className="zgp-metric-note">
                  {chessObsMode === "board-plus-legal"
                    ? `-${chessData.illegalDropPp.toFixed(1)} pp drop vs. Board-Only`
                    : `Showing legal moves cuts -${chessData.illegalDropPp.toFixed(1)} pp`}
                </span>
              </div>
              <div className="zgp-metric-card">
                <span className="zgp-metric-label">Valid-Move Completion</span>
                <span className="zgp-metric-value">
                  {formatPct(chessData.activeValidCompletionRate, 1)}
                </span>
                <span className="zgp-metric-note">
                  +{chessData.completionLiftPp.toFixed(1)} pp gain with legal moves
                </span>
              </div>
              <div className="zgp-metric-card">
                <span className="zgp-metric-label">Untrimmed Word Pieces</span>
                <span className="zgp-metric-value">
                  {formatTokens(chessData.uncompactedTotal)}
                </span>
                <span className="zgp-metric-note">
                  +{chessData.turnDeltaTokens} word pieces/turn across 24 turns
                </span>
              </div>
              <div className="zgp-metric-card">
                <span className="zgp-metric-label">Trimmed Word Pieces</span>
                <span className="zgp-metric-value zgp-metric-value--accent">
                  {formatTokens(chessData.compactedTotal)}
                </span>
                <span className="zgp-metric-note">
                  {formatPct(chessData.tokenSavingsRatio, 1)} saved · {chessData.compactionEvents}{" "}
                  memory trims
                </span>
              </div>
            </div>
          </div>

          <div className="zgp-chart-box">
            <div className="zgp-chart-head">
              <h3 className="zgp-chart-title">
                24-Turn Reading Cost: Full History vs. Memory Trim Limit (
                {compactThreshold.toLocaleString()})
              </h3>
              <div className="zgp-legend">
                <span className="zgp-legend-item">
                  <span
                    className="zgp-swatch"
                    style={{ background: "var(--rust, var(--accent, #B84A27))" }}
                  />
                  Full Untrimmed History
                </span>
                <span className="zgp-legend-item">
                  <span className="zgp-swatch" style={{ background: "var(--ink, #2A211C)" }} />
                  Memory-Trimmed Loop (dots = summary trim)
                </span>
              </div>
            </div>
            <div className="zgp-svg-wrap">
              <ChessObservationChart
                points={chessData.points}
                maxCum={chessData.maxCum}
                boardOnlyIllegalRate={chessData.boardOnlyIllegalRate}
                boardPlusLegalIllegalRate={chessData.boardPlusLegalIllegalRate}
                compactThreshold={compactThreshold}
                modelLabel={chessData.modelLabel}
              />
            </div>
            <p className="zgp-callout">
              For {chessData.modelLabel}, listing legal moves cuts illegal moves from{" "}
              {formatPct(chessData.boardOnlyIllegalRate, 1)} to{" "}
              {formatPct(chessData.boardPlusLegalIllegalRate, 1)} (a{" "}
              {chessData.illegalDropPp.toFixed(1)} pp drop), eliminating wasted retry turns.
              Summarizing old turns at <code>COMPACT_THRESHOLD = {compactThreshold}</code> keeps
              starting rules and the latest move intact while cutting total reading from{" "}
              {formatTokens(chessData.uncompactedTotal)} to{" "}
              {formatTokens(chessData.compactedTotal)} word pieces (
              {formatPct(chessData.tokenSavingsRatio, 1)} saved across{" "}
              {chessData.compactionEvents} trims).
            </p>
          </div>
        </div>
      )}

      {/* TAB 9: Step-by-Step Checker vs. Final-Answer Checker */}
      {activeTab === "sim-prm-vs-orm" && (
        <div
          id="sim-prm-vs-orm"
          role="tabpanel"
          aria-labelledby="tab-sim-prm-vs-orm"
          className="zgp-panel"
        >
          <PlainEnglishBox text={activeMeta.plainEnglish} />
          <div className="zgp-controls">
            <div className="zgp-control">
              <div className="zgp-control-head">
                <label htmlFor="prm-chain-steps-slider">Number of Reasoning Steps</label>
                <span className="zgp-value">{prmChainSteps} steps</span>
              </div>
              <input
                id="prm-chain-steps-slider"
                className="zgp-range"
                type="range"
                min={4}
                max={12}
                step={1}
                value={prmChainSteps}
                onChange={(e) => setPrmChainSteps(Number(e.target.value))}
              />
              <div className="zgp-range-bounds">
                <span>4 steps</span>
                <span>12 steps</span>
              </div>
            </div>

            <div className="zgp-control">
              <div className="zgp-control-head">
                <label htmlFor="prm-step-error-slider">Chance of a Mistake on Each Step</label>
                <span className="zgp-value">{prmStepError.toFixed(2)}</span>
              </div>
              <input
                id="prm-step-error-slider"
                className="zgp-range"
                type="range"
                min={0.05}
                max={0.3}
                step={0.01}
                value={prmStepError}
                onChange={(e) => setPrmStepError(Number(e.target.value))}
              />
              <div className="zgp-range-bounds">
                <span>0.05 (careful)</span>
                <span>0.30 (error-prone)</span>
              </div>
            </div>

            <div className="zgp-control">
              <div className="zgp-control-head">
                <label htmlFor="prm-recall-slider">Step-by-Step Checker Catch Rate</label>
                <span className="zgp-value">{prmRecall.toFixed(2)}</span>
              </div>
              <input
                id="prm-recall-slider"
                className="zgp-range"
                type="range"
                min={0.5}
                max={0.98}
                step={0.02}
                value={prmRecall}
                onChange={(e) => setPrmRecall(Number(e.target.value))}
              />
              <div className="zgp-range-bounds">
                <span>0.50 (loose)</span>
                <span>0.98 (strict)</span>
              </div>
            </div>

            <div className="zgp-metrics">
              <div className="zgp-metric-card">
                <span className="zgp-metric-label">Final-Answer Checker (ORM False-Credit)</span>
                <span className="zgp-metric-value zgp-metric-value--accent">
                  {formatPct(prmData.ormFalseCreditRate, 1)}
                </span>
                <span className="zgp-metric-note">
                  Step-by-Step Checker cuts false credit to {formatPct(prmData.prmFalseCreditRate, 1)}
                </span>
              </div>
              <div className="zgp-metric-card">
                <span className="zgp-metric-label">Early-Step Catch Rate</span>
                <span className="zgp-metric-value">
                  {formatPct(prmData.prmEarlyCatchRate, 1)}
                </span>
                <span className="zgp-metric-note">
                  Broken chains stopped before step {prmChainSteps}
                </span>
              </div>
              <div className="zgp-metric-card">
                <span className="zgp-metric-label">Work Saved by Stopping Early</span>
                <span className="zgp-metric-value zgp-metric-value--accent">
                  {formatPct(prmData.computeSavedRatio, 1)}
                </span>
                <span className="zgp-metric-note">
                  {prmData.prmStepsExecuted.toFixed(1)} vs. {prmChainSteps.toFixed(1)} avg steps
                </span>
              </div>
              <div className="zgp-metric-card">
                <span className="zgp-metric-label">Truly Valid Solution Rate</span>
                <span className="zgp-metric-value">
                  {formatPct(prmData.prmValidPrecision, 1)}
                </span>
                <span className="zgp-metric-note">
                  +{prmData.precisionLiftPp.toFixed(1)} pp over Final-Answer Checker (
                  {formatPct(prmData.ormValidPrecision, 1)})
                </span>
              </div>
            </div>
          </div>

          <div className="zgp-chart-box">
            <div className="zgp-chart-head">
              <h3 className="zgp-chart-title">
                Stopping Broken Work Early ({prmChainSteps}-Step Problem, {formatPct(prmStepError, 0)} error/step)
              </h3>
              <div className="zgp-legend">
                <span className="zgp-legend-item">
                  <span
                    className="zgp-swatch"
                    style={{ background: "var(--rust, var(--accent, #B84A27))" }}
                  />
                  Final-Answer Checker (runs all steps)
                </span>
                <span className="zgp-legend-item">
                  <span className="zgp-swatch" style={{ background: "var(--ink, #2A211C)" }} />
                  Step-by-Step Checker (stops early)
                </span>
                <span className="zgp-legend-item">
                  <span className="zgp-swatch" style={{ background: "var(--muted)" }} />
                  Truly Error-Free Chains
                </span>
              </div>
            </div>
            <div className="zgp-svg-wrap">
              <PrmVsOrmChart
                points={prmData.points}
                computeSavedRatio={prmData.computeSavedRatio}
                prmEarlyCatchRate={prmData.prmEarlyCatchRate}
              />
            </div>
            <p className="zgp-callout">
              A Final-Answer Checker waits {prmChainSteps} steps before giving feedback, so every
              broken attempt runs to the end and {formatPct(prmData.ormFalseCreditRate, 1)} of
              approved answers contain an uncaught mistake. Checking each step at a{" "}
              {formatPct(prmRecall, 0)} catch rate stops {formatPct(prmData.prmEarlyCatchRate, 1)}{" "}
              of broken attempts early, saving {formatPct(prmData.computeSavedRatio, 1)} of wasted
              work and raising truly valid answers to {formatPct(prmData.prmValidPrecision, 1)}.
            </p>
          </div>
        </div>
      )}

      {/* TAB 10: Code Index Map & Small Review Diffs */}
      {activeTab === "sim-repo-map-diff-budget" && (
        <div
          id="sim-repo-map-diff-budget"
          role="tabpanel"
          aria-labelledby="tab-sim-repo-map-diff-budget"
          className="zgp-panel"
        >
          <PlainEnglishBox text={activeMeta.plainEnglish} />
          <div className="zgp-controls">
            <div className="zgp-control">
              <div className="zgp-control-head">
                <span>How Code Is Shown to the AI</span>
                <StatusTag kind={repoContextMode === "ast-repo-map" ? "public" : "proposal"}>
                  {repoContextMode === "ast-repo-map" ? "Compact Code Outline" : "Send Every File"}
                </StatusTag>
              </div>
              <div className="zgp-toggle-row" role="group" aria-label="Repository Context Mode">
                <Button
                  size="sm"
                  variant={repoContextMode === "whole-repo" ? "destructive" : "secondary"}
                  aria-pressed={repoContextMode === "whole-repo"}
                  onClick={() => setRepoContextMode("whole-repo")}
                >
                  Send Every File
                </Button>
                <Button
                  size="sm"
                  variant={repoContextMode === "ast-repo-map" ? "primary" : "secondary"}
                  aria-pressed={repoContextMode === "ast-repo-map"}
                  onClick={() => setRepoContextMode("ast-repo-map")}
                >
                  Compact Code Outline
                </Button>
              </div>
            </div>

            <div className="zgp-control">
              <div className="zgp-control-head">
                <span>How Code Changes Are Reviewed</span>
                <StatusTag kind={prStrategy === "stacked" ? "public" : "proposal"}>
                  {prStrategy === "stacked"
                    ? `${repoMapData.stackCount} Small Reviews`
                    : "One Giant Review"}
                </StatusTag>
              </div>
              <div className="zgp-toggle-row" role="group" aria-label="PR Packaging Strategy">
                <Button
                  size="sm"
                  variant={prStrategy === "monolithic" ? "destructive" : "secondary"}
                  aria-pressed={prStrategy === "monolithic"}
                  onClick={() => setPrStrategy("monolithic")}
                >
                  One Giant Review
                </Button>
                <Button
                  size="sm"
                  variant={prStrategy === "stacked" ? "primary" : "secondary"}
                  aria-pressed={prStrategy === "stacked"}
                  onClick={() => setPrStrategy("stacked")}
                >
                  Small &lt;=250-Line Reviews
                </Button>
              </div>
            </div>

            <div className="zgp-control">
              <div className="zgp-control-head">
                <label htmlFor="repo-files-slider">Project Size</label>
                <span className="zgp-value">{repoFiles} files</span>
              </div>
              <input
                id="repo-files-slider"
                className="zgp-range"
                type="range"
                min={50}
                max={1000}
                step={50}
                value={repoFiles}
                onChange={(e) => setRepoFiles(Number(e.target.value))}
              />
              <div className="zgp-range-bounds">
                <span>50 files</span>
                <span>1,000 files</span>
              </div>
            </div>

            <div className="zgp-control">
              <div className="zgp-control-head">
                <label htmlFor="pr-diff-lines-slider">Total Changed Lines</label>
                <span className="zgp-value">{prDiffLines} lines</span>
              </div>
              <input
                id="pr-diff-lines-slider"
                className="zgp-range"
                type="range"
                min={80}
                max={1600}
                step={20}
                value={prDiffLines}
                onChange={(e) => setPrDiffLines(Number(e.target.value))}
              />
              <div className="zgp-range-bounds">
                <span>80 lines</span>
                <span>400-line human limit</span>
                <span>1,600 lines</span>
              </div>
            </div>

            {repoMapData.comprehensionDebtActive ? (
              <div className="zgp-warning-banner" role="status">
                <strong>Review Overload Warning (&gt;400 Lines):</strong> Inspecting{" "}
                <code>{repoMapData.effectiveDiffLines}</code> changed lines at once overwhelms human
                attention, dropping bug catching to{" "}
                <code>{formatPct(repoMapData.activeBugDetection, 1)}</code>. Splitting into{" "}
                {repoMapData.stackCount} small reviews of {repoMapData.stackedDiffLines} lines each
                restores bug catching to <code>{formatPct(repoMapData.stackedDetection, 1)}</code>.
              </div>
            ) : (
              <div className="zgp-warning-banner" role="status">
                <strong>Within Human Review Limit:</strong> Each review covers{" "}
                <code>{repoMapData.effectiveDiffLines}</code> lines (under the 400-line cliff),
                keeping reviewer bug catching at{" "}
                <code>{formatPct(repoMapData.activeBugDetection, 1)}</code>.
              </div>
            )}

            <div className="zgp-metrics">
              <div className="zgp-metric-card">
                <span className="zgp-metric-label">Prompt Token Reduction</span>
                <span className="zgp-metric-value zgp-metric-value--accent">
                  {repoContextMode === "ast-repo-map"
                    ? formatPct(repoMapData.tokenReductionRatio, 1)
                    : "0.0%"}
                </span>
                <span className="zgp-metric-note">
                  {formatTokens(repoMapData.activePromptTokens)} word pieces sent vs.{" "}
                  {formatTokens(repoMapData.wholeRepoTokens)} full dump
                </span>
              </div>
              <div className="zgp-metric-card">
                <span className="zgp-metric-label">Human Bug Catch Rate</span>
                <span className="zgp-metric-value">
                  {formatPct(repoMapData.activeBugDetection, 1)}
                </span>
                <span className="zgp-metric-note">
                  {prStrategy === "stacked"
                    ? `+${repoMapData.detectionLiftPp.toFixed(1)} pp vs. one giant review`
                    : `Splitting restores +${repoMapData.detectionLiftPp.toFixed(1)} pp`}
                </span>
              </div>
              <div className="zgp-metric-card">
                <span className="zgp-metric-label">Lines per Review</span>
                <span className="zgp-metric-value">{repoMapData.effectiveDiffLines} lines</span>
                <span className="zgp-metric-note">
                  {prStrategy === "stacked"
                    ? `${repoMapData.stackCount} small reviews <=250 lines`
                    : "1 giant review (cliff at 400)"}
                </span>
              </div>
            </div>
          </div>

          <div className="zgp-chart-box">
            <div className="zgp-chart-head">
              <h3 className="zgp-chart-title">
                Human Bug-Catching Rate vs. Review Size &amp; Code Outline Savings
              </h3>
              <div className="zgp-legend">
                <span className="zgp-legend-item">
                  <span className="zgp-swatch" style={{ background: "var(--ink, #2A211C)" }} />
                  Bug-Catching Curve &amp; Small Review
                </span>
                <span className="zgp-legend-item">
                  <span
                    className="zgp-swatch"
                    style={{ background: "var(--rust, var(--accent, #B84A27))" }}
                  />
                  Giant Review &amp; 400-Line Cliff
                </span>
              </div>
            </div>
            <div className="zgp-svg-wrap">
              <RepoMapDiffChart
                curvePoints={repoMapData.curvePoints}
                prDiffLines={prDiffLines}
                stackedDiffLines={repoMapData.stackedDiffLines}
                monolithicDetection={repoMapData.monolithicDetection}
                stackedDetection={repoMapData.stackedDetection}
                prStrategy={prStrategy}
                wholeRepoTokens={repoMapData.wholeRepoTokens}
                astMapTokens={repoMapData.astMapTokens}
                tokenReductionRatio={repoMapData.tokenReductionRatio}
              />
            </div>
            <p className="zgp-callout">
              Across a {repoFiles}-file project, sending a compact code outline uses{" "}
              {formatTokens(repoMapData.astMapTokens)} word pieces instead of{" "}
              {formatTokens(repoMapData.wholeRepoTokens)} (
              {formatPct(repoMapData.tokenReductionRatio, 1)} fewer word pieces), skipping
              unnecessary file reading. For human reviewers, splitting a {prDiffLines}-line change
              into {repoMapData.stackCount} small reviews of {repoMapData.stackedDiffLines} lines
              keeps each review under the 400-line cliff, raising bug catching from{" "}
              {formatPct(repoMapData.monolithicDetection, 1)} to{" "}
              {formatPct(repoMapData.stackedDetection, 1)}.
            </p>
          </div>
        </div>
      )}

      <footer className="zgp-footer" aria-label="ADR-238 Honesty Disclosure">
        <span>
          <strong>Simulation Note:</strong> All ten simulators run simple, repeatable math models
          right in your browser to show cause and effect—they are not live external benchmarks.
          Active limit: <code>{activeMeta.limitLabel}</code>.
        </span>
        <StatusTag kind="reading">Browser Math Model</StatusTag>
      </footer>
    </section>
  );
}

/* ---------- Responsive SVG Charts (Zero External Deps) ---------- */

function KvCacheChart({
  points,
  maxVal,
  mutatePrefix,
}: {
  points: { turn: number; uncachedCum: number; cachedCum: number }[];
  maxVal: number;
  mutatePrefix: boolean;
}) {
  const W = 540;
  const H = 240;
  const padL = 56;
  const padR = 18;
  const padT = 18;
  const padB = 34;
  const innerW = W - padL - padR;
  const innerH = H - padT - padB;
  const maxTurn = Math.max(2, points[points.length - 1]?.turn ?? 2);

  const xOf = (t: number) => padL + ((t - 1) / (maxTurn - 1)) * innerW;
  const yOf = (v: number) => padT + innerH - (v / maxVal) * innerH;

  const uncachedPath = points
    .map((p, i) => `${i === 0 ? "M" : "L"} ${xOf(p.turn).toFixed(1)} ${yOf(p.uncachedCum).toFixed(1)}`)
    .join(" ");
  const cachedPath = points
    .map((p, i) => `${i === 0 ? "M" : "L"} ${xOf(p.turn).toFixed(1)} ${yOf(p.cachedCum).toFixed(1)}`)
    .join(" ");
  const areaPath =
    points.length > 1
      ? `${uncachedPath} ${[...points]
          .reverse()
          .map((p) => `L ${xOf(p.turn).toFixed(1)} ${yOf(p.cachedCum).toFixed(1)}`)
          .join(" ")} Z`
      : "";

  const yTicks = [0, 0.25, 0.5, 0.75, 1];
  const last = points[points.length - 1];

  return (
    <svg
      className="zgp-svg"
      viewBox={`0 0 ${W} ${H}`}
      role="img"
      aria-label="Chart comparing quadratic uncached prefill tokens against linear cached prefill tokens"
    >
      {yTicks.map((ratio) => {
        const y = padT + innerH * (1 - ratio);
        return (
          <g key={ratio}>
            <line x1={padL} x2={W - padR} y1={y} y2={y} stroke="var(--line)" strokeDasharray="3 3" />
            <text
              x={padL - 8}
              y={y + 4}
              textAnchor="end"
              fontSize="10"
              fill="var(--muted)"
              fontFamily="ui-monospace, monospace"
            >
              {formatTokens(maxVal * ratio)}
            </text>
          </g>
        );
      })}
      <line x1={padL} x2={W - padR} y1={padT + innerH} y2={padT + innerH} stroke="var(--muted)" />
      <line x1={padL} x2={padL} y1={padT} y2={padT + innerH} stroke="var(--muted)" />

      {!mutatePrefix && areaPath && (
        <path d={areaPath} fill="var(--accent)" fillOpacity={0.14} />
      )}

      <path
        d={uncachedPath}
        fill="none"
        stroke="var(--accent)"
        strokeWidth={mutatePrefix ? 3.2 : 2.2}
        strokeDasharray={mutatePrefix ? undefined : "6 4"}
      />
      <path
        d={cachedPath}
        fill="none"
        stroke="var(--ink)"
        strokeWidth={mutatePrefix ? 1.8 : 3.2}
        strokeOpacity={mutatePrefix ? 0.55 : 1}
      />

      {last && (
        <>
          <circle cx={xOf(last.turn)} cy={yOf(last.uncachedCum)} r={4.5} fill="var(--accent)" />
          <circle cx={xOf(last.turn)} cy={yOf(last.cachedCum)} r={4.5} fill="var(--ink)" />
        </>
      )}

      <text
        x={padL}
        y={H - 10}
        fontSize="10"
        fill="var(--muted)"
        fontFamily="ui-monospace, monospace"
      >
        Turn 1
      </text>
      <text
        x={W - padR}
        y={H - 10}
        textAnchor="end"
        fontSize="10"
        fill="var(--muted)"
        fontFamily="ui-monospace, monospace"
      >
        Turn {maxTurn}
      </text>
    </svg>
  );
}

function PassKChart({
  points,
}: {
  points: { step: number; passAtK: number; passPowK: number }[];
}) {
  const W = 540;
  const H = 240;
  const padL = 48;
  const padR = 18;
  const padT = 18;
  const padB = 34;
  const innerW = W - padL - padR;
  const innerH = H - padT - padB;
  const maxK = Math.max(1, points[points.length - 1]?.step ?? 1);

  const xOf = (k: number) =>
    maxK === 1 ? padL + innerW / 2 : padL + ((k - 1) / (maxK - 1)) * innerW;
  const yOf = (v: number) => padT + innerH - v * innerH;

  const atPath = points
    .map((p, i) => `${i === 0 ? "M" : "L"} ${xOf(p.step).toFixed(1)} ${yOf(p.passAtK).toFixed(1)}`)
    .join(" ");
  const powPath = points
    .map((p, i) => `${i === 0 ? "M" : "L"} ${xOf(p.step).toFixed(1)} ${yOf(p.passPowK).toFixed(1)}`)
    .join(" ");
  const bandPath =
    points.length > 1
      ? `${atPath} ${[...points]
          .reverse()
          .map((p) => `L ${xOf(p.step).toFixed(1)} ${yOf(p.passPowK).toFixed(1)}`)
          .join(" ")} Z`
      : "";

  const last = points[points.length - 1];
  const yTicks = [0, 0.25, 0.5, 0.75, 1];

  return (
    <svg
      className="zgp-svg"
      viewBox={`0 0 ${W} ${H}`}
      role="img"
      aria-label="Divergence chart of Pass@k rising toward 100 percent and Pass^k decaying over horizon k"
    >
      {yTicks.map((ratio) => {
        const y = padT + innerH * (1 - ratio);
        return (
          <g key={ratio}>
            <line x1={padL} x2={W - padR} y1={y} y2={y} stroke="var(--line)" strokeDasharray="3 3" />
            <text
              x={padL - 8}
              y={y + 4}
              textAnchor="end"
              fontSize="10"
              fill="var(--muted)"
              fontFamily="ui-monospace, monospace"
            >
              {Math.round(ratio * 100)}%
            </text>
          </g>
        );
      })}
      <line x1={padL} x2={W - padR} y1={padT + innerH} y2={padT + innerH} stroke="var(--muted)" />
      <line x1={padL} x2={padL} y1={padT} y2={padT + innerH} stroke="var(--muted)" />

      {bandPath && <path d={bandPath} fill="var(--accent)" fillOpacity={0.14} />}
      {points.length > 1 && (
        <>
          <path d={atPath} fill="none" stroke="var(--ink)" strokeWidth={2.8} />
          <path d={powPath} fill="none" stroke="var(--accent)" strokeWidth={3} />
        </>
      )}

      {last && (
        <>
          <line
            x1={xOf(last.step)}
            x2={xOf(last.step)}
            y1={yOf(last.passAtK)}
            y2={yOf(last.passPowK)}
            stroke="var(--accent)"
            strokeDasharray="4 3"
          />
          <circle cx={xOf(last.step)} cy={yOf(last.passAtK)} r={4.5} fill="var(--ink)" />
          <circle cx={xOf(last.step)} cy={yOf(last.passPowK)} r={4.5} fill="var(--accent)" />
        </>
      )}

      <text
        x={padL}
        y={H - 10}
        fontSize="10"
        fill="var(--muted)"
        fontFamily="ui-monospace, monospace"
      >
        k = 1
      </text>
      <text
        x={W - padR}
        y={H - 10}
        textAnchor="end"
        fontSize="10"
        fill="var(--muted)"
        fontFamily="ui-monospace, monospace"
      >
        k = {maxK}
      </text>
    </svg>
  );
}

function BayesCeilingChart({
  points,
  ceiling,
  baseAccuracy,
}: {
  points: { n: number; effectiveAcc: number; pAcceptAny: number }[];
  ceiling: number;
  baseAccuracy: number;
}) {
  const W = 540;
  const H = 240;
  const padL = 48;
  const padR = 18;
  const padT = 18;
  const padB = 34;
  const innerW = W - padL - padR;
  const innerH = H - padT - padB;
  const maxN = Math.max(1, points[points.length - 1]?.n ?? 1);

  const xOf = (n: number) =>
    maxN === 1 ? padL + innerW / 2 : padL + ((n - 1) / (maxN - 1)) * innerW;
  const yOf = (v: number) => padT + innerH - v * innerH;

  const curvePath = points
    .map((p, i) => `${i === 0 ? "M" : "L"} ${xOf(p.n).toFixed(1)} ${yOf(p.effectiveAcc).toFixed(1)}`)
    .join(" ");
  const last = points[points.length - 1];
  const yTicks = [0, 0.25, 0.5, 0.75, 1];

  return (
    <svg
      className="zgp-svg"
      viewBox={`0 0 ${W} ${H}`}
      role="img"
      aria-label="Bayes verifier saturation curve showing effective accepted accuracy approaching the posterior precision ceiling"
    >
      {yTicks.map((ratio) => {
        const y = padT + innerH * (1 - ratio);
        return (
          <g key={ratio}>
            <line x1={padL} x2={W - padR} y1={y} y2={y} stroke="var(--line)" strokeDasharray="3 3" />
            <text
              x={padL - 8}
              y={y + 4}
              textAnchor="end"
              fontSize="10"
              fill="var(--muted)"
              fontFamily="ui-monospace, monospace"
            >
              {Math.round(ratio * 100)}%
            </text>
          </g>
        );
      })}
      <line x1={padL} x2={W - padR} y1={padT + innerH} y2={padT + innerH} stroke="var(--muted)" />
      <line x1={padL} x2={padL} y1={padT} y2={padT + innerH} stroke="var(--muted)" />

      {/* Base accuracy reference */}
      <line
        x1={padL}
        x2={W - padR}
        y1={yOf(baseAccuracy)}
        y2={yOf(baseAccuracy)}
        stroke="var(--muted)"
        strokeDasharray="2 4"
      />
      <text
        x={padL + 6}
        y={Math.min(padT + innerH - 4, yOf(baseAccuracy) - 4)}
        fontSize="10"
        fill="var(--muted)"
        fontFamily="ui-monospace, monospace"
      >
        Base {formatPct(baseAccuracy, 0)}
      </text>

      {/* Bayes ceiling horizontal line */}
      <line
        x1={padL}
        x2={W - padR}
        y1={yOf(ceiling)}
        y2={yOf(ceiling)}
        stroke="var(--accent)"
        strokeWidth={2}
        strokeDasharray="6 4"
      />
      <text
        x={W - padR - 4}
        y={Math.max(padT + 12, yOf(ceiling) - 6)}
        textAnchor="end"
        fontSize="10"
        fontWeight="700"
        fill="var(--accent)"
        fontFamily="ui-monospace, monospace"
      >
        Bayes Ceiling {formatPct(ceiling, 1)}
      </text>

      {points.length > 1 && (
        <path d={curvePath} fill="none" stroke="var(--ink)" strokeWidth={3} />
      )}
      {last && (
        <circle cx={xOf(last.n)} cy={yOf(last.effectiveAcc)} r={4.5} fill="var(--ink)" />
      )}

      <text
        x={padL}
        y={H - 10}
        fontSize="10"
        fill="var(--muted)"
        fontFamily="ui-monospace, monospace"
      >
        N = 1
      </text>
      <text
        x={W - padR}
        y={H - 10}
        textAnchor="end"
        fontSize="10"
        fill="var(--muted)"
        fontFamily="ui-monospace, monospace"
      >
        N = {maxN} samples
      </text>
    </svg>
  );
}

function AsyncRlBarChart({
  syncUtil,
  asyncUtil,
  workers,
}: {
  syncUtil: number;
  asyncUtil: number;
  workers: number;
}) {
  const W = 540;
  const H = 220;
  const padL = 160;
  const padR = 54;
  const padT = 26;
  const barH = 44;
  const innerW = W - padL - padR;

  const bars = [
    {
      label: "Wait-for-All Barrier",
      sub: `${(workers * syncUtil).toFixed(1)} / ${workers} busy`,
      value: syncUtil,
      color: "var(--accent)",
      y: padT + 12,
    },
    {
      label: "Parallel Queue",
      sub: `${(workers * asyncUtil).toFixed(1)} / ${workers} busy`,
      value: asyncUtil,
      color: "var(--ink)",
      y: padT + 92,
    },
  ];

  const ticks = [0, 0.25, 0.5, 0.75, 1];

  return (
    <svg
      className="zgp-svg"
      viewBox={`0 0 ${W} ${H}`}
      role="img"
      aria-label="Bar chart comparing synchronous barrier utilization against bounded-staleness asynchronous producer-consumer utilization"
    >
      {ticks.map((t) => {
        const x = padL + t * innerW;
        return (
          <g key={t}>
            <line
              x1={x}
              x2={x}
              y1={padT}
              y2={H - 34}
              stroke="var(--line)"
              strokeDasharray="3 3"
            />
            <text
              x={x}
              y={H - 14}
              textAnchor="middle"
              fontSize="10"
              fill="var(--muted)"
              fontFamily="ui-monospace, monospace"
            >
              {Math.round(t * 100)}%
            </text>
          </g>
        );
      })}

      {bars.map((b) => (
        <g key={b.label}>
          <text
            x={padL - 12}
            y={b.y + 18}
            textAnchor="end"
            fontSize="11.5"
            fontWeight="700"
            fill="var(--ink)"
          >
            {b.label}
          </text>
          <text
            x={padL - 12}
            y={b.y + 34}
            textAnchor="end"
            fontSize="10"
            fill="var(--muted)"
            fontFamily="ui-monospace, monospace"
          >
            {b.sub}
          </text>
          <rect
            x={padL}
            y={b.y}
            width={innerW}
            height={barH}
            rx={6}
            fill="var(--line)"
            fillOpacity={0.3}
          />
          <rect
            x={padL}
            y={b.y}
            width={Math.max(4, b.value * innerW)}
            height={barH}
            rx={6}
            fill={b.color}
          />
          <text
            x={padL + b.value * innerW + 8}
            y={b.y + 27}
            fontSize="12"
            fontWeight="700"
            fill="var(--ink)"
            fontFamily="ui-monospace, monospace"
          >
            {formatPct(b.value, 1)}
          </text>
        </g>
      ))}
    </svg>
  );
}

function MflPivotTrapChart({
  points,
  rerunPivotRatio,
  patienceCap,
}: {
  points: { run: number; unchecked: number; governed: number; forcedPivot: boolean }[];
  rerunPivotRatio: number;
  patienceCap: number;
}) {
  const W = 540;
  const H = 240;
  const padL = 48;
  const padR = 18;
  const padT = 22;
  const padB = 34;
  const innerW = W - padL - padR;
  const innerH = H - padT - padB;
  const maxRun = Math.max(2, points[points.length - 1]?.run ?? 2);

  const xOf = (r: number) => padL + ((r - 1) / (maxRun - 1)) * innerW;
  const yOf = (v: number) => padT + innerH - Math.min(1, Math.max(0, v)) * innerH;

  const governedPath = points
    .map((p, i) => `${i === 0 ? "M" : "L"} ${xOf(p.run).toFixed(1)} ${yOf(p.governed).toFixed(1)}`)
    .join(" ");
  const uncheckedPath = points
    .map((p, i) => `${i === 0 ? "M" : "L"} ${xOf(p.run).toFixed(1)} ${yOf(p.unchecked).toFixed(1)}`)
    .join(" ");
  const gainBandPath =
    points.length > 1
      ? `${governedPath} ${[...points]
          .reverse()
          .map((p) => `L ${xOf(p.run).toFixed(1)} ${yOf(p.unchecked).toFixed(1)}`)
          .join(" ")} Z`
      : "";

  const last = points[points.length - 1];
  const yTicks = [0, 0.25, 0.5, 0.75, 1];

  return (
    <svg
      className="zgp-svg"
      viewBox={`0 0 ${W} ${H}`}
      role="img"
      aria-label="5x Rerun Trap vs Forced-Pivot Trajectory Chart"
    >
      <title>
        5x Rerun Trap ({rerunPivotRatio}:1) vs ADR-265 Forced-Pivot ({patienceCap}-tweak cap) over{" "}
        {maxRun} runs
      </title>

      {yTicks.map((ratio) => {
        const y = padT + innerH * (1 - ratio);
        return (
          <g key={ratio}>
            <line x1={padL} x2={W - padR} y1={y} y2={y} stroke="var(--line)" strokeDasharray="3 3" />
            <text
              x={padL - 8}
              y={y + 4}
              textAnchor="end"
              fontSize="10"
              fill="var(--muted)"
              fontFamily="ui-monospace, monospace"
            >
              {Math.round(ratio * 100)}%
            </text>
          </g>
        );
      })}
      <line x1={padL} x2={W - padR} y1={padT + innerH} y2={padT + innerH} stroke="var(--muted)" />
      <line x1={padL} x2={padL} y1={padT} y2={padT + innerH} stroke="var(--muted)" />

      {/* Dashed Frontier Bar (100%) */}
      <line
        x1={padL}
        x2={W - padR}
        y1={yOf(1)}
        y2={yOf(1)}
        stroke="var(--ink)"
        strokeWidth={1.6}
        strokeDasharray="6 4"
        strokeOpacity={0.7}
      />
      <text
        x={W - padR - 4}
        y={padT - 6}
        textAnchor="end"
        fontSize="10"
        fontWeight="700"
        fill="var(--ink)"
        fontFamily="ui-monospace, monospace"
      >
        Frontier Bar (100%)
      </text>

      {/* Shaded net pivot gain band */}
      {gainBandPath && <path d={gainBandPath} fill="var(--accent)" fillOpacity={0.12} />}

      {/* Trajectory curves */}
      {points.length > 1 && (
        <>
          <path d={uncheckedPath} fill="none" stroke="var(--accent)" strokeWidth={2.8} />
          <path d={governedPath} fill="none" stroke="var(--ink)" strokeWidth={3} />
        </>
      )}

      {/* Forced-pivot markers on governed curve */}
      {points
        .filter((p) => p.forcedPivot)
        .map((p) => (
          <circle
            key={p.run}
            cx={xOf(p.run)}
            cy={yOf(p.governed)}
            r={3.2}
            fill="var(--bg)"
            stroke="var(--ink)"
            strokeWidth={1.8}
          />
        ))}

      {/* Endpoint markers & vertical gap indicator */}
      {last && (
        <>
          <line
            x1={xOf(last.run)}
            x2={xOf(last.run)}
            y1={yOf(last.governed)}
            y2={yOf(last.unchecked)}
            stroke="var(--accent)"
            strokeDasharray="4 3"
          />
          <circle cx={xOf(last.run)} cy={yOf(last.governed)} r={4.5} fill="var(--ink)" />
          <circle cx={xOf(last.run)} cy={yOf(last.unchecked)} r={4.5} fill="var(--accent)" />
        </>
      )}

      <text
        x={padL}
        y={H - 10}
        fontSize="10"
        fill="var(--muted)"
        fontFamily="ui-monospace, monospace"
      >
        Run 1
      </text>
      <text
        x={W - padR}
        y={H - 10}
        textAnchor="end"
        fontSize="10"
        fill="var(--muted)"
        fontFamily="ui-monospace, monospace"
      >
        Run {maxRun}
      </text>
    </svg>
  );
}

function SwarmTopologyChart({
  points,
  sharedCoupling,
  fanOutBonus,
}: {
  points: { agents: number; parallelWriterPct: number; singleWriterPct: number }[];
  sharedCoupling: number;
  fanOutBonus: number;
}) {
  const W = 540;
  const H = 240;
  const padL = 48;
  const padR = 18;
  const padT = 22;
  const padB = 34;
  const innerW = W - padL - padR;
  const innerH = H - padT - padB;
  const maxN = Math.max(2, points[points.length - 1]?.agents ?? 2);

  const xOf = (n: number) => padL + ((n - 1) / (maxN - 1)) * innerW;
  const yOf = (pct: number) => padT + innerH - (Math.min(100, Math.max(0, pct)) / 100) * innerH;

  const singlePath = points
    .map(
      (p, i) =>
        `${i === 0 ? "M" : "L"} ${xOf(p.agents).toFixed(1)} ${yOf(p.singleWriterPct).toFixed(1)}`,
    )
    .join(" ");
  const parallelPath = points
    .map(
      (p, i) =>
        `${i === 0 ? "M" : "L"} ${xOf(p.agents).toFixed(1)} ${yOf(p.parallelWriterPct).toFixed(1)}`,
    )
    .join(" ");
  const bandPath =
    points.length > 1
      ? `${singlePath} ${[...points]
          .reverse()
          .map((p) => `L ${xOf(p.agents).toFixed(1)} ${yOf(p.parallelWriterPct).toFixed(1)}`)
          .join(" ")} Z`
      : "";

  const last = points[points.length - 1];
  const yTicks = [0, 25, 50, 75, 100];

  return (
    <svg
      className="zgp-svg"
      viewBox={`0 0 ${W} ${H}`}
      role="img"
      aria-label="Single-Writer vs Parallel-Writer Swarm Reliability Chart"
    >
      <title>
        Single-Writer + Read-Only Scouts (bonus {fanOutBonus.toFixed(2)}) vs Parallel-Writer Swarm
        (coupling {sharedCoupling.toFixed(2)}) across N = 1..{maxN} agents
      </title>

      {yTicks.map((pct) => {
        const y = yOf(pct);
        return (
          <g key={pct}>
            <line
              x1={padL}
              x2={W - padR}
              y1={y}
              y2={y}
              stroke="var(--line)"
              strokeDasharray="3 3"
            />
            <text
              x={padL - 8}
              y={y + 4}
              textAnchor="end"
              fontSize="10"
              fill="var(--muted)"
              fontFamily="ui-monospace, monospace"
            >
              {pct}%
            </text>
          </g>
        );
      })}
      <line x1={padL} x2={W - padR} y1={padT + innerH} y2={padT + innerH} stroke="var(--muted)" />
      <line x1={padL} x2={padL} y1={padT} y2={padT + innerH} stroke="var(--muted)" />

      {/* 96% read-only saturation cap reference */}
      <line
        x1={padL}
        x2={W - padR}
        y1={yOf(96)}
        y2={yOf(96)}
        stroke="var(--ink)"
        strokeWidth={1.2}
        strokeDasharray="5 4"
        strokeOpacity={0.55}
      />
      <text
        x={W - padR - 4}
        y={padT - 6}
        textAnchor="end"
        fontSize="10"
        fontWeight="700"
        fill="var(--ink)"
        fontFamily="ui-monospace, monospace"
      >
        Read-Only Ceiling (96%)
      </text>

      {/* Shaded topology divergence band */}
      {bandPath && <path d={bandPath} fill="var(--accent)" fillOpacity={0.12} />}

      {/* Trajectory curves */}
      {points.length > 1 && (
        <>
          <path d={parallelPath} fill="none" stroke="var(--accent)" strokeWidth={2.8} />
          <path d={singlePath} fill="none" stroke="var(--ink)" strokeWidth={3} />
        </>
      )}

      {/* Data nodes & endpoint gap indicator */}
      {points.map((p) => (
        <g key={p.agents}>
          <circle cx={xOf(p.agents)} cy={yOf(p.singleWriterPct)} r={2.6} fill="var(--ink)" />
          <circle cx={xOf(p.agents)} cy={yOf(p.parallelWriterPct)} r={2.6} fill="var(--accent)" />
        </g>
      ))}

      {last && (
        <>
          <line
            x1={xOf(last.agents)}
            x2={xOf(last.agents)}
            y1={yOf(last.singleWriterPct)}
            y2={yOf(last.parallelWriterPct)}
            stroke="var(--accent)"
            strokeDasharray="4 3"
          />
          <circle cx={xOf(last.agents)} cy={yOf(last.singleWriterPct)} r={4.5} fill="var(--ink)" />
          <circle
            cx={xOf(last.agents)}
            cy={yOf(last.parallelWriterPct)}
            r={4.5}
            fill="var(--accent)"
          />
        </>
      )}

      <text
        x={padL}
        y={H - 10}
        fontSize="10"
        fill="var(--muted)"
        fontFamily="ui-monospace, monospace"
      >
        N = 1
      </text>
      <text
        x={W - padR}
        y={H - 10}
        textAnchor="end"
        fontSize="10"
        fill="var(--muted)"
        fontFamily="ui-monospace, monospace"
      >
        N = {maxN} agents
      </text>
    </svg>
  );
}

function HarborMutantsChart({
  familyScores,
  macroMcc,
  harborOnlyMacroMcc,
  killRate,
  illegibleBlindspot,
}: {
  familyScores: { id: string; label: string; mcc: number; harborOnlyMcc: number }[];
  macroMcc: number;
  harborOnlyMacroMcc: number;
  killRate: number;
  illegibleBlindspot: boolean;
}) {
  const W = 540;
  const H = 250;
  const padL = 132;
  const padR = 52;
  const padT = 18;
  const padB = 34;
  const innerW = W - padL - padR;

  const rows = [
    ...familyScores.map((f) => ({
      label: f.label,
      combined: Math.max(0, Math.min(1, f.mcc)),
      harborOnly: Math.max(0, Math.min(1, f.harborOnlyMcc)),
      isSummary: false,
    })),
    {
      label: "4-Category Score",
      combined: Math.max(0, Math.min(1, macroMcc)),
      harborOnly: Math.max(0, Math.min(1, harborOnlyMacroMcc)),
      isSummary: true,
    },
  ];

  const rowGap = 39;
  const ticks = [0, 0.25, 0.5, 0.75, 1];

  return (
    <svg
      className="zgp-svg"
      viewBox={`0 0 ${W} ${H}`}
      role="img"
      aria-label="Bar and gauge chart comparing per-family MCC and Macro-MCC between Harbor deterministic checks and Harbor plus VLM judge"
    >
      <title>
        Harbor Mutation &amp; Macro-MCC Verifier Chart (Macro-MCC {macroMcc.toFixed(2)}, Harbor kill
        rate {formatPct(killRate, 1)})
      </title>

      {ticks.map((t) => {
        const x = padL + t * innerW;
        return (
          <g key={t}>
            <line
              x1={x}
              x2={x}
              y1={padT}
              y2={H - padB}
              stroke="var(--line)"
              strokeDasharray="3 3"
            />
            <text
              x={x}
              y={H - 12}
              textAnchor="middle"
              fontSize="10"
              fill="var(--muted)"
              fontFamily="ui-monospace, monospace"
            >
              {t.toFixed(2)}
            </text>
          </g>
        );
      })}

      {rows.map((row, idx) => {
        const y = padT + idx * rowGap;
        const barH = row.isSummary ? 14 : 11;
        return (
          <g key={row.label}>
            {row.isSummary && (
              <line
                x1={padL - 120}
                x2={W - padR + 40}
                y1={y - 6}
                y2={y - 6}
                stroke="var(--line)"
                strokeDasharray="4 3"
              />
            )}
            <text
              x={padL - 10}
              y={y + 13}
              textAnchor="end"
              fontSize={row.isSummary ? "11" : "10.5"}
              fontWeight={row.isSummary ? "700" : "600"}
              fill="var(--ink, #2A211C)"
              fontFamily="ui-monospace, monospace"
            >
              {row.label}
            </text>

            {/* Track */}
            <rect
              x={padL}
              y={y + 1}
              width={innerW}
              height={barH}
              rx={4}
              fill="var(--sand, #EFE6D8)"
            />
            {/* Combined Harbor + VLM MCC bar */}
            <rect
              x={padL}
              y={y + 1}
              width={Math.max(3, row.combined * innerW)}
              height={barH}
              rx={4}
              fill="var(--ink, #2A211C)"
            />
            <text
              x={padL + row.combined * innerW + 6}
              y={y + (row.isSummary ? 12 : 10)}
              fontSize="10"
              fontWeight="700"
              fill="var(--ink, #2A211C)"
              fontFamily="ui-monospace, monospace"
            >
              {row.combined.toFixed(2)}
            </text>

            {/* Harbor-only comparison bar */}
            <rect
              x={padL}
              y={y + barH + 4}
              width={innerW}
              height={7}
              rx={3}
              fill="var(--line)"
              fillOpacity={0.28}
            />
            <rect
              x={padL}
              y={y + barH + 4}
              width={Math.max(row.harborOnly > 0 ? 3 : 0, row.harborOnly * innerW)}
              height={7}
              rx={3}
              fill="var(--rust, var(--accent, #B84A27))"
            />
            {row.label === "hard_to_read" && illegibleBlindspot && (
              <text
                x={padL + 6}
                y={y + barH + 10.5}
                fontSize="8.5"
                fontWeight="700"
                fill="var(--rust, var(--accent, #B84A27))"
                fontFamily="ui-monospace, monospace"
              >
                0.00 blindspot (illegible scores 1.0)
              </text>
            )}
          </g>
        );
      })}
    </svg>
  );
}

function ChessObservationChart({
  points,
  maxCum,
  boardOnlyIllegalRate,
  boardPlusLegalIllegalRate,
  compactThreshold,
  modelLabel,
}: {
  points: {
    turn: number;
    uncompactedCum: number;
    compactedCum: number;
    compactedActive: number;
    compactedEvent: boolean;
  }[];
  maxCum: number;
  boardOnlyIllegalRate: number;
  boardPlusLegalIllegalRate: number;
  compactThreshold: number;
  modelLabel: string;
}) {
  const W = 540;
  const H = 240;
  const padL = 56;
  const padR = 18;
  const padT = 26;
  const padB = 34;
  const innerW = W - padL - padR;
  const innerH = H - padT - padB;
  const maxTurn = Math.max(2, points[points.length - 1]?.turn ?? 24);

  const xOf = (t: number) => padL + ((t - 1) / (maxTurn - 1)) * innerW;
  const yOf = (v: number) => padT + innerH - (v / maxCum) * innerH;

  const uncompactedPath = points
    .map(
      (p, i) =>
        `${i === 0 ? "M" : "L"} ${xOf(p.turn).toFixed(1)} ${yOf(p.uncompactedCum).toFixed(1)}`,
    )
    .join(" ");
  const compactedPath = points
    .map(
      (p, i) => `${i === 0 ? "M" : "L"} ${xOf(p.turn).toFixed(1)} ${yOf(p.compactedCum).toFixed(1)}`,
    )
    .join(" ");
  const savingsBandPath =
    points.length > 1
      ? `${uncompactedPath} ${[...points]
          .reverse()
          .map((p) => `L ${xOf(p.turn).toFixed(1)} ${yOf(p.compactedCum).toFixed(1)}`)
          .join(" ")} Z`
      : "";

  const yTicks = [0, 0.25, 0.5, 0.75, 1];
  const last = points[points.length - 1];

  return (
    <svg
      className="zgp-svg"
      viewBox={`0 0 ${W} ${H}`}
      role="img"
      aria-label="Comparison chart of uncompacted versus prefix-compacted cumulative prompt tokens across 24 Chess agent turns"
    >
      <title>
        {modelLabel} Chess Observation A/B ({formatPct(boardOnlyIllegalRate, 1)} vs{" "}
        {formatPct(boardPlusLegalIllegalRate, 1)} illegal moves) and compaction at{" "}
        {compactThreshold} tokens
      </title>

      {yTicks.map((ratio) => {
        const y = padT + innerH * (1 - ratio);
        return (
          <g key={ratio}>
            <line
              x1={padL}
              x2={W - padR}
              y1={y}
              y2={y}
              stroke="var(--line)"
              strokeDasharray="3 3"
            />
            <text
              x={padL - 8}
              y={y + 4}
              textAnchor="end"
              fontSize="10"
              fill="var(--muted)"
              fontFamily="ui-monospace, monospace"
            >
              {formatTokens(maxCum * ratio)}
            </text>
          </g>
        );
      })}
      <line x1={padL} x2={W - padR} y1={padT + innerH} y2={padT + innerH} stroke="var(--muted)" />
      <line x1={padL} x2={padL} y1={padT} y2={padT + innerH} stroke="var(--muted)" />

      {/* Top inline A/B summary callout */}
      <text
        x={padL + 6}
        y={padT - 8}
        fontSize="9.8"
        fontWeight="700"
        fill="var(--ink, #2A211C)"
        fontFamily="ui-monospace, monospace"
      >
        {modelLabel}: Board-Only {formatPct(boardOnlyIllegalRate, 1)} illegal → +Legal Moves{" "}
        {formatPct(boardPlusLegalIllegalRate, 1)} illegal
      </text>

      {savingsBandPath && (
        <path d={savingsBandPath} fill="var(--rust, var(--accent, #B84A27))" fillOpacity={0.13} />
      )}

      <path
        d={uncompactedPath}
        fill="none"
        stroke="var(--rust, var(--accent, #B84A27))"
        strokeWidth={2.6}
        strokeDasharray="6 4"
      />
      <path d={compactedPath} fill="none" stroke="var(--ink, #2A211C)" strokeWidth={3} />

      {/* Compaction fold event markers */}
      {points
        .filter((p) => p.compactedEvent)
        .map((p) => (
          <g key={p.turn}>
            <line
              x1={xOf(p.turn)}
              x2={xOf(p.turn)}
              y1={yOf(p.compactedCum)}
              y2={padT + innerH}
              stroke="var(--muted)"
              strokeDasharray="2 3"
              strokeOpacity={0.55}
            />
            <circle
              cx={xOf(p.turn)}
              cy={yOf(p.compactedCum)}
              r={3.4}
              fill="var(--paper, #FAF6F0)"
              stroke="var(--ink, #2A211C)"
              strokeWidth={1.8}
            />
          </g>
        ))}

      {last && (
        <>
          <circle
            cx={xOf(last.turn)}
            cy={yOf(last.uncompactedCum)}
            r={4.5}
            fill="var(--rust, var(--accent, #B84A27))"
          />
          <circle
            cx={xOf(last.turn)}
            cy={yOf(last.compactedCum)}
            r={4.5}
            fill="var(--ink, #2A211C)"
          />
        </>
      )}

      <text
        x={padL}
        y={H - 10}
        fontSize="10"
        fill="var(--muted)"
        fontFamily="ui-monospace, monospace"
      >
        Turn 1
      </text>
      <text
        x={W - padR}
        y={H - 10}
        textAnchor="end"
        fontSize="10"
        fill="var(--muted)"
        fontFamily="ui-monospace, monospace"
      >
        Turn {maxTurn} (threshold {formatTokens(compactThreshold)})
      </text>
    </svg>
  );
}

function PrmVsOrmChart({
  points,
  computeSavedRatio,
  prmEarlyCatchRate,
}: {
  points: {
    step: number;
    ormActive: number;
    prmActive: number;
    cleanSurvival: number;
  }[];
  computeSavedRatio: number;
  prmEarlyCatchRate: number;
}) {
  const W = 540;
  const H = 240;
  const padL = 48;
  const padR = 18;
  const padT = 26;
  const padB = 34;
  const innerW = W - padL - padR;
  const innerH = H - padT - padB;
  const maxStep = Math.max(2, points[points.length - 1]?.step ?? 8);

  const xOf = (s: number) => padL + ((s - 1) / (maxStep - 1)) * innerW;
  const yOf = (v: number) => padT + innerH - Math.min(1, Math.max(0, v)) * innerH;

  const ormPath = points
    .map((p, i) => `${i === 0 ? "M" : "L"} ${xOf(p.step).toFixed(1)} ${yOf(p.ormActive).toFixed(1)}`)
    .join(" ");
  const prmPath = points
    .map((p, i) => `${i === 0 ? "M" : "L"} ${xOf(p.step).toFixed(1)} ${yOf(p.prmActive).toFixed(1)}`)
    .join(" ");
  const cleanPath = points
    .map(
      (p, i) =>
        `${i === 0 ? "M" : "L"} ${xOf(p.step).toFixed(1)} ${yOf(p.cleanSurvival).toFixed(1)}`,
    )
    .join(" ");

  const prunedBandPath =
    points.length > 1
      ? `${ormPath} ${[...points]
          .reverse()
          .map((p) => `L ${xOf(p.step).toFixed(1)} ${yOf(p.prmActive).toFixed(1)}`)
          .join(" ")} Z`
      : "";

  const cleanFillPath =
    points.length > 1
      ? `${cleanPath} L ${xOf(maxStep).toFixed(1)} ${(padT + innerH).toFixed(1)} L ${padL.toFixed(1)} ${(padT + innerH).toFixed(1)} Z`
      : "";

  const yTicks = [0, 0.25, 0.5, 0.75, 1];
  const last = points[points.length - 1];

  return (
    <svg
      className="zgp-svg"
      viewBox={`0 0 ${W} ${H}`}
      role="img"
      aria-label="Step-survival chart comparing ORM full-chain execution against PRM early-step pruning"
    >
      <title>
        PRM Step-Survival Chart ({formatPct(prmEarlyCatchRate, 1)} early catch rate,{" "}
        {formatPct(computeSavedRatio, 1)} compute saved)
      </title>

      {yTicks.map((ratio) => {
        const y = yOf(ratio);
        return (
          <g key={ratio}>
            <line
              x1={padL}
              x2={W - padR}
              y1={y}
              y2={y}
              stroke="var(--line)"
              strokeDasharray="3 3"
            />
            <text
              x={padL - 8}
              y={y + 4}
              textAnchor="end"
              fontSize="10"
              fill="var(--muted)"
              fontFamily="ui-monospace, monospace"
            >
              {Math.round(ratio * 100)}%
            </text>
          </g>
        );
      })}
      <line x1={padL} x2={W - padR} y1={padT + innerH} y2={padT + innerH} stroke="var(--muted)" />
      <line x1={padL} x2={padL} y1={padT} y2={padT + innerH} stroke="var(--muted)" />

      {/* Top inline callout */}
      <text
        x={padL + 6}
        y={padT - 8}
        fontSize="9.8"
        fontWeight="700"
        fill="var(--ink, #2A211C)"
        fontFamily="ui-monospace, monospace"
      >
        Step Checker Early Catch: {formatPct(prmEarlyCatchRate, 1)} · Work Saved:{" "}
        {formatPct(computeSavedRatio, 1)}
      </text>

      {/* Clean survival sand fill */}
      {cleanFillPath && (
        <path d={cleanFillPath} fill="var(--sand, #EFE6D8)" fillOpacity={0.65} />
      )}

      {/* Shaded early-pruning savings band */}
      {prunedBandPath && (
        <path
          d={prunedBandPath}
          fill="var(--rust, var(--accent, #B84A27))"
          fillOpacity={0.14}
        />
      )}

      {/* ORM active line (100% until end) */}
      <path
        d={ormPath}
        fill="none"
        stroke="var(--rust, var(--accent, #B84A27))"
        strokeWidth={2.5}
        strokeDasharray="6 4"
      />

      {/* Clean survival curve */}
      <path
        d={cleanPath}
        fill="none"
        stroke="var(--muted)"
        strokeWidth={1.8}
        strokeDasharray="3 3"
      />

      {/* PRM active survival curve */}
      <path d={prmPath} fill="none" stroke="var(--ink, #2A211C)" strokeWidth={3} />

      {/* Step nodes */}
      {points.map((p) => (
        <circle
          key={p.step}
          cx={xOf(p.step)}
          cy={yOf(p.prmActive)}
          r={2.8}
          fill="var(--paper, #FAF6F0)"
          stroke="var(--ink, #2A211C)"
          strokeWidth={1.6}
        />
      ))}

      {last && (
        <>
          <circle
            cx={xOf(last.step)}
            cy={yOf(last.ormActive)}
            r={4.2}
            fill="var(--rust, var(--accent, #B84A27))"
          />
          <circle
            cx={xOf(last.step)}
            cy={yOf(last.prmActive)}
            r={4.5}
            fill="var(--ink, #2A211C)"
          />
        </>
      )}

      <text
        x={padL}
        y={H - 10}
        fontSize="10"
        fill="var(--muted)"
        fontFamily="ui-monospace, monospace"
      >
        Step 1
      </text>
      <text
        x={W - padR}
        y={H - 10}
        textAnchor="end"
        fontSize="10"
        fill="var(--muted)"
        fontFamily="ui-monospace, monospace"
      >
        Step {maxStep} (Final Answer)
      </text>
    </svg>
  );
}

function RepoMapDiffChart({
  curvePoints,
  prDiffLines,
  stackedDiffLines,
  monolithicDetection,
  stackedDetection,
  prStrategy,
  wholeRepoTokens,
  astMapTokens,
  tokenReductionRatio,
}: {
  curvePoints: { lines: number; detectionRate: number }[];
  prDiffLines: number;
  stackedDiffLines: number;
  monolithicDetection: number;
  stackedDetection: number;
  prStrategy: "monolithic" | "stacked";
  wholeRepoTokens: number;
  astMapTokens: number;
  tokenReductionRatio: number;
}) {
  const W = 540;
  const H = 240;
  const padL = 48;
  const padR = 18;
  const padT = 26;
  const padB = 34;
  const innerW = W - padL - padR;
  const innerH = H - padT - padB;
  const minLines = 80;
  const maxLines = 1600;

  const xOf = (lines: number) =>
    padL + ((Math.min(maxLines, Math.max(minLines, lines)) - minLines) / (maxLines - minLines)) * innerW;
  const yOf = (rate: number) => padT + innerH - Math.min(1, Math.max(0, rate)) * innerH;

  const curvePath = curvePoints
    .map(
      (p, i) =>
        `${i === 0 ? "M" : "L"} ${xOf(p.lines).toFixed(1)} ${yOf(p.detectionRate).toFixed(1)}`,
    )
    .join(" ");

  const cliffX = xOf(400);
  const monoX = xOf(prDiffLines);
  const monoY = yOf(monolithicDetection);
  const stackX = xOf(stackedDiffLines);
  const stackY = yOf(stackedDetection);

  const yTicks = [0, 0.25, 0.5, 0.75, 1];

  return (
    <svg
      className="zgp-svg"
      viewBox={`0 0 ${W} ${H}`}
      role="img"
      aria-label="Reviewer bug-detection curve across PR diff size with 400-line comprehension cliff and stacked PR lift"
    >
      <title>
        Repo-Map ({formatPct(tokenReductionRatio, 1)} token drop) and Diff Comprehension Curve (
        {formatPct(monolithicDetection, 1)} monolithic vs {formatPct(stackedDetection, 1)} stacked)
      </title>

      {/* Comprehension-debt zone shading (>400 lines) */}
      <rect
        x={cliffX}
        y={padT}
        width={W - padR - cliffX}
        height={innerH}
        fill="var(--rust, var(--accent, #B84A27))"
        fillOpacity={0.08}
      />

      {/* Safe budget zone shading (<=400 lines) */}
      <rect
        x={padL}
        y={padT}
        width={cliffX - padL}
        height={innerH}
        fill="var(--sand, #EFE6D8)"
        fillOpacity={0.45}
      />

      {yTicks.map((ratio) => {
        const y = yOf(ratio);
        return (
          <g key={ratio}>
            <line
              x1={padL}
              x2={W - padR}
              y1={y}
              y2={y}
              stroke="var(--line)"
              strokeDasharray="3 3"
            />
            <text
              x={padL - 8}
              y={y + 4}
              textAnchor="end"
              fontSize="10"
              fill="var(--muted)"
              fontFamily="ui-monospace, monospace"
            >
              {Math.round(ratio * 100)}%
            </text>
          </g>
        );
      })}
      <line x1={padL} x2={W - padR} y1={padT + innerH} y2={padT + innerH} stroke="var(--muted)" />
      <line x1={padL} x2={padL} y1={padT} y2={padT + innerH} stroke="var(--muted)" />

      {/* Top inline Repo-Map token callout */}
      <text
        x={padL + 6}
        y={padT - 8}
        fontSize="9.8"
        fontWeight="700"
        fill="var(--ink, #2A211C)"
        fontFamily="ui-monospace, monospace"
      >
        Code Outline: {formatTokens(astMapTokens)} vs. {formatTokens(wholeRepoTokens)} (
        {formatPct(tokenReductionRatio, 1)} fewer word pieces)
      </text>

      {/* 400-line comprehension cliff marker */}
      <line
        x1={cliffX}
        x2={cliffX}
        y1={padT}
        y2={padT + innerH}
        stroke="var(--rust, var(--accent, #B84A27))"
        strokeWidth={1.6}
        strokeDasharray="5 4"
      />
      <text
        x={cliffX + 6}
        y={padT + 14}
        fontSize="9.5"
        fontWeight="700"
        fill="var(--rust, var(--accent, #B84A27))"
        fontFamily="ui-monospace, monospace"
      >
        400-Line Cliff
      </text>

      {/* Bug-detection decay curve */}
      <path d={curvePath} fill="none" stroke="var(--ink, #2A211C)" strokeWidth={2.8} />

      {/* Connector between stacked and monolithic operating points */}
      {prDiffLines > 250 && (
        <line
          x1={stackX}
          y1={stackY}
          x2={monoX}
          y2={monoY}
          stroke="var(--rust, var(--accent, #B84A27))"
          strokeWidth={1.6}
          strokeDasharray="4 3"
        />
      )}

      {/* Monolithic PR operating point */}
      <circle
        cx={monoX}
        cy={monoY}
        r={prStrategy === "monolithic" ? 6 : 4.2}
        fill="var(--rust, var(--accent, #B84A27))"
        stroke="var(--paper, #FAF6F0)"
        strokeWidth={1.8}
      />

      {/* Stacked PR operating point */}
      <circle
        cx={stackX}
        cy={stackY}
        r={prStrategy === "stacked" ? 6 : 4.2}
        fill="var(--ink, #2A211C)"
        stroke="var(--paper, #FAF6F0)"
        strokeWidth={1.8}
      />

      <text
        x={padL}
        y={H - 10}
        fontSize="10"
        fill="var(--muted)"
        fontFamily="ui-monospace, monospace"
      >
        80 lines
      </text>
      <text
        x={cliffX}
        y={H - 10}
        textAnchor="middle"
        fontSize="10"
        fill="var(--rust, var(--accent, #B84A27))"
        fontFamily="ui-monospace, monospace"
      >
        400
      </text>
      <text
        x={W - padR}
        y={H - 10}
        textAnchor="end"
        fontSize="10"
        fill="var(--muted)"
        fontFamily="ui-monospace, monospace"
      >
        1,600 lines
      </text>
    </svg>
  );
}
