import { forwardRef } from 'react';
import type { ButtonHTMLAttributes, ReactNode } from 'react';
import { cx } from '../utils';
import './IconButton.css';

export interface IconButtonProps extends Omit<ButtonHTMLAttributes<HTMLButtonElement>, 'aria-label'> {
  /** What the button does, read aloud. Required: the icon alone says nothing. */
  label: string;
  icon: ReactNode;
  /** outline: bordered square (default). plain: no border (banner close). onDark: for espresso surfaces. */
  variant?: 'outline' | 'plain' | 'onDark';
  shape?: 'square' | 'round';
  /** For toggles (save / unsave): shows the filled state and sets aria-pressed. */
  pressed?: boolean;
}

/**
 * A 44 px icon-only button with an accessible name.
 * @board Main
 */
export const IconButton = forwardRef<HTMLButtonElement, IconButtonProps>(function IconButton(
  { label, icon, variant = 'outline', shape = 'square', pressed, className, type = 'button', ...rest },
  ref,
) {
  return (
    <button
      ref={ref}
      type={type}
      aria-label={label}
      aria-pressed={pressed}
      className={cx('sd-ibtn', `sd-ibtn--${variant}`, shape === 'round' && 'sd-ibtn--round', className)}
      {...rest}
    >
      {icon}
    </button>
  );
});
