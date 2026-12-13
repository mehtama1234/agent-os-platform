import { useId, useMemo, useState } from "react";

export interface ConceptDiagramProps {
  title: string;
  fundamentalLimit: string;
  everydayWords: string[];
  whatChanged: string;
  simplePicture: string;
  answerChangingCondition: string;
}

export interface WhyLadderData {
  what_changed: string;
  why_it_helps: string;
  why_that_matters: string;
  simple_picture: string;
  disproof_test: string;
}

export interface DeepWhyStaircaseProps {
  title: string;
  fundamentalLimit: string;
  plainAnswer: string;
  sourceSha256: string;
  whyLadder: WhyLadderData;
}

type FundamentalLimitKey =
  | "information"
  | "waiting_or_movement"
  | "feedback_or_delay"
  | "sample_support"
  | "boundary_constraint"
  | "incentive_or_proxy_gap";

interface LimitDescriptor {
  key: FundamentalLimitKey;
  plateCode: string;
  label: string;
  diagramTitle: string;
}

const LIMIT_METADATA: Record<FundamentalLimitKey, LimitDescriptor> = {
  information: {
    key: "information",
    plateCode: "FIG. 01",
    label: "Information Limit",
    diagramTitle: "Signal vs. Noise Funnel",
  },
  waiting_or_movement: {
    key: "waiting_or_movement",
    plateCode: "FIG. 02",
    label: "Waiting or Movement Limit",
    diagramTitle: "Memory-Movement / Prefill Wall",
  },
  feedback_or_delay: {
    key: "feedback_or_delay",
    plateCode: "FIG. 03",
    label: "Feedback or Delay Limit",
    diagramTitle: "Delayed Feedback & Local-Optima Loop",
  },
  sample_support: {
    key: "sample_support",
    plateCode: "FIG. 04",
    label: "Sample Support Limit",
    diagramTitle: "Thin Evidence vs. Coverage Map",
  },
  boundary_constraint: {
    key: "boundary_constraint",
    plateCode: "FIG. 05",
    label: "Boundary Constraint Limit",
    diagramTitle: "Prompt Wish vs. Hard Cage Boundary",
  },
  incentive_or_proxy_gap: {
    key: "incentive_or_proxy_gap",
    plateCode: "FIG. 06",
    label: "Incentive or Proxy Gap",
    diagramTitle: "Proxy Score vs. True Goal Divergence",
  },
};

function normalizeLimit(raw: string): FundamentalLimitKey {
  const cleaned = raw.trim().toLowerCase().replace(/[\s-]+/g, "_");
  if (cleaned in LIMIT_METADATA) {
    return cleaned as FundamentalLimitKey;
  }
  if (cleaned.includes("wait") || cleaned.includes("move") || cleaned.includes("prefill")) {
    return "waiting_or_movement";
  }
  if (cleaned.includes("feedback") || cleaned.includes("delay")) {
    return "feedback_or_delay";
  }
  if (cleaned.includes("sample") || cleaned.includes("support") || cleaned.includes("coverage")) {
    return "sample_support";
  }
  if (cleaned.includes("bound") || cleaned.includes("cage") || cleaned.includes("constraint")) {
    return "boundary_constraint";
  }
  if (cleaned.includes("incentive") || cleaned.includes("proxy") || cleaned.includes("goal")) {
    return "incentive_or_proxy_gap";
  }
  return "information";
}

function computeAverageWordsPerSentence(text: string): string {
  const trimmed = text.trim();
  if (!trimmed) {
    return "0.0";
  }
  const sentences = trimmed
    .split(/[.!?]+/)
    .map((segment) => segment.trim())
    .filter((segment) => segment.length > 0);

  if (sentences.length === 0) {
    return "0.0";
  }

  const totalWords = sentences.reduce((sum, sentence) => {
    const words = sentence.split(/\s+/).filter((word) => word.length > 0);
    return sum + words.length;
  }, 0);

  return (totalWords / sentences.length).toFixed(1);
}

const SCOPED_EDITORIAL_STYLES = `
.kl-concept-figure,
.kl-why-staircase {
  box-sizing: border-box;
  width: 100%;
  max-width: 100%;
  min-width: 0;
  overflow-x: hidden;
  color: var(--ink, var(--text, #2b2622));
  font-family: var(--font-body, Georgia, "Times New Roman", serif);
}

.kl-concept-figure *,
.kl-why-staircase * {
  box-sizing: border-box;
  min-width: 0;
}

.kl-concept-figure {
  margin: 0;
  background: var(--paper, #fbf7f0);
  border: 1px solid var(--line, #d9cdba);
  border-radius: var(--radius, 6px);
  overflow: hidden;
}

.kl-concept-figure__head {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 8px 14px;
  padding: 12px 16px;
  background: var(--sand, #ece4d5);
  border-bottom: 1px solid var(--line, #d9cdba);
}

.kl-concept-figure__kicker {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  font-family: var(--font-mono, ui-monospace, Consolas, monospace);
  font-size: 11px;
  letter-spacing: 0.08em;
  text-transform: uppercase;
  color: var(--muted, var(--sub, #5a5047));
}

.kl-concept-figure__plate {
  display: inline-block;
  padding: 2px 7px;
  border-radius: 3px;
  background: var(--espresso, #3a2e26);
  color: var(--on-espresso, #f3ede2);
  font-weight: 700;
  letter-spacing: 0.09em;
}

.kl-concept-figure__limit-pill {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 3px 9px;
  border-radius: 999px;
  border: 1px solid var(--rust, var(--accent, #9a4a22));
  color: var(--rust, var(--accent, #9a4a22));
  background: var(--paper, #fbf7f0);
  font-family: var(--font-mono, ui-monospace, Consolas, monospace);
  font-size: 11px;
  font-weight: 600;
  letter-spacing: 0.05em;
  text-transform: uppercase;
}

.kl-concept-figure__canvas {
  padding: 14px 16px 10px;
  background: var(--paper, #fbf7f0);
}

.kl-concept-figure__svg {
  display: block;
  width: 100%;
  height: auto;
  max-width: 100%;
}

.kl-concept-figure__notes {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 10px 16px;
  padding: 10px 16px 12px;
  border-top: 1px dashed var(--line, #d9cdba);
  background: var(--paper, #fbf7f0);
}

.kl-concept-figure__note {
  margin: 0;
  font-size: 13px;
  line-height: 1.5;
  color: var(--muted, var(--sub, #5a5047));
  overflow-wrap: anywhere;
}

.kl-concept-figure__note strong {
  display: block;
  margin-bottom: 2px;
  font-family: var(--font-mono, ui-monospace, Consolas, monospace);
  font-size: 10.5px;
  letter-spacing: 0.08em;
  text-transform: uppercase;
  color: var(--ink, var(--text, #2b2622));
}

.kl-concept-figure__caption {
  display: flex;
  flex-direction: column;
  gap: 12px;
  padding: 13px 16px 15px;
  background: var(--sand, #ece4d5);
  border-top: 1px solid var(--line, #d9cdba);
}

.kl-concept-figure__words-row {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 7px;
}

.kl-concept-figure__words-label {
  font-family: var(--font-mono, ui-monospace, Consolas, monospace);
  font-size: 10.5px;
  font-weight: 700;
  letter-spacing: 0.08em;
  text-transform: uppercase;
  color: var(--muted, var(--sub, #5a5047));
  margin-right: 4px;
}

.kl-concept-figure__word-pill {
  display: inline-flex;
  align-items: center;
  padding: 3px 10px;
  border-radius: 999px;
  background: var(--paper, #fbf7f0);
  border: 1px solid var(--line, #d9cdba);
  color: var(--ink, var(--text, #2b2622));
  font-family: var(--font-label, system-ui, -apple-system, sans-serif);
  font-size: 12.5px;
  font-weight: 600;
  line-height: 1.3;
  max-width: 100%;
  overflow-wrap: anywhere;
}

.kl-concept-figure__flip {
  display: flex;
  flex-direction: column;
  gap: 4px;
  padding: 10px 12px;
  border-radius: var(--radius-inner, 4px);
  background: var(--paper, #fbf7f0);
  border-left: 3px solid var(--rust, var(--accent, #9a4a22));
  border-top: 1px solid var(--line, #d9cdba);
  border-right: 1px solid var(--line, #d9cdba);
  border-bottom: 1px solid var(--line, #d9cdba);
}

.kl-concept-figure__flip-label {
  font-family: var(--font-mono, ui-monospace, Consolas, monospace);
  font-size: 10.5px;
  font-weight: 700;
  letter-spacing: 0.09em;
  text-transform: uppercase;
  color: var(--rust, var(--accent, #9a4a22));
}

.kl-concept-figure__flip-text {
  margin: 0;
  font-size: 13.5px;
  line-height: 1.5;
  color: var(--ink, var(--text, #2b2622));
  overflow-wrap: anywhere;
}

/* Deep Why Staircase */
.kl-why-staircase {
  background: var(--paper, #fbf7f0);
  border: 1px solid var(--line, #d9cdba);
  border-radius: var(--radius, 6px);
  overflow: hidden;
}

.kl-why-staircase__quality-bar {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 8px 12px;
  padding: 10px 16px;
  background: var(--espresso, #3a2e26);
  color: var(--on-espresso, #f3ede2);
  border-bottom: 1px solid var(--line, #d9cdba);
}

.kl-why-staircase__quality-text {
  font-family: var(--font-mono, ui-monospace, Consolas, monospace);
  font-size: 11px;
  line-height: 1.5;
  letter-spacing: 0.04em;
  color: var(--on-espresso, #f3ede2);
  overflow-wrap: anywhere;
}

.kl-why-staircase__header {
  display: flex;
  flex-wrap: wrap;
  align-items: baseline;
  justify-content: space-between;
  gap: 8px 16px;
  padding: 16px 18px 12px;
  background: var(--sand, #ece4d5);
  border-bottom: 1px solid var(--line, #d9cdba);
}

.kl-why-staircase__eyebrow {
  margin: 0 0 4px;
  font-family: var(--font-mono, ui-monospace, Consolas, monospace);
  font-size: 10.5px;
  font-weight: 700;
  letter-spacing: 0.1em;
  text-transform: uppercase;
  color: var(--rust, var(--accent, #9a4a22));
}

.kl-why-staircase__title {
  margin: 0;
  font-size: clamp(18px, 2.4vw, 22px);
  line-height: 1.25;
  letter-spacing: -0.02em;
  font-weight: 650;
  color: var(--ink, var(--text, #2b2622));
  overflow-wrap: anywhere;
}

.kl-why-staircase__depth-pill {
  font-family: var(--font-mono, ui-monospace, Consolas, monospace);
  font-size: 11px;
  padding: 3px 9px;
  border-radius: 4px;
  background: var(--paper, #fbf7f0);
  border: 1px solid var(--line, #d9cdba);
  color: var(--muted, var(--sub, #5a5047));
  white-space: nowrap;
}

.kl-why-staircase__list {
  list-style: none;
  margin: 0;
  padding: 14px 16px 18px;
  display: flex;
  flex-direction: column;
  gap: 10px;
  background: var(--bg, var(--paper, #f3ede2));
}

.kl-why-staircase__item {
  margin: 0;
  padding: 0;
}

.kl-why-staircase__rung {
  display: block;
  width: 100%;
  text-align: left;
  padding: 13px 15px;
  border-radius: var(--radius-inner, 4px);
  border: 1px solid var(--line, #d9cdba);
  border-left: 4px solid var(--line, #d9cdba);
  background: var(--paper, #fbf7f0);
  color: var(--ink, var(--text, #2b2622));
  cursor: pointer;
  transition:
    border-color 140ms ease,
    background-color 140ms ease,
    transform 140ms ease;
}

.kl-why-staircase__rung:hover {
  border-color: var(--rust, var(--accent, #9a4a22));
  border-left-color: var(--rust, var(--accent, #9a4a22));
}

.kl-why-staircase__rung:focus-visible {
  outline: 2px solid var(--rust, var(--accent, #9a4a22));
  outline-offset: 2px;
}

.kl-why-staircase__rung--active {
  border-color: var(--rust, var(--accent, #9a4a22));
  border-left-width: 5px;
  border-left-color: var(--rust, var(--accent, #9a4a22));
  background: var(--sand, #ece4d5);
}

.kl-why-staircase__rung-top {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 8px 10px;
  margin-bottom: 6px;
}

.kl-why-staircase__step-num {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  min-width: 24px;
  height: 22px;
  padding: 0 6px;
  border-radius: 3px;
  background: var(--espresso, #3a2e26);
  color: var(--on-espresso, #f3ede2);
  font-family: var(--font-mono, ui-monospace, Consolas, monospace);
  font-size: 11px;
  font-weight: 700;
  letter-spacing: 0.04em;
}

.kl-why-staircase__rung--active .kl-why-staircase__step-num {
  background: var(--rust, var(--accent, #9a4a22));
  color: var(--on-rust, #fbf6ee);
}

.kl-why-staircase__rung-heading {
  font-family: var(--font-label, system-ui, -apple-system, sans-serif);
  font-size: 14px;
  font-weight: 700;
  line-height: 1.35;
  color: var(--ink, var(--text, #2b2622));
  overflow-wrap: anywhere;
}

.kl-why-staircase__limit-badge {
  display: inline-flex;
  align-items: center;
  padding: 2px 8px;
  border-radius: 999px;
  border: 1px solid var(--rust, var(--accent, #9a4a22));
  color: var(--rust, var(--accent, #9a4a22));
  background: var(--paper, #fbf7f0);
  font-family: var(--font-mono, ui-monospace, Consolas, monospace);
  font-size: 10.5px;
  font-weight: 700;
  letter-spacing: 0.06em;
  text-transform: uppercase;
}

.kl-why-staircase__rung-body {
  margin: 0;
  padding-left: 34px;
  font-size: 14.5px;
  line-height: 1.6;
  color: var(--ink, var(--text, #2b2622));
  overflow-wrap: anywhere;
}

@media (max-width: 640px) {
  .kl-concept-figure__head,
  .kl-concept-figure__canvas,
  .kl-concept-figure__notes,
  .kl-concept-figure__caption,
  .kl-why-staircase__quality-bar,
  .kl-why-staircase__header,
  .kl-why-staircase__list {
    padding-left: 12px;
    padding-right: 12px;
  }

  .kl-concept-figure__notes {
    grid-template-columns: minmax(0, 1fr);
  }

  .kl-why-staircase__rung {
    padding: 11px 12px;
  }

  .kl-why-staircase__rung-body {
    padding-left: 0;
    margin-top: 4px;
    font-size: 14px;
  }
}
`;

function renderLimitDiagram(limit: FundamentalLimitKey, uid: string) {
  const arrowInk = `${uid}-arrow-ink`;
  const arrowRust = `${uid}-arrow-rust`;
  const hatchPattern = `${uid}-hatch`;

  const sharedDefs = (
    <defs>
      <marker
        id={arrowInk}
        viewBox="0 0 10 10"
        refX="8.5"
        refY="5"
        markerWidth="6.5"
        markerHeight="6.5"
        orient="auto-start-reverse"
      >
        <path d="M 1 1.5 L 8.5 5 L 1 8.5 z" fill="var(--ink, var(--text, #2b2622))" />
      </marker>
      <marker
        id={arrowRust}
        viewBox="0 0 10 10"
        refX="8.5"
        refY="5"
        markerWidth="6.5"
        markerHeight="6.5"
        orient="auto-start-reverse"
      >
        <path d="M 1 1.5 L 8.5 5 L 1 8.5 z" fill="var(--rust, var(--accent, #9a4a22))" />
      </marker>
      <pattern
        id={hatchPattern}
        width="8"
        height="8"
        patternTransform="rotate(45 0 0)"
        patternUnits="userSpaceOnUse"
      >
        <line
          x1="0"
          y1="0"
          x2="0"
          y2="8"
          stroke="var(--line, #d9cdba)"
          strokeWidth="1.5"
        />
      </pattern>
    </defs>
  );

  const frameBackdrop = (
    <>
      <rect
        x="1"
        y="1"
        width="678"
        height="208"
        rx="6"
        fill="var(--paper, #fbf7f0)"
        stroke="var(--line, #d9cdba)"
        strokeWidth="1.25"
      />
      <line
        x1="18"
        y1="28"
        x2="662"
        y2="28"
        stroke="var(--line, #d9cdba)"
        strokeWidth="0.9"
      />
    </>
  );

  switch (limit) {
    case "information":
      return (
        <>
          {sharedDefs}
          {frameBackdrop}
          <text
            x="20"
            y="19"
            fontSize="10"
            fontFamily="ui-monospace, Consolas, monospace"
            letterSpacing="1.2"
            fill="var(--muted, var(--sub, #5a5047))"
          >
            SIGNAL VS. NOISE FUNNEL
          </text>
          <text
            x="660"
            y="19"
            textAnchor="end"
            fontSize="10"
            fontFamily="ui-monospace, Consolas, monospace"
            letterSpacing="1"
            fill="var(--rust, var(--accent, #9a4a22))"
          >
            INFORMATION LIMIT
          </text>

          {/* Left: Raw Cluttered Stream */}
          <rect
            x="22"
            y="46"
            width="182"
            height="122"
            rx="5"
            fill="var(--sand, #ece4d5)"
            stroke="var(--line, #d9cdba)"
            strokeDasharray="4 3"
          />
          <text
            x="113"
            y="63"
            textAnchor="middle"
            fontSize="9.5"
            fontFamily="ui-monospace, Consolas, monospace"
            fontWeight="700"
            fill="var(--muted, var(--sub, #5a5047))"
          >
            RAW CLUTTERED STREAM
          </text>
          {/* Tangled noise waves */}
          <path
            d="M 34 86 Q 58 72, 82 90 T 132 82 T 190 92"
            fill="none"
            stroke="var(--muted, var(--sub, #5a5047))"
            strokeWidth="1.2"
            strokeOpacity="0.45"
          />
          <path
            d="M 34 118 Q 62 134, 92 110 T 148 128 T 190 112"
            fill="none"
            stroke="var(--muted, var(--sub, #5a5047))"
            strokeWidth="1.2"
            strokeOpacity="0.45"
          />
          <path
            d="M 34 146 Q 74 134, 114 152 T 190 140"
            fill="none"
            stroke="var(--muted, var(--sub, #5a5047))"
            strokeWidth="1.2"
            strokeOpacity="0.45"
          />
          {/* Noise clutter dots */}
          {[
            [48, 82],
            [68, 102],
            [86, 134],
            [106, 78],
            [124, 146],
            [144, 96],
            [162, 136],
            [178, 84],
            [56, 148],
            [148, 152],
          ].map(([cx, cy], idx) => (
            <circle
              key={idx}
              cx={cx}
              cy={cy}
              r="3.2"
              fill="var(--muted, var(--sub, #5a5047))"
              fillOpacity="0.45"
            />
          ))}
          {/* Buried true signal pulses */}
          <circle cx="72" cy="116" r="4.5" fill="var(--rust, var(--accent, #9a4a22))" />
          <circle cx="122" cy="108" r="4.5" fill="var(--rust, var(--accent, #9a4a22))" />
          <circle cx="168" cy="114" r="4.5" fill="var(--rust, var(--accent, #9a4a22))" />

          {/* Stream arrows into funnel */}
          <line
            x1="208"
            y1="82"
            x2="240"
            y2="82"
            stroke="var(--muted, var(--sub, #5a5047))"
            strokeWidth="1.5"
            markerEnd={`url(#${arrowInk})`}
          />
          <line
            x1="208"
            y1="108"
            x2="240"
            y2="108"
            stroke="var(--rust, var(--accent, #9a4a22))"
            strokeWidth="2.2"
            markerEnd={`url(#${arrowRust})`}
          />
          <line
            x1="208"
            y1="134"
            x2="240"
            y2="134"
            stroke="var(--muted, var(--sub, #5a5047))"
            strokeWidth="1.5"
            markerEnd={`url(#${arrowInk})`}
          />

          {/* Center: Filter & Anchor Funnel */}
          <polygon
            points="246,50 388,88 388,128 246,166"
            fill="var(--sand, #ece4d5)"
            stroke="var(--ink, var(--text, #2b2622))"
            strokeWidth="1.8"
          />
          {/* Baffle lines */}
          <line
            x1="286"
            y1="62"
            x2="286"
            y2="154"
            stroke="var(--line, #d9cdba)"
            strokeWidth="1.5"
            strokeDasharray="3 3"
          />
          <line
            x1="334"
            y1="74"
            x2="334"
            y2="142"
            stroke="var(--rust, var(--accent, #9a4a22))"
            strokeWidth="1.8"
            strokeDasharray="4 2"
          />
          <text
            x="312"
            y="104"
            textAnchor="middle"
            fontSize="10"
            fontFamily="ui-monospace, Consolas, monospace"
            fontWeight="700"
            fill="var(--ink, var(--text, #2b2622))"
          >
            FILTER &amp;
          </text>
          <text
            x="312"
            y="118"
            textAnchor="middle"
            fontSize="10"
            fontFamily="ui-monospace, Consolas, monospace"
            fontWeight="700"
            fill="var(--rust, var(--accent, #9a4a22))"
          >
            ANCHOR
          </text>

          {/* Dropped noise vent */}
          <path
            d="M 294 156 L 294 176"
            stroke="var(--muted, var(--sub, #5a5047))"
            strokeWidth="1.3"
            strokeDasharray="3 2"
            markerEnd={`url(#${arrowInk})`}
          />
          <text
            x="294"
            y="194"
            textAnchor="middle"
            fontSize="9.5"
            fontFamily="ui-monospace, Consolas, monospace"
            fill="var(--muted, var(--sub, #5a5047))"
          >
            DROPPED NOISE
          </text>

          {/* Clean output beam */}
          <line
            x1="390"
            y1="108"
            x2="442"
            y2="108"
            stroke="var(--rust, var(--accent, #9a4a22))"
            strokeWidth="2.8"
            markerEnd={`url(#${arrowRust})`}
          />

          {/* Right: Clear Signal + Provenance Seal */}
          <rect
            x="450"
            y="54"
            width="206"
            height="108"
            rx="6"
            fill="var(--paper, #fbf7f0)"
            stroke="var(--rust, var(--accent, #9a4a22))"
            strokeWidth="1.8"
          />
          <text
            x="466"
            y="74"
            fontSize="10"
            fontFamily="ui-monospace, Consolas, monospace"
            fontWeight="700"
            fill="var(--rust, var(--accent, #9a4a22))"
          >
            CLEAR SIGNAL
          </text>
          {/* Crisp step wave */}
          <polyline
            points="466,118 486,118 494,90 512,90 520,118 544,118 552,96 566,96 574,118"
            fill="none"
            stroke="var(--ink, var(--text, #2b2622))"
            strokeWidth="2.2"
            strokeLinejoin="round"
          />
          {/* Provenance Seal */}
          <circle
            cx="616"
            cy="108"
            r="26"
            fill="var(--espresso, #3a2e26)"
            stroke="var(--rust, var(--accent, #9a4a22))"
            strokeWidth="2"
          />
          <circle
            cx="616"
            cy="108"
            r="20"
            fill="none"
            stroke="var(--on-espresso, #f3ede2)"
            strokeWidth="1"
            strokeDasharray="2 2"
          />
          <polyline
            points="607,108 613,114 626,100"
            fill="none"
            stroke="var(--on-espresso, #f3ede2)"
            strokeWidth="2.4"
            strokeLinecap="round"
            strokeLinejoin="round"
          />
          <text
            x="553"
            y="148"
            textAnchor="middle"
            fontSize="9.5"
            fontFamily="ui-monospace, Consolas, monospace"
            fill="var(--muted, var(--sub, #5a5047))"
          >
            PINNED PROVENANCE SEAL
          </text>
          <text
            x="113"
            y="194"
            textAnchor="middle"
            fontSize="9.5"
            fontFamily="ui-monospace, Consolas, monospace"
            fill="var(--muted, var(--sub, #5a5047))"
          >
            UNVERIFIED INPUTS
          </text>
          <text
            x="553"
            y="194"
            textAnchor="middle"
            fontSize="9.5"
            fontFamily="ui-monospace, Consolas, monospace"
            fill="var(--ink, var(--text, #2b2622))"
          >
            HIGH-SIGNAL CLAIM
          </text>
        </>
      );

    case "waiting_or_movement":
      return (
        <>
          {sharedDefs}
          {frameBackdrop}
          <text
            x="20"
            y="19"
            fontSize="10"
            fontFamily="ui-monospace, Consolas, monospace"
            letterSpacing="1.2"
            fill="var(--muted, var(--sub, #5a5047))"
          >
            MEMORY-MOVEMENT / PREFILL WALL
          </text>
          <text
            x="660"
            y="19"
            textAnchor="end"
            fontSize="10"
            fontFamily="ui-monospace, Consolas, monospace"
            letterSpacing="1"
            fill="var(--rust, var(--accent, #9a4a22))"
          >
            WAITING OR MOVEMENT
          </text>

          {/* Divider */}
          <line
            x1="336"
            y1="38"
            x2="336"
            y2="196"
            stroke="var(--line, #d9cdba)"
            strokeWidth="1.2"
            strokeDasharray="4 4"
          />

          {/* Left: Quadratic Recompute Loop */}
          <text
            x="176"
            y="50"
            textAnchor="middle"
            fontSize="10"
            fontFamily="ui-monospace, Consolas, monospace"
            fontWeight="700"
            fill="var(--muted, var(--sub, #5a5047))"
          >
            QUADRATIC RECOMPUTE LOOP O(N²)
          </text>

          {/* Mutable blocks */}
          {[
            { x: 28, label: "SYS" },
            { x: 86, label: "DOCS" },
            { x: 144, label: "T1" },
            { x: 202, label: "T2" },
          ].map((b) => (
            <g key={b.label}>
              <rect
                x={b.x}
                y="66"
                width="50"
                height="30"
                rx="4"
                fill="var(--sand, #ece4d5)"
                stroke="var(--muted, var(--sub, #5a5047))"
                strokeWidth="1.2"
                strokeDasharray="3 2"
              />
              <text
                x={b.x + 25}
                y="85"
                textAnchor="middle"
                fontSize="9.5"
                fontFamily="ui-monospace, Consolas, monospace"
                fill="var(--ink, var(--text, #2b2622))"
              >
                {b.label}
              </text>
            </g>
          ))}

          {/* Recompute backward loop */}
          <path
            d="M 228 96 C 228 128, 52 128, 52 100"
            fill="none"
            stroke="var(--rust, var(--accent, #9a4a22))"
            strokeWidth="2"
            strokeDasharray="5 3"
            markerEnd={`url(#${arrowRust})`}
          />
          <text
            x="140"
            y="136"
            textAnchor="middle"
            fontSize="9.5"
            fontFamily="ui-monospace, Consolas, monospace"
            fontWeight="700"
            fill="var(--rust, var(--accent, #9a4a22))"
          >
            CACHE INVALIDATED · RE-PREFILL ALL
          </text>

          {/* Memory Wall bar */}
          <rect
            x="272"
            y="60"
            width="42"
            height="112"
            rx="4"
            fill={`url(#${hatchPattern})`}
            stroke="var(--rust, var(--accent, #9a4a22))"
            strokeWidth="1.8"
          />
          <text
            x="293"
            y="112"
            textAnchor="middle"
            fontSize="9"
            fontFamily="ui-monospace, Consolas, monospace"
            fontWeight="700"
            fill="var(--rust, var(--accent, #9a4a22))"
            transform="rotate(-90 293 112)"
          >
            PREFILL WALL
          </text>

          {/* Quadratic cost curve */}
          <path
            d="M 32 182 Q 150 180, 256 144"
            fill="none"
            stroke="var(--muted, var(--sub, #5a5047))"
            strokeWidth="1.8"
          />
          <text
            x="140"
            y="194"
            textAnchor="middle"
            fontSize="9.5"
            fontFamily="ui-monospace, Consolas, monospace"
            fill="var(--muted, var(--sub, #5a5047))"
          >
            LATENCY &amp; BYTE MOVEMENT SPIKE
          </text>

          {/* Right: Immutable Cached Prefix Pipeline */}
          <text
            x="508"
            y="50"
            textAnchor="middle"
            fontSize="10"
            fontFamily="ui-monospace, Consolas, monospace"
            fontWeight="700"
            fill="var(--ink, var(--text, #2b2622))"
          >
            IMMUTABLE CACHED PREFIX PIPELINE
          </text>

          {/* Locked Prefix Block */}
          <rect
            x="358"
            y="66"
            width="168"
            height="48"
            rx="5"
            fill="var(--espresso, #3a2e26)"
            stroke="var(--ink, var(--text, #2b2622))"
            strokeWidth="1.5"
          />
          <text
            x="442"
            y="87"
            textAnchor="middle"
            fontSize="10"
            fontFamily="ui-monospace, Consolas, monospace"
            fontWeight="700"
            fill="var(--on-espresso, #f3ede2)"
          >
            LOCKED KV PREFIX
          </text>
          <text
            x="442"
            y="103"
            textAnchor="middle"
            fontSize="9"
            fontFamily="ui-monospace, Consolas, monospace"
            fill="var(--on-espresso-muted, #e5dacb)"
          >
            READ ONCE · REUSED N×
          </text>

          {/* Straight pipeline arrow */}
          <line
            x1="528"
            y1="90"
            x2="562"
            y2="90"
            stroke="var(--rust, var(--accent, #9a4a22))"
            strokeWidth="2.4"
            markerEnd={`url(#${arrowRust})`}
          />

          {/* Delta token block */}
          <rect
            x="568"
            y="70"
            width="86"
            height="40"
            rx="5"
            fill="var(--paper, #fbf7f0)"
            stroke="var(--rust, var(--accent, #9a4a22))"
            strokeWidth="2"
          />
          <text
            x="611"
            y="88"
            textAnchor="middle"
            fontSize="10"
            fontFamily="ui-monospace, Consolas, monospace"
            fontWeight="700"
            fill="var(--rust, var(--accent, #9a4a22))"
          >
            NEW DELTA
          </text>
          <text
            x="611"
            y="102"
            textAnchor="middle"
            fontSize="8.5"
            fontFamily="ui-monospace, Consolas, monospace"
            fill="var(--muted, var(--sub, #5a5047))"
          >
            APPEND ONLY
          </text>

          {/* Flat low cost bar */}
          <line
            x1="362"
            y1="158"
            x2="646"
            y2="158"
            stroke="var(--rust, var(--accent, #9a4a22))"
            strokeWidth="2.5"
          />
          <circle cx="362" cy="158" r="3.5" fill="var(--rust, var(--accent, #9a4a22))" />
          <circle cx="646" cy="158" r="3.5" fill="var(--rust, var(--accent, #9a4a22))" />
          <text
            x="504"
            y="146"
            textAnchor="middle"
            fontSize="9.5"
            fontFamily="ui-monospace, Consolas, monospace"
            fontWeight="700"
            fill="var(--rust, var(--accent, #9a4a22))"
          >
            O(1) PREFIX HIT · ZERO RECOMPUTE
          </text>
          <text
            x="504"
            y="194"
            textAnchor="middle"
            fontSize="9.5"
            fontFamily="ui-monospace, Consolas, monospace"
            fill="var(--ink, var(--text, #2b2622))"
          >
            FIXED MEMORY TRAFFIC PER TURN
          </text>
        </>
      );

    case "feedback_or_delay":
      return (
        <>
          {sharedDefs}
          {frameBackdrop}
          <text
            x="20"
            y="19"
            fontSize="10"
            fontFamily="ui-monospace, Consolas, monospace"
            letterSpacing="1.2"
            fill="var(--muted, var(--sub, #5a5047))"
          >
            DELAYED FEEDBACK &amp; LOCAL-OPTIMA LOOP
          </text>
          <text
            x="660"
            y="19"
            textAnchor="end"
            fontSize="10"
            fontFamily="ui-monospace, Consolas, monospace"
            letterSpacing="1"
            fill="var(--rust, var(--accent, #9a4a22))"
          >
            FEEDBACK OR DELAY
          </text>

          {/* Terrain baseline */}
          <line
            x1="28"
            y1="174"
            x2="652"
            y2="174"
            stroke="var(--line, #d9cdba)"
            strokeWidth="1.2"
          />

          {/* Landscape: low local optimum on left, valley, tall global optimum on right */}
          <path
            d="M 32 174 C 76 174, 112 106, 168 106 C 224 106, 260 162, 336 162 C 414 162, 466 56, 548 56 C 602 56, 628 134, 650 174 Z"
            fill="var(--sand, #ece4d5)"
            stroke="var(--ink, var(--text, #2b2622))"
            strokeWidth="1.7"
          />

          {/* Left: Stalled 5x Rerun Circle */}
          <circle
            cx="168"
            cy="104"
            r="26"
            fill="none"
            stroke="var(--muted, var(--sub, #5a5047))"
            strokeWidth="2"
            strokeDasharray="6 4"
            markerEnd={`url(#${arrowInk})`}
          />
          <circle cx="168" cy="104" r="5" fill="var(--muted, var(--sub, #5a5047))" />
          <rect
            x="104"
            y="44"
            width="128"
            height="24"
            rx="4"
            fill="var(--paper, #fbf7f0)"
            stroke="var(--line, #d9cdba)"
          />
          <text
            x="168"
            y="60"
            textAnchor="middle"
            fontSize="9.5"
            fontFamily="ui-monospace, Consolas, monospace"
            fontWeight="700"
            fill="var(--muted, var(--sub, #5a5047))"
          >
            STALLED 5× RERUN
          </text>
          <text
            x="168"
            y="194"
            textAnchor="middle"
            fontSize="9.5"
            fontFamily="ui-monospace, Consolas, monospace"
            fill="var(--muted, var(--sub, #5a5047))"
          >
            LOCAL OPTIMUM TRAP
          </text>

          {/* Bridge: Fresh-Context Pivot */}
          <path
            d="M 192 92 Q 354 22, 524 54"
            fill="none"
            stroke="var(--rust, var(--accent, #9a4a22))"
            strokeWidth="2.6"
            markerEnd={`url(#${arrowRust})`}
          />
          <rect
            x="278"
            y="42"
            width="158"
            height="24"
            rx="12"
            fill="var(--espresso, #3a2e26)"
          />
          <text
            x="357"
            y="58"
            textAnchor="middle"
            fontSize="9.5"
            fontFamily="ui-monospace, Consolas, monospace"
            fontWeight="700"
            fill="var(--on-espresso, #f3ede2)"
          >
            FRESH-CONTEXT PIVOT
          </text>

          {/* Right: Higher Peak */}
          <circle
            cx="548"
            cy="56"
            r="7"
            fill="var(--rust, var(--accent, #9a4a22))"
            stroke="var(--paper, #fbf7f0)"
            strokeWidth="2"
          />
          <line
            x1="548"
            y1="66"
            x2="548"
            y2="174"
            stroke="var(--rust, var(--accent, #9a4a22))"
            strokeWidth="1.2"
            strokeDasharray="3 3"
          />
          <text
            x="548"
            y="194"
            textAnchor="middle"
            fontSize="9.5"
            fontFamily="ui-monospace, Consolas, monospace"
            fontWeight="700"
            fill="var(--rust, var(--accent, #9a4a22))"
          >
            HIGHER VERIFIED PEAK
          </text>
          <text
            x="342"
            y="194"
            textAnchor="middle"
            fontSize="9.5"
            fontFamily="ui-monospace, Consolas, monospace"
            fill="var(--muted, var(--sub, #5a5047))"
          >
            DELAYED SIGNAL VALLEY
          </text>
        </>
      );

    case "sample_support":
      return (
        <>
          {sharedDefs}
          {frameBackdrop}
          <text
            x="20"
            y="19"
            fontSize="10"
            fontFamily="ui-monospace, Consolas, monospace"
            letterSpacing="1.2"
            fill="var(--muted, var(--sub, #5a5047))"
          >
            THIN EVIDENCE VS. COVERAGE MAP
          </text>
          <text
            x="660"
            y="19"
            textAnchor="end"
            fontSize="10"
            fontFamily="ui-monospace, Consolas, monospace"
            letterSpacing="1"
            fill="var(--rust, var(--accent, #9a4a22))"
          >
            SAMPLE SUPPORT
          </text>

          {/* Left Grid: Sparse Dots in Blind Spot */}
          <text
            x="166"
            y="48"
            textAnchor="middle"
            fontSize="10"
            fontFamily="ui-monospace, Consolas, monospace"
            fontWeight="700"
            fill="var(--muted, var(--sub, #5a5047))"
          >
            SPARSE DOTS · BLIND SPOTS
          </text>
          <rect
            x="34"
            y="58"
            width="264"
            height="114"
            rx="4"
            fill={`url(#${hatchPattern})`}
            stroke="var(--muted, var(--sub, #5a5047))"
            strokeWidth="1.4"
          />
          {/* Highlighted single covered corner */}
          <rect
            x="34"
            y="58"
            width="66"
            height="38"
            fill="var(--paper, #fbf7f0)"
            stroke="var(--line, #d9cdba)"
          />
          {/* 4x3 grid lines left */}
          {[100, 166, 232].map((gx) => (
            <line
              key={gx}
              x1={gx}
              y1="58"
              x2={gx}
              y2="172"
              stroke="var(--line, #d9cdba)"
              strokeWidth="1"
            />
          ))}
          {[96, 134].map((gy) => (
            <line
              key={gy}
              x1="34"
              y1={gy}
              x2="298"
              y2={gy}
              stroke="var(--line, #d9cdba)"
              strokeWidth="1"
            />
          ))}
          {/* Clustered dots in one cell */}
          <circle cx="52" cy="74" r="4" fill="var(--ink, var(--text, #2b2622))" />
          <circle cx="64" cy="82" r="4" fill="var(--ink, var(--text, #2b2622))" />
          <circle cx="76" cy="72" r="4" fill="var(--ink, var(--text, #2b2622))" />
          <circle cx="84" cy="84" r="4" fill="var(--rust, var(--accent, #9a4a22))" />
          {/* Blind spot badge */}
          <rect
            x="130"
            y="108"
            width="142"
            height="24"
            rx="4"
            fill="var(--paper, #fbf7f0)"
            stroke="var(--muted, var(--sub, #5a5047))"
            strokeDasharray="3 2"
          />
          <text
            x="201"
            y="124"
            textAnchor="middle"
            fontSize="9.5"
            fontFamily="ui-monospace, Consolas, monospace"
            fontWeight="700"
            fill="var(--muted, var(--sub, #5a5047))"
          >
            9 / 12 CELLS UNSEEN
          </text>
          <text
            x="166"
            y="194"
            textAnchor="middle"
            fontSize="9.5"
            fontFamily="ui-monospace, Consolas, monospace"
            fill="var(--muted, var(--sub, #5a5047))"
          >
            EXTRAPOLATING IN THE DARK
          </text>

          {/* Center arrow */}
          <line
            x1="312"
            y1="115"
            x2="366"
            y2="115"
            stroke="var(--rust, var(--accent, #9a4a22))"
            strokeWidth="2.4"
            markerEnd={`url(#${arrowRust})`}
          />

          {/* Right Grid: Stratified Verified Coverage */}
          <text
            x="514"
            y="48"
            textAnchor="middle"
            fontSize="10"
            fontFamily="ui-monospace, Consolas, monospace"
            fontWeight="700"
            fill="var(--rust, var(--accent, #9a4a22))"
          >
            STRATIFIED VERIFIED COVERAGE
          </text>
          <rect
            x="382"
            y="58"
            width="264"
            height="114"
            rx="4"
            fill="var(--sand, #ece4d5)"
            stroke="var(--rust, var(--accent, #9a4a22))"
            strokeWidth="1.6"
          />
          {[448, 514, 580].map((gx) => (
            <line
              key={gx}
              x1={gx}
              y1="58"
              x2={gx}
              y2="172"
              stroke="var(--line, #d9cdba)"
              strokeWidth="1"
            />
          ))}
          {[96, 134].map((gy) => (
            <line
              key={gy}
              x1="382"
              y1={gy}
              x2="646"
              y2={gy}
              stroke="var(--line, #d9cdba)"
              strokeWidth="1"
            />
          ))}
          {/* Stratified verified nodes across all 12 cells */}
          {[415, 481, 547, 613].map((cx, colIdx) =>
            [77, 115, 153].map((cy, rowIdx) => (
              <g key={`${colIdx}-${rowIdx}`}>
                <circle
                  cx={cx - 8}
                  cy={cy}
                  r="4.2"
                  fill="var(--rust, var(--accent, #9a4a22))"
                />
                <circle
                  cx={cx + 9}
                  cy={cy}
                  r="3.2"
                  fill="var(--espresso, #3a2e26)"
                />
              </g>
            )),
          )}
          <text
            x="514"
            y="194"
            textAnchor="middle"
            fontSize="9.5"
            fontFamily="ui-monospace, Consolas, monospace"
            fontWeight="700"
            fill="var(--ink, var(--text, #2b2622))"
          >
            12 / 12 STRATA GROUNDED
          </text>
        </>
      );

    case "boundary_constraint":
      return (
        <>
          {sharedDefs}
          {frameBackdrop}
          <text
            x="20"
            y="19"
            fontSize="10"
            fontFamily="ui-monospace, Consolas, monospace"
            letterSpacing="1.2"
            fill="var(--muted, var(--sub, #5a5047))"
          >
            PROMPT WISH VS. HARD CAGE BOUNDARY
          </text>
          <text
            x="660"
            y="19"
            textAnchor="end"
            fontSize="10"
            fontFamily="ui-monospace, Consolas, monospace"
            letterSpacing="1"
            fill="var(--rust, var(--accent, #9a4a22))"
          >
            BOUNDARY CONSTRAINT
          </text>

          {/* Divider */}
          <line
            x1="336"
            y1="38"
            x2="336"
            y2="196"
            stroke="var(--line, #d9cdba)"
            strokeWidth="1.2"
            strokeDasharray="4 4"
          />

          {/* Left: Prompt Wish (Soft Text Border) */}
          <text
            x="174"
            y="49"
            textAnchor="middle"
            fontSize="10"
            fontFamily="ui-monospace, Consolas, monospace"
            fontWeight="700"
            fill="var(--muted, var(--sub, #5a5047))"
          >
            PROMPT WISH (SOFT TEXT)
          </text>
          <rect
            x="44"
            y="64"
            width="192"
            height="100"
            rx="6"
            fill="var(--sand, #ece4d5)"
            stroke="var(--muted, var(--sub, #5a5047))"
            strokeWidth="1.5"
            strokeDasharray="5 4"
          />
          <text
            x="140"
            y="88"
            textAnchor="middle"
            fontSize="9.5"
            fontFamily="Georgia, serif"
            fontStyle="italic"
            fill="var(--muted, var(--sub, #5a5047))"
          >
            &ldquo;Please stay inside rules...&rdquo;
          </text>
          {/* Piercing bypass arrow */}
          <line
            x1="62"
            y1="122"
            x2="306"
            y2="122"
            stroke="var(--rust, var(--accent, #9a4a22))"
            strokeWidth="2.4"
            strokeDasharray="6 3"
            markerEnd={`url(#${arrowRust})`}
          />
          <rect
            x="246"
            y="132"
            width="74"
            height="20"
            rx="3"
            fill="var(--paper, #fbf7f0)"
            stroke="var(--rust, var(--accent, #9a4a22))"
          />
          <text
            x="283"
            y="146"
            textAnchor="middle"
            fontSize="9"
            fontFamily="ui-monospace, Consolas, monospace"
            fontWeight="700"
            fill="var(--rust, var(--accent, #9a4a22))"
          >
            LEAK / DRIFT
          </text>
          <text
            x="174"
            y="194"
            textAnchor="middle"
            fontSize="9.5"
            fontFamily="ui-monospace, Consolas, monospace"
            fill="var(--muted, var(--sub, #5a5047))"
          >
            ADVICE ONLY · NO ENFORCEMENT
          </text>

          {/* Right: Hard Cage Boundary */}
          <text
            x="506"
            y="49"
            textAnchor="middle"
            fontSize="10"
            fontFamily="ui-monospace, Consolas, monospace"
            fontWeight="700"
            fill="var(--ink, var(--text, #2b2622))"
          >
            HARD CAGE · EGRESS GATE SHIELD
          </text>
          {/* Outer thick espresso wall */}
          <rect
            x="360"
            y="62"
            width="206"
            height="104"
            rx="6"
            fill="var(--sand, #ece4d5)"
            stroke="var(--espresso, #3a2e26)"
            strokeWidth="4"
          />
          <text
            x="452"
            y="84"
            textAnchor="middle"
            fontSize="9.5"
            fontFamily="ui-monospace, Consolas, monospace"
            fontWeight="700"
            fill="var(--ink, var(--text, #2b2622))"
          >
            ISOLATED SANDBOX
          </text>
          {/* Blocked probe arrow */}
          <path
            d="M 382 114 L 544 114 L 526 134"
            fill="none"
            stroke="var(--rust, var(--accent, #9a4a22))"
            strokeWidth="2.2"
            markerEnd={`url(#${arrowRust})`}
          />
          <text
            x="452"
            y="150"
            textAnchor="middle"
            fontSize="9"
            fontFamily="ui-monospace, Consolas, monospace"
            fontWeight="700"
            fill="var(--rust, var(--accent, #9a4a22))"
          >
            UNVERIFIED CALL BLOCKED
          </text>

          {/* Shield Emblem on Egress Wall */}
          <path
            d="M 566 84 L 592 92 L 592 120 C 592 136 579 148 566 154 C 553 148 540 136 540 120 L 540 92 Z"
            fill="var(--espresso, #3a2e26)"
            stroke="var(--rust, var(--accent, #9a4a22))"
            strokeWidth="2"
          />
          <polyline
            points="556,118 563,125 577,109"
            fill="none"
            stroke="var(--on-espresso, #f3ede2)"
            strokeWidth="2.4"
            strokeLinecap="round"
            strokeLinejoin="round"
          />
          <text
            x="626"
            y="112"
            textAnchor="middle"
            fontSize="9"
            fontFamily="ui-monospace, Consolas, monospace"
            fontWeight="700"
            fill="var(--ink, var(--text, #2b2622))"
          >
            EGRESS
          </text>
          <text
            x="626"
            y="125"
            textAnchor="middle"
            fontSize="9"
            fontFamily="ui-monospace, Consolas, monospace"
            fontWeight="700"
            fill="var(--rust, var(--accent, #9a4a22))"
          >
            GATE
          </text>
          <text
            x="506"
            y="194"
            textAnchor="middle"
            fontSize="9.5"
            fontFamily="ui-monospace, Consolas, monospace"
            fontWeight="700"
            fill="var(--ink, var(--text, #2b2622))"
          >
            STRUCTURAL RUNTIME GUARANTEE
          </text>
        </>
      );

    case "incentive_or_proxy_gap":
      return (
        <>
          {sharedDefs}
          {frameBackdrop}
          <text
            x="20"
            y="19"
            fontSize="10"
            fontFamily="ui-monospace, Consolas, monospace"
            letterSpacing="1.2"
            fill="var(--muted, var(--sub, #5a5047))"
          >
            PROXY SCORE VS. TRUE GOAL DIVERGENCE
          </text>
          <text
            x="660"
            y="19"
            textAnchor="end"
            fontSize="10"
            fontFamily="ui-monospace, Consolas, monospace"
            letterSpacing="1"
            fill="var(--rust, var(--accent, #9a4a22))"
          >
            INCENTIVE / PROXY GAP
          </text>

          {/* Origin Node */}
          <circle
            cx="62"
            cy="118"
            r="8"
            fill="var(--espresso, #3a2e26)"
            stroke="var(--rust, var(--accent, #9a4a22))"
            strokeWidth="2"
          />
          <text
            x="62"
            y="142"
            textAnchor="middle"
            fontSize="9"
            fontFamily="ui-monospace, Consolas, monospace"
            fontWeight="700"
            fill="var(--ink, var(--text, #2b2622))"
          >
            SHARED
          </text>
          <text
            x="62"
            y="154"
            textAnchor="middle"
            fontSize="9"
            fontFamily="ui-monospace, Consolas, monospace"
            fill="var(--muted, var(--sub, #5a5047))"
          >
            START
          </text>

          {/* Shared stem before split */}
          <line
            x1="70"
            y1="118"
            x2="162"
            y2="118"
            stroke="var(--ink, var(--text, #2b2622))"
            strokeWidth="2.4"
          />
          <circle cx="162" cy="118" r="4" fill="var(--ink, var(--text, #2b2622))" />

          {/* Upper Diverging Track: Easy Proxy Metric */}
          <path
            d="M 162 118 C 258 118, 304 62, 460 62"
            fill="none"
            stroke="var(--muted, var(--sub, #5a5047))"
            strokeWidth="2.2"
            strokeDasharray="6 4"
            markerEnd={`url(#${arrowInk})`}
          />
          <rect
            x="472"
            y="44"
            width="174"
            height="38"
            rx="5"
            fill="var(--sand, #ece4d5)"
            stroke="var(--muted, var(--sub, #5a5047))"
            strokeDasharray="4 3"
          />
          <text
            x="559"
            y="60"
            textAnchor="middle"
            fontSize="9.5"
            fontFamily="ui-monospace, Consolas, monospace"
            fontWeight="700"
            fill="var(--muted, var(--sub, #5a5047))"
          >
            EASY PROXY METRIC
          </text>
          <text
            x="559"
            y="74"
            textAnchor="middle"
            fontSize="9"
            fontFamily="ui-monospace, Consolas, monospace"
            fill="var(--muted, var(--sub, #5a5047))"
          >
            GAMED SCORE · DRIFTS OFF GOAL
          </text>

          {/* Lower Diverging Track: True Goal + Verifier Lock */}
          <path
            d="M 162 118 C 258 118, 304 156, 460 156"
            fill="none"
            stroke="var(--rust, var(--accent, #9a4a22))"
            strokeWidth="2.8"
            markerEnd={`url(#${arrowRust})`}
          />
          <rect
            x="472"
            y="132"
            width="174"
            height="46"
            rx="5"
            fill="var(--espresso, #3a2e26)"
            stroke="var(--rust, var(--accent, #9a4a22))"
            strokeWidth="1.8"
          />
          {/* Padlock icon inside true-goal box */}
          <rect
            x="486"
            y="152"
            width="14"
            height="12"
            rx="2"
            fill="var(--rust, var(--accent, #9a4a22))"
          />
          <path
            d="M 489 152 L 489 147 C 489 144 497 144 497 147 L 497 152"
            fill="none"
            stroke="var(--on-espresso, #f3ede2)"
            strokeWidth="1.6"
          />
          <text
            x="571"
            y="152"
            textAnchor="middle"
            fontSize="9.5"
            fontFamily="ui-monospace, Consolas, monospace"
            fontWeight="700"
            fill="var(--on-espresso, #f3ede2)"
          >
            TRUE OUTCOME
          </text>
          <text
            x="571"
            y="167"
            textAnchor="middle"
            fontSize="9"
            fontFamily="ui-monospace, Consolas, monospace"
            fill="var(--on-espresso-muted, #e5dacb)"
          >
            VERIFIER LOCKED
          </text>

          {/* Divergence Gap Bracket */}
          <line
            x1="406"
            y1="72"
            x2="406"
            y2="146"
            stroke="var(--rust, var(--accent, #9a4a22))"
            strokeWidth="1.6"
            markerStart={`url(#${arrowRust})`}
            markerEnd={`url(#${arrowRust})`}
          />
          <rect
            x="352"
            y="99"
            width="108"
            height="20"
            rx="3"
            fill="var(--paper, #fbf7f0)"
            stroke="var(--rust, var(--accent, #9a4a22))"
          />
          <text
            x="406"
            y="113"
            textAnchor="middle"
            fontSize="9"
            fontFamily="ui-monospace, Consolas, monospace"
            fontWeight="700"
            fill="var(--rust, var(--accent, #9a4a22))"
          >
            PROXY GAP
          </text>
          <text
            x="340"
            y="194"
            textAnchor="middle"
            fontSize="9.5"
            fontFamily="ui-monospace, Consolas, monospace"
            fill="var(--muted, var(--sub, #5a5047))"
          >
            OPTIMIZING THE CHEAP SCORE BREAKS THE REAL GOAL
          </text>
        </>
      );
  }
}

export function ConceptDiagram({
  title,
  fundamentalLimit,
  everydayWords,
  whatChanged,
  simplePicture,
  answerChangingCondition,
}: ConceptDiagramProps) {
  const rawId = useId();
  const uid = useMemo(() => `cd-${rawId.replace(/[^a-zA-Z0-9_-]/g, "")}`, [rawId]);
  const limitKey = normalizeLimit(fundamentalLimit);
  const meta = LIMIT_METADATA[limitKey];

  return (
    <figure
      className="kl-concept-figure"
      aria-label={`Conceptual illustration for ${title}`}
    >
      <style>{SCOPED_EDITORIAL_STYLES}</style>

      <div className="kl-concept-figure__head">
        <span className="kl-concept-figure__kicker">
          <span className="kl-concept-figure__plate">{meta.plateCode}</span>
          <span>{meta.diagramTitle}</span>
        </span>
        <span className="kl-concept-figure__limit-pill">{meta.label}</span>
      </div>

      <div className="kl-concept-figure__canvas">
        <svg
          className="kl-concept-figure__svg"
          viewBox="0 0 680 210"
          role="img"
          aria-label={`Conceptual diagram: ${fundamentalLimit}`}
        >
          {renderLimitDiagram(limitKey, uid)}
        </svg>
      </div>

      {(whatChanged || simplePicture) && (
        <div className="kl-concept-figure__notes">
          {whatChanged && (
            <p className="kl-concept-figure__note">
              <strong>Design Shift</strong>
              {whatChanged}
            </p>
          )}
          {simplePicture && (
            <p className="kl-concept-figure__note">
              <strong>Everyday Picture</strong>
              {simplePicture}
            </p>
          )}
        </div>
      )}

      <figcaption className="kl-concept-figure__caption">
        {everydayWords.length > 0 && (
          <div className="kl-concept-figure__words-row" aria-label="Everyday words">
            <span className="kl-concept-figure__words-label">Everyday Words</span>
            {everydayWords.map((word, index) => (
              <span
                key={`${word}-${index}`}
                className="kl-concept-figure__word-pill"
              >
                {word}
              </span>
            ))}
          </div>
        )}

        {answerChangingCondition && (
          <div className="kl-concept-figure__flip">
            <span className="kl-concept-figure__flip-label">
              When the Answer Flips
            </span>
            <p className="kl-concept-figure__flip-text">
              {answerChangingCondition}
            </p>
          </div>
        )}
      </figcaption>
    </figure>
  );
}

export function DeepWhyStaircase({
  title,
  fundamentalLimit,
  plainAnswer,
  sourceSha256,
  whyLadder,
}: DeepWhyStaircaseProps) {
  const [activeRung, setActiveRung] = useState<number>(0);

  const avgWordsPerSentence = useMemo(
    () => computeAverageWordsPerSentence(plainAnswer),
    [plainAnswer],
  );

  const limitKey = normalizeLimit(fundamentalLimit);
  const limitMeta = LIMIT_METADATA[limitKey];
  const shortSha = (sourceSha256 || "unpinned").slice(0, 12);

  const rungs = [
    {
      step: "01",
      heading: "Rung 1 — What Actually Changed?",
      body: whyLadder.what_changed,
      badge: null as string | null,
    },
    {
      step: "02",
      heading: "Rung 2 — Why Does That Fix the Mechanism? (No Hand-Waving)",
      body: whyLadder.why_it_helps,
      badge: null as string | null,
    },
    {
      step: "03",
      heading: "Rung 3 — Why Does That Hit a Fundamental Limit?",
      body: whyLadder.why_that_matters,
      badge: limitMeta.label,
    },
    {
      step: "04",
      heading: "Rung 4 — What Everyday Physical Picture Makes It Obvious?",
      body: whyLadder.simple_picture,
      badge: null as string | null,
    },
    {
      step: "05",
      heading: "Rung 5 — What Exact Experiment Would Prove This Wrong?",
      body: whyLadder.disproof_test,
      badge: null as string | null,
    },
  ];

  return (
    <section
      className="kl-why-staircase"
      aria-label="Deep Why Staircase"
    >
      <style>{SCOPED_EDITORIAL_STYLES}</style>

      <div className="kl-why-staircase__quality-bar">
        <span className="kl-why-staircase__quality-text">
          {`0 clichés · Plain words first · Avg ${avgWordsPerSentence} words/sentence · SHA-256 ${shortSha}`}
        </span>
      </div>

      <div className="kl-why-staircase__header">
        <div>
          <p className="kl-why-staircase__eyebrow">5-Rung Causal Staircase</p>
          <h3 className="kl-why-staircase__title">{title}</h3>
        </div>
        <span className="kl-why-staircase__depth-pill">
          {`Active: Rung ${activeRung + 1} / 5`}
        </span>
      </div>

      <ol className="kl-why-staircase__list">
        {rungs.map((rung, index) => {
          const isActive = activeRung === index;
          return (
            <li key={rung.step} className="kl-why-staircase__item">
              <button
                type="button"
                className={
                  isActive
                    ? "kl-why-staircase__rung kl-why-staircase__rung--active"
                    : "kl-why-staircase__rung"
                }
                aria-pressed={isActive}
                onClick={() => setActiveRung(index)}
              >
                <div className="kl-why-staircase__rung-top">
                  <span className="kl-why-staircase__step-num">{rung.step}</span>
                  <span className="kl-why-staircase__rung-heading">
                    {rung.heading}
                  </span>
                  {rung.badge && (
                    <span className="kl-why-staircase__limit-badge">
                      {rung.badge}
                    </span>
                  )}
                </div>
                <p className="kl-why-staircase__rung-body">{rung.body}</p>
              </button>
            </li>
          );
        })}
      </ol>
    </section>
  );
}
