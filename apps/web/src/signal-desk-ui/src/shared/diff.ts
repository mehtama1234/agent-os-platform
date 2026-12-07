/* The one word-diff walk. The agent diff (ApprovalCard, Documents, Versions, NoteHistory) and the run diff
   (RunComparison, AtlasChanges) both build on `diffTokens`; only how they cut the text and join the parts differs.
   It is its own small file so entries that only diff words do not load the whole agent chunk. */

export type DiffPart = { kind: 'same' | 'out' | 'in'; text: string };

/** The longest common subsequence of two token lists, walked in order: each token kept, taken out or put in. */
export function diffTokens(x: readonly string[], y: readonly string[]): Array<[DiffPart['kind'], string]> {
  const m = x.length;
  const n = y.length;
  const L = Array.from({ length: m + 1 }, () => new Array<number>(n + 1).fill(0));
  for (let i = m - 1; i >= 0; i--) for (let j = n - 1; j >= 0; j--) L[i]![j] = x[i] === y[j] ? L[i + 1]![j + 1]! + 1 : Math.max(L[i + 1]![j]!, L[i]![j + 1]!);
  const out: Array<[DiffPart['kind'], string]> = [];
  let i = 0;
  let j = 0;
  while (i < m && j < n) {
    if (x[i] === y[j]) { out.push(['same', x[i]!]); i++; j++; } else if (L[i + 1]![j]! >= L[i]![j + 1]!) out.push(['out', x[i++]!]); else out.push(['in', y[j++]!]);
  }
  while (i < m) out.push(['out', x[i++]!]);
  while (j < n) out.push(['in', y[j++]!]);
  return out;
}

/** A word-by-word diff (longest common subsequence), so a reviewer sees exactly which words go and which come in. */
export function wordDiff(a: string, b: string): DiffPart[] {
  const out: DiffPart[] = [];
  for (const [kind, text] of diffTokens(a.split(/\s+/).filter(Boolean), b.split(/\s+/).filter(Boolean))) {
    const last = out[out.length - 1];
    if (last && last.kind === kind) last.text += ` ${text}`;
    else out.push({ kind, text });
  }
  return out;
}
