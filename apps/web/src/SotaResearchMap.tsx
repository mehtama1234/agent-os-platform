import { useMemo, useState } from "react";
import sotaResearchMapRaw from "./generated/sota-research-map.json";
import { Button } from "./signal-desk-ui/src/components/Button";
import { StatusTag, type StatusKind } from "./signal-desk-ui/src/components/Status";

export type SotaJumpTab = "briefs" | "playground" | "atlas" | "laws" | "guide";

export type SotaMaturity = "systems_moat" | "inflecting" | "open_bottleneck";

export type SotaFundamentalLimit =
  | "information"
  | "waiting_or_movement"
  | "feedback_or_delay"
  | "sample_support"
  | "boundary_constraint"
  | "incentive_or_proxy_gap";

export type SotaFocusView = "all" | "future" | "commercial";

export interface SotaFutureHorizon {
  near_term_2026_2027: string;
  long_term_2028_2030: string;
}

export interface SotaCommercialOpportunity {
  who_buys: string;
  business_value: string;
  winning_product_shape: string;
  durable_moat: string;
}

export interface SotaSubtopic {
  id: string;
  title: string;
  deep_why_question: string;
  fundamental_limit: string;
  maturity: string;
  research_problem: string;
  solution_approaches: string[];
  what_still_fails: string;
  platform_controls: string[];
  jump_tab: SotaJumpTab;
  jump_label: string;
  why_it_is_hard?: string;
  future_3_to_5_years?: SotaFutureHorizon;
  commercial_opportunity?: SotaCommercialOpportunity;
}

export interface SotaPillar {
  id: string;
  number: string;
  title: string;
  plane: string;
  summary: string;
  subtopics: SotaSubtopic[];
  future_3_to_5_years?: SotaFutureHorizon;
  commercial_opportunity?: SotaCommercialOpportunity;
}

export interface SotaResearchMapData {
  schema_version: string;
  evidence_class: string;
  external_m5_acceptance: string;
  title: string;
  pillars: SotaPillar[];
}

export interface SotaResearchMapProps {
  onJump?: (tab: SotaJumpTab, limit?: string) => void;
}

interface FlattenedSubtopic {
  pillar: SotaPillar;
  subtopic: SotaSubtopic;
}

const DATA = sotaResearchMapRaw as unknown as SotaResearchMapData;

const FUNDAMENTAL_LIMITS: readonly SotaFundamentalLimit[] = [
  "information",
  "waiting_or_movement",
  "feedback_or_delay",
  "sample_support",
  "boundary_constraint",
  "incentive_or_proxy_gap",
] as const;

const LIMIT_LABELS: Record<string, string> = {
  information: "Missing Facts",
  waiting_or_movement: "Rework & Waiting",
  feedback_or_delay: "Late Signal",
  sample_support: "Narrow Tries",
  boundary_constraint: "No Hard Wall",
  incentive_or_proxy_gap: "Bad Grader Score",
};

const LIMIT_TAG_KIND: Record<string, StatusKind> = {
  boundary_constraint: "company",
  waiting_or_movement: "reading",
  incentive_or_proxy_gap: "proposal",
  information: "public",
  sample_support: "illustrative",
  feedback_or_delay: "reading",
};

const MATURITY_OPTIONS: readonly { id: SotaMaturity; label: string; tagKind: StatusKind }[] = [
  { id: "systems_moat", label: "Systems Moat", tagKind: "public" },
  { id: "inflecting", label: "Inflecting", tagKind: "reading" },
  { id: "open_bottleneck", label: "Open Bottleneck", tagKind: "proposal" },
] as const;

const FOCUS_VIEW_OPTIONS: readonly { id: SotaFocusView; label: string; hint: string }[] = [
  { id: "all", label: "All Sections", hint: "Full technical breakdown, 3–5 year horizon & commercial wedge" },
  { id: "future", label: "Next 3–5 Years", hint: "2026–2027 near-term shifts & 2028–2030 structural direction" },
  { id: "commercial", label: "Commercial Opportunity", hint: "Who buys, business value, winning product & durable moat" },
] as const;

const MATURITY_LABEL_MAP: Record<string, string> = {
  systems_moat: "Systems Moat",
  inflecting: "Inflecting",
  open_bottleneck: "Open Bottleneck",
};

const MATURITY_TAG_KIND: Record<string, StatusKind> = {
  systems_moat: "public",
  inflecting: "reading",
  open_bottleneck: "proposal",
};

function formatLimitLabel(limit: string): string {
  return (
    LIMIT_LABELS[limit] ??
    limit
      .split("_")
      .map((part) => (part ? part[0].toUpperCase() + part.slice(1) : ""))
      .join(" ")
  );
}

function formatMaturityLabel(maturity: string): string {
  return (
    MATURITY_LABEL_MAP[maturity] ??
    maturity
      .split("_")
      .map((part) => (part ? part[0].toUpperCase() + part.slice(1) : ""))
      .join(" ")
  );
}

function countMaturity(subtopics: SotaSubtopic[]) {
  let systemsMoat = 0;
  let inflecting = 0;
  let openBottleneck = 0;
  for (const s of subtopics) {
    if (s.maturity === "systems_moat") systemsMoat += 1;
    else if (s.maturity === "inflecting") inflecting += 1;
    else if (s.maturity === "open_bottleneck") openBottleneck += 1;
  }
  return { systemsMoat, inflecting, openBottleneck };
}

function FutureHorizonPanel({
  horizon,
  heading = "Next 3–5 Years",
}: {
  horizon: SotaFutureHorizon;
  heading?: string;
}) {
  return (
    <div className="srm-horizon-panel">
      <h4 className="srm-panel-title srm-panel-title--horizon">{heading}</h4>
      <div className="srm-horizon-split">
        <div className="srm-horizon-item">
          <span className="srm-sublabel srm-sublabel--rust">2026–2027 Near-Term</span>
          <p className="srm-panel-body">{horizon.near_term_2026_2027}</p>
        </div>
        <div className="srm-horizon-item">
          <span className="srm-sublabel srm-sublabel--espresso">2028–2030 Structural Shift</span>
          <p className="srm-panel-body">{horizon.long_term_2028_2030}</p>
        </div>
      </div>
    </div>
  );
}

function CommercialOpportunityPanel({
  opportunity,
  heading = "Commercial Opportunity",
}: {
  opportunity: SotaCommercialOpportunity;
  heading?: string;
}) {
  return (
    <div className="srm-commercial-panel">
      <h4 className="srm-panel-title srm-panel-title--commercial">{heading}</h4>
      <dl className="srm-commercial-grid">
        <div className="srm-commercial-item">
          <dt className="srm-sublabel srm-sublabel--espresso">Who Buys</dt>
          <dd className="srm-panel-body">{opportunity.who_buys}</dd>
        </div>
        <div className="srm-commercial-item">
          <dt className="srm-sublabel srm-sublabel--rust">Business Value</dt>
          <dd className="srm-panel-body">{opportunity.business_value}</dd>
        </div>
        <div className="srm-commercial-item">
          <dt className="srm-sublabel srm-sublabel--espresso">Winning Product</dt>
          <dd className="srm-panel-body">{opportunity.winning_product_shape}</dd>
        </div>
        <div className="srm-commercial-item">
          <dt className="srm-sublabel srm-sublabel--rust">Durable Moat</dt>
          <dd className="srm-panel-body">{opportunity.durable_moat}</dd>
        </div>
      </dl>
    </div>
  );
}

export function SotaResearchMap({ onJump }: SotaResearchMapProps) {
  const [selectedPillarId, setSelectedPillarId] = useState<string>("all");
  const [selectedLimit, setSelectedLimit] = useState<string>("all");
  const [selectedMaturity, setSelectedMaturity] = useState<string>("all");
  const [focusView, setFocusView] = useState<SotaFocusView>("all");
  const [searchQuery, setSearchQuery] = useState<string>("");

  const pillars = DATA.pillars ?? [];

  const allEntries = useMemo<FlattenedSubtopic[]>(() => {
    const list: FlattenedSubtopic[] = [];
    for (const pillar of pillars) {
      for (const subtopic of pillar.subtopics ?? []) {
        list.push({ pillar, subtopic });
      }
    }
    return list;
  }, [pillars]);

  const totalSubtopics = allEntries.length;

  const totalApproaches = useMemo(
    () =>
      allEntries.reduce(
        (sum, { subtopic }) => sum + (subtopic.solution_approaches?.length ?? 0),
        0,
      ),
    [allEntries],
  );

  const limitCounts = useMemo(() => {
    const counts: Record<string, number> = {};
    for (const limit of FUNDAMENTAL_LIMITS) {
      counts[limit] = 0;
    }
    for (const { subtopic } of allEntries) {
      counts[subtopic.fundamental_limit] = (counts[subtopic.fundamental_limit] ?? 0) + 1;
    }
    return counts;
  }, [allEntries]);

  const maturityCounts = useMemo(() => {
    const counts: Record<string, number> = {
      systems_moat: 0,
      inflecting: 0,
      open_bottleneck: 0,
    };
    for (const { subtopic } of allEntries) {
      counts[subtopic.maturity] = (counts[subtopic.maturity] ?? 0) + 1;
    }
    return counts;
  }, [allEntries]);

  const filteredEntries = useMemo(() => {
    const q = searchQuery.trim().toLowerCase();
    return allEntries.filter(({ pillar, subtopic }) => {
      if (selectedPillarId !== "all" && pillar.id !== selectedPillarId) {
        return false;
      }
      if (selectedLimit !== "all" && subtopic.fundamental_limit !== selectedLimit) {
        return false;
      }
      if (selectedMaturity !== "all" && subtopic.maturity !== selectedMaturity) {
        return false;
      }
      if (q.length > 0) {
        const haystack = [
          pillar.number,
          pillar.title,
          pillar.plane,
          pillar.summary,
          pillar.future_3_to_5_years?.near_term_2026_2027 ?? "",
          pillar.future_3_to_5_years?.long_term_2028_2030 ?? "",
          pillar.commercial_opportunity?.who_buys ?? "",
          pillar.commercial_opportunity?.business_value ?? "",
          pillar.commercial_opportunity?.winning_product_shape ?? "",
          pillar.commercial_opportunity?.durable_moat ?? "",
          subtopic.title,
          subtopic.deep_why_question,
          subtopic.why_it_is_hard ?? "",
          subtopic.fundamental_limit,
          formatLimitLabel(subtopic.fundamental_limit),
          subtopic.maturity,
          formatMaturityLabel(subtopic.maturity),
          subtopic.research_problem,
          ...subtopic.solution_approaches,
          subtopic.what_still_fails,
          ...subtopic.platform_controls,
          subtopic.jump_label,
          subtopic.future_3_to_5_years?.near_term_2026_2027 ?? "",
          subtopic.future_3_to_5_years?.long_term_2028_2030 ?? "",
          subtopic.commercial_opportunity?.who_buys ?? "",
          subtopic.commercial_opportunity?.business_value ?? "",
          subtopic.commercial_opportunity?.winning_product_shape ?? "",
          subtopic.commercial_opportunity?.durable_moat ?? "",
        ]
          .join(" ")
          .toLowerCase();
        if (!haystack.includes(q)) {
          return false;
        }
      }
      return true;
    });
  }, [allEntries, selectedPillarId, selectedLimit, selectedMaturity, searchQuery]);

  const groupedPillars = useMemo(() => {
    const map = new Map<string, { pillar: SotaPillar; subtopics: SotaSubtopic[] }>();
    for (const { pillar, subtopic } of filteredEntries) {
      let group = map.get(pillar.id);
      if (!group) {
        group = { pillar, subtopics: [] };
        map.set(pillar.id, group);
      }
      group.subtopics.push(subtopic);
    }
    return Array.from(map.values());
  }, [filteredEntries]);

  const hasActiveFilters =
    selectedPillarId !== "all" ||
    selectedLimit !== "all" ||
    selectedMaturity !== "all" ||
    focusView !== "all" ||
    searchQuery.trim().length > 0;

  const activePillar = useMemo(
    () => pillars.find((p) => p.id === selectedPillarId) ?? null,
    [pillars, selectedPillarId],
  );

  const resetAllFilters = () => {
    setSelectedPillarId("all");
    setSelectedLimit("all");
    setSelectedMaturity("all");
    setFocusView("all");
    setSearchQuery("");
  };

  const evidenceClass = DATA.evidence_class || "repository_local_only";

  return (
    <section className="srm-root" aria-label={DATA.title || "SOTA Research Map"}>
      <style>{`
        .srm-root {
          display: flex;
          flex-direction: column;
          gap: 18px;
          color: var(--ink, var(--text));
          overflow-x: hidden;
          min-width: 0;
        }
        .srm-root *,
        .srm-root *::before,
        .srm-root *::after {
          box-sizing: border-box;
        }
        .srm-strip {
          background: var(--paper);
          border: 1px solid var(--line);
          border-top: 4px solid var(--rust, var(--accent));
          border-radius: 12px;
          padding: 18px 20px;
          display: flex;
          flex-direction: column;
          gap: 12px;
          min-width: 0;
        }
        .srm-strip-top {
          display: flex;
          flex-wrap: wrap;
          align-items: flex-start;
          justify-content: space-between;
          gap: 12px;
          min-width: 0;
        }
        .srm-title-group {
          display: flex;
          flex-direction: column;
          gap: 4px;
          min-width: 0;
        }
        .srm-eyebrow {
          font-size: 0.72rem;
          font-weight: 700;
          letter-spacing: 0.08em;
          text-transform: uppercase;
          color: var(--rust, var(--accent));
        }
        .srm-title {
          margin: 0;
          font-size: 1.32rem;
          line-height: 1.25;
          color: var(--ink, var(--text));
          font-family: var(--font-display, inherit);
        }
        .srm-metrics-line {
          margin: 0;
          font-size: 0.9rem;
          font-weight: 600;
          color: var(--ink, var(--text));
          line-height: 1.45;
        }
        .srm-plain-explainer {
          margin: 0;
          padding: 10px 14px;
          border-radius: 8px;
          border: 1px solid var(--line);
          border-left: 3px solid var(--rust, var(--accent));
          background: var(--sand);
          font-size: 0.86rem;
          line-height: 1.5;
          color: var(--ink, var(--text));
        }
        .srm-honesty-badge {
          display: inline-flex;
          align-items: center;
          gap: 6px;
          padding: 5px 10px;
          border-radius: 999px;
          border: 1px dashed var(--line);
          background: var(--sand);
          color: var(--muted, var(--sub));
          font-family: var(--font-mono, ui-monospace, SFMono-Regular, Menlo, monospace);
          font-size: 0.74rem;
          line-height: 1.3;
          max-width: 100%;
          overflow-wrap: anywhere;
        }
        .srm-section-head {
          display: flex;
          flex-wrap: wrap;
          align-items: center;
          justify-content: space-between;
          gap: 10px;
          min-width: 0;
        }
        .srm-section-title {
          margin: 0;
          font-size: 0.82rem;
          font-weight: 700;
          letter-spacing: 0.06em;
          text-transform: uppercase;
          color: var(--muted, var(--sub));
        }
        .srm-pillar-grid {
          display: grid;
          grid-template-columns: repeat(3, minmax(0, 1fr));
          gap: 12px;
          min-width: 0;
        }
        .srm-pillar-card {
          text-align: left;
          background: var(--paper);
          border: 1px solid var(--line);
          border-radius: 10px;
          padding: 14px;
          display: flex;
          flex-direction: column;
          gap: 8px;
          min-width: 0;
          color: var(--ink, var(--text));
          transition: border-color 140ms ease, background-color 140ms ease, transform 140ms ease;
        }
        .srm-pillar-card:hover {
          border-color: var(--rust, var(--accent));
          background: var(--sand);
        }
        .srm-pillar-card[aria-pressed="true"] {
          border-color: var(--rust, var(--accent));
          box-shadow: inset 0 0 0 1px var(--rust, var(--accent));
          background: var(--sand);
        }
        .srm-pillar-head {
          display: flex;
          align-items: center;
          justify-content: space-between;
          gap: 8px;
          min-width: 0;
        }
        .srm-pillar-num {
          font-family: var(--font-mono, ui-monospace, SFMono-Regular, Menlo, monospace);
          font-size: 0.8rem;
          font-weight: 700;
          color: var(--rust, var(--accent));
          letter-spacing: 0.04em;
        }
        .srm-plane-badge {
          font-size: 0.7rem;
          font-weight: 600;
          padding: 2px 7px;
          border-radius: 999px;
          border: 1px solid var(--line);
          background: var(--bg);
          color: var(--muted, var(--sub));
          white-space: nowrap;
          overflow: hidden;
          text-overflow: ellipsis;
          max-width: 100%;
        }
        .srm-pillar-title {
          margin: 0;
          font-size: 0.94rem;
          font-weight: 700;
          line-height: 1.3;
          color: var(--ink, var(--text));
        }
        .srm-pillar-summary {
          margin: 0;
          font-size: 0.78rem;
          line-height: 1.4;
          color: var(--muted, var(--sub));
          display: -webkit-box;
          -webkit-line-clamp: 2;
          -webkit-box-orient: vertical;
          overflow: hidden;
        }
        .srm-pillar-meta {
          margin-top: auto;
          padding-top: 6px;
          border-top: 1px solid var(--line);
          display: flex;
          flex-direction: column;
          gap: 6px;
          min-width: 0;
        }
        .srm-pillar-count {
          font-family: var(--font-mono, ui-monospace, SFMono-Regular, Menlo, monospace);
          font-size: 0.72rem;
          color: var(--muted, var(--sub));
        }
        .srm-maturity-dist {
          display: flex;
          flex-wrap: wrap;
          gap: 4px;
        }
        .srm-dist-chip {
          font-size: 0.68rem;
          padding: 1px 6px;
          border-radius: 4px;
          border: 1px solid var(--line);
          background: var(--bg);
          color: var(--ink, var(--text));
          white-space: nowrap;
        }
        .srm-dist-chip--moat {
          border-color: var(--espresso, var(--line));
        }
        .srm-dist-chip--bottleneck {
          border-color: var(--rust, var(--accent));
          color: var(--rust, var(--accent));
        }
        .srm-filter-bar {
          background: var(--paper);
          border: 1px solid var(--line);
          border-radius: 12px;
          padding: 16px 18px;
          display: flex;
          flex-direction: column;
          gap: 14px;
          min-width: 0;
        }
        .srm-search-row {
          display: flex;
          flex-wrap: wrap;
          align-items: center;
          gap: 10px;
          min-width: 0;
        }
        .srm-search-input {
          flex: 1 1 260px;
          min-width: 0;
          width: 100%;
          padding: 9px 12px;
          border-radius: 8px;
          border: 1px solid var(--line);
          background: var(--bg);
          color: var(--ink, var(--text));
          font-size: 0.9rem;
        }
        .srm-search-input::placeholder {
          color: var(--muted, var(--sub));
        }
        .srm-search-input:focus-visible {
          outline: 2px solid var(--rust, var(--accent));
          outline-offset: 2px;
        }
        .srm-filter-group {
          display: flex;
          flex-direction: column;
          gap: 6px;
          min-width: 0;
        }
        .srm-filter-label {
          font-size: 0.72rem;
          font-weight: 700;
          text-transform: uppercase;
          letter-spacing: 0.06em;
          color: var(--muted, var(--sub));
        }
        .srm-pill-row {
          display: flex;
          flex-wrap: wrap;
          gap: 6px;
          min-width: 0;
        }
        .srm-pill {
          padding: 5px 10px;
          border-radius: 999px;
          border: 1px solid var(--line);
          background: var(--bg);
          color: var(--ink, var(--text));
          font-size: 0.78rem;
          font-weight: 500;
          line-height: 1.3;
          transition: border-color 120ms ease, background-color 120ms ease, color 120ms ease;
        }
        .srm-pill:hover {
          border-color: var(--rust, var(--accent));
        }
        .srm-pill[aria-pressed="true"] {
          background: var(--espresso, var(--ink));
          color: var(--paper, var(--bg));
          border-color: var(--espresso, var(--ink));
          font-weight: 600;
        }
        .srm-results-bar {
          display: flex;
          flex-wrap: wrap;
          align-items: center;
          justify-content: space-between;
          gap: 10px;
          font-size: 0.84rem;
          color: var(--muted, var(--sub));
          min-width: 0;
        }
        .srm-results-bar strong {
          color: var(--ink, var(--text));
        }
        .srm-cards-list {
          display: flex;
          flex-direction: column;
          gap: 16px;
          min-width: 0;
        }
        .srm-subtopic-card {
          background: var(--paper);
          border: 1px solid var(--line);
          border-radius: 12px;
          padding: 20px;
          display: flex;
          flex-direction: column;
          gap: 16px;
          min-width: 0;
        }
        .srm-card-header {
          display: flex;
          flex-direction: column;
          gap: 10px;
          padding-bottom: 14px;
          border-bottom: 1px solid var(--line);
          min-width: 0;
        }
        .srm-card-badges {
          display: flex;
          flex-wrap: wrap;
          align-items: center;
          gap: 8px;
          min-width: 0;
        }
        .srm-pillar-ref {
          font-family: var(--font-mono, ui-monospace, SFMono-Regular, Menlo, monospace);
          font-size: 0.74rem;
          font-weight: 600;
          padding: 3px 8px;
          border-radius: 6px;
          border: 1px solid var(--line);
          background: var(--sand);
          color: var(--ink, var(--text));
          max-width: 100%;
          overflow-wrap: anywhere;
        }
        .srm-card-title {
          margin: 0;
          font-size: 1.14rem;
          line-height: 1.3;
          color: var(--ink, var(--text));
          font-family: var(--font-display, inherit);
        }
        .srm-deep-why {
          margin: 0;
          padding: 10px 14px;
          border-left: 3px solid var(--rust, var(--accent));
          background: var(--sand);
          border-radius: 0 8px 8px 0;
          font-style: italic;
          font-size: 0.94rem;
          line-height: 1.5;
          color: var(--ink, var(--text));
          overflow-wrap: anywhere;
        }
        .srm-deep-why-label {
          display: block;
          font-style: normal;
          font-size: 0.7rem;
          font-weight: 700;
          letter-spacing: 0.06em;
          text-transform: uppercase;
          color: var(--rust, var(--accent));
          margin-bottom: 3px;
        }
        .srm-quad-grid {
          display: grid;
          grid-template-columns: repeat(2, minmax(0, 1fr));
          gap: 14px;
          min-width: 0;
        }
        .srm-panel {
          background: var(--bg);
          border: 1px solid var(--line);
          border-radius: 10px;
          padding: 14px 16px;
          display: flex;
          flex-direction: column;
          gap: 8px;
          min-width: 0;
        }
        .srm-panel--boundary {
          border-color: var(--rust, var(--accent));
        }
        .srm-panel-title {
          margin: 0;
          font-size: 0.76rem;
          font-weight: 700;
          letter-spacing: 0.05em;
          text-transform: uppercase;
          color: var(--muted, var(--sub));
        }
        .srm-panel--boundary .srm-panel-title {
          color: var(--rust, var(--accent));
        }
        .srm-panel-body {
          margin: 0;
          font-size: 0.88rem;
          line-height: 1.55;
          color: var(--ink, var(--text));
          overflow-wrap: anywhere;
        }
        .srm-solution-list {
          margin: 0;
          padding-left: 18px;
          display: flex;
          flex-direction: column;
          gap: 6px;
          font-size: 0.88rem;
          line-height: 1.5;
          color: var(--ink, var(--text));
        }
        .srm-solution-list li {
          overflow-wrap: anywhere;
        }
        .srm-controls-panel {
          background: var(--bg);
          border: 1px solid var(--line);
          border-radius: 10px;
          padding: 14px 16px;
          display: flex;
          flex-direction: column;
          gap: 12px;
          min-width: 0;
        }
        .srm-controls-row {
          display: flex;
          flex-wrap: wrap;
          align-items: center;
          justify-content: space-between;
          gap: 12px;
          min-width: 0;
        }
        .srm-control-badges {
          display: flex;
          flex-wrap: wrap;
          gap: 6px;
          min-width: 0;
        }
        .srm-control-badge {
          font-family: var(--font-mono, ui-monospace, SFMono-Regular, Menlo, monospace);
          font-size: 0.74rem;
          padding: 3px 8px;
          border-radius: 6px;
          border: 1px solid var(--line);
          background: var(--paper);
          color: var(--ink, var(--text));
          max-width: 100%;
          overflow-wrap: anywhere;
        }
        .srm-jump-action {
          flex-shrink: 0;
        }
        .srm-empty {
          background: var(--paper);
          border: 1px dashed var(--line);
          border-radius: 12px;
          padding: 28px 20px;
          text-align: center;
          display: flex;
          flex-direction: column;
          align-items: center;
          gap: 10px;
          color: var(--muted, var(--sub));
        }
        .srm-empty p {
          margin: 0;
          font-size: 0.92rem;
        }
        .srm-focus-row {
          display: flex;
          flex-wrap: wrap;
          align-items: center;
          gap: 8px;
          min-width: 0;
        }
        .srm-focus-pill {
          padding: 6px 13px;
          border-radius: 999px;
          border: 1px solid var(--line);
          background: var(--bg);
          color: var(--ink, var(--text));
          font-size: 0.8rem;
          font-weight: 600;
          line-height: 1.3;
          transition: border-color 120ms ease, background-color 120ms ease, color 120ms ease;
        }
        .srm-focus-pill:hover {
          border-color: var(--rust, var(--accent));
          background: var(--sand);
        }
        .srm-focus-pill[aria-pressed="true"] {
          background: var(--rust, var(--accent));
          color: var(--paper, #fffaf2);
          border-color: var(--rust, var(--accent));
        }
        .srm-focus-hint {
          font-size: 0.78rem;
          color: var(--muted, var(--sub));
          line-height: 1.4;
        }
        .srm-pillar-group {
          display: flex;
          flex-direction: column;
          gap: 14px;
          min-width: 0;
        }
        .srm-pillar-brief {
          background: var(--paper);
          border: 1px solid var(--line);
          border-left: 4px solid var(--espresso, var(--ink));
          border-radius: 12px;
          padding: 18px 20px;
          display: flex;
          flex-direction: column;
          gap: 14px;
          min-width: 0;
        }
        .srm-pillar-brief-head {
          display: flex;
          flex-direction: column;
          gap: 6px;
          min-width: 0;
        }
        .srm-pillar-brief-meta {
          display: flex;
          flex-wrap: wrap;
          align-items: center;
          gap: 8px;
          min-width: 0;
        }
        .srm-pillar-brief-title {
          margin: 0;
          font-size: 1.08rem;
          line-height: 1.3;
          color: var(--ink, var(--text));
          font-family: var(--font-display, inherit);
        }
        .srm-pillar-brief-summary {
          margin: 0;
          font-size: 0.88rem;
          line-height: 1.55;
          color: var(--muted, var(--sub));
          overflow-wrap: anywhere;
        }
        .srm-why-hard-panel {
          background: var(--sand);
          border: 1px solid var(--line);
          border-left: 3px solid var(--espresso, var(--ink));
          border-radius: 10px;
          padding: 12px 15px;
          display: flex;
          flex-direction: column;
          gap: 6px;
          min-width: 0;
        }
        .srm-panel-title--why-hard {
          color: var(--espresso, var(--ink));
        }
        .srm-wave1-stack {
          display: flex;
          flex-direction: column;
          gap: 12px;
          min-width: 0;
        }
        .srm-horizon-panel {
          background: var(--sand);
          border: 1px solid var(--line);
          border-top: 3px solid var(--rust, var(--accent));
          border-radius: 10px;
          padding: 14px 16px;
          display: flex;
          flex-direction: column;
          gap: 10px;
          min-width: 0;
        }
        .srm-panel-title--horizon {
          color: var(--rust, var(--accent));
        }
        .srm-horizon-split {
          display: grid;
          grid-template-columns: repeat(2, minmax(0, 1fr));
          gap: 12px;
          min-width: 0;
        }
        .srm-horizon-item {
          background: var(--paper);
          border: 1px solid var(--line);
          border-radius: 8px;
          padding: 11px 13px;
          display: flex;
          flex-direction: column;
          gap: 5px;
          min-width: 0;
        }
        .srm-commercial-panel {
          background: var(--bg);
          border: 1px solid var(--line);
          border-top: 3px solid var(--espresso, var(--ink));
          border-radius: 10px;
          padding: 14px 16px;
          display: flex;
          flex-direction: column;
          gap: 10px;
          min-width: 0;
        }
        .srm-panel-title--commercial {
          color: var(--espresso, var(--ink));
        }
        .srm-commercial-grid {
          margin: 0;
          display: grid;
          grid-template-columns: repeat(2, minmax(0, 1fr));
          gap: 10px;
          min-width: 0;
        }
        .srm-commercial-item {
          background: var(--paper);
          border: 1px solid var(--line);
          border-radius: 8px;
          padding: 10px 12px;
          display: flex;
          flex-direction: column;
          gap: 4px;
          min-width: 0;
        }
        .srm-commercial-item dd {
          margin: 0;
        }
        .srm-sublabel {
          font-size: 0.7rem;
          font-weight: 700;
          letter-spacing: 0.05em;
          text-transform: uppercase;
        }
        .srm-sublabel--rust {
          color: var(--rust, var(--accent));
        }
        .srm-sublabel--espresso {
          color: var(--espresso, var(--ink));
        }
        @media (max-width: 1080px) {
          .srm-pillar-grid {
            grid-template-columns: repeat(2, minmax(0, 1fr));
          }
        }
        @media (max-width: 760px) {
          .srm-strip {
            padding: 14px;
          }
          .srm-pillar-grid {
            grid-template-columns: 1fr;
          }
          .srm-quad-grid {
            grid-template-columns: 1fr;
          }
          .srm-horizon-split {
            grid-template-columns: 1fr;
          }
          .srm-commercial-grid {
            grid-template-columns: 1fr;
          }
          .srm-pillar-brief {
            padding: 14px;
          }
          .srm-filter-bar {
            padding: 14px;
          }
          .srm-subtopic-card {
            padding: 14px;
          }
          .srm-controls-row {
            flex-direction: column;
            align-items: flex-start;
          }
        }
      `}</style>

      {/* 1. Top Executive Summary Strip */}
      <header className="srm-strip">
        <div className="srm-strip-top">
          <div className="srm-title-group">
            <span className="srm-eyebrow">SOTA Research Map · First-Principles Architecture</span>
            <h2 className="srm-title">{DATA.title}</h2>
            <p className="srm-metrics-line">
              {pillars.length} Pillars · {totalSubtopics} Subtopics · {totalSubtopics} Open Research
              Problems · {totalApproaches} Solution Approaches · {FUNDAMENTAL_LIMITS.length}{" "}
              Hard Limits
            </p>
          </div>
          <div className="srm-honesty-badge" title="ADR-238 Evidence Boundary & Plain-Language Gate">
            <span>{evidenceClass} · 0 clichés · 0 circular words</span>
          </div>
        </div>
        <p className="srm-plain-explainer">
          <strong>No AI Background Needed:</strong> Each <strong>Pillar</strong> is a core job an
          AI helper must handle, each <strong>Open Problem</strong> is a real-world failure
          researchers are still solving, and each <strong>Hard Limit</strong> is the underlying
          bottleneck (such as Missing Facts, Rework &amp; Waiting, or a Bad Grader Score) that
          causes it.
        </p>
      </header>

      {/* 2. Interactive Pillar Overview Grid */}
      <div className="srm-section-head">
        <h3 className="srm-section-title">
          {pillars.length} Pillars Overview (Select a Pillar to Filter)
        </h3>
        <Button
          variant={selectedPillarId === "all" ? "primary" : "secondary"}
          size="sm"
          onClick={() => setSelectedPillarId("all")}
          aria-pressed={selectedPillarId === "all"}
        >
          All {pillars.length} Pillars
        </Button>
      </div>

      <div className="srm-pillar-grid" role="group" aria-label="SOTA Research Pillars">
        {pillars.map((pillar) => {
          const isSelected = selectedPillarId === pillar.id;
          const dist = countMaturity(pillar.subtopics ?? []);
          return (
            <button
              key={pillar.id}
              type="button"
              className="srm-pillar-card"
              aria-pressed={isSelected}
              onClick={() => setSelectedPillarId(isSelected ? "all" : pillar.id)}
            >
              <div className="srm-pillar-head">
                <span className="srm-pillar-num">{pillar.number}</span>
                <span className="srm-plane-badge">{pillar.plane}</span>
              </div>
              <h4 className="srm-pillar-title">{pillar.title}</h4>
              <p className="srm-pillar-summary">{pillar.summary}</p>
              <div className="srm-pillar-meta">
                <span className="srm-pillar-count">
                  {(pillar.subtopics ?? []).length} subtopics
                </span>
                <div className="srm-maturity-dist">
                  {dist.systemsMoat > 0 && (
                    <span className="srm-dist-chip srm-dist-chip--moat">
                      {dist.systemsMoat} Systems Moat
                    </span>
                  )}
                  {dist.inflecting > 0 && (
                    <span className="srm-dist-chip">{dist.inflecting} Inflecting</span>
                  )}
                  {dist.openBottleneck > 0 && (
                    <span className="srm-dist-chip srm-dist-chip--bottleneck">
                      {dist.openBottleneck} Open Bottleneck
                    </span>
                  )}
                </div>
              </div>
            </button>
          );
        })}
      </div>

      {/* 3. Multi-Facet Filter Bar */}
      <div className="srm-filter-bar" role="region" aria-label="SOTA Research Filters">
        <div className="srm-search-row">
          <input
            type="search"
            className="srm-search-input"
            aria-label="Search SOTA topics, problems, and solutions"
            placeholder="Search SOTA topics, problems, 3–5 year horizon, buyers, or platform controls…"
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
          />
          {hasActiveFilters && (
            <Button variant="quiet" size="sm" onClick={resetAllFilters}>
              Reset filters
            </Button>
          )}
        </div>

        <div className="srm-filter-group">
          <span className="srm-filter-label">Focus View</span>
          <div className="srm-focus-row" role="group" aria-label="Focus View">
            {FOCUS_VIEW_OPTIONS.map((opt) => (
              <button
                key={opt.id}
                type="button"
                className="srm-focus-pill"
                aria-pressed={focusView === opt.id}
                onClick={() => setFocusView(opt.id)}
              >
                {opt.label}
              </button>
            ))}
            <span className="srm-focus-hint">
              {FOCUS_VIEW_OPTIONS.find((opt) => opt.id === focusView)?.hint}
            </span>
          </div>
        </div>

        <div className="srm-filter-group">
          <span className="srm-filter-label">Hard Limit</span>
          <div className="srm-pill-row" role="group" aria-label="Filter by Hard Limit">
            <button
              type="button"
              className="srm-pill"
              aria-pressed={selectedLimit === "all"}
              onClick={() => setSelectedLimit("all")}
            >
              All 6 Hard Limits ({totalSubtopics})
            </button>
            {FUNDAMENTAL_LIMITS.map((limit) => (
              <button
                key={limit}
                type="button"
                className="srm-pill"
                aria-pressed={selectedLimit === limit}
                onClick={() => setSelectedLimit(selectedLimit === limit ? "all" : limit)}
              >
                {formatLimitLabel(limit)} ({limitCounts[limit] ?? 0})
              </button>
            ))}
          </div>
        </div>

        <div className="srm-filter-group">
          <span className="srm-filter-label">Maturity</span>
          <div className="srm-pill-row" role="group" aria-label="Filter by Maturity">
            <button
              type="button"
              className="srm-pill"
              aria-pressed={selectedMaturity === "all"}
              onClick={() => setSelectedMaturity("all")}
            >
              All Maturities ({totalSubtopics})
            </button>
            {MATURITY_OPTIONS.map((opt) => (
              <button
                key={opt.id}
                type="button"
                className="srm-pill"
                aria-pressed={selectedMaturity === opt.id}
                onClick={() => setSelectedMaturity(selectedMaturity === opt.id ? "all" : opt.id)}
              >
                {opt.label} ({maturityCounts[opt.id] ?? 0})
              </button>
            ))}
          </div>
        </div>
      </div>

      {/* Results Count Bar */}
      <div className="srm-results-bar" aria-live="polite">
        <span>
          Showing <strong>{filteredEntries.length}</strong> of <strong>{totalSubtopics}</strong>{" "}
          subtopics across <strong>{groupedPillars.length}</strong>{" "}
          {groupedPillars.length === 1 ? "pillar" : "pillars"}
          {activePillar ? (
            <>
              {" "}
              in{" "}
              <strong>
                Pillar {activePillar.number} · {activePillar.title}
              </strong>
            </>
          ) : null}
          {focusView !== "all" ? (
            <>
              {" "}
              · Focus:{" "}
              <strong>{FOCUS_VIEW_OPTIONS.find((opt) => opt.id === focusView)?.label}</strong>
            </>
          ) : null}
        </span>
        {selectedPillarId !== "all" && (
          <Button variant="quiet" size="sm" onClick={() => setSelectedPillarId("all")}>
            All {pillars.length} Pillars
          </Button>
        )}
      </div>

      {/* 4. Structured Pillar Summaries & Subtopic Breakdown Cards */}
      {filteredEntries.length === 0 ? (
        <div className="srm-empty">
          <p>No SOTA subtopics match the active filters.</p>
          <Button variant="secondary" size="sm" onClick={resetAllFilters}>
            Reset all filters
          </Button>
        </div>
      ) : (
        <div className="srm-cards-list">
          {groupedPillars.map(({ pillar, subtopics }) => (
            <div key={pillar.id} className="srm-pillar-group">
              {/* Pillar Summary with Wave 1 Horizon & Commercial Panels */}
              <section
                className="srm-pillar-brief"
                aria-label={`Pillar ${pillar.number} Summary: ${pillar.title}`}
              >
                <div className="srm-pillar-brief-head">
                  <div className="srm-pillar-brief-meta">
                    <span className="srm-pillar-ref">Pillar {pillar.number}</span>
                    <span className="srm-plane-badge">{pillar.plane}</span>
                    <span className="srm-pillar-count">
                      {subtopics.length} {subtopics.length === 1 ? "subtopic" : "subtopics"} shown
                    </span>
                  </div>
                  <h3 className="srm-pillar-brief-title">{pillar.title}</h3>
                  <p className="srm-pillar-brief-summary">{pillar.summary}</p>
                </div>

                {(pillar.future_3_to_5_years || pillar.commercial_opportunity) && (
                  <div className="srm-wave1-stack">
                    {(focusView === "all" || focusView === "future") &&
                      pillar.future_3_to_5_years && (
                        <FutureHorizonPanel
                          horizon={pillar.future_3_to_5_years}
                          heading={`Pillar ${pillar.number} · Next 3–5 Years`}
                        />
                      )}
                    {(focusView === "all" || focusView === "commercial") &&
                      pillar.commercial_opportunity && (
                        <CommercialOpportunityPanel
                          opportunity={pillar.commercial_opportunity}
                          heading={`Pillar ${pillar.number} · Commercial Opportunity`}
                        />
                      )}
                  </div>
                )}
              </section>

              {/* Subtopic Breakdown Cards */}
              {subtopics.map((subtopic) => (
                <article key={subtopic.id} className="srm-subtopic-card">
                  {/* Header */}
                  <div className="srm-card-header">
                    <div className="srm-card-badges">
                      <span className="srm-pillar-ref">
                        Pillar {pillar.number} · {pillar.title}
                      </span>
                      <StatusTag kind={LIMIT_TAG_KIND[subtopic.fundamental_limit] ?? "reading"}>
                        {formatLimitLabel(subtopic.fundamental_limit)}
                      </StatusTag>
                      <StatusTag kind={MATURITY_TAG_KIND[subtopic.maturity] ?? "reading"}>
                        {formatMaturityLabel(subtopic.maturity)}
                      </StatusTag>
                    </div>

                    <h3 className="srm-card-title">{subtopic.title}</h3>

                    <blockquote className="srm-deep-why">
                      <span className="srm-deep-why-label">Deep &ldquo;Why?&rdquo; Question</span>
                      {subtopic.deep_why_question}
                    </blockquote>
                  </div>

                  {/* Why It Is Hard */}
                  {subtopic.why_it_is_hard && (
                    <div className="srm-why-hard-panel">
                      <h4 className="srm-panel-title srm-panel-title--why-hard">Why It Is Hard</h4>
                      <p className="srm-panel-body">{subtopic.why_it_is_hard}</p>
                    </div>
                  )}

                  {/* Full Technical Breakdown (All Sections view) */}
                  {focusView === "all" && (
                    <div className="srm-quad-grid">
                      <div className="srm-panel">
                        <h4 className="srm-panel-title">1. Open Research Problem</h4>
                        <p className="srm-panel-body">{subtopic.research_problem}</p>
                      </div>

                      <div className="srm-panel">
                        <h4 className="srm-panel-title">2. SOTA Solution Approaches</h4>
                        <ul className="srm-solution-list">
                          {(subtopic.solution_approaches ?? []).map((approach, idx) => (
                            <li key={`${subtopic.id}-sol-${idx}`}>{approach}</li>
                          ))}
                        </ul>
                      </div>

                      <div className="srm-panel srm-panel--boundary">
                        <h4 className="srm-panel-title">3. What Still Fails / Boundary Condition</h4>
                        <p className="srm-panel-body">{subtopic.what_still_fails}</p>
                      </div>

                      <div className="srm-controls-panel">
                        <h4 className="srm-panel-title">4. Platform Controls &amp; Live Proof Link</h4>
                        <div className="srm-controls-row">
                          <div className="srm-control-badges">
                            {(subtopic.platform_controls ?? []).map((ctrl) => (
                              <span key={`${subtopic.id}-ctrl-${ctrl}`} className="srm-control-badge">
                                {ctrl}
                              </span>
                            ))}
                          </div>
                          <div className="srm-jump-action">
                            {subtopic.jump_tab === "guide" ? (
                              <Button variant="secondary" size="sm" href="/guide">
                                {subtopic.jump_label}
                              </Button>
                            ) : (
                              <Button
                                variant="secondary"
                                size="sm"
                                onClick={() => onJump?.(subtopic.jump_tab, subtopic.fundamental_limit)}
                              >
                                {subtopic.jump_label}
                              </Button>
                            )}
                          </div>
                        </div>
                      </div>
                    </div>
                  )}

                  {/* Wave 1 Horizon & Commercial Panels */}
                  {(subtopic.future_3_to_5_years || subtopic.commercial_opportunity) && (
                    <div className="srm-wave1-stack">
                      {(focusView === "all" || focusView === "future") &&
                        subtopic.future_3_to_5_years && (
                          <FutureHorizonPanel horizon={subtopic.future_3_to_5_years} />
                        )}
                      {(focusView === "all" || focusView === "commercial") &&
                        subtopic.commercial_opportunity && (
                          <CommercialOpportunityPanel
                            opportunity={subtopic.commercial_opportunity}
                          />
                        )}
                    </div>
                  )}

                  {/* Compact Platform Controls & Live Proof Link in Focused Views */}
                  {focusView !== "all" && (
                    <div className="srm-controls-panel">
                      <h4 className="srm-panel-title">Platform Controls &amp; Live Proof Link</h4>
                      <div className="srm-controls-row">
                        <div className="srm-control-badges">
                          {(subtopic.platform_controls ?? []).map((ctrl) => (
                            <span key={`${subtopic.id}-ctrl-${ctrl}`} className="srm-control-badge">
                              {ctrl}
                            </span>
                          ))}
                        </div>
                        <div className="srm-jump-action">
                          {subtopic.jump_tab === "guide" ? (
                            <Button variant="secondary" size="sm" href="/guide">
                              {subtopic.jump_label}
                            </Button>
                          ) : (
                            <Button
                              variant="secondary"
                              size="sm"
                              onClick={() => onJump?.(subtopic.jump_tab, subtopic.fundamental_limit)}
                            >
                              {subtopic.jump_label}
                            </Button>
                          )}
                        </div>
                      </div>
                    </div>
                  )}
                </article>
              ))}
            </div>
          ))}
        </div>
      )}
    </section>
  );
}

export default SotaResearchMap;
