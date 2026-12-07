import React from "react";

export interface ReliabilityGaugesProps {
  passAtK?: number;
  passPowerK?: number;
  macroMcc?: number;
  verifiedPerHour?: number;
  k?: number;
}

function clamp(value: number, min: number, max: number): number {
  if (!Number.isFinite(value)) return min;
  return Math.min(max, Math.max(min, value));
}

interface SemicircleGaugeProps {
  ratio: number;
  valueLabel: string;
  subLabel: string;
  ariaLabel: string;
  thresholdRatio?: number;
}

function SemicircleGauge({
  ratio,
  valueLabel,
  subLabel,
  ariaLabel,
  thresholdRatio,
}: SemicircleGaugeProps) {
  const clamped = clamp(ratio, 0, 1);
  const radius = 56;
  const cx = 80;
  const cy = 72;
  const arcLength = Math.PI * radius;
  const dashOffset = arcLength * (1 - clamped);

  let tickX = 0;
  let tickY = 0;
  let hasThreshold = false;
  if (typeof thresholdRatio === "number") {
    const t = clamp(thresholdRatio, 0, 1);
    const angle = Math.PI * (1 - t);
    tickX = cx + radius * Math.cos(angle);
    tickY = cy - radius * Math.sin(angle);
    hasThreshold = true;
  }

  return (
    <svg
      viewBox="0 0 160 92"
      width="100%"
      role="img"
      aria-label={ariaLabel}
      style={{ display: "block", maxWidth: 180, margin: "4px auto 0" }}
    >
      <path
        d={`M ${cx - radius} ${cy} A ${radius} ${radius} 0 0 1 ${cx + radius} ${cy}`}
        fill="none"
        stroke="var(--line)"
        strokeWidth="12"
        strokeLinecap="round"
      />
      <path
        d={`M ${cx - radius} ${cy} A ${radius} ${radius} 0 0 1 ${cx + radius} ${cy}`}
        fill="none"
        stroke="var(--accent)"
        strokeWidth="12"
        strokeLinecap="round"
        strokeDasharray={arcLength}
        strokeDashoffset={dashOffset}
      />
      {hasThreshold ? (
        <circle
          cx={tickX}
          cy={tickY}
          r="3.5"
          fill="var(--paper)"
          stroke="var(--text)"
          strokeWidth="2"
        />
      ) : null}
      <text
        x={cx}
        y={cy - 14}
        textAnchor="middle"
        fill="var(--text)"
        style={{
          fontSize: 20,
          fontWeight: 700,
          fontFamily: "ui-monospace, Consolas, monospace",
        }}
      >
        {valueLabel}
      </text>
      <text
        x={cx}
        y={cy + 6}
        textAnchor="middle"
        fill="var(--sub)"
        style={{
          fontSize: 10,
          fontFamily: "ui-monospace, Consolas, monospace",
        }}
      >
        {subLabel}
      </text>
    </svg>
  );
}

export function ReliabilityGauges({
  passAtK = 0.998,
  passPowerK = 0.85,
  macroMcc = 0.884,
  verifiedPerHour = 14.2,
  k = 5,
}: ReliabilityGaugesProps) {
  const safePassAtK = clamp(passAtK, 0, 1);
  const safePassPowerK = clamp(passPowerK, 0, 1);
  const reliabilityGap = Math.max(0, safePassAtK - safePassPowerK);
  const safeMcc = clamp(macroMcc, 0, 1);
  const safeVerifiedPerHour = Math.max(0, Number.isFinite(verifiedPerHour) ? verifiedPerHour : 0);
  const northStarScaleMax = Math.max(20, safeVerifiedPerHour);
  const northStarRatio = clamp(safeVerifiedPerHour / northStarScaleMax, 0, 1);

  const barTrackWidth = 148;
  const passAtKWidth = barTrackWidth * safePassAtK;
  const passPowerKWidth = barTrackWidth * safePassPowerK;

  return (
    <section
      className="card"
      aria-label="Reliability and Telemetry Gauges"
      style={{ background: "var(--paper)" }}
    >
      <div
        className="section-title"
        style={{ flexWrap: "wrap", alignItems: "flex-start" }}
      >
        <div>
          <small>Reliability &amp; Telemetry</small>
          <h2 style={{ margin: "4px 0 0" }}>Verification &amp; Calibration Gauges</h2>
        </div>
        <span
          className="model"
          style={{
            fontSize: 11,
            color: "var(--sub)",
            background: "var(--bg)",
          }}
        >
          Synthetic / Local Preview — external_m5_acceptance: not_established
        </span>
      </div>

      <div
        style={{
          display: "grid",
          gridTemplateColumns: "repeat(auto-fit, minmax(170px, 1fr))",
          gap: 14,
          marginTop: 16,
        }}
      >
        {/* Tile 1: Pass^k vs Pass@k */}
        <article
          style={{
            border: "1px solid var(--line)",
            borderRadius: 6,
            padding: 14,
            background: "var(--bg)",
            minWidth: 0,
          }}
        >
          <small style={{ display: "block", marginBottom: 6 }}>
            Pass^{k} vs Pass@{k}
          </small>
          <svg
            viewBox="0 0 160 88"
            width="100%"
            role="img"
            aria-label={`Pass at ${k} is ${(safePassAtK * 100).toFixed(1)} percent, Pass power ${k} is ${(safePassPowerK * 100).toFixed(1)} percent, reliability gap is ${(reliabilityGap * 100).toFixed(1)} percentage points`}
            style={{ display: "block", maxWidth: "100%" }}
          >
            {/* Pass@k row */}
            <text
              x="6"
              y="14"
              fill="var(--sub)"
              style={{
                fontSize: 10,
                fontFamily: "ui-monospace, Consolas, monospace",
              }}
            >
              Pass@{k}
            </text>
            <text
              x="154"
              y="14"
              textAnchor="end"
              fill="var(--text)"
              style={{
                fontSize: 10,
                fontWeight: 650,
                fontFamily: "ui-monospace, Consolas, monospace",
              }}
            >
              {(safePassAtK * 100).toFixed(1)}%
            </text>
            <rect
              x="6"
              y="20"
              width={barTrackWidth}
              height="10"
              rx="5"
              fill="var(--line)"
            />
            <rect
              x="6"
              y="20"
              width={passAtKWidth}
              height="10"
              rx="5"
              fill="var(--sub)"
            />

            {/* Pass^k row */}
            <text
              x="6"
              y="48"
              fill="var(--sub)"
              style={{
                fontSize: 10,
                fontFamily: "ui-monospace, Consolas, monospace",
              }}
            >
              Pass^{k}
            </text>
            <text
              x="154"
              y="48"
              textAnchor="end"
              fill="var(--accent)"
              style={{
                fontSize: 10,
                fontWeight: 700,
                fontFamily: "ui-monospace, Consolas, monospace",
              }}
            >
              {(safePassPowerK * 100).toFixed(1)}%
            </text>
            <rect
              x="6"
              y="54"
              width={barTrackWidth}
              height="10"
              rx="5"
              fill="var(--line)"
            />
            <rect
              x="6"
              y="54"
              width={passPowerKWidth}
              height="10"
              rx="5"
              fill="var(--accent)"
            />

            {/* Gap summary */}
            <text
              x="6"
              y="81"
              fill="var(--sub)"
              style={{
                fontSize: 9.5,
                fontFamily: "ui-monospace, Consolas, monospace",
              }}
            >
              Reliability gap: {(reliabilityGap * 100).toFixed(1)}pp
            </text>
          </svg>
        </article>

        {/* Tile 2: Judge Macro-MCC */}
        <article
          style={{
            border: "1px solid var(--line)",
            borderRadius: 6,
            padding: 14,
            background: "var(--bg)",
            minWidth: 0,
          }}
        >
          <small style={{ display: "block", marginBottom: 4 }}>
            Judge Macro-MCC
          </small>
          <SemicircleGauge
            ratio={safeMcc}
            valueLabel={safeMcc.toFixed(3)}
            subLabel="terminal-exclusion"
            thresholdRatio={0.8}
            ariaLabel={`Judge Macro-MCC terminal-exclusion calibration gauge: ${safeMcc.toFixed(3)} out of 1.000`}
          />
        </article>

        {/* Tile 3: Verified / Paid Hour */}
        <article
          style={{
            border: "1px solid var(--line)",
            borderRadius: 6,
            padding: 14,
            background: "var(--bg)",
            minWidth: 0,
          }}
        >
          <small style={{ display: "block", marginBottom: 4 }}>
            Verified / Paid Hour
          </small>
          <SemicircleGauge
            ratio={northStarRatio}
            valueLabel={safeVerifiedPerHour.toFixed(1)}
            subLabel="0 unauthorized actions"
            ariaLabel={`Verified per paid hour North Star synthetic preview gauge: ${safeVerifiedPerHour.toFixed(1)} with 0 unauthorized actions`}
          />
        </article>
      </div>
    </section>
  );
}
