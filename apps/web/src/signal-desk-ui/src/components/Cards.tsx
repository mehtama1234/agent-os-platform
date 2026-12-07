import { createElement, forwardRef, useRef, useState } from 'react';
import type { HTMLAttributes, ReactNode } from 'react';
import { Icon } from '../icons';
import type { IconName } from '../icons';
import { cx, useId, useIsomorphicLayoutEffect } from '../utils';
import { CLAMP, FIGURES } from '../content/words';
import type { AbsenceKind } from '../content/words';
import { FigureBar, GapMark } from './Status';
import type { FigureBarProps } from './Status';
import './Cards.css';

type Level = 2 | 3 | 4;

function Selected() {
  return <span className="sd-card__selected"><Icon name="check" size={16} />Selected</span>;
}

/* ---------- Card ---------- */

export interface CardProps extends Omit<HTMLAttributes<HTMLElement>, 'title'> {
  title: ReactNode;
  children?: ReactNode;
  /** The whole card is the link; the title is its accessible name. */
  href?: string;
  /** The visible cue at the bottom ("See the papers"). Part of the card link, not a second target. */
  cta?: ReactNode;
  selected?: boolean;
  headingLevel?: Level;
  /** A numbered ring before the title (pitch advantage cards). */
  number?: number;
  /** One dark ring icon. */
  icon?: IconName;
  /** Chips naming what sits under the card; they are not status tags. */
  chips?: string[];
  /** A short line on the card's state, e.g. "On your shortlist" (MiStates). */
  note?: ReactNode;
  /** A small line above the title naming the area ("Energy and power", DkComponents). */
  kicker?: ReactNode;
  /** The drawn look (DkComponents): tighter, with the title wrapped on the words, not balanced. */
  drawn?: boolean;
}

/**
 * One idea and at most one link. Pitch cards add a numbered ring, a dark ring icon and chips naming what sits under
 * the card; a selected card reads "In view" and its detail opens below the row.
 * The ref reaches the card's <article>.
 * @board DdCards, PtCards, MiStates, DkComponents
 */
export const Card = forwardRef<HTMLElement, CardProps>(function Card({ title, children, href, cta, selected, headingLevel = 2, number, icon, chips, note, kicker, drawn, className, ...rest }, ref) {
  return (
    <article ref={ref} className={cx('sd-card', href && 'sd-card--link', selected && 'is-selected', drawn && 'sd-card--drawn', className)} {...rest}>
      {selected && <Selected />}
      {(number !== undefined || icon) && <div className="sd-card__marks" aria-hidden="true">{number !== undefined && <span className="sd-card__num">{number}</span>}{icon && <span className="sd-card__icon"><Icon name={icon} size={20} /></span>}</div>}
      {kicker && <p className="sd-card__kicker">{kicker}</p>}
      {createElement(
        `h${headingLevel}`,
        { className: 'sd-card__title' },
        href ? <a className="sd-card__link" href={href} aria-current={selected ? 'true' : undefined}>{title}</a> : title,
      )}
      {children && <div className="sd-card__body">{children}</div>}
      {chips && chips.length > 0 && <ul className="sd-card__chips" aria-label="What sits under it">{chips.map((c) => <li key={c} className="sd-card__chip">{c}</li>)}</ul>}
      {note && <p className="sd-card__note" role="status">{note}</p>}
      {cta && <span className="sd-card__cta" aria-hidden="true">{cta}</span>}
    </article>
  );
});

/* ---------- FindingCard ---------- */

export interface FindingCardProps extends Omit<HTMLAttributes<HTMLElement>, 'title'> {
  area: ReactNode;
  /** Icon in the peach disc beside the area. */
  icon?: ReactNode;
  /** Clamped at 3 lines; a long string title gets a "Full title" control that opens it in place. */
  title: ReactNode;
  /** One small data mark drawn to scale, e.g. <ScaledBars size="sm" …/>. */
  mark?: ReactNode;
  tag: ReactNode;
  href: string;
  /** The "Open the finding" cue on the compact card; null leaves it out (the title is still the link). */
  cta?: ReactNode | null;
  selected?: boolean;
  headingLevel?: Level;
  /**
   * The provenance slots. Leave a slot out to hide it; pass null when it is missing, so the gap shows with its mark
   * and word. A missing source reads "No source yet": readers never see such a card (it renders nothing for them),
   * editors see it held. A long source link goes in as <CutLink/>.
   */
  source?: ReactNode | null;
  /** Missing: "Not checked" by default. */
  date?: ReactNode | null;
  /** Missing: "Not recorded" by default. */
  owner?: ReactNode | null;
  /** Which gap a missing date or owner is, when it is not the default. */
  gaps?: { date?: AbsenceKind; owner?: AbsenceKind };
  /** Who is looking. Readers never see a finding with no source yet (RULES 2). Default reader. */
  viewer?: 'reader' | 'editor';
  /**
   * figure (default, VaCard B): the big figure leads with its bar to scale and its tag, then the title, then a sand
   * "Does not establish" footer. compact (VaCard A): the text-only card for long lists and search results, with the
   * small mark and the "Open the finding" cue.
   */
  variant?: 'figure' | 'compact';
  /** The lead figure ("97.4%"). Left out or null on the figure card: the slot reads "No measured figure", so cards line up. */
  figure?: ReactNode | null;
  /** What the figure measures ("peak measured efficiency at 28 V input"). */
  measures?: ReactNode;
  /** The figure drawn to scale: a 0 to 100% bar by default. Without it the figure card draws `mark`, if given. */
  scale?: Omit<FigureBarProps, 'size'>;
  /** The sand footer: what the finding does not establish. */
  doesNotEstablish?: ReactNode;
  /** The finding's number, after the area ("Energy and power · finding 1"). */
  number?: number;
  /**
   * The title already holds the figure, so the card leads with what it measures instead of repeating the number.
   * Worked out from a string title and figure when left out.
   */
  figureInTitle?: boolean;
  /** One line under the title on the compact card ("It tested one part, not the system."). */
  line?: ReactNode;
}

/** Titles longer than this many characters may pass 3 lines, so they get the "Full title" control. */
const CLAMP_FROM = 80;

/**
 * Area, headline, one small mark to scale, status tag and the link to the finding. The whole card is the link. The
 * title clamps at 3 lines with "Full title" one step away; links in it break at any letter, never off the card.
 * Source, date and owner slots keep their labels and show the gap mark when missing, so cards keep their height.
 * The default figure card leads with the figure drawn to scale; long lists use variant="compact".
 * @board DdCards, VaCard
 */
export function FindingCard({
  area, icon, title, mark, tag, href, cta = 'Open the finding', selected, headingLevel = 2, source, date, owner, gaps, viewer = 'reader',
  variant = 'figure', figure, measures, scale, doesNotEstablish, number, figureInTitle, line, className, ...rest
}: FindingCardProps) {
  const [open, setOpen] = useState(false);
  const [fits, setFits] = useState(false);
  const titleRef = useRef<HTMLHeadingElement>(null);
  const tid = useId(undefined, 'fcard');
  const long = typeof title === 'string' && title.length > CLAMP_FROM;
  // In a real layout, a long title that still fits in 3 lines needs no control; without layout (tests) keep it.
  useIsomorphicLayoutEffect(() => {
    const el = titleRef.current;
    if (!long || open || !el || !el.clientHeight) return;
    setFits(el.scrollHeight <= el.clientHeight + 1);
  }, [long, open, title]);
  if (source === null && viewer === 'reader') return null;
  const slots = source !== undefined || date !== undefined || owner !== undefined;
  const slot = (label: string, v: ReactNode | null | undefined, gap: AbsenceKind | 'noSource') => v === undefined ? null : (
    <span className="sd-card__slot"><span className="sd-card__slotlabel">{label}:</span> {v === null ? <GapMark kind={gap} /> : v}</span>
  );
  const heading = createElement(
    `h${headingLevel}`,
    { className: cx('sd-card__title', long && !open && 'is-clamped'), ref: titleRef, id: tid },
    <a className="sd-card__link" href={href} aria-current={selected ? 'true' : undefined}>{title}</a>,
  );
  const full = long && !fits && (
    <button type="button" className="sd-card__full sd-card__raise" aria-expanded={open} aria-controls={tid} onClick={() => setOpen(!open)}>
      {open ? CLAMP.closeFullTitle : CLAMP.fullTitle}
    </button>
  );
  const slotRow = slots && (
    <p className="sd-card__slots">
      {slot(CLAMP.source, source, 'noSource')}
      {slot(CLAMP.testDate, date, gaps?.date ?? 'notChecked')}
      {slot(CLAMP.owner, owner, gaps?.owner ?? 'notRecorded')}
    </p>
  );
  const top = (
    <div className="sd-card__top">
      <span className="sd-card__area">
        {icon && <span className="sd-disc sd-disc--md">{icon}</span>}
        <span className="sd-label">{area}{number !== undefined && <> · {FIGURES.findingN(number)}</>}</span>
      </span>
      {selected && <Selected />}
    </div>
  );
  const classes = cx('sd-card', 'sd-card--link', 'sd-card--finding', variant === 'figure' && 'sd-card--figure', selected && 'is-selected', source === null && 'is-held', className);
  if (variant === 'figure') {
    const none = figure === null || figure === undefined;
    const inTitle = !none && (figureInTitle ?? (typeof title === 'string' && typeof figure === 'string' && title.includes(figure)));
    return (
      <article className={classes} {...rest}>
        {top}
        {none ? (
          <span className="sd-card__nofig"><GapMark kind="notStated">{FIGURES.noFigure}</GapMark></span>
        ) : inTitle ? null : (
          <span className="sd-card__fig">{figure}</span>
        )}
        {measures && <span className={cx('sd-card__measures', inTitle && 'is-lead')}>{measures}</span>}
        {scale ? <FigureBar size="card" {...scale} /> : mark && <div className="sd-card__mark">{mark}</div>}
        <div className="sd-card__tag">{tag}</div>
        {heading}
        {full}
        {slotRow}
        {doesNotEstablish && (
          <p className="sd-card__limit"><span className="sd-card__limitlabel">{FIGURES.doesNotEstablish}</span>{doesNotEstablish}</p>
        )}
      </article>
    );
  }
  return (
    <article className={classes} {...rest}>
      {top}
      {heading}
      {full}
      {line && <p className="sd-card__line">{line}</p>}
      {mark && <div className="sd-card__mark">{mark}</div>}
      <div className="sd-card__tag">{tag}</div>
      {slotRow}
      {cta !== null && <span className="sd-card__cta" aria-hidden="true">{cta}<Icon name="arrowRight" size={16} /></span>}
    </article>
  );
}

/* ---------- ListRow ---------- */

export interface ListRowProps extends Omit<HTMLAttributes<HTMLDivElement>, 'title'> {
  icon?: ReactNode;
  title: ReactNode;
  href: string;
  meta?: ReactNode;
  /** The one action on the right (an IconButton). The name is the link; the two targets never overlap. */
  action?: ReactNode;
  /** The page this row leads to is showing. */
  current?: boolean;
}

/** @board DdCards */
export function ListRow({ icon, title, href, meta, action, current, className, ...rest }: ListRowProps) {
  return (
    <div className={cx('sd-row', current && 'is-selected', className)} {...rest}>
      {current && <Icon name="check" size={16} className="sd-row__tick" />}
      {icon && <span className="sd-disc sd-disc--md">{icon}</span>}
      <span className="sd-row__text">
        <a className="sd-row__title" href={href} aria-current={current ? 'page' : undefined}>{title}</a>
        {meta && <span className="sd-row__meta">{meta}</span>}
      </span>
      {action}
    </div>
  );
}

/**
 * Rows stack with an 8 px gap, not a shared border, so each keeps its own hover and selected outline.
 * @board DdCards
 */
export function ListRows({ children, label, className }: { children: ReactNode; label?: string; className?: string }) {
  return <div className={cx('sd-rows', className)} role="list" aria-label={label}>{wrapItems(children)}</div>;
}

function wrapItems(children: ReactNode) {
  return (Array.isArray(children) ? children : [children]).map((c, i) => <div role="listitem" key={i}>{c}</div>);
}
