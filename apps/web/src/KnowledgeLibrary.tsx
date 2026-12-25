import { Suspense, lazy, useMemo, useState } from "react";
import knowledgeIndexRaw from "./generated/knowledge-index.json";
import { Button } from "./signal-desk-ui/src/components/Button";
import { StatusTag, type StatusKind } from "./signal-desk-ui/src/components/Status";
import { ConceptDiagram, DeepWhyStaircase } from "./ConceptDiagram";

const ConstellationAtlas = lazy(() =>
  import("./ConstellationAtlas").then((m) => ({ default: m.ConstellationAtlas })),
);
const ZeroGpuPlayground = lazy(() =>
  import("./ZeroGpuPlayground").then((m) => ({ default: m.ZeroGpuPlayground })),
);
const MasteryWorkbench = lazy(() =>
  import("./MasteryWorkbench").then((m) => ({ default: m.MasteryWorkbench })),
);
const SotaResearchMap = lazy(() =>
  import("./SotaResearchMap").then((m) => ({ default: m.SotaResearchMap })),
);
const CmuCurriculumHub = lazy(() =>
  import("./CmuCurriculumHub").then((m) => ({ default: m.CmuCurriculumHub })),
);
const WhitepaperStudio = lazy(() =>
  import("./CourseVisualsAndDeck").then((m) => ({ default: m.WhitepaperStudio })),
);
const ConferenceDeckPresenter = lazy(() =>
  import("./CourseVisualsAndDeck").then((m) => ({ default: m.ConferenceDeckPresenter })),
);
const StartupPatentLandscape = lazy(() =>
  import("./StartupPatentLandscape").then((m) => ({ default: m.StartupPatentLandscape })),
);
import type { CmuCurriculumData } from "./CmuCurriculumHub";
import type { ConferenceDeckData } from "./CourseVisualsAndDeck";

interface CourseMeta {
  slug: string;
  name: string;
  term: string;
  instructors: string;
  plane_focus: string;
  packet_count: number;
  lab_count: number;
}

interface PreciseTerm {
  term: string;
  plain_anchor: string;
  role: string;
}

interface MmlPacket {
  id: string;
  slug: string;
  course: string;
  course_name: string;
  title: string;
  fundamental_limit: string;
  plane: string;
  review_status: string;
  claims_allowed: boolean;
  source_sha256: string;
  why_ladder: {
    what_changed: string;
    why_it_helps: string;
    why_that_matters: string;
    simple_picture: string;
    disproof_test: string;
  };
  layer_1: {
    question: string;
    everyday_words: string[];
    plain_answer: string;
    answer_changing_condition: string;
  };
  layer_2: {
    familiar_situation: string;
    what_analogy_does_not_preserve: string;
    transfer_prompt: string;
    rubric: {
      strong: string;
      partial: string;
      misconception: string;
    };
  };
  layer_3: {
    precise_terms: PreciseTerm[];
    scope_limits: string;
  };
}

interface ZeroGpuLab {
  lab_id: string;
  course: string;
  course_name: string;
  topic: string;
  fundamental_limit: string;
  takeaway: string;
  metrics: Record<string, unknown>;
}

interface DurableLawItem {
  title: string;
  detail: string;
  category: string;
}

interface KnowledgeIndex {
  schema_version: string;
  evidence_class: string;
  external_m5_acceptance: string;
  courses: CourseMeta[];
  total_packets: number;
  total_labs: number;
  packets: MmlPacket[];
  labs: ZeroGpuLab[];
  durable_laws: {
    durable_law: DurableLawItem[];
    active_systems_moat: DurableLawItem[];
    temporary_harness_patch: DurableLawItem[];
  };
  cmu_curriculum?: CmuCurriculumData;
  conference_deck?: ConferenceDeckData;
  index_sha256: string;
}

const knowledgeIndex = knowledgeIndexRaw as unknown as KnowledgeIndex;

type StudioTab =
  | "briefs"
  | "labs"
  | "laws"
  | "atlas"
  | "playground"
  | "mastery"
  | "sota"
  | "cmu"
  | "whitepaper"
  | "deck"
  | "landscape";
type ConceptLayerTab = "layer1" | "layer2" | "layer3" | "whyladder";

const PLANES = [
  {
    id: "Plane 1",
    label: "Plane 1 · Execution & Security",
    summary: "Safe isolated workspaces, strict permission checks, steady starting instructions, and clear tool limits.",
  },
  {
    id: "Plane 2",
    label: "Plane 2 · Verification & Evals",
    summary: "Balanced grading checks, repeat-run reliability gates, source-backed lookup, and automatic rule-checkers.",
  },
  {
    id: "Plane 3",
    label: "Plane 3 · Self-Improving Flywheel",
    summary: "Exact step-by-step record keeping, trace-guided self-editing, and careful selection of verified training examples.",
  },
  {
    id: "Plane 4",
    label: "Plane 4 · Trust & Human Control",
    summary: "Clear before-and-after change previews, privacy-aware outgoing data checks, and smart human handoffs.",
  },
] as const;

const COURSE_PLAIN_FOCUS: Record<string, string> = {
  "cmu-11768": "Layers 1–3 · Safe workspaces, automated grading, and trial-and-error learning",
  "stanford-cs146s": "Layers 1 & 4 · Automated software teams and standard tool connectors",
  "stanford-cs329a": "Layers 2 & 3 · Step-by-step checking and automatic rule-checkers",
  "stanford-cs329z": "Layers 1–4 · Agent wrappers, trace-guided self-editing, four-part scorecards, and privacy",
  "google-advent-of-agents": "Layers 1–4 · Agent toolkits, web tool bridges, agent-to-agent handoffs, and layered testing",
};

function plainizeCopy(text: string): string {
  return text
    .replace(/\bKV-cache\b/gi, "saved prompt memory")
    .replace(/\bMacro-MCC\b/gi, "balanced pass/fail score")
    .replace(/\bPass@k\b/gi, "lucky-try success rate")
    .replace(/\bPass\^k\b/gi, "repeat-run reliability")
    .replace(/\bRLVR\b/g, "checked trial-and-error learning")
    .replace(/\bGRPO\b/g, "group-compared learning")
    .replace(/\bTITO\b/g, "exact step-code logging")
    .replace(/\bVLM\b/g, "image-reading AI")
    .replace(/\bSFT\b/g, "example-based practice")
    .replace(/\bHybrid RAG\b/gi, "combined keyword and meaning lookup")
    .replace(/\bRAG\b/g, "source-backed lookup")
    .replace(/\bWebMCP\b/g, "web tool bridges")
    .replace(/\bMCP\b/g, "standard tool connector")
    .replace(/\bA2A\b/g, "agent-to-agent handoff")
    .replace(/\bADK\b/g, "agent developer toolkit")
    .replace(/\bMML\b/g, "plain-language");
}


const FUNDAMENTAL_LIMITS = [
  "information",
  "waiting_or_movement",
  "feedback_or_delay",
  "sample_support",
  "boundary_constraint",
  "incentive_or_proxy_gap",
] as const;

const LIMIT_TAG_KIND: Record<string, StatusKind> = {
  boundary_constraint: "company",
  waiting_or_movement: "reading",
  incentive_or_proxy_gap: "proposal",
  information: "public",
  sample_support: "illustrative",
  feedback_or_delay: "reading",
};

const COURSE_ARTWORK_BY_SLUG: Record<string, { src: string; alt: string }> = {
  "cmu-11768": {
    src: "/illustrations/big-picture-4plane-os-25d.jpg",
    alt: "2.5D Coffee-Cream architectural plate for CMU 11-768 AI Agents",
  },
  "stanford-cs329z": {
    src: "/illustrations/cs329z-compound-ai-25d.jpg",
    alt: "2.5D Coffee-Cream architectural plate for Stanford CS329Z Engineering AI Agents",
  },
  "stanford-cs146s": {
    src: "/illustrations/cs146s-software-factory-25d.jpg",
    alt: "2.5D Coffee-Cream architectural plate for Stanford CS146S Modern Software Dev",
  },
  "stanford-cs329a": {
    src: "/illustrations/cs329a-verifier-compute-25d.jpg",
    alt: "2.5D Coffee-Cream architectural plate for Stanford CS329A Self-Improving Agents",
  },
  "google-advent-of-agents": {
    src: "/illustrations/advent-protocols-mesh-25d.jpg",
    alt: "2.5D Coffee-Cream architectural plate for Google Cloud Advent of Agents",
  },
};

const FALLBACK_DURABLE_LAWS: KnowledgeIndex["durable_laws"] = {
  durable_law: [
    {
      title: "Quadratic Multi-Turn Prefill",
      detail:
        "Keep an immutable leading prompt prefix and append-only tail; dynamic state never enters line 1 (84.6% cached token savings).",
      category: "durable_law",
    },
    {
      title: "Syntax ≠ Truth or Safety",
      detail:
        "Grammar masking only prevents parse crashes. Containment lives outside prompts in ephemeral sandboxes, scoped proxies, and runtime monitors.",
      category: "durable_law",
    },
    {
      title: "Many-to-One Detokenization (TITO)",
      detail:
        "Logging plain text strings instead of exact token IDs and sampling logprobs silently corrupts off-policy RL updates.",
      category: "durable_law",
    },
    {
      title: "Bayes Verifier False-Positive Ceiling",
      detail:
        "Scaling test-time samples hits a hard wall under noisy judges; gate releases on deterministic cages and macro-MCC calibration.",
      category: "durable_law",
    },
    {
      title: "Generation-Verification Asymmetry",
      detail:
        "Human review attention is the bottleneck. Win by shrinking diffs and attaching deterministic proof bundles, not maximizing raw PR volume.",
      category: "durable_law",
    },
    {
      title: "Pass@k Capability ≠ Pass^k Reliability",
      detail:
        "Never ship on Pass@k or raw judge accuracy; gate production on 4-tuple evals (outcome, efficiency, safety, cost) and Pass^k consistency.",
      category: "durable_law",
    },
    {
      title: "Contextual Integrity & Linkage",
      detail:
        "Privacy is a flow-context property (sender, recipient, subject, info_type, principle); enforce redaction in Plane 1 egress gates.",
      category: "durable_law",
    },
    {
      title: "1-Bit Scalar Credit Assignment Bottleneck",
      detail:
        "Scalar end-of-trajectory rewards hide which stage failed; use trace-guided reflective optimization in the fast loop before slow-loop RL.",
      category: "durable_law",
    },
    {
      title: "Local-Optima Context Anchoring (The 5× Rerun Trap)",
      detail:
        "Grounded in Mini-Frontier-Lab (arXiv:2612.17333v1): scaling tokens alone (46M–184M/run) cannot overcome a 5:1 local-tweak bias (<50% Frontier gap, 3.4% pass@1) without an external fresh-context forced-pivot governor (ADR-265).",
      category: "durable_law",
    },
    {
      title: "Single-Writer / Multi-Reader Context Topology",
      detail:
        "Serialize state mutations behind one writer, fan out parallel read-only scouts (~15× research token multiplier), audit via zero-shared-context reviewers, and govern stalls with Dual Ledgers + typed handoffs (Cognition, Anthropic, Magentic-One, OpenAI, xAI Grok 4.20 ~4× throughput/observability trade-off; ADR-266).",
      category: "durable_law",
    },
  ],
  active_systems_moat: [
    {
      title: "Bounded-Staleness Async Producer-Consumer RL",
      detail:
        "Lifts GPU utilization from ~29% under sync stragglers to >90% while preventing policy-lag collapse.",
      category: "active_systems_moat",
    },
    {
      title: "Progressive-Disclosure SKILL.md Catalog",
      detail:
        "Cuts 20-skill prompt bloat by 89.6% while continuously regression-pruning skills that hurt task outcomes.",
      category: "active_systems_moat",
    },
    {
      title: "Hybrid RAG (BM25 + Dense + RRF) & Routed MCP",
      detail:
        "Fuses lexical and semantic retrieval and routes top-k MCP tool schemas to cut schema bloat by 85.8%.",
      category: "active_systems_moat",
    },
    {
      title: "Observation Masking + Tiered Conflict Memory",
      detail:
        "Masks stale tool outputs (53.2% fewer trajectory tokens) and tracks supersession across sessions.",
      category: "active_systems_moat",
    },
    {
      title: "Verifier-Gated Active Trajectory Curation",
      detail:
        "Deduplicated, stratum-balanced verified trajectories outperform 10x larger raw trajectory dumps.",
      category: "active_systems_moat",
    },
    {
      title: "Decision-Theoretic Mixed-Initiative Delegation",
      detail:
        "Calibrates act_silently vs. ask_user vs. do_nothing against confidence, irreversibility, and interruption cost.",
      category: "active_systems_moat",
    },
  ],
  temporary_harness_patch: [
    {
      title: "Hand-Tuned Chain-of-Thought Formatting Prompts",
      detail:
        "Verbose 'think step by step' and few-shot roleplay scaffolding absorbed by newer reasoning weights.",
      category: "temporary_harness_patch",
    },
    {
      title: "Multi-Stage Static Retry Scripts",
      detail:
        "Compensates for older models' brittle tool calling; prune when base-model tool accuracy improves.",
      category: "temporary_harness_patch",
    },
    {
      title: "Eagerly Injected Mega-Prompts",
      detail:
        "Dumping 25 runbooks into turn 1 displaces stronger native strategies and inflates prefill latency.",
      category: "temporary_harness_patch",
    },
    {
      title: "Heavy Multi-Layer Wrapper Frameworks",
      detail:
        "Adds ~10.9% prompt/latency harness tax over a minimal Agent-Computer Interface.",
      category: "temporary_harness_patch",
    },
    {
      title: "Flat Dump-All-Tools MCP Manifests",
      detail:
        "Stuffing 48+ schemas into turn 1 instead of progressive or routed tool discovery.",
      category: "temporary_harness_patch",
    },
    {
      title: "Prompt-Only PII Disclaimers",
      detail:
        "Substituting 'please do not leak PII' instructions for runtime Contextual Integrity egress gates.",
      category: "temporary_harness_patch",
    },
  ],
};

function formatLimitLabel(limit: string): string {
  return limit.replace(/_/g, " ");
}

function parseFamiliarSituation(
  rawSituation: string,
  rawDoesNotPreserve: string
): { analogy: string; doesNotPreserve: string } {
  const trimmed = rawSituation.trim();
  if (trimmed.startsWith("{") && trimmed.endsWith("}")) {
    const exampleMatch = trimmed.match(/['"]example['"]\s*:\s*(['"])([\s\S]*?)\1\s*(?:,|\})/);
    const limitMatch = trimmed.match(
      /['"]what_analogy_does_not_preserve['"]\s*:\s*(['"])([\s\S]*?)\1\s*(?:,|\})/
    );
    const analogy = exampleMatch ? exampleMatch[2].replace(/\\'/g, "'").replace(/\\"/g, '"') : trimmed;
    const extractedGap = limitMatch
      ? limitMatch[2].replace(/\\'/g, "'").replace(/\\"/g, '"')
      : "";
    return {
      analogy,
      doesNotPreserve: rawDoesNotPreserve || extractedGap,
    };
  }
  return {
    analogy: trimmed,
    doesNotPreserve: rawDoesNotPreserve,
  };
}

function formatMetricKey(key: string): string {
  return key
    .replace(/_pct$/i, " (%)")
    .replace(/_usd$/i, " (USD)")
    .replace(/_sec$/i, " (s)")
    .replace(/_x$/i, " (×)")
    .replace(/_/g, " ");
}

function formatMetricValue(key: string, value: unknown): string {
  if (typeof value === "number") {
    if (key.endsWith("_rate") && value >= 0 && value <= 1) {
      return `${(value * 100).toFixed(1)}%`;
    }
    if (key.endsWith("_pct")) {
      return `${value.toFixed(1)}%`;
    }
    if (key.endsWith("_usd")) {
      return `$${value.toFixed(2)}`;
    }
    if (Number.isInteger(value)) {
      return value.toLocaleString("en-US");
    }
    return value.toFixed(2);
  }
  if (typeof value === "boolean") {
    return value ? "Yes" : "No";
  }
  if (value === null || value === undefined) {
    return "—";
  }
  return String(value);
}

const STUDIO_STYLES = `
.kl-studio {
  min-height: 100vh;
  background: var(--bg);
  color: var(--text);
  max-width: 100%;
  overflow-x: hidden;
  box-sizing: border-box;
}
.kl-main {
  max-width: 1280px;
  width: 100%;
  margin: 0 auto;
  padding: 20px 20px 56px;
  display: flex;
  flex-direction: column;
  gap: 18px;
  min-width: 0;
  box-sizing: border-box;
}
.kl-card {
  background: var(--paper);
  border: 1px solid var(--line);
  border-radius: 10px;
  padding: 18px;
  min-width: 0;
  max-width: 100%;
  box-sizing: border-box;
}
.kl-hero {
  display: flex;
  flex-direction: column;
  gap: 12px;
}
.kl-hero-top {
  display: flex;
  flex-wrap: wrap;
  justify-content: space-between;
  align-items: flex-start;
  gap: 12px;
}
.kl-hero h1 {
  margin: 0;
  font-size: clamp(1.35rem, 2.5vw, 1.85rem);
  line-height: 1.2;
  letter-spacing: -0.02em;
}
.kl-hero-summary {
  margin: 4px 0 0;
  font-size: 0.96rem;
  font-weight: 600;
  color: var(--accent);
}
.kl-hero-sub {
  margin: 6px 0 0;
  font-size: 0.9rem;
  color: var(--sub);
  max-width: 78ch;
  line-height: 1.5;
}
.kl-orient {
  background: var(--tint);
  border: 1px solid var(--line);
  border-left: 4px solid var(--accent);
  border-radius: 10px;
  padding: 14px 16px;
  display: flex;
  flex-direction: column;
  gap: 8px;
  min-width: 0;
}
.kl-orient-title {
  margin: 0;
  font-size: 0.88rem;
  font-weight: 700;
  color: var(--text);
}
.kl-orient-list {
  margin: 0;
  padding-left: 18px;
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 10px 18px;
  font-size: 0.84rem;
  line-height: 1.45;
  color: var(--sub);
}
.kl-orient-list li strong {
  color: var(--text);
}
@media (max-width: 820px) {
  .kl-orient-list {
    grid-template-columns: 1fr;
    gap: 6px;
  }
}
.kl-tag-row {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  align-items: center;
}
.kl-mono {
  font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
  font-size: 0.78rem;
  color: var(--sub);
  overflow-wrap: anywhere;
  word-break: break-word;
}
.kl-plane-strip {
  display: flex;
  flex-direction: column;
  gap: 10px;
  min-width: 0;
}
.kl-plane-header {
  display: flex;
  flex-wrap: wrap;
  justify-content: space-between;
  align-items: center;
  gap: 8px;
}
.kl-section-label {
  font-size: 0.76rem;
  font-weight: 700;
  text-transform: uppercase;
  letter-spacing: 0.08em;
  color: var(--sub);
}
.kl-plane-grid {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 10px;
  min-width: 0;
}
.kl-plane-card {
  text-align: left;
  background: var(--paper);
  border: 1px solid var(--line);
  border-radius: 8px;
  padding: 12px;
  display: flex;
  flex-direction: column;
  gap: 6px;
  min-width: 0;
  color: var(--text);
  transition: border-color 120ms ease, background-color 120ms ease;
}
.kl-plane-card:hover {
  border-color: var(--accent);
}
.kl-plane-card[aria-pressed="true"] {
  background: var(--tint);
  border-color: var(--accent);
  box-shadow: inset 0 0 0 1px var(--accent);
}
.kl-plane-title {
  font-size: 0.88rem;
  font-weight: 700;
  line-height: 1.3;
  overflow-wrap: anywhere;
}
.kl-plane-desc {
  font-size: 0.8rem;
  color: var(--sub);
  line-height: 1.4;
}
.kl-plane-count {
  margin-top: auto;
  font-size: 0.75rem;
  font-weight: 600;
  color: var(--accent);
}
.kl-tablist {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  border-bottom: 1px solid var(--line);
  padding-bottom: 10px;
}
.kl-tab {
  padding: 8px 14px;
  border-radius: 6px;
  border: 1px solid var(--line);
  background: var(--paper);
  color: var(--text);
  font-size: 0.88rem;
  font-weight: 600;
}
.kl-tab[aria-selected="true"] {
  background: var(--accent);
  border-color: var(--accent);
  color: #fff;
}
.kl-filters {
  display: flex;
  flex-direction: column;
  gap: 10px;
  min-width: 0;
}
.kl-filter-row {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  align-items: center;
  min-width: 0;
}
.kl-pill {
  padding: 6px 11px;
  border-radius: 999px;
  border: 1px solid var(--line);
  background: var(--paper);
  color: var(--text);
  font-size: 0.8rem;
  font-weight: 500;
  max-width: 100%;
  text-align: left;
  overflow-wrap: anywhere;
}
.kl-pill[aria-pressed="true"] {
  background: var(--tint);
  border-color: var(--accent);
  color: var(--accent);
  font-weight: 700;
}
.kl-input,
.kl-select {
  border: 1px solid var(--line);
  border-radius: 6px;
  background: var(--paper);
  color: var(--text);
  padding: 8px 11px;
  font-size: 0.88rem;
  min-width: 0;
  max-width: 100%;
}
.kl-input {
  flex: 1 1 220px;
}
.kl-select {
  flex: 0 1 240px;
}
.kl-split {
  display: grid;
  grid-template-columns: minmax(260px, 340px) minmax(0, 1fr);
  gap: 16px;
  align-items: start;
  min-width: 0;
}
.kl-list {
  display: flex;
  flex-direction: column;
  gap: 8px;
  max-height: 760px;
  overflow-y: auto;
  padding-right: 4px;
  min-width: 0;
}
.kl-list-item {
  width: 100%;
  text-align: left;
  background: var(--paper);
  border: 1px solid var(--line);
  border-radius: 8px;
  padding: 12px;
  display: flex;
  flex-direction: column;
  gap: 6px;
  min-width: 0;
  color: var(--text);
}
.kl-list-item:hover {
  border-color: var(--accent);
}
.kl-list-item[aria-current="true"] {
  background: var(--tint);
  border-color: var(--accent);
  box-shadow: inset 3px 0 0 var(--accent);
}
.kl-list-course {
  font-size: 0.74rem;
  font-weight: 600;
  color: var(--sub);
}
.kl-list-title {
  font-size: 0.88rem;
  font-weight: 650;
  line-height: 1.35;
  overflow-wrap: anywhere;
}
.kl-reader {
  display: flex;
  flex-direction: column;
  gap: 14px;
  min-width: 0;
}
.kl-reader-title {
  margin: 0;
  font-size: 1.2rem;
  line-height: 1.3;
  overflow-wrap: anywhere;
}
.kl-layer-tabs {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
  border-bottom: 1px solid var(--line);
  padding-bottom: 10px;
}
.kl-layer-tab {
  padding: 6px 11px;
  border-radius: 6px;
  border: 1px solid var(--line);
  background: var(--bg);
  color: var(--text);
  font-size: 0.82rem;
  font-weight: 600;
}
.kl-layer-tab[aria-selected="true"] {
  background: var(--tint);
  border-color: var(--accent);
  color: var(--accent);
}
.kl-block {
  background: var(--bg);
  border: 1px solid var(--line);
  border-radius: 8px;
  padding: 13px 14px;
  display: flex;
  flex-direction: column;
  gap: 6px;
  min-width: 0;
}
.kl-block h3,
.kl-block h4 {
  margin: 0;
  font-size: 0.82rem;
  text-transform: uppercase;
  letter-spacing: 0.06em;
  color: var(--sub);
}
.kl-block p {
  margin: 0;
  font-size: 0.93rem;
  line-height: 1.55;
  overflow-wrap: anywhere;
}
.kl-word-chip {
  display: inline-block;
  padding: 3px 9px;
  border-radius: 999px;
  background: var(--tint);
  border: 1px solid var(--line);
  font-size: 0.8rem;
  font-weight: 600;
  color: var(--text);
}
.kl-rubric-grid {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 10px;
  margin-top: 8px;
}
.kl-term-list {
  display: flex;
  flex-direction: column;
  gap: 10px;
}
.kl-term-card {
  background: var(--paper);
  border: 1px solid var(--line);
  border-radius: 6px;
  padding: 10px 12px;
  min-width: 0;
}
.kl-term-name {
  font-weight: 700;
  font-size: 0.92rem;
  color: var(--accent);
  overflow-wrap: anywhere;
}
.kl-rung-list {
  display: flex;
  flex-direction: column;
  gap: 10px;
}
.kl-labs-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(min(100%, 330px), 1fr));
  gap: 14px;
  min-width: 0;
}
.kl-lab-card {
  background: var(--paper);
  border: 1px solid var(--line);
  border-radius: 10px;
  padding: 15px;
  display: flex;
  flex-direction: column;
  gap: 10px;
  min-width: 0;
}
.kl-lab-card h3 {
  margin: 0;
  font-size: 0.98rem;
  line-height: 1.35;
  overflow-wrap: anywhere;
}
.kl-metrics-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 8px;
  min-width: 0;
}
.kl-metric-cell {
  background: var(--bg);
  border: 1px solid var(--line);
  border-radius: 6px;
  padding: 7px 9px;
  min-width: 0;
}
.kl-metric-k {
  font-size: 0.72rem;
  color: var(--sub);
  text-transform: capitalize;
  overflow-wrap: anywhere;
}
.kl-metric-v {
  font-size: 0.9rem;
  font-weight: 700;
  font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
  overflow-wrap: anywhere;
}
.kl-laws-grid {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 14px;
  min-width: 0;
}
.kl-law-col {
  background: var(--paper);
  border: 1px solid var(--line);
  border-radius: 10px;
  padding: 15px;
  display: flex;
  flex-direction: column;
  gap: 10px;
  min-width: 0;
}
.kl-law-col h2 {
  margin: 0;
  font-size: 1rem;
  line-height: 1.3;
}
.kl-law-item {
  background: var(--bg);
  border: 1px solid var(--line);
  border-radius: 7px;
  padding: 10px 12px;
  min-width: 0;
}
.kl-law-item strong {
  display: block;
  font-size: 0.88rem;
  margin-bottom: 4px;
  overflow-wrap: anywhere;
}
.kl-law-item p {
  margin: 0;
  font-size: 0.83rem;
  line-height: 1.45;
  color: var(--sub);
  overflow-wrap: anywhere;
}
.kl-course-grid {
  display: grid;
  grid-template-columns: repeat(5, minmax(0, 1fr));
  gap: 10px;
  min-width: 0;
}
.kl-course-card {
  text-align: left;
  background: var(--paper);
  border: 1px solid var(--line);
  border-radius: 10px;
  overflow: hidden;
  padding: 0;
  display: flex;
  flex-direction: column;
  min-width: 0;
  color: var(--text);
  transition: border-color 120ms ease, background-color 120ms ease;
}
.kl-course-card:hover {
  border-color: var(--accent);
}
.kl-course-card[aria-pressed="true"] {
  background: var(--tint);
  border-color: var(--accent);
  box-shadow: inset 0 0 0 1px var(--accent);
}
.kl-course-art {
  aspect-ratio: 16 / 10;
  width: 100%;
  overflow: hidden;
  background: var(--espresso, #2A211C);
  border-bottom: 1px solid var(--line);
}
.kl-course-art img {
  width: 100%;
  height: 100%;
  object-fit: cover;
  display: block;
}
.kl-course-body {
  padding: 10px 11px 11px;
  display: flex;
  flex-direction: column;
  gap: 4px;
  flex: 1;
  min-width: 0;
}
.kl-course-term {
  font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
  font-size: 0.7rem;
  font-weight: 700;
  text-transform: uppercase;
  letter-spacing: 0.05em;
  color: var(--accent);
}
.kl-course-name {
  font-size: 0.84rem;
  font-weight: 700;
  line-height: 1.28;
  color: var(--text);
  overflow-wrap: anywhere;
}
.kl-course-focus {
  font-size: 0.75rem;
  color: var(--sub);
  line-height: 1.38;
}
.kl-course-counts {
  margin-top: auto;
  padding-top: 4px;
  font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
  font-size: 0.72rem;
  font-weight: 600;
  color: var(--accent);
}
@media (max-width: 1100px) {
  .kl-course-grid {
    grid-template-columns: repeat(3, minmax(0, 1fr));
  }
}
@media (max-width: 960px) {
  .kl-plane-grid {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
  .kl-course-grid {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
  .kl-laws-grid {
    grid-template-columns: 1fr;
  }
  .kl-rubric-grid {
    grid-template-columns: 1fr;
  }
}
@media (max-width: 820px) {
  .kl-split {
    grid-template-columns: 1fr;
  }
  .kl-list {
    max-height: 340px;
  }
}
@media (max-width: 600px) {
  .kl-main {
    padding: 14px 12px 40px;
  }
  .kl-plane-grid,
  .kl-course-grid {
    grid-template-columns: 1fr;
  }
  .kl-metrics-grid {
    grid-template-columns: 1fr;
  }
}
`;

export function KnowledgeLibrary() {
  const initialParams = useMemo(() => new URLSearchParams(window.location.search), []);
  const [studioTab, setStudioTab] = useState<StudioTab>(() => {
    const raw = initialParams.get("tab");
    if (
      raw === "briefs" ||
      raw === "labs" ||
      raw === "laws" ||
      raw === "atlas" ||
      raw === "playground" ||
      raw === "mastery" ||
      raw === "sota" ||
      raw === "cmu" ||
      raw === "whitepaper" ||
      raw === "deck" ||
      raw === "landscape"
    ) {
      return raw;
    }
    return "briefs";
  });
  const [selectedPlane, setSelectedPlane] = useState<string>("all");
  const [selectedCourse, setSelectedCourse] = useState<string>("all");
  const [selectedLimit, setSelectedLimit] = useState<string>(() => {
    const raw = initialParams.get("limit");
    if (raw && (FUNDAMENTAL_LIMITS as readonly string[]).includes(raw)) {
      return raw;
    }
    return "all";
  });
  const [searchQuery, setSearchQuery] = useState<string>("");
  const [activePacketId, setActivePacketId] = useState<string>(() => {
    const concept = initialParams.get("concept");
    if (concept) {
      const match = knowledgeIndex.packets.find(
        (p) => p.slug === concept || p.id === concept,
      );
      if (match) return match.id;
    }
    return knowledgeIndex.packets[0]?.id ?? "";
  });
  const [conceptLayer, setConceptLayer] = useState<ConceptLayerTab>("layer1");
  const [rubricRevealed, setRubricRevealed] = useState<boolean>(false);
  const [labCourseFilter, setLabCourseFilter] = useState<string>("all");

  const planeCounts = useMemo(() => {
    const counts: Record<string, number> = {};
    for (const plane of PLANES) {
      counts[plane.id] = knowledgeIndex.packets.filter((p) =>
        p.plane.startsWith(plane.id)
      ).length;
    }
    return counts;
  }, []);

  const filteredPackets = useMemo(() => {
    const q = searchQuery.trim().toLowerCase();
    return knowledgeIndex.packets.filter((p) => {
      if (selectedPlane !== "all" && !p.plane.startsWith(selectedPlane)) {
        return false;
      }
      if (selectedCourse !== "all" && p.course !== selectedCourse) {
        return false;
      }
      if (selectedLimit !== "all" && p.fundamental_limit !== selectedLimit) {
        return false;
      }
      if (q) {
        const haystack = [
          p.title,
          p.course_name,
          p.fundamental_limit,
          p.plane,
          p.layer_1.question,
          p.layer_1.plain_answer,
          p.layer_1.everyday_words.join(" "),
          p.why_ladder.what_changed,
          p.why_ladder.simple_picture,
          p.layer_3.precise_terms.map((t) => `${t.term} ${t.plain_anchor}`).join(" "),
        ]
          .join(" ")
          .toLowerCase();
        if (!haystack.includes(q)) return false;
      }
      return true;
    });
  }, [selectedPlane, selectedCourse, selectedLimit, searchQuery]);

  const activePacket = useMemo(() => {
    const found = filteredPackets.find((p) => p.id === activePacketId);
    return found ?? filteredPackets[0] ?? null;
  }, [filteredPackets, activePacketId]);

  const filteredLabs = useMemo(() => {
    if (labCourseFilter === "all") return knowledgeIndex.labs;
    return knowledgeIndex.labs.filter((lab) => lab.course === labCourseFilter);
  }, [labCourseFilter]);

  const durableLawsData = useMemo(() => {
    const src = knowledgeIndex.durable_laws;
    return {
      durable_law:
        src?.durable_law?.length > 0 ? src.durable_law : FALLBACK_DURABLE_LAWS.durable_law,
      active_systems_moat:
        src?.active_systems_moat?.length > 0
          ? src.active_systems_moat
          : FALLBACK_DURABLE_LAWS.active_systems_moat,
      temporary_harness_patch:
        src?.temporary_harness_patch?.length > 0
          ? src.temporary_harness_patch
          : FALLBACK_DURABLE_LAWS.temporary_harness_patch,
    };
  }, []);

  const handleSelectPacket = (id: string) => {
    setActivePacketId(id);
    setRubricRevealed(false);
  };

  const parsedLayer2 = activePacket
    ? parseFamiliarSituation(
        activePacket.layer_2.familiar_situation,
        activePacket.layer_2.what_analogy_does_not_preserve
      )
    : null;

  return (
    <div className="kl-studio">
      <style>{STUDIO_STYLES}</style>
      <header className="control-header">
        <a className="brand" href="/">
          ∷ Agent OS
        </a>
        <span className="header-divider">/</span>
        <span>Knowledge Library</span>
        <a className="governance-link" href="/workspace">
          Workspace
        </a>
        <a className="governance-link" href="/workspace/governance">
          Governance
        </a>
      </header>

      <main className="kl-main">
        {/* Hero Summary Card */}
        <section className="kl-card kl-hero" aria-label="Knowledge Library Summary">
          <div className="kl-hero-top">
            <div>
              <h1>First-Principles Agent Engineering Library</h1>
              <p className="kl-hero-summary">
                {knowledgeIndex.courses.length} Courses · {knowledgeIndex.total_packets} Validated
                Plain-Language Briefs · {knowledgeIndex.total_labs} Zero-GPU Labs
              </p>
              <p className="kl-hero-sub">
                Source-backed plain-language briefs, 5-step causal explanations, and browser-ready
                verification labs distilled from five university and industry courses (CMU 11-768,
                Stanford CS146S / CS329A / CS329Z, and Google Cloud Advent of Agents)—organized
                across the four operating layers of a reliable AI agent system.
              </p>
            </div>
            <div className="kl-tag-row">
              <StatusTag kind="proposal">
                draft_awaiting_meaning_review · claims_allowed: false
              </StatusTag>
              <StatusTag kind="illustrative">{knowledgeIndex.evidence_class}</StatusTag>
              <StatusTag kind="reading">
                external_m5_acceptance: {knowledgeIndex.external_m5_acceptance}
              </StatusTag>
            </div>
          </div>
          <div className="kl-mono">
            schema: {knowledgeIndex.schema_version} · index_sha256:{" "}
            {knowledgeIndex.index_sha256.slice(0, 16)}…
          </div>
        </section>

        {/* Zero-Assumption Orientation Bar */}
        <section
          className="kl-orient"
          aria-label="New Here? How to Read This Library (No AI Background Needed)"
        >
          <p className="kl-orient-title">
            New Here? How to Read This Library (No AI Background Needed)
          </p>
          <ul className="kl-orient-list">
            <li>
              <strong>Plain-Language Briefs:</strong> Short concept guides that explain every idea
              in everyday words, real-world analogies, and a 5-step &ldquo;Why?&rdquo; chain before
              introducing technical terms.
            </li>
            <li>
              <strong>16-Slide Deck &amp; Whitepaper:</strong> A complete visual story and written
              guide showing how AI helpers evolve from fragile chat prompts into checked,
              trustworthy software systems.
            </li>
            <li>
              <strong>Interactive Simulators:</strong> Hands-on browser experiments (no special
              hardware required) where you adjust sliders and watch why AI helpers succeed or break
              in real time.
            </li>
          </ul>
        </section>

        {/* 5-Course Bespoke 2.5D Coffee-Cream Visual Atlas */}
        <section className="kl-plane-strip" aria-label="Five-Course Bespoke Visual Atlas">
          <div className="kl-plane-header">
            <span className="kl-section-label">5-Course Bespoke Visual Atlas</span>
            <Button
              variant={selectedCourse === "all" ? "primary" : "secondary"}
              size="sm"
              onClick={() => setSelectedCourse("all")}
            >
              All {knowledgeIndex.courses.length} Courses ({knowledgeIndex.total_packets})
            </Button>
          </div>
          <div className="kl-course-grid">
            {knowledgeIndex.courses.map((course) => {
              const active = selectedCourse === course.slug;
              const art = COURSE_ARTWORK_BY_SLUG[course.slug];
              return (
                <button
                  key={course.slug}
                  type="button"
                  className="kl-course-card"
                  aria-pressed={active}
                  onClick={() => {
                    setSelectedCourse(active ? "all" : course.slug);
                    setStudioTab("briefs");
                  }}
                >
                  {art && (
                    <div className="kl-course-art">
                      <img src={art.src} alt={art.alt} loading="lazy" />
                    </div>
                  )}
                  <div className="kl-course-body">
                    <span className="kl-course-term">{course.term}</span>
                    <span className="kl-course-name">{course.name}</span>
                    <span className="kl-course-focus">
                      {COURSE_PLAIN_FOCUS[course.slug] ?? plainizeCopy(course.plane_focus)}
                    </span>
                    <span className="kl-course-counts">
                      {course.packet_count} briefs · {course.lab_count} labs
                    </span>
                  </div>
                </button>
              );
            })}
          </div>
        </section>

        {/* Interactive 4-Plane Architecture Strip */}
        <section className="kl-plane-strip" aria-label="Four-Plane Architecture Filter">
          <div className="kl-plane-header">
            <span className="kl-section-label">Four-Plane Architecture Filter</span>
            <Button
              variant={selectedPlane === "all" ? "primary" : "secondary"}
              size="sm"
              onClick={() => setSelectedPlane("all")}
            >
              All Planes ({knowledgeIndex.total_packets})
            </Button>
          </div>
          <div className="kl-plane-grid">
            {PLANES.map((plane) => {
              const active = selectedPlane === plane.id;
              return (
                <button
                  key={plane.id}
                  type="button"
                  className="kl-plane-card"
                  aria-pressed={active}
                  onClick={() => {
                    setSelectedPlane(active ? "all" : plane.id);
                    setStudioTab("briefs");
                  }}
                >
                  <span className="kl-plane-title">{plane.label}</span>
                  <span className="kl-plane-desc">{plane.summary}</span>
                  <span className="kl-plane-count">{planeCounts[plane.id] ?? 0} briefs</span>
                </button>
              );
            })}
          </div>
        </section>

        {/* Studio Section Tabs */}
        <div
          className="kl-tablist"
          role="tablist"
          aria-label="Knowledge Studio Views"
        >
          <button
            type="button"
            role="tab"
            id="tab-briefs"
            aria-selected={studioTab === "briefs"}
            aria-controls="panel-briefs"
            className="kl-tab"
            onClick={() => setStudioTab("briefs")}
          >
            Plain-Language Briefs ({knowledgeIndex.total_packets})
          </button>
          <button
            type="button"
            role="tab"
            id="tab-labs"
            aria-selected={studioTab === "labs"}
            aria-controls="panel-labs"
            className="kl-tab"
            onClick={() => setStudioTab("labs")}
          >
            Zero-GPU Labs ({knowledgeIndex.total_labs})
          </button>
          <button
            type="button"
            role="tab"
            id="tab-laws"
            aria-selected={studioTab === "laws"}
            aria-controls="panel-laws"
            className="kl-tab"
            onClick={() => setStudioTab("laws")}
          >
            Durable Laws vs. Hacks
          </button>
          <button
            type="button"
            role="tab"
            id="tab-atlas"
            aria-selected={studioTab === "atlas"}
            aria-controls="panel-atlas"
            className="kl-tab"
            onClick={() => setStudioTab("atlas")}
          >
            Constellation &amp; 3-Lens Atlas (95)
          </button>
          <button
            type="button"
            role="tab"
            id="tab-playground"
            aria-selected={studioTab === "playground"}
            aria-controls="panel-playground"
            className="kl-tab"
            onClick={() => setStudioTab("playground")}
          >
            Interactive Lab Playground (10)
          </button>
          <button
            type="button"
            role="tab"
            id="tab-mastery"
            aria-selected={studioTab === "mastery"}
            aria-controls="panel-mastery"
            className="kl-tab"
            onClick={() => setStudioTab("mastery")}
          >
            Active Mastery Studio
          </button>
          <button
            type="button"
            role="tab"
            id="tab-sota"
            aria-selected={studioTab === "sota"}
            aria-controls="panel-sota"
            className="kl-tab"
            onClick={() => setStudioTab("sota")}
          >
            SOTA Research Map (9 Pillars)
          </button>
          <button
            type="button"
            role="tab"
            id="tab-cmu"
            aria-selected={studioTab === "cmu"}
            aria-controls="panel-cmu"
            className="kl-tab"
            onClick={() => setStudioTab("cmu")}
          >
            CMU 11-768 Hub (23 Lectures · 4 Assignments)
          </button>
          <button
            type="button"
            role="tab"
            id="tab-whitepaper"
            aria-selected={studioTab === "whitepaper"}
            aria-controls="panel-whitepaper"
            className="kl-tab"
            onClick={() => setStudioTab("whitepaper")}
          >
            Whitepaper &amp; 2.5D Visuals
          </button>
          <button
            type="button"
            role="tab"
            id="tab-deck"
            aria-selected={studioTab === "deck"}
            aria-controls="panel-deck"
            className="kl-tab"
            onClick={() => setStudioTab("deck")}
          >
            Conference Deck (16 Slides)
          </button>
          <button
            type="button"
            role="tab"
            id="tab-landscape"
            aria-selected={studioTab === "landscape"}
            aria-controls="panel-landscape"
            className="kl-tab"
            onClick={() => setStudioTab("landscape")}
          >
            Startups &amp; Patents
          </button>
        </div>

        {/* MML Briefs View */}
        {studioTab === "briefs" && (
          <section
            id="panel-briefs"
            role="tabpanel"
            aria-labelledby="tab-briefs"
            className="kl-filters"
          >
            <div className="kl-card kl-filters">
              <div className="kl-filter-row" role="group" aria-label="Course Filter">
                <button
                  type="button"
                  className="kl-pill"
                  aria-pressed={selectedCourse === "all"}
                  onClick={() => setSelectedCourse("all")}
                >
                  All {knowledgeIndex.courses.length} Courses ({knowledgeIndex.total_packets})
                </button>
                {knowledgeIndex.courses.map((course) => (
                  <button
                    key={course.slug}
                    type="button"
                    className="kl-pill"
                    aria-pressed={selectedCourse === course.slug}
                    onClick={() => setSelectedCourse(course.slug)}
                  >
                    {course.name} ({course.packet_count})
                  </button>
                ))}
              </div>

              <div className="kl-filter-row">
                <input
                  type="search"
                  className="kl-input"
                  aria-label="Search concepts"
                  placeholder="Search concepts, everyday words, formal terms, or mechanisms…"
                  value={searchQuery}
                  onChange={(e) => setSearchQuery(e.target.value)}
                />
                <select
                  className="kl-select"
                  aria-label="Fundamental Limit Filter"
                  value={selectedLimit}
                  onChange={(e) => setSelectedLimit(e.target.value)}
                >
                  <option value="all">All 6 Fundamental Limits</option>
                  {FUNDAMENTAL_LIMITS.map((limit) => (
                    <option key={limit} value={limit}>
                      {formatLimitLabel(limit)}
                    </option>
                  ))}
                </select>
                {(selectedPlane !== "all" ||
                  selectedCourse !== "all" ||
                  selectedLimit !== "all" ||
                  searchQuery.trim() !== "") && (
                  <Button
                    variant="quiet"
                    size="sm"
                    onClick={() => {
                      setSelectedPlane("all");
                      setSelectedCourse("all");
                      setSelectedLimit("all");
                      setSearchQuery("");
                    }}
                  >
                    Reset filters
                  </Button>
                )}
              </div>
            </div>

            {filteredPackets.length === 0 ? (
              <div className="kl-card">
                <p style={{ margin: 0, color: "var(--sub)" }}>
                  No concept briefs match the current filter combination. Clear filters to view
                  all {knowledgeIndex.total_packets} plain-language briefs.
                </p>
              </div>
            ) : (
              <div className="kl-split">
                <div className="kl-list" aria-label="Matching Concept Briefs">
                  <div className="kl-section-label">
                    Showing {filteredPackets.length} of {knowledgeIndex.total_packets} briefs
                  </div>
                  {filteredPackets.map((packet) => {
                    const isSelected = activePacket?.id === packet.id;
                    return (
                      <button
                        key={packet.id}
                        type="button"
                        className="kl-list-item"
                        aria-current={isSelected ? "true" : undefined}
                        onClick={() => handleSelectPacket(packet.id)}
                      >
                        <span className="kl-list-course">{packet.course_name}</span>
                        <span className="kl-list-title">{packet.title}</span>
                        <div className="kl-tag-row">
                          <StatusTag kind={LIMIT_TAG_KIND[packet.fundamental_limit] ?? "reading"}>
                            {formatLimitLabel(packet.fundamental_limit)}
                          </StatusTag>
                          <span className="kl-mono">{packet.plane}</span>
                        </div>
                      </button>
                    );
                  })}
                </div>

                {activePacket && (
                  <article className="kl-card kl-reader" aria-label="Active Concept Reader">
                    <div className="kl-tag-row">
                      <StatusTag kind={LIMIT_TAG_KIND[activePacket.fundamental_limit] ?? "reading"}>
                        {activePacket.fundamental_limit}
                      </StatusTag>
                      <StatusTag kind="public">{activePacket.plane}</StatusTag>
                      <StatusTag kind="proposal">
                        {activePacket.review_status} · claims_allowed:{" "}
                        {String(activePacket.claims_allowed)}
                      </StatusTag>
                    </div>
                    <h2 className="kl-reader-title">{activePacket.title}</h2>
                    <div className="kl-mono">
                      {activePacket.course_name} · id: {activePacket.id}
                    </div>

                    <div
                      className="kl-layer-tabs"
                      role="tablist"
                      aria-label="Concept Explanation Layers"
                    >
                      <button
                        type="button"
                        role="tab"
                        aria-selected={conceptLayer === "layer1"}
                        className="kl-layer-tab"
                        onClick={() => setConceptLayer("layer1")}
                      >
                        Layer 1: Plain Words
                      </button>
                      <button
                        type="button"
                        role="tab"
                        aria-selected={conceptLayer === "layer2"}
                        className="kl-layer-tab"
                        onClick={() => setConceptLayer("layer2")}
                      >
                        Layer 2: Analogy & Transfer Quiz
                      </button>
                      <button
                        type="button"
                        role="tab"
                        aria-selected={conceptLayer === "layer3"}
                        className="kl-layer-tab"
                        onClick={() => setConceptLayer("layer3")}
                      >
                        Layer 3: Formal Terms & Proof
                      </button>
                      <button
                        type="button"
                        role="tab"
                        aria-selected={conceptLayer === "whyladder"}
                        className="kl-layer-tab"
                        onClick={() => setConceptLayer("whyladder")}
                      >
                        5-Rung Why-Ladder
                      </button>
                    </div>

                    {conceptLayer === "layer1" && (
                      <div className="kl-rung-list">
                        <ConceptDiagram
                          title={activePacket.title}
                          fundamentalLimit={activePacket.fundamental_limit}
                          everydayWords={activePacket.layer_1.everyday_words}
                          whatChanged={activePacket.why_ladder.what_changed}
                          simplePicture={activePacket.why_ladder.simple_picture}
                          answerChangingCondition={
                            activePacket.layer_1.answer_changing_condition
                          }
                        />
                        <div className="kl-block">
                          <h3>Everyday Puzzle</h3>
                          <p>{activePacket.layer_1.question || activePacket.title}</p>
                        </div>
                        <div className="kl-block">
                          <h3>Declared Everyday Words</h3>
                          <div className="kl-tag-row">
                            {activePacket.layer_1.everyday_words.map((word) => (
                              <span key={word} className="kl-word-chip">
                                {word}
                              </span>
                            ))}
                          </div>
                        </div>
                        <div className="kl-block">
                          <h3>Plain-Language Answer</h3>
                          <p>{activePacket.layer_1.plain_answer}</p>
                        </div>
                        {activePacket.layer_1.answer_changing_condition && (
                          <div className="kl-block">
                            <h3>Answer-Changing Condition</h3>
                            <p>{activePacket.layer_1.answer_changing_condition}</p>
                          </div>
                        )}
                      </div>
                    )}

                    {conceptLayer === "layer2" && parsedLayer2 && (
                      <div className="kl-rung-list">
                        <div className="kl-block">
                          <h3>Familiar Situation</h3>
                          <p>{parsedLayer2.analogy || "Not recorded in packet."}</p>
                        </div>
                        <div className="kl-block">
                          <h3>What the Analogy Does Not Preserve</h3>
                          <p>
                            {parsedLayer2.doesNotPreserve ||
                              "See Layer 3 scope limits for boundary conditions."}
                          </p>
                        </div>
                        {activePacket.layer_2.transfer_prompt && (
                          <div className="kl-block">
                            <h3>Transfer Puzzle</h3>
                            <p>{activePacket.layer_2.transfer_prompt}</p>
                          </div>
                        )}
                        <div className="kl-block">
                          <h3>Transfer Rubric Self-Check</h3>
                          <p>
                            Formulate your own diagnosis before inspecting the Strong / Partial /
                            Misconception rubric anchors.
                          </p>
                          <div style={{ marginTop: "6px" }}>
                            <Button
                              variant={rubricRevealed ? "secondary" : "primary"}
                              size="sm"
                              onClick={() => setRubricRevealed((prev) => !prev)}
                            >
                              {rubricRevealed ? "Hide Transfer Rubric" : "Reveal Transfer Rubric"}
                            </Button>
                          </div>
                          {rubricRevealed && (
                            <div className="kl-rubric-grid">
                              <div className="kl-term-card">
                                <div className="kl-term-name">Strong</div>
                                <p>{activePacket.layer_2.rubric.strong || "—"}</p>
                              </div>
                              <div className="kl-term-card">
                                <div className="kl-term-name">Partial</div>
                                <p>{activePacket.layer_2.rubric.partial || "—"}</p>
                              </div>
                              <div className="kl-term-card">
                                <div className="kl-term-name">Misconception</div>
                                <p>{activePacket.layer_2.rubric.misconception || "—"}</p>
                              </div>
                            </div>
                          )}
                        </div>
                      </div>
                    )}

                    {conceptLayer === "layer3" && (
                      <div className="kl-rung-list">
                        <div className="kl-block">
                          <h3>Formal Terms Anchored to Plain Words</h3>
                          <div className="kl-term-list">
                            {activePacket.layer_3.precise_terms.map((t) => (
                              <div key={t.term} className="kl-term-card">
                                <div className="kl-term-name">{t.term}</div>
                                <p>{t.plain_anchor}</p>
                                {t.role && (
                                  <p className="kl-mono" style={{ marginTop: "4px" }}>
                                    Role: {t.role}
                                  </p>
                                )}
                              </div>
                            ))}
                          </div>
                        </div>
                        {activePacket.layer_3.scope_limits && (
                          <div className="kl-block">
                            <h3>Evidence Boundaries & Scope Limits</h3>
                            <p>{activePacket.layer_3.scope_limits}</p>
                          </div>
                        )}
                        <div className="kl-block">
                          <h3>Pinned Source Provenance</h3>
                          <p className="kl-mono">
                            source_sha256:{" "}
                            {activePacket.source_sha256 || "not_pinned_in_export"}
                          </p>
                          <p className="kl-mono">
                            review_status: {activePacket.review_status} · claims_allowed:{" "}
                            {String(activePacket.claims_allowed)}
                          </p>
                        </div>
                      </div>
                    )}

                    {conceptLayer === "whyladder" && (
                      <DeepWhyStaircase
                        title={activePacket.title}
                        fundamentalLimit={activePacket.fundamental_limit}
                        plainAnswer={activePacket.layer_1.plain_answer}
                        sourceSha256={activePacket.source_sha256}
                        whyLadder={activePacket.why_ladder}
                      />
                    )}
                  </article>
                )}
              </div>
            )}
          </section>
        )}

        {/* Zero-GPU Labs View */}
        {studioTab === "labs" && (
          <section
            id="panel-labs"
            role="tabpanel"
            aria-labelledby="tab-labs"
            className="kl-filters"
          >
            <div className="kl-card kl-filter-row" role="group" aria-label="Lab Course Filter">
              <button
                type="button"
                className="kl-pill"
                aria-pressed={labCourseFilter === "all"}
                onClick={() => setLabCourseFilter("all")}
              >
                All Labs ({knowledgeIndex.total_labs})
              </button>
              {knowledgeIndex.courses
                .filter((c) => c.lab_count > 0)
                .map((course) => (
                  <button
                    key={course.slug}
                    type="button"
                    className="kl-pill"
                    aria-pressed={labCourseFilter === course.slug}
                    onClick={() => setLabCourseFilter(course.slug)}
                  >
                    {course.name} ({course.lab_count})
                  </button>
                ))}
            </div>

            <div className="kl-labs-grid">
              {filteredLabs.map((lab) => {
                const metricEntries = Object.entries(lab.metrics || {}).slice(0, 6);
                return (
                  <article key={`${lab.course}-${lab.lab_id}`} className="kl-lab-card">
                    <div className="kl-tag-row">
                      <StatusTag kind={LIMIT_TAG_KIND[lab.fundamental_limit] ?? "reading"}>
                        {lab.fundamental_limit}
                      </StatusTag>
                      <span className="kl-mono">{lab.lab_id}</span>
                    </div>
                    <h3>{plainizeCopy(lab.topic)}</h3>
                    <div className="kl-mono">{lab.course_name}</div>
                    <p style={{ margin: 0, fontSize: "0.88rem", lineHeight: 1.5 }}>
                      {plainizeCopy(lab.takeaway)}
                    </p>
                    {metricEntries.length > 0 && (
                      <div className="kl-metrics-grid">
                        {metricEntries.map(([k, v]) => (
                          <div key={k} className="kl-metric-cell">
                            <div className="kl-metric-k">{formatMetricKey(k)}</div>
                            <div className="kl-metric-v">{formatMetricValue(k, v)}</div>
                          </div>
                        ))}
                      </div>
                    )}
                  </article>
                );
              })}
            </div>
          </section>
        )}

        {/* Durable Laws vs. Hacks View */}
        {studioTab === "laws" && (
          <section
            id="panel-laws"
            role="tabpanel"
            aria-labelledby="tab-laws"
            className="kl-laws-grid"
            aria-label="Durable Laws versus Temporary Harness Patches"
          >
            <div className="kl-law-col">
              <div className="kl-tag-row">
                <StatusTag kind="public">Survives Every Model Generation</StatusTag>
              </div>
              <h2>Durable Laws ({durableLawsData.durable_law.length})</h2>
              {durableLawsData.durable_law.map((item) => (
                <div key={item.title} className="kl-law-item">
                  <strong>{plainizeCopy(item.title)}</strong>
                  <p>{plainizeCopy(item.detail)}</p>
                </div>
              ))}
            </div>

            <div className="kl-law-col">
              <div className="kl-tag-row">
                <StatusTag kind="company">2026–2028 Compounding Moat</StatusTag>
              </div>
              <h2>Active Systems Moats ({durableLawsData.active_systems_moat.length})</h2>
              {durableLawsData.active_systems_moat.map((item) => (
                <div key={item.title} className="kl-law-item">
                  <strong>{plainizeCopy(item.title)}</strong>
                  <p>{plainizeCopy(item.detail)}</p>
                </div>
              ))}
            </div>

            <div className="kl-law-col">
              <div className="kl-tag-row">
                <StatusTag kind="proposal">Prune on Model Upgrade</StatusTag>
              </div>
              <h2>
                Temporary Harness Patches ({durableLawsData.temporary_harness_patch.length})
              </h2>
              {durableLawsData.temporary_harness_patch.map((item) => (
                <div key={item.title} className="kl-law-item">
                  <strong>{plainizeCopy(item.title)}</strong>
                  <p>{plainizeCopy(item.detail)}</p>
                </div>
              ))}
            </div>
          </section>
        )}

        {/* Wave 1: Constellation & 3-Lens Frontier Atlas */}
        {studioTab === "atlas" && (
          <section id="panel-atlas" role="tabpanel" aria-labelledby="tab-atlas">
            <Suspense fallback={<div className="kl-card">Loading Constellation &amp; 3-Lens Atlas…</div>}>
              <ConstellationAtlas />
            </Suspense>
          </section>
        )}

        {/* Wave 2: Interactive Zero-GPU Lab Playground */}
        {studioTab === "playground" && (
          <section id="panel-playground" role="tabpanel" aria-labelledby="tab-playground">
            <Suspense fallback={<div className="kl-card">Loading Interactive Zero-GPU Lab Playground…</div>}>
              <ZeroGpuPlayground />
            </Suspense>
          </section>
        )}

        {/* Wave 3: Active Mastery & Transfer Quiz Studio */}
        {studioTab === "mastery" && (
          <section id="panel-mastery" role="tabpanel" aria-labelledby="tab-mastery">
            <Suspense fallback={<div className="kl-card">Loading Active Mastery Studio…</div>}>
              <MasteryWorkbench
                packets={knowledgeIndex.packets}
                courses={knowledgeIndex.courses}
                onSelectPacket={(packetId) => {
                  setActivePacketId(packetId);
                  setConceptLayer("layer2");
                  setStudioTab("briefs");
                }}
              />
            </Suspense>
          </section>
        )}

        {/* ADR-269 & ADR-276: 2026 SOTA Research Map (9 Pillars · 27 Subtopics) */}
        {studioTab === "sota" && (
          <section id="panel-sota" role="tabpanel" aria-labelledby="tab-sota">
            <Suspense fallback={<div className="kl-card">Loading 2026 SOTA Research Map…</div>}>
              <SotaResearchMap
                onJump={(tab, limit) => {
                  if (tab === "guide") {
                    window.location.href = "/guide";
                    return;
                  }
                  if (limit && (FUNDAMENTAL_LIMITS as readonly string[]).includes(limit)) {
                    setSelectedLimit(limit);
                  }
                  setStudioTab(tab);
                }}
              />
            </Suspense>
          </section>
        )}

        {/* ADR-276 & ADR-277: CMU 11-768 Assignments & All 23 Technical Lectures Hub */}
        {studioTab === "cmu" && (
          <section id="panel-cmu" role="tabpanel" aria-labelledby="tab-cmu">
            <Suspense fallback={<div className="kl-card">Loading CMU 11-768 Hub…</div>}>
              <CmuCurriculumHub
                curriculum={
                  knowledgeIndex.cmu_curriculum ?? { assignments: [], lectures: [] }
                }
                onOpenMmlBrief={(slug) => {
                  const found = knowledgeIndex.packets.find(
                    (p) => p.course === "cmu-11768" && p.slug === slug,
                  );
                  if (found) {
                    setSelectedCourse("cmu-11768");
                    setSelectedPlane("all");
                    setSelectedLimit("all");
                    setActivePacketId(found.id);
                    setConceptLayer("layer1");
                    setStudioTab("briefs");
                  }
                }}
                onJumpToSota={() => setStudioTab("sota")}
                onJumpToWhitepaper={() => setStudioTab("whitepaper")}
                onJumpToDeck={() => setStudioTab("deck")}
              />
            </Suspense>
          </section>
        )}

        {/* ADR-277: End-to-End Whitepaper, 2.5D Coffee-Cream Visuals & Interactive Charts */}
        {studioTab === "whitepaper" && (
          <section id="panel-whitepaper" role="tabpanel" aria-labelledby="tab-whitepaper">
            <Suspense fallback={<div className="kl-card">Loading Whitepaper &amp; Visuals Studio…</div>}>
              <WhitepaperStudio
                deck={
                  knowledgeIndex.conference_deck ?? {
                    title: "From Prompts to Proof-Carrying Agent Systems",
                    subtitle: "CMU 11-768 & 2026 Frontier",
                    total_slides: 0,
                    slides: [],
                  }
                }
                lectures={knowledgeIndex.cmu_curriculum?.lectures ?? []}
                onJumpToDeck={() => setStudioTab("deck")}
              />
            </Suspense>
          </section>
        )}

        {/* ADR-277: 16-Slide Conference Keynote Deck Presenter */}
        {studioTab === "deck" && (
          <section id="panel-deck" role="tabpanel" aria-labelledby="tab-deck">
            <Suspense fallback={<div className="kl-card">Loading 16-Slide Conference Deck…</div>}>
              <ConferenceDeckPresenter
                deck={
                  knowledgeIndex.conference_deck ?? {
                    title: "From Prompts to Proof-Carrying Agent Systems",
                    subtitle: "CMU 11-768 & 2026 Frontier",
                    total_slides: 0,
                    slides: [],
                  }
                }
                lecturesCount={(knowledgeIndex.cmu_curriculum?.lectures ?? []).length}
                lectures={knowledgeIndex.cmu_curriculum?.lectures ?? []}
                onJumpToWhitepaper={() => setStudioTab("whitepaper")}
              />
            </Suspense>
          </section>
        )}

        {/* ADR-288: Interactive Startup, Patent & Whitespace Explorer */}
        {studioTab === "landscape" && (
          <section id="panel-landscape" role="tabpanel" aria-labelledby="tab-landscape">
            <Suspense
              fallback={<div className="kl-card">Loading Startups, Patents &amp; Whitespace Explorer…</div>}
            >
              <StartupPatentLandscape />
            </Suspense>
          </section>
        )}
      </main>
    </div>
  );
}
