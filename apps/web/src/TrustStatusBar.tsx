import { useEffect, useState } from "react";
import type { CSSProperties } from "react";
import { api } from "./types";

type KillSwitchState = "active" | "halted" | "unknown";

interface StopControlPayload {
  disabled?: boolean;
}

export interface TrustStatusBarProps {
  tenant: string;
  operator?: string;
  role?: string;
  onOpenPalette: () => void;
}

function parseKillSwitchState(result: PromiseSettledResult<unknown>): KillSwitchState {
  if (result.status !== "fulfilled" || !result.value || typeof result.value !== "object") {
    return "unknown";
  }
  const payload = result.value as StopControlPayload;
  if (typeof payload.disabled === "boolean") {
    return payload.disabled ? "halted" : "active";
  }
  return "unknown";
}

const barStyle: CSSProperties = {
  display: "flex",
  flexWrap: "wrap",
  alignItems: "center",
  gap: "0.45rem 0.65rem",
  width: "100%",
  maxWidth: "100%",
  background: "var(--tint)",
  borderBottom: "1px solid var(--line)",
  padding: "0.45rem 1rem",
  fontSize: "0.78rem",
  lineHeight: 1.35,
  color: "var(--text)",
  boxSizing: "border-box",
};

const badgeStyle: CSSProperties = {
  display: "inline-flex",
  alignItems: "center",
  gap: "0.35rem",
  padding: "0.18rem 0.5rem",
  borderRadius: "999px",
  border: "1px solid var(--line)",
  background: "var(--paper)",
  color: "var(--text)",
  maxWidth: "100%",
  minWidth: 0,
  overflowWrap: "anywhere",
};

const dotStyle = (state: KillSwitchState): CSSProperties => ({
  width: "0.45rem",
  height: "0.45rem",
  borderRadius: "999px",
  flexShrink: 0,
  background:
    state === "halted"
      ? "var(--accent)"
      : state === "active"
        ? "var(--text)"
        : "var(--sub)",
});

const buttonStyle: CSSProperties = {
  marginLeft: "auto",
  display: "inline-flex",
  alignItems: "center",
  gap: "0.35rem",
  padding: "0.22rem 0.6rem",
  borderRadius: "6px",
  border: "1px solid var(--line)",
  background: "var(--paper)",
  color: "var(--text)",
  fontSize: "0.76rem",
  fontWeight: 600,
  lineHeight: 1.3,
  maxWidth: "100%",
  whiteSpace: "nowrap",
};

export function TrustStatusBar({
  tenant,
  operator,
  role,
  onOpenPalette,
}: TrustStatusBarProps) {
  const [rlSwitch, setRlSwitch] = useState<KillSwitchState>("unknown");
  const [writesSwitch, setWritesSwitch] = useState<KillSwitchState>("unknown");

  useEffect(() => {
    let active = true;

    async function loadKillSwitches() {
      try {
        const [rlResult, writesResult] = await Promise.allSettled([
          api("rl/kill-switch"),
          api("vaultops/writes/kill-switch"),
        ]);
        if (!active) return;
        setRlSwitch(parseKillSwitchState(rlResult));
        setWritesSwitch(parseKillSwitchState(writesResult));
      } catch {
        if (!active) return;
        setRlSwitch("unknown");
        setWritesSwitch("unknown");
      }
    }

    void loadKillSwitches();
    return () => {
      active = false;
    };
  }, [tenant]);

  const identityParts = [tenant || "default"];
  if (operator) identityParts.push(operator);
  if (role) identityParts.push(role);

  const combinedSwitchState: KillSwitchState =
    rlSwitch === "halted" || writesSwitch === "halted"
      ? "halted"
      : rlSwitch === "active" && writesSwitch === "active"
        ? "active"
        : "unknown";

  return (
    <section
      aria-label="Global Trust and Governance Status"
      style={barStyle}
    >
      <span style={badgeStyle}>
        <span style={{ color: "var(--sub)" }}>Tenant</span>
        <strong>{identityParts.join(" · ")}</strong>
      </span>

      <span style={badgeStyle}>
        <span>Hosted Gate: 69/101 held · fail-closed</span>
      </span>

      <span style={badgeStyle}>
        <span>M4/M5: External Gates Open</span>
      </span>

      <span
        style={{
          ...badgeStyle,
          borderColor:
            combinedSwitchState === "halted" ? "var(--accent)" : "var(--line)",
        }}
      >
        <span aria-hidden="true" style={dotStyle(combinedSwitchState)} />
        <span>
          Kill-Switch: RL {rlSwitch} · Writes {writesSwitch}
        </span>
      </span>

      <button
        type="button"
        aria-label="Open command palette"
        onClick={onOpenPalette}
        style={buttonStyle}
      >
        <span>⌘K Command Palette</span>
      </button>
    </section>
  );
}
