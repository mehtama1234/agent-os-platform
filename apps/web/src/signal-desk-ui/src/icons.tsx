import type { ReactElement, ReactNode } from 'react';
import { cx } from './utils';

/** The icon set's groups, in gallery order. */
export const ICON_GROUPS = ['Actions', 'Arrows', 'Status and evidence', 'Data', 'People and roles', 'Media', 'Devices and field', 'Misc'] as const;
export type IconGroup = (typeof ICON_GROUPS)[number];

interface IconDef {
  group: IconGroup;
  /** Other words a reader might search for. */
  keywords: string;
  body: ReactNode;
}

const def = (group: IconGroup, keywords: string, body: ReactNode): IconDef => ({ group, keywords, body });

/**
 * Line icons on a 24-unit grid: stroke 2, round caps and joins, drawn in currentColor, with no fill except where
 * the fill is the meaning (the dots of "more", the dark half of "theme"). Drawn from the canvas boards.
 * Pair an icon with words; an icon alone needs a label.
 */
const ICONS = {
  /* Actions */
  copy: def('Actions', 'duplicate clipboard', <><rect x="9" y="9" width="11" height="11" rx="2" /><path d="M15 9V6a2 2 0 0 0-2-2H6a2 2 0 0 0-2 2v7a2 2 0 0 0 2 2h3" /></>),
  link: def('Actions', 'url chain source link', <path d="M10 14a4 4 0 0 0 6 0l3-3a4 4 0 0 0-6-6l-1 1M14 10a4 4 0 0 0-6 0l-3 3a4 4 0 0 0 6 6l1-1" />),
  share: def('Actions', 'send pass on', <><circle cx="18" cy="5" r="2.5" /><circle cx="6" cy="12" r="2.5" /><circle cx="18" cy="19" r="2.5" /><path d="M8.2 10.8l7.6-4.4M8.2 13.2l7.6 4.4" /></>),
  download: def('Actions', 'save export', <path d="M12 4v11M7 10l5 5 5-5M5 20h14" />),
  upload: def('Actions', 'add file import', <path d="M12 15V4M7 9l5-5 5 5M5 20h14" />),
  edit: def('Actions', 'pencil change write', <path d="M4 20h4L19 9l-4-4L4 16v4zM13.5 6.5l4 4" />),
  remove: def('Actions', 'minus take out', <><circle cx="12" cy="12" r="9" /><path d="M8 12h8" /></>),
  trash: def('Actions', 'delete remove bin', <path d="M5 7h14M10 11v6M14 11v6M6 7l1 13h10l1-13M9 7V4h6v3" />),
  undo: def('Actions', 'back revert', <path d="M9 14 4 9l5-5M4 9h10a6 6 0 0 1 0 12h-3" />),
  redo: def('Actions', 'again forward', <path d="m15 14 5-5-5-5M20 9H10a6 6 0 0 0 0 12h3" />),
  search: def('Actions', 'find look', <><circle cx="11" cy="11" r="6.5" /><path d="M16 16l4.5 4.5" /></>),
  searchEmpty: def('Actions', 'no results nothing found', <><circle cx="11" cy="11" r="6.5" /><path d="M16 16l4.5 4.5M8.5 11h5" /></>),
  filter: def('Actions', 'narrow funnel', <path d="M4 5h16l-6 7.5V19l-4 2v-8.5L4 5z" />),
  sort: def('Actions', 'order up down', <path d="M8 4v16M4 8l4-4 4 4M16 20V4M12 16l4 4 4-4" />),
  more: def('Actions', 'menu dots options overflow', <><circle cx="5" cy="12" r="1.5" fill="currentColor" /><circle cx="12" cy="12" r="1.5" fill="currentColor" /><circle cx="19" cy="12" r="1.5" fill="currentColor" /></>),
  menu: def('Actions', 'hamburger navigation', <path d="M4 7h16M4 12h16M4 17h16" />),
  close: def('Actions', 'dismiss x cross', <path d="M6 6l12 12M18 6 6 18" />),
  thumbUp: def('Actions', 'useful good feedback like', <path d="M7 10v10H4V10h3zM7 10l4-7a2 2 0 0 1 3 2l-1 4h5.5a2 2 0 0 1 2 2.4l-1.4 7A2 2 0 0 1 17.1 20H7" />),
  thumbDown: def('Actions', 'not useful bad feedback', <path d="M7 14V4H4v10h3zM7 14l4 7a2 2 0 0 0 3-2l-1-4h5.5a2 2 0 0 0 2-2.4l-1.4-7A2 2 0 0 0 17.1 4H7" />),
  plus: def('Actions', 'add new', <path d="M12 5v14M5 12h14" />),
  minus: def('Actions', 'less fewer', <path d="M5 12h14" />),
  expand: def('Actions', 'full screen bigger open', <path d="M14 4h6v6M10 20H4v-6M20 4l-6.5 6.5M4 20l6.5-6.5" />),
  collapse: def('Actions', 'exit full screen smaller close', <path d="M4 14h6v6M20 10h-6V4M10 14l-6 6M14 10l6-6" />),
  retry: def('Actions', 'refresh reload again', <path d="M20 12a8 8 0 1 1-2.3-5.7M20 4v5h-5" />),
  bookmark: def('Actions', 'save keep', <path d="M6 3h12v18l-6-4-6 4z" />),
  saved: def('Actions', 'bookmark kept', <path d="M7 4h10v16l-5-4-5 4V4z" />),
  checkBox: def('Actions', 'tick done select', <path d="M4 4h16v16H4zM8 12l3 3 5-6" />),
  pin: def('Actions', 'tack stick keep top', <path d="M12 17v5M9 4h6l1 6 3 2v2H5v-2l3-2z" />),
  unpin: def('Actions', 'detach unstick', <path d="M12 17v5M9 4h6l1 6 3 2v2H5v-2l3-2zM3 3l18 18" />),
  archive: def('Actions', 'box store file away', <><rect x="3" y="4" width="18" height="4" rx="1" /><path d="M5 8v11a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2V8M10 12h4" /></>),
  externalLink: def('Actions', 'open new tab outside url', <path d="M14 4h6v6M10 14 20 4M18 13v5a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h5" />),
  send: def('Actions', 'submit message paper plane', <path d="M21 3 10 14M21 3l-7 18-4-7-7-4z" />),
  reply: def('Actions', 'respond answer back', <path d="M9 14 4 9l5-5M4 9h10a6 6 0 0 1 6 6v4" />),
  forward: def('Actions', 'pass on relay next', <path d="m15 14 5-5-5-5M20 9H10a6 6 0 0 0-6 6v4" />),
  zoomIn: def('Actions', 'magnify bigger closer', <><circle cx="11" cy="11" r="6.5" /><path d="M16 16l4.5 4.5M11 8v6M8 11h6" /></>),
  zoomOut: def('Actions', 'smaller farther', <><circle cx="11" cy="11" r="6.5" /><path d="M16 16l4.5 4.5M8 11h6" /></>),
  maximize: def('Actions', 'full window frame', <path d="M8 4H4v4M16 4h4v4M8 20H4v-4M16 20h4v-4" />),
  minimize: def('Actions', 'shrink window frame', <path d="M4 8h4V4M20 8h-4V4M4 16h4v4M20 16h-4v4" />),
  eye: def('Actions', 'show reveal visible', <><path d="M2 12s3.5-7 10-7 10 7 10 7-3.5 7-10 7S2 12 2 12z" /><circle cx="12" cy="12" r="2.5" /></>),
  eyeOff: def('Actions', 'hide conceal redact private', <path d="M3 3l18 18M10.6 10.6a2.5 2.5 0 0 0 3.4 3.4M9.9 5.2A10.4 10.4 0 0 1 12 5c6.5 0 10 7 10 7a17.5 17.5 0 0 1-3.3 4.3M6.2 6.2A17.2 17.2 0 0 0 2 12s3.5 7 10 7c1.6 0 3-.4 4.3-1" />),
  grip: def('Actions', 'drag reorder handle sort', <><circle cx="9" cy="6" r="1.2" fill="currentColor" /><circle cx="15" cy="6" r="1.2" fill="currentColor" /><circle cx="9" cy="12" r="1.2" fill="currentColor" /><circle cx="15" cy="12" r="1.2" fill="currentColor" /><circle cx="9" cy="18" r="1.2" fill="currentColor" /><circle cx="15" cy="18" r="1.2" fill="currentColor" /></>),
  sliders: def('Actions', 'tune adjust controls', <><path d="M4 20v-7M4 9V4M12 20v-9M12 7V4M20 20v-5M20 11V4M2 13h4M10 7h4M18 15h4" /></>),
  funnelOff: def('Actions', 'clear filter reset narrow', <path d="M3 3l18 18M5 5h15l-5.5 6.8M10 14.5V21l4-2v-3.5" />),
  duplicate: def('Actions', 'clone copy stack', <><rect x="8" y="8" width="12" height="12" rx="2" /><path d="M16 8V6a2 2 0 0 0-2-2H6a2 2 0 0 0-2 2v8a2 2 0 0 0 2 2h2M14 11v6M11 14h6" /></>),
  refresh: def('Actions', 'sync reload cycle', <path d="M20 7v5h-5M4 17v-5h5M5.6 9A7.5 7.5 0 0 1 19 8l1 4M18.4 15A7.5 7.5 0 0 1 5 16l-1-4" />),

  /* Arrows */
  back: def('Arrows', 'previous left arrow', <path d="M19 12H5M11 6l-6 6 6 6" />),
  arrowRight: def('Arrows', 'next forward go', <path d="M5 12h14M13 6l6 6-6 6" />),
  arrowUp: def('Arrows', 'top rise', <path d="M12 19V5M6 11l6-6 6 6" />),
  arrowDown: def('Arrows', 'bottom fall lower', <path d="M12 5v14M6 13l6 6 6-6" />),
  chevronLeft: def('Arrows', 'previous back', <path d="M15 6l-6 6 6 6" />),
  chevronRight: def('Arrows', 'next forward', <path d="M9 6l6 6-6 6" />),
  chevronDown: def('Arrows', 'open expand', <path d="M6 9l6 6 6-6" />),
  chevronUp: def('Arrows', 'close collapse', <path d="M6 15l6-6 6 6" />),
  chevronsLeft: def('Arrows', 'first start jump back', <path d="m11 6-6 6 6 6M18 6l-6 6 6 6" />),
  chevronsRight: def('Arrows', 'last end jump forward', <path d="m6 6 6 6-6 6M13 6l6 6-6 6" />),
  cornerDownRight: def('Arrows', 'nested child indent reply', <path d="M5 5v7a3 3 0 0 0 3 3h11M15 11l4 4-4 4" />),
  moveVertical: def('Arrows', 'reorder swap up down', <path d="M12 4v16M8 8l4-4 4 4M8 16l4 4 4-4" />),
  trendUp: def('Arrows', 'increase growth rise', <path d="m4 17 6-6 4 4 6-7M15 8h5v5" />),
  trendDown: def('Arrows', 'decrease drop decline', <path d="m4 7 6 6 4-4 6 7M15 16h5v-5" />),

  /* Status and evidence */
  source: def('Status and evidence', 'book reference public evidence', <path d="M3 5h6a3 3 0 0 1 3 3v12a2 2 0 0 0-2-2H3zM21 5h-6a3 3 0 0 0-3 3v12a2 2 0 0 1 2-2h7z" />),
  document: def('Status and evidence', 'paper file page report', <><path d="M6 3h9l4 4v14H6z" /><path d="M14 3v5h5M9 12h6M9 16h6" /></>),
  reading: def('Status and evidence', 'our reading eye view', <><path d="M2 12s3.5-7 10-7 10 7 10 7-3.5 7-10 7S2 12 2 12z" /><circle cx="12" cy="12" r="3" /></>),
  proposal: def('Status and evidence', 'our proposal idea bulb', <path d="M9 18h6M10 21h4M12 3a6 6 0 0 0-3.5 10.9c.6.5 1 1.2 1 2V16h5v-.1c0-.8.4-1.5 1-2A6 6 0 0 0 12 3z" />),
  example: def('Status and evidence', 'illustrative sample not real', <><rect x="4" y="4" width="16" height="16" rx="2" strokeDasharray="2 3" /><path d="M9 12h6" /></>),
  info: def('Status and evidence', 'about note', <><circle cx="12" cy="12" r="9" /><path d="M12 11v5M12 7.5v.5" /></>),
  warning: def('Status and evidence', 'caution limit', <><path d="M12 3 2 20h20L12 3z" /><path d="M12 10v4M12 17v.5" /></>),
  alert: def('Status and evidence', 'attention field error', <><circle cx="12" cy="12" r="9" /><path d="M12 7v6M12 16.5v.5" /></>),
  error: def('Status and evidence', 'failed wrong', <><circle cx="12" cy="12" r="9" /><path d="M9 9l6 6M15 9l-6 6" /></>),
  held: def('Status and evidence', 'hold stop paused finding', <path d="M8 3h8l5 5v8l-5 5H8l-5-5V8zM8 12h8" />),
  check: def('Status and evidence', 'tick done checked yes', <path d="M5 12.5l4.5 4.5L19 7.5" />),
  notChecked: def('Status and evidence', 'unchecked not yet open dashed', <circle cx="12" cy="12" r="9" strokeDasharray="3 3" />),
  tag: def('Status and evidence', 'label tag status', <><path d="M20 12l-8 8-9-9V3h8z" /><circle cx="7.5" cy="7.5" r="1.5" /></>),
  notEstablished: def('Status and evidence', 'does not establish no', <><circle cx="12" cy="12" r="9" /><path d="M6 6l12 12" /></>),
  locked: def('Status and evidence', 'lock private closed padlock', <><rect x="5" y="11" width="14" height="10" rx="2" /><path d="M8 11V7a4 4 0 0 1 8 0v4M12 15v2" /></>),
  unlocked: def('Status and evidence', 'open public padlock access', <><rect x="5" y="11" width="14" height="10" rx="2" /><path d="M8 11V7a4 4 0 0 1 7.6-1.7M12 15v2" /></>),
  shield: def('Status and evidence', 'guardrail safety policy', <path d="M12 3 4 6v6c0 5 3.4 8 8 9 4.6-1 8-4 8-9V6z" />),
  shieldCheck: def('Status and evidence', 'verified safe checked policy', <path d="M12 3 4 6v6c0 5 3.4 8 8 9 4.6-1 8-4 8-9V6zM9 12l2 2 4-4" />),
  shieldAlert: def('Status and evidence', 'policy warning breach', <path d="M12 3 4 6v6c0 5 3.4 8 8 9 4.6-1 8-4 8-9V6zM12 8v4M12 15.5v.5" />),
  flag: def('Status and evidence', 'mark review attention', <path d="M5 21V4h11l-2 4.5L16 13H5" />),
  scale: def('Status and evidence', 'balance weigh compare rubric', <path d="M12 4v16M7 20h10M4 8h16M6 8l-2.5 5.5a3 3 0 0 0 5 0zM18 8l-2.5 5.5a3 3 0 0 0 5 0z" />),
  quote: def('Status and evidence', 'excerpt verbatim passage', <path d="M9 8H5v5h4v2a3 3 0 0 1-3 3M19 8h-4v5h4v2a3 3 0 0 1-3 3" />),
  citation: def('Status and evidence', 'footnote reference bracket', <path d="M7 5H4v14h3M17 5h3v14h-3M10 9h4M12 9v6" />),
  history: def('Status and evidence', 'versions changelog past audit', <path d="M4 12a8 8 0 1 0 2.3-5.7L4 8.5M4 4v4.5h4.5M12 8v4.5l3 1.5" />),
  diff: def('Status and evidence', 'compare changes added removed', <path d="M12 4v8M8 8h8M8 18h8" />),
  verified: def('Status and evidence', 'confirmed badge seal', <><circle cx="12" cy="12" r="9" /><path d="M8.5 12.5 11 15l4.5-5.5" /></>),
  ban: def('Status and evidence', 'blocked refused disallowed', <><circle cx="12" cy="12" r="9" /><path d="M5.6 5.6 18.4 18.4" /></>),

  /* Data */
  chart: def('Data', 'bars graph', <path d="M4 4v16h16M8 16v-4M12 16V8M16 16v-6" />),
  lineChart: def('Data', 'series trend plot', <path d="M4 4v16h16M7 15l4-5 3 3 5-6" />),
  pieChart: def('Data', 'share split proportion', <><path d="M20 12a8 8 0 1 1-8-8v8z" /><path d="M15 4.6A8 8 0 0 1 19.4 9H15z" /></>),
  scatter: def('Data', 'dots correlation plot', <><path d="M4 4v16h16" /><circle cx="9" cy="14" r="1.2" fill="currentColor" /><circle cx="13" cy="11" r="1.2" fill="currentColor" /><circle cx="16" cy="7" r="1.2" fill="currentColor" /><circle cx="17" cy="14" r="1.2" fill="currentColor" /></>),
  treemap: def('Data', 'boxes area hierarchy', <><rect x="3" y="4" width="18" height="16" rx="1.5" /><path d="M12 4v16M12 12h9M3 13h9" /></>),
  table: def('Data', 'grid rows columns', <><rect x="3" y="4" width="18" height="16" rx="2" /><path d="M3 10h18M3 15h18M10 4v16" /></>),
  map: def('Data', 'place location', <path d="M9 4 3 6v14l6-2 6 2 6-2V4l-6 2-6-2zM9 4v14M15 6v14" />),
  flow: def('Data', 'sankey merge stream', <path d="M3 6h4c5 0 5 6 10 6h4M3 18h4c5 0 5-6 10-6" />),
  node: def('Data', 'point hub network', <><circle cx="12" cy="12" r="4" /><path d="M12 3v5M12 16v5M3 12h5M16 12h5" /></>),
  edge: def('Data', 'connection link network', <><circle cx="5.5" cy="18.5" r="2.5" /><circle cx="18.5" cy="5.5" r="2.5" /><path d="M7.5 16.5l9-9" /></>),
  layers: def('Data', 'stack levels', <path d="M12 3 2 8l10 5 10-5zM2 12l10 5 10-5M2 16l10 5 10-5" />),
  view3d: def('Data', '3d cube space depth', <path d="M12 2.5 20.5 7v10L12 21.5 3.5 17V7zM3.5 7 12 11.5 20.5 7M12 11.5v10" />),
  pulse: def('Data', 'signal activity wave', <path d="M3 12h4l3-7 4 14 3-7h4" />),
  database: def('Data', 'store warehouse sql table', <><ellipse cx="12" cy="5.5" rx="7.5" ry="2.5" /><path d="M4.5 5.5v13c0 1.4 3.4 2.5 7.5 2.5s7.5-1.1 7.5-2.5v-13M4.5 12c0 1.4 3.4 2.5 7.5 2.5s7.5-1.1 7.5-2.5" /></>),
  server: def('Data', 'host rack cluster compute', <><rect x="3" y="4" width="18" height="6" rx="1.5" /><rect x="3" y="14" width="18" height="6" rx="1.5" /><circle cx="7" cy="7" r="1" fill="currentColor" /><circle cx="7" cy="17" r="1" fill="currentColor" /></>),
  cpu: def('Data', 'chip processor compute model', <><rect x="7" y="7" width="10" height="10" rx="1.5" /><path d="M10 3v4M14 3v4M10 17v4M14 17v4M3 10h4M3 14h4M17 10h4M17 14h4" /></>),
  terminal: def('Data', 'command shell cli console', <><rect x="3" y="4" width="18" height="16" rx="2" /><path d="m7 9 3 3-3 3M13 15h4" /></>),
  code: def('Data', 'source markup brackets', <path d="m8 7-5 5 5 5M16 7l5 5-5 5M14 5l-4 14" />),
  branch: def('Data', 'git version fork workflow', <><circle cx="6" cy="6" r="2.5" /><circle cx="18" cy="8" r="2.5" /><circle cx="6" cy="18" r="2.5" /><path d="M6 8.5v7M18 10.5c0 4-3 5.5-9.5 5.5" /></>),
  gitMerge: def('Data', 'combine join pull request', <><circle cx="6" cy="6" r="2.5" /><circle cx="18" cy="18" r="2.5" /><circle cx="6" cy="18" r="2.5" /><path d="M6 8.5v7M8.5 6.5c4 0 7 3 8 9" /></>),
  webhook: def('Data', 'event hook callback api', <><circle cx="12" cy="6" r="2.5" /><circle cx="6" cy="17" r="2.5" /><circle cx="18" cy="17" r="2.5" /><path d="M10.7 8.2 7.3 14.8M13.3 8.2l3.4 6.6M8.5 17h7" /></>),
  plug: def('Data', 'connector integration source', <path d="M9 3v5M15 3v5M6 8h12v3a6 6 0 0 1-12 0zM12 17v4" />),
  key: def('Data', 'api token credential secret', <><circle cx="8" cy="12" r="4" /><path d="M12 12h9M18 12v3M21 12v2" /></>),
  spark: def('Data', 'agent assistant model ai', <path d="M12 3l2.2 6.8L21 12l-6.8 2.2L12 21l-2.2-6.8L3 12l6.8-2.2z" />),

  /* People and roles */
  person: def('People and roles', 'user account profile', <><circle cx="12" cy="8" r="4" /><path d="M4 21c1-4.5 4-7 8-7s7 2.5 8 7" /></>),
  team: def('People and roles', 'group people', <><circle cx="9" cy="8" r="3.5" /><path d="M2 20c.8-3.8 3.4-6 7-6s6.2 2.2 7 6M16 4.5a3.5 3.5 0 0 1 0 7M18 14c2 .7 3.4 2.7 4 6" /></>),
  reviewer: def('People and roles', 'checker approve person', <><circle cx="10" cy="8" r="4" /><path d="M3 21c1-4 3.5-6 7-6M15 18l2 2 4-4.5" /></>),
  owner: def('People and roles', 'lead decides star person', <><circle cx="10" cy="8" r="4" /><path d="M3 21c1-4 3.5-6 7-6M17.5 13.5l1.2 2.4 2.6.4-1.9 1.8.5 2.6-2.4-1.3-2.4 1.3.5-2.6-1.9-1.8 2.6-.4z" /></>),
  building: def('People and roles', 'company organization office', <><rect x="5" y="3" width="14" height="18" rx="1" /><path d="M9 7h2M13 7h2M9 11h2M13 11h2M9 15h2M13 15h2M10 21v-3h4v3" /></>),
  briefcase: def('People and roles', 'work role career portfolio', <><rect x="3" y="7" width="18" height="13" rx="2" /><path d="M8 7V5a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2M3 13h18" /></>),
  mail: def('People and roles', 'email digest invite message', <><rect x="3" y="5" width="18" height="14" rx="2" /><path d="m4 7 8 6 8-6" /></>),
  message: def('People and roles', 'comment thread discussion note', <path d="M4 5h16v11H9l-5 4z" />),
  atSign: def('People and roles', 'mention handle address', <><circle cx="12" cy="12" r="3.5" /><path d="M15.5 12v1a2.5 2.5 0 0 0 5 0v-1a8.5 8.5 0 1 0-3.2 6.7" /></>),
  roleBadge: def('People and roles', 'permission access card id', <><rect x="3" y="5" width="18" height="14" rx="2" /><circle cx="9" cy="11" r="2" /><path d="M6.5 16c.5-1.5 1.5-2 2.5-2s2 .5 2.5 2M14 10h4M14 14h3" /></>),

  /* Media */
  play: def('Media', 'start video audio', <path d="M7 4.5v15L19.5 12z" />),
  pause: def('Media', 'stop wait', <path d="M8 5v14M16 5v14" />),
  captions: def('Media', 'subtitles cc', <><rect x="2" y="5" width="20" height="14" rx="2" /><path d="M6 11h8M16 11h2M6 15h4M13 15h5" /></>),
  transcript: def('Media', 'words text speech', <path d="M4 4h16v12H9l-5 4V4zM8 8h8M8 12h5" />),
  volume: def('Media', 'sound audio speaker', <path d="M4 9h4l5-4v14l-5-4H4zM17 9a4 4 0 0 1 0 6M19.5 6.5a7.5 7.5 0 0 1 0 11" />),
  volumeOff: def('Media', 'mute silent audio', <path d="M4 9h4l5-4v14l-5-4H4zM16 9l5 6M21 9l-5 6" />),
  image: def('Media', 'photo figure graphic picture', <><rect x="3" y="4" width="18" height="16" rx="2" /><circle cx="8.5" cy="9.5" r="1.5" /><path d="m21 16-5-5-6 6-3-3-4 4" /></>),
  video: def('Media', 'recording clip film', <><rect x="3" y="6" width="13" height="12" rx="2" /><path d="m16 10 5-3v10l-5-3z" /></>),
  filePdf: def('Media', 'export document print sheet', <><path d="M6 3h9l4 4v14H6zM14 3v5h5" /><path d="M9 14h2a1.5 1.5 0 0 0 0-3H9v6M14 11h2.5M14 14h2" /></>),
  fileCsv: def('Media', 'spreadsheet export data table', <><path d="M6 3h9l4 4v14H6zM14 3v5h5" /><path d="M9 12h6M9 16h6M12 10v8" /></>),

  /* Devices and field */
  camera: def('Devices and field', 'photo picture', <><path d="M3 8h4l2-3h6l2 3h4v12H3z" /><circle cx="12" cy="13.5" r="3.5" /></>),
  scan: def('Devices and field', 'barcode qr read', <path d="M3 8V5a2 2 0 0 1 2-2h3M16 3h3a2 2 0 0 1 2 2v3M21 16v3a2 2 0 0 1-2 2h-3M8 21H5a2 2 0 0 1-2-2v-3M7 12h10" />),
  mic: def('Devices and field', 'microphone voice record', <><rect x="9" y="3" width="6" height="11" rx="3" /><path d="M5 11a7 7 0 0 0 14 0M12 18v3M8 21h8" /></>),
  sensor: def('Devices and field', 'signal reading wireless', <><circle cx="12" cy="12" r="2" /><path d="M8.5 8.5a5 5 0 0 0 0 7M15.5 8.5a5 5 0 0 1 0 7M5.6 5.6a9 9 0 0 0 0 12.8M18.4 5.6a9 9 0 0 1 0 12.8" /></>),
  pump: def('Devices and field', 'motor equipment', <><circle cx="10" cy="12" r="6" /><path d="M10 6h10v4h-4.5M2 12h2M6 21h8M10 18v3M10 12h.01" /></>),
  valve: def('Devices and field', 'tap flow control', <path d="M3 8v8l18-8v8zM12 12V5M9 4h6" />),
  tank: def('Devices and field', 'storage vessel level', <><ellipse cx="12" cy="5.5" rx="7" ry="2.5" /><path d="M5 5.5v13c0 1.4 3.1 2.5 7 2.5s7-1.1 7-2.5v-13M5 12c0 1.4 3.1 2.5 7 2.5s7-1.1 7-2.5" /></>),
  bolt: def('Devices and field', 'power energy electric', <path d="M13 2 4 14h7l-1 8 9-12h-7z" />),
  robot: def('Devices and field', 'arm robotics', <path d="M4 21h9M8.5 21v-4l5-6M13.5 11l4-4M17.5 7l2.5 2.5M6 17h5" />),
  wifi: def('Devices and field', 'network online connection', <><path d="M3 9a13 13 0 0 1 18 0M6.5 12.5a8 8 0 0 1 11 0M10 16a3 3 0 0 1 4 0" /><circle cx="12" cy="19" r="1" fill="currentColor" /></>),
  wifiOff: def('Devices and field', 'offline disconnected network', <path d="M3 3l18 18M3 9a13 13 0 0 1 6.5-2.6M15.5 6.8A13 13 0 0 1 21 9M6.5 12.5a8 8 0 0 1 4-1.9M10 16a3 3 0 0 1 4 0" />),
  battery: def('Devices and field', 'charge power level', <><rect x="3" y="7" width="16" height="10" rx="2" /><path d="M21 10v4M7 10v4M11 10v4" /></>),
  thermometer: def('Devices and field', 'temperature heat reading', <path d="M14 14.8V5a2 2 0 0 0-4 0v9.8a4 4 0 1 0 4 0z" />),
  gauge: def('Devices and field', 'meter dial speed rate', <path d="M4 17a8 8 0 1 1 16 0M12 14l4-4M12 14a1.5 1.5 0 1 0 0 3 1.5 1.5 0 0 0 0-3z" />),
  compass: def('Devices and field', 'direction navigate explore', <><circle cx="12" cy="12" r="9" /><path d="m15.5 8.5-2 5-5 2 2-5z" /></>),
  globe: def('Devices and field', 'world timezone region international', <><circle cx="12" cy="12" r="9" /><path d="M3 12h18M12 3a13 13 0 0 1 0 18M12 3a13 13 0 0 0 0 18" /></>),
  languages: def('Devices and field', 'script translate locale i18n', <path d="M4 6h9M8.5 4v2M5 13c2.5-1.5 5-4 6-7M6 8c1.5 2 3.5 4 5.5 5M14 20l3.5-9 3.5 9M15.2 17h4.6" />),

  /* Misc */
  calendar: def('Misc', 'date day', <><rect x="3" y="5" width="18" height="16" rx="2" /><path d="M3 10h18M8 3v4M16 3v4" /></>),
  clock: def('Misc', 'time hours', <><circle cx="12" cy="12" r="9" /><path d="M12 7v5l3 2" /></>),
  bell: def('Misc', 'notify alert digest', <path d="M6 16v-5a6 6 0 0 1 12 0v5l2 2H4zM10 21h4" />),
  help: def('Misc', 'question support', <><circle cx="12" cy="12" r="9" /><path d="M9.5 9.5a2.5 2.5 0 1 1 3.5 2.3c-.6.3-1 .8-1 1.5v.4M12 17v.5" /></>),
  settings: def('Misc', 'preferences sliders options', <><path d="M4 6h9M17 6h3M4 12h3M11 12h9M4 18h11M19 18h1" /><circle cx="15" cy="6" r="2" /><circle cx="9" cy="12" r="2" /><circle cx="17" cy="18" r="2" /></>),
  theme: def('Misc', 'dark light mode contrast', <><circle cx="12" cy="12" r="9" /><path d="M12 3a9 9 0 0 1 0 18z" fill="currentColor" /></>),
  print: def('Misc', 'printer paper', <><path d="M7 9V3h10v6" /><rect x="3" y="9" width="18" height="8" rx="2" /><path d="M7 14h10v7H7z" /></>),
  phone: def('Misc', 'mobile handset', <><rect x="7" y="2" width="10" height="20" rx="2" /><path d="M11 18h2" /></>),
  desktop: def('Misc', 'monitor computer screen', <><rect x="2" y="4" width="20" height="13" rx="2" /><path d="M8 21h8M12 17v4" /></>),
  spinner: def('Misc', 'loading busy working', <path d="M12 3a9 9 0 1 0 9 9" />),
  folder: def('Misc', 'directory collection group', <path d="M3 6h6l2 2h10v11a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z" />),
  folderOpen: def('Misc', 'directory open workspace', <path d="M3 6h6l2 2h9v3H6l-3 8zM6 11h15l-2.5 8H3" />),
  fileCode: def('Misc', 'source script file', <><path d="M6 3h9l4 4v14H6zM14 3v5h5" /><path d="m10 13-2 2 2 2M14 13l2 2-2 2" /></>),
  fileJson: def('Misc', 'data config schema file', <><path d="M6 3h9l4 4v14H6zM14 3v5h5" /><path d="M10 11c-1 0-1 1-1 2s-1 1-1 1 1 0 1 1 0 2 1 2M14 11c1 0 1 1 1 2s1 1 1 1-1 0-1 1 0 2-1 2" /></>),
  columns: def('Misc', 'split layout two panes', <><rect x="3" y="4" width="18" height="16" rx="2" /><path d="M12 4v16" /></>),
  panelLeft: def('Misc', 'sidebar navigation drawer', <><rect x="3" y="4" width="18" height="16" rx="2" /><path d="M9 4v16" /></>),
  panelRight: def('Misc', 'inspector details drawer', <><rect x="3" y="4" width="18" height="16" rx="2" /><path d="M15 4v16" /></>),
  sun: def('Misc', 'day bright light surface', <><circle cx="12" cy="12" r="4" /><path d="M12 3v2M12 19v2M3 12h2M19 12h2M5.6 5.6l1.4 1.4M17 17l1.4 1.4M18.4 5.6 17 7M7 17l-1.4 1.4" /></>),
  moon: def('Misc', 'night low light surface', <path d="M20 14.5A8 8 0 0 1 9.5 4a8.5 8.5 0 1 0 10.5 10.5z" />),
  keyboard: def('Misc', 'shortcuts keys typing', <><rect x="2" y="6" width="20" height="12" rx="2" /><path d="M6 10h.01M10 10h.01M14 10h.01M18 10h.01M7 14h10" /></>),
} satisfies Record<string, IconDef>;

export type IconName = keyof typeof ICONS;
export const iconNames = Object.keys(ICONS) as IconName[];

/** Group and search words for each icon (the gallery's search uses these). */
export function iconInfo(name: IconName): { group: IconGroup; keywords: string } {
  const { group, keywords } = ICONS[name];
  return { group, keywords };
}

export interface IconProps {
  name: IconName;
  size?: number;
  className?: string;
  strokeWidth?: number;
  filled?: boolean;
  /** Give the icon a name when it stands alone; it becomes role="img" with this aria-label. Without it, the icon is hidden from assistive tech. */
  label?: string;
}

/** Icons that point the way the reader travels; they turn round under dir="rtl". */
const DIRECTIONAL = new Set<string>(['back', 'arrowRight', 'chevronLeft', 'chevronRight', 'chevronsLeft', 'chevronsRight', 'reply', 'forward', 'cornerDownRight', 'externalLink']);

/** @board Main */
export function Icon({ name, size = 18, className, strokeWidth = 2, filled = false, label }: IconProps): ReactElement {
  const a11y = label ? { role: 'img', 'aria-label': label } : { 'aria-hidden': true as const };
  return (
    <svg
      className={cx('sd-icon', name === 'spinner' && 'sd-spin', DIRECTIONAL.has(name) && 'sd-icon--dir', className)}
      width={size}
      height={size}
      viewBox="0 0 24 24"
      fill={filled ? 'currentColor' : 'none'}
      stroke="currentColor"
      strokeWidth={strokeWidth}
      strokeLinecap="round"
      strokeLinejoin="round"
      focusable="false"
      {...a11y}
    >
      {ICONS[name].body}
    </svg>
  );
}
