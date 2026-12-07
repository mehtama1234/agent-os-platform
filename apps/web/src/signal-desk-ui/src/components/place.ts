import { useIsomorphicLayoutEffect } from '../utils';
import type { RefObject } from 'react';

/* Where a floating layer goes (DpOverlays placement rules), shared by the tooltip, the popover and the hover card. */

export type PopSide = 'below' | 'above' | 'right' | 'left';

/** A floating layer stays this far inside the screen (DpOverlays: "slide along the edge to stay 16 px inside"). */
export const SAFE_EDGE = 16;

/** The slide is drawn in steps of this many px (Overlays.css holds one rule per step, so no style attribute is set). */
export const SLIDE_STEP = 8;
const SLIDE_MAX = 160;

/**
 * Where a popover goes: below if it fits, else above, then right, then left (DpOverlays placement rules). Sizes are
 * in px; `room` is the space from the trigger to each screen edge. `order` changes the order tried (a tooltip tries
 * above, then below); when nothing fits, the first side is used.
 */
export function popoverSide(room: Record<PopSide, number>, need: { height: number; width: number }, order: readonly PopSide[] = ['below', 'above', 'right', 'left']): PopSide {
  for (const s of order) if (room[s] >= (s === 'below' || s === 'above' ? need.height : need.width)) return s;
  return order[0];
}

/**
 * How far (px) to slide a layer that starts at `left` and is `width` wide so it stays `edge` px inside a screen
 * `screen` px wide; 0 when it already fits. A layer too wide for the screen keeps its start edge in.
 */
export function edgeShift(left: number, width: number, screen: number, edge = SAFE_EDGE): number {
  if (left < edge || width + 2 * edge > screen) return edge - left;
  if (left + width > screen - edge) return screen - edge - (left + width);
  return 0;
}

/** The slide as a step the stylesheet knows, rounded away from the edge it clears (so the layer never ends up outside). */
export function slideStep(dx: number): number {
  const q = dx > 0 ? Math.ceil(dx / SLIDE_STEP) : Math.floor(dx / SLIDE_STEP);
  return Math.max(-SLIDE_MAX, Math.min(SLIDE_MAX, q * SLIDE_STEP)) || 0;
}

/**
 * Slides an open layer along the screen edge: sets `data-sd-dx` on it, which Overlays.css turns into `--sd-dx`. Runs
 * after layout, so it measures the layer where it would be drawn; nothing happens on the server or when `on` is false.
 */
export function useEdgeSlide(ref: RefObject<HTMLElement | null>, on: boolean, deps: readonly unknown[] = []) {
  useIsomorphicLayoutEffect(() => {
    const el = ref.current;
    if (!on || !el || typeof window === 'undefined') return;
    el.removeAttribute('data-sd-dx');
    const b = el.getBoundingClientRect();
    if (!b.width) return;
    const dx = slideStep(edgeShift(b.left, b.width, document.documentElement.clientWidth || window.innerWidth));
    if (dx) el.setAttribute('data-sd-dx', String(dx));
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [on, ...deps]);
}
