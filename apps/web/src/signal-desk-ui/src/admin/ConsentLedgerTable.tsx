import { forwardRef, useState } from 'react';
import { Button } from '../components/Button';
import { Dialog } from '../components/Overlays';
import { GapMark, StatusTag } from '../components/Status';
import type { StatusKind } from '../content/words';
import { ADMIN } from '../content/words';
import { Icon } from '../icons';
import { cx } from '../utils';
import { MaskedKey } from './parts';
import './consent-ledger.css';

export type ConsentGrantStatus = 'active' | 'revoked' | 'expired';

export interface ConsentGrant {
  id: string;
  /** Role name (never a person's name). */
  actorRole: string;
  /** Scope granted (e.g. "voice_clone", "clinical_summary"). */
  scope: string;
  status: ConsentGrantStatus;
  grantedAt: string;
  expiresAt?: string | null;
  signaturePrefix?: string;
  signatureLast4: string;
}

export interface ConsentLedgerTableProps {
  title?: string;
  grants: readonly ConsentGrant[];
  status?: StatusKind;
  /** Called when the reviewer confirms revocation in the safe-first dialog. */
  onRevoke?: (grant: ConsentGrant) => void;
  /** Optional callback to record a new consent grant. */
  onGrant?: () => void;
  /** Keep confirm dialog contained inside a preview box (default false). */
  containedDialog?: boolean;
  className?: string;
}

function ConsentStateBadge({ state }: { state: ConsentGrantStatus }) {
  const iconName = state === 'active' ? 'check' : state === 'revoked' ? 'pause' : 'clock';
  return (
    <span className={cx('sd-clg__state', `is-${state}`)}>
      <Icon name={iconName} size={14} strokeWidth={2.4} />
      {ADMIN.consent.states[state]}
    </span>
  );
}

/**
 * Audit ledger of voice or actor consent grants with dual-encoded status badges, masked cryptographic signatures,
 * and a safe-first revoke confirm Dialog ("Keep grant" / "Revoke now").
 * @board none: Signal-to-Product primitive shown in gallery/boards/SignalToProduct.tsx
 */
export const ConsentLedgerTable = forwardRef<HTMLDivElement, ConsentLedgerTableProps>(function ConsentLedgerTable(
  { title = ADMIN.consent.caption, grants, status = 'public', onRevoke, onGrant, containedDialog = false, className },
  ref,
) {
  const c = ADMIN.consent;
  const [pending, setPending] = useState<ConsentGrant | null>(null);
  const [notice, setNotice] = useState<string>('');

  const confirmRevoke = () => {
    if (!pending) return;
    const target = pending;
    setPending(null);
    onRevoke?.(target);
    setNotice(c.revokedNotice(target.actorRole, target.scope));
  };

  return (
    <div ref={ref} className={cx('sd-clg', className)}>
      <div className="sd-clg__head">
        <h2 className="sd-clg__title">{title}</h2>
        <div className="sd-clg__actions">
          <StatusTag kind={status} />
          {onGrant && (
            <Button variant="primary" size="sm" onClick={onGrant}>
              {c.grantButton}
            </Button>
          )}
        </div>
      </div>

      {notice && (
        <p className="sd-clg__notice" role="status" aria-live="polite">
          {notice}
        </p>
      )}

      {grants.length === 0 ? (
        <p className="sd-clg__empty">{c.empty}</p>
      ) : (
        <div className="sd-clg__wrap">
          <table className="sd-clg__table">
            <caption className="sd-vh">{title}</caption>
            <thead>
              <tr>
                <th scope="col">{c.columns.actor}</th>
                <th scope="col">{c.columns.scope}</th>
                <th scope="col">{c.columns.status}</th>
                <th scope="col">{c.columns.granted}</th>
                <th scope="col">{c.columns.expires}</th>
                <th scope="col">{c.columns.signature}</th>
                {onRevoke && <th scope="col">{c.columns.action}</th>}
              </tr>
            </thead>
            <tbody>
              {grants.map((row) => (
                <tr key={row.id} className={cx(`is-${row.status}`)}>
                  <th scope="row">{row.actorRole}</th>
                  <td><span className="sd-clg__scope">{row.scope}</span></td>
                  <td><ConsentStateBadge state={row.status} /></td>
                  <td className="sd-clg__meta">{row.grantedAt}</td>
                  <td className="sd-clg__meta">{row.expiresAt ? row.expiresAt : <GapMark kind="notStated">{c.noExpiry}</GapMark>}</td>
                  <td><MaskedKey prefix={row.signaturePrefix ?? 'sig_'} last4={row.signatureLast4} /></td>
                  {onRevoke && (
                    <td>
                      {row.status === 'active' ? (
                        <Button
                          variant="secondary"
                          size="sm"
                          aria-label={c.revokeFor(row.actorRole, row.scope)}
                          onClick={() => setPending(row)}
                        >
                          {c.revokeAction}
                        </Button>
                      ) : (
                        <span aria-hidden="true">—</span>
                      )}
                    </td>
                  )}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      <Dialog
        open={pending !== null}
        title={c.dialogTitle}
        keepLabel={c.keepGrant}
        confirmLabel={c.revokeNow}
        tone="destructive"
        contained={containedDialog}
        onKeep={() => setPending(null)}
        onConfirm={confirmRevoke}
      >
        {pending && <p>{c.dialogBody(pending.actorRole, pending.scope)}</p>}
      </Dialog>
    </div>
  );
});
