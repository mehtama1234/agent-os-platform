import { useEffect, useMemo, useState } from "react";
import { Button, ButtonRow } from "./signal-desk-ui/src/components/Button";
import { StatusTag, type StatusKind } from "./signal-desk-ui/src/components/Status";

/* ============================================================================
 * Types
 * ========================================================================== */

export type SlideVisualType =
  | "hero_25d"
  | "plane1_25d"
  | "plane2_25d"
  | "plane3_25d"
  | "plane4_25d"
  | "chart_kv_cache"
  | "chart_pass_k"
  | "chart_async_rl"
  | "chart_limits_matrix"
  | "five_whys_ladder"
  | "durable_laws_board"
  | string;

export interface ConferenceSlide {
  slide_number: number;
  act: string;
  kicker?: string;
  title: string;
  subtitle?: string;
  headline_thesis?: string;
  plain_english_takeaway?: string;
  deep_why_callout?: string;
  bullets?: string[];
  key_stat?: {
    label: string;
    value: string;
    source?: string;
  };
  key_metric?: {
    label: string;
    value: string;
    source?: string;
  };
  visual_type: SlideVisualType;
  illustration_url?: string | null;
  visual_caption?: string;
  speaker_notes?: string;
  fundamental_limit?: string;
  lecture_refs?: number[];
}

export interface WhitepaperSection {
  id: string;
  number?: string;
  title: string;
  summary?: string;
  body_paragraphs?: string[];
  key_takeaway?: string;
  plane?: string;
  fundamental_limit?: string;
  illustration_path?: string;
  illustration_caption?: string;
  chart_id?: "kv_cache" | "pass_k" | "async_rl" | "limits_matrix";
}

export interface ConferenceDeckData {
  schema_version?: string;
  title?: string;
  subtitle?: string;
  audience?: string;
  deck_title?: string;
  deck_subtitle?: string;
  course_code?: string;
  author?: string;
  date?: string;
  total_slides?: number;
  whitepaper_title?: string;
  whitepaper_abstract?: string;
  whitepaper_sections?: WhitepaperSection[];
  durable_laws?: Array<{
    number?: number;
    title: string;
    mechanism: string;
    limit: string;
  }>;
  slides: ConferenceSlide[];
}

export interface LectureSummaryItem {
  number: number;
  title: string;
  plane: string;
  fundamental_limit: string;
}

/* ============================================================================
 * Shared Domain Constants (Plain Language, Zero Clichés)
 * ========================================================================== */

interface LimitMeta {
  key: string;
  label: string;
  tagKind: StatusKind;
  plainRule: string;
  courseAnchor: string;
}

const PLAIN_ENGLISH_GLOSSARY: ReadonlyArray<{ term: string; definition: string }> = [
  {
    term: "AI Text Model",
    definition:
      "Software trained on vast amounts of text that predicts the next helpful words to answer questions or write code.",
  },
  {
    term: "Word Piece",
    definition:
      "A small chunk of text (usually a word or part of a word) that an AI model reads and counts when measuring length and cost.",
  },
  {
    term: "Context Window",
    definition:
      "The AI's active working memory—the maximum number of word pieces it can see at once during a task.",
  },
  {
    term: "Agent Loop",
    definition:
      "A cycle where an AI reads a goal, uses a tool (such as running a command), inspects the result, and repeats until done.",
  },
  {
    term: "Sandbox",
    definition:
      "An isolated, locked-down workspace where an AI can run code and tests safely without harming your real computer or data.",
  },
  {
    term: "Automated Checker",
    definition:
      "A repeatable test script or rule check that verifies whether an AI's actual output works instead of trusting its summary.",
  },
  {
    term: "Training Loop",
    definition:
      "A practice cycle where an AI tries tasks, gets scored by automated checkers, and adjusts its internal math to do better next time.",
  },
  {
    term: "Review Diff",
    definition:
      "A side-by-side summary showing only the exact lines of code added or changed so a human can inspect work quickly.",
  },
];

function PlainEnglishGlossaryStrip({ idPrefix }: { idPrefix: string }) {
  return (
    <details
      id={`${idPrefix}-plain-glossary`}
      style={{
        background: "var(--sand, #EFE6D8)",
        border: "1px solid var(--line)",
        borderLeft: "4px solid var(--rust)",
        borderRadius: "var(--radius)",
        padding: "10px 14px",
      }}
    >
      <summary
        style={{
          cursor: "pointer",
          fontSize: 13,
          fontWeight: 700,
          color: "var(--ink)",
          listStylePosition: "outside",
        }}
      >
        Plain-English Glossary (8 Core Terms) — No AI/ML Background Needed
      </summary>
      <dl
        style={{
          margin: "10px 0 2px",
          display: "grid",
          gridTemplateColumns: "repeat(auto-fit, minmax(240px, 1fr))",
          gap: "8px 14px",
        }}
      >
        {PLAIN_ENGLISH_GLOSSARY.map((entry) => (
          <div
            key={entry.term}
            style={{
              background: "var(--paper, #FAF6F0)",
              border: "1px solid var(--line)",
              borderRadius: "var(--radius-inner)",
              padding: "8px 10px",
            }}
          >
            <dt style={{ fontSize: 12.5, fontWeight: 700, color: "var(--rust)" }}>{entry.term}</dt>
            <dd style={{ margin: "3px 0 0", fontSize: 12, lineHeight: 1.45, color: "var(--ink)" }}>
              {entry.definition}
            </dd>
          </div>
        ))}
      </dl>
    </details>
  );
}

interface DistributableExportItem {
  id: string;
  category: "Deck" | "Whitepaper";
  title: string;
  href: string;
  summary: string;
  tagKind: StatusKind;
}

const DISTRIBUTABLE_EXPORTS: ReadonlyArray<DistributableExportItem> = [
  {
    id: "investor-deck",
    category: "Deck",
    title: "Investor Briefing: Proof-Carrying Agent Systems",
    href: "/exports/agent-os-investor-deck.html",
    summary: "Executive thesis, market pull, and unit-economics story ready to present or save as PDF.",
    tagKind: "public",
  },
  {
    id: "enterprise-deck",
    category: "Deck",
    title: "Enterprise Buyer & Security Rollout Deck",
    href: "/exports/agent-os-enterprise-deck.html",
    summary: "Security boundaries, reliability checks, and rollout plan for platform buyers.",
    tagKind: "company",
  },
  {
    id: "conference-deck",
    category: "Deck",
    title: "Technical Conference Keynote: From Prompts to Proof",
    href: "/exports/cmu-11768-conference-deck.html",
    summary: "Full CMU 11-768 technical keynote with architecture plates and speaker notes.",
    tagKind: "reading",
  },
  {
    id: "all-9-fields-whitepaper",
    category: "Whitepaper",
    title: "Why Reliable AI Agents Are a Systems Problem (Whitepaper)",
    href: "/exports/all-9-fields-whitepaper.html",
    summary: "Complete cross-field synthesis connecting execution, verification, learning, and human control.",
    tagKind: "proposal",
  },
  {
    id: "cmu-11768-whitepaper",
    category: "Whitepaper",
    title: "CMU 11-768 First-Principles Technical Whitepaper",
    href: "/exports/cmu-11768-whitepaper.html",
    summary: "Printable course monograph with system plates, evidence charts, and durable laws.",
    tagKind: "illustrative",
  },
  {
    id: "state-of-field-startups-patents-deck",
    category: "Deck",
    title: "State of the Field: Startups, Patents & Open Whitespace",
    href: "/exports/agent-os-state-of-field-startups-patents-deck.html",
    summary:
      "Market reality across active startups, U.S. patent filings, and open high-margin governance categories.",
    tagKind: "public",
  },
];

function DistributableStudioStrip({ idPrefix }: { idPrefix: string }) {
  return (
    <section
      id={`${idPrefix}-distributable-studio-strip`}
      aria-label="Distributable Decks and Whitepapers"
      style={{
        background: "var(--paper, #FAF6F0)",
        border: "1px solid var(--line, #DCD3C4)",
        borderTop: "3px solid var(--rust)",
        borderRadius: "var(--radius)",
        padding: "14px 16px",
        display: "flex",
        flexDirection: "column",
        gap: 10,
      }}
    >
      <div
        style={{
          display: "flex",
          flexWrap: "wrap",
          justifyContent: "space-between",
          alignItems: "baseline",
          gap: 8,
        }}
      >
        <div style={{ display: "flex", alignItems: "center", gap: 8, flexWrap: "wrap" }}>
          <h3 style={{ margin: 0, fontSize: 14.5, fontWeight: 700, color: "var(--ink, #2A211C)" }}>
            Distributable Decks &amp; Whitepapers (Print / Save as PDF)
          </h3>
          <StatusTag kind="public">{DISTRIBUTABLE_EXPORTS.length} Offline HTML Editions</StatusTag>
        </div>
        <span style={{ fontSize: 12, color: "var(--muted, #5A4D44)" }}>
          Opens standalone Coffee-Cream pages — press Ctrl/Cmd+P to save as PDF
        </span>
      </div>

      <div
        style={{
          display: "grid",
          gridTemplateColumns: "repeat(auto-fit, minmax(210px, 1fr))",
          gap: 10,
        }}
      >
        {DISTRIBUTABLE_EXPORTS.map((item) => (
          <a
            key={item.id}
            href={item.href}
            target="_blank"
            rel="noopener noreferrer"
            style={{
              display: "flex",
              flexDirection: "column",
              justifyContent: "space-between",
              gap: 6,
              padding: "10px 12px",
              background: "var(--sand, #EFE6D8)",
              border: "1px solid var(--line, #DCD3C4)",
              borderRadius: "var(--radius-inner, 8px)",
              textDecoration: "none",
              color: "var(--ink, #2A211C)",
            }}
          >
            <div style={{ display: "flex", flexDirection: "column", gap: 5 }}>
              <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: 6 }}>
                <StatusTag kind={item.tagKind}>{item.category}</StatusTag>
                <span
                  style={{
                    fontSize: 11,
                    fontWeight: 700,
                    color: "var(--rust)",
                    fontFamily: "ui-monospace, monospace",
                  }}
                >
                  Open / PDF ↗
                </span>
              </div>
              <div style={{ fontSize: 13, fontWeight: 700, lineHeight: 1.3, color: "var(--ink, #2A211C)" }}>
                {item.title}
              </div>
              <p style={{ margin: 0, fontSize: 11.5, lineHeight: 1.45, color: "var(--muted, #5A4D44)" }}>
                {item.summary}
              </p>
            </div>
          </a>
        ))}
      </div>
    </section>
  );
}

function LiveMathCheckWidget() {
  const [turns, setTurns] = useState<number>(12);
  const [stepSuccessPct, setStepSuccessPct] = useState<number>(85);

  const repeatedMathSavedPct = ((turns - 1) / (turns + 1)) * 100;
  const fiveStepPassPct = Math.pow(stepSuccessPct / 100, 5) * 100;

  return (
    <section
      id="wp-live-math"
      aria-label="Live Math Check"
      style={{
        background: "var(--paper, #FAF6F0)",
        border: "1px solid var(--line, #DCD3C4)",
        borderLeft: "4px solid var(--rust)",
        borderRadius: "var(--radius)",
        padding: "16px 18px",
        display: "flex",
        flexDirection: "column",
        gap: 12,
      }}
    >
      <div style={{ display: "flex", flexWrap: "wrap", justifyContent: "space-between", alignItems: "center", gap: 8 }}>
        <div>
          <div style={{ display: "flex", alignItems: "center", gap: 8, flexWrap: "wrap" }}>
            <h3 style={{ margin: 0, fontSize: 16, color: "var(--ink, #2A211C)" }}>
              Live Math Check (Drag to Test the Numbers)
            </h3>
            <StatusTag kind="reading">Interactive Plain-English Check</StatusTag>
          </div>
          <p style={{ margin: "4px 0 0", fontSize: 12.5, color: "var(--muted, #5A4D44)" }}>
            Move either slider to see how keeping instructions steady saves repeat work and why small per-step slips add up fast.
          </p>
        </div>
      </div>

      <div
        style={{
          display: "grid",
          gridTemplateColumns: "repeat(auto-fit, minmax(260px, 1fr))",
          gap: 12,
        }}
      >
        {/* Slider 1: Conversation Turns -> Repeated Math Saved % */}
        <div
          style={{
            background: "var(--sand, #EFE6D8)",
            border: "1px solid var(--line, #DCD3C4)",
            borderRadius: "var(--radius-inner, 8px)",
            padding: "12px 14px",
            display: "flex",
            flexDirection: "column",
            gap: 8,
          }}
        >
          <label
            style={{
              display: "flex",
              justifyContent: "space-between",
              alignItems: "center",
              fontSize: 12.5,
              fontWeight: 600,
              color: "var(--ink, #2A211C)",
            }}
          >
            <span>Conversation Turns</span>
            <strong style={{ fontFamily: "ui-monospace, monospace", color: "var(--rust)" }}>{turns} turns</strong>
          </label>
          <input
            type="range"
            min={5}
            max={40}
            step={1}
            value={turns}
            aria-label="Conversation Turns"
            onChange={(e) => setTurns(Number(e.target.value))}
            style={{ width: "100%", accentColor: "var(--rust)" }}
          />
          <div
            style={{
              display: "flex",
              justifyContent: "space-between",
              alignItems: "baseline",
              paddingTop: 6,
              borderTop: "1px solid var(--line, #DCD3C4)",
            }}
          >
            <span style={{ fontSize: 12, fontWeight: 600, color: "var(--muted, #5A4D44)" }}>
              Repeated Math Saved
            </span>
            <strong
              style={{
                fontSize: 20,
                fontFamily: "ui-monospace, monospace",
                color: "var(--rust)",
              }}
            >
              {repeatedMathSavedPct.toFixed(1)}%
            </strong>
          </div>
          <p style={{ margin: 0, fontSize: 12, lineHeight: 1.45, color: "var(--ink, #2A211C)" }}>
            Keeping the opening notes unchanged lets the computer skip{" "}
            <strong>{repeatedMathSavedPct.toFixed(1)}%</strong> of repeat reading across {turns} back-and-forth turns.
          </p>
        </div>

        {/* Slider 2: Single-Step Success % -> 5-Step Run Pass Rate % */}
        <div
          style={{
            background: "var(--sand, #EFE6D8)",
            border: "1px solid var(--line, #DCD3C4)",
            borderRadius: "var(--radius-inner, 8px)",
            padding: "12px 14px",
            display: "flex",
            flexDirection: "column",
            gap: 8,
          }}
        >
          <label
            style={{
              display: "flex",
              justifyContent: "space-between",
              alignItems: "center",
              fontSize: 12.5,
              fontWeight: 600,
              color: "var(--ink, #2A211C)",
            }}
          >
            <span>Single-Step Success %</span>
            <strong style={{ fontFamily: "ui-monospace, monospace", color: "var(--rust)" }}>
              {stepSuccessPct}% per step
            </strong>
          </label>
          <input
            type="range"
            min={70}
            max={99}
            step={1}
            value={stepSuccessPct}
            aria-label="Single-Step Success Percentage"
            onChange={(e) => setStepSuccessPct(Number(e.target.value))}
            style={{ width: "100%", accentColor: "var(--rust)" }}
          />
          <div
            style={{
              display: "flex",
              justifyContent: "space-between",
              alignItems: "baseline",
              paddingTop: 6,
              borderTop: "1px solid var(--line, #DCD3C4)",
            }}
          >
            <span style={{ fontSize: 12, fontWeight: 600, color: "var(--muted, #5A4D44)" }}>
              5-Step Run Pass Rate
            </span>
            <strong
              style={{
                fontSize: 20,
                fontFamily: "ui-monospace, monospace",
                color: fiveStepPassPct >= 75 ? "var(--ink, #2A211C)" : "var(--hold, #9E4B2B)",
              }}
            >
              {fiveStepPassPct.toFixed(1)}%
            </strong>
          </div>
          <p style={{ margin: 0, fontSize: 12, lineHeight: 1.45, color: "var(--ink, #2A211C)" }}>
            At <strong>{stepSuccessPct}%</strong> accuracy per step, getting all 5 steps right in a row happens only{" "}
            <strong>{fiveStepPassPct.toFixed(1)}%</strong> of the time.
          </p>
        </div>
      </div>
    </section>
  );
}

const FUNDAMENTAL_LIMITS: LimitMeta[] = [
  {
    key: "information",
    label: "Information",
    tagKind: "public",
    plainRule: "A model cannot act on facts missing from its context window or tool output.",
    courseAnchor: "Context curation, retrieval grounding, and trace inspection",
  },
  {
    key: "waiting_or_movement",
    label: "Waiting / Movement",
    tagKind: "reading",
    plainRule: "Re-reading old word pieces or waiting on slow practice runs burns clock time and computer power.",
    courseAnchor: "Frozen-top saved prompt math and parallel training workers",
  },
  {
    key: "feedback_or_delay",
    label: "Feedback / Delay",
    tagKind: "reading",
    plainRule: "Updates computed from outdated practice runs push the model in stale directions.",
    courseAnchor: "Staleness-corrected parallel training updates in ScottyRL",
  },
  {
    key: "sample_support",
    label: "Sample Support",
    tagKind: "illustrative",
    plainRule: "Single-trial averages hide rare failures that compound across repeated runs.",
    courseAnchor: "Consecutive-run reliability checks and task coverage",
  },
  {
    key: "boundary_constraint",
    label: "Boundary Constraint",
    tagKind: "company",
    plainRule: "An agent without hard sandbox and permission walls can corrupt host state.",
    courseAnchor: "Isolated sandboxes, tool gates, and automated checkers",
  },
  {
    key: "incentive_or_proxy_gap",
    label: "Incentive / Proxy Gap",
    tagKind: "proposal",
    plainRule: "Optimizing a loose score rewards shortcuts that miss the actual user goal.",
    courseAnchor: "Executable sandbox checkers and human-calibrated review gates",
  },
];

interface PlaneMeta {
  id: string;
  shortLabel: string;
  title: string;
  illustration: string;
  alt: string;
  caption: string;
  matchTokens: string[];
}

const FOUR_PLANES: PlaneMeta[] = [
  {
    id: "plane1",
    shortLabel: "Execution",
    title: "Execution Harness & Sandbox",
    illustration: "/illustrations/plane1-harness-sandbox-25d.jpg",
    alt: "2.5D isometric view of Execution Harness and Sandbox",
    caption:
      "Keeps starting instructions and tool rules frozen at the top of the prompt so saved prompt math stays reusable while every command runs inside an isolated sandbox.",
    matchTokens: ["plane 1", "plane1", "harness", "sandbox", "execution", "context", "tool"],
  },
  {
    id: "plane2",
    shortLabel: "Verification",
    title: "Harbor Evals & Verifiers",
    illustration: "/illustrations/plane2-harbor-evals-25d.jpg",
    alt: "2.5D isometric view of Harbor Evals and Verifiers",
    caption:
      "Replaces subjective text grading with repeatable sandbox test suites and consecutive-run checks that expose flaky behavior before deployment.",
    matchTokens: ["plane 2", "plane2", "eval", "harbor", "verifier", "benchmark", "test"],
  },
  {
    id: "plane3",
    shortLabel: "Learning",
    title: "ScottyRL Post-Training Flywheel",
    illustration: "/illustrations/plane3-scottyrl-flywheel-25d.jpg",
    alt: "2.5D isometric view of ScottyRL Post-Training Flywheel",
    caption:
      "Separates practice workers from model updates and reweights slightly outdated runs so 4-step-old practice data trains stably without stalling.",
    matchTokens: ["plane 3", "plane3", "rl", "scotty", "train", "post-training", "grpo"],
  },
  {
    id: "plane4",
    shortLabel: "Governance",
    title: "Human Trust & Governance",
    illustration: "/illustrations/plane4-human-trust-25d.jpg",
    alt: "2.5D isometric view of Human Trust and Governance",
    caption:
      "Pins every claim to inspected evidence, enforces approval gates on irreversible actions, and separates draft traces from verified releases.",
    matchTokens: ["plane 4", "plane4", "human", "trust", "governance", "safety", "ux"],
  },
];

const HERO_ILLUSTRATION = {
  src: "/illustrations/big-picture-4plane-os-25d.jpg",
  alt: "2.5D isometric overview of the 4-Plane Agent OS Architecture",
  caption:
    "Four coupled planes of a production agent system: frozen-top execution (Plane 1), repeatable sandbox checkers (Plane 2), staleness-corrected parallel training (Plane 3), and human approval boundaries (Plane 4).",
};

export interface CourseArtworkMeta {
  slug: string;
  code: string;
  title: string;
  term: string;
  planeFocus: string;
  src: string;
  alt: string;
  caption: string;
}

export const FIVE_COURSE_ARTWORKS: CourseArtworkMeta[] = [
  {
    slug: "cmu-11768",
    code: "CMU 11-768",
    title: "AI Agents",
    term: "Fall 2026",
    planeFocus: "Planes 1–3 · Agents, Sandboxes & Parallel Training",
    src: "/illustrations/big-picture-4plane-os-25d.jpg",
    alt: "2.5D Coffee-Cream illustration of CMU 11-768 4-Plane Agent OS Architecture",
    caption: "Four coupled planes linking execution loops, isolated grading boxes, exact word-piece parallel training, and human control.",
  },
  {
    slug: "stanford-cs329z",
    code: "Stanford CS329Z",
    title: "Engineering AI Agents",
    term: "Fall 2026",
    planeFocus: "Planes 1–4 · Harnesses, Reflective Search & Privacy",
    src: "/illustrations/cs329z-compound-ai-25d.jpg",
    alt: "2.5D Coffee-Cream illustration of Stanford CS329Z Compound AI Agent Systems",
    caption: "Compound agent harnesses, trace-guided evolution, four-part evaluations, and privacy egress boundaries.",
  },
  {
    slug: "stanford-cs146s",
    code: "Stanford CS146S",
    title: "Modern Software Dev",
    term: "Fall 2026",
    planeFocus: "Planes 1 & 4 · Software Factories & Tool Protocols",
    src: "/illustrations/cs146s-software-factory-25d.jpg",
    alt: "2.5D Coffee-Cream illustration of Stanford CS146S Software Factory",
    caption: "Small reviewable code diffs, proof-carrying pull requests, and structured tool protocols for engineering teams.",
  },
  {
    slug: "stanford-cs329a",
    code: "Stanford CS329A",
    title: "Self-Improving Agents",
    term: "2026",
    planeFocus: "Planes 2 & 3 · Step Checkers & Verifiers",
    src: "/illustrations/cs329a-verifier-compute-25d.jpg",
    alt: "2.5D Coffee-Cream illustration of Stanford CS329A Verifier-Guided Compute",
    caption: "Step-by-step checking, test-time search budgets, and checker-gated self-improvement loops.",
  },
  {
    slug: "google-advent-of-agents",
    code: "Google Cloud",
    title: "Advent of Agents (S1–S4)",
    term: "Dec 2025 – Dec 2026",
    planeFocus: "Planes 1–4 · Agent Tool & Interface Protocols",
    src: "/illustrations/advent-protocols-mesh-25d.jpg",
    alt: "2.5D Coffee-Cream illustration of Google Cloud Advent of Agents Protocol Mesh",
    caption: "Interoperable agent protocols spanning tool discovery, agent-to-agent handoffs, and rich interactive interfaces.",
  },
];

export const COURSE_ARTWORK_BY_SLUG: Record<string, CourseArtworkMeta> = Object.fromEntries(
  FIVE_COURSE_ARTWORKS.map((item) => [item.slug, item]),
);

const DEFAULT_DURABLE_LAWS = [
  {
    number: 1,
    title: "Freeze the Top, Append the New Turn",
    mechanism:
      "Any edit near the top of the prompt wipes out saved prompt math and forces the model to re-read the entire history every turn.",
    limit: "waiting_or_movement",
  },
  {
    number: 2,
    title: "Measure Consecutive Runs, Not Single-Shot Averages",
    mechanism:
      "An 80%-per-try generalist drops to 10.7% across 10 runs in a row, losing to a 60% specialist that passes the same tasks every time.",
    limit: "sample_support",
  },
  {
    number: 3,
    title: "Correct Training Staleness Before Updating Weights",
    mechanism:
      "Parallel practice workers remove idle waiting, but outdated updates overshoot unless reweighted for staleness.",
    limit: "feedback_or_delay",
  },
  {
    number: 4,
    title: "Verify State Transitions Inside Hard Boundaries",
    mechanism:
      "Repeatable sandbox tests close the gap between plausible text output and verified filesystem or database state.",
    limit: "boundary_constraint",
  },
];

const FIVE_WHYS_RUNGS = [
  {
    rung: "Rung 1",
    label: "What Changed",
    detail: "Name the exact architectural, data, or mathematical change introduced in the source.",
  },
  {
    rung: "Rung 2",
    label: "Immediate Mechanism",
    detail: "Explain the direct causal step without circular result-words.",
  },
  {
    rung: "Rung 3",
    label: "Fundamental Limit",
    detail: "Pin the mechanism to one of the 6 physical, statistical, or incentive limits.",
  },
  {
    rung: "Rung 4",
    label: "Everyday Picture",
    detail: "Translate the mechanism into a concrete physical scene anyone can picture.",
  },
  {
    rung: "Rung 5",
    label: "Disproof Test",
    detail: "State the exact measurement or counter-example that would falsify the explanation.",
  },
];

function normalizePlaneId(plane: string): string {
  const lower = (plane || "").toLowerCase();
  for (const p of FOUR_PLANES) {
    if (p.matchTokens.some((tok) => lower.includes(tok))) {
      return p.id;
    }
  }
  return "plane1";
}

function normalizeLimitKey(limit: string): string {
  const lower = (limit || "").toLowerCase().trim();
  const match = FUNDAMENTAL_LIMITS.find((l) => l.key === lower || lower.includes(l.key));
  return match ? match.key : "information";
}

function limitMetaFor(limit?: string): LimitMeta {
  const key = normalizeLimitKey(limit ?? "information");
  return FUNDAMENTAL_LIMITS.find((l) => l.key === key) ?? FUNDAMENTAL_LIMITS[0];
}

/* ============================================================================
 * Chart 1: KvCacheSavingsChart (Interactive Turn Slider 5..30, 84.6% at 12)
 * ========================================================================== */

export function KvCacheSavingsChart({ compact = false }: { compact?: boolean }) {
  const [turns, setTurns] = useState<number>(12);
  const tokensPerTurn = 1000;

  const data = useMemo(() => {
    const pts: Array<{ turn: number; naiveK: number; cachedK: number; savingsPct: number }> = [];
    for (let n = 1; n <= 30; n += 1) {
      const naiveTokens = tokensPerTurn * ((n * (n + 1)) / 2);
      const cachedTokens = tokensPerTurn * n;
      const savingsPct = ((naiveTokens - cachedTokens) / naiveTokens) * 100;
      pts.push({
        turn: n,
        naiveK: naiveTokens / 1000,
        cachedK: cachedTokens / 1000,
        savingsPct,
      });
    }
    return pts;
  }, []);

  const current = data[turns - 1];
  const at12 = data[11];

  const width = 620;
  const height = compact ? 225 : 265;
  const pad = { top: 22, right: 24, bottom: 38, left: 54 };
  const plotW = width - pad.left - pad.right;
  const plotH = height - pad.top - pad.bottom;
  const maxY = 480; // 30*31/2 = 465k tokens

  const xOf = (t: number) => pad.left + ((t - 1) / 29) * plotW;
  const yOf = (valK: number) => pad.top + plotH - (valK / maxY) * plotH;

  const naivePath = data
    .map((p, i) => `${i === 0 ? "M" : "L"}${xOf(p.turn).toFixed(1)},${yOf(p.naiveK).toFixed(1)}`)
    .join(" ");
  const cachedPath = data
    .map((p, i) => `${i === 0 ? "M" : "L"}${xOf(p.turn).toFixed(1)},${yOf(p.cachedK).toFixed(1)}`)
    .join(" ");

  const savedAreaPath = [
    ...data.slice(0, turns).map((p, i) => `${i === 0 ? "M" : "L"}${xOf(p.turn).toFixed(1)},${yOf(p.naiveK).toFixed(1)}`),
    ...data
      .slice(0, turns)
      .reverse()
      .map((p) => `L${xOf(p.turn).toFixed(1)},${yOf(p.cachedK).toFixed(1)}`),
    "Z",
  ].join(" ");

  return (
    <div
      style={{
        background: "var(--paper)",
        border: "1px solid var(--line)",
        borderRadius: "var(--radius)",
        padding: compact ? "14px 16px" : "18px 20px",
      }}
    >
      <div style={{ display: "flex", flexWrap: "wrap", justifyContent: "space-between", gap: 10, alignItems: "center", marginBottom: 10 }}>
        <div>
          <div style={{ display: "flex", alignItems: "center", gap: 8, flexWrap: "wrap" }}>
            <h4 style={{ margin: 0, fontSize: compact ? 14 : 16, color: "var(--ink)" }}>
              Saved Prompt Math vs. Re-Reading Everything
            </h4>
            <StatusTag kind="reading">Waiting / Movement</StatusTag>
          </div>
          <p style={{ margin: "4px 0 0", fontSize: 12.5, color: "var(--muted)" }}>
            Assuming 1,000 new word pieces per turn. At 12 turns, keeping the top frozen avoids{" "}
            <strong style={{ color: "var(--rust)" }}>{at12.savingsPct.toFixed(1)}%</strong> of redundant re-reading.
          </p>
        </div>

        <label
          style={{
            display: "flex",
            alignItems: "center",
            gap: 10,
            fontSize: 12.5,
            color: "var(--ink)",
            background: "var(--sand)",
            padding: "6px 10px",
            borderRadius: "var(--radius-inner)",
            border: "1px solid var(--line)",
          }}
        >
          <span>
            Turns: <strong style={{ fontFamily: "ui-monospace, monospace" }}>{turns}</strong>
          </span>
          <input
            type="range"
            min={5}
            max={30}
            step={1}
            value={turns}
            aria-label="Number of agent conversation turns"
            onChange={(e) => setTurns(Number(e.target.value))}
            style={{ width: 110, accentColor: "var(--rust)" }}
          />
        </label>
      </div>

      <svg
        viewBox={`0 0 ${width} ${height}`}
        role="img"
        aria-label={`Saved prompt math comparison across ${turns} turns showing ${current.savingsPct.toFixed(1)}% reading savings`}
        style={{ width: "100%", height: "auto", display: "block" }}
      >
        {[0, 120, 240, 360, 480].map((tick) => (
          <g key={tick}>
            <line
              x1={pad.left}
              y1={yOf(tick)}
              x2={width - pad.right}
              y2={yOf(tick)}
              stroke="var(--line)"
              strokeDasharray={tick === 0 ? undefined : "3 3"}
              strokeWidth={1}
            />
            <text
              x={pad.left - 8}
              y={yOf(tick) + 4}
              textAnchor="end"
              fontSize={10.5}
              fill="var(--muted)"
              fontFamily="ui-monospace, monospace"
            >
              {tick}k
            </text>
          </g>
        ))}

        {[5, 12, 20, 30].map((t) => (
          <g key={t}>
            <line
              x1={xOf(t)}
              y1={pad.top + plotH}
              x2={xOf(t)}
              y2={pad.top + plotH + 5}
              stroke="var(--line-strong)"
            />
            <text
              x={xOf(t)}
              y={pad.top + plotH + 18}
              textAnchor="middle"
              fontSize={10.5}
              fill={t === 12 ? "var(--rust)" : "var(--muted)"}
              fontWeight={t === 12 ? 700 : 400}
              fontFamily="ui-monospace, monospace"
            >
              T={t}
            </text>
          </g>
        ))}

        {/* Shaded savings region up to selected turn */}
        <path d={savedAreaPath} fill="var(--peach)" fillOpacity={0.28} />

        {/* Naive O(N^2) line */}
        <path d={naivePath} fill="none" stroke="var(--hold)" strokeWidth={2.5} strokeDasharray="6 4" />

        {/* Immutable-prefix O(N) line */}
        <path d={cachedPath} fill="none" stroke="var(--rust)" strokeWidth={2.8} />

        {/* Reference vertical line at selected turn */}
        <line
          x1={xOf(turns)}
          y1={pad.top}
          x2={xOf(turns)}
          y2={pad.top + plotH}
          stroke="var(--ink)"
          strokeWidth={1.2}
          strokeDasharray="2 3"
        />
        <circle cx={xOf(turns)} cy={yOf(current.naiveK)} r={4.5} fill="var(--hold)" stroke="var(--paper)" strokeWidth={1.5} />
        <circle cx={xOf(turns)} cy={yOf(current.cachedK)} r={4.5} fill="var(--rust)" stroke="var(--paper)" strokeWidth={1.5} />

        {/* Highlight callout at 12 turns */}
        <circle cx={xOf(12)} cy={yOf(at12.naiveK)} r={3} fill="var(--ink)" />
        <text
          x={xOf(12) + 8}
          y={yOf(at12.naiveK) - 8}
          fontSize={10.5}
          fontWeight={700}
          fill="var(--rust)"
          fontFamily="ui-monospace, monospace"
        >
          12 turns: 84.6% saved
        </text>

        {/* Legend */}
        <g transform={`translate(${pad.left + 10}, ${pad.top + 8})`}>
          <line x1={0} y1={0} x2={18} y2={0} stroke="var(--hold)" strokeWidth={2.5} strokeDasharray="6 4" />
          <text x={24} y={4} fontSize={11} fill="var(--ink)">
            Re-reading everything (top edited)
          </text>
          <line x1={0} y1={18} x2={18} y2={18} stroke="var(--rust)" strokeWidth={2.8} />
          <text x={24} y={22} fontSize={11} fill="var(--ink)">
            Saved prompt math (top frozen)
          </text>
        </g>

        <text
          x={pad.left + plotW / 2}
          y={height - 4}
          textAnchor="middle"
          fontSize={10.5}
          fill="var(--muted)"
        >
          Agent Tool-Use Turns (N)
        </text>
      </svg>

      <div
        style={{
          display: "grid",
          gridTemplateColumns: "repeat(auto-fit, minmax(130px, 1fr))",
          gap: 8,
          marginTop: 10,
          paddingTop: 10,
          borderTop: "1px solid var(--line)",
        }}
      >
        <div>
          <div style={{ fontSize: 11, color: "var(--muted)", textTransform: "uppercase" }}>Full Re-Read</div>
          <div style={{ fontSize: 16, fontWeight: 700, color: "var(--hold)", fontFamily: "ui-monospace, monospace" }}>
            {current.naiveK.toFixed(0)}k word pieces
          </div>
        </div>
        <div>
          <div style={{ fontSize: 11, color: "var(--muted)", textTransform: "uppercase" }}>With Saved Math</div>
          <div style={{ fontSize: 16, fontWeight: 700, color: "var(--ink)", fontFamily: "ui-monospace, monospace" }}>
            {current.cachedK.toFixed(0)}k word pieces
          </div>
        </div>
        <div>
          <div style={{ fontSize: 11, color: "var(--muted)", textTransform: "uppercase" }}>Re-Reading Avoided</div>
          <div style={{ fontSize: 16, fontWeight: 700, color: "var(--rust)", fontFamily: "ui-monospace, monospace" }}>
            {current.savingsPct.toFixed(1)}%
          </div>
        </div>
      </div>
    </div>
  );
}

/* ============================================================================
 * Chart 2: PassKReliabilityChart (Lecture 22: Specialist 60% vs 0.8^k -> 10.7%)
 * ========================================================================== */

export function PassKReliabilityChart({ compact = false }: { compact?: boolean }) {
  const [kRuns, setKRuns] = useState<number>(10);

  const points = useMemo(() => {
    const arr: Array<{ k: number; specialistPct: number; generalistPct: number }> = [];
    for (let k = 1; k <= 10; k += 1) {
      arr.push({
        k,
        specialistPct: 60.0,
        generalistPct: Math.pow(0.8, k) * 100,
      });
    }
    return arr;
  }, []);

  const current = points[kRuns - 1];
  const width = 620;
  const height = compact ? 225 : 265;
  const pad = { top: 22, right: 26, bottom: 38, left: 50 };
  const plotW = width - pad.left - pad.right;
  const plotH = height - pad.top - pad.bottom;

  const xOf = (k: number) => pad.left + ((k - 1) / 9) * plotW;
  const yOf = (pct: number) => pad.top + plotH - (pct / 100) * plotH;

  const specPath = points
    .map((p, i) => `${i === 0 ? "M" : "L"}${xOf(p.k).toFixed(1)},${yOf(p.specialistPct).toFixed(1)}`)
    .join(" ");
  const genPath = points
    .map((p, i) => `${i === 0 ? "M" : "L"}${xOf(p.k).toFixed(1)},${yOf(p.generalistPct).toFixed(1)}`)
    .join(" ");

  return (
    <div
      style={{
        background: "var(--paper)",
        border: "1px solid var(--line)",
        borderRadius: "var(--radius)",
        padding: compact ? "14px 16px" : "18px 20px",
      }}
    >
      <div style={{ display: "flex", flexWrap: "wrap", justifyContent: "space-between", gap: 10, alignItems: "center", marginBottom: 10 }}>
        <div>
          <div style={{ display: "flex", alignItems: "center", gap: 8, flexWrap: "wrap" }}>
            <h4 style={{ margin: 0, fontSize: compact ? 14 : 16, color: "var(--ink)" }}>
              Lecture 22: Wins-in-a-Row Reliability Decay
            </h4>
            <StatusTag kind="public">Sample Support</StatusTag>
          </div>
          <p style={{ margin: "4px 0 0", fontSize: 12.5, color: "var(--muted)" }}>
            Karthik Narasimhan&apos;s reliability test: an 80% noisy generalist drops to{" "}
            <strong style={{ color: "var(--hold)" }}>10.7%</strong> across 10 runs in a row, while a 60% consistent specialist holds at{" "}
            <strong style={{ color: "var(--ink)" }}>60.0%</strong>.
          </p>
        </div>

        <label
          style={{
            display: "flex",
            alignItems: "center",
            gap: 10,
            fontSize: 12.5,
            color: "var(--ink)",
            background: "var(--sand)",
            padding: "6px 10px",
            borderRadius: "var(--radius-inner)",
            border: "1px solid var(--line)",
          }}
        >
          <span>
            Consecutive runs k: <strong style={{ fontFamily: "ui-monospace, monospace" }}>{kRuns}</strong>
          </span>
          <input
            type="range"
            min={1}
            max={10}
            step={1}
            value={kRuns}
            aria-label="Number of consecutive successful runs"
            onChange={(e) => setKRuns(Number(e.target.value))}
            style={{ width: 105, accentColor: "var(--rust)" }}
          />
        </label>
      </div>

      <svg
        viewBox={`0 0 ${width} ${height}`}
        role="img"
        aria-label={`Consecutive-run reliability chart at k=${kRuns}: specialist ${current.specialistPct.toFixed(1)}% versus noisy generalist ${current.generalistPct.toFixed(1)}%`}
        style={{ width: "100%", height: "auto", display: "block" }}
      >
        {[0, 20, 40, 60, 80, 100].map((tick) => (
          <g key={tick}>
            <line
              x1={pad.left}
              y1={yOf(tick)}
              x2={width - pad.right}
              y2={yOf(tick)}
              stroke="var(--line)"
              strokeDasharray={tick === 0 ? undefined : "3 3"}
              strokeWidth={1}
            />
            <text
              x={pad.left - 8}
              y={yOf(tick) + 4}
              textAnchor="end"
              fontSize={10.5}
              fill="var(--muted)"
              fontFamily="ui-monospace, monospace"
            >
              {tick}%
            </text>
          </g>
        ))}

        {points.map((p) => (
          <g key={p.k}>
            <line
              x1={xOf(p.k)}
              y1={pad.top + plotH}
              x2={xOf(p.k)}
              y2={pad.top + plotH + 5}
              stroke="var(--line-strong)"
            />
            <text
              x={xOf(p.k)}
              y={pad.top + plotH + 18}
              textAnchor="middle"
              fontSize={10.5}
              fill={p.k === kRuns ? "var(--rust)" : "var(--muted)"}
              fontWeight={p.k === kRuns ? 700 : 400}
              fontFamily="ui-monospace, monospace"
            >
              k={p.k}
            </text>
          </g>
        ))}

        {/* Crossover marker between k=2 and k=3 */}
        <line
          x1={xOf(3)}
          y1={pad.top}
          x2={xOf(3)}
          y2={pad.top + plotH}
          stroke="var(--peach)"
          strokeWidth={1.5}
          strokeDasharray="4 3"
        />
        <text x={xOf(3) + 5} y={pad.top + 12} fontSize={10} fill="var(--muted)" fontFamily="ui-monospace, monospace">
          Crossover at k=3
        </text>

        {/* Lines */}
        <path d={specPath} fill="none" stroke="var(--cat-1)" strokeWidth={2.8} />
        <path d={genPath} fill="none" stroke="var(--hold)" strokeWidth={2.6} strokeDasharray="6 4" />

        {/* Points */}
        {points.map((p) => (
          <g key={`dots-${p.k}`}>
            <circle
              cx={xOf(p.k)}
              cy={yOf(p.specialistPct)}
              r={p.k === kRuns ? 5 : 2.8}
              fill="var(--cat-1)"
              stroke="var(--paper)"
              strokeWidth={1.5}
            />
            <circle
              cx={xOf(p.k)}
              cy={yOf(p.generalistPct)}
              r={p.k === kRuns ? 5 : 2.8}
              fill="var(--hold)"
              stroke="var(--paper)"
              strokeWidth={1.5}
            />
          </g>
        ))}

        {/* Active k vertical rule */}
        <line
          x1={xOf(kRuns)}
          y1={pad.top}
          x2={xOf(kRuns)}
          y2={pad.top + plotH}
          stroke="var(--ink)"
          strokeWidth={1.2}
          strokeDasharray="2 3"
        />

        {/* k=10 collapse annotation */}
        <text
          x={xOf(10) - 6}
          y={yOf(10.74) - 10}
          textAnchor="end"
          fontSize={10.5}
          fontWeight={700}
          fill="var(--hold)"
          fontFamily="ui-monospace, monospace"
        >
          0.8^10 = 10.7%
        </text>

        {/* Legend */}
        <g transform={`translate(${width - pad.right - 235}, ${pad.top + 6})`}>
          <line x1={0} y1={0} x2={18} y2={0} stroke="var(--cat-1)" strokeWidth={2.8} />
          <text x={24} y={4} fontSize={11} fill="var(--ink)">
            Consistent specialist (same 60%)
          </text>
          <line x1={0} y1={18} x2={18} y2={18} stroke="var(--hold)" strokeWidth={2.6} strokeDasharray="6 4" />
          <text x={24} y={22} fontSize={11} fill="var(--ink)">
            Noisy generalist (80% per trial)
          </text>
        </g>

        <text x={pad.left + plotW / 2} y={height - 4} textAnchor="middle" fontSize={10.5} fill="var(--muted)">
          Consecutive Successful Runs Required (k)
        </text>
      </svg>

      <div
        style={{
          display: "grid",
          gridTemplateColumns: "repeat(auto-fit, minmax(150px, 1fr))",
          gap: 8,
          marginTop: 10,
          paddingTop: 10,
          borderTop: "1px solid var(--line)",
        }}
      >
        <div>
          <div style={{ fontSize: 11, color: "var(--muted)", textTransform: "uppercase" }}>
            Specialist ({kRuns} in a row)
          </div>
          <div style={{ fontSize: 16, fontWeight: 700, color: "var(--ink)", fontFamily: "ui-monospace, monospace" }}>
            {current.specialistPct.toFixed(1)}%
          </div>
        </div>
        <div>
          <div style={{ fontSize: 11, color: "var(--muted)", textTransform: "uppercase" }}>
            Noisy Generalist ({kRuns} in a row)
          </div>
          <div style={{ fontSize: 16, fontWeight: 700, color: "var(--hold)", fontFamily: "ui-monospace, monospace" }}>
            {current.generalistPct.toFixed(1)}%
          </div>
        </div>
        <div>
          <div style={{ fontSize: 11, color: "var(--muted)", textTransform: "uppercase" }}>
            Leader at k={kRuns}
          </div>
          <div style={{ fontSize: 14, fontWeight: 700, color: "var(--rust)" }}>
            {current.specialistPct >= current.generalistPct
              ? "Consistent Specialist"
              : "Noisy Generalist (only for k <= 2)"}
          </div>
        </div>
      </div>
    </div>
  );
}

/* ============================================================================
 * Chart 3: AsyncStalenessChart (ScottyRL Assignment 3: 4 Regimes)
 * ========================================================================== */

interface ScottyRegime {
  id: string;
  label: string;
  shortLabel: string;
  throughputX: number;
  finalPassPct: number;
  status: string;
  tagKind: StatusKind;
  stroke: string;
  dashed?: boolean;
  curve: number[]; // 7 steps: 0, 20, 40, 60, 80, 100, 120
  mechanism: string;
}

const SCOTTY_REGIMES: ScottyRegime[] = [
  {
    id: "reinforce_g1",
    label: "Single-Try Baseline (1 per task)",
    shortLabel: "Single-Try (1x)",
    throughputX: 1.0,
    finalPassPct: 44,
    status: "Noisy updates",
    tagKind: "illustrative",
    stroke: "var(--cat-3)",
    dashed: true,
    curve: [18, 24, 29, 31, 38, 41, 44],
    mechanism:
      "Tries only one practice attempt per task with no comparison group, so random score swings overwhelm learning.",
  },
  {
    id: "sync_grpo_g8",
    label: "Wait-for-All Group Training (8 per task)",
    shortLabel: "Wait-for-All (8x)",
    throughputX: 1.2,
    finalPassPct: 68,
    status: "Stable, waits on slowest",
    tagKind: "public",
    stroke: "var(--cat-1)",
    curve: [18, 31, 43, 53, 60, 65, 68],
    mechanism:
      "Compares 8 practice attempts per task for steady updates, but fast machines sit idle waiting for the slowest attempt to finish.",
  },
  {
    id: "async_stale4_noiw",
    label: "Parallel Queue (No Staleness Fix)",
    shortLabel: "Parallel (No Fix)",
    throughputX: 2.7,
    finalPassPct: 14,
    status: "Collapses",
    tagKind: "proposal",
    stroke: "var(--hold)",
    dashed: true,
    curve: [18, 36, 48, 42, 27, 18, 14],
    mechanism:
      "Removes idle waiting using 4-step-old practice runs, but uncorrected outdated updates overshoot and collapse accuracy.",
  },
  {
    id: "async_stale4_iw",
    label: "Parallel Queue (With Staleness Fix)",
    shortLabel: "Parallel (Fixed)",
    throughputX: 2.6,
    finalPassPct: 71,
    status: "Stable + fast",
    tagKind: "reading",
    stroke: "var(--rust)",
    curve: [18, 35, 49, 58, 65, 69, 71],
    mechanism:
      "Reweights 4-step-old practice runs so parallel machines stay busy without pushing the model off course.",
  },
];

export function AsyncStalenessChart({ compact = false }: { compact?: boolean }) {
  const [selectedId, setSelectedId] = useState<string>("async_stale4_iw");
  const selected = SCOTTY_REGIMES.find((r) => r.id === selectedId) ?? SCOTTY_REGIMES[3];

  const width = 620;
  const height = compact ? 230 : 265;
  const pad = { top: 22, right: 20, bottom: 38, left: 48 };
  const plotW = 355;
  const plotH = height - pad.top - pad.bottom;

  const xOf = (idx: number) => pad.left + (idx / 6) * plotW;
  const yOf = (val: number) => pad.top + plotH - (val / 85) * plotH;

  // Right-side horizontal throughput bars
  const barAreaX = pad.left + plotW + 38;
  const barAreaW = width - barAreaX - 18;

  return (
    <div
      style={{
        background: "var(--paper)",
        border: "1px solid var(--line)",
        borderRadius: "var(--radius)",
        padding: compact ? "14px 16px" : "18px 20px",
      }}
    >
      <div style={{ display: "flex", flexWrap: "wrap", justifyContent: "space-between", gap: 10, alignItems: "center", marginBottom: 10 }}>
        <div>
          <div style={{ display: "flex", alignItems: "center", gap: 8, flexWrap: "wrap" }}>
            <h4 style={{ margin: 0, fontSize: compact ? 14 : 16, color: "var(--ink)" }}>
              ScottyRL Assignment 3: Wait-for-All vs. Parallel Training Staleness
            </h4>
            <StatusTag kind="illustrative">Feedback / Delay</StatusTag>
          </div>
          <p style={{ margin: "4px 0 0", fontSize: 12.5, color: "var(--muted)" }}>
            Illustrative comparison across the 4 training modes. Click any mode to inspect how its update rule behaves.
          </p>
        </div>
      </div>

      <div style={{ display: "flex", flexWrap: "wrap", gap: 6, marginBottom: 10 }}>
        {SCOTTY_REGIMES.map((r) => {
          const active = r.id === selectedId;
          return (
            <button
              key={r.id}
              type="button"
              onClick={() => setSelectedId(r.id)}
              style={{
                padding: "5px 10px",
                fontSize: 12,
                fontWeight: active ? 700 : 500,
                borderRadius: "var(--radius-inner)",
                border: active ? `1.5px solid ${r.stroke}` : "1px solid var(--line)",
                background: active ? "var(--sand)" : "var(--paper)",
                color: "var(--ink)",
                display: "inline-flex",
                alignItems: "center",
                gap: 6,
              }}
            >
              <span
                style={{
                  width: 8,
                  height: 8,
                  borderRadius: "50%",
                  background: r.stroke,
                  display: "inline-block",
                }}
              />
              {r.shortLabel}
            </button>
          );
        })}
      </div>

      <svg
        viewBox={`0 0 ${width} ${height}`}
        role="img"
        aria-label="Comparison of Single-Try Baseline, Wait-for-All Group Training, Parallel Queue without staleness fix, and Parallel Queue with staleness fix"
        style={{ width: "100%", height: "auto", display: "block" }}
      >
        {/* Left panel: reward trajectory */}
        {[0, 20, 40, 60, 80].map((tick) => (
          <g key={tick}>
            <line
              x1={pad.left}
              y1={yOf(tick)}
              x2={pad.left + plotW}
              y2={yOf(tick)}
              stroke="var(--line)"
              strokeDasharray={tick === 0 ? undefined : "3 3"}
              strokeWidth={1}
            />
            <text
              x={pad.left - 8}
              y={yOf(tick) + 4}
              textAnchor="end"
              fontSize={10}
              fill="var(--muted)"
              fontFamily="ui-monospace, monospace"
            >
              {tick}%
            </text>
          </g>
        ))}

        {[0, 20, 40, 60, 80, 100, 120].map((step, idx) => (
          <text
            key={step}
            x={xOf(idx)}
            y={pad.top + plotH + 16}
            textAnchor="middle"
            fontSize={10}
            fill="var(--muted)"
            fontFamily="ui-monospace, monospace"
          >
            {step}
          </text>
        ))}

        <text x={pad.left + plotW / 2} y={height - 4} textAnchor="middle" fontSize={10.5} fill="var(--muted)">
          Training Steps (Checker Pass Rate %)
        </text>

        {SCOTTY_REGIMES.map((r) => {
          const isSel = r.id === selectedId;
          const d = r.curve
            .map((val, idx) => `${idx === 0 ? "M" : "L"}${xOf(idx).toFixed(1)},${yOf(val).toFixed(1)}`)
            .join(" ");
          return (
            <g key={r.id} style={{ cursor: "pointer" }} onClick={() => setSelectedId(r.id)}>
              <path
                d={d}
                fill="none"
                stroke={r.stroke}
                strokeWidth={isSel ? 3.2 : 1.9}
                strokeOpacity={isSel ? 1 : 0.45}
                strokeDasharray={r.dashed ? "5 4" : undefined}
              />
              <circle
                cx={xOf(6)}
                cy={yOf(r.curve[6])}
                r={isSel ? 4.8 : 3}
                fill={r.stroke}
                stroke="var(--paper)"
                strokeWidth={1.5}
              />
            </g>
          );
        })}

        {/* Divergence label */}
        <text
          x={xOf(6) - 4}
          y={yOf(14) - 8}
          textAnchor="end"
          fontSize={10}
          fontWeight={700}
          fill="var(--hold)"
          fontFamily="ui-monospace, monospace"
        >
          no-fix collapses
        </text>

        {/* Right panel: relative rollout throughput */}
        <text x={barAreaX} y={pad.top - 4} fontSize={10.5} fontWeight={700} fill="var(--ink)">
          Step Throughput (x)
        </text>
        {SCOTTY_REGIMES.map((r, i) => {
          const y = pad.top + 14 + i * 44;
          const isSel = r.id === selectedId;
          const bw = (r.throughputX / 3.0) * barAreaW;
          return (
            <g key={`bar-${r.id}`} style={{ cursor: "pointer" }} onClick={() => setSelectedId(r.id)}>
              <text x={barAreaX} y={y} fontSize={10.5} fontWeight={isSel ? 700 : 500} fill="var(--ink)">
                {r.shortLabel}
              </text>
              <rect
                x={barAreaX}
                y={y + 6}
                width={barAreaW}
                height={12}
                rx={3}
                fill="var(--sand)"
              />
              <rect
                x={barAreaX}
                y={y + 6}
                width={bw}
                height={12}
                rx={3}
                fill={r.stroke}
                fillOpacity={isSel ? 1 : 0.55}
              />
              <text
                x={barAreaX + bw + 5}
                y={y + 16}
                fontSize={10}
                fontFamily="ui-monospace, monospace"
                fill="var(--muted)"
              >
                {r.throughputX.toFixed(1)}x
              </text>
            </g>
          );
        })}
      </svg>

      <div
        style={{
          marginTop: 10,
          padding: "10px 12px",
          background: "var(--sand)",
          borderRadius: "var(--radius-inner)",
          borderLeft: `3px solid ${selected.stroke}`,
          display: "flex",
          flexWrap: "wrap",
          justifyContent: "space-between",
          gap: 8,
          alignItems: "center",
        }}
      >
        <div style={{ flex: "1 1 280px" }}>
          <div style={{ fontSize: 13, fontWeight: 700, color: "var(--ink)" }}>
            {selected.label} — {selected.status}
          </div>
          <div style={{ fontSize: 12.5, color: "var(--muted)", marginTop: 2 }}>{selected.mechanism}</div>
        </div>
        <div style={{ fontFamily: "ui-monospace, monospace", fontSize: 12, color: "var(--ink)", textAlign: "right" }}>
          <div>Final pass: {selected.finalPassPct}%</div>
          <div>Throughput: {selected.throughputX.toFixed(1)}x</div>
        </div>
      </div>
    </div>
  );
}

/* ============================================================================
 * Chart 4: FundamentalLimitsMatrix (6 Limits x 4 Planes + 4 Plane 2.5D Cards)
 * ========================================================================== */

const FALLBACK_MATRIX_COUNTS: Record<string, Record<string, number>> = {
  information: { plane1: 3, plane2: 1, plane3: 1, plane4: 1 },
  waiting_or_movement: { plane1: 2, plane2: 1, plane3: 2, plane4: 0 },
  feedback_or_delay: { plane1: 1, plane2: 1, plane3: 3, plane4: 0 },
  sample_support: { plane1: 0, plane2: 3, plane3: 1, plane4: 1 },
  boundary_constraint: { plane1: 3, plane2: 2, plane3: 0, plane4: 2 },
  incentive_or_proxy_gap: { plane1: 0, plane2: 2, plane3: 1, plane4: 2 },
};

export function FundamentalLimitsMatrix({
  lectures,
  compact = false,
}: {
  lectures?: LectureSummaryItem[];
  compact?: boolean;
}) {
  const [activePlane, setActivePlane] = useState<string>("all");
  const [activeLimit, setActiveLimit] = useState<string>("all");

  const { counts, totalMapped } = useMemo(() => {
    if (!lectures || lectures.length === 0) {
      let total = 0;
      for (const l of FUNDAMENTAL_LIMITS) {
        for (const p of FOUR_PLANES) {
          total += FALLBACK_MATRIX_COUNTS[l.key]?.[p.id] ?? 0;
        }
      }
      return { counts: FALLBACK_MATRIX_COUNTS, totalMapped: total };
    }

    const map: Record<string, Record<string, number>> = {};
    for (const l of FUNDAMENTAL_LIMITS) {
      map[l.key] = { plane1: 0, plane2: 0, plane3: 0, plane4: 0 };
    }
    for (const lec of lectures) {
      const pId = normalizePlaneId(lec.plane);
      const lKey = normalizeLimitKey(lec.fundamental_limit);
      map[lKey][pId] = (map[lKey][pId] ?? 0) + 1;
    }
    return { counts: map, totalMapped: lectures.length };
  }, [lectures]);

  const maxCell = useMemo(() => {
    let m = 1;
    for (const l of FUNDAMENTAL_LIMITS) {
      for (const p of FOUR_PLANES) {
        const v = counts[l.key]?.[p.id] ?? 0;
        if (v > m) m = v;
      }
    }
    return m;
  }, [counts]);

  return (
    <div
      style={{
        background: "var(--paper)",
        border: "1px solid var(--line)",
        borderRadius: "var(--radius)",
        padding: compact ? "14px 16px" : "18px 20px",
      }}
    >
      <div style={{ display: "flex", flexWrap: "wrap", justifyContent: "space-between", gap: 10, alignItems: "center", marginBottom: 12 }}>
        <div>
          <div style={{ display: "flex", alignItems: "center", gap: 8, flexWrap: "wrap" }}>
            <h4 style={{ margin: 0, fontSize: compact ? 14 : 16, color: "var(--ink)" }}>
              Why Every Agent Failure Hits a Hard Limit — and Which Layer Stops It
            </h4>
            <StatusTag kind="public">Course Coverage</StatusTag>
          </div>
          <p style={{ margin: "4px 0 0", fontSize: 12.5, color: "var(--muted)" }}>
            Every CMU 11-768 lecture and assignment bottoms out in a physical or information bottleneck. Click any layer card or limit chip to inspect coverage.
          </p>
        </div>

        {(activePlane !== "all" || activeLimit !== "all") && (
          <Button
            variant="quiet"
            size="sm"
            onClick={() => {
              setActivePlane("all");
              setActiveLimit("all");
            }}
          >
            Reset highlights
          </Button>
        )}
      </div>

      {/* Interactive Matrix Table */}
      <div style={{ overflowX: "auto" }}>
        <table
          style={{
            width: "100%",
            borderCollapse: "collapse",
            fontSize: 12.5,
          }}
        >
          <thead>
            <tr style={{ background: "var(--table-head)", color: "var(--on-table-head)" }}>
              <th style={{ textAlign: "left", padding: "8px 10px", borderBottom: "1px solid var(--line)" }}>
                Fundamental Limit
              </th>
              {FOUR_PLANES.map((p) => (
                <th
                  key={p.id}
                  style={{
                    textAlign: "center",
                    padding: "8px 8px",
                    borderBottom: "1px solid var(--line)",
                    cursor: "pointer",
                    color: activePlane === p.id ? "var(--rust)" : "var(--on-table-head)",
                  }}
                  onClick={() => setActivePlane(activePlane === p.id ? "all" : p.id)}
                >
                  {p.shortLabel}
                </th>
              ))}
              <th style={{ textAlign: "right", padding: "8px 10px", borderBottom: "1px solid var(--line)" }}>
                Total
              </th>
            </tr>
          </thead>
          <tbody>
            {FUNDAMENTAL_LIMITS.map((lim) => {
              const rowTotal = FOUR_PLANES.reduce((acc, p) => acc + (counts[lim.key]?.[p.id] ?? 0), 0);
              const isRowActive = activeLimit === "all" || activeLimit === lim.key;
              return (
                <tr
                  key={lim.key}
                  style={{
                    opacity: isRowActive ? 1 : 0.45,
                    borderBottom: "1px solid var(--line)",
                    cursor: "pointer",
                  }}
                  onClick={() => setActiveLimit(activeLimit === lim.key ? "all" : lim.key)}
                >
                  <td style={{ padding: "8px 10px", fontWeight: 600, color: "var(--ink)" }}>
                    <div>{lim.label}</div>
                    {!compact && (
                      <div style={{ fontSize: 11, fontWeight: 400, color: "var(--muted)" }}>{lim.courseAnchor}</div>
                    )}
                  </td>
                  {FOUR_PLANES.map((p) => {
                    const val = counts[lim.key]?.[p.id] ?? 0;
                    const intensity = val / maxCell;
                    const isPlaneHighlighted = activePlane === "all" || activePlane === p.id;
                    return (
                      <td
                        key={p.id}
                        style={{
                          textAlign: "center",
                          padding: "8px 6px",
                          opacity: isPlaneHighlighted ? 1 : 0.35,
                        }}
                      >
                        <span
                          style={{
                            display: "inline-flex",
                            alignItems: "center",
                            justifyContent: "center",
                            minWidth: 30,
                            height: 24,
                            borderRadius: "var(--radius-inner)",
                            fontFamily: "ui-monospace, monospace",
                            fontWeight: val > 0 ? 700 : 400,
                            background:
                              val === 0
                                ? "transparent"
                                : intensity > 0.65
                                  ? "var(--rust)"
                                  : "var(--peach-soft)",
                            color:
                              val === 0
                                ? "var(--muted)"
                                : intensity > 0.65
                                  ? "var(--on-rust)"
                                  : "var(--ink)",
                            border: val === 0 ? "1px dashed var(--line)" : "1px solid var(--line-strong)",
                          }}
                        >
                          {val}
                        </span>
                      </td>
                    );
                  })}
                  <td
                    style={{
                      textAlign: "right",
                      padding: "8px 10px",
                      fontFamily: "ui-monospace, monospace",
                      fontWeight: 700,
                      color: "var(--ink)",
                    }}
                  >
                    {rowTotal}
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>

      {/* 4 Plane 2.5D Isometric Cards */}
      {!compact && (
        <div
          style={{
            display: "grid",
            gridTemplateColumns: "repeat(auto-fit, minmax(220px, 1fr))",
            gap: 12,
            marginTop: 16,
          }}
        >
          {FOUR_PLANES.map((p) => {
            const isSelected = activePlane === p.id;
            const planeTotal = FUNDAMENTAL_LIMITS.reduce(
              (acc, l) => acc + (counts[l.key]?.[p.id] ?? 0),
              0,
            );
            return (
              <div
                key={p.id}
                role="button"
                tabIndex={0}
                onClick={() => setActivePlane(isSelected ? "all" : p.id)}
                onKeyDown={(e) => {
                  if (e.key === "Enter" || e.key === " ") {
                    e.preventDefault();
                    setActivePlane(isSelected ? "all" : p.id);
                  }
                }}
                style={{
                  border: isSelected ? "2px solid var(--rust)" : "1px solid var(--line)",
                  borderRadius: "var(--radius)",
                  overflow: "hidden",
                  background: isSelected ? "var(--peach-soft)" : "var(--sand)",
                  cursor: "pointer",
                  display: "flex",
                  flexDirection: "column",
                }}
              >
                <div style={{ aspectRatio: "16 / 10", overflow: "hidden", background: "var(--espresso)" }}>
                  <img
                    src={p.illustration}
                    alt={p.alt}
                    loading="lazy"
                    style={{ width: "100%", height: "100%", objectFit: "cover", display: "block" }}
                  />
                </div>
                <div style={{ padding: "10px 12px" }}>
                  <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: 6 }}>
                    <strong style={{ fontSize: 13, color: "var(--ink)" }}>
                      {p.shortLabel}: {p.title}
                    </strong>
                    <span
                      style={{
                        fontSize: 11,
                        fontFamily: "ui-monospace, monospace",
                        color: "var(--rust)",
                        fontWeight: 700,
                      }}
                    >
                      {planeTotal}
                    </span>
                  </div>
                  <p style={{ margin: "6px 0 0", fontSize: 12, color: "var(--muted)", lineHeight: 1.45 }}>
                    {p.caption}
                  </p>
                </div>
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}

/* ============================================================================
 * FiveCourseVisualAtlas (5 Bespoke 2.5D Coffee-Cream Course Artworks)
 * ========================================================================== */

export function FiveCourseVisualAtlas({
  selectedCourse,
  onSelectCourse,
  compact = false,
}: {
  selectedCourse?: string;
  onSelectCourse?: (slug: string) => void;
  compact?: boolean;
}) {
  return (
    <section
      aria-label="Five-Course Bespoke Visual Atlas"
      style={{ display: "flex", flexDirection: "column", gap: 12 }}
    >
      <div
        style={{
          display: "flex",
          flexWrap: "wrap",
          justifyContent: "space-between",
          alignItems: "baseline",
          gap: 8,
        }}
      >
        <div>
          <h3 style={{ margin: 0, fontSize: compact ? 16 : 18, color: "var(--ink)" }}>
            Bespoke Course Visual Atlas
          </h3>
          <p style={{ margin: "4px 0 0", fontSize: 13, color: "var(--muted)" }}>
            Signature 2.5D Coffee-Cream architectural plates across every first-principles agent engineering course.
          </p>
        </div>
        {onSelectCourse && selectedCourse && selectedCourse !== "all" && (
          <Button variant="quiet" size="sm" onClick={() => onSelectCourse("all")}>
            Show All Courses
          </Button>
        )}
      </div>

      <div
        style={{
          display: "grid",
          gridTemplateColumns: "repeat(auto-fit, minmax(min(100%, 220px), 1fr))",
          gap: 12,
        }}
      >
        {FIVE_COURSE_ARTWORKS.map((course) => {
          const isSelected = selectedCourse === course.slug;
          const interactive = Boolean(onSelectCourse);
          return (
            <figure
              key={course.slug}
              role={interactive ? "button" : undefined}
              tabIndex={interactive ? 0 : undefined}
              aria-pressed={interactive ? isSelected : undefined}
              onClick={
                interactive
                  ? () => onSelectCourse?.(isSelected ? "all" : course.slug)
                  : undefined
              }
              onKeyDown={
                interactive
                  ? (e) => {
                      if (e.key === "Enter" || e.key === " ") {
                        e.preventDefault();
                        onSelectCourse?.(isSelected ? "all" : course.slug);
                      }
                    }
                  : undefined
              }
              style={{
                margin: 0,
                background: isSelected ? "var(--sand)" : "var(--paper)",
                border: isSelected ? "2px solid var(--rust)" : "1px solid var(--line)",
                borderRadius: "var(--radius)",
                overflow: "hidden",
                display: "flex",
                flexDirection: "column",
                cursor: interactive ? "pointer" : "default",
              }}
            >
              <div style={{ aspectRatio: "16 / 10", overflow: "hidden", background: "var(--espresso)" }}>
                <img
                  src={course.src}
                  alt={course.alt}
                  loading="lazy"
                  style={{ width: "100%", height: "100%", objectFit: "cover", display: "block" }}
                />
              </div>
              <figcaption
                style={{
                  padding: "10px 12px",
                  borderTop: "1px solid var(--line)",
                  display: "flex",
                  flexDirection: "column",
                  gap: 4,
                  flex: 1,
                }}
              >
                <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: 6 }}>
                  <span
                    style={{
                      fontFamily: "ui-monospace, monospace",
                      fontSize: 10.5,
                      fontWeight: 700,
                      textTransform: "uppercase",
                      letterSpacing: "0.05em",
                      color: "var(--rust)",
                    }}
                  >
                    {course.code}
                  </span>
                  <span style={{ fontFamily: "ui-monospace, monospace", fontSize: 10.5, color: "var(--muted)" }}>
                    {course.term}
                  </span>
                </div>
                <div style={{ fontSize: 13.5, fontWeight: 700, color: "var(--ink)", lineHeight: 1.25 }}>
                  {course.title}
                </div>
                <div style={{ fontSize: 11.5, fontWeight: 600, color: "var(--muted)" }}>
                  {course.planeFocus}
                </div>
                {!compact && (
                  <p style={{ margin: "4px 0 0", fontSize: 12, color: "var(--muted)", lineHeight: 1.45 }}>
                    {course.caption}
                  </p>
                )}
              </figcaption>
            </figure>
          );
        })}
      </div>
    </section>
  );
}

/* ============================================================================
 * CourseVisualsBoard (Complete Visuals Gallery + 4 Interactive Charts)
 * ========================================================================== */

export function CourseVisualsBoard({
  lectures,
  onJumpToDeck,
}: {
  lectures?: LectureSummaryItem[];
  onJumpToDeck?: () => void;
}) {
  return (
    <section style={{ display: "flex", flexDirection: "column", gap: 18 }}>
      {/* Hero 2.5D Isometric Architecture Frame */}
      <div
        style={{
          background: "var(--paper)",
          border: "1px solid var(--line)",
          borderRadius: "var(--radius)",
          overflow: "hidden",
        }}
      >
        <div
          style={{
            padding: "14px 18px",
            borderBottom: "1px solid var(--line)",
            display: "flex",
            flexWrap: "wrap",
            justifyContent: "space-between",
            alignItems: "center",
            gap: 10,
          }}
        >
          <div>
            <div style={{ display: "flex", alignItems: "center", gap: 8, flexWrap: "wrap" }}>
              <h3 style={{ margin: 0, fontSize: 17, color: "var(--ink)" }}>
                How Safe Execution, Verification, Learning, and Human Trust Fit Together
              </h3>
              <StatusTag kind="public">CMU 11-768 Visual Board</StatusTag>
            </div>
            <p style={{ margin: "4px 0 0", fontSize: 13, color: "var(--muted)" }}>
              {HERO_ILLUSTRATION.caption}
            </p>
          </div>
          {onJumpToDeck && (
            <Button variant="primary" size="sm" onClick={onJumpToDeck}>
              Open Conference Deck
            </Button>
          )}
        </div>
        <div style={{ background: "var(--espresso)", maxHeight: 380, overflow: "hidden" }}>
          <img
            src={HERO_ILLUSTRATION.src}
            alt={HERO_ILLUSTRATION.alt}
            style={{ width: "100%", height: "100%", maxHeight: 380, objectFit: "cover", display: "block" }}
          />
        </div>
      </div>

      {/* Bespoke Course Visual Atlas */}
      <FiveCourseVisualAtlas />

      {/* Interactive SVG Charts Grid */}
      <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(460px, 1fr))", gap: 16 }}>
        <KvCacheSavingsChart />
        <PassKReliabilityChart />
      </div>

      <AsyncStalenessChart />
      <FundamentalLimitsMatrix lectures={lectures} />
    </section>
  );
}

/* ============================================================================
 * Slide Dynamic Visual Renderer
 * ========================================================================== */

function SlideVisualStage({
  slide,
  deck,
  lectures,
}: {
  slide: ConferenceSlide;
  deck: ConferenceDeckData;
  lectures?: LectureSummaryItem[];
}) {
  const vt = slide.visual_type;

  const illustrationMap: Record<string, { src: string; alt: string; caption: string }> = {
    hero_25d: HERO_ILLUSTRATION,
    plane1_25d: {
      src: FOUR_PLANES[0].illustration,
      alt: FOUR_PLANES[0].alt,
      caption: slide.visual_caption ?? FOUR_PLANES[0].caption,
    },
    plane2_25d: {
      src: FOUR_PLANES[1].illustration,
      alt: FOUR_PLANES[1].alt,
      caption: slide.visual_caption ?? FOUR_PLANES[1].caption,
    },
    plane3_25d: {
      src: FOUR_PLANES[2].illustration,
      alt: FOUR_PLANES[2].alt,
      caption: slide.visual_caption ?? FOUR_PLANES[2].caption,
    },
    plane4_25d: {
      src: FOUR_PLANES[3].illustration,
      alt: FOUR_PLANES[3].alt,
      caption: slide.visual_caption ?? FOUR_PLANES[3].caption,
    },
  };

  if (illustrationMap[vt]) {
    const item = illustrationMap[vt];
    return (
      <figure
        style={{
          margin: 0,
          border: "1px solid var(--line)",
          borderRadius: "var(--radius)",
          overflow: "hidden",
          background: "var(--sand)",
          display: "flex",
          flexDirection: "column",
          height: "100%",
        }}
      >
        <div style={{ flex: 1, minHeight: 210, overflow: "hidden", background: "var(--espresso)" }}>
          <img
            src={item.src}
            alt={item.alt}
            style={{ width: "100%", height: "100%", objectFit: "cover", display: "block" }}
          />
        </div>
        <figcaption
          style={{
            padding: "9px 12px",
            fontSize: 12,
            color: "var(--muted)",
            borderTop: "1px solid var(--line)",
            lineHeight: 1.4,
          }}
        >
          {item.caption}
        </figcaption>
      </figure>
    );
  }

  if (vt === "chart_kv_cache") {
    return <KvCacheSavingsChart compact />;
  }
  if (vt === "chart_pass_k") {
    return <PassKReliabilityChart compact />;
  }
  if (vt === "chart_async_rl") {
    return <AsyncStalenessChart compact />;
  }
  if (vt === "chart_limits_matrix") {
    return <FundamentalLimitsMatrix compact lectures={lectures} />;
  }

  if (vt === "five_whys_ladder") {
    return (
      <div
        style={{
          background: "var(--sand)",
          border: "1px solid var(--line)",
          borderRadius: "var(--radius)",
          padding: "14px 16px",
          display: "flex",
          flexDirection: "column",
          gap: 8,
          height: "100%",
          justifyContent: "center",
        }}
      >
        <div style={{ fontSize: 12, fontWeight: 700, textTransform: "uppercase", color: "var(--rust)", letterSpacing: "0.06em" }}>
          5-Rung Why-Ladder Discipline
        </div>
        {FIVE_WHYS_RUNGS.map((r, idx) => (
          <div
            key={r.rung}
            style={{
              display: "grid",
              gridTemplateColumns: "68px minmax(0, 1fr)",
              gap: 10,
              alignItems: "center",
              background: "var(--paper)",
              border: "1px solid var(--line)",
              borderLeft: `4px solid ${idx === 2 ? "var(--rust)" : "var(--espresso)"}`,
              borderRadius: "var(--radius-inner)",
              padding: "8px 10px",
            }}
          >
            <span style={{ fontFamily: "ui-monospace, monospace", fontSize: 11, fontWeight: 700, color: "var(--rust)" }}>
              {r.rung}
            </span>
            <div>
              <div style={{ fontSize: 13, fontWeight: 700, color: "var(--ink)" }}>{r.label}</div>
              <div style={{ fontSize: 12, color: "var(--muted)" }}>{r.detail}</div>
            </div>
          </div>
        ))}
      </div>
    );
  }

  if (vt === "durable_laws_board") {
    const laws = deck.durable_laws && deck.durable_laws.length > 0 ? deck.durable_laws : DEFAULT_DURABLE_LAWS;
    return (
      <div
        style={{
          display: "grid",
          gridTemplateColumns: "repeat(auto-fit, minmax(200px, 1fr))",
          gap: 10,
          height: "100%",
          alignContent: "center",
        }}
      >
        {laws.map((law, i) => {
          const lim = limitMetaFor(law.limit);
          return (
            <div
              key={law.title}
              style={{
                background: "var(--sand)",
                border: "1px solid var(--line)",
                borderTop: "3px solid var(--rust)",
                borderRadius: "var(--radius-inner)",
                padding: "11px 12px",
                display: "flex",
                flexDirection: "column",
                gap: 6,
              }}
            >
              <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: 6 }}>
                <span style={{ fontFamily: "ui-monospace, monospace", fontSize: 11, fontWeight: 700, color: "var(--rust)" }}>
                  LAW {law.number ?? i + 1}
                </span>
                <StatusTag kind={lim.tagKind}>{lim.label}</StatusTag>
              </div>
              <div style={{ fontSize: 13.5, fontWeight: 700, color: "var(--ink)" }}>{law.title}</div>
              <div style={{ fontSize: 12, color: "var(--muted)", lineHeight: 1.4 }}>{law.mechanism}</div>
            </div>
          );
        })}
      </div>
    );
  }

  return (
    <figure
      style={{
        margin: 0,
        border: "1px solid var(--line)",
        borderRadius: "var(--radius)",
        overflow: "hidden",
        background: "var(--sand)",
      }}
    >
      <img
        src={HERO_ILLUSTRATION.src}
        alt={HERO_ILLUSTRATION.alt}
        style={{ width: "100%", height: "100%", objectFit: "cover", display: "block" }}
      />
    </figure>
  );
}

/* ============================================================================
 * ConferenceDeckPresenter (16-Slide Widescreen Deck with Keyboard & Print)
 * ========================================================================== */

export function ConferenceDeckPresenter({
  deck,
  lecturesCount,
  lectures,
  onJumpToWhitepaper,
}: {
  deck: ConferenceDeckData;
  lecturesCount: number;
  lectures?: LectureSummaryItem[];
  onJumpToWhitepaper?: () => void;
}) {
  const allSlides = deck.slides ?? [];
  const [selectedAct, setSelectedAct] = useState<string>("All Acts");
  const [slideIdx, setSlideIdx] = useState<number>(0);
  const [showNotes, setShowNotes] = useState<boolean>(true);

  const acts = useMemo(() => {
    const seen = new Set<string>();
    for (const s of allSlides) {
      if (s.act) seen.add(s.act);
    }
    return ["All Acts", ...Array.from(seen)];
  }, [allSlides]);

  const visibleSlides = useMemo(() => {
    if (selectedAct === "All Acts") return allSlides;
    return allSlides.filter((s) => s.act === selectedAct);
  }, [allSlides, selectedAct]);

  const safeIdx = Math.min(slideIdx, Math.max(0, visibleSlides.length - 1));
  const currentSlide = visibleSlides[safeIdx];

  useEffect(() => {
    const handleKeyDown = (e: KeyboardEvent) => {
      const target = e.target as HTMLElement | null;
      if (
        target &&
        (target.tagName === "INPUT" || target.tagName === "TEXTAREA" || target.tagName === "SELECT")
      ) {
        return;
      }
      if (e.key === "ArrowRight") {
        setSlideIdx((prev) => Math.min(prev + 1, Math.max(0, visibleSlides.length - 1)));
      } else if (e.key === "ArrowLeft") {
        setSlideIdx((prev) => Math.max(prev - 1, 0));
      }
    };
    window.addEventListener("keydown", handleKeyDown);
    return () => window.removeEventListener("keydown", handleKeyDown);
  }, [visibleSlides.length]);

  if (!currentSlide) {
    return (
      <div
        id="conference-deck-presenter"
        style={{
          padding: 24,
          background: "var(--paper)",
          border: "1px solid var(--line)",
          borderRadius: "var(--radius)",
          color: "var(--muted)",
        }}
      >
        No slides available in this conference deck.
      </div>
    );
  }

  const limitInfo = currentSlide.fundamental_limit ? limitMetaFor(currentSlide.fundamental_limit) : null;

  return (
    <section id="conference-deck-presenter" style={{ display: "flex", flexDirection: "column", gap: 14 }}>
      {/* 3-Deck & 2-Whitepaper Distributable Studio Strip */}
      <DistributableStudioStrip idPrefix="deck" />

      {/* Deck Controls Header */}
      <div
        style={{
          background: "var(--paper)",
          border: "1px solid var(--line)",
          borderRadius: "var(--radius)",
          padding: "14px 18px",
          display: "flex",
          flexWrap: "wrap",
          justifyContent: "space-between",
          alignItems: "center",
          gap: 12,
        }}
      >
        <div>
          <div style={{ display: "flex", alignItems: "center", gap: 8, flexWrap: "wrap" }}>
            <h2 style={{ margin: 0, fontSize: 18, color: "var(--ink)" }}>
              {deck.title ?? deck.deck_title ?? "Conference Keynote Deck"}
            </h2>
            <StatusTag kind="public">
              Slide {currentSlide.slide_number} / {allSlides.length || deck.total_slides || 16}
            </StatusTag>
            <StatusTag kind="reading">{lecturesCount} Lectures Indexed</StatusTag>
          </div>
          {(deck.subtitle ?? deck.deck_subtitle) && (
            <p style={{ margin: "4px 0 0", fontSize: 13, color: "var(--muted)" }}>
              {deck.subtitle ?? deck.deck_subtitle}
            </p>
          )}
        </div>

        <ButtonRow label="Deck actions">
          {onJumpToWhitepaper && (
            <Button variant="quiet" size="sm" onClick={onJumpToWhitepaper}>
              Read Whitepaper
            </Button>
          )}
          <Button variant="secondary" size="sm" onClick={() => setShowNotes((v) => !v)}>
            {showNotes ? "Hide Speaker Notes" : "Show Speaker Notes"}
          </Button>
          <a
            href="/exports/cmu-11768-conference-deck.html"
            target="_blank"
            rel="noopener noreferrer"
            style={{
              display: "inline-flex",
              alignItems: "center",
              padding: "6px 12px",
              borderRadius: "var(--radius-inner, 8px)",
              border: "1px solid var(--line, #DCD3C4)",
              background: "var(--sand, #EFE6D8)",
              color: "var(--ink, #2A211C)",
              fontSize: 12.5,
              fontWeight: 600,
              textDecoration: "none",
            }}
          >
            Standalone Offline HTML ↗
          </a>
          <Button variant="primary" size="sm" onClick={() => window.print()}>
            Print / Export Slides
          </Button>
        </ButtonRow>
      </div>

      {/* Collapsible Plain-English Glossary (8 Core Terms) */}
      <PlainEnglishGlossaryStrip idPrefix="deck" />

      {/* Act Filter Chips */}
      <div style={{ display: "flex", flexWrap: "wrap", gap: 6, alignItems: "center" }}>
        {acts.map((act) => {
          const active = act === selectedAct;
          return (
            <button
              key={act}
              type="button"
              onClick={() => {
                setSelectedAct(act);
                setSlideIdx(0);
              }}
              style={{
                padding: "5px 12px",
                fontSize: 12,
                fontWeight: active ? 700 : 500,
                borderRadius: 999,
                border: active ? "1.5px solid var(--rust)" : "1px solid var(--line)",
                background: active ? "var(--rust)" : "var(--paper)",
                color: active ? "var(--on-rust)" : "var(--ink)",
              }}
            >
              {act}
            </button>
          );
        })}
        <span style={{ marginLeft: "auto", fontSize: 11.5, color: "var(--muted)", fontFamily: "ui-monospace, monospace" }}>
          Use ← / → arrow keys to step
        </span>
      </div>

      {/* 16:9 Widescreen Slide Stage */}
      <article
        aria-live="polite"
        style={{
          background: "var(--paper)",
          border: "1.5px solid var(--line-strong)",
          borderRadius: "var(--radius)",
          aspectRatio: "16 / 9",
          minHeight: 440,
          padding: "22px 26px",
          display: "flex",
          flexDirection: "column",
          justifyContent: "space-between",
          gap: 16,
          boxShadow: "var(--shadow-float)",
        }}
      >
        {/* Top bar inside slide */}
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start", gap: 12, borderBottom: "1px solid var(--line)", paddingBottom: 12 }}>
          <div>
            <div style={{ display: "flex", alignItems: "center", gap: 8, flexWrap: "wrap", marginBottom: 4 }}>
              <span
                style={{
                  fontFamily: "ui-monospace, monospace",
                  fontSize: 11,
                  fontWeight: 700,
                  textTransform: "uppercase",
                  letterSpacing: "0.08em",
                  color: "var(--rust)",
                }}
              >
                {currentSlide.act}
              </span>
              {limitInfo && <StatusTag kind={limitInfo.tagKind}>{limitInfo.label}</StatusTag>}
            </div>
            <h3 style={{ margin: 0, fontSize: 22, lineHeight: 1.2, color: "var(--ink)" }}>
              {currentSlide.title}
            </h3>
            {currentSlide.subtitle && (
              <p style={{ margin: "4px 0 0", fontSize: 13.5, color: "var(--muted)" }}>{currentSlide.subtitle}</p>
            )}
          </div>

          <div
            style={{
              fontFamily: "ui-monospace, monospace",
              fontSize: 12,
              fontWeight: 700,
              color: "var(--muted)",
              whiteSpace: "nowrap",
            }}
          >
            {String(currentSlide.slide_number).padStart(2, "0")} / {String(allSlides.length).padStart(2, "0")}
          </div>
        </div>

        {/* Main 2-column Slide Body */}
        <div
          style={{
            flex: 1,
            display: "grid",
            gridTemplateColumns: "minmax(260px, 0.92fr) minmax(320px, 1.28fr)",
            gap: 20,
            alignItems: "stretch",
            minHeight: 0,
          }}
        >
          {/* Left column: plain-language takeaway + bullets + key metric */}
          <div style={{ display: "flex", flexDirection: "column", justifyContent: "space-between", gap: 12 }}>
            <div style={{ display: "flex", flexDirection: "column", gap: 10 }}>
              {(currentSlide.headline_thesis ?? currentSlide.plain_english_takeaway) && (
                <div
                  style={{
                    background: "var(--sand)",
                    borderLeft: "3px solid var(--rust)",
                    padding: "10px 12px",
                    borderRadius: "var(--radius-inner)",
                    fontSize: 13.5,
                    lineHeight: 1.45,
                    color: "var(--ink)",
                  }}
                >
                  {currentSlide.headline_thesis ?? currentSlide.plain_english_takeaway}
                </div>
              )}

              {currentSlide.deep_why_callout && (
                <div
                  style={{
                    background: "var(--paper)",
                    border: "1px dashed var(--line)",
                    padding: "8px 11px",
                    borderRadius: "var(--radius-inner)",
                    fontSize: 12.5,
                    lineHeight: 1.4,
                    color: "var(--muted)",
                  }}
                >
                  <strong style={{ color: "var(--rust)" }}>Deep Why: </strong>
                  {currentSlide.deep_why_callout}
                </div>
              )}

              {currentSlide.bullets && currentSlide.bullets.length > 0 && (
                <ul style={{ margin: 0, paddingLeft: 18, display: "flex", flexDirection: "column", gap: 7, fontSize: 13, lineHeight: 1.45, color: "var(--ink)" }}>
                  {currentSlide.bullets.map((b, i) => (
                    <li key={i}>{b}</li>
                  ))}
                </ul>
              )}
            </div>

            {(currentSlide.key_stat ?? currentSlide.key_metric) && (
              <div
                style={{
                  background: "var(--espresso)",
                  color: "var(--on-espresso)",
                  padding: "10px 14px",
                  borderRadius: "var(--radius-inner)",
                  display: "flex",
                  justifyContent: "space-between",
                  alignItems: "baseline",
                  gap: 12,
                }}
              >
                <div>
                  <div style={{ fontSize: 11, textTransform: "uppercase", letterSpacing: "0.06em", color: "var(--on-espresso-muted)" }}>
                    {(currentSlide.key_stat ?? currentSlide.key_metric)?.label}
                  </div>
                  {(currentSlide.key_stat ?? currentSlide.key_metric)?.source && (
                    <div style={{ fontSize: 11, color: "var(--peach)", marginTop: 2 }}>
                      {(currentSlide.key_stat ?? currentSlide.key_metric)?.source}
                    </div>
                  )}
                </div>
                <div style={{ fontSize: 22, fontWeight: 700, fontFamily: "ui-monospace, monospace", color: "var(--peach)" }}>
                  {(currentSlide.key_stat ?? currentSlide.key_metric)?.value}
                </div>
              </div>
            )}
          </div>

          {/* Right column: Dynamic visual stage */}
          <div style={{ minWidth: 0, display: "flex", flexDirection: "column" }}>
            <SlideVisualStage slide={currentSlide} deck={deck} lectures={lectures} />
          </div>
        </div>

        {/* Footer inside slide */}
        <div
          style={{
            display: "flex",
            justifyContent: "space-between",
            alignItems: "center",
            borderTop: "1px solid var(--line)",
            paddingTop: 8,
            fontSize: 11.5,
            color: "var(--muted)",
            fontFamily: "ui-monospace, monospace",
          }}
        >
          <span>{deck.course_code ?? "CMU 11-768"} · Signal-Desk First-Principles Deck</span>
          <span>
            {currentSlide.lecture_refs && currentSlide.lecture_refs.length > 0
              ? `Lectures: ${currentSlide.lecture_refs.map((n) => `L${n}`).join(", ")}`
              : `Visual: ${currentSlide.visual_type}`}
          </span>
        </div>
      </article>

      {/* Slide Navigation Controls + Quick Jump Dots */}
      <div
        style={{
          display: "flex",
          flexWrap: "wrap",
          justifyContent: "space-between",
          alignItems: "center",
          gap: 10,
        }}
      >
        <Button
          variant="secondary"
          size="sm"
          disabled={safeIdx === 0}
          onClick={() => setSlideIdx((prev) => Math.max(prev - 1, 0))}
        >
          ← Previous Slide
        </Button>

        <div style={{ display: "flex", flexWrap: "wrap", gap: 4, justifyContent: "center" }}>
          {visibleSlides.map((s, idx) => (
            <button
              key={s.slide_number}
              type="button"
              aria-label={`Jump to Slide ${s.slide_number}: ${s.title}`}
              onClick={() => setSlideIdx(idx)}
              style={{
                minWidth: 28,
                height: 26,
                fontSize: 11,
                fontFamily: "ui-monospace, monospace",
                fontWeight: idx === safeIdx ? 700 : 500,
                borderRadius: "var(--radius-inner)",
                border: idx === safeIdx ? "1.5px solid var(--rust)" : "1px solid var(--line)",
                background: idx === safeIdx ? "var(--rust)" : "var(--paper)",
                color: idx === safeIdx ? "var(--on-rust)" : "var(--ink)",
              }}
            >
              {s.slide_number}
            </button>
          ))}
        </div>

        <Button
          variant="secondary"
          size="sm"
          disabled={safeIdx >= visibleSlides.length - 1}
          onClick={() => setSlideIdx((prev) => Math.min(prev + 1, visibleSlides.length - 1))}
        >
          Next Slide →
        </Button>
      </div>

      {/* Presenter Speaker Notes Drawer */}
      {showNotes && (
        <div
          style={{
            background: "var(--sand)",
            border: "1px solid var(--line)",
            borderRadius: "var(--radius)",
            padding: "12px 16px",
          }}
        >
          <div style={{ fontSize: 11, fontWeight: 700, textTransform: "uppercase", letterSpacing: "0.08em", color: "var(--rust)", marginBottom: 4 }}>
            Presenter Speaker Notes — Slide {currentSlide.slide_number}
          </div>
          <p style={{ margin: 0, fontSize: 13, lineHeight: 1.55, color: "var(--ink)" }}>
            {currentSlide.speaker_notes ||
              currentSlide.plain_english_takeaway ||
              "Walk through the causal mechanism first, name the fundamental limit, and show the disproof condition before citing numbers."}
          </p>
        </div>
      )}
    </section>
  );
}

/* ============================================================================
 * WhitepaperStudio (Executive Whitepaper + 5 2.5D Illustrations + 4 Charts)
 * ========================================================================== */

export function WhitepaperStudio({
  deck,
  lectures,
  onJumpToDeck,
}: {
  deck: ConferenceDeckData;
  lectures: LectureSummaryItem[];
  onJumpToDeck?: () => void;
}) {
  const [readingProgress, setReadingProgress] = useState<number>(0);

  useEffect(() => {
    const updateProgress = () => {
      const scrollable = document.documentElement.scrollHeight - window.innerHeight;
      if (scrollable <= 0) {
        setReadingProgress(0);
        return;
      }
      const pct = Math.min(100, Math.max(0, (window.scrollY / scrollable) * 100));
      setReadingProgress(pct);
    };
    updateProgress();
    window.addEventListener("scroll", updateProgress, { passive: true });
    window.addEventListener("resize", updateProgress, { passive: true });
    return () => {
      window.removeEventListener("scroll", updateProgress);
      window.removeEventListener("resize", updateProgress);
    };
  }, []);

  const limitCounts = useMemo(() => {
    const counts: Record<string, number> = {};
    for (const lim of FUNDAMENTAL_LIMITS) counts[lim.key] = 0;
    for (const lec of lectures) {
      const key = normalizeLimitKey(lec.fundamental_limit);
      counts[key] = (counts[key] ?? 0) + 1;
    }
    return counts;
  }, [lectures]);

  const sections = deck.whitepaper_sections ?? [];
  const laws = deck.durable_laws && deck.durable_laws.length > 0 ? deck.durable_laws : DEFAULT_DURABLE_LAWS;

  const jumpLinks = [
    { id: "wp-overview", label: "Overview" },
    { id: "wp-live-math", label: "Live Math Check" },
    { id: "wp-four-planes", label: "Architecture Illustrations" },
    { id: "wp-five-courses", label: "Course Visual Atlas" },
    { id: "wp-charts", label: "Interactive Evidence" },
    { id: "wp-limits-table", label: "Fundamental Limits" },
    ...(sections.length > 0 ? [{ id: "wp-sections", label: "Whitepaper Sections" }] : []),
    { id: "wp-laws", label: "Durable Laws" },
  ];

  const handleJumpToDeck = () => {
    if (onJumpToDeck) {
      onJumpToDeck();
      return;
    }
    const el = document.getElementById("conference-deck-presenter");
    if (el) el.scrollIntoView({ behavior: "smooth" });
  };

  return (
    <article style={{ display: "flex", flexDirection: "column", gap: 22 }}>
      {/* Slim Sticky Whitepaper Reading Progress Bar */}
      <div
        id="whitepaper-reading-progress"
        role="progressbar"
        aria-label="Whitepaper reading progress"
        aria-valuemin={0}
        aria-valuemax={100}
        aria-valuenow={Math.round(readingProgress)}
        style={{
          position: "sticky",
          top: 0,
          zIndex: 20,
          background: "var(--paper, #FAF6F0)",
          border: "1px solid var(--line, #DCD3C4)",
          borderRadius: "var(--radius-inner, 8px)",
          padding: "6px 12px",
          display: "flex",
          alignItems: "center",
          gap: 10,
          boxShadow: "0 2px 8px rgba(42, 33, 28, 0.06)",
        }}
      >
        <span
          style={{
            fontSize: 11,
            fontWeight: 700,
            color: "var(--muted, #5A4D44)",
            textTransform: "uppercase",
            letterSpacing: "0.06em",
            whiteSpace: "nowrap",
          }}
        >
          Whitepaper Progress
        </span>
        <div
          style={{
            flex: 1,
            height: 6,
            background: "var(--sand, #EFE6D8)",
            borderRadius: 999,
            overflow: "hidden",
          }}
        >
          <div
            style={{
              width: `${readingProgress.toFixed(1)}%`,
              height: "100%",
              background: "var(--rust)",
              borderRadius: 999,
              transition: "width 120ms ease-out",
            }}
          />
        </div>
        <span
          style={{
            fontSize: 11.5,
            fontWeight: 700,
            fontFamily: "ui-monospace, monospace",
            color: "var(--rust)",
            minWidth: 34,
            textAlign: "right",
          }}
        >
          {Math.round(readingProgress)}%
        </span>
      </div>

      {/* 3-Deck & 2-Whitepaper Distributable Studio Strip */}
      <DistributableStudioStrip idPrefix="whitepaper" />

      {/* Executive Header */}
      <section
        id="wp-overview"
        style={{
          background: "var(--paper, #FAF6F0)",
          border: "1px solid var(--line)",
          borderRadius: "var(--radius)",
          padding: "20px 24px",
          display: "flex",
          flexDirection: "column",
          alignItems: "stretch",
          gap: 12,
        }}
      >
        <div style={{ display: "flex", flexWrap: "wrap", justifyContent: "space-between", alignItems: "flex-start", gap: 12 }}>
          <div style={{ maxWidth: 740 }}>
            <div style={{ display: "flex", alignItems: "center", gap: 8, flexWrap: "wrap", marginBottom: 6 }}>
              <StatusTag kind="public">{deck.course_code ?? "CMU 11-768"}</StatusTag>
              <StatusTag kind="reading">{lectures.length} Lectures Mapped</StatusTag>
              <StatusTag kind="proposal">{deck.slides.length} Conference Slides</StatusTag>
            </div>
            <h2 style={{ margin: 0, fontSize: 24, lineHeight: 1.2, color: "var(--ink, #2A211C)" }}>
              {deck.whitepaper_title ?? deck.title ?? deck.deck_title ?? "From Prompts to Proof-Carrying Agent Systems"}
            </h2>
            <p style={{ margin: "8px 0 0", fontSize: 14, lineHeight: 1.55, color: "var(--muted, #5A4D44)" }}>
              {deck.whitepaper_abstract ??
                "An evidence-pinned engineering synthesis of CMU 11-768: how frozen-top harnesses, repeatable sandbox checkers, staleness-corrected parallel training, and human approval boundaries resolve the six fundamental limits of production AI agents."}
            </p>
          </div>

          <div style={{ display: "flex", flexWrap: "wrap", gap: 8, alignItems: "center" }}>
            <a
              href="/exports/cmu-11768-whitepaper.html"
              target="_blank"
              rel="noopener noreferrer"
              style={{
                display: "inline-flex",
                alignItems: "center",
                padding: "8px 14px",
                borderRadius: "var(--radius-inner, 8px)",
                border: "1px solid var(--line, #DCD3C4)",
                background: "var(--sand, #EFE6D8)",
                color: "var(--ink, #2A211C)",
                fontSize: 13,
                fontWeight: 600,
                textDecoration: "none",
              }}
            >
              Printable Whitepaper HTML ↗
            </a>
            <Button variant="primary" size="md" onClick={handleJumpToDeck}>
              Open Conference Deck →
            </Button>
          </div>
        </div>

        {/* Jump-to-Section Navigation */}
        <div
          role="navigation"
          aria-label="Whitepaper sections"
          style={{
            display: "flex",
            flexWrap: "wrap",
            gap: 8,
            paddingTop: 12,
            borderTop: "1px solid var(--line)",
          }}
        >
          {jumpLinks.map((link) => (
            <a
              key={link.id}
              href={`#${link.id}`}
              style={{
                padding: "5px 11px",
                fontSize: 12,
                fontWeight: 600,
                borderRadius: 999,
                border: "1px solid var(--line)",
                background: "var(--sand, #EFE6D8)",
                color: "var(--ink, #2A211C)",
                textDecoration: "none",
              }}
            >
              {link.label}
            </a>
          ))}
        </div>
      </section>

      {/* Collapsible Plain-English Glossary (8 Core Terms) */}
      <PlainEnglishGlossaryStrip idPrefix="whitepaper" />

      {/* Embedded Live Math Check (2-Slider Plain-English Widget) */}
      <LiveMathCheckWidget />

      {/* Hero 2.5D Architecture Illustration */}
      <figure
        style={{
          margin: 0,
          background: "var(--paper)",
          border: "1px solid var(--line)",
          borderRadius: "var(--radius)",
          overflow: "hidden",
        }}
      >
        <div style={{ background: "var(--espresso)", maxHeight: 420, overflow: "hidden" }}>
          <img
            src={HERO_ILLUSTRATION.src}
            alt={HERO_ILLUSTRATION.alt}
            style={{ width: "100%", height: "100%", maxHeight: 420, objectFit: "cover", display: "block" }}
          />
        </div>
        <figcaption style={{ padding: "12px 16px", fontSize: 13, color: "var(--muted)", borderTop: "1px solid var(--line)" }}>
          <strong style={{ color: "var(--ink)" }}>Figure 1 — System Overview:</strong> {HERO_ILLUSTRATION.caption}
        </figcaption>
      </figure>

      {/* 4 Plane 2.5D Isometric Illustrations */}
      <section id="wp-four-planes" style={{ display: "flex", flexDirection: "column", gap: 12 }}>
        <div>
          <h3 style={{ margin: 0, fontSize: 18, color: "var(--ink)" }}>
            The Four Operating Planes (2.5D Architectural Plates)
          </h3>
          <p style={{ margin: "4px 0 0", fontSize: 13, color: "var(--muted)" }}>
            Each plate isolates one operational layer so failures can be traced to a specific boundary rather than blamed on model weights alone.
          </p>
        </div>

        <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(300px, 1fr))", gap: 14 }}>
          {FOUR_PLANES.map((p, idx) => (
            <figure
              key={p.id}
              style={{
                margin: 0,
                background: "var(--paper)",
                border: "1px solid var(--line)",
                borderRadius: "var(--radius)",
                overflow: "hidden",
                display: "flex",
                flexDirection: "column",
              }}
            >
              <div style={{ aspectRatio: "16 / 10", overflow: "hidden", background: "var(--espresso)" }}>
                <img
                  src={p.illustration}
                  alt={p.alt}
                  loading="lazy"
                  style={{ width: "100%", height: "100%", objectFit: "cover", display: "block" }}
                />
              </div>
              <figcaption style={{ padding: "12px 14px", borderTop: "1px solid var(--line)", flex: 1 }}>
                <div style={{ fontSize: 13.5, fontWeight: 700, color: "var(--ink)" }}>
                  Figure {idx + 2} — {p.shortLabel}: {p.title}
                </div>
                <p style={{ margin: "6px 0 0", fontSize: 12.5, color: "var(--muted)", lineHeight: 1.5 }}>
                  {p.caption}
                </p>
              </figcaption>
            </figure>
          ))}
        </div>
      </section>

      {/* 5-Course Bespoke 2.5D Coffee-Cream Visual Atlas */}
      <div id="wp-five-courses">
        <FiveCourseVisualAtlas />
      </div>

      {/* 4 Interactive SVG Evidence Charts */}
      <section id="wp-charts" style={{ display: "flex", flexDirection: "column", gap: 14 }}>
        <div>
          <h3 style={{ margin: 0, fontSize: 18, color: "var(--ink)" }}>
            Interactive First-Principles Evidence Charts
          </h3>
          <p style={{ margin: "4px 0 0", fontSize: 13, color: "var(--muted)" }}>
            Drag the sliders or select training regimes below to verify how prefix caching, consecutive-run decay, and async staleness behave under load.
          </p>
        </div>

        <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(460px, 1fr))", gap: 16 }}>
          <KvCacheSavingsChart />
          <PassKReliabilityChart />
        </div>
        <AsyncStalenessChart />
        <FundamentalLimitsMatrix lectures={lectures} />
      </section>

      {/* 6 Fundamental Limits Reference Table */}
      <section
        id="wp-limits-table"
        style={{
          background: "var(--paper)",
          border: "1px solid var(--line)",
          borderRadius: "var(--radius)",
          padding: "18px 20px",
        }}
      >
        <h3 style={{ margin: "0 0 6px", fontSize: 18, color: "var(--ink)" }}>
          The Six Fundamental Limits Across CMU 11-768
        </h3>
        <p style={{ margin: "0 0 12px", fontSize: 13, color: "var(--muted)" }}>
          Every design decision in this course bottoms out in one of six irreducible constraints.
        </p>

        <div style={{ overflowX: "auto" }}>
          <table style={{ width: "100%", borderCollapse: "collapse", fontSize: 13 }}>
            <thead>
              <tr style={{ background: "var(--table-head)", color: "var(--on-table-head)" }}>
                <th style={{ textAlign: "left", padding: "9px 10px", borderBottom: "1px solid var(--line)" }}>Limit</th>
                <th style={{ textAlign: "left", padding: "9px 10px", borderBottom: "1px solid var(--line)" }}>Plain-Language Constraint</th>
                <th style={{ textAlign: "left", padding: "9px 10px", borderBottom: "1px solid var(--line)" }}>Course Mechanism</th>
                <th style={{ textAlign: "right", padding: "9px 10px", borderBottom: "1px solid var(--line)" }}>Lectures</th>
              </tr>
            </thead>
            <tbody>
              {FUNDAMENTAL_LIMITS.map((lim) => (
                <tr key={lim.key} style={{ borderBottom: "1px solid var(--line)" }}>
                  <td style={{ padding: "9px 10px", whiteSpace: "nowrap" }}>
                    <StatusTag kind={lim.tagKind}>{lim.label}</StatusTag>
                  </td>
                  <td style={{ padding: "9px 10px", color: "var(--ink)" }}>{lim.plainRule}</td>
                  <td style={{ padding: "9px 10px", color: "var(--muted)" }}>{lim.courseAnchor}</td>
                  <td
                    style={{
                      padding: "9px 10px",
                      textAlign: "right",
                      fontFamily: "ui-monospace, monospace",
                      fontWeight: 700,
                      color: "var(--ink)",
                    }}
                  >
                    {limitCounts[lim.key] ?? 0}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>

      {/* Optional Data-Driven Whitepaper Sections */}
      {sections.length > 0 && (
        <section id="wp-sections" style={{ display: "flex", flexDirection: "column", gap: 14 }}>
          <h3 style={{ margin: 0, fontSize: 18, color: "var(--ink)" }}>Whitepaper Synthesis Chapters</h3>
          {sections.map((sec) => {
            const lim = sec.fundamental_limit ? limitMetaFor(sec.fundamental_limit) : null;
            return (
              <div
                key={sec.id}
                id={`wp-sec-${sec.id}`}
                style={{
                  background: "var(--paper)",
                  border: "1px solid var(--line)",
                  borderRadius: "var(--radius)",
                  padding: "16px 20px",
                }}
              >
                <div style={{ display: "flex", alignItems: "center", gap: 8, flexWrap: "wrap", marginBottom: 6 }}>
                  {sec.number && (
                    <span style={{ fontFamily: "ui-monospace, monospace", fontSize: 12, fontWeight: 700, color: "var(--rust)" }}>
                      {sec.number}
                    </span>
                  )}
                  <h4 style={{ margin: 0, fontSize: 16, color: "var(--ink)" }}>{sec.title}</h4>
                  {lim && <StatusTag kind={lim.tagKind}>{lim.label}</StatusTag>}
                </div>
                {sec.summary && (
                  <p style={{ margin: "4px 0 8px", fontSize: 13.5, color: "var(--muted)", lineHeight: 1.5 }}>{sec.summary}</p>
                )}
                {sec.body_paragraphs?.map((para, idx) => (
                  <p key={idx} style={{ margin: "6px 0", fontSize: 13.5, color: "var(--ink)", lineHeight: 1.6 }}>
                    {para}
                  </p>
                ))}
                {sec.key_takeaway && (
                  <div
                    style={{
                      marginTop: 10,
                      padding: "9px 12px",
                      background: "var(--sand)",
                      borderLeft: "3px solid var(--rust)",
                      borderRadius: "var(--radius-inner)",
                      fontSize: 13,
                      color: "var(--ink)",
                    }}
                  >
                    <strong>Key Takeaway:</strong> {sec.key_takeaway}
                  </div>
                )}
              </div>
            );
          })}
        </section>
      )}

      {/* Durable Laws Footer + Jump to Deck */}
      <section
        id="wp-laws"
        style={{
          background: "var(--paper)",
          border: "1px solid var(--line)",
          borderRadius: "var(--radius)",
          padding: "18px 20px",
          display: "flex",
          flexDirection: "column",
          gap: 14,
        }}
      >
        <div style={{ display: "flex", flexWrap: "wrap", justifyContent: "space-between", alignItems: "center", gap: 10 }}>
          <div>
            <h3 style={{ margin: 0, fontSize: 18, color: "var(--ink)" }}>Durable Agent Engineering Laws</h3>
            <p style={{ margin: "4px 0 0", fontSize: 13, color: "var(--muted)" }}>
              Architectural invariants that hold across model generations because they follow directly from physical and statistical limits.
            </p>
          </div>
          <Button variant="primary" size="sm" onClick={handleJumpToDeck}>
            Present 16-Slide Deck →
          </Button>
        </div>

        <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(230px, 1fr))", gap: 12 }}>
          {laws.map((law, i) => {
            const lim = limitMetaFor(law.limit);
            return (
              <div
                key={law.title}
                style={{
                  background: "var(--sand)",
                  border: "1px solid var(--line)",
                  borderTop: "3px solid var(--rust)",
                  borderRadius: "var(--radius-inner)",
                  padding: "12px 14px",
                  display: "flex",
                  flexDirection: "column",
                  gap: 6,
                }}
              >
                <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: 6 }}>
                  <span style={{ fontFamily: "ui-monospace, monospace", fontSize: 11, fontWeight: 700, color: "var(--rust)" }}>
                    LAW {law.number ?? i + 1}
                  </span>
                  <StatusTag kind={lim.tagKind}>{lim.label}</StatusTag>
                </div>
                <strong style={{ fontSize: 14, color: "var(--ink)" }}>{law.title}</strong>
                <p style={{ margin: 0, fontSize: 12.5, color: "var(--muted)", lineHeight: 1.5 }}>{law.mechanism}</p>
              </div>
            );
          })}
        </div>
      </section>
    </article>
  );
}
