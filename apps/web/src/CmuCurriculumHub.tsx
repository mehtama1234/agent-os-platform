import { useMemo, useState } from "react";
import { StatusTag, type StatusKind } from "./signal-desk-ui/src/components/Status";

export interface CmuAssignment {
  id: string;
  title: string;
  due_date: string;
  weight_pct: number;
  repo_url: string;
  companion_repo_url?: string;
  summary: string;
  deliverables: string[];
  planes?: string[];
  plane: string;
  fundamental_limit: string;
  mml_slug: string;
  local_spec?: string;
  spec_sha256?: string;
}

export interface CmuLectureReading {
  label: string;
  url: string;
}

export interface CmuLecture {
  number: number;
  code: string;
  date: string;
  title: string;
  module: string;
  lecturer: string;
  slides_url: string | null;
  video_url: string | null;
  readings: CmuLectureReading[];
  first_principles_takeaway: string;
  deep_why_question: string;
  fundamental_limit: string;
  plane: string;
  mml_slug: string;
}

export interface CmuCurriculumData {
  schema_version?: string;
  course_code?: string;
  course_title?: string;
  term?: string;
  instructors?: string[];
  course_url?: string;
  source_bundle_sha256?: string;
  grading?: Record<string, number>;
  assignments: CmuAssignment[];
  lectures: CmuLecture[];
}

interface CmuCurriculumHubProps {
  curriculum: CmuCurriculumData;
  onOpenMmlBrief: (slug: string) => void;
  onJumpToSota: () => void;
}

const LIMIT_TAG_KIND: Record<string, StatusKind> = {
  boundary_constraint: "company",
  waiting_or_movement: "reading",
  incentive_or_proxy_gap: "proposal",
  information: "public",
  sample_support: "illustrative",
  feedback_or_delay: "reading",
};

export function CmuCurriculumHub({
  curriculum,
  onOpenMmlBrief,
  onJumpToSota,
}: CmuCurriculumHubProps) {
  const [selectedModule, setSelectedModule] = useState<string>("all");
  const [onlyWithVideo, setOnlyWithVideo] = useState<boolean>(false);
  const [searchQuery, setSearchQuery] = useState<string>("");

  const assignments = curriculum.assignments ?? [];
  const lectures = curriculum.lectures ?? [];

  const modules = useMemo(() => {
    const seen = new Set<string>();
    for (const lec of lectures) {
      if (lec.module) seen.add(lec.module);
    }
    return Array.from(seen);
  }, [lectures]);

  const videoCount = useMemo(
    () => lectures.filter((l) => Boolean(l.video_url)).length,
    [lectures],
  );
  const slidesCount = useMemo(
    () => lectures.filter((l) => Boolean(l.slides_url)).length,
    [lectures],
  );

  const filteredLectures = useMemo(() => {
    const q = searchQuery.trim().toLowerCase();
    return lectures.filter((lec) => {
      if (selectedModule !== "all" && lec.module !== selectedModule) return false;
      if (onlyWithVideo && !lec.video_url) return false;
      if (!q) return true;
      return (
        lec.title.toLowerCase().includes(q) ||
        lec.module.toLowerCase().includes(q) ||
        lec.lecturer.toLowerCase().includes(q) ||
        lec.first_principles_takeaway.toLowerCase().includes(q) ||
        lec.deep_why_question.toLowerCase().includes(q)
      );
    });
  }, [lectures, selectedModule, onlyWithVideo, searchQuery]);

  return (
    <section className="cmu-hub" aria-label="CMU 11-768 Assignments and Lecture Videos">
      <div className="cmu-hub-header">
        <div>
          <p className="kl-eyebrow">
            CMU 11-768 · FALL 2026 · GRAHAM NEUBIG &amp; DANIEL FRIED
          </p>
          <h2 className="cmu-hub-title">
            Assignments, Lecture Videos &amp; First-Principles Guide
          </h2>
          <p className="cmu-hub-subtitle">
            Every official assignment from{" "}
            <a
              href="https://www.cmu-agents.com/#/assignments"
              target="_blank"
              rel="noopener noreferrer"
              className="cmu-inline-link"
            >
              cmu-agents.com/#/assignments
            </a>{" "}
            and all {lectures.length} technical lectures rewritten in plain language, mapped to our
            4-Plane Agent OS architecture and 12 validated MML briefs.
          </p>
        </div>
        <div className="cmu-hub-kpis">
          <div className="cmu-kpi">
            <strong>{assignments.length}</strong>
            <span>Assignments &amp; Project</span>
          </div>
          <div className="cmu-kpi">
            <strong>{lectures.length}</strong>
            <span>Technical Lectures</span>
          </div>
          <div className="cmu-kpi">
            <strong>{videoCount}</strong>
            <span>YouTube Videos</span>
          </div>
          <div className="cmu-kpi">
            <strong>{slidesCount}</strong>
            <span>Official Slide Decks</span>
          </div>
        </div>
      </div>

      {/* Assignments Grid */}
      <div className="cmu-section-block">
        <div className="cmu-section-head">
          <h3>Hands-On Assignments &amp; Half-Semester Research Project</h3>
          <button type="button" className="cmu-ghost-btn" onClick={onJumpToSota}>
            View 2026 SOTA Map (9 Pillars) &rarr;
          </button>
        </div>
        <div className="cmu-assignments-grid">
          {assignments.map((asgn) => (
            <article key={asgn.id} className="cmu-assignment-card">
              <div className="cmu-card-top">
                <span className="cmu-weight-badge">{asgn.weight_pct}% Grade</span>
                <span className="cmu-plane-badge">{asgn.plane}</span>
                <StatusTag kind={LIMIT_TAG_KIND[asgn.fundamental_limit] ?? "public"}>
                  {asgn.fundamental_limit.replace(/_/g, " ")}
                </StatusTag>
              </div>
              <h4 className="cmu-card-title">{asgn.title}</h4>
              <p className="cmu-card-due">Due: {asgn.due_date}</p>
              <p className="cmu-card-summary">{asgn.summary}</p>
              <ul className="cmu-deliverables-list">
                {asgn.deliverables.map((item, idx) => (
                  <li key={idx}>{item}</li>
                ))}
              </ul>
              <div className="cmu-card-actions">
                <button
                  type="button"
                  className="cmu-primary-btn"
                  onClick={() => onOpenMmlBrief(asgn.mml_slug)}
                >
                  Open First-Principles Brief &rarr;
                </button>
                <a
                  href={asgn.repo_url}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="cmu-link-btn"
                >
                  Official Repo
                </a>
                {asgn.companion_repo_url ? (
                  <a
                    href={asgn.companion_repo_url}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="cmu-link-btn"
                  >
                    Chess App
                  </a>
                ) : null}
              </div>
              {asgn.spec_sha256 ? (
                <p className="cmu-sha-foot">
                  Pinned SHA-256: <code>{asgn.spec_sha256.slice(0, 12)}</code>
                </p>
              ) : null}
            </article>
          ))}
        </div>
      </div>

      {/* Lectures Filter Bar & Grid */}
      <div className="cmu-section-block">
        <div className="cmu-section-head">
          <h3>
            All {lectures.length} Technical Lectures ({filteredLectures.length} shown)
          </h3>
          <div className="cmu-filter-bar">
            <input
              type="search"
              className="cmu-search-input"
              placeholder="Search lectures, lecturers, or Why questions..."
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              aria-label="Search CMU 11-768 lectures"
            />
            <select
              className="cmu-module-select"
              value={selectedModule}
              onChange={(e) => setSelectedModule(e.target.value)}
              aria-label="Filter by course module"
            >
              <option value="all">All Modules ({lectures.length})</option>
              {modules.map((mod) => (
                <option key={mod} value={mod}>
                  {mod}
                </option>
              ))}
            </select>
            <label className="cmu-video-toggle">
              <input
                type="checkbox"
                checked={onlyWithVideo}
                onChange={(e) => setOnlyWithVideo(e.target.checked)}
              />
              <span>Videos only ({videoCount})</span>
            </label>
          </div>
        </div>

        <div className="cmu-lectures-grid">
          {filteredLectures.map((lec) => (
            <article key={lec.code} className="cmu-lecture-card">
              <div className="cmu-lecture-meta">
                <span className="cmu-lec-num">
                  L{String(lec.number).padStart(2, "0")} · {lec.date}
                </span>
                <span className="cmu-plane-badge">{lec.plane}</span>
                <StatusTag kind={LIMIT_TAG_KIND[lec.fundamental_limit] ?? "public"}>
                  {lec.fundamental_limit.replace(/_/g, " ")}
                </StatusTag>
              </div>
              <h4 className="cmu-lecture-title">{lec.title}</h4>
              <p className="cmu-lecture-byline">
                {lec.module} · {lec.lecturer}
              </p>
              <p className="cmu-lecture-why">
                <strong>Deep Why:</strong> {lec.deep_why_question}
              </p>
              <p className="cmu-lecture-takeaway">{lec.first_principles_takeaway}</p>
              <div className="cmu-card-actions">
                {lec.video_url ? (
                  <a
                    href={lec.video_url}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="cmu-video-btn"
                  >
                    Watch Video
                  </a>
                ) : (
                  <span className="cmu-muted-pill">Video Pending</span>
                )}
                {lec.slides_url ? (
                  <a
                    href={lec.slides_url}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="cmu-link-btn"
                  >
                    Slides PDF
                  </a>
                ) : null}
                <button
                  type="button"
                  className="cmu-ghost-btn"
                  onClick={() => onOpenMmlBrief(lec.mml_slug)}
                >
                  MML Brief &rarr;
                </button>
              </div>
            </article>
          ))}
        </div>
      </div>

      <style>{`
        .cmu-hub {
          display: flex;
          flex-direction: column;
          gap: 2rem;
        }
        .cmu-hub-header {
          display: flex;
          flex-wrap: wrap;
          justify-content: space-between;
          align-items: flex-start;
          gap: 1.5rem;
          padding: 1.5rem;
          border: 1px solid var(--sd-border, #d8d3c8);
          border-radius: 12px;
          background: var(--sd-surface, #fffdf9);
        }
        .cmu-hub-title {
          margin: 0.25rem 0 0.5rem;
          font-size: 1.65rem;
          line-height: 1.2;
        }
        .cmu-hub-subtitle {
          margin: 0;
          max-width: 68ch;
          color: var(--sd-ink-muted, #555046);
          line-height: 1.55;
        }
        .cmu-inline-link {
          color: var(--sd-accent, #1d4ed8);
          text-decoration: underline;
        }
        .cmu-hub-kpis {
          display: grid;
          grid-template-columns: repeat(2, minmax(120px, 1fr));
          gap: 0.75rem;
        }
        .cmu-kpi {
          padding: 0.75rem 1rem;
          border: 1px solid var(--sd-border, #d8d3c8);
          border-radius: 10px;
          background: var(--sd-bg, #f7f4ee);
          display: flex;
          flex-direction: column;
          gap: 0.15rem;
        }
        .cmu-kpi strong {
          font-size: 1.4rem;
          line-height: 1.1;
        }
        .cmu-kpi span {
          font-size: 0.75rem;
          color: var(--sd-ink-muted, #555046);
        }
        .cmu-section-block {
          display: flex;
          flex-direction: column;
          gap: 1rem;
        }
        .cmu-section-head {
          display: flex;
          flex-wrap: wrap;
          justify-content: space-between;
          align-items: center;
          gap: 1rem;
        }
        .cmu-section-head h3 {
          margin: 0;
          font-size: 1.2rem;
        }
        .cmu-assignments-grid {
          display: grid;
          grid-template-columns: repeat(auto-fit, minmax(300px, 1fr));
          gap: 1rem;
        }
        .cmu-assignment-card,
        .cmu-lecture-card {
          border: 1px solid var(--sd-border, #d8d3c8);
          border-radius: 12px;
          padding: 1.15rem;
          background: var(--sd-surface, #fffdf9);
          display: flex;
          flex-direction: column;
          gap: 0.65rem;
        }
        .cmu-card-top,
        .cmu-lecture-meta {
          display: flex;
          flex-wrap: wrap;
          align-items: center;
          gap: 0.45rem;
        }
        .cmu-weight-badge,
        .cmu-plane-badge,
        .cmu-lec-num {
          font-size: 0.72rem;
          font-weight: 600;
          padding: 0.18rem 0.5rem;
          border-radius: 999px;
          border: 1px solid var(--sd-border, #d8d3c8);
          background: var(--sd-bg, #f7f4ee);
        }
        .cmu-card-title,
        .cmu-lecture-title {
          margin: 0;
          font-size: 1.05rem;
          line-height: 1.3;
        }
        .cmu-card-due,
        .cmu-lecture-byline {
          margin: 0;
          font-size: 0.8rem;
          color: var(--sd-ink-muted, #555046);
        }
        .cmu-card-summary,
        .cmu-lecture-takeaway {
          margin: 0;
          font-size: 0.9rem;
          line-height: 1.5;
        }
        .cmu-lecture-why {
          margin: 0;
          font-size: 0.85rem;
          line-height: 1.45;
          padding: 0.5rem 0.65rem;
          border-left: 3px solid var(--sd-accent, #1d4ed8);
          background: var(--sd-bg, #f7f4ee);
          border-radius: 0 6px 6px 0;
        }
        .cmu-deliverables-list {
          margin: 0;
          padding-left: 1.15rem;
          font-size: 0.84rem;
          line-height: 1.45;
          color: var(--sd-ink-muted, #4a453c);
          display: flex;
          flex-direction: column;
          gap: 0.3rem;
        }
        .cmu-card-actions {
          margin-top: auto;
          padding-top: 0.5rem;
          display: flex;
          flex-wrap: wrap;
          align-items: center;
          gap: 0.5rem;
        }
        .cmu-primary-btn,
        .cmu-video-btn {
          display: inline-flex;
          align-items: center;
          padding: 0.4rem 0.75rem;
          border-radius: 8px;
          font-size: 0.8rem;
          font-weight: 600;
          text-decoration: none;
          border: 1px solid var(--sd-accent, #1d4ed8);
          background: var(--sd-accent, #1d4ed8);
          color: #ffffff;
          cursor: pointer;
        }
        .cmu-link-btn,
        .cmu-ghost-btn {
          display: inline-flex;
          align-items: center;
          padding: 0.38rem 0.7rem;
          border-radius: 8px;
          font-size: 0.8rem;
          font-weight: 600;
          text-decoration: none;
          border: 1px solid var(--sd-border, #d8d3c8);
          background: transparent;
          color: inherit;
          cursor: pointer;
        }
        .cmu-muted-pill {
          font-size: 0.75rem;
          padding: 0.25rem 0.55rem;
          border-radius: 8px;
          background: var(--sd-bg, #f7f4ee);
          color: var(--sd-ink-muted, #666);
        }
        .cmu-sha-foot {
          margin: 0;
          font-size: 0.72rem;
          color: var(--sd-ink-muted, #666);
        }
        .cmu-filter-bar {
          display: flex;
          flex-wrap: wrap;
          align-items: center;
          gap: 0.65rem;
        }
        .cmu-search-input,
        .cmu-module-select {
          padding: 0.42rem 0.65rem;
          border-radius: 8px;
          border: 1px solid var(--sd-border, #d8d3c8);
          background: var(--sd-surface, #fffdf9);
          color: inherit;
          font-size: 0.85rem;
        }
        .cmu-search-input {
          min-width: 240px;
        }
        .cmu-video-toggle {
          display: inline-flex;
          align-items: center;
          gap: 0.35rem;
          font-size: 0.84rem;
          cursor: pointer;
        }
        .cmu-lectures-grid {
          display: grid;
          grid-template-columns: repeat(auto-fit, minmax(310px, 1fr));
          gap: 1rem;
        }
      `}</style>
    </section>
  );
}
