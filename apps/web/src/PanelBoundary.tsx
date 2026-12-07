import React from "react";

export interface PanelBoundaryProps {
  name: string;
  children: React.ReactNode;
}

interface PanelBoundaryState {
  error: Error | null;
}

export class PanelBoundary extends React.Component<
  PanelBoundaryProps,
  PanelBoundaryState
> {
  state: PanelBoundaryState = { error: null };

  static getDerivedStateFromError(error: Error): PanelBoundaryState {
    return { error };
  }

  componentDidCatch(error: Error, info: React.ErrorInfo): void {
    console.error(`[PanelBoundary:${this.props.name}]`, error, info.componentStack);
  }

  handleRetry = (): void => {
    this.setState({ error: null });
  };

  render(): React.ReactNode {
    if (this.state.error) {
      return (
        <div
          className="card"
          role="alert"
          aria-label={`${this.props.name} Error`}
          style={{
            borderColor: "var(--accent)",
            background: "var(--paper)",
          }}
        >
          <div className="section-title">
            <div>
              <small>Panel Fault Isolated</small>
              <h2 style={{ margin: "4px 0 0" }}>{this.props.name}</h2>
            </div>
            <span className="verdict">Recovered</span>
          </div>
          <p style={{ margin: "14px 0 10px", color: "var(--text)" }}>
            This panel encountered a render error and was isolated so the rest of
            the workspace remains interactive.
          </p>
          <code style={{ marginBottom: 16 }}>
            {this.state.error.message || "Unexpected rendering error"}
          </code>
          <div className="actions" style={{ justifyContent: "flex-start" }}>
            <button
              type="button"
              className="primary"
              onClick={this.handleRetry}
            >
              Retry panel
            </button>
          </div>
        </div>
      );
    }

    return this.props.children;
  }
}

export interface HostedGateNoticeProps {
  route: string;
  detail?: string;
}

export function HostedGateNotice({ route, detail }: HostedGateNoticeProps) {
  return (
    <section
      className="card"
      role="status"
      aria-label="Hosted Purpose Gate Notice"
      style={{
        borderLeft: "4px solid var(--accent)",
        background: "var(--paper)",
      }}
    >
      <div className="section-title">
        <div>
          <small>HTTP 503 · Fail-Closed Hosted Gate</small>
          <h2 style={{ margin: "4px 0 0" }}>Route Held Pending Field Evidence</h2>
        </div>
        <span className="verdict">503 Held</span>
      </div>

      <p style={{ margin: "14px 0 10px", color: "var(--text)" }}>
        <span
          style={{
            fontFamily: "ui-monospace, Consolas, monospace",
            background: "var(--bg)",
            border: "1px solid var(--line)",
            borderRadius: 4,
            padding: "2px 6px",
            fontSize: 12,
          }}
        >
          {route}
        </span>{" "}
        is currently held (<strong>503</strong>) by the hosted fail-closed purpose
        gate pending M4/M5 field evidence.
      </p>

      {detail ? (
        <p style={{ margin: "0 0 14px", color: "var(--sub)", fontSize: 13 }}>
          {detail}
        </p>
      ) : null}

      <div
        className="actions"
        style={{ justifyContent: "space-between", flexWrap: "wrap", marginTop: 14 }}
      >
        <small style={{ color: "var(--sub)" }}>
          No unauthorized execution permitted while gate is closed.
        </small>
        <a
          href="/workspace/governance"
          style={{
            display: "inline-flex",
            alignItems: "center",
            gap: 6,
            padding: "8px 14px",
            borderRadius: 5,
            border: "1px solid var(--accent)",
            background: "var(--tint)",
            color: "var(--accent)",
            fontWeight: 650,
            fontSize: 13,
            textDecoration: "none",
          }}
        >
          Open Governance Gate Status →
        </a>
      </div>
    </section>
  );
}
