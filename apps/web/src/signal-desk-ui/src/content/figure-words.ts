/* ---------- Figure label: kind · how sure · as of (core; ChChallenge, TsPlan, EvLadder, EvSealed, DcFindNext) ---------- */

/** How sure a figure is, in three words. A board that cannot judge each figure says the rule it used instead. */
export type FigureSure = 'High' | 'Medium' | 'Low';

export const FIGURE_LABEL = {
  /** What joins the parts on one line. */
  sep: ' · ',
  /** "High sure", "Medium sure", "Low sure". */
  sure: (sure: FigureSure) => `${sure} sure`,
  /** The whole label as one string, parts left out when not given: "worked out · Medium sure · 2026-11-12". */
  line: (kind?: string, sure?: FigureSure, asOf?: string) =>
    [kind, sure && `${sure} sure`, asOf].filter(Boolean).join(' · '),
} as const;
