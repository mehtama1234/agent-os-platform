import { forwardRef } from 'react';
import type { AnchorHTMLAttributes, ButtonHTMLAttributes, ReactNode, Ref } from 'react';
import { Icon } from '../icons';
import { cx } from '../utils';
import { FOUNDATIONS } from '../content/foundations-words';
import './Button.css';

export type ButtonVariant = 'primary' | 'secondary' | 'quiet' | 'destructive';
export type ButtonSize = 'sm' | 'md' | 'lg';

interface CommonProps {
  variant?: ButtonVariant;
  size?: ButtonSize;
  /** Icon before the label (any node, usually <Icon/>). */
  icon?: ReactNode;
  /** Icon after the label. */
  iconEnd?: ReactNode;
  /** Working: shows a spinner and sets aria-busy. Change the label to say what is happening ("Saving…"). */
  busy?: boolean;
  /** Stretch to the width of the container (phone sheets, menus). */
  block?: boolean;
  children: ReactNode;
}

export type ButtonProps = CommonProps & ButtonHTMLAttributes<HTMLButtonElement> & { href?: undefined };
export type ButtonLinkProps = CommonProps & AnchorHTMLAttributes<HTMLAnchorElement> & { href: string; disabled?: boolean };

/**
 * One primary action per view. Secondary for other choices. Quiet for low-stakes links. Destructive only where something is removed.
 * @board Main, PtButtons, DkComponents, MiStates
 */
export const Button = forwardRef<HTMLButtonElement | HTMLAnchorElement, ButtonProps | ButtonLinkProps>(function Button(props, ref) {
  const { variant = 'primary', size = 'md', icon, iconEnd, busy = false, block = false, className, children, ...rest } = props;
  const classes = cx('sd-btn', `sd-btn--${variant}`, size !== 'md' && `sd-btn--${size}`, block && 'sd-btn--block', className);
  const inner = (
    <>
      {busy ? <Icon name="spinner" /> : icon}
      <span className="sd-btn__label">{children}</span>
      {iconEnd}
    </>
  );
  if ('href' in rest && typeof rest.href === 'string') {
    const { disabled, href, ...anchor } = rest as ButtonLinkProps;
    if (disabled) {
      return (
        <span className={cx(classes, 'is-disabled')} aria-disabled="true" ref={ref as never}>
          {inner}
        </span>
      );
    }
    return (
      <a className={classes} href={href} ref={ref as Ref<HTMLAnchorElement>} {...anchor}>
        {inner}
      </a>
    );
  }
  const { type = 'button', ...button } = rest as ButtonProps;
  return (
    <button className={classes} type={type} aria-busy={busy || undefined} ref={ref as Ref<HTMLButtonElement>} {...button}>
      {inner}
    </button>
  );
});

/**
 * A row of buttons for one view. It wraps rather than overflowing: on a 320 px phone three buttons fit, each label
 * wrapping to two lines if it must. Put the main action first.
 * @board DpButtonGroup
 */
export function ButtonRow({ label, children, className }: { label?: string; children: ReactNode; className?: string }) {
  return <div className={cx('sd-btnrow', className)} role={label ? 'group' : undefined} aria-label={label}>{children}</div>;
}

export interface ButtonStatesRow {
  /** The row's name ("Primary", "Text link"). */
  label: string;
  variant: ButtonVariant;
  /** The button's words in every state but disabled and working. */
  text: ReactNode;
  /** A link instead of a button (text links): it has no working state. */
  href?: string;
  /** After the label in every state but disabled ("→"). */
  iconEnd?: ReactNode;
  /** The words while disabled; the text without iconEnd by default. */
  disabledText?: ReactNode;
  /** The words while working ("Opening…"). Leave out for a link, and say why in busyNote. */
  busy?: ReactNode;
  /** Shown in the working column when there is no working state. */
  busyNote?: ReactNode;
  /** Runs when the default button is pressed (a board's "try it"). */
  onPress?: () => void;
}

/**
 * Each button kind in each state, one row per kind: default, hover, pressed, keyboard focus (forced with data-force),
 * disabled and working, under a row of column heads. For a page that documents them (PtButtons, Main).
 * @board PtButtons, DkComponents
 */
export function ButtonStates({ rows, label = FOUNDATIONS.buttonStatesLabel, fill, className }: { rows: ButtonStatesRow[]; label?: string; /** Equal columns, each button as wide as its column (PtButtons). */ fill?: boolean; className?: string }) {
  const W = FOUNDATIONS.buttonStates;
  const forced = [undefined, 'hover', 'active', 'focus'] as const;
  return (
    <div className={cx('sd-bstates', fill && 'sd-bstates--fill', className)} role="group" aria-label={label}>
      <div className="sd-bstates__head" aria-hidden="true"><span />{Object.values(W).map((w) => <span key={w}>{w}</span>)}</div>
      {rows.map((r) => (
        <div key={r.label} className="sd-bstates__row">
          <span className="sd-bstates__name">{r.label}</span>
          {forced.map((f) => (
            <span key={f || 'default'} className="sd-bstates__one">
              <span className="sd-bstates__st" aria-hidden="true">{W[f || 'default']}</span>
              {r.href
                ? <Button variant={r.variant} href={r.href} iconEnd={r.iconEnd} data-force={f} tabIndex={f ? -1 : undefined}>{r.text}</Button>
                : <Button variant={r.variant} iconEnd={r.iconEnd} data-force={f} tabIndex={f ? -1 : undefined} onClick={f ? undefined : r.onPress}>{r.text}</Button>}
            </span>
          ))}
          <span className="sd-bstates__one">
            <span className="sd-bstates__st" aria-hidden="true">{W.disabled}</span>
            {r.href ? <Button variant={r.variant} href={r.href} disabled>{r.disabledText ?? r.text}</Button> : <Button variant={r.variant} disabled>{r.disabledText ?? r.text}</Button>}
          </span>
          <span className="sd-bstates__one">
            <span className="sd-bstates__st" aria-hidden="true">{W.busy}</span>
            {r.busy && !r.href ? <Button variant={r.variant} busy>{r.busy}</Button> : <span className="sd-bstates__why">{r.busyNote}</span>}
          </span>
        </div>
      ))}
    </div>
  );
}
