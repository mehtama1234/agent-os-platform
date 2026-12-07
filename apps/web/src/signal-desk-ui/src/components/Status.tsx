import type { ReactNode } from 'react';
import { Icon } from '../icons';
import { cx, useId } from '../utils';
import { ABSENCE_LABELS, CLAMP, FIGURES, STATUS_LABELS, STATUS_MEANINGS, capCount, figureInWords, formatInternational } from '../content/words';
import type { AbsenceKind, NumberAudience, StatusKind } from '../content/words';
import { FIGURE_LABEL } from '../content/figure-words';
import type { FigureSure } from '../content/figure-words';
import { PictureDataError } from '../pictures/common';
import './Status.css';

/* ---------- StatusTag ---------- */

// The tag names and meanings live in the shared words library; re-exported here so existing imports keep working.
export { STATUS_LABELS, STATUS_MEANINGS };
export type { StatusKind };

export interface StatusTagProps {
  kind: StatusKind;
  /** Override the words (for example "Role brief" for a company-kind source, or "Example"). */
  children?: ReactNode;
  /** On the dark band: peach border, cream text. */
  onDark?: boolean;
  className?: string;
}

/**
 * Every figure carries one. Line style tells the kinds apart without colour: solid sourced, dashed ours, dotted illustrative.
 * @board Tags, PtTags, DkComponents
 */
export function StatusTag({ kind, children, onDark, className }: StatusTagProps) {
  return <span className={cx('sd-tag', `sd-tag--${kind}`, onDark && 'sd-tag--dark', className)}>{children ?? STATUS_LABELS[kind]}</span>;
}

/* ---------- GapMark ---------- */

/** The three gaps, plus "No source yet" (not a gap mark: the finding holds at Our reading). */
export type GapKind = AbsenceKind | 'noSource';

export interface GapMarkProps {
  kind: GapKind;
  /** Override the words ("Not stated in the source"). */
  children?: ReactNode;
  /** On sand, in ink: for a gap that stands alone in a row or a plate, not inside a sentence or a table cell. */
  filled?: boolean;
  className?: string;
}

/**
 * A gap, shown as a gap: its own mark and its word, never an empty value, a dangling dot or a 0. Not stated is a
 * dotted line, Not checked a dashed ring (everywhere), Not recorded a dashed box; No source yet a solid rust square.
 * @board DpDataDisplay
 */
export function GapMark({ kind, children, filled, className }: GapMarkProps) {
  return (
    <span className={cx('sd-gap', `sd-gap--${kind}`, filled && 'sd-gap--filled', className)}>
      <span className="sd-gap__mark" aria-hidden="true" />
      {children ?? (kind === 'noSource' ? CLAMP.noSourceYet : ABSENCE_LABELS[kind])}
    </span>
  );
}

/* ---------- Badge ---------- */

export type BadgeKind = 'count' | 'new' | 'changed' | 'current' | 'checking' | 'hold';

export interface BadgeProps {
  kind?: BadgeKind;
  /** count: solid (default), outline, or inverse (inside a dark button). */
  tone?: 'solid' | 'outline' | 'inverse';
  /** For counts: the noun read aloud, e.g. "4 findings". Badges never stand alone. */
  label?: string;
  children: ReactNode;
  className?: string;
}

/**
 * Small marks beside the thing they describe: a count, "New", "Changed", or a run status.
 * @board DdBadges
 */
export function Badge({ kind = 'count', tone = 'solid', label, children, className }: BadgeProps) {
  if (kind === 'count') {
    // A number count caps at "999+" (the full count stays in the name) and there is no badge at 0.
    if (typeof children === 'number') {
      if (children === 0) return null;
      return (
        <span className={cx('sd-badge', 'sd-badge--count', tone !== 'solid' && `sd-badge--${tone}`, className)}>
          <span aria-hidden="true">{capCount(children)}</span>
          <span className="sd-vh">{label ?? formatInternational(children)}</span>
        </span>
      );
    }
    return (
      <span className={cx('sd-badge', 'sd-badge--count', tone !== 'solid' && `sd-badge--${tone}`, className)}>
        <span aria-hidden={label ? true : undefined}>{children}</span>
        {label && <span className="sd-vh">{label}</span>}
      </span>
    );
  }
  if (kind === 'new' || kind === 'changed') {
    return <span className={cx('sd-badge', 'sd-badge--new', kind === 'changed' && 'sd-badge--changed', className)}>{children}</span>;
  }
  return (
    <span className={cx('sd-badge', 'sd-badge--status', `sd-badge--${kind}`, className)}>
      {kind === 'hold' ? <Icon name="pause" size={14} strokeWidth={2.4} /> : <span className="sd-badge__dot" aria-hidden="true" />}
      {children}
    </span>
  );
}

/* ---------- FigureBar ---------- */

export interface FigureBarProps {
  /** Where the bar ends, on a scale from 0 to `max`. */
  value: number;
  /** Top of the scale (default 100). */
  max?: number;
  /** The scale's unit (default "%"). Written on the axis ends. */
  unit?: string;
  /** band: 18 px track with 0, 50 and 100% under it; card: 12 px with the two ends; mark: a 90 px margin mark. */
  size?: 'band' | 'card' | 'mark';
  /** The bar's name, read aloud. Default: "Bar from 0 to 100%, filled to 97.4%". */
  label?: string;
  className?: string;
}

const pctOf = (v: number, max: number) => `${Math.round((v / max) * 10000) / 100}%`;

/**
 * One figure drawn to scale on a track from zero: the bar under the opening band's headline, on the figure card and
 * as the key figure's small mark. The scale always starts at 0 and the track is never cropped.
 * @board VaBand, VaCard, VaKeyFigure, DdCards
 */
export function FigureBar({ value, max = 100, unit = '%', size = 'card', label, className }: FigureBarProps) {
  if (!(max > 0)) throw new PictureDataError('FigureBar', 'the scale needs a top above zero.');
  if (value < 0 || value > max) throw new PictureDataError('FigureBar', `${value} is off the 0 to ${max} scale.`);
  const end = (v: number) => (size === 'mark' || !unit ? String(v) : unit === '%' ? `${v}%` : `${v} ${unit}`);
  const ticks = size === 'band' ? [0, max / 2, max] : [0, max];
  const scaleWords = `0 to ${unit === '%' ? `${max}%` : unit ? `${max} ${unit}` : max}`;
  const valueWords = unit === '%' ? `${value}%` : unit ? `${value} ${unit}` : String(value);
  return (
    <div className={cx('sd-fbar', `sd-fbar--${size}`, className)} role="img" aria-label={label ?? FIGURES.bar(valueWords, scaleWords)}>
      <span className="sd-fbar__track">
        <svg className="sd-fbar__svg" width="100%" height="100%" aria-hidden="true" focusable="false">
          <rect className="sd-fbar__fill" x="0" y="0" width={pctOf(value, max)} height="100%" data-value={value} />
        </svg>
      </span>
      <span className="sd-fbar__axis" aria-hidden="true">{ticks.map((t) => <span key={t}>{end(t)}</span>)}</span>
    </div>
  );
}

/* ---------- KeyFigure ---------- */

export interface KeyFigureProps {
  /**
   * The figure. A number is written for the audience: up to 6 digits in full; from 7 digits in words ("₹1.2 lakh
   * crore", "4.4 million"), with the full digits under it. null or undefined: the source does not state it, so a
   * dashed slot the same size says so (never a 0, NaN or a collapsed slot).
   */
  value?: ReactNode | number | null;
  /** The plain sentence that says what the number counts (the note's "Counts" row). */
  children: ReactNode;
  tag?: ReactNode;
  /** A small picture drawn to scale (unit squares, a <FigureBar size="mark"/>). In the note layout it is a margin mark. */
  picture?: ReactNode;
  /** A short line under the note ("One square is one post."). */
  note?: ReactNode;
  /**
   * The note's "From" row: where the number comes from. Leave out to hide the row; pass null when it is missing, so
   * the gap shows with its mark ("Not stated").
   */
  from?: ReactNode | null;
  /** The note's "Does not show" row, on sand. Leave out to hide; null shows the gap. */
  doesNotShow?: ReactNode | null;
  /**
   * note (default, VaKeyFigure C): the number and its tag lead, the picture is a small mark beside them, and a ledger
   * says what it counts, where it comes from and what it does not show. line: the earlier layout, number and
   * sentence on one line with the picture under them. The sm size is always inline.
   */
  layout?: 'note' | 'line';
  /** lg 64 px page lead, md 44 px, sm 30 px inline. Large and medium carry the 4 px top edge. */
  size?: 'lg' | 'md' | 'sm';
  /** The full value printed under a shortened one ("₹1,23,45,67,89,012"). Filled in for number values. */
  fullValue?: ReactNode;
  /** Number values: the format follows the audience (default international). */
  audience?: NumberAudience;
  /** Number values: written before the number ("₹"). */
  prefix?: string;
  /** Which gap when there is no value (default notStated). */
  missing?: AbsenceKind;
  /** The words in the empty slot (default "Not stated in the source"). */
  missingLabel?: ReactNode;
  className?: string;
}

const MISSING_FIGURE: Record<AbsenceKind, string> = { notStated: 'Not stated in the source', notChecked: 'Not checked by us', notRecorded: 'Not recorded' };

/**
 * One number, what it counts and its status tag. One per block. By default the number never travels without its
 * note: what it counts, where it comes from and what it does not show. A long number never shrinks below its size:
 * it switches to a word (crore, billion) and prints the full value under it.
 * @board Tags, DdBadges, PtTags, DpDataDisplay, VaKeyFigure
 */
export function KeyFigure({
  value, children, tag, picture, note, from, doesNotShow, layout = 'note', size = 'md', fullValue, audience = 'international', prefix = '', missing = 'notStated', missingLabel, className,
}: KeyFigureProps) {
  const none = value === null || value === undefined;
  const fig = typeof value === 'number' ? figureInWords(value, audience, prefix) : null;
  const full = fullValue ?? fig?.full ?? null;
  const number = (
    <>
      {none ? (
        <span className="sd-keyfig__slot"><GapMark kind={missing}>{missingLabel ?? MISSING_FIGURE[missing]}</GapMark></span>
      ) : (
        <span className="sd-keyfig__value">{fig ? fig.short : value}</span>
      )}
      {full !== null && !none && <span className="sd-keyfig__full">{typeof full === 'string' ? CLAMP.fullValue(full) : full}</span>}
    </>
  );
  if (layout === 'note' && size !== 'sm') {
    const row = (label: string, v: ReactNode | null | undefined, limit?: boolean) => v === undefined ? null : (
      <div className={cx('sd-keyfig__row', limit && 'is-limit')}>
        <dt>{label}</dt>
        <dd>{v === null ? <GapMark kind="notStated" /> : v}</dd>
      </div>
    );
    return (
      <div className={cx('sd-keyfig', `sd-keyfig--${size}`, 'sd-keyfig--note', none && 'is-missing', className)}>
        <div className="sd-keyfig__lead">
          <div className="sd-keyfig__head">
            {number}
            {tag}
          </div>
          {picture && <div className="sd-keyfig__mark">{picture}</div>}
        </div>
        <dl className="sd-keyfig__ledger">
          {row(FIGURES.counts, children)}
          {row(FIGURES.from, from)}
          {row(FIGURES.doesNotShow, doesNotShow, true)}
        </dl>
        {note && <p className="sd-keyfig__note">{note}</p>}
      </div>
    );
  }
  return (
    <div className={cx('sd-keyfig', `sd-keyfig--${size}`, none && 'is-missing', className)}>
      <div className="sd-keyfig__head">
        {number}
        <span className="sd-keyfig__text">{children}</span>
      </div>
      {picture && <div className="sd-keyfig__pic">{picture}</div>}
      {(tag || note) && (
        <div className="sd-keyfig__foot">
          {tag}
          {note && <span className="sd-keyfig__note">{note}</span>}
        </div>
      )}
    </div>
  );
}

/* ---------- StatStrip ---------- */

export interface StatItem { value: ReactNode; label: ReactNode; tag?: ReactNode }

/**
 * Three or four figures that belong together. Each cell keeps its own tag. Two by two on phones.
 * @board DdBadges, DpDataDisplay
 */
export function StatStrip({ items, label, layout, className }: {
  items: StatItem[];
  label?: string;
  /** phone: two by two whatever the window width, for a phone drawn inside a wider page. */
  layout?: 'phone';
  className?: string;
}) {
  return (
    <dl className={cx('sd-stats', layout === 'phone' && 'sd-stats--phone', className)} aria-label={label}>
      {items.map((it, i) => (
        <div className="sd-stats__cell" key={i}>
          <dt className="sd-stats__label">{it.label}</dt>
          <dd className="sd-stats__value">{it.value}</dd>
          {it.tag && <dd className="sd-stats__tag">{it.tag}</dd>}
        </div>
      ))}
    </dl>
  );
}

/* ---------- BoundaryNote ---------- */

export interface BoundaryNoteProps {
  /**
   * first: "Read this first", the main limit said before the reader gets the wrong idea (peach disc, warning icon).
   * read: what was read or measured (solid edge).
   * limit: what it does not establish (sand fill, dashed rust edge; red is kept for real errors).
   */
  variant?: 'first' | 'read' | 'limit';
  title?: ReactNode;
  children: ReactNode;
  id?: string;
  className?: string;
}

const NOTE_TITLES = { first: 'Read this first', read: 'What was read', limit: 'What it does not establish' };

/** @board Tags */
export function BoundaryNote({ variant = 'first', title, children, id, className }: BoundaryNoteProps) {
  const tid = useId(undefined, 'note');
  return (
    <section id={id} className={cx('sd-note', `sd-note--${variant}`, variant === 'limit' && 'sd-on-sand', className)} aria-labelledby={tid}>
      {variant === 'first' && <span className="sd-disc"><Icon name="warning" size={20} /></span>}
      {variant === 'limit' && <Icon name="notEstablished" size={20} strokeWidth={2.2} className="sd-note__icon" />}
      <div className="sd-note__body">
        <h2 className="sd-note__title" id={tid}>{title ?? NOTE_TITLES[variant]}</h2>
        <div className="sd-note__text">{children}</div>
      </div>
    </section>
  );
}

/* ---------- FigureLabel ---------- */

export interface FigureLabelProps {
  /** The figure's kind in the source's own words: "worked out", "published", "our assumption". */
  kind?: string;
  /** How sure: High, Medium or Low (written "High sure"). */
  sure?: FigureSure;
  /** The date the figure holds for: 2026-11-12, 2026-11 or 2026. */
  asOf?: string;
  onDark?: boolean;
  className?: string;
}

/**
 * The optional three-part label a figure carries: kind · how sure · as of ("worked out · Medium sure · 2026-11-12").
 * Each part is optional; the parts given are joined into one text on one quiet line, how sure in words ("High sure").
 * Put a StatusTag before it when the figure also carries the kit's tag.
 * @board ChChallenge, TsPlan, EvLadder, EvSealed, DcFindNext
 */
export function FigureLabel({ kind, sure, asOf, onDark, className }: FigureLabelProps) {
  if (!kind && !sure && !asOf) return null;
  return <span className={cx('sd-figlabel', onDark && 'sd-figlabel--dark', className)}>{FIGURE_LABEL.line(kind, sure, asOf)}</span>;
}

/* ---------- ProvenanceLine ---------- */

export interface ProvenanceLineProps {
  repo: string;
  /** The 12-character commit the page was built from. Leave the placeholder "[COMMIT]" until a build fills it. */
  commit: string;
  /** Build date as the reader sees it, e.g. "5 Nov 2026". */
  date: string;
  /** Built with uncommitted changes. */
  dirty?: boolean;
  /** Extra items after the line: a sources link, a tag. */
  children?: ReactNode;
  /** Shorter phone form: "From <repo> at <sha>, <date>". */
  short?: boolean;
  onDark?: boolean;
  /** Draw the hairline above. */
  rule?: boolean;
  className?: string;
}

/**
 * "Generated from <repo> at commit <sha> on <date>", on every page, top and bottom.
 * @board Tags, RpFrame
 */
export function ProvenanceLine({ repo, commit, date, dirty, children, short, onDark, rule = false, className }: ProvenanceLineProps) {
  return (
    <p className={cx('sd-prov', onDark && 'sd-prov--dark', rule && 'sd-prov--rule', className)}>
      {short ? (
        <>From {repo} at <span className="sd-mono">{commit}</span>, {date}</>
      ) : (
        <>Generated from {repo} at commit <span className="sd-mono">{commit}</span> on {date}</>
      )}
      {dirty && <> (with uncommitted changes)</>}
      {children && <> · {children}</>}
    </p>
  );
}
