import { useMemo, useState } from "react";
import startupPatentLandscapeRaw from "./generated/startup-patent-landscape.json";
import { StatusTag, type StatusKind } from "./signal-desk-ui/src/components/Status";

/* ============================================================================
 * Types (100% matched to generated/startup-patent-landscape.json)
 * ========================================================================== */

export interface UsptoTrendPoint {
  period: string;
  applications: number;
  llm_title_count: number;
}

export interface TopLlmFiler {
  assignee: string;
  count: number;
}

export interface NotablePatentCluster {
  patent_id: string;
  title: string;
  focus: string;
  crowding: "High" | "Medium" | "Low";
  open_whitespace: string;
}

export interface LandscapeStartup {
  name: string;
  unique_value_prop: string;
}

export interface LandscapeCategory {
  id: string;
  number: string;
  name: string;
  hard_limit: string;
  crowding_score: number;
  whitespace_score: number;
  problem_solved: string;
  sota_tech_today: string;
  startups: LandscapeStartup[];
  where_startups_fail: string;
  whitespace_opportunity: string;
  patent_density: "High" | "Medium" | "Low";
  patent_whitespace: string;
}

export interface OpenWhitespaceBet {
  id: string;
  title: string;
  why_open: string;
  who_pays: string;
  defensible_ip: string;
}

export interface StartupPatentLandscapeData {
  schema_version: string;
  title: string;
  generated_date: string;
  evidence_note: string;
  uspto_genai_trend: UsptoTrendPoint[];
  top_llm_filers_2026: TopLlmFiler[];
  notable_patent_clusters: NotablePatentCluster[];
  categories: LandscapeCategory[];
  open_whitespace_bets: OpenWhitespaceBet[];
}

const landscapeData = startupPatentLandscapeRaw as StartupPatentLandscapeData;

const KEYNOTE_DECK_HREF = "/exports/agent-os-state-of-field-startups-patents-deck.html";

const PATENT_DENSITY_OPTIONS = ["All", "High", "Medium", "Low"] as const;
type PatentDensityFilter = (typeof PATENT_DENSITY_OPTIONS)[number];

const DENSITY_TAG_KIND: Record<"High" | "Medium" | "Low", StatusKind> = {
  High: "proposal",
  Medium: "reading",
  Low: "public",
};

const LANDSCAPE_STYLES = `
.spl-wrap {
  display: flex;
  flex-direction: column;
  gap: 20px;
  min-width: 0;
  color: var(--ink, #2A211C);
}
.spl-card {
  background: var(--paper, #FAF6F0);
  border: 1px solid var(--line, #DCD3C4);
  border-radius: 10px;
  padding: 20px;
  min-width: 0;
}
.spl-hero {
  background: var(--paper, #FAF6F0);
  border: 1px solid var(--line, #DCD3C4);
  border-top: 4px solid #B84A27;
  border-radius: 10px;
  padding: 22px;
  display: grid;
  grid-template-columns: minmax(0, 1.2fr) minmax(260px, 0.8fr);
  gap: 22px;
  align-items: center;
}
.spl-eyebrow {
  font-size: 0.74rem;
  font-weight: 700;
  letter-spacing: 0.09em;
  text-transform: uppercase;
  color: #B84A27;
  margin: 0 0 6px;
}
.spl-hero h2 {
  margin: 0 0 10px;
  font-size: clamp(1.35rem, 2.2vw, 1.8rem);
  line-height: 1.2;
  color: #2A211C;
  letter-spacing: -0.02em;
}
.spl-hero-note {
  margin: 0 0 14px;
  font-size: 0.9rem;
  line-height: 1.55;
  color: #5A4D44;
}
.spl-kpi-row {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  margin-bottom: 16px;
}
.spl-kpi-pill {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 5px 11px;
  border-radius: 999px;
  background: #EFE6D8;
  border: 1px solid #D8CBB8;
  color: #2A211C;
  font-size: 0.79rem;
  font-weight: 700;
}
.spl-deck-cta {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  padding: 11px 16px;
  border-radius: 8px;
  background: #2A211C;
  color: #FAF6F0;
  font-size: 0.88rem;
  font-weight: 700;
  text-decoration: none;
  border: 1px solid #2A211C;
  transition: background-color 140ms ease, border-color 140ms ease;
}
.spl-deck-cta:hover {
  background: #B84A27;
  border-color: #B84A27;
}
.spl-hero-plate,
.spl-side-plate {
  margin: 0;
  background: #EFE6D8;
  border: 1px solid #D8CBB8;
  border-radius: 10px;
  overflow: hidden;
  display: flex;
  flex-direction: column;
}
.spl-hero-plate img,
.spl-side-plate img {
  width: 100%;
  height: auto;
  display: block;
  object-fit: cover;
}
.spl-hero-plate figcaption,
.spl-side-plate figcaption {
  padding: 9px 12px;
  font-size: 0.76rem;
  line-height: 1.4;
  color: #5A4D44;
  background: #EFE6D8;
  border-top: 1px solid #D8CBB8;
}
.spl-section-head {
  display: flex;
  flex-wrap: wrap;
  justify-content: space-between;
  align-items: flex-end;
  gap: 10px;
  margin-bottom: 14px;
}
.spl-section-head h3 {
  margin: 0;
  font-size: 1.18rem;
  line-height: 1.25;
  color: #2A211C;
}
.spl-section-sub {
  margin: 4px 0 0;
  font-size: 0.86rem;
  color: #5A4D44;
  line-height: 1.45;
}
.spl-matrix-grid {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 10px;
}
.spl-matrix-cell {
  text-align: left;
  background: #EFE6D8;
  border: 1px solid #D8CBB8;
  border-radius: 8px;
  padding: 11px 12px;
  display: flex;
  flex-direction: column;
  gap: 7px;
  color: #2A211C;
  cursor: pointer;
  transition: border-color 120ms ease, background-color 120ms ease;
}
.spl-matrix-cell:hover {
  border-color: #B84A27;
}
.spl-matrix-cell[aria-pressed="true"] {
  background: #FAF6F0;
  border-color: #B84A27;
  box-shadow: inset 0 0 0 1px #B84A27;
}
.spl-matrix-title {
  display: flex;
  justify-content: space-between;
  align-items: baseline;
  gap: 8px;
  font-size: 0.83rem;
  font-weight: 700;
  line-height: 1.3;
}
.spl-matrix-num {
  color: #B84A27;
  font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
  font-size: 0.76rem;
}
.spl-bar-row {
  display: grid;
  grid-template-columns: 74px minmax(0, 1fr) 26px;
  align-items: center;
  gap: 6px;
  font-size: 0.73rem;
  color: #5A4D44;
}
.spl-bar-track {
  height: 7px;
  border-radius: 999px;
  background: #E2D6C5;
  overflow: hidden;
}
.spl-bar-fill-crowd {
  height: 100%;
  border-radius: 999px;
  background: #2A211C;
}
.spl-bar-fill-white {
  height: 100%;
  border-radius: 999px;
  background: #B84A27;
}
.spl-bar-val {
  text-align: right;
  font-weight: 700;
  font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
  color: #2A211C;
}
.spl-legend {
  display: flex;
  flex-wrap: wrap;
  gap: 12px;
  font-size: 0.76rem;
  color: #5A4D44;
}
.spl-legend-dot {
  display: inline-block;
  width: 10px;
  height: 10px;
  border-radius: 999px;
  margin-right: 5px;
  vertical-align: middle;
}
.spl-filters-bar {
  display: flex;
  flex-direction: column;
  gap: 12px;
  background: #EFE6D8;
  border: 1px solid #D8CBB8;
  border-radius: 10px;
  padding: 14px 16px;
}
.spl-filter-row {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 8px;
}
.spl-filter-label {
  font-size: 0.74rem;
  font-weight: 700;
  text-transform: uppercase;
  letter-spacing: 0.08em;
  color: #5A4D44;
  min-width: 96px;
}
.spl-pill {
  padding: 5px 11px;
  border-radius: 999px;
  border: 1px solid #D2C4AE;
  background: #FAF6F0;
  color: #2A211C;
  font-size: 0.8rem;
  font-weight: 600;
  cursor: pointer;
}
.spl-pill[aria-pressed="true"] {
  background: #2A211C;
  border-color: #2A211C;
  color: #FAF6F0;
}
.spl-search-input {
  flex: 1 1 260px;
  min-width: 0;
  padding: 8px 12px;
  border-radius: 7px;
  border: 1px solid #CBBBA4;
  background: #FAF6F0;
  color: #2A211C;
  font-size: 0.88rem;
}
.spl-reset-btn {
  padding: 7px 12px;
  border-radius: 7px;
  border: 1px solid #B84A27;
  background: transparent;
  color: #B84A27;
  font-size: 0.8rem;
  font-weight: 700;
  cursor: pointer;
}
.spl-cat-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(340px, 1fr));
  gap: 16px;
}
.spl-cat-card {
  background: #FAF6F0;
  border: 1px solid #DCD3C4;
  border-radius: 10px;
  padding: 18px;
  display: flex;
  flex-direction: column;
  gap: 12px;
  min-width: 0;
}
.spl-cat-head {
  display: flex;
  flex-direction: column;
  gap: 8px;
  padding-bottom: 10px;
  border-bottom: 1px solid #E5DBCC;
}
.spl-cat-head-top {
  display: flex;
  flex-wrap: wrap;
  justify-content: space-between;
  align-items: center;
  gap: 8px;
}
.spl-cat-num {
  font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
  font-size: 0.78rem;
  font-weight: 700;
  color: #B84A27;
}
.spl-cat-card h4 {
  margin: 0;
  font-size: 1.08rem;
  line-height: 1.25;
  color: #2A211C;
}
.spl-field-block {
  display: flex;
  flex-direction: column;
  gap: 3px;
}
.spl-field-label {
  font-size: 0.72rem;
  font-weight: 700;
  text-transform: uppercase;
  letter-spacing: 0.08em;
  color: #7A6759;
}
.spl-field-text {
  margin: 0;
  font-size: 0.86rem;
  line-height: 1.5;
  color: #2A211C;
}
.spl-startup-list {
  display: flex;
  flex-direction: column;
  gap: 6px;
  margin-top: 3px;
}
.spl-startup-row {
  background: #EFE6D8;
  border: 1px solid #E0D3C0;
  border-radius: 7px;
  padding: 8px 10px;
  font-size: 0.82rem;
  line-height: 1.45;
  color: #2A211C;
}
.spl-startup-name {
  font-weight: 700;
  color: #2A211C;
  margin-right: 6px;
}
.spl-callout-fail {
  background: #F7ECE6;
  border: 1px solid #E4C7B9;
  border-left: 3px solid #B84A27;
  border-radius: 7px;
  padding: 9px 11px;
}
.spl-callout-white {
  background: #EFE6D8;
  border: 1px solid #D8CBB8;
  border-left: 3px solid #2A211C;
  border-radius: 7px;
  padding: 9px 11px;
}
.spl-patent-top {
  display: grid;
  grid-template-columns: minmax(0, 1.15fr) minmax(260px, 0.85fr);
  gap: 18px;
  align-items: stretch;
  margin-bottom: 18px;
}
.spl-chart-box {
  background: #EFE6D8;
  border: 1px solid #D8CBB8;
  border-radius: 10px;
  padding: 16px;
  display: flex;
  flex-direction: column;
  justify-content: space-between;
  gap: 12px;
}
.spl-filers-row {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 8px;
  padding-top: 10px;
  border-top: 1px solid #D8CBB8;
}
.spl-filer-pill {
  padding: 4px 10px;
  border-radius: 999px;
  background: #FAF6F0;
  border: 1px solid #CBBBA4;
  font-size: 0.78rem;
  font-weight: 700;
  color: #2A211C;
}
.spl-cluster-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(300px, 1fr));
  gap: 12px;
}
.spl-cluster-card {
  background: #EFE6D8;
  border: 1px solid #D8CBB8;
  border-radius: 9px;
  padding: 14px;
  display: flex;
  flex-direction: column;
  gap: 8px;
}
.spl-cluster-id {
  font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
  font-size: 0.8rem;
  font-weight: 700;
  color: #B84A27;
}
.spl-bets-header {
  display: grid;
  grid-template-columns: minmax(0, 1.15fr) minmax(260px, 0.85fr);
  gap: 18px;
  align-items: center;
  margin-bottom: 16px;
}
.spl-bets-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(300px, 1fr));
  gap: 14px;
}
.spl-bet-card {
  background: #EFE6D8;
  border: 1px solid #D8CBB8;
  border-top: 3px solid #B84A27;
  border-radius: 9px;
  padding: 15px;
  display: flex;
  flex-direction: column;
  gap: 9px;
}
.spl-bet-card h4 {
  margin: 0;
  font-size: 1rem;
  line-height: 1.3;
  color: #2A211C;
}
@media (max-width: 960px) {
  .spl-hero,
  .spl-patent-top,
  .spl-bets-header {
    grid-template-columns: 1fr;
  }
  .spl-matrix-grid {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
}
@media (max-width: 640px) {
  .spl-matrix-grid,
  .spl-cat-grid,
  .spl-cluster-grid,
  .spl-bets-grid {
    grid-template-columns: 1fr;
  }
}
`;

export function StartupPatentLandscape() {
  const [selectedLimit, setSelectedLimit] = useState<string>("All");
  const [selectedDensity, setSelectedDensity] = useState<PatentDensityFilter>("All");
  const [selectedCategoryId, setSelectedCategoryId] = useState<string>("All");
  const [searchQuery, setSearchQuery] = useState<string>("");

  const hardLimits = useMemo(() => {
    const seen = new Set<string>();
    for (const cat of landscapeData.categories) {
      seen.add(cat.hard_limit);
    }
    return ["All", ...Array.from(seen)];
  }, []);

  const totalStartups = useMemo(
    () => landscapeData.categories.reduce((acc, cat) => acc + cat.startups.length, 0),
    [],
  );

  const latestUsptoCount = useMemo(() => {
    const last = landscapeData.uspto_genai_trend[landscapeData.uspto_genai_trend.length - 1];
    return last ? last.applications : 4187;
  }, []);

  const filteredCategories = useMemo(() => {
    const q = searchQuery.trim().toLowerCase();
    return landscapeData.categories.filter((cat) => {
      if (selectedCategoryId !== "All" && cat.id !== selectedCategoryId) {
        return false;
      }
      if (selectedLimit !== "All" && cat.hard_limit !== selectedLimit) {
        return false;
      }
      if (selectedDensity !== "All" && cat.patent_density !== selectedDensity) {
        return false;
      }
      if (q) {
        const haystack = [
          cat.number,
          cat.name,
          cat.hard_limit,
          cat.problem_solved,
          cat.sota_tech_today,
          cat.where_startups_fail,
          cat.whitespace_opportunity,
          cat.patent_density,
          cat.patent_whitespace,
          ...cat.startups.map((s) => `${s.name} ${s.unique_value_prop}`),
        ]
          .join(" ")
          .toLowerCase();
        if (!haystack.includes(q)) return false;
      }
      return true;
    });
  }, [selectedCategoryId, selectedLimit, selectedDensity, searchQuery]);

  const filteredStartupCount = useMemo(
    () => filteredCategories.reduce((acc, cat) => acc + cat.startups.length, 0),
    [filteredCategories],
  );

  const hasActiveFilters =
    selectedLimit !== "All" ||
    selectedDensity !== "All" ||
    selectedCategoryId !== "All" ||
    searchQuery.trim().length > 0;

  const resetFilters = () => {
    setSelectedLimit("All");
    setSelectedDensity("All");
    setSelectedCategoryId("All");
    setSearchQuery("");
  };

  // USPTO SVG chart geometry
  const maxUsptoApps = Math.max(
    ...landscapeData.uspto_genai_trend.map((d) => d.applications),
    4200,
  );

  return (
    <div className="spl-wrap" aria-label="Startup, Patent and Whitespace Explorer">
      <style>{LANDSCAPE_STYLES}</style>

      {/* 1. Hero Banner & 1-Click Keynote Deck Launch */}
      <section className="spl-hero" aria-label="State of the Field Overview">
        <div>
          <p className="spl-eyebrow">
            2026–2030 Market, IP &amp; Systems Map · Updated {landscapeData.generated_date}
          </p>
          <h2>{landscapeData.title}</h2>
          <p className="spl-hero-note">{landscapeData.evidence_note}</p>
          <div className="spl-kpi-row" aria-label="Landscape Summary Metrics">
            <span className="spl-kpi-pill">{landscapeData.categories.length} Categories</span>
            <span className="spl-kpi-pill">{totalStartups} Verified Startups</span>
            <span className="spl-kpi-pill">
              {latestUsptoCount.toLocaleString()} USPTO Filings
            </span>
            <span className="spl-kpi-pill">
              {landscapeData.open_whitespace_bets.length} Open Whitespace Bets
            </span>
          </div>
          <a
            className="spl-deck-cta"
            href={KEYNOTE_DECK_HREF}
            target="_blank"
            rel="noopener noreferrer"
          >
            Open 18-Slide State-of-Field, Startups &amp; Patents Keynote Deck{" "}
            <span aria-hidden="true">↗</span>
          </a>
        </div>

        <figure className="spl-hero-plate">
          <img
            src="/illustrations/landscape-startup-ecosystem-25d.jpg"
            alt="2.5D Coffee-Cream map of the 9 AI agent startup categories and open whitespace"
            loading="lazy"
          />
          <figcaption>
            Nine AI agent categories mapped from memory and sandboxes through verification,
            post-training, serving, and outside-the-model security.
          </figcaption>
        </figure>
      </section>

      {/* 2. Interactive 9-Category Whitespace & Crowding Visual Matrix */}
      <section className="spl-card" aria-label="Crowding versus Open Whitespace Matrix">
        <div className="spl-section-head">
          <div>
            <h3>9-Category Crowding vs. Open Whitespace Matrix</h3>
            <p className="spl-section-sub">
              Click any category tile to focus its card below. Scores run from 1 (low) to 5 (high).
            </p>
          </div>
          <div className="spl-legend">
            <span>
              <span className="spl-legend-dot" style={{ background: "#2A211C" }} />
              Crowding Score (1–5)
            </span>
            <span>
              <span className="spl-legend-dot" style={{ background: "#B84A27" }} />
              Open Whitespace (1–5)
            </span>
          </div>
        </div>

        <div className="spl-matrix-grid">
          {landscapeData.categories.map((cat) => {
            const isSelected = selectedCategoryId === cat.id;
            return (
              <button
                key={cat.id}
                type="button"
                className="spl-matrix-cell"
                aria-pressed={isSelected}
                onClick={() => setSelectedCategoryId(isSelected ? "All" : cat.id)}
              >
                <div className="spl-matrix-title">
                  <span>
                    <span className="spl-matrix-num">{cat.number}</span> {cat.name}
                  </span>
                </div>
                <div className="spl-bar-row">
                  <span>Crowding</span>
                  <div className="spl-bar-track">
                    <div
                      className="spl-bar-fill-crowd"
                      style={{ width: `${(cat.crowding_score / 5) * 100}%` }}
                    />
                  </div>
                  <span className="spl-bar-val">{cat.crowding_score}/5</span>
                </div>
                <div className="spl-bar-row">
                  <span>Whitespace</span>
                  <div className="spl-bar-track">
                    <div
                      className="spl-bar-fill-white"
                      style={{ width: `${(cat.whitespace_score / 5) * 100}%` }}
                    />
                  </div>
                  <span className="spl-bar-val">{cat.whitespace_score}/5</span>
                </div>
              </button>
            );
          })}
        </div>
      </section>

      {/* 3. Interactive 9-Category Filter & Search + Category Cards */}
      <section className="spl-card" aria-label="Nine Startup Categories">
        <div className="spl-section-head">
          <div>
            <h3>9 Startup Categories &amp; 36 Verified Companies</h3>
            <p className="spl-section-sub">
              Showing {filteredCategories.length} of {landscapeData.categories.length} categories ·{" "}
              {filteredStartupCount} of {totalStartups} verified startups
            </p>
          </div>
          {hasActiveFilters && (
            <button type="button" className="spl-reset-btn" onClick={resetFilters}>
              Reset All Filters
            </button>
          )}
        </div>

        <div className="spl-filters-bar" role="region" aria-label="Category Filters">
          <div className="spl-filter-row">
            <span className="spl-filter-label">Search</span>
            <input
              type="search"
              className="spl-search-input"
              aria-label="Search categories, startups, or whitespace"
              placeholder="Search startup (e.g. Letta, E2B, vLLM, Lakera), failure mode, or IP whitespace…"
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
            />
          </div>

          <div className="spl-filter-row">
            <span className="spl-filter-label">Hard Limit</span>
            {hardLimits.map((limit) => (
              <button
                key={limit}
                type="button"
                className="spl-pill"
                aria-pressed={selectedLimit === limit}
                onClick={() => setSelectedLimit(limit)}
              >
                {limit}
              </button>
            ))}
          </div>

          <div className="spl-filter-row">
            <span className="spl-filter-label">Patent Density</span>
            {PATENT_DENSITY_OPTIONS.map((density) => (
              <button
                key={density}
                type="button"
                className="spl-pill"
                aria-pressed={selectedDensity === density}
                onClick={() => setSelectedDensity(density)}
              >
                {density === "All" ? "All Densities" : `${density} Density`}
              </button>
            ))}
          </div>
        </div>

        <div style={{ height: 14 }} />

        {filteredCategories.length === 0 ? (
          <div
            style={{
              padding: "24px",
              background: "#EFE6D8",
              borderRadius: 8,
              border: "1px solid #D8CBB8",
              textAlign: "center",
            }}
          >
            <p style={{ margin: "0 0 10px", fontWeight: 700 }}>
              No categories match your current filter combination.
            </p>
            <button type="button" className="spl-reset-btn" onClick={resetFilters}>
              Show All 9 Categories
            </button>
          </div>
        ) : (
          <div className="spl-cat-grid">
            {filteredCategories.map((cat) => (
              <article key={cat.id} className="spl-cat-card">
                <header className="spl-cat-head">
                  <div className="spl-cat-head-top">
                    <span className="spl-cat-num">CATEGORY {cat.number}</span>
                    <div style={{ display: "flex", flexWrap: "wrap", gap: 6 }}>
                      <StatusTag kind="company">{cat.hard_limit}</StatusTag>
                      <StatusTag kind={DENSITY_TAG_KIND[cat.patent_density]}>
                        {cat.patent_density} Patent Density
                      </StatusTag>
                    </div>
                  </div>
                  <h4>{cat.name}</h4>
                  <div
                    style={{
                      fontSize: "0.76rem",
                      color: "#5A4D44",
                      fontFamily: "ui-monospace, SFMono-Regular, Menlo, Consolas, monospace",
                    }}
                  >
                    Crowding {cat.crowding_score}/5 · Open Whitespace {cat.whitespace_score}/5
                  </div>
                </header>

                <div className="spl-field-block">
                  <span className="spl-field-label">Problem Solved</span>
                  <p className="spl-field-text">{cat.problem_solved}</p>
                </div>

                <div className="spl-field-block">
                  <span className="spl-field-label">Current Frontier Tech</span>
                  <p className="spl-field-text">{cat.sota_tech_today}</p>
                </div>

                <div className="spl-field-block">
                  <span className="spl-field-label">
                    Leading Startups &amp; Unique Value Props ({cat.startups.length})
                  </span>
                  <div className="spl-startup-list">
                    {cat.startups.map((startup) => (
                      <div key={startup.name} className="spl-startup-row">
                        <span className="spl-startup-name">{startup.name}:</span>
                        <span>{startup.unique_value_prop}</span>
                      </div>
                    ))}
                  </div>
                </div>

                <div className="spl-callout-fail">
                  <span className="spl-field-label" style={{ color: "#B84A27" }}>
                    Where Current Startups Fail
                  </span>
                  <p className="spl-field-text" style={{ marginTop: 3 }}>
                    {cat.where_startups_fail}
                  </p>
                </div>

                <div className="spl-callout-white">
                  <span className="spl-field-label" style={{ color: "#2A211C" }}>
                    Open Whitespace
                  </span>
                  <p className="spl-field-text" style={{ marginTop: 3 }}>
                    {cat.whitespace_opportunity}
                  </p>
                </div>

                <div className="spl-field-block">
                  <span className="spl-field-label">
                    Patent Density ({cat.patent_density}) &amp; IP Whitespace
                  </span>
                  <p className="spl-field-text">{cat.patent_whitespace}</p>
                </div>
              </article>
            ))}
          </div>
        )}
      </section>

      {/* 4. Interactive USPTO 2023–2026 Patent Surge & 6 Verified Patent Clusters */}
      <section className="spl-card" aria-label="USPTO Patent Surge and Verified Patent Clusters">
        <div className="spl-section-head">
          <div>
            <h3>USPTO 2023–2026 Patent Surge &amp; 6 Verified Patent Clusters</h3>
            <p className="spl-section-sub">
              Published USPTO GenAI applications grew more than 4× from 2023 to Jan–Oct 2026,
              crowding chat-layer orchestration while leaving deterministic tool boundaries open.
            </p>
          </div>
        </div>

        <div className="spl-patent-top">
          <div className="spl-chart-box">
            <div>
              <div
                style={{
                  fontSize: "0.82rem",
                  fontWeight: 700,
                  color: "#2A211C",
                  marginBottom: 8,
                }}
              >
                USPTO Published GenAI Applications (2023 – Jan–Oct 2026)
              </div>
              <svg
                viewBox="0 0 540 220"
                width="100%"
                role="img"
                aria-label="Bar chart of USPTO published generative AI patent applications rising from 939 in 2023 to 4,187 in Jan to Oct 2026"
                style={{ display: "block", background: "#FAF6F0", borderRadius: 8, border: "1px solid #DCD3C4" }}
              >
                {/* Horizontal reference lines */}
                {[0, 1000, 2000, 3000, 4000].map((tick) => {
                  const y = 175 - (tick / maxUsptoApps) * 135;
                  return (
                    <g key={tick}>
                      <line x1={52} x2={520} y1={y} y2={y} stroke="#E4D9C8" strokeDasharray="3 3" />
                      <text
                        x={45}
                        y={y + 4}
                        textAnchor="end"
                        fontSize={10}
                        fill="#6B5C51"
                        fontFamily="ui-monospace, monospace"
                      >
                        {tick.toLocaleString()}
                      </text>
                    </g>
                  );
                })}

                {landscapeData.uspto_genai_trend.map((point, idx) => {
                  const slotWidth = 112;
                  const x = 68 + idx * slotWidth;
                  const barW = 54;
                  const barH = Math.max(6, (point.applications / maxUsptoApps) * 135);
                  const y = 175 - barH;
                  const llmH = Math.max(3, (point.llm_title_count / maxUsptoApps) * 135);
                  const llmY = 175 - llmH;
                  const isLatest = idx === landscapeData.uspto_genai_trend.length - 1;
                  return (
                    <g key={point.period}>
                      <rect
                        x={x}
                        y={y}
                        width={barW}
                        height={barH}
                        rx={5}
                        fill={isLatest ? "#B84A27" : "#2A211C"}
                      />
                      <rect
                        x={x + barW + 6}
                        y={llmY}
                        width={22}
                        height={llmH}
                        rx={4}
                        fill="#C88B63"
                      />
                      <text
                        x={x + barW / 2}
                        y={y - 6}
                        textAnchor="middle"
                        fontSize={11}
                        fontWeight={700}
                        fill={isLatest ? "#B84A27" : "#2A211C"}
                        fontFamily="ui-monospace, monospace"
                      >
                        {point.applications.toLocaleString()}
                      </text>
                      <text
                        x={x + barW + 17}
                        y={llmY - 5}
                        textAnchor="middle"
                        fontSize={9.5}
                        fontWeight={700}
                        fill="#6B5C51"
                        fontFamily="ui-monospace, monospace"
                      >
                        {point.llm_title_count}
                      </text>
                      <text
                        x={x + (barW + 28) / 2}
                        y={196}
                        textAnchor="middle"
                        fontSize={10.5}
                        fontWeight={700}
                        fill="#2A211C"
                      >
                        {point.period}
                      </text>
                    </g>
                  );
                })}
                {/* Legend */}
                <g transform="translate(68, 12)">
                  <rect x={0} y={0} width={10} height={10} rx={2} fill="#2A211C" />
                  <text x={15} y={9} fontSize={10} fill="#5A4D44">
                    Total GenAI Apps (2026 in Rust)
                  </text>
                  <rect x={198} y={0} width={10} height={10} rx={2} fill="#C88B63" />
                  <text x={213} y={9} fontSize={10} fill="#5A4D44">
                    LLM-in-Title Filings
                  </text>
                </g>
              </svg>
            </div>

            <div className="spl-filers-row">
              <span className="spl-field-label" style={{ marginRight: 4 }}>
                Top 2026 LLM Filers:
              </span>
              {landscapeData.top_llm_filers_2026.map((filer) => (
                <span key={filer.assignee} className="spl-filer-pill">
                  {filer.assignee} · {filer.count}
                </span>
              ))}
            </div>
          </div>

          <figure className="spl-side-plate">
            <img
              src="/illustrations/landscape-patent-terrain-25d.jpg"
              alt="2.5D Coffee-Cream patent terrain showing crowded orchestration ridges and open enforcement valleys"
              loading="lazy"
            />
            <figcaption>
              Crowded claims cluster around prompt-level orchestration and AI-checking-AI loops,
              while deterministic tool gates and signed receipts remain wide open.
            </figcaption>
          </figure>
        </div>

        <div className="spl-cluster-grid">
          {landscapeData.notable_patent_clusters.map((cluster) => (
            <article key={cluster.patent_id} className="spl-cluster-card">
              <div
                style={{
                  display: "flex",
                  justifyContent: "space-between",
                  alignItems: "center",
                  gap: 8,
                  flexWrap: "wrap",
                }}
              >
                <span className="spl-cluster-id">{cluster.patent_id}</span>
                <StatusTag kind={DENSITY_TAG_KIND[cluster.crowding]}>
                  {cluster.crowding} Crowding
                </StatusTag>
              </div>
              <h4 style={{ margin: 0, fontSize: "0.95rem", lineHeight: 1.3, color: "#2A211C" }}>
                {cluster.title}
              </h4>
              <div className="spl-field-block">
                <span className="spl-field-label">Crowded Claims</span>
                <p className="spl-field-text">{cluster.focus}</p>
              </div>
              <div className="spl-callout-white" style={{ background: "#FAF6F0" }}>
                <span className="spl-field-label" style={{ color: "#B84A27" }}>
                  Open Defensible Whitespace
                </span>
                <p className="spl-field-text" style={{ marginTop: 3 }}>
                  {cluster.open_whitespace}
                </p>
              </div>
            </article>
          ))}
        </div>
      </section>

      {/* 5. Top 6 Open Whitespace Opportunities Grid */}
      <section className="spl-card" aria-label="Top Six Open Whitespace Opportunities">
        <div className="spl-bets-header">
          <div>
            <p className="spl-eyebrow">Defensible 2026–2030 Build Bets</p>
            <h3 style={{ margin: "0 0 8px", fontSize: "1.25rem", color: "#2A211C" }}>
              Top 6 Open Whitespace Opportunities
            </h3>
            <p className="spl-section-sub" style={{ margin: 0 }}>
              Where current startups leave structural gaps and where deterministic verification,
              versioned memory, and outside-the-model policy walls create durable IP moats.
            </p>
          </div>
          <figure className="spl-side-plate">
            <img
              src="/illustrations/landscape-whitespace-canyon-25d.jpg"
              alt="2.5D Coffee-Cream illustration of open whitespace canyon between crowded agent wrappers and verified systems"
              loading="lazy"
            />
            <figcaption>
              Six high-leverage whitespace bets across tool gateways, memory ledgers, undoable
              sandboxes, training parity, serving routers, and risk-tiered ops review.
            </figcaption>
          </figure>
        </div>

        <div className="spl-bets-grid">
          {landscapeData.open_whitespace_bets.map((bet, index) => (
            <article key={bet.id} className="spl-bet-card">
              <span className="spl-cat-num">WHITESPACE BET 0{index + 1}</span>
              <h4>{bet.title}</h4>
              <div className="spl-field-block">
                <span className="spl-field-label">Why It Is Open</span>
                <p className="spl-field-text">{bet.why_open}</p>
              </div>
              <div className="spl-field-block">
                <span className="spl-field-label">Who Pays</span>
                <p className="spl-field-text">{bet.who_pays}</p>
              </div>
              <div className="spl-field-block">
                <span className="spl-field-label">Defensible IP</span>
                <p className="spl-field-text">{bet.defensible_ip}</p>
              </div>
            </article>
          ))}
        </div>
      </section>
    </div>
  );
}
