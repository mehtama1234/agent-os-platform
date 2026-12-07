/* The shared words of one area, kept in their own module and re-exported from words.ts, so only the entries that use them carry them (WORDS.md). */

/* ---------- Foundations: button and field states, theme boards ---------- */

export const FOUNDATIONS = {
  /** Column heads of a button-states grid, in order. */
  buttonStates: { default: 'Default', hover: 'Hover', active: 'Pressed', focus: 'Keyboard focus', disabled: 'Disabled', busy: 'Working' },
  buttonStatesLabel: 'Button states',
  /** How many times a demonstration button was pressed. */
  pressed: (n: number) => `Pressed ${n} ${n === 1 ? 'time' : 'times'}`,
  /** A contrast ratio as written beside its ruler: "12.6:1". */
  ratio: (r: number) => `${r.toFixed(1)}:1`,
  decorationOnly: 'decoration only',
  /** A ruler's spoken words: "12.6 to 1, passes", "6.0 to 1, passes 3", "1.5 to 1, decoration only". */
  ratioSaid: (r: number, need: 3 | 4.5, decoration?: boolean) =>
    `${r.toFixed(1)} to 1, ${decoration ? 'decoration only' : r >= need ? (need === 3 ? 'passes 3' : 'passes') : need === 3 ? 'fails 3' : 'fails 4.5'}`,
  /** The level a pair reaches: text against 4.5 and 7, borders and icons against 3. */
  level: (r: number, nonText?: boolean) => (nonText ? (r >= 3 ? 'Passes 3:1' : 'Decor only') : r >= 7 ? 'AAA' : r >= 4.5 ? 'AA' : 'Fails'),
  /** A pair's bar, said: "Body text: 14.0 to 1". */
  pairSaid: (name: string, r: number) => `${name}: ${r.toFixed(1)} to 1`,
  sample: 'Aa',
  contrastTicks: 'Ticks on each bar: 3 (borders and icons), 4.5 (text, AA), 7 (text, AAA). Bars drawn to scale out of 21.',
  selected: 'Selected',
  /** A spot picker's button: "Show the empty tray at every size". */
  showSpot: (name: string) => `Show the ${name.toLowerCase()} at every size`,
  spotPick: 'Pick a drawing',
  /** The drawing rules beside a picked spot drawing, with its stroke count. */
  spotRules: (used: number, limit: number) => [
    'Stroke 2 px at every size, round ends.',
    'One fill: peach or sand (#5a4a3e on dark). Never red.',
    `Stroke budget: ${used} of ${limit} used here.`,
    'aria-hidden="true": the words carry it.',
    'Draws in once when picked; still if motion is reduced.',
  ],
  spotIdle: 'Press any action to see what it would do.',
  fillExample: 'Fill with an example',
  /** What a screen reader says, for a form's transcript (A11yForms): who speaks, and the line. */
  transcript: {
    before: 'Before sending',
    focus: 'Focus on a field',
    alert: 'Alert, focus moves to summary',
    status: 'Status message',
    start: 'Suggest a source, heading level 2. Press Tab to reach the first field.',
    required: 'required',
    optional: 'optional',
    labels: { email: 'Email address', finding: 'Which finding is it for?', link: 'Link to the source', note: 'Note for the research owner' },
    roles: { email: 'edit text', finding: 'pop-up button', link: 'edit text', note: 'edit text, multi-line' },
    field: (label: string, need: string, role: string, error: string, extra: string) =>
      `${label}, ${need}, ${role}${error ? `, invalid entry. Error: ${error.replace(/\.$/, '')}.` : '.'}${extra ? ` ${extra}` : ''}`,
    summary: (errors: string[]) => `${errors.length === 1 ? 'There is a problem' : `There are ${errors.length} problems`}, heading level 2. List, ${errors.length} ${errors.length === 1 ? 'item' : 'items'}. ${errors.map((e) => `Link, ${e.replace(/\.$/, '')}`).join('. ')}.`,
    sent: (email: string) => `Suggestion sent. The research owner will reply to ${email}.`,
  },
  /** Rules a form's errors follow (A11yForms). */
  formRules: [
    'Summary first, focused, one link per problem, same words as the field.',
    'Error text sits between label and box, so it is read before typing.',
    'Errors say how to fix it, never just "invalid".',
    'Red only for real errors; help text stays muted.',
    'Success says what happens next, and stays until the reader moves on.',
  ],
  saysNow: 'What a screen reader says now',
  transcriptNote: 'Click into a field, send the form, or follow a summary link: the transcript shows what is announced, including the hidden help text. It is a design aid on this board, not part of the page.',
} as const;
