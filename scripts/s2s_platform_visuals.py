#!/usr/bin/env python3
"""Handcrafted Sense-to-Silicon SVG visual plates for the Platform Architecture & SOTA Keynote and Whitepaper.

Strict cream-and-coffee editorial palette:
  - Canvas / Cream: #f4ede1
  - Paper / Card:   #fbf8f2
  - Sand / Track:   #ece4d5
  - Hairline:       #dccfba
  - Espresso Ink:   #211a16 / #3a2e26
  - Muted Roast:    #54493f
  - Accent Rust:    #9b4019 (sparingly for focal metrics & hard boundaries)
Fonts: Fraunces (display), Inter Tight (body), JetBrains Mono (data/labels).
"""

from __future__ import annotations


def svg_platform_four_layer_blueprint() -> str:
    return """
    <div class="visual-card">
      <div class="visual-caption">Agent OS System Design · Four Separated Boundaries</div>
      <svg viewBox="0 0 560 340" class="deck-svg" font-family="'Inter Tight', system-ui, sans-serif" role="img" aria-label="Four-layer Agent OS system architecture separating execution containment, independent verification, measured learning, and human governance">
        <defs>
          <pattern id="s2s-p4-hatch" width="6" height="6" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">
            <line x1="0" y1="0" x2="0" y2="6" stroke="#d9cdba" stroke-width="1.2"/>
          </pattern>
          <marker id="s2s-p4-arr" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto">
            <path d="M 0 1 L 10 5 L 0 9 z" fill="#3a2e26"/>
          </marker>
        </defs>
        <rect x="0" y="0" width="560" height="340" rx="6" fill="#fbf8f2" stroke="#dccfba" stroke-width="1"/>
        <text x="20" y="26" font-family="'Fraunces', Georgia, serif" font-size="13" fill="#211a16">Four Separated Operating Layers — Zero Unchecked Live Writes</text>

        <!-- Layer 4: Human Governance (Top) -->
        <rect x="20" y="42" width="520" height="58" rx="6" fill="#3a2e26"/>
        <text x="34" y="61" font-family="'JetBrains Mono', monospace" font-size="9" fill="#e3b98f">GOVERNANCE &amp; TENANT ISOLATION</text>
        <text x="526" y="61" text-anchor="end" font-family="'JetBrains Mono', monospace" font-size="9.5" font-weight="500" fill="#e3b98f">0 LEAKS</text>
        <text x="34" y="83" font-family="'Fraunces', Georgia, serif" font-size="12" fill="#fbf8f2">Human Sign-Off Gate · Row-Level Tenant Isolation · SHA-256 Replay Ledger</text>

        <!-- Layer 3: Measured Learning -->
        <rect x="20" y="112" width="520" height="58" rx="6" fill="#f4ede1" stroke="#3a2e26" stroke-width="1.2"/>
        <text x="34" y="131" font-family="'JetBrains Mono', monospace" font-size="9" fill="#9b4019">MEASURED IMPROVEMENT</text>
        <text x="526" y="131" text-anchor="end" font-family="'JetBrains Mono', monospace" font-size="9.5" font-weight="500" fill="#211a16">&gt;90% CHIP USE</text>
        <text x="34" y="153" font-family="'Fraunces', Georgia, serif" font-size="12" fill="#211a16">Exact Word-Piece Logger · Bounded Async Queue · Forced Pivot Governor</text>

        <!-- Layer 2: Independent Verification -->
        <rect x="20" y="182" width="520" height="58" rx="6" fill="#fbf8f2" stroke="#9b4019" stroke-width="1.6"/>
        <text x="34" y="201" font-family="'JetBrains Mono', monospace" font-size="9" fill="#9b4019">INDEPENDENT VERIFICATION</text>
        <text x="526" y="201" text-anchor="end" font-family="'JetBrains Mono', monospace" font-size="9.5" font-weight="500" fill="#9b4019">PROOF BUNDLE</text>
        <text x="34" y="223" font-family="'Fraunces', Georgia, serif" font-size="12" fill="#211a16">Locked Post-Run Test Cages · Balanced Fake-Pass Audits · Source Spans</text>

        <!-- Layer 1: Contained Execution (Bottom) -->
        <rect x="20" y="252" width="520" height="62" rx="6" fill="url(#s2s-p4-hatch)" stroke="#3a2e26" stroke-width="1.4"/>
        <rect x="26" y="258" width="508" height="50" rx="4" fill="#fbf8f2" fill-opacity="0.92"/>
        <text x="36" y="274" font-family="'JetBrains Mono', monospace" font-size="9" fill="#54493f">CONTAINED EXECUTION</text>
        <text x="524" y="274" text-anchor="end" font-family="'JetBrains Mono', monospace" font-size="9.5" font-weight="500" fill="#211a16">84.6% LESS REWORK</text>
        <text x="36" y="295" font-family="'Fraunces', Georgia, serif" font-size="12" fill="#211a16">Frozen Prefix Compiler · Throwaway Sandboxes · External Key Proxy</text>

        <!-- Upward proof flow arrows -->
        <line x1="280" y1="252" x2="280" y2="242" stroke="#3a2e26" stroke-width="1.6" marker-end="url(#s2s-p4-arr)"/>
        <line x1="280" y1="182" x2="280" y2="172" stroke="#3a2e26" stroke-width="1.6" marker-end="url(#s2s-p4-arr)"/>
        <line x1="280" y1="112" x2="280" y2="102" stroke="#3a2e26" stroke-width="1.6" marker-end="url(#s2s-p4-arr)"/>
      </svg>
    </div>
    """


def svg_modular_building_blocks_grid() -> str:
    blocks = [
        ("CONTEXT", "Frozen Prefix Compiler", "Locks line 1 · -84.6% rework"),
        ("TOOLS", "On-Demand Manual Loader", "Loads on use · -89.6% bloat"),
        ("ISOLATION", "Locked Tool Sandbox", "Throwaway box · 1.5% escape"),
        ("SECRETS", "Scoped Credential Proxy", "Keys stay outside · 0 leaks"),
        ("GRADING", "Balanced Grader Cage", "Locked tests + cheat audits"),
        ("LOGGING", "Exact Word-Piece Logger", "Native IDs · 7.15x merge"),
        ("CONTROL", "Single-Writer &amp; Pivot", "No clashes · breaks 5x loops"),
        ("TRUST", "Signed Proof &amp; Sign-Off", "Small diff + SHA-256 chain"),
    ]
    cards = []
    for idx, (tag, title, sub) in enumerate(blocks):
        col = idx % 2
        row = idx // 2
        x = 18 + col * 266
        y = 42 + row * 72
        accent = "#9b4019" if idx in (2, 4, 7) else "#3a2e26"
        bg = "#f4ede1" if idx in (0, 3, 5, 6) else "#fbf8f2"
        cards.append(
            f'<rect x="{x}" y="{y}" width="254" height="62" rx="6" fill="{bg}" stroke="{accent}" stroke-width="1.2"/>'
            f'<text x="{x + 12}" y="{y + 18}" font-family="\'JetBrains Mono\', monospace" font-size="8.5" font-weight="500" fill="{accent}">{tag}</text>'
            f'<text x="{x + 12}" y="{y + 37}" font-family="\'Fraunces\', Georgia, serif" font-size="12" fill="#211a16">{title}</text>'
            f'<text x="{x + 12}" y="{y + 52}" font-family="\'Inter Tight\', sans-serif" font-size="10" fill="#54493f">{sub}</text>'
        )
    return f"""
    <div class="visual-card">
      <div class="visual-caption">Eight Composable Building Blocks · Clean Contracts</div>
      <svg viewBox="0 0 556 336" class="deck-svg" font-family="'Inter Tight', system-ui, sans-serif" role="img" aria-label="Grid of eight reusable Agent OS modular building blocks spanning context, tools, isolation, secrets, grading, logging, control, and human sign-off">
        <rect x="0" y="0" width="556" height="336" rx="6" fill="#fbf8f2" stroke="#dccfba" stroke-width="1"/>
        <text x="18" y="26" font-family="'Fraunces', Georgia, serif" font-size="13" fill="#211a16">Reusable Platform Primitives (Each Enforces One Measurable Limit)</text>
        {"".join(cards)}
      </svg>
    </div>
    """


def svg_product_composition_matrix() -> str:
    modules = [
        "Frozen Prefix & Manuals",
        "Locked Sandbox & Proxy",
        "Independent Grader Cage",
        "Exact Word-Piece Logger",
        "Single-Writer / Pivot Lock",
        "Signed Proof & Sign-Off",
    ]
    products = ["VaultOps", "ForgeProof", "CiteDesk", "ScottyStudio"]
    # 2 = primary focus (rust), 1 = shared core (espresso)
    matrix = [
        [1, 2, 1, 1],
        [2, 2, 1, 1],
        [1, 2, 2, 2],
        [1, 1, 1, 2],
        [2, 2, 1, 1],
        [2, 2, 2, 1],
    ]
    rows_svg = []
    for r, mod in enumerate(modules):
        y = 78 + r * 38
        fill_row = "#f4ede1" if r % 2 == 0 else "#fbf8f2"
        rows_svg.append(f'<rect x="16" y="{y - 22}" width="528" height="34" rx="4" fill="{fill_row}"/>')
        rows_svg.append(f'<text x="26" y="{y}" font-size="10.8" font-weight="500" fill="#211a16">{mod}</text>')
        for c, val in enumerate(matrix[r]):
            cx = 250 + c * 78
            if val == 2:
                rows_svg.append(f'<circle cx="{cx}" cy="{y - 4}" r="8" fill="#9b4019"/>')
                rows_svg.append(f'<circle cx="{cx}" cy="{y - 4}" r="3" fill="#fbf8f2"/>')
            else:
                rows_svg.append(f'<circle cx="{cx}" cy="{y - 4}" r="6.5" fill="#3a2e26"/>')
    headers_svg = "".join(
        f'<text x="{250 + c * 78}" y="46" text-anchor="middle" font-family="\'JetBrains Mono\', monospace" font-size="9.5" font-weight="500" fill="#211a16">{p}</text>'
        for c, p in enumerate(products)
    )
    return f"""
    <div class="visual-card">
      <div class="visual-caption">Product Composition Matrix · One Audited Core, Four Workspaces</div>
      <svg viewBox="0 0 560 332" class="deck-svg" font-family="'Inter Tight', system-ui, sans-serif" role="img" aria-label="Matrix showing how VaultOps, ForgeProof, CiteDesk, and ScottyStudio all reuse the same six core platform module groups">
        <rect x="0" y="0" width="560" height="332" rx="6" fill="#fbf8f2" stroke="#dccfba" stroke-width="1"/>
        <text x="18" y="24" font-family="'Fraunces', Georgia, serif" font-size="13" fill="#211a16">Shared Module Reuse Across Finance, Code, Research, and Audits</text>
        {headers_svg}
        <line x1="16" y1="54" x2="544" y2="54" stroke="#dccfba" stroke-width="1"/>
        {"".join(rows_svg)}
        <circle cx="28" cy="312" r="5.5" fill="#9b4019"/><text x="40" y="316" font-size="9.8" fill="#54493f">Primary domain wedge</text>
        <circle cx="195" cy="312" r="5" fill="#3a2e26"/><text x="207" y="316" font-size="9.8" fill="#54493f">Inherited from shared safety core (zero duplicate infra)</text>
      </svg>
    </div>
    """


def svg_silicon_to_software_stack() -> str:
    return """
    <div class="visual-card">
      <div class="visual-caption">Sense-to-Silicon Stack · Hardware Physics to Human Review</div>
      <svg viewBox="0 0 560 340" class="deck-svg" font-family="'Inter Tight', system-ui, sans-serif" role="img" aria-label="Full stack diagram from silicon math units and high-bandwidth memory pipes up through split reading and writing pools, frozen prefix compiler, sandbox containment, and human sign-off">
        <defs>
          <pattern id="s2s-si-hatch" width="6" height="6" patternUnits="userSpaceOnUse" patternTransform="rotate(-45)">
            <line x1="0" y1="0" x2="0" y2="6" stroke="#d9cdba" stroke-width="1.2"/>
          </pattern>
        </defs>
        <rect x="0" y="0" width="560" height="340" rx="6" fill="#fbf8f2" stroke="#dccfba" stroke-width="1"/>
        <text x="20" y="26" font-family="'Fraunces', Georgia, serif" font-size="13" fill="#211a16">From Chip Math &amp; Memory Pipes to Predictable Agent Latency</text>

        <!-- Bottom hardware split -->
        <rect x="20" y="226" width="252" height="92" rx="6" fill="url(#s2s-si-hatch)" stroke="#3a2e26" stroke-width="1.4"/>
        <rect x="26" y="232" width="240" height="80" rx="4" fill="#fbf8f2" fill-opacity="0.93"/>
        <text x="36" y="249" font-family="'JetBrains Mono', monospace" font-size="9" fill="#9b4019">PROMPT READING POOL (PREFILL)</text>
        <text x="36" y="268" font-family="'Fraunces', Georgia, serif" font-size="12.5" fill="#211a16">Chip Math-Bound</text>
        <text x="36" y="286" font-size="10.2" fill="#54493f">Processes long tool logs in parallel</text>
        <text x="36" y="302" font-family="'JetBrains Mono', monospace" font-size="9.5" fill="#211a16">Cut 84.6% by Frozen Line-1 Rules</text>

        <rect x="288" y="226" width="252" height="92" rx="6" fill="#3a2e26"/>
        <text x="302" y="249" font-family="'JetBrains Mono', monospace" font-size="9" fill="#e3b98f">REPLY WRITING POOL (DECODE)</text>
        <text x="302" y="268" font-family="'Fraunces', Georgia, serif" font-size="12.5" fill="#fbf8f2">Memory-Pipe-Bound</text>
        <text x="302" y="286" font-size="10.2" fill="#ece4d5">Streams one word piece at a time</text>
        <text x="302" y="302" font-family="'JetBrains Mono', monospace" font-size="9.5" fill="#e3b98f">Protected from long-read stalls</text>

        <!-- Middle software harness -->
        <rect x="20" y="132" width="520" height="74" rx="6" fill="#f4ede1" stroke="#3a2e26" stroke-width="1.2"/>
        <text x="34" y="151" font-family="'JetBrains Mono', monospace" font-size="9" fill="#9b4019">CONTEXT &amp; EXECUTION HARNESS</text>
        <text x="34" y="170" font-family="'Fraunces', Georgia, serif" font-size="12.5" fill="#211a16">245k → 37.8k Word Pieces Re-Read · 89.6% Smaller Tool Manuals</text>
        <text x="34" y="190" font-size="10.4" fill="#54493f">Append-only tail preserves saved prompt memory; tools run inside locked throwaway containers.</text>

        <!-- Top human & verification layer -->
        <rect x="20" y="46" width="520" height="68" rx="6" fill="#fbf8f2" stroke="#9b4019" stroke-width="1.6"/>
        <text x="34" y="65" font-family="'JetBrains Mono', monospace" font-size="9" fill="#9b4019">VERIFICATION &amp; HUMAN ATTENTION</text>
        <text x="34" y="84" font-family="'Fraunces', Georgia, serif" font-size="12.5" fill="#211a16">Small Proof-Carrying Diffs + Explicit Human Approval</text>
        <text x="34" y="102" font-size="10.4" fill="#54493f">Hardware speed only matters when independent checkers and humans can verify outcomes safely.</text>

        <!-- Connectors -->
        <line x1="146" y1="226" x2="146" y2="206" stroke="#3a2e26" stroke-width="1.6"/>
        <line x1="414" y1="226" x2="414" y2="206" stroke="#3a2e26" stroke-width="1.6"/>
        <line x1="280" y1="132" x2="280" y2="114" stroke="#9b4019" stroke-width="1.8"/>
      </svg>
    </div>
    """


def svg_trends_subtrends_horizon_map() -> str:
    trends = [
        ("Deterministic Harnesses", "Frozen prefixes · On-demand manuals · Split serving"),
        ("External Containment", "Micro-VM boxes · Scoped key proxies · Digest privacy"),
        ("Verifier-First Moats", "Post-run cages · Cheat audits · Four-part scorecards"),
        ("Structured Multi-Agent", "One writer lock · Blind reviewers · Forced pivots"),
        ("Measured Improvement", "Trace-guided edits · Exact ID logs · Async queues"),
        ("Human-Speed Governance", "Small proof diffs · Tenant caps · SHA-256 replay"),
    ]
    rows = []
    for idx, (title, subs) in enumerate(trends):
        y = 44 + idx * 47
        is_hi = idx in (1, 2, 5)
        border = "#9b4019" if is_hi else "#dccfba"
        bg = "#f4ede1" if is_hi else "#fbf8f2"
        pill = "#9b4019" if is_hi else "#3a2e26"
        rows.append(
            f'<rect x="18" y="{y}" width="524" height="39" rx="5" fill="{bg}" stroke="{border}" stroke-width="1.1"/>'
            f'<rect x="26" y="{y + 10}" width="6" height="19" rx="3" fill="{pill}"/>'
            f'<text x="42" y="{y + 18}" font-family="\'Fraunces\', Georgia, serif" font-size="11.5" fill="#211a16">{title}</text>'
            f'<text x="42" y="{y + 32}" font-family="\'JetBrains Mono\', monospace" font-size="9" fill="#54493f">{subs}</text>'
        )
    return f"""
    <div class="visual-card">
      <div class="visual-caption">2026–2030 Field Map · Six Macro Trends &amp; Eighteen Subtrends</div>
      <svg viewBox="0 0 560 338" class="deck-svg" font-family="'Inter Tight', system-ui, sans-serif" role="img" aria-label="Map of six structural AI agent trends and eighteen concrete subtrends shaping 2026 through 2030">
        <rect x="0" y="0" width="560" height="338" rx="6" fill="#fbf8f2" stroke="#dccfba" stroke-width="1"/>
        <text x="18" y="26" font-family="'Fraunces', Georgia, serif" font-size="13" fill="#211a16">Where Autonomous Software Is Headed (Six Trends × Three Subtrends)</text>
        {"".join(rows)}
      </svg>
    </div>
    """


def svg_verification_flywheel_loop() -> str:
    return """
    <div class="visual-card">
      <div class="visual-caption">Closed Improvement Loop · Fast Workflow Edits + Slow Async Weights</div>
      <svg viewBox="0 0 560 336" class="deck-svg" font-family="'Inter Tight', system-ui, sans-serif" role="img" aria-label="Diagram of two-speed improvement loop: fast trace-guided workflow edits in hours and slow exact-logged bounded parallel weight training at over 90 percent chip utilization">
        <defs>
          <marker id="s2s-fw-arr" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto">
            <path d="M 0 1 L 10 5 L 0 9 z" fill="#3a2e26"/>
          </marker>
          <marker id="s2s-fw-rust" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto">
            <path d="M 0 1 L 10 5 L 0 9 z" fill="#9b4019"/>
          </marker>
        </defs>
        <rect x="0" y="0" width="560" height="336" rx="6" fill="#fbf8f2" stroke="#dccfba" stroke-width="1"/>
        <text x="20" y="26" font-family="'Fraunces', Georgia, serif" font-size="13" fill="#211a16">Two-Speed Improvement: Fix Workflows First, Train Weights Second</text>

        <!-- Fast loop (top) -->
        <rect x="20" y="48" width="246" height="106" rx="6" fill="#f4ede1" stroke="#9b4019" stroke-width="1.5"/>
        <text x="34" y="68" font-family="'JetBrains Mono', monospace" font-size="9" fill="#9b4019">FAST LOOP · HOURS</text>
        <text x="34" y="88" font-family="'Fraunces', Georgia, serif" font-size="13" fill="#211a16">Trace-Guided Workflow Edits</text>
        <text x="34" y="108" font-size="10.4" fill="#54493f">Inspect full failure traces, tighten</text>
        <text x="34" y="123" font-size="10.4" fill="#54493f">tool manuals &amp; fix broken rubrics.</text>
        <text x="34" y="142" font-family="'JetBrains Mono', monospace" font-size="9.5" fill="#211a16">Dense signal · zero GPU cost</text>

        <!-- Stall / Pivot Guard (top right) -->
        <rect x="294" y="48" width="246" height="106" rx="6" fill="#fbf8f2" stroke="#3a2e26" stroke-width="1.3"/>
        <text x="308" y="68" font-family="'JetBrains Mono', monospace" font-size="9" fill="#54493f">STALL PROTECTION</text>
        <text x="308" y="88" font-family="'Fraunces', Georgia, serif" font-size="13" fill="#211a16">Forced Fresh-Context Pivot</text>
        <text x="308" y="108" font-size="10.4" fill="#54493f">Detects 5x local-tweak loops and</text>
        <text x="308" y="123" font-size="10.4" fill="#54493f">resets context to try a new plan.</text>
        <text x="308" y="142" font-family="'JetBrains Mono', monospace" font-size="9.5" fill="#9b4019">Breaks local-optima trap</text>

        <line x1="266" y1="101" x2="290" y2="101" stroke="#9b4019" stroke-width="1.8" marker-end="url(#s2s-fw-rust)"/>

        <!-- Slow loop (bottom) -->
        <rect x="20" y="182" width="520" height="110" rx="6" fill="#3a2e26"/>
        <text x="36" y="203" font-family="'JetBrains Mono', monospace" font-size="9" fill="#e3b98f">SLOW LOOP · VERIFIED WEIGHT UPDATES</text>
        <text x="36" y="224" font-family="'Fraunces', Georgia, serif" font-size="13.5" fill="#fbf8f2">Exact Word-Piece Logs + Bounded Parallel Training Queue</text>
        <text x="36" y="246" font-size="10.8" fill="#ece4d5">• Native word-piece IDs merge shared multi-turn prefixes (7.15x less training work).</text>
        <text x="36" y="264" font-size="10.8" fill="#ece4d5">• Bounded staleness queue lifts active chip utilization from 29% to &gt;90%.</text>
        <text x="36" y="282" font-size="10.8" fill="#e3b98f">• Candidate weights ship only after beating baselines on unseen locked test cages.</text>

        <line x1="143" y1="154" x2="143" y2="178" stroke="#3a2e26" stroke-width="1.8" marker-end="url(#s2s-fw-arr)"/>
        <line x1="417" y1="182" x2="417" y2="158" stroke="#9b4019" stroke-width="1.8" marker-end="url(#s2s-fw-rust)"/>

        <!-- Footer -->
        <text x="280" y="318" text-anchor="middle" font-family="'JetBrains Mono', monospace" font-size="9.8" fill="#54493f">Every loop iteration is gated by independent tests and reversible snapshots.</text>
      </svg>
    </div>
    """


PLATFORM_SVG_VISUAL_REGISTRY = {
    "platform_four_layer_blueprint": svg_platform_four_layer_blueprint,
    "modular_building_blocks_grid": svg_modular_building_blocks_grid,
    "product_composition_matrix": svg_product_composition_matrix,
    "silicon_to_software_stack": svg_silicon_to_software_stack,
    "trends_subtrends_horizon_map": svg_trends_subtrends_horizon_map,
    "verification_flywheel_loop": svg_verification_flywheel_loop,
}
