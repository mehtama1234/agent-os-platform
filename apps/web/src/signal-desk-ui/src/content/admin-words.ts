/* The shared words of one area, kept in their own module and re-exported from words.ts, so only the entries that use them carry them (WORDS.md). */

import { shareInWords } from './share-words';

/* ---------- Agent controls and admin (`signal-desk-ui/admin`) ---------- */

/** "Always for this task" never outlives the task, and ends after this many days in any case. */
export const ALWAYS_FOR_TASK_MAX_DAYS = 30;

/** Grace choices when a key or signing secret is rotated: the old one keeps working this long. 7 days is the most. */
export const ROTATION_GRACE = [
  { value: '1h', label: '1 hour', hours: 1 },
  { value: '24h', label: '24 hours', hours: 24 },
  { value: '7d', label: '7 days', hours: 168 },
] as const;
export type RotationGrace = (typeof ROTATION_GRACE)[number]['value'];

export const ADMIN = {
  /** The fixed dots in a masked key: never as many as the hidden characters. */
  keyDots: '••••',
  redacted: '[REDACTED]',
  maskedKey: (last4: string) => `Key ending in ${last4.split('').join(' ')}`,
  storedTick: "I've put it somewhere safe, such as the team's password store",
  shownOnce: "Copy it now, it won't be shown again",
  hideKey: 'Done, hide the key',
  notStoredYet: 'Tick the box first: once this closes, the full key cannot be shown again.',
  copyKey: 'Copy key',
  copied: 'Copied',
  agreed: (date: string) => `Agreed ${date}`,
  ownerOnly: 'Owner only',
  viewingAs: (role: string) => `Viewing as ${role}`,
  logged: 'Logged.',
  pickReason: 'Pick a reason',
  reasonFirst: 'Pick a reason first. It goes to the audit log.',
  /** Bulk changes that remove access: the reason is picked from this list. */
  removeAccessReasons: ['Left the team', 'Moved to another project', 'Access no longer needed', 'Other, noted in the log'],
  raiseReasons: ['Quarterly review week', 'One-off source check', 'Other, noted in the log'],
  overrideReasons: ['Source added outside the tool', 'Agreed in review meeting', 'Other, noted in the log'],
  /* Tool permissions */
  allowOnce: 'Allow once',
  alwaysForTask: 'Always for this task',
  neverInTask: 'Never in this task',
  sendToOwner: 'Send to the Owner to approve',
  touches: 'Touches',
  reaches: 'Reaches',
  sheetNote: 'On phones the reach rings become the "Reaches" line. Closing the sheet leaves the request waiting; nothing runs.',
  asksOwnerApproves: 'Always asks · Owner approves',
  viewAs: (role: string) => `View as ${role}`,
  switchTo: (role: string, other: string) => `Viewing as ${role}. Switch to ${other}`,
  alwaysAsks: 'This tool always asks; it can’t be set to always.',
  alwaysOwnerOnly: 'Only the Owner can grant always for a write.',
  alwaysEnds: (task: string) => `Ends when “${task}” ends, or after ${ALWAYS_FOR_TASK_MAX_DAYS} days at most.`,
  revoke: 'Revoke',
  undoRevoke: 'Undo revoke',
  cantChange: "Can't be changed",
  /* Usage */
  usedWords: (used: number, limit: number) => (used >= limit ? 'All used' : used === 0 ? 'None used yet' : `${shareInWords(used, limit).replace(/^./, (c) => c.toUpperCase())} used`),
  noticeAt: 'Notice at 4 in 5',
  limitReached: (resets: string) => `The limit is reached. New runs wait until ${resets}. Runs already going finish their current step, then pause. Nothing is lost, and reading published pages still works.`,
  raiseOwnerOnly: 'Only the Owner can raise the limit, with a reason. It is logged.',
  /* Runs */
  runStates: { running: 'Running', waiting: 'Waiting', held: 'Held', paused: 'Paused', done: 'Done', stopped: 'Stopped' },
  needsYou: 'Needs you',
  waitingOnOthers: 'Waiting on others',
  nothingWaiting: 'Nothing is waiting on you.',
  keepRunning: 'Keep it running',
  stopRun: 'Stop the run',
  pauseAfterStep: 'Pause after this step',
  closeTrace: 'Close the trace',
  /* Prompts */
  checksPassed: (k: number, n: number) => `Passes ${k} of ${n} checks`,
  notForPublishing: 'Usable for drafts. It can’t be used for publishing until it passes every check.',
  archiveIt: { keep: 'Keep it', confirm: 'Archive it' },
  /* Sources and model */
  draftsNever: 'Drafts never appear: the assistant reads published pages only',
  onlyThese: 'Only these sources',
  tryIt: 'Try it',
  tryItCost: 'The example answer runs again only when you press Try it; each run uses work units.',
  goBackToSaved: 'Go back to saved',
  saveSettings: 'Save settings',
  modelExample: 'Model names are generic examples, not products.',
  /* Guardrails */
  releasedByOwner: 'Released by the Owner',
  keepHold: 'Keep the hold',
  overrideAndLog: 'Override and log it',
  /* People */
  soleOwner: (who: string) => `${who} is the only Owner`,
  soleOwnerBody: (act: string) => `You can't ${act} yet. With no Owner, nobody could change roles or approve a publish. Hand the Owner role to another active person first.`,
  /* Connectors */
  connectorStates: { on: 'Connected', attention: 'Needs attention', off: 'Off' },
  secondRole: 'This connector writes, so a second role must approve turning it on.',
  phoneHead: 'Connectors',
  phoneSub: { attention: 'Access ran out · fix', off: 'Off · connect' },
  phoneNote: 'The whole row opens the details as a full screen; the map becomes a list under each source.',
  checkDueReaders: (days: number) => `Readers see "Check due" after ${days} days of "Needs attention".`,
  /* Webhooks and keys */
  signedNote: 'Every delivery is signed so the other side can check it came from us.',
  graceLegend: 'Keep the old one working for',
  /* Retention */
  nothingRemovedUntilSave: 'Nothing is removed until you save.',
  /* Voice / actor consent ledger */
  consent: {
    caption: 'Consent grant audit ledger',
    columns: { actor: 'Role', scope: 'Scope', status: 'Status', granted: 'Granted', expires: 'Expires', signature: 'Signature', action: 'Action' },
    states: { active: 'Active', revoked: 'Revoked', expired: 'Expired' },
    revokeAction: 'Revoke grant',
    revokeFor: (role: string, scope: string) => `Revoke grant for ${role} (${scope})`,
    dialogTitle: 'Revoke this consent grant?',
    dialogBody: (role: string, scope: string) => `Revoking blocks further ${scope} access for ${role} immediately. The revocation stays in the audit log.`,
    keepGrant: 'Keep grant',
    revokeNow: 'Revoke now',
    revokedNotice: (role: string, scope: string) => `Grant revoked for ${role} (${scope}). Logged.`,
    grantButton: 'Record grant',
    empty: 'No consent grants on record.',
    noExpiry: 'No end date',
  },
} as const;
