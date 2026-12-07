import { useEffect, useRef, useState } from 'react';
import type { ReactNode } from 'react';
import { StatusTag } from '../components/Status';
import type { StatusKind } from '../components/Status';
import { Button } from '../components/Button';
import { Icon } from '../icons';
import { cx, useId } from '../utils';
import { wordDiff } from './Agent';
import { ACTION_LABELS } from '../content/words';
import './approve.css';

export type ApprovalReviewState = 'ask' | 'done' | 'edit' | 'no';

export interface PageMapBlock {
  label: string;
  /** This block changes (drawn in rust); the others stay. */
  changes?: boolean;
}

export interface ApprovalReviewProps {
  /** One line: what the assistant wants to change. */
  summary: string;
  /** What the field is ("Headline"). */
  field: string;
  now: string;
  proposed: string;
  why: string;
  whyStatus?: StatusKind;
  whyNote?: string;
  /** The page outline for the change map; leave out for no map. */
  pageMap?: PageMapBlock[];
  willChange: string[];
  wontChange: string[];
  /** How long Undo stays open ("30 days (example period)"). */
  undoFor?: string;
  /** The line once it is changed ("Changed on this page and in the findings list. …"). */
  doneNote?: string;
  /** The hint under the edit box ("Keep it to what the audit measured."). */
  editHint?: string;
  /** Reasons a reader can give for declining, as toggle buttons (optional for the reader). */
  declineReasons?: string[];
  /** Where "See the change history" goes. */
  historyHref?: string;
  onStateChange?: (state: ApprovalReviewState) => void;
  onApprove?: (text: string) => void;
  onDecline?: (reason: string | null) => void;
  className?: string;
}

const pen = <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" aria-hidden="true"><path d="M4 20h4L19 9l-4-4L4 16z" /></svg>;

/**
 * Ask before acting, the full review (AgApprove board): the change word by word with its counts, why with its status
 * tag, a small change map of the page with what will and won't change, then Approve, Edit first or Decline, each
 * leading somewhere: changed (with Undo and the change history), your own wording, or kept as it is with an optional
 * reason. The result is announced.
 * @board AgApprove
 */
export function ApprovalReview({ summary, field, now, proposed, why, whyStatus, whyNote, pageMap, willChange, wontChange, undoFor = '30 days (example period)', doneNote, editHint, declineReasons = [], historyHref = '#history', onStateChange, onApprove, onDecline, className }: ApprovalReviewProps) {
  const [state, setStateOwn] = useState<ApprovalReviewState>('ask');
  const [draft, setDraft] = useState(proposed);
  const [final, setFinal] = useState(proposed);
  const [own, setOwn] = useState(false);
  const [why2, setWhy2] = useState<number>(-1);
  const uid = useId(undefined, 'apr');
  const head = useRef<HTMLParagraphElement>(null);
  const moved = useRef(false);
  const go = (s: ApprovalReviewState) => { moved.current = true; setStateOwn(s); onStateChange?.(s); };
  useEffect(() => { if (moved.current) head.current?.focus(); }, [state]);
  const diff = wordDiff(now, proposed);
  const outs = diff.filter((d) => d.kind === 'out').reduce((a, d) => a + d.text.split(' ').length, 0);
  const ins = diff.filter((d) => d.kind === 'in').reduce((a, d) => a + d.text.split(' ').length, 0);
  const words = (n: number) => `${n} ${n === 1 ? 'word' : 'words'}`;
  const join = (parts: ReactNode[]) => parts.reduce<ReactNode[]>((a, n, i) => (i ? [...a, ' ', n] : [n]), []);
  return (
    <div className={cx('sd-apr', className)}>
      {state === 'ask' && (
        <div className="sd-apr__body">
          <div className="sd-apr__head"><span className="sd-apr__disc">{pen}</span><p className="sd-apr__title" ref={head} tabIndex={-1}>{summary}</p></div>
          <dl className="sd-apr__diff">
            <dt>Now</dt>
            <dd className="is-now">{join(diff.filter((d) => d.kind !== 'in').map((d, i) => (d.kind === 'out' ? <del key={i}><span className="sd-vh">removed: </span>{d.text}</del> : <span key={i}>{d.text}</span>)))}</dd>
            <dt>Proposed</dt>
            <dd>{join(diff.filter((d) => d.kind !== 'out').map((d, i) => (d.kind === 'in' ? <ins key={i}><span className="sd-vh">added: </span>{d.text}</ins> : <span key={i}>{d.text}</span>)))}</dd>
          </dl>
          <p className="sd-apr__cap sd-apr__count">{`${words(outs)} out (struck through on red), ${words(ins)} in (underlined in rust). Nothing else in the line moves.`}</p>
          <div className="sd-apr__sec">
            <span className="sd-apr__lab">Why</span>
            <p className="sd-apr__why">{why}</p>
            {whyStatus && <p className="sd-apr__tagline"><StatusTag kind={whyStatus} />{whyNote && <span className="sd-apr__cap">{whyNote}</span>}</p>}
          </div>
          <div className={cx('sd-apr__sec sd-apr__map', !pageMap && 'is-two')}>
            {pageMap && (
              <div className="sd-apr__col">
                <span className="sd-apr__lab">Change map</span>
                <div className="sd-apr__page" role="img" aria-label={`Page map: ${pageMap.filter((b) => b.changes).map((b) => b.label.toLowerCase()).join(', ')} change; ${pageMap.filter((b) => !b.changes).map((b) => b.label.toLowerCase()).join(', ')} stay`}>
                  {pageMap.map((b) => <span key={b.label} className={cx('sd-apr__blk', b.changes ? 'is-chg' : 'is-same')}>{b.label}</span>)}
                </div>
              </div>
            )}
            <div className="sd-apr__col">
              <span className="sd-apr__lab">{`Will change · ${willChange.length} ${willChange.length === 1 ? 'place' : 'places'}`}</span>
              {willChange.map((w) => <span key={w} className="sd-apr__li is-will">{pen}{w}</span>)}
            </div>
            <div className="sd-apr__col">
              <span className="sd-apr__lab">Won't change</span>
              {wontChange.map((w) => <span key={w} className="sd-apr__li"><Icon name="locked" size={18} />{w}</span>)}
            </div>
          </div>
          <div className="sd-apr__sec sd-apr__acts">
            <Button onClick={() => { setFinal(proposed); setOwn(false); onApprove?.(proposed); go('done'); }}>Approve</Button>
            <Button variant="secondary" onClick={() => go('edit')}>Edit first</Button>
            <Button variant="secondary" onClick={() => { setWhy2(-1); go('no'); }}>Decline</Button>
            <span className="sd-apr__cap sd-apr__undo">You can undo for {undoFor}.</span>
          </div>
        </div>
      )}
      {state === 'done' && (
        <div className="sd-apr__body" role="status">
          <div className="sd-apr__head"><span className="sd-apr__disc"><Icon name="check" /></span><p className="sd-apr__title" ref={head} tabIndex={-1}>{own ? 'Saved with your wording.' : `${field} changed.`}</p></div>
          <p className="sd-apr__line">{final}</p>
          {doneNote && <p className="sd-apr__cap">{doneNote}</p>}
          <div className="sd-apr__acts"><Button variant="secondary" onClick={() => go('ask')}>{ACTION_LABELS.undo}</Button><a className="sd-btn sd-btn--quiet" href={historyHref}>See the change history</a></div>
        </div>
      )}
      {state === 'edit' && (
        <div className="sd-apr__body">
          <p className="sd-apr__title" ref={head} tabIndex={-1}>Edit the wording, then save. The assistant won't change it again.</p>
          <div className="sd-apr__field">
            <label htmlFor={`${uid}-f`} className="sd-apr__flab">{field}</label>
            <input id={`${uid}-f`} className="sd-input" type="text" value={draft} aria-describedby={`${uid}-h`} onChange={(e) => setDraft(e.target.value)} />
            <p className="sd-apr__cap" id={`${uid}-h`}>{`${editHint ? `${editHint} ` : ''}${draft.length} characters`}</p>
          </div>
          <div className="sd-apr__acts"><Button onClick={() => { setFinal(draft); setOwn(true); onApprove?.(draft); go('done'); }}>Save my wording</Button><Button variant="secondary" onClick={() => go('ask')}>Back to the proposal</Button></div>
        </div>
      )}
      {state === 'no' && (
        <div className="sd-apr__body" role="status">
          <p className="sd-apr__title" ref={head} tabIndex={-1}>Kept as it is. Nothing changed.</p>
          <p className="sd-apr__line is-now">{now}</p>
          {declineReasons.length > 0 && (
            <>
              <span className="sd-apr__lab" id={`${uid}-w`}>Tell the assistant why (optional)</span>
              <div className="sd-apr__acts" role="group" aria-labelledby={`${uid}-w`}>
                {declineReasons.map((w, i) => <Button key={w} variant={i === why2 ? 'primary' : 'secondary'} aria-pressed={i === why2} onClick={() => { setWhy2(i); onDecline?.(w); }}>{w}</Button>)}
              </div>
              <p className="sd-apr__cap">{why2 >= 0 ? 'Noted. The assistant won’t suggest this change on this page again.' : 'No reason needed.'}</p>
            </>
          )}
          <div><Button variant="secondary" onClick={() => go('ask')}>Show the proposal again</Button></div>
        </div>
      )}
    </div>
  );
}

export interface QuickApprovalProps {
  /** The question, in bold ("Add a text description to the squares picture?"). */
  question: string;
  /** What happens, after the question. */
  detail?: string;
  yesLabel?: string;
  laterLabel?: string;
  /** The line once done ("Description added."). */
  doneText: string;
  laterText?: string;
  onYes?: () => void;
  onUndo?: () => void;
  className?: string;
}

/**
 * Ask before acting, the quick yes (AgApprove board): for a change that is invisible or easy to undo, in one place,
 * with no wording a reader sees. One yes, or "Not now", which asks again next time.
 * @board AgApprove
 */
export function QuickApproval({ question, detail, yesLabel = 'Yes, do it', laterLabel = 'Not now', doneText, laterText = 'OK. It will ask again next time you open this page.', onYes, onUndo, className }: QuickApprovalProps) {
  const [q, setQ] = useState<'ask' | 'yes' | 'no'>('ask');
  if (q === 'yes') return <div className={cx('sd-apq is-done', className)} role="status"><Icon name="check" /><span className="sd-apq__msg">{doneText}</span><Button variant="quiet" onClick={() => { onUndo?.(); setQ('ask'); }}>{ACTION_LABELS.undo}</Button></div>;
  if (q === 'no') return <div className={cx('sd-apq is-later', className)} role="status"><span className="sd-apq__msg">{laterText}</span><Button variant="quiet" onClick={() => setQ('ask')}>Ask now</Button></div>;
  return (
    <div className={cx('sd-apq', className)}>
      <p className="sd-apq__q"><b>{question}</b>{detail && ` ${detail}`}</p>
      <div className="sd-apq__acts"><Button className="sd-apq__yes" onClick={() => { onYes?.(); setQ('yes'); }}>{yesLabel}</Button><Button variant="secondary" onClick={() => setQ('no')}>{laterLabel}</Button></div>
    </div>
  );
}
