/* Shared words kept in their own module (WORDS.md) so other word modules can import them directly; re-exported from words.ts. */

/* ---------- Share in words ---------- */

/** Simplest first: a tie on closeness goes to the earlier entry. */
const SHARES: Array<[number, number]> = [
  ...[2, 3, 4, 5, 6, 7, 8, 9, 10].map((d): [number, number] => [1, d]),
  [2, 3], [3, 4], [2, 5], [3, 5], [4, 5],
  ...[1, 2, 3, 4, 5, 6, 7, 8, 9].map((k): [number, number] => [k, 10]),
  ...Array.from({ length: 90 }, (_, i): [number, number] => [1, i + 11]),
];

/**
 * A share as "N in M", for readers: shareInWords(1, 5) → "1 in 5"; shareInWords(21, 100) → "about 1 in 5";
 * with `of`: "about 1 in 5 of Robotics". Never "a fifth". Below 1 in 100 it reads "fewer than 1 in 100".
 */
export function shareInWords(part: number, whole: number, of?: string): string {
  if (!(whole > 0) || !(part >= 0) || part > whole) throw new RangeError('shareInWords: need 0 ≤ part ≤ whole and whole > 0');
  const tail = of ? ` of ${of}` : '';
  const r = part / whole;
  if (r === 0) return `none${tail}`;
  if (r === 1) return `all${tail}`;
  if (r < 0.01) return `fewer than 1 in 100${tail}`;
  if (r > 0.99) return `nearly all${tail}`;
  let best = SHARES[0];
  let err = Infinity;
  for (const s of SHARES) {
    const e = Math.abs(r - s[0] / s[1]);
    if (e < err - 1e-12) { best = s; err = e; }
  }
  return `${err < 1e-9 ? '' : 'about '}${best[0]} in ${best[1]}${tail}`;
}
