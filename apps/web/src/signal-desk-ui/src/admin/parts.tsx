import { useEffect, useRef } from 'react';
import type { KeyboardEvent, ReactNode } from 'react';
import { createPortal } from 'react-dom';
import { Button } from '../components/Button';
import { StatusTag } from '../components/Status';
import { Icon } from '../icons';
import { ADMIN, ROTATION_GRACE } from '../content/words';
import type { RotationGrace } from '../content/words';
import { cx, useId } from '../utils';
import './admin.css';

/* ---------- Masked values ---------- */

/** "sk_example_" + "••••" + "W7kq": a prefix, a fixed four dots and the last 4 characters, never hinting at length. */
export function maskKey(prefix: string, last4: string): string {
  return `${prefix}${ADMIN.keyDots}${last4.slice(-4)}`;
}

/** Secrets in log or message text become one fixed [REDACTED] block, whatever their length. */
export function redactSecrets(text: string): string {
  return text
    .replace(/\b(sk|whsec|pk|tok)_[A-Za-z0-9_]{6,}/g, ADMIN.redacted)
    .replace(/\b(token|key|password|secret|signature)(\s*[=:]\s*)(?!\[REDACTED\])[^\s,;]+/gi, `$1$2${ADMIN.redacted}`);
}

export interface MaskedKeyProps {
  /** The visible prefix, such as "sk_example_" or "whsec_example_". */
  prefix: string;
  /** The last 4 characters. Only these are ever kept on the page. */
  last4: string;
  className?: string;
}

/**
 * A key a person must recognise: prefix, a fixed four dots, the last 4 characters. Read aloud as "Key ending in W 7 k q".
 * @board AdKeys, AdWebhooks
 */
export function MaskedKey({ prefix, last4, className }: MaskedKeyProps) {
  return (
    <code className={cx('sd-mkey', className)}>
      <span aria-hidden="true">{`${prefix}${ADMIN.keyDots}${last4.slice(-4)}`}</span>
      <span className="sd-vh">{ADMIN.maskedKey(last4.slice(-4))}</span>
    </code>
  );
}

/* ---------- Policy values: agreed or our proposal ---------- */

export interface PolicyMarkProps {
  /** The date it was agreed ("12 Oct 2026"). Leave out while it is still under discussion. */
  agreed?: string;
  className?: string;
}

/**
 * An agreed policy value shows "Agreed <date>" with a solid end; one still under discussion shows the Our proposal tag.
 * "Agreed" is a note, not a sixth status tag.
 * @board AdRetention, AiUsage
 */
export function PolicyMark({ agreed, className }: PolicyMarkProps) {
  if (!agreed) return <StatusTag kind="proposal" className={className} />;
  return <span className={cx('sd-agreed', className)}>{ADMIN.agreed(agreed)}</span>;
}

/* ---------- Reason picker ---------- */

export interface ReasonPickerProps {
  label: string;
  reasons: readonly string[];
  value: string;
  onChange: (v: string) => void;
  /** Show the "pick a reason first" error. */
  error?: boolean;
  /** The label while the error shows (default ADMIN.reasonFirst). */
  errorLabel?: string;
  id?: string;
}

/**
 * A short reason list for changes that must be explained (raising a limit, overriding a hold, removing access).
 * The reason goes to the audit log.
 * @board AiUsage, AiGuardrail, AdUsers
 */
export function ReasonPicker({ label, reasons, value, onChange, error, errorLabel = ADMIN.reasonFirst, id }: ReasonPickerProps) {
  const fid = useId(id, 'reason');
  return (
    <div className={cx('sd-reason', error && 'is-error')}>
      <label htmlFor={fid} className="sd-reason__label">{error ? errorLabel : label}</label>
      <select id={fid} className="sd-reason__select" value={value} onChange={(e) => onChange(e.target.value)} aria-invalid={error || undefined}>
        <option value="">{ADMIN.pickReason}</option>
        {reasons.map((r) => <option key={r} value={r}>{r}</option>)}
      </select>
    </div>
  );
}

/* ---------- Modal (forms and the shown-once key) ---------- */

const FOCUSABLE = 'a[href],button:not([disabled]),input:not([disabled]),select:not([disabled]),textarea:not([disabled]),[tabindex]:not([tabindex="-1"])';

export interface AdminModalProps {
  open: boolean;
  title: ReactNode;
  children: ReactNode;
  /** Escape and the scrim call this. Leave out when the modal must not close until a step is done. */
  onClose?: () => void;
  /** Render as a form; Enter submits. */
  onSubmit?: () => void;
  contained?: boolean;
  className?: string;
}

/** A focus-trapping modal for forms. Not exported from the package: components use it for invite, create and reveal. */
export function AdminModal({ open, title, children, onClose, onSubmit, contained, className }: AdminModalProps) {
  const box = useRef<HTMLDivElement & HTMLFormElement>(null);
  const tid = useId(undefined, 'modal');
  useEffect(() => {
    if (!open) return;
    const back = document.activeElement as HTMLElement | null;
    const first = box.current?.querySelector<HTMLElement>('[data-autofocus]') ?? box.current?.querySelector<HTMLElement>(FOCUSABLE);
    first?.focus();
    return () => { if (back && typeof back.focus === 'function' && document.contains(back)) back.focus(); };
  }, [open]);
  if (!open) return null;
  const onKeyDown = (e: KeyboardEvent) => {
    if (e.key === 'Escape') { e.stopPropagation(); onClose?.(); return; }
    if (e.key !== 'Tab' || !box.current) return;
    const items = Array.from(box.current.querySelectorAll<HTMLElement>(FOCUSABLE));
    if (!items.length) return;
    const first = items[0];
    const last = items[items.length - 1];
    if (e.shiftKey && document.activeElement === first) { e.preventDefault(); last.focus(); }
    else if (!e.shiftKey && document.activeElement === last) { e.preventDefault(); first.focus(); }
  };
  const inner = (
    <>
      <h2 className="sd-dialog__title" id={`${tid}-t`}>{title}</h2>
      {children}
    </>
  );
  const props = { ref: box, className: cx('sd-dialog sd-amodal', className), role: 'dialog', 'aria-modal': true, 'aria-labelledby': `${tid}-t`, onKeyDown };
  const node = (
    <div className={cx('sd-scrim', contained && 'sd-scrim--contained')} onMouseDown={(e) => { if (e.target === e.currentTarget) onClose?.(); }}>
      {onSubmit
        ? <form {...props} noValidate onSubmit={(e) => { e.preventDefault(); onSubmit(); }}>{inner}</form>
        : <div {...props}>{inner}</div>}
    </div>
  );
  return contained || typeof document === 'undefined' ? node : createPortal(node, document.body);
}

/* ---------- Shown-once secret ---------- */

export interface RevealOnceProps {
  open: boolean;
  title?: string;
  /** What the key is for, its scope and end date. */
  body: ReactNode;
  prefix: string;
  last4: string;
  /** Copy the full value. The kit never holds a real secret, so the app passes its own copy action. */
  onCopy: () => void;
  copied?: boolean;
  stored: boolean;
  onStoredChange: (v: boolean) => void;
  onDone: () => void;
  contained?: boolean;
}

/**
 * The new key, shown once. Escape and the scrim do nothing; it closes only after "I've put it somewhere safe" is ticked.
 * @board AdKeys, AdWebhooks
 */
export function RevealOnce({ open, title = ADMIN.shownOnce, body, prefix, last4, onCopy, copied, stored, onStoredChange, onDone, contained }: RevealOnceProps) {
  const cid = useId(undefined, 'stored');
  return (
    <AdminModal open={open} title={title} contained={contained}>
      <div className="sd-dialog__text">{body}</div>
      <div className="sd-once__key">
        <MaskedKey prefix={prefix} last4={last4} />
        <Button variant="secondary" size="sm" icon={<Icon name="copy" />} onClick={onCopy} data-autofocus="">{copied ? ADMIN.copied : ADMIN.copyKey}</Button>
      </div>
      <p className="sd-admin__note">This kit never shows a real key. In the product, the full key sits in this box, once.</p>
      <div className="sd-check">
        <input id={cid} type="checkbox" className="sd-check__box" checked={stored} onChange={(e) => onStoredChange(e.target.checked)} />
        <label htmlFor={cid} className="sd-check__label">{ADMIN.storedTick}</label>
      </div>
      {!stored && <p className="sd-admin__note" id={`${cid}-why`}>{ADMIN.notStoredYet}</p>}
      <div className="sd-dialog__actions">
        <Button variant="primary" disabled={!stored} aria-describedby={stored ? undefined : `${cid}-why`} onClick={onDone}>{ADMIN.hideKey}</Button>
      </div>
    </AdminModal>
  );
}

/** Lines in plain words, shown inside a confirm dialog. */
export function DialogLines({ lines }: { lines: ReactNode[] }) {
  return <ul className="sd-admin__lines">{lines.map((l, i) => <li key={i}>{l}</li>)}</ul>;
}

/** The grace choice for rotating a key or a signing secret: 1 hour, 24 hours or 7 days. */
export function GraceChoice({ value, onChange, name }: { value: RotationGrace; onChange: (g: RotationGrace) => void; name: string }) {
  const id = useId(undefined, 'grace');
  return (
    <fieldset className="sd-grace">
      <legend className="sd-admin__lab">{ADMIN.graceLegend}</legend>
      {ROTATION_GRACE.map((g) => (
        <div key={g.value} className="sd-check">
          <input type="radio" className="sd-check__box sd-radio" id={`${id}-${g.value}`} name={name} checked={value === g.value} onChange={() => onChange(g.value)} />
          <label className="sd-check__label" htmlFor={`${id}-${g.value}`}>{g.label}</label>
        </div>
      ))}
    </fieldset>
  );
}
