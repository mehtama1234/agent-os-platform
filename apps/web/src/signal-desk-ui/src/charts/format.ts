/*
 * Number formatting with no React and no CSS: the audience's digit grouping, the true minus, and short axes. Chart
 * code gets these from `charts/core`, which re-exports them; the words library and the server-safe `/words` entry
 * import them from here.
 */

/** Number format follows the audience the surface was written for: Indian (lakh, crore) or international. One at a time. */
export type NumberFormat = 'international' | 'indian';

/** The true minus sign (U+2212), never a hyphen, for every negative number the kit prints. */
export const MINUS = '\u2212';

/**
 * Group the digits for the audience, with at most `digits` decimals. A small value that would round to 0 keeps its
 * first non-zero digit (0.0004 stays "0.0004", never "0"), and negatives use the true minus ("−2.8").
 */
export function formatNumber(v: number, nf: NumberFormat = 'international', digits = 2): string {
  const a = Math.abs(v);
  const tiny = a > 0 && a < 0.5 * 10 ** -digits;
  const s = new Intl.NumberFormat(nf === 'indian' ? 'en-IN' : 'en-GB', tiny ? { maximumSignificantDigits: 1 } : { maximumFractionDigits: digits }).format(v);
  return /^-0(\.0*)?$/.test(s) ? s.slice(1) : s.replace(/^-/, MINUS);
}

/** Exactly `decimals` decimals, for a column of figures that line up ("12.50"); tiny values keep a digit, true minus. */
export function formatFixed(v: number, nf: NumberFormat = 'international', decimals = 2): string {
  const a = Math.abs(v);
  if (a > 0 && a < 0.5 * 10 ** -decimals) return formatNumber(v, nf, decimals);
  const s = new Intl.NumberFormat(nf === 'indian' ? 'en-IN' : 'en-GB', { minimumFractionDigits: decimals, maximumFractionDigits: decimals }).format(v);
  return /^-0(\.0*)?$/.test(s) ? s.slice(1) : s.replace(/^-/, MINUS);
}

export interface NumberScale {
  /** "crore", "lakh", "billion", "million", "thousand", or "" when the digits are short enough as they are. */
  word: string;
  /** What each shortened number is multiplied by to give the real value. */
  div: number;
}

/**
 * The word that keeps long numbers short (axis ticks, table columns): from 1 lakh (Indian) or 100,000
 * (international) the numbers are divided and the word goes into the axis title or the column header.
 */
export function numberScale(top: number, nf: NumberFormat = 'international'): NumberScale {
  const a = Math.abs(top);
  if (a < 1e5) return { word: '', div: 1 };
  if (nf === 'indian') return a >= 1e7 ? { word: 'crore', div: 1e7 } : { word: 'lakh', div: 1e5 };
  return a >= 1e9 ? { word: 'billion', div: 1e9 } : a >= 1e6 ? { word: 'million', div: 1e6 } : { word: 'thousand', div: 1e3 };
}

export interface ShortAxis extends NumberScale {
  /** Decimals that print every tick exactly once shortened. */
  decimals: number;
  /** A tick (or a value on the same scale) without the unit and without the trailing zeros: 1,20,00,000 → "1.2". */
  label: (v: number) => string;
  /** The axis title with the unit moved into it: "Amount" → "Amount, ₹ crore"; "Posts" → "Posts, in thousands". */
  title: (base?: string) => string | undefined;
}

/**
 * Shorten an axis (SxNumbers): ticks carry no ₹ and no zeros; the unit word (crore, million) goes into the title.
 * Under 1 lakh or 100,000 the ticks keep their digits and only a currency moves into the title.
 */
export function shortAxis(ticks: number[], nf: NumberFormat = 'international', currency?: string): ShortAxis {
  const sc = numberScale(Math.max(0, ...ticks.map(Math.abs)), nf);
  const decimals = decimalsFor(ticks, sc.div);
  const unit = sc.word ? (currency ? `${currency} ${sc.word}` : nf === 'indian' ? `in ${sc.word}` : `in ${sc.word}s`) : currency ?? '';
  return {
    ...sc,
    decimals,
    label: (v: number) => formatNumber(v / sc.div, nf, Math.max(decimals, Math.abs(v) > 0 && Math.abs(v / sc.div) < 1 ? 1 : 0)),
    title: (base?: string) => (!unit ? base : base ? `${base}, ${unit}` : unit[0]!.toUpperCase() + unit.slice(1)),
  };
}

/** The fewest decimals (at most 2) that print every value exactly after dividing by `div`. */
export function decimalsFor(values: number[], div = 1): number {
  for (let d = 0; d < 2; d++) if (values.every((v) => Math.abs(Math.round((v / div) * 10 ** d) - (v / div) * 10 ** d) < 1e-6)) return d;
  return 2;
}
