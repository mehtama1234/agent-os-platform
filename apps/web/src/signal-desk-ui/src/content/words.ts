/**
 * The shared words library. Every label, message and helper that more than one surface needs lives here, so the
 * same thing is always said the same way. WORDS.md lists the same entries with their rules; RULES.md says when
 * to use them.
 *
 * Plain English, short sentences. Buttons are named by what happens. An error says what went wrong and how to fix
 * it. Nothing here names a person.
 */

import { MINUS, formatNumber } from '../charts/format';
import type { NumberFormat } from '../charts/format';

// Every area's words (src/content/<area>-words.ts), from a list `npm run gen` writes, so a new area module or a new
// word needs no line here. The named re-exports further down came first and say the same; do not add more of them.
// The words of the areas that left the root in 0.3.0 (agent, inputs, media, micro, decide, quality, grids, devtools,
// meetings, time, gen, company, creative, industrial) come only through this list; each area's entry exports its own.
export * from './agent-words';

/* ---------- Status tags ---------- */

export type StatusKind = 'public' | 'company' | 'reading' | 'proposal' | 'illustrative';

/** The five tag names. There is no sixth tag. */
export const STATUS_LABELS: Record<StatusKind, string> = {
  public: 'Public evidence',
  company: 'Company report',
  reading: 'Our reading',
  proposal: 'Our proposal',
  illustrative: 'Illustrative',
};

/** One line each: what the tag tells the reader. */
export const STATUS_MEANINGS: Record<StatusKind, string> = {
  public: 'A published source says it',
  company: "The company's own figure",
  reading: 'Our interpretation',
  proposal: 'What we suggest, to agree',
  illustrative: 'An example, not a fact',
};

/** The line style that tells the tags apart without colour. Repeats of a figure may use the line style alone. */
export const STATUS_LINE_STYLES: Record<StatusKind, 'solid' | 'dashed' | 'dotted'> = {
  public: 'solid',
  company: 'solid',
  reading: 'dashed',
  proposal: 'dashed',
  illustrative: 'dotted',
};

/** The heading over the list of the five tags, where a page prints them as a key (like "Key to the icons"). */
export const STATUS_KEY_HEAD = 'Key to the tags';

/** The name of a band of key numbers (a StatStrip on a start page): it names what the band holds, not the strip above it. */
export const NUMBER_BAND_LABEL = 'The key numbers';

/** Extra words that travel with a tag. */
export const STATUS_NOTES = {
  /** A chance worked out from an example (60% from 0.95 to the power 10) is "Our reading" plus this line. */
  workedOut: 'worked out from the 95% example',
  /** A pasted finding whose tag changed: the current tag, then this in small text. */
  was: (label: string) => `was ${label}`,
} as const;

/* ---------- Claim labels (evidence page) ---------- */

export type ClaimKind = 'observed' | 'reported' | 'reading' | 'open';

/** The four labels on a claim of an evidence page. "Our reading" is the status tag's own word, not a second copy. */
export const CLAIM_LABELS: Record<ClaimKind, string> = {
  observed: 'Observed',
  reported: 'Reported',
  reading: STATUS_LABELS.reading,
  open: 'Open',
};

/** One line each: what the label tells the reader. */
export const CLAIM_MEANINGS: Record<ClaimKind, string> = {
  observed: 'We read it ourselves in the source file or data',
  reported: 'A source states it; we did not measure it',
  reading: 'Our interpretation, count or sum',
  open: 'Not settled; the evidence is missing or not found',
};

/** The mark that tells the labels apart without colour: "Open" is a hollow ring (dotted stays Illustrative). */
export const CLAIM_LINE_STYLES: Record<ClaimKind, 'solid' | 'dashed' | 'ring'> = {
  observed: 'solid',
  reported: 'solid',
  reading: 'dashed',
  open: 'ring',
};

/* ---------- Earlier pages: a site that keeps the pages a source repo had before the kit ---------- */

/** The one link on a kit site's home page to the list of pages kept from the source repo, and the words on that list. */
export const EARLIER_PAGES = {
  link: 'Earlier pages',
  lede: (n: number) => `${n.toLocaleString('en-US')} ${n === 1 ? 'page' : 'pages'} kept from before this site was rebuilt. Each opens as it was.`,
  group: (folder: string, n: number) => `${folder} (${n.toLocaleString('en-US')})`,
  topLevel: 'Top level',
  startBefore: 'Start and sources pages before the kit',
  back: 'Back to the home page',
} as const;

/* ---------- Absence: not stated, not checked, not recorded ---------- */

export type AbsenceKind = 'notStated' | 'notChecked' | 'notRecorded';

/** Three different gaps, each with its own mark. Never merge them. */
export const ABSENCE_LABELS: Record<AbsenceKind, string> = {
  notStated: 'Not stated',
  notChecked: 'Not checked',
  notRecorded: 'Not recorded',
};

/** The same words in running text and table cells. */
export const ABSENCE_INLINE: Record<AbsenceKind, string> = {
  notStated: 'not stated',
  notChecked: 'not checked',
  notRecorded: 'not recorded',
};

/** The short meaning beside each gap in a key ("Not stated · the source is silent on it"). */
export const ABSENCE_SHORT: Record<AbsenceKind, string> = {
  notRecorded: 'we have no value yet',
  notStated: 'the source is silent on it',
  notChecked: 'a value exists; we have not verified it',
};

export const ABSENCE_MEANINGS: Record<AbsenceKind, string> = {
  notStated: 'We read the source and it does not give this.',
  notChecked: 'Nobody has looked at this yet, or the last look is out of date.',
  notRecorded: 'No count was kept. The gap is information, so the row stays visible.',
};

/** An empty table cell shows this mark; "Not recorded" keeps its words. */
export const ABSENCE_EMPTY_MARK = '—';

/** The screen-reader column note on any table column that can hold both an empty cell and "Not recorded". */
export const ABSENCE_COLUMN_NOTE = "— means empty; 'Not recorded' means the source has no value.";

/** Field checklists: "Not checked" needs one of these reasons. Skipped checks on photos and bulk changes use the same list. */
export const NOT_CHECKED_REASONS = ['No access', 'No tool', 'Out of time', 'Other'] as const;

/** Glance widgets turn to "Not checked" after this many days. */
export const NOT_CHECKED_AFTER_DAYS = 14;

/** Not-recorded rows fold under one line: "3 not recorded". */
export function notRecordedFold(count: number): string {
  return `${count} not recorded`;
}

/* ---------- Buttons named by their result ---------- */

/** A pair for a confirm dialog: `keep` is the safe choice (first, takes focus); `confirm` does the thing. */
export interface ActionPair {
  keep: string;
  confirm: string;
}

export const ACTION_PAIRS = {
  remove: { keep: 'Keep it', confirm: 'Remove' },
  discard: { keep: 'Keep editing', confirm: 'Discard changes' },
  leave: { keep: 'Stay on this page', confirm: 'Leave without saving' },
  publish: { keep: 'Keep as draft', confirm: 'Publish' },
  restore: { keep: 'Keep the current version', confirm: 'Restore as draft' },
  deleteAccount: { keep: 'Keep my account', confirm: 'Delete my account' },
  closeValve: { keep: 'Keep it open', confirm: 'Close the valve' },
  shelveAlarm: { keep: 'Keep it active', confirm: 'Shelve the alarm' },
  sendQueued: { keep: 'Review the changes', confirm: 'Send my edits' },
  moveToNewRules: { keep: 'Stay on older rules', confirm: 'Move to the new rules' },
  dismissAnomaly: { keep: 'Keep it flagged', confirm: 'Ask a second reader' },
  stop: { keep: 'Keep it open', confirm: 'Stop this card' },
  forgetAll: { keep: 'Keep them', confirm: 'Forget everything' },
} satisfies Record<string, ActionPair>;

export type ActionPairName = keyof typeof ACTION_PAIRS;

/** Single buttons and links that several surfaces share. */
export const ACTION_LABELS = {
  undo: 'Undo',
  save: 'Save',
  dismiss: 'Dismiss this message',
  closeMessage: 'Close message',
  copySourceLink: 'Copy headline, tag and link',
  refresh: 'Refresh',
  suggestSource: 'Suggest a source',
  checkAgain: 'Check again',
  askForChanges: 'Ask for changes',
  talkItThrough: 'Talk it through',
  showExampleSplit: 'Show example split',
  seeShades: 'See how the shades work',
  showAllNotes: 'Show all notes',
  zoomToSignal: 'Zoom to this signal',
  zoomToPapers: 'Zoom to papers',
  fitEach: 'Fit each',
  reCentre: 'Re-centre',
  addStepBetween: 'Add a step between',
  useTemplate: 'Use this template',
  promote: 'Promote',
  demote: 'Demote',
  text: 'Text',
  keepAudio: 'Keep audio for review',
  proposeTheirs: 'Propose theirs',
  keepTheirs: 'Keep theirs',
  keepMine: 'Keep mine',
  showFindings: (n: number) => `Show ${n} ${n === 1 ? 'finding' : 'findings'}`,
  showClosed: (n: number) => `Show closed (${n})`,
  showHeldParts: 'Show them',
  /** While a retry waits, the button runs it at once. */
  tryNow: 'Try now',
} as const;

/* ---------- Confirm dialogs ---------- */

export interface ConfirmText extends ActionPair {
  title: string;
  /** What happens and what stays. */
  body: string;
}

export const CONFIRM = {
  remove: (thing: string): ConfirmText => ({
    title: `Remove ${thing}?`,
    body: 'It comes off this list. You can add it again later.',
    ...ACTION_PAIRS.remove,
  }),
  discard: (): ConfirmText => ({
    title: 'Discard your changes?',
    body: 'Notes save only when you press Save. Unsaved changes will be lost.',
    ...ACTION_PAIRS.discard,
  }),
  leave: (): ConfirmText => ({
    title: 'Leave without saving?',
    body: 'Your changes have not been saved. They will be lost if you leave.',
    ...ACTION_PAIRS.leave,
  }),
  publish: (title: string): ConfirmText => ({
    title: `Publish "${title}"?`,
    body: 'Readers will see this version. The draft history stays in the review copy.',
    ...ACTION_PAIRS.publish,
  }),
  restore: (version: string): ConfirmText => ({
    title: `Restore ${version}?`,
    body: 'It comes back as a Draft, whatever its old status. The current version is kept as a side branch.',
    ...ACTION_PAIRS.restore,
  }),
  deleteAccount: (graceDays = 14): ConfirmText => ({
    title: 'Delete your account?',
    body: `Your account closes now. For ${graceDays} days you can undo this from the sign-in page; after that it is gone.`,
    ...ACTION_PAIRS.deleteAccount,
  }),
  closeValve: (valve: string, effect: string): ConfirmText => ({
    title: `Close ${valve}?`,
    body: `This cuts flow: ${effect}`,
    ...ACTION_PAIRS.closeValve,
  }),
  shelveAlarm: (alarm: string, hours: number): ConfirmText => ({
    title: `Shelve ${alarm} for ${durationInWords(hours * 60).replace(/^about /, '')}?`,
    body: hours > 8
      ? 'Shelving for more than 8 hours needs a Supervisor. It stays shelved until then, or until it is unshelved.'
      : 'It stays quiet until the time runs out or someone unshelves it.',
    ...ACTION_PAIRS.shelveAlarm,
  }),
  sendQueued: (yours: number, meanwhile: number): ConfirmText => ({
    title: 'Send edits made offline?',
    body: `You made ${yours} ${yours === 1 ? 'change' : 'changes'} offline over a day ago. Since then, ${meanwhile} ${meanwhile === 1 ? 'change was' : 'changes were'} made by others.`,
    ...ACTION_PAIRS.sendQueued,
  }),
  moveToNewRules: (): ConfirmText => ({
    title: 'Move this card to the new rules?',
    body: 'It was started under older rules. The move is logged.',
    ...ACTION_PAIRS.moveToNewRules,
  }),
  stop: (): ConfirmText => ({
    title: 'Stop this card?',
    body: 'Stop is final for this card. New evidence opens a new card at Watch, linked to this one.',
    ...ACTION_PAIRS.stop,
  }),
  /** The memory panel's "Forget everything". The confirm button says how many. */
  forgetAll: (n: number): ConfirmText => ({
    title: `Forget all ${n} ${n === 1 ? 'thing' : 'things'} it remembers?`,
    body: 'The assistant stops using them in answers from now on. Your saved searches, files and past feedback stay where they are.',
    keep: ACTION_PAIRS.forgetAll.keep,
    confirm: `Forget all ${n}`,
  }),
} as const;

/* ---------- Errors: what went wrong, then how to fix it ---------- */

export interface ErrorText {
  /** What went wrong. */
  what: string;
  /** How to fix it. */
  fix: string;
}

/** Join the two halves into one message. */
export function errorMessage({ what, fix }: ErrorText): string {
  return `${what} ${fix}`;
}

/** "Whose side" lines for error pages. Neutral, never blaming. */
export const ERROR_SIDE = {
  ours: 'This is on our side',
  access: "This page needs access you don't have yet",
} as const;

export const ERRORS = {
  required: (field: string): ErrorText => ({ what: `${capital(field)} is missing.`, fix: `Enter ${field} to send.` }),
  tooLong: (field: string, max: number): ErrorText => ({ what: `${capital(field)} is too long.`, fix: `Keep it to ${max} characters or fewer.` }),
  dateOutside: (from: string, to: string): ErrorText => ({
    what: `This date is outside the window (${from} to ${to}).`,
    fix: 'Pick a date inside it. The window has not changed.',
  }),
  sourceTypeFirst: (): ErrorText => ({ what: 'The source type is not picked yet.', fix: 'Pick it before the upload starts.' }),
  offline: (): ErrorText => ({ what: 'The page could not reach the server.', fix: 'Check your connection, then try again. Your work is kept.' }),
  serverFault: (): ErrorText => ({ what: `${ERROR_SIDE.ours}: the page did not load.`, fix: 'Try again in a few minutes.' }),
  noAccess: (role: string): ErrorText => ({ what: `${ERROR_SIDE.access}.`, fix: `Ask the ${role} to give you access.` }),
  notFound: (): ErrorText => ({ what: 'This page is not here. It may have moved.', fix: 'Search for the finding, or go back to the list.' }),
  deadEnd: (): ErrorText => ({ what: 'This form has a step with no way out.', fix: 'Add a next step or an end before publishing.' }),
  loop: (): ErrorText => ({ what: 'This link closes a loop.', fix: 'Break the loop before the flow can run.' }),
  brokenLink: (): ErrorText => ({ what: 'This link is broken: one end is missing.', fix: 'Reconnect it or remove it.' }),
  invalidDrop: (): ErrorText => ({ what: 'These two steps cannot connect directly.', fix: `Use "${ACTION_LABELS.addStepBetween}".` }),
  rulesConflict: (): ErrorText => ({ what: 'Two rules disagree, so neither runs.', fix: 'Pick one. The safer action is suggested.' }),
  needsReason: (): ErrorText => ({ what: 'A skipped check needs a reason.', fix: 'Pick one from the list.' }),
  /** A picture (or another slow part) did not arrive in time. Neutral about whose side; the text above still holds. */
  timedOut: (thing = 'The chart', seconds = PICTURE_TIMEOUT_S): ErrorText => ({
    what: `${capital(thing)} did not arrive after ${seconds} seconds.`,
    fix: 'The figures in the text are unchanged. The connection or the server may be busy: try again.',
  }),
  /** A try failed; the next one waits. Says the wait in words and the try count; stops after the last try. */
  retryWait: (attempt: number, of = RETRY_MAX_TRIES, waitSeconds: number = RETRY_WAITS_S[Math.min(attempt, RETRY_WAITS_S.length) - 1] ?? 60): ErrorText => (
    attempt >= of
      ? { what: `Try ${attempt} of ${of} failed.`, fix: 'No more tries by themselves. Try again when you are ready.' }
      : { what: `Try ${attempt} of ${of} failed.`, fix: `Trying again in ${waitInWords(waitSeconds)}, or try now.` }
  ),
  /** Part of a list arrived: say how much, and offer the rest. */
  partial: (loaded: number, total: number, noun: [singular: string, plural: string]): ErrorText => ({
    what: `${loadedOf(loaded, total, noun)} loaded.`,
    fix: `${loadTheRest(total - loaded)}, or try again later.`,
  }),
} as const;

/** A picture times out after this many seconds, then offers Retry with the wait in words (RULES 13). */
export const PICTURE_TIMEOUT_S = 15;
/** Retries wait 10 seconds, 30 seconds, then 1 minute, and stop after 3 tries. */
export const RETRY_WAITS_S = [10, 30, 60] as const;
export const RETRY_MAX_TRIES = 3;

/** A wait for readers, from seconds: "about 10 seconds", "about 1 minute". */
export function waitInWords(seconds: number): string {
  if (!Number.isFinite(seconds) || seconds < 0) throw new RangeError('waitInWords: seconds must be a number of zero or more');
  const s = Math.round(seconds);
  if (s < 1) return 'a moment';
  if (s < 60) return `about ${s} ${s === 1 ? 'second' : 'seconds'}`;
  return durationInWords(s / 60);
}

/** "7 of 12 related findings": what arrived of a partly loaded list. */
export function loadedOf(loaded: number, total: number, noun: [singular: string, plural: string]): string {
  if (loaded > total || loaded < 0) throw new RangeError('loadedOf: loaded must be from 0 to the total');
  return `${formatInternational(loaded)} of ${formatInternational(total)} ${total === 1 ? noun[0] : noun[1]}`;
}

/** The button that fetches what did not arrive: "Load the other 5"; for one, "Load the other one". */
export function loadTheRest(left: number): string {
  return left === 1 ? 'Load the other one' : `Load the other ${formatInternational(left)}`;
}

/* ---------- Counts, long links and long titles ---------- */

/** Badges show at most this; above it they read "999+" and the full count goes into the accessible name. */
export const COUNT_CAP = 999;

/** A count for a small badge: 0 → "" (no badge), 1,000 or more → "999+". */
export function capCount(n: number): string {
  if (!Number.isFinite(n) || n < 0) throw new RangeError('capCount: the count must be zero or more');
  return n === 0 ? '' : n > COUNT_CAP ? `${COUNT_CAP}+` : formatInternational(n);
}

/** "Needs you, 10,000 items" / "Needs you, nothing waiting": the badge's name, with the full count. */
export function countName(label: string, n: number, noun: [singular: string, plural: string] = ['item', 'items']): string {
  return n === 0 ? `${label}, nothing waiting` : `${label}, ${formatInternational(n)} ${n === 1 ? noun[0] : noun[1]}`;
}

/**
 * A long link cut in the middle, keeping the site and the file name: "example.org/…/converter-efficiency-…pdf".
 * The cut falls at a slash; a file name over `fileMax` characters keeps its start and its extension.
 */
export function cutLink(url: string, fileMax = 24): string {
  const bare = url.replace(/^[a-z]+:\/\//i, '').replace(/\/$/, '');
  const parts = bare.split('/');
  let file = parts[parts.length - 1]!;
  if (file.length > fileMax) {
    const dot = file.lastIndexOf('.');
    const ext = dot > 0 && file.length - dot <= 6 ? file.slice(dot) : '';
    file = `${file.slice(0, fileMax - 2 - ext.length)}…${ext}`;
  }
  if (parts.length > 2) return `${parts[0]}/…/${file}`;
  return parts.length === 2 ? `${parts[0]}/${file}` : file;
}

/** Editors see a warning on a title from this many characters (RULES 12). Page titles never clamp. */
export const LONG_TITLE_AT = 120;

/** The editor's long-title warning, or '' under the limit: "142 characters. Aim for 120 or fewer." */
export function longTitleWarning(title: string, at = LONG_TITLE_AT): string {
  const n = [...title.trim()].length;
  return n >= at ? `${formatInternational(n)} characters. Aim for ${at} or fewer.` : '';
}

/** Shared words for clamped text and gaps on cards. */
export const CLAMP = {
  fullTitle: 'Full title',
  closeFullTitle: 'Close full title',
  fullValue: (v: string) => `Full value: ${v}`,
  fullLink: (url: string) => `Source link: ${url}`,
  noSourceYet: 'No source yet',
  source: 'Source',
  testDate: 'Test date',
  owner: 'Owner',
} as const;

/* ---------- Figure-first parts (VaBand, VaCard, VaKeyFigure, VaFront) ---------- */

/** Words for the figure card, the light opening band, the key figure's note and the evidence matrix. */
export const FIGURES = {
  noFigure: 'No measured figure',
  doesNotEstablish: 'Does not establish',
  itDoesNotEstablish: 'It does not establish',
  counts: 'Counts',
  from: 'From',
  doesNotShow: 'Does not show',
  findingN: (n: number) => `finding ${n}`,
  findings: (n: number) => (n === 1 ? '1 finding' : `${n} findings`),
  all: (n: number) => `All ${n}`,
  area: 'Area',
  none: 'none',
  notRanked: 'Kinds of evidence sit side by side; they are not ranked.',
  bar: (value: string, scale: string) => `Bar from ${scale}, filled to ${value}`,
  views: { list: 'List', matrix: 'Evidence matrix' },
  view: 'View',
} as const;

/* ---------- A drawing wider than its column ---------- */

/** A drawing that keeps its size and scrolls sideways in its own frame (the sites' phone pages). */
export const SCROLL_FRAME = {
  hint: 'Scroll sideways to see all of it →',
  label: 'The drawing, scrolls sideways',
} as const;

/* ---------- Empty states ---------- */

export interface EmptyText {
  title: string;
  body: string;
  /** The way forward, named by its result. */
  action?: string;
}

export const EMPTY = {
  noMatches: (): EmptyText => ({ title: 'No findings match these filters', body: 'Remove a filter or pick another area.', action: 'Clear the filters' }),
  noResults: (query: string): EmptyText => ({ title: `Nothing found for "${query}"`, body: 'Try a shorter search or another word for the same thing.' }),
  noSource: (): EmptyText => ({ title: 'No source answers this yet', body: 'If you know one, tell us and we will look.', action: ACTION_LABELS.suggestSource }),
  quietWeek: (): EmptyText => ({ title: 'Nothing moved this week', body: 'No finding changed and no source was added.' }),
  noDrafts: (): EmptyText => ({ title: 'No drafts', body: 'Start a finding and it appears here until it is published.' }),
  noComments: (): EmptyText => ({ title: 'No comments yet', body: 'Comments and objections on this finding appear here.' }),
  noSaved: (): EmptyText => ({ title: 'Nothing saved yet', body: 'Saved findings appear here.' }),
} as const;

/* ---------- "Updated" bands and other change marks ---------- */

export const UPDATED = {
  /** The band on a superseded finding and its share image. */
  band: (date: string) => `Updated · ${date}`,
  /** The same band where a board writes it without the dot (the replay's published page). */
  bandPlain: (date: string) => `Updated ${date}`,
  /** A real count replaced an example, in place. */
  wasExample: 'Updated · was example',
  /** Real counts arrive all at once, with this note. */
  countsUpdated: (date: string) => `Counts updated ${date}`,
  /** The pinned note for readers who saw the earlier meaning. */
  whatChanged: 'What changed',
  /** A dismissed "What changed" note folds to this small link. */
  link: 'Updated',
  /** Earlier approvals on a new version. */
  approvedVersion: (v: number | string) => `approved v${v}`,
  /** Cards in progress under rules that have since changed. */
  olderRules: 'older rules',
  /** Kept steps in a rerun. */
  fromRun: (n: number) => `from run ${n}`,
  /** Skipped stops and tutorial steps, back at the end. */
  skippedEarlier: 'skipped earlier',
  /** After a sort. Clears on the next action. */
  movedUp: (n: number) => `Moved up ${n}`,
  movedDown: (n: number) => `Moved down ${n}`,
  /** A picked panel that moved with a sort. */
  nowPlace: (place: number) => `now ${ordinal(place)}`,
} as const;

/* ---------- Other shared marks ---------- */

export const MARKS = {
  example: 'example',
  exampleSplit: 'Example split',
  draftTranslation: 'Draft translation',
  locked: 'Locked',
  mixed: 'Mixed',
  broken: 'broken',
  notMeasured: 'not measured',
  hiddenByFilter: 'hidden by filter',
  checkDue: 'Check due',
  noCurrentReading: 'No current reading',
  lastKnown: (time: string) => `Last known · ${time}`,
  startDateNotAgreed: 'Start date not agreed',
  lowerIsBetter: 'Lower is better',
  zoomed: 'Zoomed, not to full scale',
  startsAt: (n: string | number) => `Starts at ${n}`,
  atMost: (n: string | number) => `at most ${n}`,
  beyondScale: (value: string) => `beyond scale · ${value}`,
  ruledOut: 'Ruled out',
  /** The picked part says so in every theme; its fill and edge are extra (FpDarkWorkspace, FpPitchWorkspace). */
  picked: 'Picked',
  /** "Outside the stated range" is never a shape alone: the hollow diamond carries these words (FpDarkFinding). */
  outsideRange: 'Outside range',
  noLongerNeeded: (role: string) => `No longer needed · approved by ${role}`,
  heldOutOfView: (n: number) => `${n} held ${n === 1 ? 'part' : 'parts'} out of view · ${ACTION_LABELS.showHeldParts}`,
  selectionCleared: 'Selection cleared: the filter changed',
  ofAll: (n: number) => `of ${n} in all areas`,
  /** Fan chart bands. */
  halfOfOutcomes: 'half of outcomes',
  nineInTen: '9 in 10 outcomes',
  drawsLandHere: '9 in 10 draws land here',
  /** Overlap of all three outcomes. Never "stronger". */
  broader: 'broader',
} as const;

/* ---------- Node editor ---------- */

export const FLOW = {
  /** The way out of the "Connect to…" list and the refused-drop proposal: nothing changes. */
  keepLinks: 'Keep the links as they are',
  notLinked: (why: string) => `Not linked. ${why}`,
  /** A refused drop offers its fix as a proposal (RULES 11). */
  proposal: 'Proposal',
  stepBetween: (step: string, a: string, b: string) => `Adds ${step} between ${a} and ${b}, with both links.`,
  addedBetween: (step: string, a: string, b: string) => `Added ${step} between ${a} and ${b}.`,
  undone: 'Undone: the links are as they were.',
  notAllowed: (why: string) => `Not allowed: ${why}`,
} as const;

/* ---------- Tablet, split view and zoom (Rs boards) ---------- */
// In layout-words.ts, re-exported here so only the entries that use these words carry them.
export { LAYOUT, STEP_STATES, FLOW_PARTS } from './layout-words';

/* ---------- Duration in words ---------- */

/**
 * A duration for readers, from minutes. Under a minute: "less than a minute". Under an hour: "about 45 minutes".
 * From 60 minutes it switches to hours: "about 1 hour 10 minutes", "about 2 hours".
 */
export function durationInWords(minutes: number): string {
  if (!Number.isFinite(minutes) || minutes < 0) throw new RangeError('durationInWords: minutes must be a number of zero or more');
  const m = Math.round(minutes);
  if (m < 1) return 'less than a minute';
  if (m < 60) return `about ${m} ${m === 1 ? 'minute' : 'minutes'}`;
  const h = Math.floor(m / 60);
  const rest = m % 60;
  const hours = `${h} ${h === 1 ? 'hour' : 'hours'}`;
  return rest === 0 ? `about ${hours}` : `about ${hours} ${rest} ${rest === 1 ? 'minute' : 'minutes'}`;
}

/* ---------- Share in words ---------- */
// In share-words.ts, re-exported here.
export { shareInWords } from './share-words';

/* ---------- Numbers: Indian (lakh, crore) and international ---------- */

/**
 * The surface's audience sets the format: Indian for L&T surfaces, international otherwise. One format at a time.
 * Digit grouping reuses the charts' `formatNumber` (exported from the package root), so tables, charts and text agree.
 */
export type NumberAudience = NumberFormat;

export const LAKH = 100_000;
export const CRORE = 10_000_000;
/** 1 lakh crore (10^12): "₹1 lakh crore" in prose and key figures. */
export const LAKH_CRORE = 1_000_000_000_000;

/** Group digits the Indian way: 440000 → "4,40,000"; 12345678 → "1,23,45,678". At most `digits` decimals (default 2). */
export function formatIndian(n: number, digits = 2): string {
  return formatNumber(n, 'indian', digits);
}

/** Group digits in threes: 440000 → "440,000". At most `digits` decimals (default 2). */
export function formatInternational(n: number, digits = 2): string {
  return formatNumber(n, 'international', digits);
}

function trim(n: number, decimals: number): string {
  return String(Number(n.toFixed(decimals)));
}

/**
 * A big number in words for the audience, rounded to `decimals` (default 1).
 * Indian: 440000 → "4.4 lakh", 320000000 → "32 crore", 1e12 → "1 lakh crore" (prose and key figures; tables keep a
 * crore column with Indian grouping). International: 440000 → "440 thousand", 4400000 → "4.4 million", 1e12 →
 * "1 trillion". Below 1 lakh (Indian) or 1,000 (international) the digits are grouped instead. Negatives use the
 * true minus (−).
 */
export function numberInWords(n: number, audience: NumberAudience, decimals = 1): string {
  const a = Math.abs(n);
  const sign = n < 0 ? MINUS : '';
  if (audience === 'indian') {
    if (a >= LAKH_CRORE) return `${sign}${formatIndian(Number(trim(a / LAKH_CRORE, decimals)))} lakh crore`;
    if (a >= CRORE) return `${sign}${formatIndian(Number(trim(a / CRORE, decimals)))} crore`;
    if (a >= LAKH) return `${sign}${trim(a / LAKH, decimals)} lakh`;
    return formatIndian(n);
  }
  if (a >= 1e12) return `${sign}${formatInternational(Number(trim(a / 1e12, decimals)))} trillion`;
  if (a >= 1e9) return `${sign}${trim(a / 1e9, decimals)} billion`;
  if (a >= 1e6) return `${sign}${trim(a / 1e6, decimals)} million`;
  if (a >= 1e3) return `${sign}${trim(a / 1e3, decimals)} thousand`;
  return formatInternational(n);
}

/** Rupees in words: rupeesInWords(1e12, 'indian') → "₹1 lakh crore"; a fall reads "−₹2.8 crore". */
export function rupeesInWords(n: number, audience: NumberAudience, decimals = 1): string {
  const w = numberInWords(Math.abs(n), audience, decimals);
  return `${n < 0 ? MINUS : ''}₹${w}`;
}

/**
 * A long number for a key figure: the short form in words, and the full digits that sit under it (RULES 8). Below
 * 10 lakh (Indian) or 1 million (international) the digits are short enough, so `full` is null.
 */
export function figureInWords(n: number, audience: NumberAudience, prefix = ''): { short: string; full: string | null } {
  const a = Math.abs(n);
  const sign = n < 0 ? MINUS : '';
  const digits = `${sign}${prefix}${formatNumber(a, audience, 0)}`;
  if (a < 1e6) return { short: `${sign}${prefix}${formatNumber(a, audience)}`, full: null };
  return { short: `${sign}${prefix}${numberInWords(a, audience)}`, full: digits };
}

/** A rupee range in crore: rupeeCroreRange(32, 58) → "₹32–58 crore". Inputs are already in crore. */
export function rupeeCroreRange(lowCrore: number, highCrore: number): string {
  if (lowCrore > highCrore) throw new RangeError('rupeeCroreRange: low must not be above high');
  return `₹${formatIndian(lowCrore)}–${formatIndian(highCrore)} crore`;
}

/* ---------- small helpers ---------- */

function capital(s: string): string {
  return s ? s[0].toUpperCase() + s.slice(1) : s;
}

function ordinal(n: number): string {
  const t = n % 100;
  if (t >= 11 && t <= 13) return `${n}th`;
  return `${n}${({ 1: 'st', 2: 'nd', 3: 'rd' } as Record<number, string>)[n % 10] ?? 'th'}`;
}

/* ---------- Display options: density and contrast ---------- */
// In display-words.ts, re-exported here so only the entries that use these words carry them.
export { DISPLAY, ACCORDION, ODDS } from './display-words';

/* ---------- Agent controls and admin (`signal-desk-ui/admin`) ---------- */
// In admin-words.ts, re-exported here so only the entries that use these words carry them.
export { ALWAYS_FOR_TASK_MAX_DAYS, ROTATION_GRACE, ADMIN } from './admin-words';
export type { RotationGrace } from './admin-words';

/* ---------- Vendored subset re-exports (pinned to 86c6dbc7) ---------- */
export { FOUNDATIONS } from './foundations-words';
export { FIGURE_LABEL } from './figure-words';
export type { FigureSure } from './figure-words';

/* ---------- Lectures ---------- */

/** "lecture" for a single lecture ("1", "9"), "lectures" for a list or a range ("2 and 6", "12 to 16", "1, 2 and 11"). */
export function lectureWord(lec: string): 'lecture' | 'lectures' {
  return /\b(?:and|to)\b|,|\bchapters\b/.test(lec) ? 'lectures' : 'lecture';
}

/** "lecture 1", "lectures 2 and 6": the lectures a unit holds, named with the right number. */
export function lectureLabel(lec: string): string {
  return `${lectureWord(lec)} ${lec}`;
}
