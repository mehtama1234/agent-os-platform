import { useState } from 'react';
import type { ReactNode } from 'react';
import { CONFLICT_BOARD as W } from '../content/errors-board-words';
import { cx } from '../utils';
import './conflictboard.css';

export interface ConflictPart {
  /** The part's name in the left column ("Summary", "Status tag"). */
  label: string;
  theirs: ReactNode;
  mine: ReactNode;
}
export interface ConflictPickerProps {
  /** The role that saved first ("Reviewer"). */
  who: string;
  /** When they saved, in words with the zone ("3:12 pm IST"). */
  at: string;
  parts: ConflictPart[];
  /** What matched and was merged quietly: its label and words. */
  same?: { label: string; text: string };
  /** The version the save makes; readers of the one before get a note when the meaning changed. */
  version?: number;
  /** Anatomy markers drawn before the pick word of the first part and before the save (board only). */
  marks?: { pick?: string; save?: string };
  className?: string;
}

type Side = '' | 'theirs' | 'mine';

/**
 * Someone saved first (ErConflict): who saved and when, only the parts that differ side by side, one pick per part
 * ("Keep this", "Keeping this", "Not kept"), what matched merged quietly, and a save named by what it does that waits
 * for every pick. After the save it says the version, and whether anyone gets a "what changed" note.
 * @board ErConflict
 */
export function ConflictPicker({ who, at, parts, same, version = 4, marks = {}, className }: ConflictPickerProps) {
  const [picks, setPicks] = useState<Side[]>(parts.map(() => ''));
  const [saved, setSaved] = useState(false);
  const left = picks.filter((p) => !p).length;
  const ready = left === 0;
  const word = (v: Side, me: Side) => (v === '' ? W.keep : v === me ? W.keeping : W.notKept);
  const pick = (i: number, v: Side) => { setPicks(picks.map((p, j) => (j === i ? v : p))); setSaved(false); };
  const btn = (i: number, me: Side, body: ReactNode) => {
    const v = picks[i]!;
    return (
      <button type="button" className={cx('sd-cfb__pick', v !== '' && (v === me ? 'is-on' : 'is-off'))} aria-pressed={v === me} onClick={() => pick(i, me)}>
        <small>{i === 0 && me === 'theirs' && marks.pick}{word(v, me)}</small>{body}
      </button>
    );
  };
  return (
    <div className={cx('sd-cfb', 'sd-cfb__card', 'is-key', className)}>
      <div className="sd-cfb__head"><h2 className="sd-cfb__h2">{W.title}</h2><span className="sd-cfb__lab">{W.live}</span></div>
      <p className="sd-cfb__warn" role="status"><span>{W.savedFirst(who, at, parts.length)}</span></p>
      <div className="sd-cfb__row"><span /><span className="sd-cfb__lab">{W.savedBy(who)}</span><span className="sd-cfb__lab">{W.yours}</span></div>
      {parts.map((p, i) => (
        <div key={p.label} className="sd-cfb__row"><span className="sd-cfb__lab is-mid">{p.label}</span>{btn(i, 'theirs', p.theirs)}{btn(i, 'mine', p.mine)}</div>
      ))}
      {same && <div className="sd-cfb__row"><span className="sd-cfb__lab is-mid">{same.label}</span><div className="sd-cfb__same">{W.same(same.text)}</div></div>}
      <div className="sd-cfb__acts">
        <button type="button" className={cx('sd-cfb__b', ready ? 'is-p' : 'is-x')} disabled={!ready} onClick={() => ready && setSaved(true)}>{marks.save}{ready ? W.save : W.pickAll(parts.length)}</button>
        <button type="button" className="sd-cfb__b is-s" onClick={() => { setPicks(parts.map(() => '')); setSaved(false); }}>{W.startOver}</button>
        <span className="sd-cfb__an">{W.left(left)}</span>
      </div>
      {saved && <p className="sd-cfb__note is-ok" role="status"><span><b>{W.savedAs(version)}</b> {picks.includes('mine') ? W.meaningChanged(who, version - 1) : W.theirsKept}</span></p>}
    </div>
  );
}

/**
 * A stale page (ErConflict): how old it is in words, with Refresh; after it, what changed since.
 * @board ErConflict
 */
export function StaleCard({ age, changed }: { age: string; changed: string }) {
  const [fresh, setFresh] = useState(false);
  const l = W.staleLine(age);
  return (
    <div className="sd-cfb__card">
      <span className="sd-cfb__lab">{W.stale}</span>
      {!fresh ? (
        <div className="sd-cfb__stack">
          <p className="sd-cfb__warn"><span>{l.before}<b>{l.age}</b>{l.after}</span></p>
          <button type="button" className="sd-cfb__b is-p" onClick={() => setFresh(true)}>{W.refresh}</button>
          <span className="sd-cfb__an">{W.placeKept}</span>
        </div>
      ) : (
        <div className="sd-cfb__stack is-ok" role="status">
          <p className="sd-cfb__note"><span><b>{W.fresh}</b> {changed}</span></p>
          <button type="button" className="sd-cfb__b is-s" onClick={() => setFresh(false)}>{W.restale}</button>
        </div>
      )}
    </div>
  );
}

/**
 * Retries that wait longer each time (ErConflict): each try said in words, the waits drawn to scale (solid tried,
 * dashed not yet), and a button that steps the example on.
 * @board ErConflict
 */
export function RetryCard({ waits = [10, 30, 60, 120] }: { waits?: number[] }) {
  const [n, setN] = useState(0);
  const most = Math.max(...waits);
  return (
    <div className="sd-cfb__card">
      <span className="sd-cfb__lab">{W.retry}</span>
      <p className="sd-cfb__text">{n === 0 ? W.retryStart : W.retryWords[Math.min(n, 5) - 1]}</p>
      <svg className="sd-cfb__steps" width={waits.length * 28} height={60} aria-hidden="true">
        {waits.map((w, i) => { const h = Math.max(5, (w / most) * 60); return <rect key={i} className={cx(n > i ? 'is-done' : 'is-not')} x={i * 28 + 1} y={60 - h + 0.75} width={22} height={h - 1.5} rx={2} />; })}
      </svg>
      <span className="sd-cfb__an">{W.retryScale}</span>
      <button type="button" className="sd-cfb__b is-s" onClick={() => setN(n >= 5 ? 0 : n + 1)}>{n >= 5 ? W.resetExample : W.nextTry}</button>
    </div>
  );
}

/**
 * Saving offline (ErConflict): what is kept on the device and waiting, more notes saved offline, and sending on return.
 * @board ErConflict
 */
export function OfflineCard({ waiting = 2 }: { waiting?: number }) {
  const [q, setQ] = useState(waiting);
  return (
    <div className="sd-cfb__card">
      <span className="sd-cfb__lab">{W.offline}</span>
      <p className="sd-cfb__note"><svg className="sd-cfb__ico" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" aria-hidden="true"><path d="M2 8.5a15 15 0 0 1 20 0M5 12a10 10 0 0 1 14 0M8.5 15.5a5 5 0 0 1 7 0M12 19v.5M3 3l18 18" /></svg><span><b>{W.savedHere}</b> {W.queue(q)}</span></p>
      <button type="button" className="sd-cfb__b is-s" onClick={() => setQ(q + 1)}>{W.addNote}</button>
      <button type="button" className="sd-cfb__b is-p" onClick={() => setQ(0)}>{W.sendNow}</button>
    </div>
  );
}

/**
 * The conflict on a phone (ErConflict): one differing part per screen with a count, the two versions stacked, and
 * the next part or "Keep all of theirs" at the foot.
 * @board ErConflict
 */
export function ConflictPhone({ who, at, part, next, theirs, mine, of = 2 }: { who: string; at: string; part: string; next: string; theirs: ReactNode; mine: ReactNode; of?: number }) {
  const [pick, setPick] = useState<'theirs' | 'mine'>('theirs');
  return (
    <div className="sd-cfb__phone">
      <div className="sd-cfb__an sd-cfb__top"><span>{W.phoneApp}</span><span>{W.partOf(1, of)}</span></div>
      <h3 className="sd-cfb__h3">{W.phoneTitle}</h3>
      <p className="sd-cfb__sub">{W.phoneLine(who, at, part)}</p>
      <span className="sd-cfb__lab">{W.savedBy(who)}</span>
      <button type="button" className={cx('sd-cfb__pick', pick === 'theirs' && 'is-on')} aria-pressed={pick === 'theirs'} onClick={() => setPick('theirs')}><small>{pick === 'theirs' ? W.keeping : W.tapToKeep}</small>{theirs}</button>
      <span className="sd-cfb__lab">{W.yours}</span>
      <button type="button" className={cx('sd-cfb__pick', pick === 'mine' && 'is-on')} aria-pressed={pick === 'mine'} onClick={() => setPick('mine')}><small>{pick === 'mine' ? W.keeping : W.tapToKeep}</small>{mine}</button>
      <span className="sd-cfb__an">{W.phoneNote}</span>
      <div className="sd-cfb__foot">
        <button type="button" className="sd-cfb__b is-p">{W.nextPart(next)}</button>
        <button type="button" className="sd-cfb__b is-s">{W.keepTheirs}</button>
      </div>
    </div>
  );
}
