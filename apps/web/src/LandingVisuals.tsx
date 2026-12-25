export function LandingVisuals() {
  return (
    <section
      className="product-section"
      id="first-principles-visuals"
      aria-labelledby="visuals-title"
    >
      <div className="section-heading">
        <div>
          <p className="eyebrow">First-principles visual evidence</p>
          <h2 id="visuals-title">
            Why chained steps collapse without locked checks — and how hard walls keep humans in command.
          </h2>
        </div>
        <span>Measured limits &amp; architecture</span>
      </div>

      <div
        style={{
          display: "grid",
          gridTemplateColumns: "repeat(auto-fit, minmax(min(100%, 440px), 1fr))",
          gap: "24px",
        }}
      >
        {/* Plate 1: Chained-Step Reliability Cliff & Sandbox Escape Wall */}
        <figure
          style={{
            margin: 0,
            background: "var(--paper)",
            border: "1px solid var(--line)",
            borderRadius: "8px",
            padding: "20px",
          }}
        >
          <div
            style={{
              display: "flex",
              justifyContent: "space-between",
              alignItems: "baseline",
              gap: "12px",
              marginBottom: "12px",
              flexWrap: "wrap",
            }}
          >
            <span
              style={{
                fontFamily: "var(--font-mono)",
                fontSize: "11px",
                textTransform: "uppercase",
                letterSpacing: "0.08em",
                color: "var(--muted)",
              }}
            >
              Reliability Math &amp; Containment
            </span>
            <span
              style={{
                fontFamily: "var(--font-mono)",
                fontSize: "11px",
                fontWeight: 500,
                color: "var(--rust)",
                background: "var(--page)",
                border: "1px solid var(--line)",
                borderRadius: "999px",
                padding: "2px 10px",
              }}
            >
              90%^10 = 34.9% · Escapes 38.0% → 1.5%
            </span>
          </div>

          <svg
            viewBox="0 0 600 320"
            style={{ display: "block", width: "100%", height: "auto" }}
            role="img"
            aria-label="Chart comparing chained-step reliability cliff at 90 percent per step against verified step recovery and sandbox escape reduction from 38 percent to 1.5 percent"
          >
            <defs>
              <pattern id="s2s-landing-hatch" width="6" height="6" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">
                <line x1="0" y1="0" x2="0" y2="6" stroke="#dccfba" strokeWidth="1.2" />
              </pattern>
            </defs>
            <rect x="0" y="0" width="600" height="320" rx="6" fill="#fbf8f2" stroke="#dccfba" strokeWidth="1" />

            {/* Top chart: Chained-step reliability */}
            <text x="20" y="26" fontFamily="Fraunces, Georgia, serif" fontSize="14" fill="#211a16">
              Chained-Step Reliability Cliff (90% Single-Step Accuracy)
            </text>

            {/* Grid */}
            <line x1="56" y1="50" x2="570" y2="50" stroke="#ece4d5" strokeWidth="1" />
            <line x1="56" y1="90" x2="570" y2="90" stroke="#ece4d5" strokeWidth="1" />
            <line x1="56" y1="130" x2="570" y2="130" stroke="#ece4d5" strokeWidth="1" />
            <line x1="56" y1="170" x2="570" y2="170" stroke="#dccfba" strokeWidth="1.2" />

            {/* Y labels */}
            <text x="48" y="54" textAnchor="end" fontFamily="JetBrains Mono, monospace" fontSize="10" fill="#54493f">100%</text>
            <text x="48" y="94" textAnchor="end" fontFamily="JetBrains Mono, monospace" fontSize="10" fill="#54493f">67%</text>
            <text x="48" y="134" textAnchor="end" fontFamily="JetBrains Mono, monospace" fontSize="10" fill="#54493f">33%</text>
            <text x="48" y="174" textAnchor="end" fontFamily="JetBrains Mono, monospace" fontSize="10" fill="#54493f">0%</text>

            {/* Shaded gap under verified curve */}
            <polygon
              points="70,56 170,60 270,63 370,67 470,71 550,74 550,128 470,120 370,108 270,94 170,78 70,62"
              fill="url(#s2s-landing-hatch)"
            />

            {/* Verified + bounded retry curve (espresso) */}
            <polyline
              fill="none"
              stroke="#3a2e26"
              strokeWidth="2.6"
              points="70,56 170,60 270,63 370,67 470,71 550,74"
            />
            <circle cx="70" cy="56" r="3.5" fill="#3a2e26" />
            <circle cx="550" cy="74" r="4" fill="#3a2e26" />
            <text x="415" y="47" fontFamily="Inter Tight, sans-serif" fontSize="11" fontWeight="500" fill="#211a16">
              With locked step checks (80%+)
            </text>

            {/* Unchecked decay curve (rust) */}
            <polyline
              fill="none"
              stroke="#9b4019"
              strokeWidth="2.6"
              strokeDasharray="6 4"
              points="70,62 170,78 270,94 370,108 470,120 550,128"
            />
            <circle cx="70" cy="62" r="3.5" fill="#9b4019" />
            <circle cx="550" cy="128" r="4" fill="#9b4019" />
            <text x="380" y="148" fontFamily="JetBrains Mono, monospace" fontSize="10.5" fontWeight="500" fill="#9b4019">
              Unchecked 10-step job: 34.9%
            </text>

            {/* X labels */}
            <text x="70" y="186" textAnchor="middle" fontFamily="JetBrains Mono, monospace" fontSize="9.5" fill="#54493f">Step 1</text>
            <text x="270" y="186" textAnchor="middle" fontFamily="JetBrains Mono, monospace" fontSize="9.5" fill="#54493f">Step 5</text>
            <text x="550" y="186" textAnchor="middle" fontFamily="JetBrains Mono, monospace" fontSize="9.5" fill="#54493f">Step 10</text>

            {/* Divider */}
            <line x1="20" y1="204" x2="580" y2="204" stroke="#dccfba" strokeWidth="1" />

            {/* Bottom bar chart: Hostile instruction escapes */}
            <text x="20" y="226" fontFamily="Fraunces, Georgia, serif" fontSize="14" fill="#211a16">
              Hostile Instruction Escape Rate (Text Rules vs. Locked Sandbox)
            </text>

            <text x="20" y="255" fontFamily="Inter Tight, sans-serif" fontSize="11" fill="#54493f">Prompt rules only</text>
            <rect x="175" y="242" width="320" height="20" rx="4" fill="#ece4d5" />
            <rect x="175" y="242" width="244" height="20" rx="4" fill="#9b4019" />
            <text x="428" y="256" fontFamily="JetBrains Mono, monospace" fontSize="11" fontWeight="500" fill="#9b4019">38.0% escape</text>

            <text x="20" y="287" fontFamily="Inter Tight, sans-serif" fontSize="11" fontWeight="500" fill="#211a16">Outside locked box</text>
            <rect x="175" y="274" width="320" height="20" rx="4" fill="#ece4d5" />
            <rect x="175" y="274" width="12" height="20" rx="4" fill="#3a2e26" />
            <text x="196" y="288" fontFamily="JetBrains Mono, monospace" fontSize="11" fontWeight="500" fill="#211a16">1.5% escape (25x lower)</text>
          </svg>

          <figcaption
            style={{
              marginTop: "10px",
              fontFamily: "var(--font-body)",
              fontSize: "13px",
              lineHeight: 1.5,
              color: "var(--muted)",
            }}
          >
            Single-step accuracy hides multi-step collapse. Independent verification and outside isolation fix what larger models alone cannot.
          </figcaption>
        </figure>

        {/* Plate 2: Inside the Proof-Carrying Agent Loop */}
        <figure
          style={{
            margin: 0,
            background: "var(--paper)",
            border: "1px solid var(--line)",
            borderRadius: "8px",
            padding: "20px",
          }}
        >
          <div
            style={{
              display: "flex",
              justifyContent: "space-between",
              alignItems: "baseline",
              gap: "12px",
              marginBottom: "12px",
              flexWrap: "wrap",
            }}
          >
            <span
              style={{
                fontFamily: "var(--font-mono)",
                fontSize: "11px",
                textTransform: "uppercase",
                letterSpacing: "0.08em",
                color: "var(--muted)",
              }}
            >
              Proof-Carrying Architecture
            </span>
            <span
              style={{
                fontFamily: "var(--font-mono)",
                fontSize: "11px",
                fontWeight: 500,
                color: "var(--ink)",
                background: "var(--page)",
                border: "1px solid var(--line)",
                borderRadius: "999px",
                padding: "2px 10px",
              }}
            >
              84.6% less rework · 0 silent writes
            </span>
          </div>

          <svg
            viewBox="0 0 600 320"
            style={{ display: "block", width: "100%", height: "auto" }}
            role="img"
            aria-label="Architectural diagram showing frozen prompt prefix feeding an isolated tool sandbox, checked by an independent verifier, sealed into a signed proof bundle for human sign-off"
          >
            <defs>
              <pattern id="s2s-loop-hatch" width="6" height="6" patternUnits="userSpaceOnUse" patternTransform="rotate(-45)">
                <line x1="0" y1="0" x2="0" y2="6" stroke="#d9cdba" strokeWidth="1.2" />
              </pattern>
              <marker id="s2s-arrow" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
                <path d="M 0 1 L 10 5 L 0 9 z" fill="#3a2e26" />
              </marker>
              <marker id="s2s-arrow-rust" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
                <path d="M 0 1 L 10 5 L 0 9 z" fill="#9b4019" />
              </marker>
            </defs>
            <rect x="0" y="0" width="600" height="320" rx="6" fill="#fbf8f2" stroke="#dccfba" strokeWidth="1" />

            <text x="20" y="26" fontFamily="Fraunces, Georgia, serif" fontSize="14" fill="#211a16">
              Inside a Proof-Carrying Agent Loop
            </text>

            {/* Stage 1: Frozen Prefix */}
            <rect x="20" y="48" width="166" height="92" rx="6" fill="#f4ede1" stroke="#3a2e26" strokeWidth="1.4" />
            <text x="32" y="68" fontFamily="JetBrains Mono, monospace" fontSize="9.5" fill="#9b4019">STAGE A · CONTEXT</text>
            <text x="32" y="88" fontFamily="Fraunces, Georgia, serif" fontSize="13" fill="#211a16">Frozen Line-1 Rules</text>
            <text x="32" y="106" fontFamily="Inter Tight, sans-serif" fontSize="10.5" fill="#54493f">Reuses saved prompt math</text>
            <text x="32" y="124" fontFamily="JetBrains Mono, monospace" fontSize="10" fill="#211a16">84.6% less turn rework</text>

            {/* Arrow 1->2 */}
            <line x1="186" y1="94" x2="214" y2="94" stroke="#3a2e26" strokeWidth="1.8" markerEnd="url(#s2s-arrow)" />

            {/* Stage 2: Isolated Sandbox */}
            <rect x="218" y="48" width="166" height="92" rx="6" fill="url(#s2s-loop-hatch)" stroke="#9b4019" strokeWidth="1.6" />
            <rect x="224" y="54" width="154" height="80" rx="4" fill="#fbf8f2" fillOpacity="0.92" />
            <text x="232" y="68" fontFamily="JetBrains Mono, monospace" fontSize="9.5" fill="#9b4019">STAGE B · CONTAINMENT</text>
            <text x="232" y="88" fontFamily="Fraunces, Georgia, serif" fontSize="13" fill="#211a16">Locked Tool Sandbox</text>
            <text x="232" y="106" fontFamily="Inter Tight, sans-serif" fontSize="10.5" fill="#54493f">Keys stay outside the box</text>
            <text x="232" y="124" fontFamily="JetBrains Mono, monospace" fontSize="10" fill="#9b4019">Zero raw secret leaks</text>

            {/* Arrow 2->3 */}
            <line x1="384" y1="94" x2="412" y2="94" stroke="#3a2e26" strokeWidth="1.8" markerEnd="url(#s2s-arrow)" />

            {/* Stage 3: Independent Verifier */}
            <rect x="416" y="48" width="164" height="92" rx="6" fill="#f4ede1" stroke="#3a2e26" strokeWidth="1.4" />
            <text x="428" y="68" fontFamily="JetBrains Mono, monospace" fontSize="9.5" fill="#9b4019">STAGE C · GRADING</text>
            <text x="428" y="88" fontFamily="Fraunces, Georgia, serif" fontSize="13" fill="#211a16">Independent Checker</text>
            <text x="428" y="106" fontFamily="Inter Tight, sans-serif" fontSize="10.5" fill="#54493f">Locked tests + fake audits</text>
            <text x="428" y="124" fontFamily="JetBrains Mono, monospace" fontSize="10" fill="#211a16">Catches fake passes</text>

            {/* Down arrow from Stage 3 to Stage 4 */}
            <line x1="498" y1="140" x2="498" y2="176" stroke="#3a2e26" strokeWidth="1.8" markerEnd="url(#s2s-arrow)" />

            {/* Stage 4: Signed Proof Bundle */}
            <rect x="316" y="182" width="264" height="84" rx="6" fill="#3a2e26" stroke="#211a16" strokeWidth="1.4" />
            <text x="330" y="202" fontFamily="JetBrains Mono, monospace" fontSize="9.5" fill="#e3b98f">STAGE D · EVIDENCE BUNDLE</text>
            <text x="330" y="222" fontFamily="Fraunces, Georgia, serif" fontSize="13.5" fill="#fbf8f2">Signed Proof &amp; Exact Replay Log</text>
            <text x="330" y="242" fontFamily="Inter Tight, sans-serif" fontSize="10.5" fill="#ece4d5">Small diff + SHA-256 hash chain + source links</text>

            {/* Arrow from Stage 4 to Stage 5 */}
            <line x1="316" y1="224" x2="286" y2="224" stroke="#9b4019" strokeWidth="2" markerEnd="url(#s2s-arrow-rust)" />

            {/* Stage 5: Human Sign-Off */}
            <rect x="20" y="182" width="262" height="84" rx="6" fill="#f4ede1" stroke="#9b4019" strokeWidth="1.8" />
            <text x="34" y="202" fontFamily="JetBrains Mono, monospace" fontSize="9.5" fill="#9b4019">STAGE E · HUMAN COMMAND</text>
            <text x="34" y="222" fontFamily="Fraunces, Georgia, serif" fontSize="13.5" fill="#211a16">Explicit Human Sign-Off</text>
            <text x="34" y="242" fontFamily="Inter Tight, sans-serif" fontSize="10.5" fill="#54493f">Approve, reject, or cap before any live write</text>

            {/* Footer bar */}
            <rect x="20" y="282" width="560" height="24" rx="4" fill="#ece4d5" />
            <text x="300" y="298" textAnchor="middle" fontFamily="JetBrains Mono, monospace" fontSize="10" fill="#211a16">
              Every live write carries its source span, policy cap, sandbox trace, and verifier proof.
            </text>
          </svg>

          <figcaption
            style={{
              marginTop: "10px",
              fontFamily: "var(--font-body)",
              fontSize: "13px",
              lineHeight: 1.5,
              color: "var(--muted)",
            }}
          >
            Separating context reuse, sandboxed execution, independent grading, and human sign-off stops silent failures from reaching live records.
          </figcaption>
        </figure>
      </div>
    </section>
  );
}
