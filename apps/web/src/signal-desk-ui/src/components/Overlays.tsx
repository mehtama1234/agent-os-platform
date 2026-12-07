import { cloneElement, forwardRef, isValidElement, useEffect, useRef, useState } from 'react';
import type { KeyboardEvent, ReactElement, ReactNode, Ref } from 'react';
import { createPortal } from 'react-dom';
import { Icon } from '../icons';
import { cx, elementRef, isGenericLabel, useId, useIsomorphicLayoutEffect, useMergedRef } from '../utils';
import { ACCORDION } from '../content/words';
import { popoverSide, SAFE_EDGE, useEdgeSlide } from './place';
import './Overlays.css';

/* ---------- Dialog and Sheet ---------- */

export interface DialogProps {
  open: boolean;
  title: ReactNode;
  /** The question's detail: what happens, what stays. */
  children?: ReactNode;
  /** The safe answer, named by its result ("Keep it"). Comes first and takes focus. */
  keepLabel: string;
  /** The other answer, named by its result ("Remove"). */
  confirmLabel: string;
  onKeep: () => void;
  onConfirm: () => void;
  /** destructive: the confirm button is the hold red. primary: espresso. */
  tone?: 'destructive' | 'primary';
  /** Draw inside the nearest positioned box instead of over the page (previews, galleries). */
  contained?: boolean;
  /** Move focus to the safe button on open (default true). Turn off only for a static preview. */
  autoFocus?: boolean;
  className?: string;
}

const FOCUSABLE = 'a[href],button:not([disabled]),input:not([disabled]),select:not([disabled]),textarea:not([disabled]),[tabindex]:not([tabindex="-1"])';

function warnGeneric(keep: string, confirm: string) {
  for (const l of [keep, confirm]) {
    if (isGenericLabel(l)) console.warn(`signal-desk-ui: name dialog buttons by what happens ("Keep it" / "Remove"), not "${l}".`);
  }
}

let scrollLockCount = 0;
const modalStack: symbol[] = [];

interface ScopeAttrs {
  'data-theme'?: string;
  'data-contrast'?: string;
  'data-density'?: string;
  lang?: string;
  dir?: string;
}

function readScope(el: HTMLElement | null): ScopeAttrs {
  if (!el) return {};
  const attrs: ScopeAttrs = {};
  const pick = (name: keyof ScopeAttrs) => {
    const host = el.closest(`[${name}]`);
    if (host && host !== document.documentElement) {
      const val = host.getAttribute(name);
      if (val) attrs[name] = val;
    }
  };
  pick('data-theme');
  pick('data-contrast');
  pick('data-density');
  pick('lang');
  pick('dir');
  return attrs;
}

function useModal(open: boolean, onKeep: () => void, contained: boolean, autoFocus: boolean) {
  const box = useRef<HTMLDivElement>(null);
  const safe = useRef<HTMLButtonElement>(null);
  const opener = useRef<Element | null>(null);
  const modalId = useRef<symbol | null>(null);
  useEffect(() => {
    if (!open) return;
    const id = Symbol('sd-modal');
    modalId.current = id;
    modalStack.push(id);
    const locked = !contained;
    if (locked) {
      scrollLockCount += 1;
      if (scrollLockCount === 1) document.documentElement.classList.add('sd-lock');
    }
    if (autoFocus) {
      opener.current = document.activeElement;
      safe.current?.focus();
    }
    return () => {
      const idx = modalStack.lastIndexOf(id);
      if (idx >= 0) modalStack.splice(idx, 1);
      if (modalId.current === id) modalId.current = null;
      if (locked) {
        scrollLockCount = Math.max(0, scrollLockCount - 1);
        if (scrollLockCount === 0) document.documentElement.classList.remove('sd-lock');
      }
      if (autoFocus) {
        const back = opener.current as HTMLElement | null;
        if (back && typeof back.focus === 'function') back.focus();
      }
    };
  }, [open, contained, autoFocus]);
  const onKeyDown = (e: KeyboardEvent<HTMLDivElement>) => {
    if (e.key === 'Escape') {
      if (modalStack.length > 0 && modalStack[modalStack.length - 1] !== modalId.current) return;
      e.stopPropagation();
      onKeep();
      return;
    }
    if (e.key !== 'Tab' || !box.current) return;
    const items = Array.from(box.current.querySelectorAll<HTMLElement>(FOCUSABLE));
    if (!items.length) return;
    const first = items[0];
    const last = items[items.length - 1];
    if (e.shiftKey && document.activeElement === first) { e.preventDefault(); last.focus(); }
    else if (!e.shiftKey && document.activeElement === last) { e.preventDefault(); first.focus(); }
  };
  return { box, safe, onKeyDown };
}

function Confirm({ variant, open, title, children, keepLabel, confirmLabel, onKeep, onConfirm, tone = 'destructive', contained = false, autoFocus = true, className, boxRef }: DialogProps & { variant: 'dialog' | 'sheet'; boxRef: Ref<HTMLDivElement> }) {
  warnGeneric(keepLabel, confirmLabel);
  const tid = useId(undefined, variant);
  const { box, safe, onKeyDown } = useModal(open, onKeep, contained, autoFocus);
  const setBox = useMergedRef(box, boxRef);
  const anchorRef = useRef<HTMLSpanElement>(null);
  const [scope, setScope] = useState<ScopeAttrs>({});
  useEffect(() => {
    if (!open || contained) return;
    const next = readScope(anchorRef.current);
    setScope((prev) => {
      const keys: Array<keyof ScopeAttrs> = ['data-theme', 'data-contrast', 'data-density', 'lang', 'dir'];
      return keys.every((k) => prev[k] === next[k]) ? prev : next;
    });
  }, [open, contained]);
  if (!open) return null;
  const keep = <button ref={safe} type="button" className={cx('sd-btn sd-btn--secondary', variant === 'sheet' && 'sd-btn--block sd-btn--lg')} onClick={onKeep}>{keepLabel}</button>;
  const go = <button type="button" className={cx('sd-btn', tone === 'destructive' ? 'sd-btn--destructive' : 'sd-btn--primary', variant === 'sheet' && 'sd-btn--block sd-btn--lg')} onClick={onConfirm}>{confirmLabel}</button>;
  const node = (
    <div
      {...(!contained ? scope : undefined)}
      className={cx('sd-scrim', variant === 'sheet' && 'sd-scrim--sheet', contained && 'sd-scrim--contained')}
      onMouseDown={(e) => { if (e.target === e.currentTarget) onKeep(); }}
    >
      <div
        ref={setBox}
        className={cx(variant === 'sheet' ? 'sd-sheet' : 'sd-dialog', className)}
        role="dialog"
        aria-modal="true"
        aria-labelledby={`${tid}-t`}
        aria-describedby={children ? `${tid}-d` : undefined}
        onKeyDown={onKeyDown}
      >
        {variant === 'sheet' && <span className="sd-sheet__handle" aria-hidden="true" />}
        <h2 className="sd-dialog__title" id={`${tid}-t`}>{title}</h2>
        {children && <div className="sd-dialog__text" id={`${tid}-d`}>{children}</div>}
        {/* Dialog: safe choice first (left). Sheet: as drawn on the phone board, the action on top, Keep it below. */}
        <div className="sd-dialog__actions">{variant === 'sheet' ? <>{go}{keep}</> : <>{keep}{go}</>}</div>
      </div>
    </div>
  );
  if (contained || typeof document === 'undefined') return node;
  return (
    <>
      <span ref={anchorRef} hidden />
      {createPortal(node, document.body)}
    </>
  );
}

/**
 * Asks one question and names both answers on the buttons by what happens. Escape and the scrim keep things as they are.
 * The ref reaches the element with role="dialog" (null while closed).
 * @board FbDialog, DpOverlays
 */
export const Dialog = forwardRef<HTMLDivElement, DialogProps>(function Dialog(props, ref) {
  return <Confirm variant="dialog" {...props} boxRef={ref} />;
});

/**
 * The same question on a phone, rising from the bottom.
 * The ref reaches the sheet, the element with role="dialog" (null while closed).
 * @board FbDialog, PhFinding, DpOverlays
 */
export const Sheet = forwardRef<HTMLDivElement, DialogProps>(function Sheet(props, ref) {
  return <Confirm variant="sheet" {...props} boxRef={ref} />;
});

/* ---------- Tooltip ---------- */

export interface TooltipProps {
  /** The explanation. Tooltips explain; they never hold the only copy of anything. */
  content: ReactNode;
  /** One focusable element (usually an IconButton). It gets aria-describedby. */
  children: ReactElement;
  /** Keep it open (for previews). */
  forceOpen?: boolean;
  className?: string;
}

/**
 * Shows on hover and on keyboard focus; Escape hides it. It sits above the trigger, or below when there is no room
 * above, and slides along the screen edge to stay 16 px inside (DpOverlays placement rules), so it is never cut off.
 * The ref reaches the trigger (the child), alongside any ref the child already has.
 * @board FbDialog, DpOverlays
 */
export const Tooltip = forwardRef<HTMLElement, TooltipProps>(function Tooltip({ content, children, forceOpen, className }, ref) {
  const id = useId(undefined, 'tip');
  const [open, setOpen] = useState(false);
  const shown = forceOpen || open;
  const tip = useRef<HTMLSpanElement>(null);
  const [below, setBelow] = useState(false);
  useIsomorphicLayoutEffect(() => {
    const el = tip.current;
    if (!shown || !el?.parentElement || typeof window === 'undefined') return;
    const r = el.parentElement.getBoundingClientRect();
    const h = el.getBoundingClientRect().height;
    if (!h) return;
    const need = h + 10 + SAFE_EDGE;
    setBelow(popoverSide({ above: r.top, below: window.innerHeight - r.bottom, right: 0, left: 0 }, { height: need, width: Infinity }, ['above', 'below']) === 'below');
  }, [shown]);
  useEdgeSlide(tip, shown, [below]);
  const valid = isValidElement(children);
  const setTrigger = useMergedRef<HTMLElement>(valid ? elementRef<HTMLElement>(children) : undefined, ref);
  const trigger = valid
    ? cloneElement(children as ReactElement<Record<string, unknown>>, ref ? { 'aria-describedby': id, ref: setTrigger } : { 'aria-describedby': id })
    : children;
  return (
    <span
      className={cx('sd-tipwrap', className)}
      onMouseEnter={() => setOpen(true)}
      onMouseLeave={() => setOpen(false)}
      onFocus={() => setOpen(true)}
      onBlur={() => setOpen(false)}
      onKeyDown={(e) => { if (e.key === 'Escape') setOpen(false); }}
    >
      {trigger}
      <span ref={tip} className={cx('sd-tip', shown && 'is-open', below && 'is-below')} role="tooltip" id={id}>{content}</span>
    </span>
  );
});

/* ---------- Disclosure ---------- */

export interface DisclosureProps {
  summary: ReactNode;
  /** The summary once open ("Close the detail"). Defaults to the same words. */
  openSummary?: ReactNode;
  children: ReactNode;
  defaultOpen?: boolean;
  className?: string;
}

/**
 * Long detail behind one native <details> toggle.
 * @board RpFrame
 */
export function Disclosure({ summary, openSummary, children, defaultOpen, className }: DisclosureProps) {
  const [open, setOpen] = useState(!!defaultOpen);
  return (
    <details className={cx('sd-details', className)} open={defaultOpen} onToggle={(e) => setOpen((e.currentTarget as HTMLDetailsElement).open)}>
      <summary className="sd-details__summary">
        <span className="sd-disc sd-disc--sm"><Icon name={open ? 'chevronDown' : 'chevronRight'} size={16} /></span>
        {open && openSummary ? openSummary : summary}
      </summary>
      <div className="sd-details__body">{children}</div>
    </details>
  );
}

/* ---------- Accordion ---------- */

export interface AccordionItem { id: string; title: ReactNode; content: ReactNode }

export interface AccordionProps {
  items: AccordionItem[];
  /** Several answers may stay open (default). Set false to close the others when one opens. */
  multiple?: boolean;
  defaultOpen?: string[];
  headingLevel?: 2 | 3 | 4;
  /** Names the questions as a section ("Questions about reading the findings"). */
  label?: string;
  /** Say under the questions which is open ("Question 1 of 5 open"), politely to screen readers. */
  showStatus?: boolean;
  className?: string;
}

/**
 * Questions as buttons; each opens its answer in place. Several may stay open.
 * @board BlkFAQ
 */
export function Accordion({ items, multiple = true, defaultOpen = [], headingLevel = 3, label, showStatus, className }: AccordionProps) {
  const base = useId(undefined, 'acc');
  const [open, setOpen] = useState<string[]>(defaultOpen);
  const H = `h${headingLevel}` as 'h3';
  const toggle = (id: string) => {
    const isOpen = open.includes(id);
    if (isOpen) setOpen(open.filter((o) => o !== id));
    else setOpen(multiple ? [...open, id] : [id]);
  };
  const n = items.length;
  const status = open.length === 0 ? ACCORDION.allClosed : open.length === 1 ? ACCORDION.openOf(items.findIndex((it) => it.id === open[0]) + 1, n) : ACCORDION.openMany(open.length, n);
  const Wrap = label ? 'section' : 'div';
  return (
    <>
    <Wrap className={cx('sd-acc', className)} aria-label={label}>
      {items.map((it) => {
        const on = open.includes(it.id);
        return (
          <div className="sd-acc__item" key={it.id}>
            <H className="sd-acc__h">
              <button
                type="button"
                className={cx('sd-acc__q', on && 'is-on')}
                id={`${base}-${it.id}-q`}
                aria-expanded={on}
                aria-controls={`${base}-${it.id}-a`}
                onClick={() => toggle(it.id)}
              >
                <span>{it.title}</span>
                <span className="sd-acc__pm" aria-hidden="true"><Icon name={on ? 'minus' : 'plus'} size={16} /></span>
              </button>
            </H>
            <div className="sd-acc__a" id={`${base}-${it.id}-a`} role="region" aria-labelledby={`${base}-${it.id}-q`} hidden={!on}>
              {it.content}
            </div>
          </div>
        );
      })}
    </Wrap>
    {showStatus && <p className="sd-acc__status" aria-live="polite">{status}</p>}
    </>
  );
}

/**
 * The question row in each of its states (BlkFAQ): default, hover, keyboard focus and open, drawn side by side for a
 * page that documents the accordion. The buttons do nothing.
 * @board BlkFAQ
 */
export function AccordionStates({ question, label = ACCORDION.statesLabel, className }: { question: string; label?: string; className?: string }) {
  return (
    <div className={cx('sd-acc-states', className)} role="group" aria-label={label}>
      {(['default', 'hover', 'focus', 'open'] as const).map((k) => (
        <div key={k} className="sd-acc-states__one">
          <button type="button" className={cx('sd-acc__q', 'sd-acc-states__q', k === 'open' && 'is-on')} data-force={k === 'hover' || k === 'focus' ? k : undefined} aria-expanded={k === 'open'} tabIndex={-1}>
            {question}<span className="sd-acc__pm" aria-hidden="true"><Icon name={k === 'open' ? 'minus' : 'plus'} size={16} /></span>
          </button>
          <span className="sd-acc-states__w">{ACCORDION.states[k]}</span>
        </div>
      ))}
    </div>
  );
}
