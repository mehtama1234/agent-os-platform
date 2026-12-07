import { useEffect, useMemo, useState } from "react";
import { Button } from "./signal-desk-ui/src/components/Button";
import { StatusTag, type StatusKind } from "./signal-desk-ui/src/components/Status";

export type MasteryRating = "strong" | "partial" | "misconception";

export interface MasteryPacket {
  id: string;
  slug: string;
  course: string;
  course_name: string;
  title: string;
  fundamental_limit: string;
  layer_2: {
    transfer_prompt: string;
    rubric: {
      strong: string;
      partial: string;
      misconception: string;
    };
  };
}

export interface MasteryCourse {
  slug: string;
  name: string;
}

export interface MasteryWorkbenchProps {
  packets: MasteryPacket[];
  courses: MasteryCourse[];
  onSelectPacket?: (packetId: string) => void;
}

export interface MasteryEntry {
  rating?: MasteryRating;
  answer: string;
  updated_at: string;
}

export interface MasteryPortfolioStore {
  schema_version: typeof STORAGE_KEY;
  entries: Record<string, MasteryEntry>;
}

const STORAGE_KEY = "agent_os_mml_mastery_v1";

const FUNDAMENTAL_LIMITS = [
  { key: "information", label: "Information" },
  { key: "waiting_or_movement", label: "Waiting / Move" },
  { key: "feedback_or_delay", label: "Feedback / Delay" },
  { key: "sample_support", label: "Sample Support" },
  { key: "boundary_constraint", label: "Boundary" },
  { key: "incentive_or_proxy_gap", label: "Incentive / Proxy" },
] as const;

const RATING_STATUS_KIND: Record<MasteryRating, StatusKind> = {
  strong: "public",
  partial: "reading",
  misconception: "proposal",
};

const RATING_LABELS: Record<MasteryRating, string> = {
  strong: "Strong",
  partial: "Partial",
  misconception: "Misconception",
};

function loadMasteryStore(): MasteryPortfolioStore {
  try {
    if (typeof window === "undefined" || !window.localStorage) {
      return { schema_version: STORAGE_KEY, entries: {} };
    }
    const raw = window.localStorage.getItem(STORAGE_KEY);
    if (!raw) return { schema_version: STORAGE_KEY, entries: {} };
    const parsed = JSON.parse(raw) as Partial<MasteryPortfolioStore>;
    if (parsed && typeof parsed === "object" && parsed.entries && typeof parsed.entries === "object") {
      return {
        schema_version: STORAGE_KEY,
        entries: parsed.entries as Record<string, MasteryEntry>,
      };
    }
  } catch {
    // Ignore storage read errors in restricted environments
  }
  return { schema_version: STORAGE_KEY, entries: {} };
}

function saveMasteryStore(store: MasteryPortfolioStore): void {
  try {
    if (typeof window !== "undefined" && window.localStorage) {
      window.localStorage.setItem(STORAGE_KEY, JSON.stringify(store));
    }
  } catch {
    // Ignore quota or privacy-mode storage errors
  }
}

const MASTERY_STYLES = `
.mw-root {
  display: flex;
  flex-direction: column;
  gap: 20px;
  color: var(--ink);
  background: var(--bg);
}
.mw-summary-bar {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(150px, 1fr));
  gap: 12px;
}
.mw-stat {
  padding: 14px 16px;
  border: 1px solid var(--line);
  border-radius: 10px;
  background: var(--surface, var(--paper));
  display: flex;
  flex-direction: column;
  gap: 4px;
}
.mw-stat-label {
  font-size: 0.72rem;
  text-transform: uppercase;
  letter-spacing: 0.06em;
  color: var(--muted);
  font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
}
.mw-stat-value {
  font-size: 1.35rem;
  font-weight: 700;
  color: var(--ink);
  font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
}
.mw-stat-value--accent {
  color: var(--accent);
}
.mw-stat-sub {
  font-size: 0.76rem;
  color: var(--muted);
}
.mw-card {
  display: flex;
  flex-direction: column;
  gap: 16px;
  padding: 20px;
  border: 1px solid var(--line);
  border-radius: 10px;
  background: var(--surface, var(--paper));
}
.mw-card-head {
  display: flex;
  flex-wrap: wrap;
  justify-content: space-between;
  align-items: center;
  gap: 12px;
}
.mw-card-title {
  margin: 0;
  font-size: 1.1rem;
  font-weight: 700;
  color: var(--ink);
}
.mw-toolbar {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 10px;
}
.mw-select {
  flex: 1 1 280px;
  min-width: 220px;
  padding: 9px 12px;
  border: 1px solid var(--line);
  border-radius: 7px;
  background: var(--bg);
  color: var(--ink);
  font-size: 0.88rem;
}
.mw-meta-row {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 8px;
}
.mw-prompt-box {
  padding: 14px 16px;
  border-left: 3px solid var(--accent);
  border-radius: 6px;
  background: var(--bg);
}
.mw-prompt-label {
  display: block;
  margin-bottom: 6px;
  font-size: 0.72rem;
  font-weight: 700;
  text-transform: uppercase;
  letter-spacing: 0.06em;
  color: var(--muted);
  font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
}
.mw-prompt-text {
  margin: 0;
  font-size: 0.94rem;
  line-height: 1.55;
  color: var(--ink);
}
.mw-textarea {
  width: 100%;
  min-height: 110px;
  padding: 12px 14px;
  border: 1px solid var(--line);
  border-radius: 8px;
  background: var(--bg);
  color: var(--ink);
  font-size: 0.9rem;
  line-height: 1.5;
  resize: vertical;
}
.mw-textarea:focus {
  outline: 2px solid var(--accent);
  outline-offset: 1px;
}
.mw-rubric-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
  gap: 12px;
}
.mw-rubric-item {
  padding: 14px;
  border: 1px solid var(--line);
  border-radius: 8px;
  background: var(--bg);
  display: flex;
  flex-direction: column;
  gap: 8px;
}
.mw-rubric-item--active {
  border-color: var(--accent);
  box-shadow: inset 0 0 0 1px var(--accent);
}
.mw-rubric-text {
  margin: 0;
  font-size: 0.84rem;
  line-height: 1.5;
  color: var(--ink);
}
.mw-grade-row {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 10px;
}
.mw-table-wrap {
  width: 100%;
  overflow-x: auto;
}
.mw-heatmap {
  width: 100%;
  border-collapse: collapse;
  font-size: 0.8rem;
}
.mw-heatmap th,
.mw-heatmap td {
  border: 1px solid var(--line);
  padding: 8px 10px;
  text-align: center;
}
.mw-heatmap th {
  background: var(--bg);
  color: var(--muted);
  font-weight: 600;
  font-size: 0.72rem;
  text-transform: uppercase;
  letter-spacing: 0.04em;
  font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
}
.mw-heatmap th:first-child,
.mw-heatmap td:first-child {
  text-align: left;
  font-weight: 600;
  color: var(--ink);
  min-width: 170px;
}
.mw-cell-btn {
  width: 100%;
  padding: 6px 8px;
  border: 1px solid transparent;
  border-radius: 5px;
  background: transparent;
  color: var(--ink);
  font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
  font-size: 0.78rem;
  cursor: pointer;
}
.mw-cell-btn:hover {
  border-color: var(--accent);
}
.mw-cell-empty {
  color: var(--muted);
  font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
  font-size: 0.75rem;
}
.mw-export-pre {
  margin: 0;
  padding: 12px;
  max-height: 220px;
  overflow: auto;
  border: 1px solid var(--line);
  border-radius: 8px;
  background: var(--bg);
  color: var(--ink);
  font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
  font-size: 0.76rem;
  line-height: 1.45;
}
.mw-status-msg {
  font-size: 0.82rem;
  color: var(--accent);
  font-weight: 600;
}
`;

export function MasteryWorkbench({
  packets,
  courses,
  onSelectPacket,
}: MasteryWorkbenchProps) {
  const [store, setStore] = useState<MasteryPortfolioStore>(() => loadMasteryStore());
  const [activePacketId, setActivePacketId] = useState<string>(() => packets[0]?.id ?? "");
  const [rubricRevealed, setRubricRevealed] = useState<boolean>(false);
  const [exportJsonText, setExportJsonText] = useState<string | null>(null);
  const [statusMessage, setStatusMessage] = useState<string>("");

  useEffect(() => {
    saveMasteryStore(store);
  }, [store]);

  useEffect(() => {
    if (packets.length === 0) return;
    if (!packets.some((p) => p.id === activePacketId)) {
      setActivePacketId(packets[0].id);
      setRubricRevealed(false);
    }
  }, [packets, activePacketId]);

  const activePacket = useMemo(
    () => packets.find((p) => p.id === activePacketId) ?? packets[0] ?? null,
    [packets, activePacketId],
  );

  const activeEntry = activePacket ? store.entries[activePacket.id] : undefined;
  const activeAnswer = activeEntry?.answer ?? "";
  const activeRating = activeEntry?.rating;

  const stats = useMemo(() => {
    let rated = 0;
    let strong = 0;
    let partial = 0;
    let misconception = 0;

    for (const p of packets) {
      const r = store.entries[p.id]?.rating;
      if (r) {
        rated += 1;
        if (r === "strong") strong += 1;
        else if (r === "partial") partial += 1;
        else if (r === "misconception") misconception += 1;
      }
    }
    const unrated = Math.max(0, packets.length - rated);
    const dueForReview = unrated + misconception + partial;
    const weightedPoints = strong + partial * 0.5;
    const masteryPct = packets.length > 0 ? (weightedPoints / packets.length) * 100 : 0;

    return {
      total: packets.length,
      rated,
      unrated,
      strong,
      partial,
      misconception,
      dueForReview,
      masteryPct,
    };
  }, [packets, store.entries]);

  const heatmapRows = useMemo(() => {
    const courseList =
      courses.length > 0
        ? courses
        : Array.from(
            new Map(packets.map((p) => [p.course, { slug: p.course, name: p.course_name }])).values(),
          );

    return courseList.map((course) => {
      const cells = FUNDAMENTAL_LIMITS.map((limit) => {
        const matching = packets.filter(
          (p) => p.course === course.slug && p.fundamental_limit === limit.key,
        );
        const ratedCount = matching.filter((p) => Boolean(store.entries[p.id]?.rating)).length;
        const strongCount = matching.filter((p) => store.entries[p.id]?.rating === "strong").length;
        const firstUnrated =
          matching.find((p) => !store.entries[p.id]?.rating) ?? matching[0] ?? null;
        return {
          limitKey: limit.key,
          total: matching.length,
          rated: ratedCount,
          strong: strongCount,
          targetPacketId: firstUnrated?.id ?? null,
        };
      });
      return { course, cells };
    });
  }, [courses, packets, store.entries]);

  function selectConcept(packetId: string) {
    setActivePacketId(packetId);
    setRubricRevealed(false);
    setStatusMessage("");
  }

  function handleNextUnrated() {
    if (packets.length === 0) return;
    const currentIdx = packets.findIndex((p) => p.id === activePacketId);
    const ordered = [
      ...packets.slice(currentIdx + 1),
      ...packets.slice(0, Math.max(0, currentIdx + 1)),
    ];
    const nextUnrated = ordered.find((p) => !store.entries[p.id]?.rating);
    const nextDue = ordered.find((p) => store.entries[p.id]?.rating !== "strong");
    const target = nextUnrated ?? nextDue ?? packets[0];
    if (target) {
      selectConcept(target.id);
      setStatusMessage(
        nextUnrated
          ? `Loaded next unrated concept: ${target.title}`
          : "All concepts rated — loaded next concept due for review.",
      );
    }
  }

  function handleAnswerChange(nextText: string) {
    if (!activePacket) return;
    setStore((prev) => ({
      ...prev,
      entries: {
        ...prev.entries,
        [activePacket.id]: {
          ...prev.entries[activePacket.id],
          answer: nextText,
          updated_at: new Date().toISOString(),
        },
      },
    }));
  }

  function handleRecordRating(rating: MasteryRating) {
    if (!activePacket) return;
    setStore((prev) => ({
      ...prev,
      entries: {
        ...prev.entries,
        [activePacket.id]: {
          answer: prev.entries[activePacket.id]?.answer ?? "",
          rating,
          updated_at: new Date().toISOString(),
        },
      },
    }));
    setStatusMessage(`Recorded "${RATING_LABELS[rating]}" mastery for ${activePacket.title}.`);
  }

  function handleExportPortfolio() {
    const payload = {
      schema_version: STORAGE_KEY,
      exported_at: new Date().toISOString(),
      summary: {
        total_concepts: stats.total,
        rated_concepts: stats.rated,
        strong_count: stats.strong,
        partial_count: stats.partial,
        misconception_count: stats.misconception,
        due_for_review: stats.dueForReview,
        overall_mastery_pct: Number(stats.masteryPct.toFixed(1)),
      },
      entries: store.entries,
    };
    const serialized = JSON.stringify(payload, null, 2);
    setExportJsonText(serialized);

    if (typeof navigator !== "undefined" && navigator.clipboard?.writeText) {
      navigator.clipboard
        .writeText(serialized)
        .then(() => {
          setStatusMessage("Mastery JSON copied to clipboard and ready to download below.");
        })
        .catch(() => {
          setStatusMessage("Mastery JSON generated below (clipboard copy unavailable).");
        });
    } else {
      setStatusMessage("Mastery JSON generated below.");
    }
  }

  function handleDownloadJson() {
    if (!exportJsonText || typeof document === "undefined") return;
    const blob = new Blob([exportJsonText], { type: "application/json" });
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.download = "agent-os-mml-mastery-portfolio.json";
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
    URL.revokeObjectURL(url);
  }

  function handleResetProgress() {
    const empty: MasteryPortfolioStore = { schema_version: STORAGE_KEY, entries: {} };
    setStore(empty);
    setRubricRevealed(false);
    setExportJsonText(null);
    try {
      if (typeof window !== "undefined" && window.localStorage) {
        window.localStorage.removeItem(STORAGE_KEY);
      }
    } catch {
      // Ignore storage errors
    }
    setStatusMessage("Local mastery progress cleared.");
  }

  if (packets.length === 0) {
    return (
      <section className="mw-root" aria-label="Active Mastery and Transfer Quiz Studio">
        <style>{MASTERY_STYLES}</style>
        <div className="mw-card">
          <h2 className="mw-card-title">Active Mastery &amp; Transfer Quiz Studio</h2>
          <p className="mw-prompt-text">
            No MML concept packets are currently loaded. Load the knowledge index to start transfer
            self-grading.
          </p>
        </div>
      </section>
    );
  }

  return (
    <section className="mw-root" aria-label="Active Mastery and Transfer Quiz Studio">
      <style>{MASTERY_STYLES}</style>

      {/* Top Mastery Summary Strip */}
      <div className="mw-summary-bar" aria-label="Mastery Summary Metrics">
        <div className="mw-stat">
          <span className="mw-stat-label">Overall Mastery</span>
          <span className="mw-stat-value mw-stat-value--accent">
            {stats.masteryPct.toFixed(1)}%
          </span>
          <span className="mw-stat-sub">
            {stats.strong} strong · {stats.partial} partial · {stats.misconception} misconception
          </span>
        </div>
        <div className="mw-stat">
          <span className="mw-stat-label">Due for Review</span>
          <span className="mw-stat-value">{stats.dueForReview}</span>
          <span className="mw-stat-sub">
            {stats.unrated} unrated + {stats.partial + stats.misconception} needs work
          </span>
        </div>
        <div className="mw-stat">
          <span className="mw-stat-label">Rated Concepts</span>
          <span className="mw-stat-value">
            {stats.rated} / {stats.total}
          </span>
          <span className="mw-stat-sub">Persisted locally in browser storage</span>
        </div>
      </div>

      {/* Active Transfer Quiz Card */}
      {activePacket && (
        <article className="mw-card" aria-label="Active Transfer Quiz Card">
          <div className="mw-card-head">
            <h2 className="mw-card-title">Active Transfer Quiz</h2>
            <div className="mw-toolbar">
              <Button size="sm" variant="secondary" onClick={handleNextUnrated}>
                Next Unrated Concept
              </Button>
              {onSelectPacket && (
                <Button
                  size="sm"
                  variant="quiet"
                  onClick={() => onSelectPacket(activePacket.id)}
                >
                  Open Full Brief
                </Button>
              )}
            </div>
          </div>

          <div className="mw-toolbar">
            <select
              className="mw-select"
              aria-label="Select Concept"
              value={activePacket.id}
              onChange={(e) => selectConcept(e.target.value)}
            >
              {packets.map((p) => {
                const r = store.entries[p.id]?.rating;
                const tag = r ? `[${RATING_LABELS[r]}]` : "[Unrated]";
                return (
                  <option key={p.id} value={p.id}>
                    {tag} {p.course_name} — {p.title}
                  </option>
                );
              })}
            </select>
          </div>

          <div className="mw-meta-row">
            <StatusTag kind="company">{activePacket.course_name}</StatusTag>
            <StatusTag kind="reading">{activePacket.fundamental_limit}</StatusTag>
            {activeRating ? (
              <StatusTag kind={RATING_STATUS_KIND[activeRating]}>
                Self-Grade: {RATING_LABELS[activeRating]}
              </StatusTag>
            ) : (
              <StatusTag kind="illustrative">Unrated</StatusTag>
            )}
          </div>

          <div className="mw-prompt-box">
            <span className="mw-prompt-label">Unfamiliar Transfer Puzzle — {activePacket.title}</span>
            <p className="mw-prompt-text">{activePacket.layer_2.transfer_prompt}</p>
          </div>

          <textarea
            className="mw-textarea"
            aria-label="Your Transfer Answer"
            placeholder="Explain the causal mechanism and what changes the answer before revealing the rubric..."
            value={activeAnswer}
            onChange={(e) => handleAnswerChange(e.target.value)}
          />

          <div className="mw-grade-row">
            <Button
              variant="primary"
              size="sm"
              onClick={() => setRubricRevealed((prev) => !prev)}
            >
              {rubricRevealed ? "Hide Rubric" : "Reveal Rubric & Self-Grade"}
            </Button>
            {statusMessage && (
              <span className="mw-status-msg" role="status">
                {statusMessage}
              </span>
            )}
          </div>

          {rubricRevealed && (
            <>
              <div className="mw-rubric-grid" aria-label="Transfer Rubric Anchors">
                <div
                  className={`mw-rubric-item ${activeRating === "strong" ? "mw-rubric-item--active" : ""}`}
                >
                  <StatusTag kind="public">Strong</StatusTag>
                  <p className="mw-rubric-text">{activePacket.layer_2.rubric.strong}</p>
                </div>
                <div
                  className={`mw-rubric-item ${activeRating === "partial" ? "mw-rubric-item--active" : ""}`}
                >
                  <StatusTag kind="reading">Partial</StatusTag>
                  <p className="mw-rubric-text">{activePacket.layer_2.rubric.partial}</p>
                </div>
                <div
                  className={`mw-rubric-item ${activeRating === "misconception" ? "mw-rubric-item--active" : ""}`}
                >
                  <StatusTag kind="proposal">Misconception</StatusTag>
                  <p className="mw-rubric-text">{activePacket.layer_2.rubric.misconception}</p>
                </div>
              </div>

              <div className="mw-grade-row" role="group" aria-label="Record Self-Grade">
                <Button
                  size="sm"
                  variant={activeRating === "strong" ? "primary" : "secondary"}
                  onClick={() => handleRecordRating("strong")}
                >
                  Strong
                </Button>
                <Button
                  size="sm"
                  variant={activeRating === "partial" ? "primary" : "secondary"}
                  onClick={() => handleRecordRating("partial")}
                >
                  Partial
                </Button>
                <Button
                  size="sm"
                  variant={activeRating === "misconception" ? "destructive" : "secondary"}
                  onClick={() => handleRecordRating("misconception")}
                >
                  Misconception
                </Button>
              </div>
            </>
          )}
        </article>
      )}

      {/* Course x 6 Fundamental Limits Mastery Heatmap */}
      <article className="mw-card" aria-label="Course by Fundamental Limit Mastery Heatmap">
        <div className="mw-card-head">
          <h2 className="mw-card-title">Course × 6 Fundamental Limits Mastery Heatmap</h2>
          <span className="mw-stat-sub">
            Format: rated / total (click any cell to jump to a concept)
          </span>
        </div>

        <div className="mw-table-wrap">
          <table className="mw-heatmap">
            <thead>
              <tr>
                <th scope="col">Course</th>
                {FUNDAMENTAL_LIMITS.map((lim) => (
                  <th key={lim.key} scope="col">
                    {lim.label}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {heatmapRows.map(({ course, cells }) => (
                <tr key={course.slug}>
                  <td>{course.name}</td>
                  {cells.map((cell) => {
                    if (cell.total === 0) {
                      return (
                        <td key={cell.limitKey}>
                          <span className="mw-cell-empty">—</span>
                        </td>
                      );
                    }
                    const strongRatio = cell.strong / cell.total;
                    const ratedRatio = cell.rated / cell.total;
                    const bgOpacity =
                      strongRatio > 0
                        ? 0.14 + strongRatio * 0.28
                        : ratedRatio > 0
                          ? 0.08
                          : 0;
                    return (
                      <td key={cell.limitKey}>
                        <button
                          type="button"
                          className="mw-cell-btn"
                          style={{
                            background:
                              bgOpacity > 0
                                ? `color-mix(in srgb, var(--accent) ${Math.round(bgOpacity * 100)}%, transparent)`
                                : undefined,
                          }}
                          title={`${course.name} · ${cell.limitKey}: ${cell.rated}/${cell.total} rated, ${cell.strong} strong`}
                          onClick={() => {
                            if (cell.targetPacketId) {
                              selectConcept(cell.targetPacketId);
                            }
                          }}
                        >
                          {cell.rated}/{cell.total}
                        </button>
                      </td>
                    );
                  })}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </article>

      {/* Export Study Portfolio & Reset */}
      <article className="mw-card" aria-label="Export Study Portfolio">
        <div className="mw-card-head">
          <h2 className="mw-card-title">Study Portfolio &amp; Local Persistence</h2>
          <div className="mw-toolbar">
            <Button size="sm" variant="primary" onClick={handleExportPortfolio}>
              Export Mastery JSON
            </Button>
            {exportJsonText && (
              <Button size="sm" variant="secondary" onClick={handleDownloadJson}>
                Download .json
              </Button>
            )}
            <Button size="sm" variant="destructive" onClick={handleResetProgress}>
              Reset Local Progress
            </Button>
          </div>
        </div>

        {exportJsonText && (
          <pre className="mw-export-pre" aria-label="Exported Mastery JSON Summary">
            {exportJsonText}
          </pre>
        )}
      </article>
    </section>
  );
}
