import { forwardRef, useEffect, useRef } from 'react';
import { FieldLevel } from '../shared/field';
import type { InputHTMLAttributes, ReactNode, SelectHTMLAttributes, TextareaHTMLAttributes } from 'react';
import { Icon } from '../icons';
import { cx, useId, useMergedRef } from '../utils';
import './Forms.css';

/* ---------- FormRow ---------- */

export interface FormRowProps {
  label: ReactNode;
  /** The id of the control the label names. */
  htmlFor: string;
  /** What to type. Always visible, under the label's control. */
  hint?: ReactNode;
  hintId?: string;
  /** What went wrong and how to fix it. Shown next to the field. */
  error?: ReactNode;
  errorId?: string;
  /** A confirmation shown in place of the hint ("Found in the source list…"). */
  confirm?: ReactNode;
  children: ReactNode;
  className?: string;
}

/**
 * Label above, control, then help or error text. The label never disappears.
 * @board Fields, A11yForms
 */
export function FormRow({ label, htmlFor, hint, hintId, error, errorId, confirm, children, className }: FormRowProps) {
  return (
    <div className={cx('sd-field', className)}>
      <label className="sd-field__label" htmlFor={htmlFor}>{label}</label>
      <FieldLevel>{children}</FieldLevel>
      {error ? (
        <p className="sd-field__error" id={errorId}><Icon name="alert" size={16} />{error}</p>
      ) : confirm ? (
        <p className="sd-field__confirm" id={hintId}><Icon name="check" size={16} />{confirm}</p>
      ) : hint ? (
        <p className="sd-field__hint" id={hintId}>{hint}</p>
      ) : null}
    </div>
  );
}

function describedBy(hint: unknown, hintId: string, error: unknown, errorId: string, confirm?: unknown): string | undefined {
  if (error) return errorId;
  if (hint || confirm) return hintId;
  return undefined;
}

/* ---------- TextField ---------- */

export interface TextFieldProps extends Omit<InputHTMLAttributes<HTMLInputElement>, 'size'> {
  label: ReactNode;
  hint?: ReactNode;
  error?: ReactNode;
  confirm?: ReactNode;
  /** Shows a search icon inside the box. */
  searchIcon?: boolean;
}

/** @board Fields, PtButtons, DkComponents, A11yForms, MiStates */
export const TextField = forwardRef<HTMLInputElement, TextFieldProps>(function TextField(
  { label, hint, error, confirm, id, className, searchIcon, type = 'text', ...rest },
  ref,
) {
  const fid = useId(id, 'field');
  const hid = `${fid}-hint`;
  const eid = `${fid}-error`;
  const input = (
    <input
      ref={ref}
      id={fid}
      type={type}
      className={cx('sd-input', error ? 'is-invalid' : undefined, searchIcon && 'sd-input--search', className)}
      aria-invalid={error ? true : undefined}
      aria-describedby={describedBy(hint, hid, error, eid, confirm)}
      {...rest}
    />
  );
  return (
    <FormRow label={label} htmlFor={fid} hint={hint} hintId={hid} error={error} errorId={eid} confirm={confirm}>
      {searchIcon ? <span className="sd-input-wrap"><Icon name="search" />{input}</span> : input}
    </FormRow>
  );
});

/* ---------- TextArea ---------- */

export interface TextAreaProps extends TextareaHTMLAttributes<HTMLTextAreaElement> {
  label: ReactNode;
  hint?: ReactNode;
  error?: ReactNode;
}

/** @board Fields */
export const TextArea = forwardRef<HTMLTextAreaElement, TextAreaProps>(function TextArea(
  { label, hint, error, id, className, rows = 3, ...rest },
  ref,
) {
  const fid = useId(id, 'area');
  const hid = `${fid}-hint`;
  const eid = `${fid}-error`;
  return (
    <FormRow label={label} htmlFor={fid} hint={hint} hintId={hid} error={error} errorId={eid}>
      <textarea
        ref={ref}
        id={fid}
        rows={rows}
        className={cx('sd-input', 'sd-textarea', error ? 'is-invalid' : undefined, className)}
        aria-invalid={error ? true : undefined}
        aria-describedby={describedBy(hint, hid, error, eid)}
        {...rest}
      />
    </FormRow>
  );
});

/* ---------- Select ---------- */

export interface SelectOption { value: string; label: string; disabled?: boolean }

export interface SelectProps extends SelectHTMLAttributes<HTMLSelectElement> {
  label: ReactNode;
  options: SelectOption[];
  hint?: ReactNode;
  error?: ReactNode;
}

/** @board Fields, A11yForms */
export const Select = forwardRef<HTMLSelectElement, SelectProps>(function Select(
  { label, options, hint, error, id, className, ...rest },
  ref,
) {
  const fid = useId(id, 'select');
  const hid = `${fid}-hint`;
  const eid = `${fid}-error`;
  return (
    <FormRow label={label} htmlFor={fid} hint={hint} hintId={hid} error={error} errorId={eid}>
      <span className="sd-select-wrap">
        <select
          ref={ref}
          id={fid}
          className={cx('sd-input', 'sd-select', error ? 'is-invalid' : undefined, className)}
          aria-invalid={error ? true : undefined}
          aria-describedby={describedBy(hint, hid, error, eid)}
          {...rest}
        >
          {options.map((o) => (
            <option key={o.value} value={o.value} disabled={o.disabled}>{o.label}</option>
          ))}
        </select>
        <Icon name="chevronDown" />
      </span>
    </FormRow>
  );
});

/* ---------- Checkbox, Switch, Radio ---------- */

export interface CheckProps extends Omit<InputHTMLAttributes<HTMLInputElement>, 'type'> {
  label: ReactNode;
  hint?: ReactNode;
}

export interface CheckboxProps extends CheckProps {
  /** Some, not all, of the items below it are on: drawn as a bar, read out as "mixed". */
  mixed?: boolean;
  /** What went wrong and how to fix it. Draws the red double edge and the message under the label. */
  error?: ReactNode;
}

/**
 * A checkbox drawn by the kit on the real input: off, on, mixed, focus, disabled and error, at a 44 px touch area.
 * Drawn as decided on DqCheckbox.
 * @board Fields
 */
export const Checkbox = forwardRef<HTMLInputElement, CheckboxProps>(function Checkbox({ label, hint, error, mixed, id, className, ...rest }, ref) {
  const fid = useId(id, 'check');
  const own = useRef<HTMLInputElement | null>(null);
  useEffect(() => { if (own.current) own.current.indeterminate = !!mixed; }, [mixed]);
  const setRef = useMergedRef(own, ref);
  const described = [hint ? `${fid}-hint` : '', error ? `${fid}-error` : ''].filter(Boolean).join(' ') || undefined;
  return (
    <div className={cx('sd-check', className)}>
      <input ref={setRef} id={fid} type="checkbox" className="sd-check__box" aria-describedby={described} aria-invalid={error ? true : undefined} {...rest} />
      <label htmlFor={fid} className="sd-check__label">{label}</label>
      {hint && <p className="sd-field__hint sd-check__hint" id={`${fid}-hint`}>{hint}</p>}
      {error && <p className="sd-field__error sd-check__hint" id={`${fid}-error`}><Icon name="alert" size={16} />{error}</p>}
    </div>
  );
});

/**
 * An on/off setting that applies at once. A checkbox with role="switch", drawn as a track.
 * @board Fields, MiStates
 */
export const Switch = forwardRef<HTMLInputElement, CheckProps>(function Switch({ label, hint, id, className, ...rest }, ref) {
  const fid = useId(id, 'switch');
  return (
    <div className={cx('sd-check', 'sd-switch', className)}>
      <input ref={ref} id={fid} type="checkbox" role="switch" className="sd-switch__track" aria-describedby={hint ? `${fid}-hint` : undefined} {...rest} />
      <label htmlFor={fid} className="sd-check__label">{label}</label>
      {hint && <p className="sd-field__hint sd-check__hint" id={`${fid}-hint`}>{hint}</p>}
    </div>
  );
});

export interface RadioProps extends Omit<InputHTMLAttributes<HTMLInputElement>, 'type'> {
  label: ReactNode;
}

/**
 * A radio drawn by the kit on the real input (round in every theme). Arrow keys move within its group.
 * Drawn as decided on DqCheckbox.
 * @board Fields
 */
export const Radio = forwardRef<HTMLInputElement, RadioProps>(function Radio({ label, id, className, ...rest }, ref) {
  const fid = useId(id, 'radio');
  return (
    <div className={cx('sd-check', className)}>
      <input ref={ref} id={fid} type="radio" className="sd-check__box sd-radio" {...rest} />
      <label htmlFor={fid} className="sd-check__label">{label}</label>
    </div>
  );
});

export interface RadioGroupProps {
  legend: ReactNode;
  name: string;
  options: SelectOption[];
  value?: string;
  defaultValue?: string;
  onChange?: (value: string) => void;
  hint?: ReactNode;
  error?: ReactNode;
  className?: string;
}

/**
 * A fieldset of radios with a visible legend. Arrow keys move between options (native behaviour).
 * @board Fields
 */
export function RadioGroup({ legend, name, options, value, defaultValue, onChange, hint, error, className }: RadioGroupProps) {
  const gid = useId(undefined, 'radios');
  return (
    <fieldset className={cx('sd-fieldset', Boolean(error) && 'sd-fieldset--invalid', className)} aria-describedby={error ? `${gid}-error` : hint ? `${gid}-hint` : undefined}>
      <legend className="sd-field__label">{legend}</legend>
      {hint && !error && <p className="sd-field__hint" id={`${gid}-hint`}>{hint}</p>}
      {error && <p className="sd-field__error" id={`${gid}-error`}><Icon name="alert" size={16} />{error}</p>}
      {options.map((o) => (
        <Radio
          key={o.value}
          name={name}
          value={o.value}
          label={o.label}
          disabled={o.disabled}
          {...(value !== undefined ? { checked: value === o.value, onChange: () => onChange?.(o.value) } : { defaultChecked: defaultValue === o.value, onChange: () => onChange?.(o.value) })}
        />
      ))}
    </fieldset>
  );
}

/* ---------- ErrorSummary ---------- */

export interface ErrorSummaryItem { fieldId: string; message: ReactNode }

export interface ErrorSummaryProps {
  title?: ReactNode;
  errors: ErrorSummaryItem[];
  /** Move focus to the summary when it appears (default true), so keyboard and screen-reader users hear it. */
  autoFocus?: boolean;
  className?: string;
}

/**
 * A list of what to fix, at the top of a form, each linking to its field.
 * @board Fields, A11yForms
 */
export function ErrorSummary({ title = 'Check these before sending', errors, autoFocus = true, className }: ErrorSummaryProps) {
  const ref = useRef<HTMLDivElement>(null);
  const tid = useId(undefined, 'errsum');
  useEffect(() => {
    if (autoFocus && errors.length) ref.current?.focus();
  }, [autoFocus, errors.length]);
  if (!errors.length) return null;
  return (
    <div ref={ref} className={cx('sd-errsum', className)} role="alert" aria-labelledby={tid} tabIndex={-1}>
      <span className="sd-disc sd-disc--hold"><Icon name="error" size={20} /></span>
      <div className="sd-errsum__body">
        <h2 className="sd-errsum__title" id={tid}>{title}</h2>
        <ul className="sd-errsum__list">
          {errors.map((e) => (
            <li key={e.fieldId}><a href={`#${e.fieldId}`}>{e.message}</a></li>
          ))}
        </ul>
      </div>
    </div>
  );
}
