import { useCallback, useEffect, useState } from "react";
import type { CSSProperties } from "react";
import { api } from "./types";
import { Button } from "./signal-desk-ui/src/components/Button";
import { StatusTag } from "./signal-desk-ui/src/components/Status";
import {
  ConsentLedgerTable,
  type ConsentGrant,
  type ConsentGrantStatus,
} from "./signal-desk-ui/src/admin/ConsentLedgerTable";
import { ApprovalReview } from "./signal-desk-ui/src/agent/Approve";
import { ConflictPicker } from "./signal-desk-ui/src/apps/ConflictBoard";

interface BackendGrant {
  grant_id?: string;
  purpose?: string;
  source_ref?: string;
  source_sha256?: string;
  granted_by?: string;
  granted_at?: string;
  expires_at?: string | null;
  status?: string;
}

function normalizeGrantStatus(status?: string): ConsentGrantStatus {
  const s = (status || "").toLowerCase();
  if (s === "revoked" || s === "withdrawn") return "revoked";
  if (s === "expired") return "expired";
  return "active";
}

function buildSyntheticGrants(tenant: string): ConsentGrant[] {
  return [
    {
      id: `preview-${tenant}-1`,
      actorRole: "VaultOps reviewer",
      scope: "refund_policy_eval",
      status: "active",
      grantedAt: "2026-12-01",
      expiresAt: "2027-03-01",
      signaturePrefix: "sha256",
      signatureLast4: "4f9c",
    },
    {
      id: `preview-${tenant}-2`,
      actorRole: "ScottyStudio coordinator",
      scope: "rollout_trace_replay",
      status: "active",
      grantedAt: "2026-12-03",
      expiresAt: "2027-02-15",
      signaturePrefix: "sha256",
      signatureLast4: "91ab",
    },
    {
      id: `preview-${tenant}-3`,
      actorRole: "Support agent",
      scope: "ledger_write_shadow",
      status: "expired",
      grantedAt: "2026-09-10",
      expiresAt: "2026-11-30",
      signaturePrefix: "sha256",
      signatureLast4: "2e08",
    },
  ];
}

function mapBackendGrants(payload: unknown): ConsentGrant[] {
  if (!payload || typeof payload !== "object") return [];
  const rawList = (payload as { grants?: unknown }).grants;
  if (!Array.isArray(rawList)) return [];
  return rawList
    .filter((item): item is BackendGrant => Boolean(item && typeof item === "object"))
    .map((g, idx) => {
      const sha = typeof g.source_sha256 === "string" ? g.source_sha256 : "";
      return {
        id: g.grant_id || `grant-${idx + 1}`,
        actorRole: g.granted_by || "Tenant operator",
        scope: g.purpose || g.source_ref || "purpose_grant",
        status: normalizeGrantStatus(g.status),
        grantedAt: g.granted_at ? g.granted_at.slice(0, 10) : "2026-12-01",
        expiresAt: g.expires_at ? g.expires_at.slice(0, 10) : null,
        signaturePrefix: "sha256",
        signatureLast4: sha.length >= 4 ? sha.slice(-4) : "0000",
      };
    });
}

const rootStyle: CSSProperties = {
  display: "flex",
  flexDirection: "column",
  gap: "1.15rem",
  marginTop: "0.75rem",
  minWidth: 0,
  maxWidth: "100%",
  boxSizing: "border-box",
};

const bannerStyle: CSSProperties = {
  display: "flex",
  flexDirection: "column",
  gap: "0.55rem",
  padding: "0.75rem 0.9rem",
  borderRadius: "8px",
  border: "1px solid var(--line)",
  background: "var(--tint)",
  color: "var(--text)",
  fontSize: "0.84rem",
  lineHeight: 1.45,
};

const tagRowStyle: CSSProperties = {
  display: "flex",
  flexWrap: "wrap",
  alignItems: "center",
  gap: "0.45rem 0.6rem",
};

const toolbarStyle: CSSProperties = {
  display: "flex",
  flexWrap: "wrap",
  alignItems: "center",
  justifyContent: "space-between",
  gap: "0.5rem",
};

export function SignalDeskBoards({ tenant = "demo" }: { tenant?: string }) {
  const [grants, setGrants] = useState<ConsentGrant[]>(() =>
    buildSyntheticGrants(tenant),
  );
  const [dataSource, setDataSource] = useState<"live" | "preview">("preview");
  const [loading, setLoading] = useState(false);

  const loadGrants = useCallback(async () => {
    setLoading(true);
    try {
      const payload = await api(
        "consents/grants?purpose=evaluation&source_ref=vaultops-policy-preview",
      );
      const mapped = mapBackendGrants(payload);
      if (mapped.length > 0) {
        setGrants(mapped);
        setDataSource("live");
      } else {
        setGrants(buildSyntheticGrants(tenant));
        setDataSource("preview");
      }
    } catch {
      setGrants(buildSyntheticGrants(tenant));
      setDataSource("preview");
    } finally {
      setLoading(false);
    }
  }, [tenant]);

  useEffect(() => {
    void loadGrants();
  }, [loadGrants]);

  const handleRevoke = (target: ConsentGrant) => {
    setGrants((prev) =>
      prev.map((g) => (g.id === target.id ? { ...g, status: "revoked" } : g)),
    );
  };

  return (
    <section
      aria-label="Signal Desk Governance, Approval and Conflict Boards"
      style={rootStyle}
    >
      <div role="note" style={bannerStyle}>
        <div style={toolbarStyle}>
          <strong>
            Signal Desk UI (86c6dbc7) Operator Boards — Repository / Synthetic
            Preview; hosted routes remain fail-closed (503) and external M4/M5
            gates remain open.
          </strong>
          <Button
            variant="secondary"
            size="sm"
            busy={loading}
            onClick={() => void loadGrants()}
          >
            {loading ? "Refreshing…" : "Refresh grants"}
          </Button>
        </div>
        <div style={tagRowStyle}>
          <StatusTag kind="reading">M4/M5: External Gates Open</StatusTag>
          <StatusTag kind="company">
            Hosted Gate: 69/101 held · fail-closed
          </StatusTag>
          <StatusTag kind={dataSource === "live" ? "public" : "illustrative"}>
            {dataSource === "live"
              ? `Tenant ${tenant}: Live purpose grants`
              : `Tenant ${tenant}: Synthetic preview grants`}
          </StatusTag>
        </div>
      </div>

      <ConsentLedgerTable
        title={`Purpose Consent Ledger (${tenant})`}
        grants={grants}
        status={dataSource === "live" ? "public" : "illustrative"}
        onRevoke={handleRevoke}
      />

      <ApprovalReview
        summary="Tighten VaultOps automatic refund ceiling before human interrupt"
        field="Refund policy rule"
        now="Auto-approve duplicate-charge refunds up to $250 without reviewer sign-off."
        proposed="Auto-approve duplicate-charge refunds up to $100 and require reviewer approval above $100."
        why="Shadow-mode audit traces flagged two partial-credit disputes between $120 and $240 that needed manual ledger verification."
        whyStatus="proposal"
        whyNote="Scoped to disposable shadow policy preview; no production ledger write."
        pageMap={[
          { label: "Refund threshold rule", changes: true },
          { label: "Kill-switch guard" },
          { label: "Consent ledger" },
          { label: "Audit log" },
        ]}
        willChange={[
          "Lower automatic duplicate-charge refund ceiling from $250 to $100.",
          "Route $100–$250 refund requests into the human ApprovalInterruptModal queue.",
        ]}
        wontChange={[
          "Hosted fail-closed (503) route posture and external M4/M5 gate status.",
          "Existing settled ledger entries and cryptographic proof bundles.",
        ]}
        undoFor="30 days (policy version history)"
        declineReasons={[
          "Needs more shadow samples",
          "Threshold too strict for support SLA",
          "Wait for coordinator sign-off",
        ]}
      />

      <ConflictPicker
        who="Reviewer"
        at="2:14 pm UTC"
        version={5}
        parts={[
          {
            label: "Refund disposition",
            theirs: (
              <span>
                Hold refund for invoice <code>INV-4091</code> pending duplicate
                settlement check.
              </span>
            ),
            mine: (
              <span>
                Issue partial refund ($84.00) on <code>INV-4091</code> via
                support-agent fast path.
              </span>
            ),
          },
          {
            label: "Escalation note",
            theirs: (
              <span>
                Assign to billing reviewer queue with 24h SLA and attach proof
                bundle.
              </span>
            ),
            mine: (
              <span>
                Close ticket after provisional credit and notify customer
                automatically.
              </span>
            ),
          },
        ]}
        same={{
          label: "Charge reference",
          text: "Both edits kept charge_id ch_8821_vaultops and tenant scope unchanged.",
        }}
      />
    </section>
  );
}
