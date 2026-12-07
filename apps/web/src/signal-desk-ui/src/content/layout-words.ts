/* The shared words of one area, kept in their own module and re-exported from words.ts, so only the entries that use them carry them (WORDS.md). */

/* ---------- Tablet, split view and zoom (Rs boards) ---------- */

export const LAYOUT = {
  /** Under 600 px the map is view-only (RsTabletNodes, RsSplitView). */
  viewOnly: (width: number) => `Map is view only at ${width} px.`,
  viewOnlyWhy: 'Editing on the map needs 600 px or more. Edits still work in the outline.',
  makeWider: 'Make wider to edit',
  makeWiderHow: 'widen the window or the split',
  /** Under 600 px the text twin replaces a chart; the chart opens in its own box at full size (RsZoom400). */
  showChart: 'Show the chart',
  hideChart: 'Hide the chart',
  textInPlace: 'The figures as text · in place of the chart',
  chartBox: 'Drawn at full size, never shrunk. Swipe or scroll sideways inside the box.',
  /** Under 600 px a table opens as cards; the grid comes back in its own box (RsZoom400). */
  showTable: 'Show as table',
  showCards: 'Show as cards',
  tableBox: 'Swipe or scroll sideways inside the table.',
  /** A bottom bar too tall for the window (more than a fifth of it) folds into this button (RsZoom400). */
  menu: 'Menu',
  closeMenu: 'Close the menu',
  /** RsZoom200: a dialog's body scrolls on its own when the window is short; its title and buttons stay. */
  stickyLimit: 'Sticky parts take at most a fifth of the window height.',
} as const;

/**
 * Agent run step states (AgTask), as pills that wear a status-style line: what each says, and what it means.
 */
export const STEP_STATES = {
  waiting: { word: 'Waiting', means: 'Not started' },
  running: { word: 'Running', means: 'Working now' },
  done: { word: 'Done', means: 'Finished' },
  needs: { word: 'Needs you', means: 'Stopped for a choice' },
  failed: { word: 'Failed', means: 'Stopped, with the reason' },
} as const;

/**
 * Node editor parts (NfNodes): the six part types, the three run states and what a handle carries. A handle's shape
 * says what it carries, so a link only joins matching shapes.
 */
export const FLOW_PARTS = {
  types: { source: 'Source', step: 'Step', decision: 'Decision', finding: 'Finding', note: 'Note', group: 'Group' },
  states: { waiting: 'Waiting', running: 'Running', done: 'Done', skipped: 'Skipped', error: 'Error', disabled: 'Disabled', held: 'Held' },
  /** A link whose end is missing keeps its line style and gets a red mark with this word (RULES 11). */
  broken: 'broken',
  /** What a handle carries, with its shape in words. */
  carries: { evidence: 'evidence (circle)', reading: 'a reading (square)', choice: 'a choice (diamond)' },
  through: 'passes through',
  inside: (n: number) => `${n} ${n === 1 ? 'part' : 'parts'} inside`,
  notesNeverLink: 'Notes sit on the canvas and link to nothing.',
  findingEnds: (title: string) => `${title} is a finding: a finding ends the flow.`,
  sourceStarts: (title: string) => `${title} is a source: nothing links into a source.`,
  takesNot: (title: string, takes: string, gives: string) => `${title} takes ${takes}, not ${gives}.`,
  switchedOff: (title: string) => `${title} is switched off. Switch it on before linking to it.`,
} as const;
