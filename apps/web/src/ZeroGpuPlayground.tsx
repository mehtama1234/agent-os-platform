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
  | "sim-chess-observation-ab";

interface SimulatorTabDef {
  id: SimulatorTabId;
  label: string;
  shortLabel: string;
  limit: string;
  summary: string;
}

const SIMULATOR_TABS: readonly SimulatorTabDef[] = [
  {
    id: "sim-kv-cache",
    label: "Quadratic Prefill & KV-Cache",
    shortLabel: "KV-Cache Prefill",
    limit: "waiting_or_movement",
    summary:
      "Compare quadratic re-prefill when line 1 mutates against linear append-only KV-cache reuse across multi-turn agent loops.",
  },
  {
    id: "sim-pass-k",
    label: "Pass@k vs. Pass^k Reliability",
    shortLabel: "Pass@k vs Pass^k",
    limit: "sample_support",
    summary:
      "Contrast optimistic best-of-k capability (Pass@k) against compounding multi-step reliability (Pass^k) over horizon k.",
  },
  {
    id: "sim-bayes-verifier",
    label: "Bayes Verifier Ceiling",
    shortLabel: "Bayes Verifier",
    limit: "information",
    summary:
      "Visualize how a non-zero judge false-positive rate creates a hard Bayes posterior precision ceiling regardless of sample budget N.",
  },
  {
    id: "sim-async-rl",
    label: "Async Bounded-Staleness RL",
    shortLabel: "Async RL",
    limit: "feedback_or_delay",
    summary:
      "Compare synchronous barrier GPU utilization under straggler skew against buffered bounded-staleness producer-consumer RL.",
  },
  {
    id: "sim-mfl-pivot-trap",
    label: "5× Rerun Trap vs. Forced-Pivot (MFL)",
    shortLabel: "5× Rerun Trap",
    limit: "sample_support",
    summary:
      "Grounded in Mini-Frontier-Lab (arXiv:2612.17333v1): compare unchecked 5:1 local-tweak hill-climbing (<50% Frontier gap closed) against ADR-265 fresh-context forced-pivot governing.",
  },
  {
    id: "sim-swarm-topology",
    label: "Single-Writer vs. Parallel Swarm (ADR-266)",
    shortLabel: "Swarm Topology",
    limit: "information",
    summary:
      "Grounded in Cognition (Don't Build Multi-Agents / What's Actually Working), Anthropic (Multi-Agent Research System), and ADR-266 SingleWriterTopologyGuard: contrast parallel-writer assumption collisions against serialized single-writer execution with parallel read-only scouts.",
  },
  {
    id: "sim-harbor-mutants",
    label: "Harbor Mutation & Macro-MCC Verifier Lab (CMU A2)",
    shortLabel: "Harbor Mutants",
    limit: "incentive_or_proxy_gap",
    summary:
      "Grounded in CMU 11-768 Assignment 2: test deterministic Harbor verifiers against forgery, hardcoded, sum_crates, and illegible mutants alongside a calibrated VLM Macro-MCC judge.",
  },
  {
    id: "sim-chess-observation-ab",
    label: "Chess Observation A/B & Context Compaction Lab (CMU A1)",
    shortLabel: "Chess A/B & Compact",
    limit: "waiting_or_movement",
    summary:
      "Grounded in CMU 11-768 Assignment 1: compare Board-Only against Board + Legal Moves observations across DeepSeek-V4-Flash and GPT-OSS under threshold-triggered prefix compaction.",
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
`;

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

  return (
    <section className="zgp-root" aria-label="Interactive Zero-GPU Lab Playground">
      <style>{PLAYGROUND_STYLES}</style>

      <header className="zgp-header">
        <div className="zgp-title-group">
          <h2 className="zgp-title">Zero-GPU Interactive Systems Playground</h2>
          <p className="zgp-subtitle">
            Deterministic browser-native simulators mirroring the repository&apos;s Python Zero-GPU
            verification labs. Adjust parameters to inspect causal mechanisms directly.
          </p>
        </div>
        <StatusTag kind="illustrative">Deterministic Client Model</StatusTag>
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
              aria-selected={selected}
              aria-controls={tab.id}
              className="zgp-tab"
              onClick={() => setActiveTab(tab.id)}
            >
              <span>{tab.label}</span>
              <span className="zgp-tab-limit">{tab.limit}</span>
            </button>
          );
        })}
      </div>

      {/* TAB 1: Quadratic Prefill & KV-Cache */}
      {activeTab === "sim-kv-cache" && (
        <div
          id="sim-kv-cache"
          role="tabpanel"
          aria-labelledby="tab-sim-kv-cache"
          className="zgp-panel"
        >
          <div className="zgp-controls">
            <div className="zgp-control">
              <div className="zgp-control-head">
                <label htmlFor="kv-turns-slider">Turns (T)</label>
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
                <span>+{TURN_DELTA_TOKENS} tok/turn</span>
                <span>30</span>
              </div>
            </div>

            <div className="zgp-control">
              <div className="zgp-control-head">
                <label htmlFor="kv-prefix-slider">Prefix Tokens (P)</label>
                <span className="zgp-value">{prefixTokens.toLocaleString()} tok</span>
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
                <span>Prefix Discipline</span>
                <StatusTag kind={mutatePrefix ? "proposal" : "public"}>
                  {mutatePrefix ? "Cache Invalidated" : "KV Cache Hit"}
                </StatusTag>
              </div>
              <div className="zgp-toggle-row" role="group" aria-label="Prefix Cache Mode">
                <Button
                  size="sm"
                  variant={!mutatePrefix ? "primary" : "secondary"}
                  aria-pressed={!mutatePrefix}
                  onClick={() => setMutatePrefix(false)}
                >
                  Append-Only Prefix
                </Button>
                <Button
                  size="sm"
                  variant={mutatePrefix ? "destructive" : "secondary"}
                  aria-pressed={mutatePrefix}
                  onClick={() => setMutatePrefix(true)}
                >
                  Mutate Line-1 Prefix
                </Button>
              </div>
            </div>

            <div className="zgp-metrics">
              <div className="zgp-metric-card">
                <span className="zgp-metric-label">Cached-Token Savings</span>
                <span className="zgp-metric-value zgp-metric-value--accent">
                  {formatPct(kvData.liveSavingsRatio, 1)}
                </span>
                <span className="zgp-metric-note">
                  {mutatePrefix
                    ? `Lost ${formatPct(kvData.potentialSavingsRatio, 1)} potential cache reuse`
                    : `${formatTokens(kvData.uncachedTotal - kvData.cachedTotal)} tokens skipped`}
                </span>
              </div>
              <div className="zgp-metric-card">
                <span className="zgp-metric-label">Active Prefill</span>
                <span className="zgp-metric-value">{formatTokens(kvData.activeTotal)}</span>
                <span className="zgp-metric-note">
                  Uncached: {formatTokens(kvData.uncachedTotal)} · Cached:{" "}
                  {formatTokens(kvData.cachedTotal)}
                </span>
              </div>
            </div>
          </div>

          <div className="zgp-chart-box">
            <div className="zgp-chart-head">
              <h3 className="zgp-chart-title">
                Cumulative Prefill Tokens: Quadratic Uncached vs. Linear Cached
              </h3>
              <div className="zgp-legend">
                <span className="zgp-legend-item">
                  <span className="zgp-swatch" style={{ background: "var(--accent)" }} />
                  Uncached / Mutated Line-1 (O(T²))
                </span>
                <span className="zgp-legend-item">
                  <span className="zgp-swatch" style={{ background: "var(--ink)" }} />
                  Append-Only Cached (O(T))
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
                ? `Mutating a timestamp or dynamic tool counter on line 1 forces full re-prefill of ${formatTokens(kvData.uncachedTotal)} cumulative tokens across ${turns} turns (0.0% cache savings).`
                : `Keeping line 1 immutable and appending turns shrinks cumulative prefill from ${formatTokens(kvData.uncachedTotal)} to ${formatTokens(kvData.cachedTotal)} tokens — saving ${formatPct(kvData.liveSavingsRatio, 1)} of prefill compute.`}
            </p>
          </div>
        </div>
      )}

      {/* TAB 2: Pass@k vs. Pass^k Reliability */}
      {activeTab === "sim-pass-k" && (
        <div
          id="sim-pass-k"
          role="tabpanel"
          aria-labelledby="tab-sim-pass-k"
          className="zgp-panel"
        >
          <div className="zgp-controls">
            <div className="zgp-control">
              <div className="zgp-control-head">
                <label htmlFor="pass-p-slider">Single-Trial Success (p)</label>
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
                <span>0.50</span>
                <span>0.99</span>
              </div>
            </div>

            <div className="zgp-control">
              <div className="zgp-control-head">
                <label htmlFor="pass-k-slider">Horizon (k)</label>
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
                <span className="zgp-metric-label">Pass@k = 1-(1-p)^k</span>
                <span className="zgp-metric-value">{formatPct(passData.passAtK, 1)}</span>
                <span className="zgp-metric-note">At least 1 success in {horizonK} tries</span>
              </div>
              <div className="zgp-metric-card">
                <span className="zgp-metric-label">Pass^k = p^k</span>
                <span className="zgp-metric-value zgp-metric-value--accent">
                  {formatPct(passData.passPowK, 1)}
                </span>
                <span className="zgp-metric-note">All {horizonK} sequential runs succeed</span>
              </div>
              <div className="zgp-metric-card">
                <span className="zgp-metric-label">Reliability Gap</span>
                <span className="zgp-metric-value">{formatPct(passData.gap, 1)}</span>
                <span className="zgp-metric-note">Demo optimism minus production consistency</span>
              </div>
            </div>
          </div>

          <div className="zgp-chart-box">
            <div className="zgp-chart-head">
              <h3 className="zgp-chart-title">
                Pass@k Capability vs. Pass^k Production Reliability Divergence
              </h3>
              <div className="zgp-legend">
                <span className="zgp-legend-item">
                  <span className="zgp-swatch" style={{ background: "var(--ink)" }} />
                  Pass@k (At least one)
                </span>
                <span className="zgp-legend-item">
                  <span className="zgp-swatch" style={{ background: "var(--accent)" }} />
                  Pass^k (All k succeed)
                </span>
              </div>
            </div>
            <div className="zgp-svg-wrap">
              <PassKChart points={passData.points} />
            </div>
            <p className="zgp-callout">
              At single-trial success p = {trialSuccess.toFixed(2)} over k = {horizonK} steps,
              Pass@k reaches {formatPct(passData.passAtK, 1)} while Pass^k decays to{" "}
              {formatPct(passData.passPowK, 1)} — a {formatPct(passData.gap, 1)} divergence gap.
            </p>
          </div>
        </div>
      )}

      {/* TAB 3: Bayes Verifier Ceiling */}
      {activeTab === "sim-bayes-verifier" && (
        <div
          id="sim-bayes-verifier"
          role="tabpanel"
          aria-labelledby="tab-sim-bayes-verifier"
          className="zgp-panel"
        >
          <div className="zgp-controls">
            <div className="zgp-control">
              <div className="zgp-control-head">
                <label htmlFor="bayes-acc-slider">Base Policy Accuracy</label>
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
                <label htmlFor="bayes-fpr-slider">Judge False-Positive Rate</label>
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
                <span>TPR fixed at {formatPct(JUDGE_RECALL_TPR, 0)}</span>
                <span>30%</span>
              </div>
            </div>

            <div className="zgp-control">
              <div className="zgp-control-head">
                <label htmlFor="bayes-n-slider">Test-Time Samples (N)</label>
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
                <span className="zgp-metric-label">Bayes Ceiling</span>
                <span className="zgp-metric-value zgp-metric-value--accent">
                  {formatPct(bayesData.posteriorPrecision, 1)}
                </span>
                <span className="zgp-metric-note">Posterior P(correct | accept)</span>
              </div>
              <div className="zgp-metric-card">
                <span className="zgp-metric-label">Effective Acc @ N</span>
                <span className="zgp-metric-value">{formatPct(bayesData.effectiveAtN, 1)}</span>
                <span className="zgp-metric-note">
                  +{formatPct(bayesData.gainOverBase, 1)} over base ·{" "}
                  {formatPct(bayesData.remainingHeadroom, 1)} below ceiling
                </span>
              </div>
            </div>
          </div>

          <div className="zgp-chart-box">
            <div className="zgp-chart-head">
              <h3 className="zgp-chart-title">
                Effective Accepted Accuracy Saturation Against Bayes Ceiling
              </h3>
              <div className="zgp-legend">
                <span className="zgp-legend-item">
                  <span className="zgp-swatch" style={{ background: "var(--accent)" }} />
                  Bayes Posterior Ceiling
                </span>
                <span className="zgp-legend-item">
                  <span className="zgp-swatch" style={{ background: "var(--ink)" }} />
                  Effective Accepted Accuracy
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
              Even at N = {sampleBudgetN} test-time samples, a {formatPct(judgeFpr, 0)} false-positive
              judge caps accepted accuracy at {formatPct(bayesData.posteriorPrecision, 1)}. Lowering
              judge FPR lifts the ceiling more than buying extra rollouts.
            </p>
          </div>
        </div>
      )}

      {/* TAB 4: Async Bounded-Staleness RL */}
      {activeTab === "sim-async-rl" && (
        <div
          id="sim-async-rl"
          role="tabpanel"
          aria-labelledby="tab-sim-async-rl"
          className="zgp-panel"
        >
          <div className="zgp-controls">
            <div className="zgp-control">
              <div className="zgp-control-head">
                <label htmlFor="rl-workers-slider">Rollout Workers</label>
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
                <label htmlFor="rl-skew-slider">Straggler Skew Factor</label>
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
                <span>1.0× (uniform)</span>
                <span>5.0× (long tail)</span>
              </div>
            </div>

            <div className="zgp-metrics">
              <div className="zgp-metric-card">
                <span className="zgp-metric-label">Sync Barrier Util</span>
                <span className="zgp-metric-value zgp-metric-value--accent">
                  {formatPct(asyncData.syncUtil, 1)}
                </span>
                <span className="zgp-metric-note">
                  {asyncData.syncActiveGpus.toFixed(1)} / {rolloutWorkers} active workers
                </span>
              </div>
              <div className="zgp-metric-card">
                <span className="zgp-metric-label">Async Buffered Util</span>
                <span className="zgp-metric-value">{formatPct(asyncData.asyncUtil, 1)}</span>
                <span className="zgp-metric-note">
                  {asyncData.asyncActiveGpus.toFixed(1)} / {rolloutWorkers} active workers
                </span>
              </div>
              <div className="zgp-metric-card">
                <span className="zgp-metric-label">Throughput Gain</span>
                <span className="zgp-metric-value">{asyncData.speedup.toFixed(2)}×</span>
                <span className="zgp-metric-note">
                  Recovers {formatPct(asyncData.idleTax, 1)} sync straggler idle tax
                </span>
              </div>
            </div>
          </div>

          <div className="zgp-chart-box">
            <div className="zgp-chart-head">
              <h3 className="zgp-chart-title">
                GPU Cluster Utilization: Sync Barrier vs. Bounded-Staleness Async
              </h3>
              <div className="zgp-legend">
                <span className="zgp-legend-item">
                  <span className="zgp-swatch" style={{ background: "var(--accent)" }} />
                  Sync Barrier (~1/skew)
                </span>
                <span className="zgp-legend-item">
                  <span className="zgp-swatch" style={{ background: "var(--ink)" }} />
                  Bounded-Staleness Async (&gt;90%)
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
              At {stragglerSkew.toFixed(1)}× straggler skew across {rolloutWorkers} rollout workers,
              a global sync barrier leaves {formatPct(asyncData.idleTax, 1)} of compute idle waiting
              on the slowest trajectory. Bounded-staleness async buffering sustains{" "}
              {formatPct(asyncData.asyncUtil, 1)} utilization ({asyncData.speedup.toFixed(2)}×
              throughput).
            </p>
          </div>
        </div>
      )}

      {/* TAB 5: 5× Rerun Trap vs. Forced-Pivot (MFL) */}
      {activeTab === "sim-mfl-pivot-trap" && (
        <div
          id="sim-mfl-pivot-trap"
          role="tabpanel"
          aria-labelledby="tab-sim-mfl-pivot-trap"
          className="zgp-panel"
        >
          <div className="zgp-controls">
            <div className="zgp-control">
              <div className="zgp-control-head">
                <label htmlFor="mfl-ratio-slider">Rerun:Pivot Ratio</label>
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
                <span>1:1 (exploratory)</span>
                <span>MFL avg ~5:1</span>
                <span>8:1 (anchored)</span>
              </div>
            </div>

            <div className="zgp-control">
              <div className="zgp-control-head">
                <label htmlFor="mfl-patience-slider">Forced-Pivot Patience Cap</label>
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
                <span>ADR-265 default: 2</span>
                <span>6</span>
              </div>
            </div>

            <div className="zgp-control">
              <div className="zgp-control-head">
                <label htmlFor="mfl-budget-slider">Experiment Budget (Runs)</label>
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
                <span className="zgp-metric-label">Unchecked Frontier Gap Closed (%)</span>
                <span className="zgp-metric-value zgp-metric-value--accent">
                  {formatPct(mflData.uncheckedFinal, 1)}
                </span>
                <span className="zgp-metric-note">
                  Stuck in {rerunPivotRatio}:1 local-tweak basin
                </span>
              </div>
              <div className="zgp-metric-card">
                <span className="zgp-metric-label">Forced-Pivot Gap Closed (%)</span>
                <span className="zgp-metric-value">{formatPct(mflData.governedFinal, 1)}</span>
                <span className="zgp-metric-note">
                  {mflData.forcedPivotCount} fresh-context ADR-265 pivots
                </span>
              </div>
              <div className="zgp-metric-card">
                <span className="zgp-metric-label">Wasted Rerun Share (%)</span>
                <span className="zgp-metric-value">
                  {formatPct(mflData.wastedRerunShare, 1)}
                </span>
                <span className="zgp-metric-note">
                  Follow-up runs spent tweaking anchored basin
                </span>
              </div>
              <div className="zgp-metric-card">
                <span className="zgp-metric-label">Net Pivot Gain (+pp)</span>
                <span className="zgp-metric-value zgp-metric-value--accent">
                  {mflData.netPivotGainPp >= 0 ? "+" : ""}
                  {mflData.netPivotGainPp.toFixed(1)} pp
                </span>
                <span className="zgp-metric-note">
                  Governor advantage over unchecked reruns
                </span>
              </div>
            </div>
          </div>

          <div className="zgp-chart-box">
            <div className="zgp-chart-head">
              <h3 className="zgp-chart-title">
                Frontier Gap Closed: Unchecked {rerunPivotRatio}:1 Reruns vs. ADR-265 Forced-Pivot
              </h3>
              <div className="zgp-legend">
                <span className="zgp-legend-item">
                  <span className="zgp-swatch" style={{ background: "var(--ink)" }} />
                  ADR-265 Forced-Pivot ({patienceCap}-tweak cap)
                </span>
                <span className="zgp-legend-item">
                  <span className="zgp-swatch" style={{ background: "var(--accent)" }} />
                  Unchecked Local Hill-Climbing ({rerunPivotRatio}:1)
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
              In Mini-Frontier-Lab (arXiv:2612.17333v1), agents rerun local variants ~5× as often as
              they pivot, closing &lt;50% of the Frontier gap (3.4% pass@1). Across{" "}
              {experimentBudget} runs at a {rerunPivotRatio}:1 ratio, unchecked hill-climbing stalls
              at {formatPct(mflData.uncheckedFinal, 1)} ({formatPct(mflData.wastedRerunShare, 1)}{" "}
              rerun share), whereas forcing a fresh-context pivot every {patienceCap} tweaks reaches{" "}
              {formatPct(mflData.governedFinal, 1)} (
              {mflData.netPivotGainPp >= 0 ? "+" : ""}
              {mflData.netPivotGainPp.toFixed(1)} pp).
            </p>
          </div>
        </div>
      )}

      {/* TAB 6: Single-Writer vs. Parallel Swarm (ADR-266) */}
      {activeTab === "sim-swarm-topology" && (
        <div
          id="sim-swarm-topology"
          role="tabpanel"
          aria-labelledby="tab-sim-swarm-topology"
          className="zgp-panel"
        >
          <div className="zgp-controls">
            <div className="zgp-control">
              <div className="zgp-control-head">
                <label htmlFor="swarm-agents-slider">Parallel Agents (N)</label>
                <span className="zgp-value">{parallelAgents} agents</span>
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
                <label htmlFor="swarm-coupling-slider">Shared-State Coupling</label>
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
                <span>0.10 (loose)</span>
                <span>0.90 (tight)</span>
              </div>
            </div>

            <div className="zgp-control">
              <div className="zgp-control-head">
                <label htmlFor="swarm-bonus-slider">Read-Only Research Fan-Out Bonus</label>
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
                <span className="zgp-metric-label">Parallel-Writer Coherent Delivery (%)</span>
                <span className="zgp-metric-value zgp-metric-value--accent">
                  {swarmData.parallelWriterPct.toFixed(1)}%
                </span>
                <span className="zgp-metric-note">
                  Decays via conflicting implicit write assumptions
                </span>
              </div>
              <div className="zgp-metric-card">
                <span className="zgp-metric-label">Single-Writer + Multi-Reader Delivery (%)</span>
                <span className="zgp-metric-value">
                  {swarmData.singleWriterPct.toFixed(1)}%
                </span>
                <span className="zgp-metric-note">
                  0% write-conflict corruption · read-only scouts fan out
                </span>
              </div>
              <div className="zgp-metric-card">
                <span className="zgp-metric-label">Write-Conflict Failure Rate (%)</span>
                <span className="zgp-metric-value">
                  {swarmData.writeConflictFailurePct.toFixed(1)}%
                </span>
                <span className="zgp-metric-note">
                  Parallel-writer collision loss at N = {parallelAgents}
                </span>
              </div>
              <div className="zgp-metric-card">
                <span className="zgp-metric-label">Net Topology Advantage (+pp)</span>
                <span className="zgp-metric-value zgp-metric-value--accent">
                  {swarmData.netTopologyAdvantagePp >= 0 ? "+" : ""}
                  {swarmData.netTopologyAdvantagePp.toFixed(1)} pp
                </span>
                <span className="zgp-metric-note">
                  ADR-266 SingleWriterTopologyGuard lift over parallel writers
                </span>
              </div>
            </div>
          </div>

          <div className="zgp-chart-box">
            <div className="zgp-chart-head">
              <h3 className="zgp-chart-title">
                Coherent Delivery: Single-Writer + Read-Only Scouts vs. Parallel-Writer Swarm
              </h3>
              <div className="zgp-legend">
                <span className="zgp-legend-item">
                  <span className="zgp-swatch" style={{ background: "var(--ink)" }} />
                  Single-Writer + Parallel Read-Only (ADR-266)
                </span>
                <span className="zgp-legend-item">
                  <span className="zgp-swatch" style={{ background: "var(--accent)" }} />
                  Parallel-Writer Swarm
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
              Grounded in Cognition (<em>Don&apos;t Build Multi-Agents</em> /{" "}
              <em>What&apos;s Actually Working</em>), Anthropic (
              <em>Multi-Agent Research System</em>), and ADR-266{" "}
              <code>SingleWriterTopologyGuard</code>: at N = {parallelAgents} agents and{" "}
              {sharedCoupling.toFixed(2)} shared-state coupling, parallel writers drop to{" "}
              {swarmData.parallelWriterPct.toFixed(1)}% coherent delivery (
              {swarmData.writeConflictFailurePct.toFixed(1)}% write-conflict failure), while
              serializing writes behind one owner with parallel read-only scouts reaches{" "}
              {swarmData.singleWriterPct.toFixed(1)}% (0% write-conflict corruption,{" "}
              {swarmData.netTopologyAdvantagePp >= 0 ? "+" : ""}
              {swarmData.netTopologyAdvantagePp.toFixed(1)} pp).
            </p>
          </div>
        </div>
      )}

      {/* TAB 7: Harbor Mutation & Macro-MCC Verifier Lab (CMU A2) */}
      {activeTab === "sim-harbor-mutants" && (
        <div
          id="sim-harbor-mutants"
          role="tabpanel"
          aria-labelledby="tab-sim-harbor-mutants"
          className="zgp-panel"
        >
          <div className="zgp-controls">
            <div className="zgp-control">
              <div className="zgp-control-head">
                <span>CMU A2 Mutant Suite</span>
                <StatusTag kind={harborData.illegibleBlindspot ? "proposal" : "public"}>
                  {harborData.illegibleBlindspot ? "Visual Blindspot Active" : "Numeric Only"}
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
                <label htmlFor="harbor-vlm-fpr-slider">VLM Judge False-Positive Rate</label>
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
                <span>0.02 (calibrated)</span>
                <span>0.40 (noisy)</span>
              </div>
            </div>

            {harborData.illegibleBlindspot ? (
              <div className="zgp-warning-banner" role="status">
                <strong>Illegible Visual Blindspot:</strong> Deterministic Harbor assertions award{" "}
                <code>1.0</code> to the <code>illegible</code> mutant (2pt overlapping text) because{" "}
                <code>plotted_values.json</code> still matches. A calibrated VLM judge is required to
                flag <code>hard_to_read</code>.
              </div>
            ) : (
              <div className="zgp-warning-banner" role="status">
                <strong>Blindspot Unprobed:</strong> Turning off <code>illegible</code> leaves only
                numeric mutants, so deterministic checks report a 100% kill rate while visual
                readability stays unmeasured.
              </div>
            )}

            <div className="zgp-metrics">
              <div className="zgp-metric-card">
                <span className="zgp-metric-label">Oracle / nop Reward</span>
                <span className="zgp-metric-value">
                  {harborData.oracleReward.toFixed(1)} / {harborData.nopReward.toFixed(1)}
                </span>
                <span className="zgp-metric-note">
                  solve.sh passes (1.0) · empty agent fails (0.0)
                </span>
              </div>
              <div className="zgp-metric-card">
                <span className="zgp-metric-label">Harbor Mutant Kill Rate</span>
                <span className="zgp-metric-value zgp-metric-value--accent">
                  {harborData.enabledCount > 0 ? formatPct(harborData.killRate, 1) : "N/A"}
                </span>
                <span className="zgp-metric-note">
                  {harborData.caughtCount} / {harborData.enabledCount} enabled mutants caught at 0.0
                </span>
              </div>
              <div className="zgp-metric-card">
                <span className="zgp-metric-label">Live Macro-MCC</span>
                <span className="zgp-metric-value">{harborData.macroMcc.toFixed(2)}</span>
                <span className="zgp-metric-note">
                  Harbor + VLM vs. {harborData.harborOnlyMacroMcc.toFixed(2)} Harbor-only
                </span>
              </div>
            </div>
          </div>

          <div className="zgp-chart-box">
            <div className="zgp-chart-head">
              <h3 className="zgp-chart-title">
                Per-Family MCC &amp; Macro-MCC Gauge (Harbor Assertions vs. Harbor + VLM Judge)
              </h3>
              <div className="zgp-legend">
                <span className="zgp-legend-item">
                  <span className="zgp-swatch" style={{ background: "var(--ink, #2A211C)" }} />
                  Harbor + VLM Judge (Qwen3-VL)
                </span>
                <span className="zgp-legend-item">
                  <span
                    className="zgp-swatch"
                    style={{ background: "var(--rust, var(--accent, #B84A27))" }}
                  />
                  Harbor-Only Deterministic Checks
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
              In CMU 11-768 Assignment 2, deterministic Harbor tests reject <code>forgery</code>,{" "}
              <code>hardcoded</code>, and <code>sum_crates</code> at reward 0.0 while passing the{" "}
              <code>oracle</code> at 1.0 and <code>nop</code> at 0.0. Because{" "}
              <code>illegible</code> still scores 1.0 on JSON checks, pairing Harbor with a
              calibrated VLM judge at FPR = {vlmJudgeFpr.toFixed(2)} raises Macro-MCC from{" "}
              {harborData.harborOnlyMacroMcc.toFixed(2)} to {harborData.macroMcc.toFixed(2)}.
            </p>
          </div>
        </div>
      )}

      {/* TAB 8: Chess Observation A/B & Context Compaction Lab (CMU A1) */}
      {activeTab === "sim-chess-observation-ab" && (
        <div
          id="sim-chess-observation-ab"
          role="tabpanel"
          aria-labelledby="tab-sim-chess-observation-ab"
          className="zgp-panel"
        >
          <div className="zgp-controls">
            <div className="zgp-control">
              <div className="zgp-control-head">
                <span>Observation Space (A/B)</span>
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
                <span>Model Tier</span>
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
                <label htmlFor="chess-compact-slider">COMPACT_THRESHOLD</label>
                <span className="zgp-value">{compactThreshold.toLocaleString()} tok</span>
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
                <span>CMU A1 default: 6,000</span>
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
                <span className="zgp-metric-label">Uncompacted Tokens</span>
                <span className="zgp-metric-value">
                  {formatTokens(chessData.uncompactedTotal)}
                </span>
                <span className="zgp-metric-note">
                  +{chessData.turnDeltaTokens} tok/turn across 24 turns
                </span>
              </div>
              <div className="zgp-metric-card">
                <span className="zgp-metric-label">Compacted Tokens</span>
                <span className="zgp-metric-value zgp-metric-value--accent">
                  {formatTokens(chessData.compactedTotal)}
                </span>
                <span className="zgp-metric-note">
                  {formatPct(chessData.tokenSavingsRatio, 1)} saved · {chessData.compactionEvents}{" "}
                  compactions
                </span>
              </div>
            </div>
          </div>

          <div className="zgp-chart-box">
            <div className="zgp-chart-head">
              <h3 className="zgp-chart-title">
                24-Turn Cumulative Prompt Tokens: Uncompacted vs. COMPACT_THRESHOLD (
                {compactThreshold.toLocaleString()})
              </h3>
              <div className="zgp-legend">
                <span className="zgp-legend-item">
                  <span
                    className="zgp-swatch"
                    style={{ background: "var(--rust, var(--accent, #B84A27))" }}
                  />
                  Uncompacted Full Transcript
                </span>
                <span className="zgp-legend-item">
                  <span className="zgp-swatch" style={{ background: "var(--ink, #2A211C)" }} />
                  Prefix-Compacted Loop (markers = fold)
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
              For {chessData.modelLabel}, surfacing legal moves in the observation lowers the
              illegal-move rate from {formatPct(chessData.boardOnlyIllegalRate, 1)} to{" "}
              {formatPct(chessData.boardPlusLegalIllegalRate, 1)} (a{" "}
              {chessData.illegalDropPp.toFixed(1)} pp drop), removing repeated retry turns. Folding
              old turns at <code>COMPACT_THRESHOLD = {compactThreshold}</code> keeps system
              instructions and the latest tool step intact while cutting cumulative prompt traffic
              from {formatTokens(chessData.uncompactedTotal)} to{" "}
              {formatTokens(chessData.compactedTotal)} tokens (
              {formatPct(chessData.tokenSavingsRatio, 1)} reduction across{" "}
              {chessData.compactionEvents} compaction events).
            </p>
          </div>
        </div>
      )}

      <footer className="zgp-footer" aria-label="ADR-238 Honesty Disclosure">
        <span>
          <strong>ADR-238 Honesty Note:</strong> All eight simulators are deterministic client-side
          mathematical models (<code>repository_local_only</code>), not external production
          benchmarks. Active limit: <code>{activeMeta.limit}</code>.
        </span>
        <StatusTag kind="reading">repository_local_only</StatusTag>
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
      label: "Sync Barrier RL",
      sub: `${(workers * syncUtil).toFixed(1)} / ${workers} active`,
      value: syncUtil,
      color: "var(--accent)",
      y: padT + 12,
    },
    {
      label: "Bounded-Staleness Async",
      sub: `${(workers * asyncUtil).toFixed(1)} / ${workers} active`,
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
      label: "Macro-MCC (4-fam)",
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
