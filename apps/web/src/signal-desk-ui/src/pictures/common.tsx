import type { ReactNode } from 'react';
import { cx } from '../utils';

/** Thrown when a picture is given data it must not draw: mixed units, values off the scale, negative counts. */
export class PictureDataError extends Error {
  constructor(picture: string, message: string) {
    super(`${picture}: ${message}`);
    this.name = 'PictureDataError';
  }
}

export function assertOneUnit(picture: string, unit: string, items: Array<{ unit?: string }>) {
  for (const it of items) {
    if (it.unit !== undefined && it.unit !== unit) {
      throw new PictureDataError(
        picture,
        `one scale per picture. This scale is in "${unit}" but an item is in "${it.unit}". Draw a second picture for the second unit.`,
      );
    }
  }
}

export function assertCount(picture: string, n: number, what: string) {
  if (!Number.isInteger(n) || n < 0) throw new PictureDataError(picture, `${what} must be a whole number from zero (got ${n}).`);
}

export interface PictureTextProps {
  /** The figures as text. Defaults to a list built from the data. */
  textEquivalent?: ReactNode;
  /** Show the "The figures as text" toggle under the picture (default true); "hidden" keeps the twin for screen readers only, for a board that draws no toggle. */
  showText?: boolean | 'hidden';
}

export function AsText({ children, show = true }: { children: ReactNode; show?: boolean | 'hidden' }) {
  if (!show) return null;
  if (show === 'hidden') return <div className="sd-vh"><p>The figures as text</p>{children}</div>;
  return (
    <details className="sd-astext">
      <summary className="sd-astext__summary">The figures as text</summary>
      <div className="sd-astext__body">{children}</div>
    </details>
  );
}

export function PicTitle({ id, children, visible }: { id: string; children: ReactNode; visible?: boolean }) {
  return <figcaption id={id} className={cx('sd-pic__title', !visible && 'sd-vh')}>{children}</figcaption>;
}
