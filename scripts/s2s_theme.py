"""Shared Sense-to-Silicon (S2S) drawing-set design system for offline HTML exports.

Pins the exact typography (self-hosted Fraunces, Inter Tight, JetBrains Mono from
apps/web/public/guide/fonts/), exact Signal Desk / Sense-to-Silicon palette tokens
from apps/web/src/guide.css, and reusable architectural SVG primitives (isometric
boxes, diagonal drafting hatch, and AI hardware prefill/decode silicon diagrams).
"""

from __future__ import annotations

import base64
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FONTS_DIR = ROOT / "apps" / "web" / "public" / "guide" / "fonts"

# Exact Sense-to-Silicon palette tokens from apps/web/src/guide.css & Guide.tsx
S2S_COLORS = {
    "pg": "#f4ede1",      # warm parchment ground
    "pp": "#fbf8f2",      # crisp paper sheet
    "sd": "#ece4d5",      # warm sand tint
    "ln": "#dccfba",      # fine architectural hairline border
    "ink": "#211a16",     # deep espresso ink
    "mut": "#54493f",     # muted espresso body/caption
    "ctl": "#8f7d69",     # drafting pencil / hatched ghost lines
    "esp": "#3a2e26",     # rich espresso header / dark band
    "pch": "#e3b98f",     # warm peach highlight on espresso
    "rust": "#9b4019",    # restrained terracotta rust (focal accent & italic em only)
    "rust_soft": "#f4e5dc",
    "rust_tint": "rgba(155, 64, 25, 0.12)",
}

_FONT_SPECS = [
    ("Fraunces", "normal", "400", "fraunces-latin-400-normal.woff2"),
    ("Fraunces", "italic", "400", "fraunces-latin-400-italic.woff2"),
    ("Fraunces", "normal", "500", "fraunces-latin-500-normal.woff2"),
    ("Inter Tight", "normal", "400", "inter-tight-latin-400-normal.woff2"),
    ("Inter Tight", "normal", "500", "inter-tight-latin-500-normal.woff2"),
    ("JetBrains Mono", "normal", "400", "jetbrains-mono-latin-400-normal.woff2"),
    ("JetBrains Mono", "normal", "500", "jetbrains-mono-latin-500-normal.woff2"),
]

_CACHED_FONT_CSS: str | None = None


def s2s_embedded_font_css() -> str:
    """Return offline @font-face declarations embedding the self-hosted S2S WOFF2 fonts."""
    global _CACHED_FONT_CSS
    if _CACHED_FONT_CSS is not None:
        return _CACHED_FONT_CSS
    rules: list[str] = []
    for family, style, weight, filename in _FONT_SPECS:
        path = FONTS_DIR / filename
        if not path.exists():
            continue
        b64 = base64.b64encode(path.read_bytes()).decode("ascii")
        rules.append(
            f"@font-face{{"
            f"font-family:'{family}';"
            f"font-style:{style};"
            f"font-weight:{weight};"
            f"font-display:swap;"
            f"src:url('data:font/woff2;base64,{b64}') format('woff2');"
            f"}}"
        )
    _CACHED_FONT_CSS = "\n    ".join(rules)
    return _CACHED_FONT_CSS


def s2s_root_vars_css() -> str:
    """Return CSS custom properties mapped to exact Sense-to-Silicon tokens.

    Aliases legacy exporter variable names (--cream, --cream-deep, --espresso, etc.)
    to the exact S2S values so every exporter immediately adopts the unified system.
    """
    c = S2S_COLORS
    return f"""    :root {{
      /* Exact Sense-to-Silicon tokens (apps/web/src/guide.css) */
      --pg: {c['pg']};
      --pp: {c['pp']};
      --sd: {c['sd']};
      --ln: {c['ln']};
      --ink: {c['ink']};
      --mut: {c['mut']};
      --ctl: {c['ctl']};
      --esp: {c['esp']};
      --pch: {c['pch']};
      --rust: {c['rust']};
      --rust-soft: {c['rust_soft']};
      --rust-tint: {c['rust_tint']};

      /* Legacy exporter aliases pinned to exact S2S tokens */
      --cream: {c['pp']};
      --cream-deep: {c['pg']};
      --cream-card: {c['pp']};
      --espresso: {c['ink']};
      --espresso-band: {c['esp']};
      --espresso-muted: {c['mut']};
      --line: {c['ln']};
      --sage: {c['mut']};
      --sage-soft: {c['sd']};

      /* Exact Sense-to-Silicon typography */
      --font-serif: 'Fraunces', Georgia, serif;
      --font-sans: 'Inter Tight', system-ui, -apple-system, sans-serif;
      --font-mono: 'JetBrains Mono', ui-monospace, Menlo, monospace;
    }}"""


def svg_s2s_ai_hardware_silicon_diagram() -> str:
    """Return a Sense-to-Silicon isometric architectural SVG for AI hardware analysis.

    Visualizes why agent workloads split into two opposing hardware regimes:
    - Prefill (prompt reading): compute-bound matrix units, cut 84.6% by frozen prefix reuse.
    - Decode (token writing): memory-bandwidth-bound HBM transfers, scaled by disaggregated pools.
    Uses exact S2S palette (#fbf8f2, #ece4d5, #dccfba, #211a16, #54493f, #8f7d69, #9b4019)
    and diagonal drafting-hatch (#s2s-hw-hatch) for wasted bandwidth zones.
    """
    return """<svg viewBox="0 0 760 360" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="Sense-to-Silicon AI Hardware Analysis: Disaggregated Prefill Compute vs. Decode Memory Bandwidth">
  <defs>
    <pattern id="s2s-hw-hatch" width="8" height="8" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">
      <rect width="8" height="8" fill="#fbf8f2"/>
      <path d="M0 0V8" stroke="#8f7d69" stroke-width="1"/>
    </pattern>
  </defs>
  <rect x="0" y="0" width="760" height="360" rx="6" fill="#fbf8f2" stroke="#dccfba" stroke-width="1.2"/>

  <!-- Architectural Header Bar -->
  <text x="24" y="28" font-family="'JetBrains Mono', monospace" font-size="10.5" font-weight="500" fill="#54493f" letter-spacing="0.06em">AI HARDWARE ARCHITECTURE · SILICON BOTTLENECK SPLIT</text>
  <text x="24" y="52" font-family="'Fraunces', Georgia, serif" font-size="18" font-weight="400" fill="#211a16">Why Agent Serving Splits Into <tspan font-style="italic" fill="#9b4019">Two Different Chips</tspan></text>
  <line x1="24" y1="64" x2="736" y2="64" stroke="#dccfba" stroke-width="1"/>

  <!-- Left Architectural Plate: Prefill (Compute-Bound) -->
  <rect x="24" y="80" width="340" height="214" rx="6" fill="#f4ede1" stroke="#dccfba" stroke-width="1.2"/>
  <text x="40" y="102" font-family="'JetBrains Mono', monospace" font-size="10.5" font-weight="500" fill="#211a16">01  PREFILL POOL · PROMPT READING</text>
  <text x="40" y="119" font-family="'Inter Tight', sans-serif" font-size="12.5" fill="#54493f">Bottleneck: chip math units (FLOPs) reading long context</text>

  <!-- Isometric Die Stack: Prefill -->
  <g transform="translate(52, 134)">
    <!-- Base wafer shadow -->
    <polygon points="10,96 130,66 250,96 130,126" fill="rgba(58,46,38,0.08)"/>
    <!-- Bottom layer: Shared Prefix Cache Store -->
    <polygon points="26,80 130,54 234,80 130,106" fill="#ece4d5" stroke="#211a16" stroke-width="1.4" stroke-linejoin="round"/>
    <polygon points="26,80 130,106 130,118 26,92" fill="#dccfba" stroke="#211a16" stroke-width="1.4" stroke-linejoin="round"/>
    <polygon points="234,80 130,106 130,118 234,92" fill="#ece4d5" stroke="#211a16" stroke-width="1.4" stroke-linejoin="round"/>
    <!-- Top layer: Tensor Compute Array (Focal Rust Highlight) -->
    <polygon points="46,44 130,22 214,44 130,66" fill="#fbf8f2" stroke="#9b4019" stroke-width="1.8" stroke-linejoin="round"/>
    <polygon points="46,44 130,66 130,78 46,56" fill="rgba(155,64,25,0.12)" stroke="#9b4019" stroke-width="1.8" stroke-linejoin="round"/>
    <polygon points="214,44 130,66 130,78 214,56" fill="#f4e5dc" stroke="#9b4019" stroke-width="1.8" stroke-linejoin="round"/>
    <!-- Matrix grid lines on top face -->
    <line x1="88" y1="33" x2="172" y2="55" stroke="#9b4019" stroke-width="0.9" stroke-dasharray="3 2"/>
    <line x1="88" y1="55" x2="172" y2="33" stroke="#9b4019" stroke-width="0.9" stroke-dasharray="3 2"/>
    <text x="130" y="48" text-anchor="middle" font-family="'JetBrains Mono', monospace" font-size="10" font-weight="500" fill="#9b4019">MATRIX MATH</text>
  </g>
  <rect x="40" y="256" width="308" height="26" rx="4" fill="#fbf8f2" stroke="#dccfba" stroke-width="1"/>
  <text x="194" y="273" text-anchor="middle" font-family="'JetBrains Mono', monospace" font-size="10.5" fill="#211a16">Frozen prefix reuse cuts re-reads by <tspan fill="#9b4019" font-weight="500">84.6%</tspan></text>

  <!-- Center Flow Arrow: KV-Cache Handoff -->
  <line x1="364" y1="186" x2="394" y2="186" stroke="#211a16" stroke-width="1.6"/>
  <polygon points="394,186 386,181 386,191" fill="#211a16"/>
  <text x="380" y="175" text-anchor="middle" font-family="'JetBrains Mono', monospace" font-size="9" fill="#54493f">STATE</text>

  <!-- Right Architectural Plate: Decode (Memory-Bandwidth-Bound) -->
  <rect x="396" y="80" width="340" height="214" rx="6" fill="#f4ede1" stroke="#dccfba" stroke-width="1.2"/>
  <text x="412" y="102" font-family="'JetBrains Mono', monospace" font-size="10.5" font-weight="500" fill="#211a16">02  DECODE POOL · WORD WRITING</text>
  <text x="412" y="119" font-family="'Inter Tight', sans-serif" font-size="12.5" fill="#54493f">Bottleneck: high-bandwidth memory pipes (TB/s)</text>

  <!-- Architectural Bandwidth Bar Comparison -->
  <g transform="translate(412, 136)">
    <!-- Row 1: Compute utilization during decode (mostly idle/hatched) -->
    <text x="0" y="12" font-family="'JetBrains Mono', monospace" font-size="10" fill="#54493f">Chip math units busy</text>
    <rect x="0" y="18" width="308" height="22" rx="3" fill="url(#s2s-hw-hatch)" stroke="#8f7d69" stroke-width="1.1" stroke-dasharray="4 2"/>
    <rect x="0" y="18" width="44" height="22" rx="3" fill="#3a2e26"/>
    <text x="52" y="33" font-family="'JetBrains Mono', monospace" font-size="10" fill="#211a16">~14% busy · 86% waiting on memory</text>

    <!-- Row 2: Memory bandwidth saturation -->
    <text x="0" y="60" font-family="'JetBrains Mono', monospace" font-size="10" fill="#54493f">Memory pipe traffic (weights + saved history)</text>
    <rect x="0" y="66" width="308" height="22" rx="3" fill="#fbf8f2" stroke="#dccfba" stroke-width="1"/>
    <rect x="0" y="66" width="286" height="22" rx="3" fill="#9b4019"/>
    <text x="12" y="81" font-family="'JetBrains Mono', monospace" font-size="10" font-weight="500" fill="#fbf8f2">93% saturated · sets max tokens/sec</text>
  </g>
  <rect x="412" y="256" width="308" height="26" rx="4" fill="#fbf8f2" stroke="#dccfba" stroke-width="1"/>
  <text x="566" y="273" text-anchor="middle" font-family="'JetBrains Mono', monospace" font-size="10" fill="#211a16">Separate pools keep live replies fast</text>

  <!-- Bottom Takeaway Strip -->
  <rect x="24" y="308" width="712" height="36" rx="4" fill="#3a2e26"/>
  <text x="380" y="330" text-anchor="middle" font-family="'Inter Tight', sans-serif" font-size="11.5" fill="#fbf8f2">
    <tspan font-family="'JetBrains Mono', monospace" font-size="10.5" fill="#e3b98f">SILICON RULE · </tspan>
    Freeze prefixes to cut re-reads; split reading chips from writing chips so memory never stalls replies.
  </text>
</svg>"""
