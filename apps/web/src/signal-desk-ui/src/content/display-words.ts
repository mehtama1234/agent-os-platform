/* The shared words of one area, kept in their own module and re-exported from words.ts, so only the entries that use them carry them (WORDS.md). */

/* ---------- Display options: density and contrast ---------- */

export const DISPLAY = {
  density: 'Density',
  densities: { compact: 'Compact', comfortable: 'Comfortable', spacious: 'Spacious' },
  densityNote: 'Compact for desk review lists, spacious for reading. Every target stays 44 px. Phones get comfortable for compact.',
  contrast: 'Contrast',
  contrasts: { normal: 'Normal', more: 'More contrast', auto: 'Follow this device' },
  contrastNote: 'More contrast keeps the warm paper, turns lines and grey text to ink and thickens lines and focus.',
  showZones: 'Show touch zones',
  preview: (d: string, c: string) => `Preview · ${d} · ${c}`,
} as const;

/* ---------- Accordion (BlkFAQ) ---------- */

export const ACCORDION = {
  openOf: (i: number, n: number) => `Question ${i} of ${n} open`,
  openMany: (k: number, n: number) => `${k} of ${n} questions open`,
  allClosed: 'All answers closed',
  states: { default: 'Default', hover: 'Hover', focus: 'Keyboard focus', open: 'Open' },
  statesLabel: 'Question row · default, hover, keyboard focus, open',
} as const;

/* ---------- Chain odds what-if (InSlider) ---------- */

export const ODDS = {
  question: (each: number) => `Each step works ${each}% of the time. How often does the whole chain work?`,
  stepsLabel: (n: number) => `Steps in the chain: ${n}`,
  stepWords: (n: number) => `${n} ${n === 1 ? 'step' : 'steps'}`,
  aria: (n: number, pct: string) => `${n} steps, chance all work ${pct} percent`,
  chanceAll: (n: number) => `chance all ${n} work`,
  allWork: 'All work',
  oneFails: (pct: string) => `At least one fails: ${pct}`,
  formula: (each: string, n: number) => `Formula: ${each} multiplied by itself ${n} times = `,
  every: (max: number) => `Every chain length, 1 to ${max} · bar height = chance all work`,
  chartLabel: (each: number, lo: string, max: number) => `Chance falls from ${each}% at 1 step to ${lo} at ${max} steps.`,
  half: (n: number | null) => (n ? `Dashed line: 50%, crossed at ${n} steps` : 'Dashed line: 50%'),
  phoneQ: (each: number) => `${each}% per step. How often does it all work?`,
  withN: (n: number) => `with ${n} steps`,
  fewer: 'One step fewer',
  more: 'One step more',
  phoneNote: 'On phones the slider gets − and + buttons, because a thumb is hard to place on one exact step.',
  exampleRate: (each: number) => `${each}% is an example rate, not a measured one. The same picture works for any rate a finding gives.`,
  phoneSlider: 'Steps in the chain, phone',
  sectionLabel: (each: number) => `What-if: steps that each succeed ${each}% of the time`,
} as const;

/* ---------- Motion tokens and reveals (MdMotion) ---------- */

export const MOTION = {
  durations: [
    { ms: 120, name: 'Quick', use: 'Hover, press, small toggles' },
    { ms: 200, name: 'Standard', use: 'Open, close, switch tabs' },
    { ms: 320, name: 'Emphasis', use: 'Reveals and pictures' },
  ],
  curves: [
    { id: 'standard', name: 'Standard', use: 'Most moves', v: [0.2, 0, 0, 1] },
    { id: 'enter', name: 'Enter', use: 'Things arriving', v: [0, 0, 0.2, 1] },
    { id: 'exit', name: 'Exit', use: 'Things leaving', v: [0.4, 0, 1, 1] },
    { id: 'linear', name: 'Linear', use: 'Progress only', v: [0, 0, 1, 1] },
  ],
  ms: (n: number) => `${n} ms`,
  curveAria: (name: string, v: readonly number[]) => `${name} curve, cubic-bezier ${v.join(', ')}`,
  pair: (name: string, ms: number, curve: string, slow: boolean) => `${name} ${ms} ms with ${curve.toLowerCase()} easing${slow ? ', shown 4 times slower.' : '.'}`,
  run: 'Run',
  slow: 'Slow motion × 4',
  still: 'Preview reduced motion',
  play: 'Play reveals',
  reset: 'Reset',
  cols: { before: 'Before', after: 'After', live: (note: string) => `Live · ${note}`, still: 'Reduced motion · still' },
  liveNote: (still: boolean, slow: boolean) => (still ? 'motion off' : slow ? 'slow × 4' : 'press Play'),
  rows: {
    fade: { name: 'Fade-up', spec: '320 ms · standard · rises 14 px' },
    line: { name: 'Line draw-in', spec: '320 ms · enter · stages fade in after' },
    count: { name: 'Number count-up', spec: '320 ms · standard · digits roll' },
  },
  notYet: 'Not yet shown',
  atOnce: 'Appears at once',
  startOnly: 'Start point only',
  wholeLine: 'Whole line, no draw',
  stagesAria: 'Four stages joined by a line',
  atZero: 'Counter at zero',
  pressPlay: 'press Play',
  finalOnly: 'Final number only',
  staggerAria: 'Fade-up 0 to 320 ms, line 120 to 440, stages 440 to 560, number 200 to 520. All done by 560 ms.',
  staggerRows: ['Fade-up', 'Line, stages', 'Number'],
  staggerEnd: '560 ms',
  staggerFrame: 'Stagger timeline, drawn to scale, scrolls sideways',
} as const;

/* ---------- Progress and skeletons (DpProgress) ---------- */

const SMALL = ['no', 'one', 'two', 'three', 'four', 'five', 'six', 'seven', 'eight', 'nine', 'ten'];
const small = (n: number) => SMALL[n] ?? String(n);

export const PROGRESS = {
  stepOf: (i: number, n: number, name: string) => `Step ${i} of ${n} · ${name}`,
  next: (name: string) => `next: ${name.toLowerCase()}`,
  stepAria: (i: number, n: number) => `Step ${i} of ${n}: ${small(i - 1)} done, one current, ${small(n - i)} to come`,
  loading: 'Loading',
  done: 'Done',
  timeNotKnown: 'time left not known yet',
  working: 'Working, time left not known yet',
  pause: 'Pause upload',
  resume: 'Resume upload',
  paused: 'Paused. Nothing is lost.',
  waiting: 'Waiting: starts when the one above finishes',
  chartNote: 'chart skeleton bars are all one height on purpose: never hint at data that has not loaded',
} as const;

/* ---------- Menus, navigation tree and stepper (DpMenus) ---------- */

export const MENUS = {
  barSays: (open: string | null) => (open ? `${open} open` : 'All closed'),
  megaClosed: (label: string) => `Mega menu closed. Open "${label}" above.`,
  stepWords: { done: 'Done', current: 'Now', next: 'Next' },
  back: 'Back',
  nextStep: (name: string) => `Next: ${name.toLowerCase()}`,
  showError: 'Show an error',
  stepSays: (i: number, n: number, name: string, problem?: string) => `Step ${i} of ${n}: ${name}.${problem ? ` ${problem}` : ''}`,
  stepsDone: (k: number, n: number) => `${k} of ${n} steps done`,
  stepShort: (i: number, n: number, name: string) => `Step ${i} of ${n} · ${name}`,
  menu: 'Menu',
  closeMenu: 'Close menu',
} as const;

/* ---------- Popovers, drawers and menus (DpOverlays) ---------- */

export const OVERLAYS = {
  sides: [
    { value: 'below', label: 'Below' },
    { value: 'above', label: 'Above' },
    { value: 'right', label: 'Right' },
    { value: 'left', label: 'Left' },
  ],
  popoverSide: 'Popover side',
  drawerSide: 'Drawer side',
  closeNote: 'Close note',
  placementAria: 'Order of sides tried: 1 below, 2 above, 3 right, 4 left, inside a 16 pixel safe edge',
  placement: [
    'Below, if it fits.',
    'Else above, then right, then left.',
    'Slide along the edge to stay 16 px inside the screen (dashed); the arrow keeps pointing at the trigger.',
    'Under 600 px wide: a bottom sheet instead.',
  ],
  drawerOpen: 'Open. Tab cycles 1 → 4 and back to 1; Esc closes.',
  drawerClosed: (opener: string) => `Closed. Focus returns to "${opener}".`,
  menuClosed: 'Menu closed.',
  menuDone: (label: string) => `Done: ${label.toLowerCase()}. Focus is back on "…".`,
  onPhones: 'On phones',
  phoneRule: 'Popover → bottom sheet. Context menu → action sheet. Drawer → full width. Hover card → none; a tap opens the finding.',
} as const;

/* ---------- Layout primitives drawn to scale (DpLayout) ---------- */

export const LAYOUT_DOC = {
  containers: [
    { px: 1152, name: 'Wide (72rem): dashboards, picture walls' },
    { px: 680, name: 'Reading: about 66 characters at 17 px' },
    { px: 480, name: 'Form: one column of fields' },
    { px: 358, name: 'Phone: 390 − 16 − 16 gutters (outline: it is the screen, not a cap)', screen: true },
  ],
  grids: [
    { label: 'Desktop · 12', n: 12, w: 670, gap: 14, dim: '1152 px · 24 px gutters', note: '12 columns of 74 px. Cards take 4 (three a row) or 6 (two a row). Drawn at 0.58 of real size.', alt: 'Twelve columns' },
    { label: 'Tablet · 6', n: 6, w: 428, gap: 9, dim: '736 px · 16 px gutters', note: '6 columns of about 109 px. Cards take 3 (two a row). Same 0.58 scale.', alt: 'Six columns' },
    { label: 'Phone · 4', n: 4, w: 208, gap: 9, dim: '358 px · 16 px gutters', note: '4 columns of 77.5 px. Cards take all 4. Same 0.58 scale.', alt: 'Four columns' },
  ],
  gridSize: 'Grid size',
  ratios: [
    { label: '16:9', note: '16:9 · video, slide thumbnails, share images.' },
    { label: '4:3', note: '4:3 · photos from field checks (example use).' },
    { label: '1:1', note: '1:1 · unit-square pictures and avatars.' },
    { label: '3:4', note: '3:4 · phone screenshots and posters.' },
  ],
  aspectRatio: 'Aspect ratio',
  ratioTail: 'Height 60 px here; width follows the ratio.',
  stackGap: (n: number) => `↕ ${n}`,
  sidebarMain: 'main · min 480, fills the rest',
  spacers: [8, 16, 24, 32, 40, 48],
  phoneGrid: 'Four column grid with 16 pixel gutters',
  phoneContent: (w: number) => `content ${w}`,
} as const;

/* ---------- Listen pill (MdAudio) ---------- */

export const LISTEN = {
  listen: (len: string) => `Listen to this finding · ${len}`,
  pause: (rest: string) => `Pause · ${rest}`,
  resume: (rest: string) => `Resume · ${rest}`,
  again: (len: string) => `Listen again · ${len}`,
  left: (t: string) => `${t} left`,
  loading: 'Getting the audio…',
  error: 'Audio didn’t load · retry',
  none: 'No recording yet',
  states: { hover: 'Hover', focus: 'Keyboard focus', loading: 'Loading', error: 'Error', none: 'Not recorded' },
} as const;

/* ---------- Table row states (DdTable) ---------- */

export const TABLE_ROWS = {
  states: { default: 'Default', hover: 'Hover', focus: 'Keyboard focus', selected: 'Selected' },
  looks: { default: 'Paper, hairline below', hover: 'Sand fill', focus: 'Ring on the finding', selected: 'Peach-soft, bold' },
} as const;
