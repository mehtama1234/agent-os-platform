import { useMemo, useState } from "react";
import constellationIndexRaw from "./generated/constellation-index.json";
import { Button } from "./signal-desk-ui/src/components/Button";
import { StatusTag, type StatusKind } from "./signal-desk-ui/src/components/Status";

export interface ThemeSummary {
  theme_id: string;
  count: number;
}

export interface FundamentalLimitSummary {
  limit: string;
  trend_count: number;
  brief_count: number;
  courses: string[];
}

export interface CourseCluster {
  slug: string;
  label: string;
  brief_count: number;
  limits: string[];
}

export interface FrontierTrend {
  id: string;
  slug: string;
  theme_id: string;
  title: string;
  maturity: string;
  fundamental_limit: string;
  source_repo: string;
  source_sha256: string;
  review_status: string;
  claims_allowed: boolean;
  academia_signal: string;
  industrial_lab_signal: string;
  industry_signal: string;
  gap_diagnosis: string;
  plain_answer: string;
  course_anchors: string[];
}

export interface ConstellationIndex {
  schema_version: string;
  evidence_class: string;
  external_m5_acceptance: string;
  total_trends: number;
  total_courses: number;
  total_constellation_briefs: number;
  themes: ThemeSummary[];
  fundamental_limits: FundamentalLimitSummary[];
  courses: CourseCluster[];
  trends: FrontierTrend[];
  index_sha256: string;
}

const INDEX = constellationIndexRaw as ConstellationIndex;

const LIMIT_LABELS: Record<string, string> = {
  information: "Information",
  waiting_or_movement: "Waiting / Movement",
  feedback_or_delay: "Feedback / Delay",
  sample_support: "Sample Support",
  boundary_constraint: "Boundary Constraint",
  incentive_or_proxy_gap: "Incentive / Proxy Gap",
};

function formatThemeLabel(themeId: string): string {
  return themeId
    .split("_")
    .map((part) => (part.length <= 2 ? part.toUpperCase() : part[0].toUpperCase() + part.slice(1)))
    .join(" ");
}

function formatLimitLabel(limit: string): string {
  return LIMIT_LABELS[limit] ?? formatThemeLabel(limit);
}

function reviewStatusKind(reviewStatus: string, claimsAllowed: boolean): StatusKind {
  if (claimsAllowed && reviewStatus === "accepted") {
    return "public";
  }
  return "reading";
}

export function ConstellationAtlas() {
  const [selectedLimit, setSelectedLimit] = useState<string>("all");
  const [selectedTheme, setSelectedTheme] = useState<string>("all");
  const [searchQuery, setSearchQuery] = useState<string>("");
  const [selectedTrendSlug, setSelectedTrendSlug] = useState<string>(
    INDEX.trends[0]?.slug ?? "",
  );

  // Top 8 course clusters to render cleanly on the right side of the 760x320 SVG map.
  const topCourses = useMemo(() => {
    if (selectedLimit === "all") {
      return INDEX.courses.slice(0, 8);
    }
    const matching = INDEX.courses.filter((c) => c.limits.includes(selectedLimit));
    const others = INDEX.courses.filter((c) => !c.limits.includes(selectedLimit));
    return [...matching, ...others].slice(0, 8);
  }, [selectedLimit]);

  const activeLimitSummary = useMemo(
    () => INDEX.fundamental_limits.find((item) => item.limit === selectedLimit) ?? null,
    [selectedLimit],
  );

  const filteredTrends = useMemo(() => {
    const q = searchQuery.trim().toLowerCase();
    return INDEX.trends.filter((trend) => {
      if (selectedLimit !== "all" && trend.fundamental_limit !== selectedLimit) {
        return false;
      }
      if (selectedTheme !== "all" && trend.theme_id !== selectedTheme) {
        return false;
      }
      if (q.length > 0) {
        const haystack = [
          trend.title,
          trend.slug,
          trend.theme_id,
          trend.fundamental_limit,
          trend.source_repo,
          trend.plain_answer,
          trend.academia_signal,
          trend.industrial_lab_signal,
          trend.industry_signal,
          trend.gap_diagnosis,
          ...trend.course_anchors,
        ]
          .join(" ")
          .toLowerCase();
        return haystack.includes(q);
      }
      return true;
    });
  }, [selectedLimit, selectedTheme, searchQuery]);

  const selectedTrend = useMemo(() => {
    const direct = filteredTrends.find((t) => t.slug === selectedTrendSlug);
    return direct ?? filteredTrends[0] ?? null;
  }, [filteredTrends, selectedTrendSlug]);

  const hasActiveFilters =
    selectedLimit !== "all" || selectedTheme !== "all" || searchQuery.trim().length > 0;

  const toggleLimit = (limit: string) => {
    setSelectedLimit((prev) => (prev === limit ? "all" : limit));
  };

  const resetFilters = () => {
    setSelectedLimit("all");
    setSelectedTheme("all");
    setSearchQuery("");
  };

  // Precompute SVG node positions for 6 limit hubs (left) and up to 8 course clusters (right).
  const limitNodes = useMemo(
    () =>
      INDEX.fundamental_limits.map((item, idx) => ({
        ...item,
        x: 24,
        y: 22 + idx * 48,
        w: 226,
        h: 36,
        anchorX: 250,
        anchorY: 40 + idx * 48,
      })),
    [],
  );

  const courseNodes = useMemo(
    () =>
      topCourses.map((course, idx) => ({
        ...course,
        x: 496,
        y: 16 + idx * 37,
        w: 244,
        h: 30,
        anchorX: 496,
        anchorY: 31 + idx * 37,
      })),
    [topCourses],
  );

  const graphEdges = useMemo(() => {
    const edges: Array<{
      key: string;
      limit: string;
      courseSlug: string;
      d: string;
      active: boolean;
    }> = [];
    for (const lNode of limitNodes) {
      for (const cNode of courseNodes) {
        if (!cNode.limits.includes(lNode.limit)) {
          continue;
        }
        const active = selectedLimit === "all" || selectedLimit === lNode.limit;
        const midX = (lNode.anchorX + cNode.anchorX) / 2;
        const d = `M ${lNode.anchorX} ${lNode.anchorY} C ${midX} ${lNode.anchorY}, ${midX} ${cNode.anchorY}, ${cNode.anchorX} ${cNode.anchorY}`;
        edges.push({
          key: `${lNode.limit}__${cNode.slug}`,
          limit: lNode.limit,
          courseSlug: cNode.slug,
          d,
          active,
        });
      }
    }
    return edges;
  }, [limitNodes, courseNodes, selectedLimit]);

  return (
    <section
      aria-label="Constellation Graph and 3-Lens Frontier Signal Atlas"
      style={{
        display: "flex",
        flexDirection: "column",
        gap: "24px",
        color: "var(--ink)",
        background: "var(--bg)",
        padding: "16px 0",
      }}
    >
      {/* Header & Honesty Strip */}
      <header
        style={{
          height: "auto",
          padding: "20px",
          borderRadius: "12px",
          border: "1px solid var(--line)",
          background: "var(--surface, var(--paper))",
          display: "flex",
          flexDirection: "column",
          gap: "12px",
        }}
      >
        <div
          style={{
            display: "flex",
            flexWrap: "wrap",
            alignItems: "center",
            justifyContent: "space-between",
            gap: "12px",
          }}
        >
          <div>
            <h2 style={{ margin: 0, fontSize: "1.35rem", color: "var(--ink)" }}>
              Constellation Graph &amp; 3-Lens Frontier Signal Atlas
            </h2>
            <p style={{ margin: "4px 0 0", fontSize: "0.92rem", color: "var(--muted)" }}>
              {INDEX.total_trends} Frontier trends triangulated across Academia, Industrial Labs, and
              Production Industry — anchored to {INDEX.total_constellation_briefs} first-principles
              briefs across {INDEX.total_courses} course repositories.
            </p>
          </div>
          <div style={{ display: "flex", flexWrap: "wrap", gap: "8px", alignItems: "center" }}>
            <StatusTag kind="reading">Evidence: {INDEX.evidence_class}</StatusTag>
            <StatusTag kind="illustrative">M5: {INDEX.external_m5_acceptance}</StatusTag>
            <span
              style={{
                fontFamily: "monospace",
                fontSize: "0.78rem",
                color: "var(--muted)",
                border: "1px solid var(--line)",
                borderRadius: "6px",
                padding: "3px 8px",
                background: "var(--bg)",
              }}
              title={`Index SHA-256: ${INDEX.index_sha256}`}
            >
              sha256:{INDEX.index_sha256.slice(0, 12)}
            </span>
          </div>
        </div>
      </header>

      {/* Section A: Interactive 6-Fundamental-Limit Constellation Map */}
      <div
        style={{
          border: "1px solid var(--line)",
          borderRadius: "12px",
          background: "var(--surface, var(--paper))",
          padding: "20px",
          display: "flex",
          flexDirection: "column",
          gap: "16px",
        }}
      >
        <div
          style={{
            display: "flex",
            flexWrap: "wrap",
            alignItems: "baseline",
            justifyContent: "space-between",
            gap: "8px",
          }}
        >
          <div>
            <h3 style={{ margin: 0, fontSize: "1.08rem", color: "var(--ink)" }}>
              Section A · Interactive 6-Fundamental-Limit Constellation Map
            </h3>
            <p style={{ margin: "4px 0 0", fontSize: "0.86rem", color: "var(--muted)" }}>
              Select any fundamental limit hub to highlight cross-repo course edges and filter the
              3-Lens Frontier trends below.
            </p>
          </div>
          {activeLimitSummary ? (
            <div
              style={{
                fontSize: "0.85rem",
                color: "var(--ink)",
                background: "var(--bg)",
                border: "1px solid var(--accent)",
                borderRadius: "8px",
                padding: "6px 10px",
              }}
            >
              <strong>{formatLimitLabel(activeLimitSummary.limit)}</strong>:{" "}
              {activeLimitSummary.trend_count} trends · {activeLimitSummary.brief_count} briefs ·{" "}
              {activeLimitSummary.courses.length} courses
            </div>
          ) : (
            <div style={{ fontSize: "0.85rem", color: "var(--muted)" }}>
              All 6 limits active · {INDEX.total_trends} trends ·{" "}
              {INDEX.total_constellation_briefs} briefs
            </div>
          )}
        </div>

        {/* Limit Filter Buttons */}
        <div
          role="group"
          aria-label="Filter by fundamental limit"
          style={{ display: "flex", flexWrap: "wrap", gap: "8px" }}
        >
          <Button
            variant={selectedLimit === "all" ? "primary" : "secondary"}
            size="sm"
            onClick={() => setSelectedLimit("all")}
            aria-pressed={selectedLimit === "all"}
          >
            All 6 Limits ({INDEX.total_trends})
          </Button>
          {INDEX.fundamental_limits.map((item) => {
            const isSelected = selectedLimit === item.limit;
            return (
              <Button
                key={item.limit}
                variant={isSelected ? "primary" : "secondary"}
                size="sm"
                onClick={() => toggleLimit(item.limit)}
                aria-pressed={isSelected}
              >
                {formatLimitLabel(item.limit)} ({item.trend_count}t · {item.brief_count}b)
              </Button>
            );
          })}
        </div>

        {/* Responsive Constellation SVG */}
        <div
          style={{
            width: "100%",
            overflowX: "auto",
            border: "1px solid var(--line)",
            borderRadius: "10px",
            background: "var(--bg)",
            padding: "8px",
          }}
        >
          <svg
            viewBox="0 0 760 320"
            role="img"
            aria-label="Constellation Fundamental Limits Graph"
            style={{ width: "100%", height: "auto", minWidth: "560px", display: "block" }}
          >
            <text
              x="24"
              y="13"
              fill="var(--muted)"
              fontSize="10"
              fontWeight="600"
              letterSpacing="0.04em"
            >
              6 FUNDAMENTAL LIMIT HUBS
            </text>
            <text
              x="496"
              y="11"
              fill="var(--muted)"
              fontSize="10"
              fontWeight="600"
              letterSpacing="0.04em"
            >
              TOP CONNECTED COURSE CLUSTERS (OF {INDEX.total_courses})
            </text>

            {/* Edges (inactive first, active on top) */}
            {graphEdges
              .filter((e) => !e.active)
              .map((edge) => (
                <path
                  key={edge.key}
                  d={edge.d}
                  fill="none"
                  stroke="var(--line)"
                  strokeWidth={1}
                  strokeOpacity={0.3}
                />
              ))}
            {graphEdges
              .filter((e) => e.active)
              .map((edge) => (
                <path
                  key={edge.key}
                  d={edge.d}
                  fill="none"
                  stroke={selectedLimit === "all" ? "var(--muted)" : "var(--accent)"}
                  strokeWidth={selectedLimit === "all" ? 1.15 : 2.1}
                  strokeOpacity={selectedLimit === "all" ? 0.45 : 0.9}
                />
              ))}

            {/* Left Column: 6 Fundamental Limit Hubs */}
            {limitNodes.map((node) => {
              const isSelected = selectedLimit === node.limit;
              const isDimmed = selectedLimit !== "all" && !isSelected;
              return (
                <g
                  key={node.limit}
                  onClick={() => toggleLimit(node.limit)}
                  style={{ cursor: "pointer" }}
                  opacity={isDimmed ? 0.45 : 1}
                >
                  <title>
                    {`${formatLimitLabel(node.limit)}: ${node.trend_count} trends, ${node.brief_count} briefs across ${node.courses.length} courses`}
                  </title>
                  <rect
                    x={node.x}
                    y={node.y}
                    width={node.w}
                    height={node.h}
                    rx={8}
                    fill={isSelected ? "var(--accent)" : "var(--surface, var(--paper))"}
                    stroke={isSelected ? "var(--accent)" : "var(--line)"}
                    strokeWidth={isSelected ? 2 : 1.2}
                  />
                  <text
                    x={node.x + 12}
                    y={node.y + 15}
                    fill={isSelected ? "var(--bg)" : "var(--ink)"}
                    fontSize="11.5"
                    fontWeight="600"
                  >
                    {formatLimitLabel(node.limit)}
                  </text>
                  <text
                    x={node.x + 12}
                    y={node.y + 29}
                    fill={isSelected ? "var(--bg)" : "var(--muted)"}
                    fontSize="9.8"
                  >
                    {node.trend_count} trends · {node.brief_count} briefs · {node.courses.length}{" "}
                    courses
                  </text>
                  <circle
                    cx={node.anchorX}
                    cy={node.anchorY}
                    r={4}
                    fill={isSelected ? "var(--accent)" : "var(--muted)"}
                  />
                </g>
              );
            })}

            {/* Right Column: Top Connected Course Clusters */}
            {courseNodes.map((course) => {
              const isConnected =
                selectedLimit === "all" || course.limits.includes(selectedLimit);
              return (
                <g key={course.slug} opacity={isConnected ? 1 : 0.35}>
                  <title>
                    {`${course.label} (${course.slug}): ${course.brief_count} briefs`}
                  </title>
                  <rect
                    x={course.x}
                    y={course.y}
                    width={course.w}
                    height={course.h}
                    rx={7}
                    fill="var(--surface, var(--paper))"
                    stroke={
                      selectedLimit !== "all" && isConnected ? "var(--accent)" : "var(--line)"
                    }
                    strokeWidth={selectedLimit !== "all" && isConnected ? 1.6 : 1}
                  />
                  <circle
                    cx={course.anchorX}
                    cy={course.anchorY}
                    r={3.5}
                    fill={
                      selectedLimit !== "all" && isConnected ? "var(--accent)" : "var(--muted)"
                    }
                  />
                  <text
                    x={course.x + 10}
                    y={course.y + 13}
                    fill="var(--ink)"
                    fontSize="10.2"
                    fontWeight="600"
                  >
                    {course.label.length > 30 ? `${course.label.slice(0, 29)}…` : course.label}
                  </text>
                  <text
                    x={course.x + 10}
                    y={course.y + 24.5}
                    fill="var(--muted)"
                    fontSize="9"
                  >
                    {course.brief_count} briefs · {course.limits.length} limits
                  </text>
                </g>
              );
            })}
          </svg>
        </div>
      </div>

      {/* Section B: 3-Lens Frontier Signal Atlas Board (93 Trends) */}
      <div
        style={{
          border: "1px solid var(--line)",
          borderRadius: "12px",
          background: "var(--surface, var(--paper))",
          padding: "20px",
          display: "flex",
          flexDirection: "column",
          gap: "16px",
        }}
      >
        <div
          style={{
            display: "flex",
            flexWrap: "wrap",
            alignItems: "center",
            justifyContent: "space-between",
            gap: "12px",
          }}
        >
          <div>
            <h3 style={{ margin: 0, fontSize: "1.08rem", color: "var(--ink)" }}>
              Section B · 3-Lens Frontier Signal Atlas Board ({INDEX.total_trends} Trends)
            </h3>
            <p style={{ margin: "4px 0 0", fontSize: "0.86rem", color: "var(--muted)" }}>
              Showing <strong>{filteredTrends.length}</strong> of {INDEX.total_trends} trends.
              Select any trend to inspect its Academia, Industrial Lab, Industry, and Gap Diagnosis
              signals.
            </p>
          </div>
          {hasActiveFilters && (
            <Button variant="quiet" size="sm" onClick={resetFilters}>
              Clear filters
            </Button>
          )}
        </div>

        {/* Filter Controls */}
        <div
          style={{
            display: "grid",
            gridTemplateColumns: "repeat(auto-fit, minmax(220px, 1fr))",
            gap: "10px",
          }}
        >
          <input
            type="search"
            aria-label="Search 93 Frontier trends"
            placeholder="Search 93 Frontier trends by keyword, repo, or signal..."
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            style={{
              width: "100%",
              padding: "9px 12px",
              borderRadius: "8px",
              border: "1px solid var(--line)",
              background: "var(--bg)",
              color: "var(--ink)",
              fontSize: "0.9rem",
            }}
          />

          <select
            aria-label="Filter trends by fundamental limit"
            value={selectedLimit}
            onChange={(e) => setSelectedLimit(e.target.value)}
            style={{
              width: "100%",
              padding: "9px 12px",
              borderRadius: "8px",
              border: "1px solid var(--line)",
              background: "var(--bg)",
              color: "var(--ink)",
              fontSize: "0.9rem",
            }}
          >
            <option value="all">All 6 Fundamental Limits ({INDEX.total_trends})</option>
            {INDEX.fundamental_limits.map((item) => (
              <option key={item.limit} value={item.limit}>
                {formatLimitLabel(item.limit)} ({item.trend_count} trends · {item.brief_count}{" "}
                briefs)
              </option>
            ))}
          </select>

          <select
            aria-label="Filter trends by theme"
            value={selectedTheme}
            onChange={(e) => setSelectedTheme(e.target.value)}
            style={{
              width: "100%",
              padding: "9px 12px",
              borderRadius: "8px",
              border: "1px solid var(--line)",
              background: "var(--bg)",
              color: "var(--ink)",
              fontSize: "0.9rem",
            }}
          >
            <option value="all">All {INDEX.themes.length} Themes ({INDEX.total_trends})</option>
            {INDEX.themes.map((t) => (
              <option key={t.theme_id} value={t.theme_id}>
                {formatThemeLabel(t.theme_id)} ({t.count})
              </option>
            ))}
          </select>
        </div>

        {/* Master-Detail Trend List + 3-Lens Triangulation Card */}
        <div
          style={{
            display: "grid",
            gridTemplateColumns: "minmax(260px, 1fr) minmax(320px, 1.8fr)",
            gap: "16px",
            alignItems: "start",
          }}
        >
          {/* Trend List */}
          <div
            role="listbox"
            aria-label="Frontier trends list"
            style={{
              display: "flex",
              flexDirection: "column",
              gap: "8px",
              maxHeight: "640px",
              overflowY: "auto",
              paddingRight: "4px",
            }}
          >
            {filteredTrends.length === 0 ? (
              <div
                style={{
                  padding: "20px",
                  borderRadius: "10px",
                  border: "1px dashed var(--line)",
                  color: "var(--muted)",
                  fontSize: "0.9rem",
                }}
              >
                No Frontier trends match the current filters.
              </div>
            ) : (
              filteredTrends.map((trend) => {
                const isSelected = selectedTrend?.slug === trend.slug;
                return (
                  <button
                    key={trend.slug}
                    type="button"
                    role="option"
                    aria-selected={isSelected}
                    onClick={() => setSelectedTrendSlug(trend.slug)}
                    style={{
                      textAlign: "left",
                      padding: "12px",
                      borderRadius: "10px",
                      border: isSelected ? "2px solid var(--accent)" : "1px solid var(--line)",
                      background: isSelected ? "var(--bg)" : "var(--surface, var(--paper))",
                      color: "var(--ink)",
                      display: "flex",
                      flexDirection: "column",
                      gap: "6px",
                    }}
                  >
                    <div
                      style={{
                        fontWeight: 600,
                        fontSize: "0.92rem",
                        lineHeight: 1.35,
                        color: "var(--ink)",
                      }}
                    >
                      {trend.title}
                    </div>
                    <div
                      style={{
                        display: "flex",
                        flexWrap: "wrap",
                        gap: "6px",
                        fontSize: "0.75rem",
                        color: "var(--muted)",
                      }}
                    >
                      <span
                        style={{
                          padding: "2px 7px",
                          borderRadius: "999px",
                          border: "1px solid var(--line)",
                        }}
                      >
                        {formatLimitLabel(trend.fundamental_limit)}
                      </span>
                      <span
                        style={{
                          padding: "2px 7px",
                          borderRadius: "999px",
                          border: "1px solid var(--line)",
                        }}
                      >
                        {trend.maturity}
                      </span>
                      <span>{formatThemeLabel(trend.theme_id)}</span>
                    </div>
                  </button>
                );
              })
            )}
          </div>

          {/* 3-Lens Triangulation Card */}
          {selectedTrend ? (
            <article
              aria-label={`3-Lens Triangulation Card: ${selectedTrend.title}`}
              style={{
                border: "1px solid var(--line)",
                borderRadius: "12px",
                background: "var(--bg)",
                padding: "18px",
                display: "flex",
                flexDirection: "column",
                gap: "14px",
              }}
            >
              <div style={{ display: "flex", flexDirection: "column", gap: "8px" }}>
                <div
                  style={{
                    display: "flex",
                    flexWrap: "wrap",
                    alignItems: "center",
                    gap: "8px",
                  }}
                >
                  <StatusTag
                    kind={reviewStatusKind(
                      selectedTrend.review_status,
                      selectedTrend.claims_allowed,
                    )}
                  >
                    {selectedTrend.review_status}
                  </StatusTag>
                  <StatusTag kind={selectedTrend.claims_allowed ? "public" : "illustrative"}>
                    claims_allowed: {String(selectedTrend.claims_allowed)}
                  </StatusTag>
                  <span
                    style={{
                      fontFamily: "monospace",
                      fontSize: "0.76rem",
                      padding: "2px 8px",
                      borderRadius: "6px",
                      border: "1px solid var(--line)",
                      background: "var(--surface, var(--paper))",
                      color: "var(--muted)",
                    }}
                    title={`Source SHA-256: ${selectedTrend.source_sha256}`}
                  >
                    source_sha256: {selectedTrend.source_sha256.slice(0, 16)}…
                  </span>
                </div>

                <h4 style={{ margin: 0, fontSize: "1.12rem", color: "var(--ink)" }}>
                  {selectedTrend.title}
                </h4>

                <div
                  style={{
                    display: "flex",
                    flexWrap: "wrap",
                    gap: "8px",
                    fontSize: "0.82rem",
                    color: "var(--muted)",
                  }}
                >
                  <span>
                    Limit: <strong style={{ color: "var(--ink)" }}>{formatLimitLabel(selectedTrend.fundamental_limit)}</strong>
                  </span>
                  <span>·</span>
                  <span>
                    Theme: <strong style={{ color: "var(--ink)" }}>{formatThemeLabel(selectedTrend.theme_id)}</strong>
                  </span>
                  <span>·</span>
                  <span>
                    Maturity: <strong style={{ color: "var(--ink)" }}>{selectedTrend.maturity}</strong>
                  </span>
                  <span>·</span>
                  <span>
                    Source repo: <code style={{ fontSize: "0.8rem" }}>{selectedTrend.source_repo}</code>
                  </span>
                </div>
              </div>

              {/* Plain-Language Answer */}
              <div
                style={{
                  padding: "12px 14px",
                  borderRadius: "10px",
                  borderLeft: "4px solid var(--accent)",
                  background: "var(--surface, var(--paper))",
                }}
              >
                <div
                  style={{
                    fontSize: "0.75rem",
                    fontWeight: 700,
                    textTransform: "uppercase",
                    letterSpacing: "0.04em",
                    color: "var(--accent)",
                    marginBottom: "4px",
                  }}
                >
                  Plain-Language Answer
                </div>
                <p style={{ margin: 0, fontSize: "0.92rem", lineHeight: 1.5, color: "var(--ink)" }}>
                  {selectedTrend.plain_answer}
                </p>
              </div>

              {/* 3-Lens + Gap Diagnosis Grid */}
              <div
                style={{
                  display: "grid",
                  gridTemplateColumns: "repeat(auto-fit, minmax(220px, 1fr))",
                  gap: "12px",
                }}
              >
                <div
                  style={{
                    padding: "12px",
                    borderRadius: "10px",
                    border: "1px solid var(--line)",
                    background: "var(--surface, var(--paper))",
                  }}
                >
                  <div
                    style={{
                      fontSize: "0.78rem",
                      fontWeight: 700,
                      textTransform: "uppercase",
                      letterSpacing: "0.04em",
                      color: "var(--muted)",
                      marginBottom: "6px",
                    }}
                  >
                    Academia Signal
                  </div>
                  <p style={{ margin: 0, fontSize: "0.88rem", lineHeight: 1.5, color: "var(--ink)" }}>
                    {selectedTrend.academia_signal}
                  </p>
                </div>

                <div
                  style={{
                    padding: "12px",
                    borderRadius: "10px",
                    border: "1px solid var(--line)",
                    background: "var(--surface, var(--paper))",
                  }}
                >
                  <div
                    style={{
                      fontSize: "0.78rem",
                      fontWeight: 700,
                      textTransform: "uppercase",
                      letterSpacing: "0.04em",
                      color: "var(--muted)",
                      marginBottom: "6px",
                    }}
                  >
                    Industrial Lab Signal
                  </div>
                  <p style={{ margin: 0, fontSize: "0.88rem", lineHeight: 1.5, color: "var(--ink)" }}>
                    {selectedTrend.industrial_lab_signal}
                  </p>
                </div>

                <div
                  style={{
                    padding: "12px",
                    borderRadius: "10px",
                    border: "1px solid var(--line)",
                    background: "var(--surface, var(--paper))",
                  }}
                >
                  <div
                    style={{
                      fontSize: "0.78rem",
                      fontWeight: 700,
                      textTransform: "uppercase",
                      letterSpacing: "0.04em",
                      color: "var(--muted)",
                      marginBottom: "6px",
                    }}
                  >
                    Industry Signal
                  </div>
                  <p style={{ margin: 0, fontSize: "0.88rem", lineHeight: 1.5, color: "var(--ink)" }}>
                    {selectedTrend.industry_signal}
                  </p>
                </div>

                <div
                  style={{
                    padding: "12px",
                    borderRadius: "10px",
                    border: "1px solid var(--accent)",
                    background: "var(--surface, var(--paper))",
                  }}
                >
                  <div
                    style={{
                      fontSize: "0.78rem",
                      fontWeight: 700,
                      textTransform: "uppercase",
                      letterSpacing: "0.04em",
                      color: "var(--accent)",
                      marginBottom: "6px",
                    }}
                  >
                    Gap Diagnosis
                  </div>
                  <p style={{ margin: 0, fontSize: "0.88rem", lineHeight: 1.5, color: "var(--ink)" }}>
                    {selectedTrend.gap_diagnosis}
                  </p>
                </div>
              </div>

              {/* Course Anchors */}
              <div>
                <div
                  style={{
                    fontSize: "0.78rem",
                    fontWeight: 700,
                    textTransform: "uppercase",
                    letterSpacing: "0.04em",
                    color: "var(--muted)",
                    marginBottom: "6px",
                  }}
                >
                  Course Anchors ({selectedTrend.course_anchors.length})
                </div>
                {selectedTrend.course_anchors.length === 0 ? (
                  <span style={{ fontSize: "0.84rem", color: "var(--muted)" }}>
                    No course anchors recorded.
                  </span>
                ) : (
                  <div style={{ display: "flex", flexWrap: "wrap", gap: "6px" }}>
                    {selectedTrend.course_anchors.map((anchor) => (
                      <code
                        key={anchor}
                        style={{
                          fontSize: "0.76rem",
                          padding: "4px 8px",
                          borderRadius: "6px",
                          border: "1px solid var(--line)",
                          background: "var(--surface, var(--paper))",
                          color: "var(--ink)",
                          wordBreak: "break-all",
                        }}
                      >
                        {anchor}
                      </code>
                    ))}
                  </div>
                )}
              </div>
            </article>
          ) : null}
        </div>
      </div>
    </section>
  );
}

export default ConstellationAtlas;
