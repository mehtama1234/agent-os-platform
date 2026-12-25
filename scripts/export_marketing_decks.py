#!/usr/bin/env python3
"""Deterministically export standalone Coffee-Cream marketing decks and whitepaper.

Generates three self-contained offline HTML files (zero external CDN dependencies,
base64-embedded 2.5D Coffee-Cream illustrations):
  1. apps/web/public/exports/agent-os-investor-deck.html   (12-slide Investor Pitch Deck)
  2. apps/web/public/exports/agent-os-enterprise-deck.html (10-slide Enterprise & Community Deck)
  3. apps/web/public/exports/all-9-fields-whitepaper.html  (Publication-grade Whitepaper)

Pure Python 3.12 stdlib, zero external dependencies, 100% deterministic output.
"""

from __future__ import annotations

import argparse
import base64
import hashlib
import html
import json
import re
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))
from s2s_theme import (
    s2s_embedded_font_css,
    s2s_root_vars_css,
    svg_s2s_ai_hardware_silicon_diagram,
)

REPO_ROOT = Path(__file__).resolve().parent.parent
ILLUSTRATIONS_DIR = REPO_ROOT / "apps" / "web" / "public" / "illustrations"
DEFAULT_WHITEPAPER_MD = REPO_ROOT / "docs" / "ALL-9-FIELDS-WHITEPAPER.md"
DEFAULT_EXPORT_DIR = REPO_ROOT / "apps" / "web" / "public" / "exports"

PLAIN_ENGLISH_GLOSSARY: tuple[tuple[str, str], ...] = (
    (
        "AI text model",
        "A program with billions of saved numbers that reads input text and predicts the next piece of text one step at a time.",
    ),
    (
        "Word piece",
        "A short chunk of letters, spaces, or punctuation assigned an integer ID number that the model reads and predicts instead of whole words.",
    ),
    (
        "Context window",
        "The single working block of text sent to the model on each turn, holding rules, task details, history, and tool outputs up to a fixed limit.",
    ),
    (
        "Agent loop",
        "A repeating software cycle that sends current state to the model, runs its chosen tool command on a computer, reads the output, and repeats until checks pass.",
    ),
    (
        "Sandbox",
        "A throwaway locked computer box (isolated container or small virtual machine) where tools run so a bad command cannot touch host files or secret keys.",
    ),
    (
        "Automated checker",
        "A separate program or grading script that inspects final files, code, or numbers to decide whether a task passed or failed.",
    ),
    (
        "Proof bundle",
        "A compact package pairing a small proposed edit with exact test outputs, source spans, and approval metadata so a human can verify it quickly.",
    ),
    (
        "Training queue",
        "A bounded background buffer that collects verified run logs and updates model weights in parallel without stalling live worker machines.",
    ),
)

_IMAGE_DATA_CACHE: dict[str, str] = {}


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def embed_illustration_b64(filename: str) -> str:
    """Return a base64 data URI for an illustration in apps/web/public/illustrations/."""
    clean_name = Path(filename).name
    if clean_name in _IMAGE_DATA_CACHE:
        return _IMAGE_DATA_CACHE[clean_name]
    img_path = ILLUSTRATIONS_DIR / clean_name
    if not img_path.exists():
        raise FileNotFoundError(f"Missing required illustration: {img_path}")
    ext = img_path.suffix.lower().lstrip(".")
    mime = "image/jpeg" if ext in ("jpg", "jpeg") else f"image/{ext}"
    b64 = base64.b64encode(img_path.read_bytes()).decode("ascii")
    uri = f"data:{mime};base64,{b64}"
    _IMAGE_DATA_CACHE[clean_name] = uri
    return uri


def resolve_image_src(url: str) -> str:
    """Embed local /illustrations/... images as base64 data URIs for offline distribution."""
    raw = url.strip()
    if raw.startswith(("data:", "http://", "https://")):
        return raw
    candidate = Path(raw).name
    if (ILLUSTRATIONS_DIR / candidate).exists():
        return embed_illustration_b64(candidate)
    return raw


def render_embedded_image_card(filename: str, alt: str, caption: str) -> str:
    uri = embed_illustration_b64(filename)
    return (
        '<div class="visual-card visual-image-card">'
        f'<img src="{uri}" alt="{html.escape(alt)}">'
        f'<div class="visual-caption">{html.escape(caption)}</div>'
        "</div>"
    )


# ---------------------------------------------------------------------------
# Sense-to-Silicon Inline SVGs (Exact S2S Palette & Typography)
# ---------------------------------------------------------------------------


def _svg_compounding_error_curve() -> str:
    """Investor Slide 02: 5-step compounding error & rework curve."""
    x0, dx = 62.0, 48.0
    y_bot, h_top = 176.0, 136.0

    any_pts: list[str] = []
    all_pts: list[str] = []
    any_dots: list[str] = []
    all_dots: list[str] = []
    x_ticks: list[str] = []

    for k in range(1, 11):
        cx = x0 + (k - 1) * dx
        p_any = 1.0 - (0.30**k)
        p_all = 0.70**k
        cy_any = y_bot - p_any * h_top
        cy_all = y_bot - p_all * h_top
        any_pts.append(f"{cx:.1f},{cy_any:.1f}")
        all_pts.append(f"{cx:.1f},{cy_all:.1f}")
        rad = 4.6 if k == 5 else 3.0
        any_dots.append(
            f'<circle cx="{cx:.1f}" cy="{cy_any:.1f}" r="{rad}" fill="#211a16" stroke="#fbf8f2" stroke-width="1.2"/>'
        )
        all_dots.append(
            f'<circle cx="{cx:.1f}" cy="{cy_all:.1f}" r="{rad}" fill="#9b4019" stroke="#fbf8f2" stroke-width="1.2"/>'
        )
        x_ticks.append(
            f'<text x="{cx:.1f}" y="193" text-anchor="middle" font-family="\'JetBrains Mono\', monospace" font-size="10" fill="#54493f">{k}</text>'
        )

    k5_x = x0 + 4 * dx
    k5_y_any = y_bot - (1.0 - 0.30**5) * h_top
    k5_y_all = y_bot - (0.70**5) * h_top

    return f"""
    <div class="visual-card">
      <div class="visual-caption">5-Step Compounding Error &amp; Prompt Rework Curve</div>
      <svg viewBox="0 0 540 344" class="deck-svg" font-family="'Inter Tight', system-ui, sans-serif" role="img" aria-label="Compounding error curve from 1 to 10 steps at 70 percent per step and rework comparison">
        <rect x="0" y="0" width="540" height="344" rx="6" fill="#fbf8f2" stroke="#dccfba" stroke-width="1"/>

        <text x="62" y="24" font-family="'Fraunces', Georgia, serif" font-size="12.5" font-weight="400" fill="#211a16">70% Single-Step Success Rate Across Chained Steps</text>

        <!-- Gridlines -->
        <line x1="62" y1="40" x2="508" y2="40" stroke="#dccfba" stroke-width="1"/>
        <line x1="62" y1="74" x2="508" y2="74" stroke="#dccfba" stroke-width="1" stroke-dasharray="3 3"/>
        <line x1="62" y1="108" x2="508" y2="108" stroke="#dccfba" stroke-width="1" stroke-dasharray="3 3"/>
        <line x1="62" y1="142" x2="508" y2="142" stroke="#dccfba" stroke-width="1" stroke-dasharray="3 3"/>
        <line x1="62" y1="176" x2="508" y2="176" stroke="#211a16" stroke-width="1.4"/>
        <line x1="62" y1="40" x2="62" y2="176" stroke="#211a16" stroke-width="1.4"/>

        <!-- Y labels -->
        <text x="53" y="44" text-anchor="end" font-family="'JetBrains Mono', monospace" font-size="10" fill="#54493f">100%</text>
        <text x="53" y="78" text-anchor="end" font-family="'JetBrains Mono', monospace" font-size="10" fill="#54493f">75%</text>
        <text x="53" y="112" text-anchor="end" font-family="'JetBrains Mono', monospace" font-size="10" fill="#54493f">50%</text>
        <text x="53" y="146" text-anchor="end" font-family="'JetBrains Mono', monospace" font-size="10" fill="#54493f">25%</text>
        <text x="53" y="180" text-anchor="end" font-family="'JetBrains Mono', monospace" font-size="10" fill="#54493f">0%</text>

        {"".join(x_ticks)}
        <text x="285" y="208" text-anchor="middle" font-size="9.8" fill="#54493f">Steps or Tries (k = 1 to 10)</text>

        <!-- Polylines -->
        <polyline fill="none" stroke="#211a16" stroke-width="2.4" points="{' '.join(any_pts)}"/>
        <polyline fill="none" stroke="#9b4019" stroke-width="2.4" points="{' '.join(all_pts)}"/>
        {"".join(any_dots)}
        {"".join(all_dots)}

        <!-- k=5 Gap callout -->
        <line x1="{k5_x:.1f}" y1="{k5_y_any + 6:.1f}" x2="{k5_x:.1f}" y2="{k5_y_all - 6:.1f}" stroke="#9b4019" stroke-width="1.4" stroke-dasharray="3 3"/>
        <rect x="{k5_x + 10:.1f}" y="82" width="148" height="38" rx="6" fill="#f4ede1" stroke="#dccfba"/>
        <text x="{k5_x + 18:.1f}" y="97" font-family="'JetBrains Mono', monospace" font-size="10" font-weight="500" fill="#211a16">Step 5 Gap: 83.0 pts</text>
        <text x="{k5_x + 18:.1f}" y="112" font-size="9.4" fill="#54493f">99.8% demo vs 16.8% run</text>

        <text x="504" y="55" text-anchor="end" font-size="9.8" font-weight="500" fill="#211a16">At Least 1 Win in k Tries (99.8% at k=5)</text>
        <text x="504" y="139" text-anchor="end" font-size="9.6" font-weight="500" fill="#9b4019">All k Steps in a Row (16.8% at k=5 · 2.8% at k=10)</text>

        <!-- Divider -->
        <line x1="20" y1="220" x2="520" y2="220" stroke="#dccfba" stroke-width="1"/>

        <!-- Bottom Rework Tax Comparison -->
        <text x="24" y="240" font-family="'Fraunces', Georgia, serif" font-size="12" font-weight="400" fill="#211a16">12-Turn Prompt Rework Tax (Unfrozen Top vs. Frozen Rules)</text>

        <text x="24" y="264" font-size="10" fill="#54493f">Changing Line 1 Each Turn</text>
        <rect x="178" y="251" width="268" height="20" rx="4" fill="#9b4019"/>
        <text x="454" y="265" font-family="'JetBrains Mono', monospace" font-size="10.2" font-weight="500" fill="#9b4019">245.0k words</text>

        <text x="24" y="294" font-size="10" fill="#54493f">Frozen Fixed Rules at Top</text>
        <rect x="178" y="281" width="268" height="20" rx="4" fill="#ece4d5"/>
        <rect x="178" y="281" width="42" height="20" rx="4" fill="#3a2e26"/>
        <text x="228" y="295" font-family="'JetBrains Mono', monospace" font-size="10.2" font-weight="500" fill="#211a16">37.8k words (-84.6% rework)</text>

        <rect x="24" y="311" width="492" height="22" rx="4" fill="#f4ede1" stroke="#dccfba"/>
        <text x="270" y="325.5" text-anchor="middle" font-size="9.6" font-weight="500" fill="#54493f">Multi-step workflows fail from compounding errors and repeated turn math, not missing chat fluency.</text>
      </svg>
    </div>
    """


def _svg_six_hard_limits() -> str:
    """Investor Slide 03: 6 Hard Limits no larger model repeals."""
    limits = [
        ("01", "Rework & Waiting", "Re-reading from line 1 costs 6.5x math;", "slow tasks idle 71% of worker machines."),
        ("02", "No Hard Wall", "Rules in one text stream suffer 38% escapes;", "outside-the-model walls cut escapes to 1.5%."),
        ("03", "Bad Grader Score", "Rubber-stamp graders read 78.2% raw score", "while 15% false passes cap 64 retries at 60%."),
        ("04", "Missing Facts", "Parallel writers collide on shared files;", "tight turn limits force unreadable shorthand."),
        ("05", "Narrow Tries", "Keeping a broken first guess traps 5x retries;", "copying alone never teaches error recovery."),
        ("06", "Late Signal", "One pass/fail bit at step 40 hides early bugs;", "large diffs stall human review queues."),
    ]
    cells: list[str] = []
    col_x = [16, 276]
    row_y = [42, 140, 238]
    card_w, card_h = 248, 88

    for idx, (num, title, l1, l2) in enumerate(limits):
        cx = col_x[idx % 2]
        cy = row_y[idx // 2]
        cells.append(
            f'<rect x="{cx}" y="{cy}" width="{card_w}" height="{card_h}" rx="6" fill="#f4ede1" stroke="#dccfba" stroke-width="1.1"/>'
            f'<rect x="{cx}" y="{cy}" width="{card_w}" height="4" rx="2" fill="#9b4019"/>'
            f'<rect x="{cx + 10}" y="{cy + 13}" width="26" height="20" rx="4" fill="#f4e5dc" stroke="#9b4019" stroke-width="0.9"/>'
            f'<text x="{cx + 23}" y="{cy + 26.5}" text-anchor="middle" font-family="\'JetBrains Mono\', monospace" font-size="9.5" font-weight="500" fill="#9b4019">{num}</text>'
            f'<text x="{cx + 44}" y="{cy + 27}" font-family="\'Fraunces\', Georgia, serif" font-size="12.2" font-weight="400" fill="#211a16">{html.escape(title)}</text>'
            f'<text x="{cx + 10}" y="{cy + 53}" font-size="9.3" fill="#54493f">{html.escape(l1)}</text>'
            f'<text x="{cx + 10}" y="{cy + 69}" font-size="9.3" fill="#54493f">{html.escape(l2)}</text>'
        )

    return f"""
    <div class="visual-card">
      <div class="visual-caption">Six Hard Limits That Larger Models Alone Cannot Repeal</div>
      <svg viewBox="0 0 540 340" class="deck-svg" font-family="'Inter Tight', system-ui, sans-serif" role="img" aria-label="Six hard limits matrix covering Rework and Waiting, No Hard Wall, Bad Grader Score, Missing Facts, Narrow Tries, and Late Signal">
        <rect x="0" y="0" width="540" height="340" rx="6" fill="#fbf8f2" stroke="#dccfba" stroke-width="1"/>
        <text x="18" y="26" font-family="'Fraunces', Georgia, serif" font-size="12.5" font-weight="400" fill="#211a16">Every Production Agent Failure Bottoms Out in Six System Limits</text>
        {"".join(cells)}
      </svg>
    </div>
    """


def _svg_proof_scorecard() -> str:
    """Investor Slide 05: Live Verified Proof Scorecard."""
    rows = [
        ("Zero-GPU Verification Labs", "36 labs", 1.0, "#3a2e26", "Deterministic local Python proof scripts"),
        ("First-Principles Course Briefs", "47 briefs", 1.0, "#3a2e26", "5 university & lab courses, SHA-256 pinned"),
        ("Editorial Plain-Language Gate", "67 / 67", 1.0, "#9b4019", "20.1 avg words/sentence · 0 jargon · 0 clichés"),
        ("Platform Safety & Scale Tests", "23 / 23", 1.0, "#9b4019", "4 planes · 12 modules · zero unapproved writes"),
    ]
    bars: list[str] = []
    y = 108
    for label, metric, frac, color, note in rows:
        bars.append(
            f'<text x="20" y="{y}" font-size="11" font-weight="500" fill="#211a16">{html.escape(label)}</text>'
            f'<text x="520" y="{y}" text-anchor="end" font-family="\'JetBrains Mono\', monospace" font-size="10.8" font-weight="500" fill="{color}">{html.escape(metric)}</text>'
            f'<rect x="20" y="{y + 7}" width="500" height="14" rx="4" fill="#ece4d5"/>'
            f'<rect x="20" y="{y + 7}" width="{int(500 * frac)}" height="14" rx="4" fill="{color}"/>'
            f'<text x="20" y="{y + 34}" font-size="9.4" fill="#54493f">{html.escape(note)}</text>'
        )
        y += 56

    return f"""
    <div class="visual-card">
      <div class="visual-caption">Reproducible Proof Scorecard (No Paid GPUs Required)</div>
      <svg viewBox="0 0 540 340" class="deck-svg" font-family="'Inter Tight', system-ui, sans-serif" role="img" aria-label="Reproducible proof scorecard showing local verification labs, source-pinned briefs, plain-language checks, and zero unapproved writes">
        <rect x="0" y="0" width="540" height="340" rx="6" fill="#fbf8f2" stroke="#dccfba" stroke-width="1"/>

        <!-- Top KPI Tiles -->
        <rect x="20" y="18" width="116" height="62" rx="6" fill="#f4ede1" stroke="#dccfba"/>
        <text x="78" y="45" text-anchor="middle" font-family="'Fraunces', Georgia, serif" font-size="21" font-weight="400" fill="#211a16">36</text>
        <text x="78" y="66" text-anchor="middle" font-family="'JetBrains Mono', monospace" font-size="9.2" fill="#54493f">Local Labs</text>

        <rect x="148" y="18" width="116" height="62" rx="6" fill="#f4ede1" stroke="#dccfba"/>
        <text x="206" y="45" text-anchor="middle" font-family="'Fraunces', Georgia, serif" font-size="21" font-weight="400" fill="#211a16">47</text>
        <text x="206" y="66" text-anchor="middle" font-family="'JetBrains Mono', monospace" font-size="9.2" fill="#54493f">Source Briefs</text>

        <rect x="276" y="18" width="116" height="62" rx="6" fill="#f4e5dc" stroke="#9b4019"/>
        <text x="334" y="45" text-anchor="middle" font-family="'Fraunces', Georgia, serif" font-size="21" font-weight="400" fill="#9b4019">100%</text>
        <text x="334" y="66" text-anchor="middle" font-family="'JetBrains Mono', monospace" font-size="9.2" fill="#211a16">Clarity Gate</text>

        <rect x="404" y="18" width="116" height="62" rx="6" fill="#f4ede1" stroke="#dccfba"/>
        <text x="462" y="45" text-anchor="middle" font-family="'Fraunces', Georgia, serif" font-size="21" font-weight="400" fill="#211a16">0</text>
        <text x="462" y="66" text-anchor="middle" font-family="'JetBrains Mono', monospace" font-size="9.2" fill="#54493f">Unapproved Writes</text>

        {"".join(bars)}
      </svg>
    </div>
    """


def _svg_nine_fields_grid() -> str:
    """Investor Slide 06: Nine Core Engineering Areas Mapped to Root Limits."""
    fields = [
        ("01", "Rework", "Prompt & Memory", "Freeze input tops + tiered logs", "cuts 84.6% repeated math"),
        ("02", "Hard Wall", "Tools & Isolation", "Locked boxes + narrow keys", "cuts escapes 38% to 1.5%"),
        ("03", "Facts", "Multi-Agent Control", "One writer + many readers", "stops file edit collisions"),
        ("04", "Grader", "Checks & Graders", "Consecutive runs + balanced score", "catches silent fake passes"),
        ("05", "Tries", "Search & Pivots", "Step checks + clear bad guesses", "breaks 5x stuck retry loops"),
        ("06", "Rework", "Logs & Updates", "Exact-ID history + parallel queues", "lifts machine use past 90%"),
        ("07", "Signal", "Human Review", "Small diffs + proof bundles", "matches human review speed"),
        ("08", "Rework", "Pruning & Serving", "Delete old patches on upgrade", "splits prefill from replies"),
        ("09", "Facts", "Team Clarity", "Plain-language specs & contracts", "blocks private shorthand"),
    ]
    cells: list[str] = []
    col_x = [14, 188, 362]
    row_y = [40, 140, 240]
    card_w, card_h = 164, 90

    for idx, (code, limit_tag, title, l1, l2) in enumerate(fields):
        cx = col_x[idx % 3]
        cy = row_y[idx // 3]
        is_rust = code in ("02", "04", "07")
        accent = "#9b4019" if is_rust else "#3a2e26"
        pill_bg = "#f4e5dc" if is_rust else "#ece4d5"
        pill_fg = "#9b4019" if is_rust else "#211a16"
        cells.append(
            f'<rect x="{cx}" y="{cy}" width="{card_w}" height="{card_h}" rx="6" fill="#f4ede1" stroke="#dccfba" stroke-width="1.1"/>'
            f'<rect x="{cx}" y="{cy}" width="{card_w}" height="4" rx="2" fill="{accent}"/>'
            f'<text x="{cx + 9}" y="{cy + 21}" font-family="\'JetBrains Mono\', monospace" font-size="10" font-weight="500" fill="{accent}">{code}</text>'
            f'<rect x="{cx + 96}" y="{cy + 9}" width="60" height="16" rx="4" fill="{pill_bg}"/>'
            f'<text x="{cx + 126}" y="{cy + 20}" text-anchor="middle" font-family="\'JetBrains Mono\', monospace" font-size="8.2" font-weight="500" fill="{pill_fg}">{html.escape(limit_tag)}</text>'
            f'<text x="{cx + 9}" y="{cy + 40}" font-family="\'Fraunces\', Georgia, serif" font-size="11.2" font-weight="400" fill="#211a16">{html.escape(title)}</text>'
            f'<text x="{cx + 9}" y="{cy + 58}" font-size="9.0" fill="#54493f">{html.escape(l1)}</text>'
            f'<text x="{cx + 9}" y="{cy + 73}" font-size="9.0" fill="#54493f">{html.escape(l2)}</text>'
        )

    return f"""
    <div class="visual-card">
      <div class="visual-caption">Production Agent Stack: Mechanism Mapped to Underlying Limit</div>
      <svg viewBox="0 0 540 344" class="deck-svg" font-family="'Inter Tight', system-ui, sans-serif" role="img" aria-label="Grid of nine core agent engineering problems mapped to their solution and root limit">
        <rect x="0" y="0" width="540" height="344" rx="6" fill="#fbf8f2" stroke="#dccfba" stroke-width="1"/>
        <text x="16" y="24" font-family="'Fraunces', Georgia, serif" font-size="12.2" font-weight="400" fill="#211a16">Nine Engineering Problems Across the Production Agent Stack</text>
        <text x="524" y="24" text-anchor="end" font-family="'JetBrains Mono', monospace" font-size="9.2" font-weight="500" fill="#9b4019">Full Stack · Six Root Limits</text>
        {"".join(cells)}
      </svg>
    </div>
    """


def _svg_horizon_timeline() -> str:
    """Investor Slide 07: Next 3-5 Years (2026-2027 Consolidation vs 2028-2030 Standard)."""
    return """
    <div class="visual-card">
      <div class="visual-caption">3-to-5-Year Market Horizon: Consolidation to Proof-Carrying Standard</div>
      <svg viewBox="0 0 540 340" class="deck-svg" font-family="'Inter Tight', system-ui, sans-serif" role="img" aria-label="Two-horizon timeline comparing 2026-2027 consolidation with 2028-2030 proof-carrying agent standard">
        <defs>
          <marker id="h-arrow" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto">
            <path d="M 0 1 L 10 5 L 0 9 z" fill="#9b4019"/>
          </marker>
        </defs>
        <rect x="0" y="0" width="540" height="340" rx="6" fill="#fbf8f2" stroke="#dccfba" stroke-width="1"/>

        <!-- Top Phase Headers -->
        <rect x="18" y="18" width="234" height="44" rx="6" fill="#3a2e26"/>
        <text x="135" y="37" text-anchor="middle" font-family="'Fraunces', Georgia, serif" font-size="12" font-weight="400" fill="#fbf8f2">2026–2027 · Consolidation</text>
        <text x="135" y="53" text-anchor="middle" font-size="9.2" fill="#e3b98f">From raw chat demos to sandboxed loops</text>

        <line x1="256" y1="40" x2="282" y2="40" stroke="#9b4019" stroke-width="2.2" marker-end="url(#h-arrow)"/>

        <rect x="288" y="18" width="234" height="44" rx="6" fill="#9b4019"/>
        <text x="405" y="37" text-anchor="middle" font-family="'Fraunces', Georgia, serif" font-size="12" font-weight="400" fill="#fbf8f2">2028–2030 · Industry Standard</text>
        <text x="405" y="53" text-anchor="middle" font-size="9.2" fill="#f4e5dc">Proof-carrying agents required by audit</text>

        <!-- Track 1 -->
        <rect x="18" y="78" width="234" height="74" rx="6" fill="#f4ede1" stroke="#dccfba"/>
        <text x="30" y="98" font-family="'Fraunces', Georgia, serif" font-size="11" font-weight="400" fill="#211a16">Execution &amp; Security</text>
        <text x="30" y="116" font-size="9.3" fill="#54493f">Teams replace ad-hoc prompt rules with</text>
        <text x="30" y="131" font-size="9.3" fill="#54493f">locked sandboxes and narrow key brokers.</text>

        <rect x="288" y="78" width="234" height="74" rx="6" fill="#f4e5dc" stroke="#9b4019"/>
        <text x="300" y="98" font-family="'Fraunces', Georgia, serif" font-size="11" font-weight="400" fill="#9b4019">Default Compliance Floor</text>
        <text x="300" y="116" font-size="9.3" fill="#211a16">Insurers and buyers mandate isolated runs</text>
        <text x="300" y="131" font-size="9.3" fill="#211a16">and zero unapproved external writes.</text>

        <!-- Track 2 -->
        <rect x="18" y="164" width="234" height="74" rx="6" fill="#f4ede1" stroke="#dccfba"/>
        <text x="30" y="184" font-family="'Fraunces', Georgia, serif" font-size="11" font-weight="400" fill="#211a16">Verification &amp; Benchmarks</text>
        <text x="30" y="202" font-size="9.3" fill="#54493f">Consecutive-run tests and balanced error</text>
        <text x="30" y="217" font-size="9.3" fill="#54493f">scores replace vanity 1-try demo charts.</text>

        <rect x="288" y="164" width="234" height="74" rx="6" fill="#f4e5dc" stroke="#9b4019"/>
        <text x="300" y="184" font-family="'Fraunces', Georgia, serif" font-size="11" font-weight="400" fill="#9b4019">Replayable Proof Bundles</text>
        <text x="300" y="202" font-size="9.3" fill="#211a16">Every automated pull request and billing</text>
        <text x="300" y="217" font-size="9.3" fill="#211a16">action ships with signed checker logs.</text>

        <!-- Track 3 -->
        <rect x="18" y="250" width="234" height="74" rx="6" fill="#f4ede1" stroke="#dccfba"/>
        <text x="30" y="270" font-family="'Fraunces', Georgia, serif" font-size="11" font-weight="400" fill="#211a16">Learning &amp; Model Churn</text>
        <text x="30" y="288" font-size="9.3" fill="#54493f">Model upgrades delete brittle patches;</text>
        <text x="30" y="303" font-size="9.3" fill="#54493f">exact-ID logs preserve clean training data.</text>

        <rect x="288" y="250" width="234" height="74" rx="6" fill="#f4e5dc" stroke="#9b4019"/>
        <text x="300" y="270" font-family="'Fraunces', Georgia, serif" font-size="11" font-weight="400" fill="#9b4019">Continuous Verified Flywheel</text>
        <text x="300" y="288" font-size="9.3" fill="#211a16">Organizations own verified run ledgers</text>
        <text x="300" y="303" font-size="9.3" fill="#211a16">that compound across every model swap.</text>
      </svg>
    </div>
    """


def _svg_buyer_wedges() -> str:
    """Investor Slide 08: Commercial Opportunities & Buyer Wedges."""
    wedges = [
        (
            "Finance & Operations",
            "VaultOps",
            "Budget Owner: CFO / RevOps",
            "Checks support promises against",
            "live billing records before writes.",
            "Read-only first -> capped approvals",
        ),
        (
            "Software Engineering",
            "ForgeProof",
            "Budget Owner: VP Engineering",
            "Runs edits in locked test boxes",
            "and ships small proof-carrying diffs.",
            "Cuts review backlog & escape bugs",
        ),
        (
            "Research & Legal",
            "CiteDesk",
            "Budget Owner: Compliance / Legal",
            "Pins every written claim to a",
            "time-stamped, hashed source span.",
            "Eliminates unverified citations",
        ),
        (
            "AI Platform & Security",
            "ScottyStudio",
            "Budget Owner: Head of AI / CISO",
            "Grades model updates on fresh",
            "unseen tests before deployment.",
            "Stops silent drift after upgrades",
        ),
    ]
    cards: list[str] = []
    col_x = [16, 276]
    row_y = [42, 192]
    w, h = 248, 134

    for idx, (kicker, prod, owner, l1, l2, outcome) in enumerate(wedges):
        cx = col_x[idx % 2]
        cy = row_y[idx // 2]
        is_rust = idx in (1, 3)
        accent = "#9b4019" if is_rust else "#3a2e26"
        tag_bg = "#f4e5dc" if is_rust else "#ece4d5"
        cards.append(
            f'<rect x="{cx}" y="{cy}" width="{w}" height="{h}" rx="6" fill="#f4ede1" stroke="#dccfba" stroke-width="1.1"/>'
            f'<rect x="{cx}" y="{cy}" width="{w}" height="4" rx="2" fill="{accent}"/>'
            f'<text x="{cx + 12}" y="{cy + 22}" font-family="\'JetBrains Mono\', monospace" font-size="8.8" font-weight="500" fill="{accent}">{html.escape(kicker)}</text>'
            f'<text x="{cx + 12}" y="{cy + 42}" font-family="\'Fraunces\', Georgia, serif" font-size="14.5" font-weight="400" fill="#211a16">{html.escape(prod)}</text>'
            f'<text x="{cx + 12}" y="{cy + 58}" font-size="9.2" font-weight="500" fill="#54493f">{html.escape(owner)}</text>'
            f'<text x="{cx + 12}" y="{cy + 78}" font-size="9.6" fill="#211a16">{html.escape(l1)}</text>'
            f'<text x="{cx + 12}" y="{cy + 93}" font-size="9.6" fill="#211a16">{html.escape(l2)}</text>'
            f'<rect x="{cx + 12}" y="{cy + 104}" width="{w - 24}" height="20" rx="4" fill="{tag_bg}"/>'
            f'<text x="{cx + 20}" y="{cy + 117.5}" font-family="\'JetBrains Mono\', monospace" font-size="8.8" font-weight="500" fill="{accent}">{html.escape(outcome)}</text>'
        )

    return f"""
    <div class="visual-card">
      <div class="visual-caption">Four Commercial Entry Points Sharing One Safety Core</div>
      <svg viewBox="0 0 540 340" class="deck-svg" font-family="'Inter Tight', system-ui, sans-serif" role="img" aria-label="Four enterprise entry points: VaultOps, ForgeProof, CiteDesk, and ScottyStudio">
        <rect x="0" y="0" width="540" height="340" rx="6" fill="#fbf8f2" stroke="#dccfba" stroke-width="1"/>
        <text x="18" y="26" font-family="'Fraunces', Georgia, serif" font-size="12.5" font-weight="400" fill="#211a16">Where Enterprise Budgets Move: High-Consequence Workflows First</text>
        {"".join(cards)}
      </svg>
    </div>
    """


def _svg_business_flywheel() -> str:
    """Investor Slide 11: 3-Tier Business Model & Community Flywheel."""
    return """
    <div class="visual-card">
      <div class="visual-caption">3-Tier Revenue Funnel &amp; Open-Lab Adoption Flywheel</div>
      <svg viewBox="0 0 540 340" class="deck-svg" font-family="'Inter Tight', system-ui, sans-serif" role="img" aria-label="Three-tier funnel from Open Labs to Team Workspace to Enterprise Governance">
        <defs>
          <marker id="fw-arrow" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto">
            <path d="M 0 1 L 10 5 L 0 9 z" fill="#9b4019"/>
          </marker>
        </defs>
        <rect x="0" y="0" width="540" height="340" rx="6" fill="#fbf8f2" stroke="#dccfba" stroke-width="1"/>

        <text x="20" y="26" font-family="'Fraunces', Georgia, serif" font-size="12.5" font-weight="400" fill="#211a16">Open Verification Labs Feed Team &amp; Enterprise Conversion</text>

        <!-- Tier 1 -->
        <rect x="20" y="44" width="386" height="78" rx="6" fill="#f4ede1" stroke="#dccfba" stroke-width="1.2"/>
        <rect x="20" y="44" width="7" height="78" rx="3" fill="#3a2e26"/>
        <text x="40" y="66" font-family="'Fraunces', Georgia, serif" font-size="12.5" font-weight="400" fill="#211a16">Tier 1 · Open Verification Labs (Free / Open)</text>
        <text x="40" y="85" font-size="9.6" fill="#54493f">36 zero-GPU Python labs + 47 briefs + standalone offline decks.</text>
        <text x="40" y="102" font-size="9.4" font-weight="500" fill="#211a16">Role: Bottom-up developer trust &amp; reproducible benchmark standard.</text>

        <!-- Down arrow 1 -->
        <line x1="213" y1="124" x2="213" y2="140" stroke="#9b4019" stroke-width="2" marker-end="url(#fw-arrow)"/>

        <!-- Tier 2 -->
        <rect x="44" y="144" width="338" height="78" rx="6" fill="#ece4d5" stroke="#dccfba" stroke-width="1.2"/>
        <rect x="44" y="144" width="7" height="78" rx="3" fill="#54493f"/>
        <text x="64" y="166" font-family="'Fraunces', Georgia, serif" font-size="12.5" font-weight="400" fill="#211a16">Tier 2 · Team Workspace (Seat + Metered Runs)</text>
        <text x="64" y="185" font-size="9.6" fill="#54493f">Shared sandboxes, automated checkers, and small review diffs.</text>
        <text x="64" y="202" font-size="9.4" font-weight="500" fill="#211a16">Role: Paid engineering &amp; ops adoption across 4 workspaces.</text>

        <!-- Down arrow 2 -->
        <line x1="213" y1="224" x2="213" y2="240" stroke="#9b4019" stroke-width="2" marker-end="url(#fw-arrow)"/>

        <!-- Tier 3 -->
        <rect x="68" y="244" width="290" height="78" rx="6" fill="#f4e5dc" stroke="#9b4019" stroke-width="1.4"/>
        <rect x="68" y="244" width="7" height="78" rx="3" fill="#9b4019"/>
        <text x="88" y="266" font-family="'Fraunces', Georgia, serif" font-size="12.5" font-weight="400" fill="#9b4019">Tier 3 · Enterprise Governance (Annual)</text>
        <text x="88" y="285" font-size="9.6" fill="#211a16">Multi-tenant isolation, role approvals, replayable audits.</text>
        <text x="88" y="302" font-size="9.4" font-weight="500" fill="#9b4019">Role: High-retention compliance &amp; security system of record.</text>

        <!-- Flywheel Return Rail on Right -->
        <rect x="424" y="44" width="98" height="278" rx="6" fill="#f4ede1" stroke="#8f7d69" stroke-dasharray="4 3"/>
        <text x="473" y="72" text-anchor="middle" font-family="'JetBrains Mono', monospace" font-size="9.8" font-weight="500" fill="#9b4019">COMPOUND</text>
        <text x="473" y="86" text-anchor="middle" font-family="'JetBrains Mono', monospace" font-size="9.8" font-weight="500" fill="#9b4019">FLYWHEEL</text>
        <line x1="473" y1="268" x2="473" y2="108" stroke="#9b4019" stroke-width="2" marker-end="url(#fw-arrow)"/>
        <text x="473" y="288" text-anchor="middle" font-size="8.8" fill="#54493f">Real enterprise</text>
        <text x="473" y="301" text-anchor="middle" font-size="8.8" fill="#54493f">failure modes</text>
        <text x="473" y="314" text-anchor="middle" font-size="8.8" fill="#54493f">seed new labs</text>
      </svg>
    </div>
    """


def _svg_enterprise_roi_bars() -> str:
    """Enterprise Slide 05: Measurable ROI Math bar chart."""
    return """
    <div class="visual-card">
      <div class="visual-caption">Measured Lab Gains: Rework, Visual Verification &amp; Security Escapes</div>
      <svg viewBox="0 0 540 340" class="deck-svg" font-family="'Inter Tight', system-ui, sans-serif" role="img" aria-label="ROI bar chart showing 84.6 percent less repeated math, 95 percent visual reliability, and security escapes cut from 38 percent to 1.5 percent">
        <rect x="0" y="0" width="540" height="340" rx="6" fill="#fbf8f2" stroke="#dccfba" stroke-width="1"/>
        <text x="20" y="26" font-family="'Fraunces', Georgia, serif" font-size="12.5" font-weight="400" fill="#211a16">Before vs. After Engineering Controls (Deterministic Lab Math)</text>

        <!-- Metric 1 -->
        <rect x="18" y="42" width="504" height="86" rx="6" fill="#f4ede1" stroke="#dccfba"/>
        <text x="30" y="62" font-size="11" font-weight="500" fill="#211a16">1. Repeated Turn Math (12-Turn Session)</text>
        <text x="510" y="62" text-anchor="end" font-family="'JetBrains Mono', monospace" font-size="10.5" font-weight="500" fill="#9b4019">-84.6% (6.5x less)</text>
        <text x="30" y="84" font-size="9.5" fill="#54493f">Changing top line</text>
        <rect x="150" y="73" width="270" height="16" rx="4" fill="#9b4019"/>
        <text x="428" y="85" font-family="'JetBrains Mono', monospace" font-size="9.4" font-weight="500" fill="#9b4019">245.0k words</text>
        <text x="30" y="109" font-size="9.5" fill="#54493f">Frozen input top</text>
        <rect x="150" y="98" width="270" height="16" rx="4" fill="#ece4d5"/>
        <rect x="150" y="98" width="42" height="16" rx="4" fill="#3a2e26"/>
        <text x="200" y="110" font-family="'JetBrains Mono', monospace" font-size="9.4" font-weight="500" fill="#211a16">37.8k words</text>

        <!-- Metric 2 -->
        <rect x="18" y="140" width="504" height="86" rx="6" fill="#f4ede1" stroke="#dccfba"/>
        <text x="30" y="160" font-size="11" font-weight="500" fill="#211a16">2. Visual Output Verification Reliability</text>
        <text x="510" y="160" text-anchor="end" font-family="'JetBrains Mono', monospace" font-size="10.5" font-weight="500" fill="#211a16">95.0% verified</text>
        <text x="30" y="182" font-size="9.5" fill="#54493f">Text-only self-check</text>
        <rect x="150" y="171" width="270" height="16" rx="4" fill="#ece4d5"/>
        <rect x="150" y="171" width="114" height="16" rx="4" fill="#8f7d69"/>
        <text x="272" y="183" font-family="'JetBrains Mono', monospace" font-size="9.4" font-weight="500" fill="#54493f">42.0% caught</text>
        <text x="30" y="207" font-size="9.5" fill="#54493f">Image + text checker</text>
        <rect x="150" y="196" width="270" height="16" rx="4" fill="#ece4d5"/>
        <rect x="150" y="196" width="256" height="16" rx="4" fill="#3a2e26"/>
        <text x="414" y="208" font-family="'JetBrains Mono', monospace" font-size="9.4" font-weight="500" fill="#211a16">95.0% caught</text>

        <!-- Metric 3 -->
        <rect x="18" y="238" width="504" height="86" rx="6" fill="#f4ede1" stroke="#dccfba"/>
        <text x="30" y="258" font-size="11" font-weight="500" fill="#211a16">3. Hostile Instruction Escape Rate</text>
        <text x="510" y="258" text-anchor="end" font-family="'JetBrains Mono', monospace" font-size="10.5" font-weight="500" fill="#9b4019">38.0% -&gt; 1.5%</text>
        <text x="30" y="280" font-size="9.5" fill="#54493f">Prompt-only rules</text>
        <rect x="150" y="269" width="270" height="16" rx="4" fill="#ece4d5"/>
        <rect x="150" y="269" width="180" height="16" rx="4" fill="#9b4019"/>
        <text x="338" y="281" font-family="'JetBrains Mono', monospace" font-size="9.4" font-weight="500" fill="#9b4019">38.0% escapes</text>
        <text x="30" y="305" font-size="9.5" fill="#54493f">Locked sandbox wall</text>
        <rect x="150" y="294" width="270" height="16" rx="4" fill="#ece4d5"/>
        <rect x="150" y="294" width="10" height="16" rx="4" fill="#3a2e26"/>
        <text x="168" y="306" font-family="'JetBrains Mono', monospace" font-size="9.4" font-weight="500" fill="#211a16">1.5% escapes (-96% risk)</text>
      </svg>
    </div>
    """


def _svg_governance_flow() -> str:
    """Enterprise Slide 08: Multi-Tenant Governance & Audit Trail flow."""
    return """
    <div class="visual-card">
      <div class="visual-caption">Multi-Tenant Governance: Isolation, Approvals &amp; Replayable Audits</div>
      <svg viewBox="0 0 540 340" class="deck-svg" font-family="'Inter Tight', system-ui, sans-serif" role="img" aria-label="Multi-tenant governance flow from tenant request through role gate, sandbox, checker, human approval, and replayable audit ledger">
        <defs>
          <marker id="gov-arr" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto">
            <path d="M 0 1 L 10 5 L 0 9 z" fill="#211a16"/>
          </marker>
          <marker id="gov-rust" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto">
            <path d="M 0 1 L 10 5 L 0 9 z" fill="#9b4019"/>
          </marker>
        </defs>
        <rect x="0" y="0" width="540" height="340" rx="6" fill="#fbf8f2" stroke="#dccfba" stroke-width="1"/>
        <text x="20" y="26" font-family="'Fraunces', Georgia, serif" font-size="12.5" font-weight="400" fill="#211a16">End-to-End Request Control &amp; Evidence Ledger</text>

        <!-- Top Row: 3 Tenant lanes -->
        <rect x="20" y="42" width="154" height="44" rx="6" fill="#ece4d5" stroke="#dccfba"/>
        <text x="97" y="61" text-anchor="middle" font-size="10.5" font-weight="500" fill="#211a16">Tenant A · Finance</text>
        <text x="97" y="76" text-anchor="middle" font-family="'JetBrains Mono', monospace" font-size="8.6" fill="#54493f">Isolated DB + Cap</text>

        <rect x="193" y="42" width="154" height="44" rx="6" fill="#ece4d5" stroke="#dccfba"/>
        <text x="270" y="61" text-anchor="middle" font-size="10.5" font-weight="500" fill="#211a16">Tenant B · Engineering</text>
        <text x="270" y="76" text-anchor="middle" font-family="'JetBrains Mono', monospace" font-size="8.6" fill="#54493f">Isolated DB + Cap</text>

        <rect x="366" y="42" width="154" height="44" rx="6" fill="#ece4d5" stroke="#dccfba"/>
        <text x="443" y="61" text-anchor="middle" font-size="10.5" font-weight="500" fill="#211a16">Tenant C · Legal</text>
        <text x="443" y="76" text-anchor="middle" font-family="'JetBrains Mono', monospace" font-size="8.6" fill="#54493f">Isolated DB + Cap</text>

        <!-- Arrows down to Gate -->
        <line x1="97" y1="86" x2="180" y2="112" stroke="#211a16" stroke-width="1.5" marker-end="url(#gov-arr)"/>
        <line x1="270" y1="86" x2="270" y2="110" stroke="#211a16" stroke-width="1.5" marker-end="url(#gov-arr)"/>
        <line x1="443" y1="86" x2="360" y2="112" stroke="#211a16" stroke-width="1.5" marker-end="url(#gov-arr)"/>

        <!-- Middle Control Plane -->
        <rect x="20" y="116" width="154" height="72" rx="6" fill="#f4ede1" stroke="#3a2e26" stroke-width="1.3"/>
        <text x="97" y="138" text-anchor="middle" font-family="'Fraunces', Georgia, serif" font-size="11" font-weight="400" fill="#211a16">1. Role &amp; Cap Gate</text>
        <text x="97" y="156" text-anchor="middle" font-size="8.9" fill="#54493f">Per-tenant rate limit,</text>
        <text x="97" y="170" text-anchor="middle" font-size="8.9" fill="#54493f">zero host secrets</text>

        <line x1="176" y1="152" x2="191" y2="152" stroke="#211a16" stroke-width="1.6" marker-end="url(#gov-arr)"/>

        <rect x="195" y="116" width="150" height="72" rx="6" fill="#f4ede1" stroke="#3a2e26" stroke-width="1.3"/>
        <text x="270" y="138" text-anchor="middle" font-family="'Fraunces', Georgia, serif" font-size="11" font-weight="400" fill="#211a16">2. Locked Sandbox</text>
        <text x="270" y="156" text-anchor="middle" font-size="8.9" fill="#54493f">Isolated execution box</text>
        <text x="270" y="170" text-anchor="middle" font-size="8.9" fill="#54493f">+ automated checker</text>

        <line x1="347" y1="152" x2="362" y2="152" stroke="#9b4019" stroke-width="1.6" marker-end="url(#gov-rust)"/>

        <rect x="366" y="116" width="154" height="72" rx="6" fill="#f4e5dc" stroke="#9b4019" stroke-width="1.4"/>
        <text x="443" y="138" text-anchor="middle" font-family="'Fraunces', Georgia, serif" font-size="11" font-weight="400" fill="#9b4019">3. Human Sign-Off</text>
        <text x="443" y="156" text-anchor="middle" font-size="8.9" fill="#211a16">High-stakes writes wait</text>
        <text x="443" y="170" text-anchor="middle" font-size="8.9" fill="#211a16">for named approver</text>

        <!-- Arrow down to Audit Ledger -->
        <line x1="270" y1="190" x2="270" y2="216" stroke="#9b4019" stroke-width="1.8" marker-end="url(#gov-rust)"/>
        <line x1="443" y1="190" x2="443" y2="216" stroke="#9b4019" stroke-width="1.8" marker-end="url(#gov-rust)"/>

        <!-- Bottom Immutable Audit Ledger -->
        <rect x="20" y="222" width="500" height="98" rx="6" fill="#3a2e26"/>
        <text x="36" y="247" font-family="'Fraunces', Georgia, serif" font-size="12" font-weight="400" fill="#fbf8f2">4. Replayable Audit Trail &amp; Proof Ledger</text>
        <text x="504" y="247" text-anchor="end" font-family="'JetBrains Mono', monospace" font-size="9.5" font-weight="500" fill="#e3b98f">SHA-256 PINNED</text>
        <text x="36" y="269" font-size="9.6" fill="#ece4d5">• Exact inputs, tool commands, checker pass/fail logs, and approver IDs stored per tenant.</text>
        <text x="36" y="287" font-size="9.6" fill="#ece4d5">• Operator stop switch halts any tenant or tool connector without affecting other teams.</text>
        <text x="36" y="305" font-size="9.6" fill="#ece4d5">• Security teams can replay any historical decision end to end for compliance audits.</text>
      </svg>
    </div>
    """


def _svg_pilot_timeline() -> str:
    """Enterprise Slide 10: 30-Day Enterprise Pilot Blueprint (Weeks 1-4)."""
    weeks = [
        ("Week 1", "Read-Only Setup", "Connect 1 workflow in read-only mode;", "pin rules, rate caps, and tenant keys."),
        ("Week 2", "Sandbox & Checkers", "Wire locked execution boxes and exact", "automated checkers on 25 real tasks."),
        ("Week 3", "Shadow Proof Runs", "Generate small diffs + proof bundles;", "measure false passes and review time."),
        ("Week 4", "Audit & Cutover", "Security sign-off on replayable logs;", "enable capped writes with stop switch."),
    ]
    rows: list[str] = []
    y = 48
    for idx, (wk, title, l1, l2) in enumerate(weeks):
        is_last = idx == 3
        badge_bg = "#9b4019" if is_last else "#3a2e26"
        card_bg = "#f4e5dc" if is_last else "#f4ede1"
        stroke = "#9b4019" if is_last else "#dccfba"
        rows.append(
            f'<rect x="20" y="{y}" width="500" height="58" rx="6" fill="{card_bg}" stroke="{stroke}" stroke-width="1.2"/>'
            f'<rect x="30" y="{y + 15}" width="64" height="28" rx="4" fill="{badge_bg}"/>'
            f'<text x="62" y="{y + 33}" text-anchor="middle" font-family="\'JetBrains Mono\', monospace" font-size="10" font-weight="500" fill="#fbf8f2">{wk}</text>'
            f'<text x="108" y="{y + 24}" font-family="\'Fraunces\', Georgia, serif" font-size="12" font-weight="400" fill="#211a16">{html.escape(title)}</text>'
            f'<text x="108" y="{y + 41}" font-size="9.4" fill="#54493f">{html.escape(l1)} {html.escape(l2)}</text>'
        )
        if not is_last:
            rows.append(
                f'<line x1="62" y1="{y + 59}" x2="62" y2="{y + 68}" stroke="#9b4019" stroke-width="1.8"/>'
            )
        y += 70

    return f"""
    <div class="visual-card">
      <div class="visual-caption">30-Day Enterprise Pilot Blueprint: Zero-Risk Rollout Checklist</div>
      <svg viewBox="0 0 540 340" class="deck-svg" font-family="'Inter Tight', system-ui, sans-serif" role="img" aria-label="Four-week enterprise pilot timeline from read-only setup to audited cutover">
        <rect x="0" y="0" width="540" height="340" rx="6" fill="#fbf8f2" stroke="#dccfba" stroke-width="1"/>
        <text x="20" y="28" font-family="'Fraunces', Georgia, serif" font-size="12.5" font-weight="400" fill="#211a16">Four Weekly Gates From Read-Only Trial to Audited Production</text>
        {"".join(rows)}
      </svg>
    </div>
    """


# ---------------------------------------------------------------------------
# Slide Deck Data Definitions (Investor 12-Slide & Enterprise 10-Slide)
# ---------------------------------------------------------------------------


def build_investor_slides() -> list[dict[str, Any]]:
    return [
        {
            "act": "Why Now",
            "kicker": "Investor Briefing · Agent OS",
            "title": "Proof-Carrying Agent Systems Replace Fragile Chat Demos",
            "thesis": "Agent OS turns fragile chat demos into auditable software workers backed by locked sandboxes, independent checkers, and human sign-off.",
            "bullets": [
                "AI models can already write code and read records, yet real enterprise teams block deployment because errors compound silently.",
                "We build the safety and verification layer around the model: locked execution, independent checking, controlled learning, and human approval.",
                "Every production action ships with a replayable proof bundle and zero unapproved external writes.",
            ],
            "deep_why": "Why do teams need an operating system around AI models instead of waiting for the next larger model release?",
            "stat_value": "Zero Unapproved Writes",
            "stat_label": "Every production action runs in a locked box with replayable proof",
            "visual_html": render_embedded_image_card(
                "big-picture-4plane-os-25d.jpg",
                "Agent OS four-layer architecture overview",
                "Safe execution, independent verification, controlled learning, and human sign-off around the model.",
            ),
            "notes": "Open with the core shift: enterprise buyers do not lack fluent text generation; they lack proof that multi-step automated work stayed inside security and accuracy bounds.",
        },
        {
            "act": "Why Now",
            "kicker": "The Market Problem",
            "title": "Why Single-Reply AI Demos Fail on Real Work",
            "thesis": "Independent errors multiply across chained steps, turning a 99.8% lucky demo into a 16.8% five-step production failure.",
            "bullets": [
                "At 70% single-step reliability, trying five times yields a 99.8% chance of one lucky clip, but completing all five steps in a row drops to 16.8%.",
                "Changing line 1 of a working block forces the model to redo 245,000 words of math across 12 turns instead of 37,800 words.",
                "Teams burn engineering hours chasing flaky retries and auditing giant, unverified outputs.",
            ],
            "deep_why": "How can a demo pass almost every sales call yet fail five out of six times in a real multi-step workflow?",
            "stat_value": "83.0 pt Gap",
            "stat_label": "99.8% lucky demo vs. 16.8% all-5-steps-in-a-row reliability",
            "visual_html": _svg_compounding_error_curve(),
            "notes": "Walk investors through the top curve first: demos measure at least one lucky try, while production requires every step in sequence to hold.",
        },
        {
            "act": "Why Now",
            "kicker": "Durable Constraints",
            "title": "Six System Limits Larger Models Do Not Remove",
            "thesis": "Scaling model size improves single-turn fluency, but six physical, security, and feedback limits remain permanent systems problems.",
            "bullets": [
                "Rework & Waiting and No Hard Wall persist whenever rules share one text stream with untrusted input or slow tasks block worker machines.",
                "Bad Grader Score and Late Signal persist whenever teams grade runs with rubber-stamp checks or wait until step 40 to inspect output.",
                "Missing Facts and Narrow Tries persist whenever parallel writers clash on files or retries keep a broken first guess in view.",
            ],
            "deep_why": "Which failure modes survive every model generation because they come from system boundaries rather than model weights?",
            "stat_value": "Six Root Limits",
            "stat_label": "Permanent engineering constraints that larger models do not erase",
            "visual_html": _svg_six_hard_limits(),
            "notes": "Emphasize that Agent OS is built on durable systems laws, not temporary prompt tricks that expire when the next model drops.",
        },
        {
            "act": "The Platform",
            "kicker": "The Product",
            "title": "One Safety Core Across Finance, Code, Research, and Model Audits",
            "thesis": "One shared execution and verification core powers four vertical workspaces without rewriting isolation, billing caps, or audit logs.",
            "bullets": [
                "Execution locks every tool call inside isolated boxes with hard spending limits and zero host secrets.",
                "Verification runs independent automated checkers and pins source spans so agents never approve their own outputs.",
                "Learning and governance manage verified training queues, multi-tenant isolation, and focused human approval queues.",
            ],
            "deep_why": "Why build one shared safety core powering four vertical workspaces instead of four disconnected point tools?",
            "stat_value": "4 Workflows, 1 Core",
            "stat_label": "Shared isolation, spending caps, and audit logs across every team",
            "visual_html": render_embedded_image_card(
                "plane1-harness-sandbox-25d.jpg",
                "Isolated sandbox and execution harness",
                "Locked sandboxes, hard spending caps, and outside key gatekeepers isolate every tool call.",
            ),
            "notes": "Highlight the four workspaces: VaultOps (billing vs. promises), ForgeProof (verified code diffs), CiteDesk (source-pinned writing), and ScottyStudio (unseen update grading).",
        },
        {
            "act": "The Platform",
            "kicker": "Verifiable Proof",
            "title": "Reproducible Proofs Anyone Can Run on a Laptop",
            "thesis": "Every claim in our platform is backed by deterministic local Python proofs that any engineer or investor can run in minutes.",
            "bullets": [
                "Local Python verification labs reproduce the exact math for rework savings, grader blind spots, sandbox isolation, and parallel training.",
                "Source-pinned engineering briefs document every mechanism directly from university curricula and measured lab runs.",
                "Automated plain-language checks keep every brief and customer report clear, concise, and free of jargon.",
            ],
            "deep_why": "How can buyers verify architectural claims before signing a multi-year enterprise contract?",
            "stat_value": "100% Reproducible",
            "stat_label": "Every cost, security, and accuracy claim runs locally without GPUs",
            "visual_html": _svg_proof_scorecard(),
            "notes": "Point out that our zero-GPU verification suite turns technical claims into repeatable proofs rather than slideware.",
        },
        {
            "act": "The Platform",
            "kicker": "Stack Coverage",
            "title": "Nine Engineering Problems Decide Whether Production Agents Hold Up",
            "thesis": "Agent OS covers all nine engineering problems required to run reliable agents, mapping every control directly to its root limit.",
            "bullets": [
                "Execution controls keep prompt costs flat, lock tool sandboxes, and prevent parallel helpers from overwriting files.",
                "Verification and learning controls enforce consecutive-run tests, break stuck retry loops, and train on exact word-piece records.",
                "Operations and human controls ship small proof-carrying diffs, delete obsolete patches on upgrades, and block private agent shorthand.",
            ],
            "deep_why": "What happens when a team solves only one problem—such as tool calling—while leaving grading and isolation unsolved?",
            "stat_value": "End-to-End Coverage",
            "stat_label": "From prompt cost control to human review governance",
            "visual_html": _svg_nine_fields_grid(),
            "notes": "Use this grid to show breadth with discipline: every area ties back to a specific limit and a specific verification lab.",
        },
        {
            "act": "Market & Moat",
            "kicker": "Three-to-Five-Year Horizon",
            "title": "2026–2027 Consolidation vs. 2028–2030 Proof-Carrying Standard",
            "thesis": "Early wrapper scripts consolidate over the next 24 months as enterprise security and audit rules make proof-carrying execution mandatory.",
            "bullets": [
                "2026–2027: Engineering teams retire brittle prompt chains and standardize on locked sandboxes and consecutive-run test suites.",
                "2028–2030: Enterprise insurers, regulators, and procurement teams require signed proof bundles for every automated code or billing action.",
                "Companies that own the verified execution ledger compound value across every underlying model swap.",
            ],
            "deep_why": "Why does the durable value shift from raw model endpoints to the verification and governance layer?",
            "stat_value": "2026 → 2030",
            "stat_label": "From ad-hoc agent scripts to auditable proof-carrying standards",
            "visual_html": _svg_horizon_timeline(),
            "notes": "Frame the 5-year thesis clearly: model weights commoditize over time, while verified run ledgers and audit controls become sticky infrastructure.",
        },
        {
            "act": "Market & Moat",
            "kicker": "Commercial Strategy",
            "title": "Enterprise Budgets Move First to High-Consequence Finance, Code, and Audit Work",
            "thesis": "Enterprise budgets move fastest where one unchecked mistake causes direct financial loss, security breach, or compliance failure.",
            "bullets": [
                "VaultOps lands with Finance and RevOps in read-only mode, reconciling customer promises against live billing records.",
                "ForgeProof lands with VP Engineering teams drowning in large AI-generated pull requests that stall human reviewers.",
                "CiteDesk and ScottyStudio expand into Legal, Compliance, and AI Platform teams needing source pinning and upgrade testing.",
            ],
            "deep_why": "Which buyer entry points convert from pilot to annual platform budget without waiting for a company-wide AI overhaul?",
            "stat_value": "Read-Only Entry",
            "stat_label": "Land with zero write risk -> prove ROI -> enable capped writes",
            "visual_html": _svg_buyer_wedges(),
            "notes": "Highlight the low-friction entry path: read-only verification first, followed by hard-capped writes only after human audit sign-off.",
        },
        {
            "act": "Market & Moat",
            "kicker": "Defensible Moat",
            "title": "Permanent Verification Laws Outlast Throwaway Instruction Patches",
            "thesis": "Competitors accumulate fragile prompt patches that break on every model upgrade; Agent OS compounds permanent verification infrastructure.",
            "bullets": [
                "When a stronger model ships, roughly 11% of old instruction patches become dead weight that slows runs and causes conflicts.",
                "Our moat sits in cheat-tested sandboxes, balanced error checkers, exact-ID run histories, and multi-tenant approval ledgers.",
                "Every new enterprise workflow adds verified test cases that transfer cleanly across model providers.",
            ],
            "deep_why": "Why do prompt-wrapper startups lose their edge every six months while verification platforms grow stronger?",
            "stat_value": "11% Pruned",
            "stat_label": "Old instruction patches expire; verification suites compound",
            "visual_html": render_embedded_image_card(
                "plane2-harbor-evals-25d.jpg",
                "Automated verification and isolated grading boxes",
                "Consecutive-run release gates and cheat-tested grading cages compound across every model swap.",
            ),
            "notes": "Emphasize that model-agnostic verification suites and replayable run logs create high switching costs without locking customers into one model vendor.",
        },
        {
            "act": "Go-To-Market",
            "kicker": "Enterprise Trust",
            "title": "Small Proof-Carrying Diffs and Write Caps Keep Humans in Command",
            "thesis": "Enterprises adopt autonomous workers when human reviewers stay in command through small diffs, explicit proof bundles, and review budgets.",
            "bullets": [
                "Sandboxes keep untrusted tool commands physically separated from host files and production credentials.",
                "Small, focused diffs paired with automated checker logs prevent review fatigue and catch silent logic drift.",
                "Stakes-based rules define exactly when an agent can proceed, when it must pause for approval, and how an operator stops it immediately.",
            ],
            "deep_why": "How do organizations scale agent output tenfold without overwhelming senior engineers with unreviewable changes?",
            "stat_value": "Human in Command",
            "stat_label": "Hard write caps + named human sign-off on high-stakes actions",
            "visual_html": render_embedded_image_card(
                "plane4-human-trust-25d.jpg",
                "Human trust and review control",
                "Small review diffs, compact proof bundles, and explicit stop switches keep operators in command.",
            ),
            "notes": "Security and engineering leaders approve deployments faster when human control is enforced in code rather than promised in documentation.",
        },
        {
            "act": "Go-To-Market",
            "kicker": "Business Model",
            "title": "Open Verification Labs Feed Paid Team and Enterprise Governance Contracts",
            "thesis": "Open zero-GPU verification labs build bottom-up developer trust and feed high-retention Team and Enterprise Governance contracts.",
            "bullets": [
                "Tier 1 (Open Labs): Free deterministic benchmarks and plain-language briefs establish the shared engineering vocabulary.",
                "Tier 2 (Team Workspace): Per-seat and metered sandbox runs for engineering, finance, and research teams.",
                "Tier 3 (Enterprise Governance): Annual platform licenses for multi-tenant isolation, role approvals, and compliance replay.",
            ],
            "deep_why": "How does an open verification community lower enterprise acquisition cost while raising contract retention?",
            "stat_value": "3-Tier Funnel",
            "stat_label": "Open Labs -> Team Workspace -> Enterprise Governance",
            "visual_html": _svg_business_flywheel(),
            "notes": "Explain the flywheel: anonymized failure patterns from enterprise pilots become new open verification labs, drawing in the next wave of engineering leaders.",
        },
        {
            "act": "Go-To-Market",
            "kicker": "Roadmap & Ask",
            "title": "Eighteen-Month Roadmap: Hosted Multi-Tenant Core to Audited Enterprise Scale",
            "thesis": "We are raising to harden hosted multi-tenant infrastructure, qualify live partner sandboxes, and scale our first three enterprise deployments.",
            "bullets": [
                "Months 1–6: Launch hosted cloud database, secret vault, and three read-only VaultOps and ForgeProof design-partner pilots.",
                "Months 7–12: Expand automated verification suites across CiteDesk and ScottyStudio with full compliance audit exports.",
                "Months 13–18: Scale self-serve Team Workspaces and open the partner connector registry for enterprise governance buyers.",
            ],
            "deep_why": "What concrete milestones turn a locally verified safety platform into the default enterprise agent operating system?",
            "stat_value": "18 Months",
            "stat_label": "Hosted cloud core -> 3 audited pilots -> Team & Enterprise scale",
            "visual_html": render_embedded_image_card(
                "cs146s-software-factory-25d.jpg",
                "Modern software factory with verified agent loops",
                "Continuous verification and human-on-the-loop control across production engineering workflows.",
            ),
            "notes": "Close with a clear ask: capital and enterprise design-partner introductions in finance operations, software engineering, and regulated research.",
        },
    ]


def build_enterprise_slides() -> list[dict[str, Any]]:
    return [
        {
            "act": "Security & Verification",
            "kicker": "Enterprise Architecture",
            "title": "Deploying AI Agents Your Security & Engineering Teams Can Audit",
            "thesis": "Agent OS separates model reasoning from tool execution, verification, and write approval so every automated action is bounded and inspectable.",
            "bullets": [
                "Security teams get hard container isolation, narrow credential brokers, and zero unapproved external writes.",
                "Engineering teams get small, proof-carrying diffs checked automatically before a human opens a review.",
                "Operations and compliance teams get a replayable audit ledger pinning every input, tool call, and approval.",
            ],
            "deep_why": "Why do security reviews stall ordinary AI tools while approving architectures with explicit execution and verification boundaries?",
            "stat_value": "Auditable by Default",
            "stat_label": "Strict separation between reasoning, execution, checking, and sign-off",
            "visual_html": render_embedded_image_card(
                "big-picture-4plane-os-25d.jpg",
                "Enterprise agent architecture",
                "Strict separation across execution, automated verification, learning, and governance.",
            ),
            "notes": "Set expectations for CISOs and VPs of Engineering: this architecture assumes AI models will make mistakes and builds hard walls so mistakes cannot cause damage.",
        },
        {
            "act": "Security & Verification",
            "kicker": "Security & Isolation",
            "title": "Locked Sandboxes Cut Hostile Instruction Escapes From 38.0% to 1.5%",
            "thesis": "Instruction text inside a shared stream cannot stop hostile inputs; real security lives in locked sandboxes and code-enforced boundaries.",
            "bullets": [
                "Every tool call runs inside a throwaway locked box with strict filesystem, network, and spending limits.",
                "Secret keys never enter untrusted work areas; a narrow gatekeeper signs approved requests outside the sandbox.",
                "Moving enforcement outside the model cuts hostile instruction escapes from 38.0% down to 1.5%.",
            ],
            "deep_why": "Why does telling a model in plain text to ignore hostile instructions still fail 38% of the time?",
            "stat_value": "38% → 1.5%",
            "stat_label": "Hostile escape rate drop with outside-the-model sandboxes",
            "visual_html": render_embedded_image_card(
                "plane1-harness-sandbox-25d.jpg",
                "Locked sandbox isolation",
                "Throwaway execution boxes keep host files and secret keys unreachable from untrusted tool runs.",
            ),
            "notes": "Walk security teams through the boundary: untrusted documents and code never share memory or credentials with production databases.",
        },
        {
            "act": "Security & Verification",
            "kicker": "Automated Verification",
            "title": "Independent Checkers and Balanced Audits Catch Silent Fake Passes",
            "thesis": "Independent automated checkers grade final files, test suites, and rendered screens so agents never approve their own mistakes.",
            "bullets": [
                "Rubber-stamp graders can display 78.2% raw accuracy while missing every real bug; balanced error scores expose blind spots immediately.",
                "Even a 15% false-pass rate caps picking the best of 64 retries at 60%, proving exact checks beat extra retries.",
                "Consecutive-run tests verify that workflows succeed reliably across repeated trials rather than one lucky pass.",
            ],
            "deep_why": "Why do extra retries fail to fix an agent when the automated grader stamps wrong answers as passing?",
            "stat_value": "15% Cap",
            "stat_label": "False-pass graders cap 64 retries at 60%; exact checks remove the ceiling",
            "visual_html": render_embedded_image_card(
                "plane2-harbor-evals-25d.jpg",
                "Automated verification and grading",
                "Balanced error scores and locked post-run grading cages prevent agents from gaming their own checks.",
            ),
            "notes": "Show engineering leads how Harbor-style isolated grading prevents agents from editing test files or faking green checks.",
        },
        {
            "act": "Operations & Learning",
            "kicker": "Human Control",
            "title": "Small Proof-Carrying Diffs Keep Human Reviewers Ahead of Agent Output",
            "thesis": "Small diffs paired with automated proof bundles let senior engineers approve more work in less time without losing code understanding.",
            "bullets": [
                "Large automated dumps create review backlogs and understanding debt across engineering teams.",
                "Agent OS enforces focused diffs attached to exact test results, source spans, and risk labels.",
                "Stakes-based rules route low-risk read checks automatically while pausing high-stakes writes for named human sign-off.",
            ],
            "deep_why": "Why does generating ten times more code slow shipping down unless diff size and proof quality are bounded?",
            "stat_value": "Small Diffs",
            "stat_label": "Proof-carrying changes calibrated to human review budgets",
            "visual_html": render_embedded_image_card(
                "plane4-human-trust-25d.jpg",
                "Human review and trust controls",
                "Proof bundles, diff budgets, and instant stop switches keep human reviewers in command.",
            ),
            "notes": "Address the code-review bottleneck directly: engineering velocity increases only when verification and human comprehension keep pace with generation.",
        },
        {
            "act": "Operations & Learning",
            "kicker": "Measurable ROI",
            "title": "System Controls Cut Rework by 84.6% Before Any Custom Model Training",
            "thesis": "First-principles system controls deliver verified reductions in compute waste, silent visual defects, and security escape risk.",
            "bullets": [
                "Freezing fixed rules at line 1 cuts 12-turn repeated prompt math from 245,000 words to 37,800 words (84.6% less rework).",
                "Pairing image inspection with text checks lifts visual verification reliability to 95.0% compared to blind text self-checks.",
                "Moving policy enforcement outside the model cuts hostile escape rates from 38.0% down to 1.5%.",
            ],
            "deep_why": "Where do the largest day-one cost and risk savings come from before training a custom model?",
            "stat_value": "-84.6% Rework",
            "stat_label": "84.6% less prompt rework · 95% visual check · 38% -> 1.5% escapes",
            "visual_html": _svg_enterprise_roi_bars(),
            "notes": "Walk buyers through each bar pair: every number is reproduced by a deterministic local Python script in our open verification suite.",
        },
        {
            "act": "Operations & Learning",
            "kicker": "Safe Learning",
            "title": "Exact Word-Piece Logs and Parallel Queues Lift Training Chip Use Past 90%",
            "thesis": "Exact-ID run logs and bounded parallel training queues let organizations improve agent reliability without stalling live machines or causing drift.",
            "bullets": [
                "Recording exact word-piece IDs prevents subtle boundary mismatches when replaying historical runs for model updates.",
                "Overlapping practice runs through a bounded training queue lifts worker machine usage from 29% to above 90%.",
                "Candidate updates must pass fresh unseen test suites in ScottyStudio before any production traffic shifts.",
            ],
            "deep_why": "Why do naive self-training loops degrade accuracy while exact-ID, unseen-tested updates compound reliability?",
            "stat_value": "29% → >90%",
            "stat_label": "Worker machine utilization via bounded parallel training queues",
            "visual_html": render_embedded_image_card(
                "plane3-scottyrl-flywheel-25d.jpg",
                "Safe learning flywheel and parallel queues",
                "Exact word-piece history and bounded parallel queues turn verified runs into safer model updates.",
            ),
            "notes": "Clarify for privacy and ML leaders: learning uses explicit per-purpose permissions, withdrawal cleanup, and unseen holdout verification.",
        },
        {
            "act": "Governance & Rollout",
            "kicker": "Interoperability",
            "title": "On-Demand Tool Manuals and Single-Writer Locks Connect Existing Software Cleanly",
            "thesis": "Standardized tool manuals and agent-to-agent handoffs connect existing enterprise software without rewriting your security core.",
            "bullets": [
                "On-demand tool manuals load instructions only when needed, keeping the working context clean and predictable.",
                "One-writer, many-readers coordination lets specialist read workers gather facts in parallel without file edit collisions.",
                "An open tool registry lets internal APIs, ticketing systems, and billing ledgers plug in under existing tenant caps.",
            ],
            "deep_why": "How do enterprise teams connect dozens of internal tools without overloading the model context or breaking permissions?",
            "stat_value": "Zero Edit Collisions",
            "stat_label": "Parallel read scouts paired with serialized writes and on-demand manuals",
            "visual_html": render_embedded_image_card(
                "advent-protocols-mesh-25d.jpg",
                "Interoperable agent protocol mesh",
                "On-demand tool manuals and typed handoffs connect existing enterprise systems cleanly.",
            ),
            "notes": "Reassure enterprise architects that Agent OS integrates with existing Git hosts, ticketing queues, and billing systems through narrow typed interfaces.",
        },
        {
            "act": "Governance & Rollout",
            "kicker": "Governance & Compliance",
            "title": "Per-Tenant Isolation, Rate Caps, and SHA-256 Logs Satisfy Enterprise Audits",
            "thesis": "Strict per-tenant isolation, fair-share request caps, and SHA-256 pinned evidence logs satisfy enterprise security and audit reviews.",
            "bullets": [
                "Each tenant runs with separate database boundaries and per-tenant rate caps so one busy team never stalls another.",
                "Dedicated background workers keep maintenance and alert loops separated from live customer web traffic.",
                "Every run stores exact inputs, checker outcomes, and named human approvals for full end-to-end replay.",
            ],
            "deep_why": "What architectural guarantees prevent one noisy team or runaway loop from impacting other business units?",
            "stat_value": "100% Replay",
            "stat_label": "Per-tenant isolation · role approvals · instant operator stop switch",
            "visual_html": _svg_governance_flow(),
            "notes": "Highlight operational maturity: clean service boundaries, bounded database connections, and instant per-tenant kill switches.",
        },
        {
            "act": "Governance & Rollout",
            "kicker": "Open Verification",
            "title": "Laptop-Verifiable Open Labs Let Security Teams Audit Every Claim First",
            "thesis": "Anyone on your security or engineering team can run our local verification labs to verify every claim before a pilot begins.",
            "bullets": [
                "Every verification lab runs deterministically on a standard laptop with zero paid GPU clusters or hidden APIs.",
                "Plain-language engineering briefs document the exact cause-and-effect mechanisms across university and lab curricula.",
                "Teams use the open labs to train internal engineers and establish shared hiring and review standards.",
            ],
            "deep_why": "Why publish our core verification labs openly instead of keeping evaluation methods behind a closed sales wall?",
            "stat_value": "Laptop-Verifiable",
            "stat_label": "Independent benchmarks your security team can run before a pilot",
            "visual_html": render_embedded_image_card(
                "cs329z-compound-ai-25d.jpg",
                "Compound AI engineering and open verification labs",
                "Reproducible local benchmarks give security and engineering teams a shared verification standard.",
            ),
            "notes": "Invite the audience to run the local verification suite with their own engineering teams during technical diligence.",
        },
        {
            "act": "Governance & Rollout",
            "kicker": "Pilot Blueprint",
            "title": "Thirty-Day Enterprise Pilot: Four Weekly Gates From Read-Only to Capped Writes",
            "thesis": "A four-week gated rollout takes one high-value workflow from read-only discovery to audited, capped production writes.",
            "bullets": [
                "Week 1–2: Connect one target workflow in read-only mode, enforce tenant caps, and wire automated checkers on 25 real tasks.",
                "Week 3: Run shadow tasks generating small proof-carrying diffs while measuring false passes and human review minutes.",
                "Week 4: Complete security audit replay and enable hard-capped production writes with an instant operator stop switch.",
            ],
            "deep_why": "How can an enterprise prove measurable value in 30 days without exposing production systems to unverified writes?",
            "stat_value": "30-Day Pilot",
            "stat_label": "4 weekly gates · read-only first · audited production cutover",
            "visual_html": _svg_pilot_timeline(),
            "notes": "Close with clear next steps: select one high-consequence workflow, assign a security and engineering sponsor, and start Week 1 in read-only mode.",
        },
    ]


# ---------------------------------------------------------------------------
# Standalone Deck HTML Renderer (Coffee-Cream Chrome, Keyboard Nav, Print PDF)
# ---------------------------------------------------------------------------


def build_deck_html(
    *,
    badge_text: str,
    deck_title: str,
    deck_subtitle: str,
    footer_left: str,
    sibling_links: list[tuple[str, str]],
    slides: list[dict[str, Any]],
) -> str:
    total = len(slides)

    # Build unique acts in order of appearance
    acts: list[tuple[str, int]] = []
    seen_acts: set[str] = set()
    for idx, slide in enumerate(slides):
        act = slide["act"]
        if act not in seen_acts:
            seen_acts.add(act)
            acts.append((act, idx))

    act_buttons_html = "\n      ".join(
        f'<button type="button" class="act-btn" data-act="{html.escape(act)}" data-jump="{start_idx}">{html.escape(act)}</button>'
        for act, start_idx in acts
    )

    sibling_links_html = "\n      ".join(
        f'<a class="ctrl-btn" href="{html.escape(href)}">{html.escape(label)}</a>'
        for label, href in sibling_links
    )

    slide_sections: list[str] = []
    for idx, slide in enumerate(slides):
        num = idx + 1
        bullets_html = "\n".join(
            f"<li>{html.escape(b)}</li>" for b in slide["bullets"]
        )
        slide_sections.append(
            f"""
            <section class="slide" data-slide-index="{idx}" data-act="{html.escape(slide['act'])}" aria-label="{html.escape(slide['title'])}">
              <header class="slide-header">
                <div class="slide-meta">
                  <span class="act-pill">{html.escape(slide['act'])}</span>
                  <span class="kicker-text">{html.escape(slide['kicker'])}</span>
                </div>
                <span class="slide-num">{num} / {total}</span>
              </header>

              <div class="slide-body">
                <div class="slide-copy">
                  <h1 class="slide-title">{html.escape(slide['title'])}</h1>
                  <p class="slide-thesis">{html.escape(slide['thesis'])}</p>
                  <ul class="slide-bullets">
                    {bullets_html}
                  </ul>
                  <div class="deep-why-box">
                    <span class="deep-why-label">Key Question</span>
                    <p>{html.escape(slide['deep_why'])}</p>
                  </div>
                </div>

                <div class="slide-visual-col">
                  <div class="stat-banner">
                    <div class="stat-value">{html.escape(slide['stat_value'])}</div>
                    <div class="stat-label">{html.escape(slide['stat_label'])}</div>
                  </div>
                  {slide['visual_html']}
                </div>
              </div>

              <aside class="speaker-notes" aria-label="Presenter speaker notes">
                <div class="notes-label">Presenter Notes</div>
                <p>{html.escape(slide['notes'])}</p>
              </aside>

              <footer class="slide-footer">
                <span>{html.escape(footer_left)}</span>
                <span>{html.escape(deck_title)}</span>
              </footer>
            </section>
            """
        )

    slides_joined = "\n".join(slide_sections)
    glossary_items_html = "\n".join(
        f'<div class="glossary-item">'
        f'<dt class="glossary-term">{html.escape(term)}</dt>'
        f'<dd class="glossary-def">{html.escape(defn)}</dd>'
        f"</div>"
        for term, defn in PLAIN_ENGLISH_GLOSSARY
    )

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{html.escape(deck_title)} — Agent OS</title>
  <meta name="description" content="{html.escape(deck_subtitle)}">
  <style>
    {s2s_embedded_font_css()}
{s2s_root_vars_css()}

    * {{ box-sizing: border-box; }}

    html, body {{
      margin: 0;
      padding: 0;
      background: var(--pg);
      color: var(--ink);
      font-family: var(--font-sans);
      -webkit-font-smoothing: antialiased;
    }}

    em {{
      font-style: italic;
      color: var(--rust);
    }}

    .deck-toolbar {{
      position: sticky;
      top: 0;
      z-index: 50;
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      justify-content: space-between;
      gap: 10px;
      padding: 10px 20px;
      background: var(--esp);
      color: var(--pp);
      border-bottom: 2px solid var(--rust);
    }}

    .brand-group {{
      display: flex;
      align-items: center;
      gap: 10px;
      font-size: 13px;
      font-weight: 500;
    }}

    .brand-tag {{
      background: var(--rust);
      color: var(--pp);
      padding: 3px 8px;
      border-radius: 4px;
      font-family: var(--font-mono);
      font-size: 11px;
      font-weight: 500;
      letter-spacing: 0.04em;
    }}

    .act-nav {{
      display: flex;
      flex-wrap: wrap;
      gap: 6px;
    }}

    .act-btn, .ctrl-btn {{
      appearance: none;
      border: 1px solid rgba(251, 248, 242, 0.25);
      background: rgba(251, 248, 242, 0.08);
      color: var(--pp);
      padding: 5px 10px;
      border-radius: 4px;
      font-family: var(--font-sans);
      font-size: 12px;
      font-weight: 500;
      cursor: pointer;
      transition: background 0.15s ease, border-color 0.15s ease;
      text-decoration: none;
    }}

    .act-btn:hover, .ctrl-btn:hover {{
      background: rgba(251, 248, 242, 0.18);
    }}

    .act-btn.is-current {{
      background: var(--rust);
      border-color: var(--rust);
      color: var(--pp);
    }}

    .ctrl-btn.is-toggled {{
      background: var(--pp);
      color: var(--ink);
      border-color: var(--pp);
    }}

    .ctrl-btn-primary {{
      background: var(--rust);
      border-color: var(--rust);
      color: var(--pp);
    }}

    .ctrl-btn-primary:hover {{
      background: #823514;
    }}

    .controls-group {{
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      gap: 8px;
    }}

    .counter-pill {{
      font-family: var(--font-mono);
      font-size: 12px;
      padding: 4px 8px;
      border-radius: 4px;
      background: rgba(251, 248, 242, 0.12);
      color: var(--pch);
      min-width: 68px;
      text-align: center;
    }}

    .progress-track {{
      height: 3px;
      background: var(--ln);
      width: 100%;
    }}

    .progress-fill {{
      height: 100%;
      width: {100.0 / total:.2f}%;
      background: var(--rust);
      transition: width 0.22s ease;
    }}

    .deck-stage {{
      max-width: 1280px;
      margin: 22px auto 24px;
      padding: 0 20px;
    }}

    .slide {{
      display: none;
      flex-direction: column;
      background: var(--pp);
      border: 1px solid var(--ln);
      border-radius: 6px;
      box-shadow: 0 12px 30px rgba(33, 26, 22, 0.07);
      padding: 28px 36px 20px;
      aspect-ratio: 16 / 9;
      min-height: 690px;
    }}

    .slide.is-active {{
      display: flex;
    }}

    .slide-header {{
      display: flex;
      justify-content: space-between;
      align-items: center;
      gap: 12px;
      padding-bottom: 13px;
      border-bottom: 1px solid var(--ln);
      margin-bottom: 18px;
    }}

    .slide-meta {{
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      gap: 10px;
    }}

    .act-pill {{
      background: var(--rust-soft);
      color: var(--rust);
      border: 1px solid rgba(155, 64, 25, 0.28);
      font-family: var(--font-mono);
      font-size: 10.5px;
      font-weight: 500;
      text-transform: uppercase;
      letter-spacing: 0.06em;
      padding: 3px 9px;
      border-radius: 4px;
    }}

    .kicker-text {{
      font-family: var(--font-mono);
      font-size: 11.5px;
      font-weight: 500;
      color: var(--mut);
      letter-spacing: 0.02em;
    }}

    .slide-num {{
      font-family: var(--font-mono);
      font-size: 11.5px;
      font-weight: 500;
      color: var(--mut);
      background: var(--sd);
      border: 1px solid var(--ln);
      padding: 2px 8px;
      border-radius: 4px;
    }}

    .slide-body {{
      display: grid;
      grid-template-columns: 1.02fr 0.98fr;
      gap: 28px;
      flex: 1;
      align-items: start;
    }}

    .slide-copy {{
      display: flex;
      flex-direction: column;
      height: 100%;
    }}

    .slide-title {{
      font-family: var(--font-serif);
      font-weight: 400;
      font-size: 29px;
      line-height: 1.15;
      margin: 0 0 12px;
      color: var(--ink);
      letter-spacing: -0.015em;
    }}

    .slide-thesis {{
      font-size: 15.2px;
      line-height: 1.5;
      color: var(--mut);
      margin: 0 0 16px;
      padding-left: 13px;
      border-left: 3px solid var(--rust);
    }}

    .slide-bullets {{
      margin: 0 0 18px;
      padding-left: 18px;
      display: flex;
      flex-direction: column;
      gap: 10px;
    }}

    .slide-bullets li {{
      font-size: 14.4px;
      line-height: 1.5;
      color: var(--ink);
    }}

    .slide-bullets li::marker {{
      color: var(--rust);
    }}

    .deep-why-box {{
      background: var(--pg);
      border: 1px solid var(--ln);
      border-left: 3px solid var(--esp);
      border-radius: 6px;
      padding: 12px 15px;
      margin-top: auto;
    }}

    .deep-why-label {{
      display: inline-block;
      font-family: var(--font-mono);
      font-size: 10.5px;
      font-weight: 500;
      text-transform: uppercase;
      letter-spacing: 0.06em;
      color: var(--rust);
      margin-bottom: 4px;
    }}

    .deep-why-box p {{
      margin: 0;
      font-family: var(--font-serif);
      font-style: italic;
      font-size: 14px;
      line-height: 1.45;
      color: var(--ink);
    }}

    .slide-visual-col {{
      display: flex;
      flex-direction: column;
      gap: 13px;
    }}

    .stat-banner {{
      background: var(--esp);
      color: var(--pp);
      border-radius: 6px;
      padding: 12px 16px;
      display: flex;
      justify-content: space-between;
      align-items: baseline;
      gap: 12px;
    }}

    .stat-value {{
      font-family: var(--font-mono);
      font-size: 17px;
      font-weight: 500;
      color: var(--pch);
      white-space: nowrap;
    }}

    .stat-label {{
      font-size: 12px;
      color: var(--sd);
      text-align: right;
    }}

    .visual-card {{
      background: var(--pg);
      border: 1px solid var(--ln);
      border-radius: 6px;
      padding: 12px 13px;
    }}

    .visual-image-card img {{
      display: block;
      width: 100%;
      height: auto;
      max-height: 365px;
      object-fit: cover;
      border-radius: 4px;
      border: 1px solid var(--ln);
    }}

    .visual-caption {{
      font-family: var(--font-mono);
      font-size: 10.5px;
      font-weight: 500;
      color: var(--mut);
      margin-top: 2px;
      margin-bottom: 8px;
      letter-spacing: 0.02em;
    }}

    .visual-image-card .visual-caption {{
      margin-top: 8px;
      margin-bottom: 0;
    }}

    .deck-svg {{
      display: block;
      width: 100%;
      height: auto;
    }}

    .speaker-notes {{
      display: none;
      margin-top: 16px;
      padding: 12px 16px;
      background: var(--pg);
      border: 1px dashed var(--rust);
      border-radius: 6px;
    }}

    body.show-notes .speaker-notes {{
      display: block;
    }}

    .notes-label {{
      font-family: var(--font-mono);
      font-size: 11px;
      font-weight: 500;
      color: var(--rust);
      text-transform: uppercase;
      letter-spacing: 0.05em;
      margin-bottom: 4px;
    }}

    .speaker-notes p {{
      margin: 0;
      font-size: 13.5px;
      line-height: 1.5;
      color: var(--mut);
    }}

    .slide-footer {{
      display: flex;
      justify-content: space-between;
      align-items: center;
      gap: 12px;
      margin-top: 16px;
      padding-top: 10px;
      border-top: 1px solid var(--ln);
      font-family: var(--font-mono);
      font-size: 11px;
      color: var(--mut);
    }}

    .kbd-hint {{
      max-width: 1280px;
      margin: 0 auto 28px;
      padding: 0 20px;
      font-size: 12px;
      color: var(--mut);
      display: flex;
      justify-content: space-between;
      align-items: center;
      flex-wrap: wrap;
      gap: 10px;
    }}

    .kbd-pill {{
      display: inline-flex;
      align-items: center;
      flex-wrap: wrap;
      gap: 6px;
      background: var(--pp);
      border: 1px solid var(--ln);
      border-radius: 6px;
      padding: 5px 13px;
    }}

    kbd {{
      font-family: var(--font-mono);
      font-size: 11px;
      background: var(--sd);
      border: 1px solid var(--ln);
      border-radius: 4px;
      padding: 1px 6px;
      color: var(--ink);
    }}

    .glossary-backdrop {{
      display: none;
      position: fixed;
      inset: 0;
      z-index: 90;
      background: rgba(33, 26, 22, 0.42);
    }}

    .glossary-drawer {{
      display: none;
      position: fixed;
      top: 0;
      right: 0;
      bottom: 0;
      z-index: 100;
      width: min(440px, 94vw);
      background: var(--pg);
      border-left: 2px solid var(--rust);
      box-shadow: -14px 0 36px rgba(33, 26, 22, 0.22);
      padding: 20px 22px 24px;
      overflow-y: auto;
      flex-direction: column;
      gap: 14px;
    }}

    body.show-glossary .glossary-backdrop {{ display: block; }}
    body.show-glossary .glossary-drawer {{ display: flex; }}

    .glossary-drawer-head {{
      display: flex;
      justify-content: space-between;
      align-items: flex-start;
      gap: 12px;
      padding-bottom: 12px;
      border-bottom: 1px solid var(--ln);
    }}

    .glossary-drawer-kicker {{
      font-family: var(--font-mono);
      font-size: 10.5px;
      font-weight: 500;
      text-transform: uppercase;
      letter-spacing: 0.06em;
      color: var(--rust);
      margin-bottom: 3px;
    }}

    .glossary-drawer-title {{
      font-family: var(--font-serif);
      font-weight: 400;
      font-size: 21px;
      line-height: 1.2;
      margin: 0;
      color: var(--ink);
    }}

    .glossary-close-btn {{
      appearance: none;
      border: 1px solid var(--ln);
      background: var(--pp);
      color: var(--ink);
      border-radius: 4px;
      padding: 5px 10px;
      font-size: 12px;
      font-weight: 500;
      cursor: pointer;
      white-space: nowrap;
    }}

    .glossary-close-btn:hover {{
      background: var(--sd);
      border-color: var(--rust);
      color: var(--rust);
    }}

    .glossary-drawer-intro {{
      margin: 0;
      font-size: 13px;
      line-height: 1.45;
      color: var(--mut);
    }}

    .glossary-list {{
      margin: 0;
      padding: 0;
      display: flex;
      flex-direction: column;
      gap: 10px;
    }}

    .glossary-item {{
      background: var(--pp);
      border: 1px solid var(--ln);
      border-left: 3px solid var(--rust);
      border-radius: 6px;
      padding: 10px 12px;
    }}

    .glossary-term {{
      font-family: var(--font-serif);
      font-size: 14.5px;
      font-weight: 500;
      color: var(--ink);
      margin: 0 0 3px;
    }}

    .glossary-def {{
      margin: 0;
      font-size: 12.8px;
      line-height: 1.45;
      color: var(--mut);
    }}

    @media (max-width: 980px) {{
      .slide-body {{ grid-template-columns: 1fr; }}
      .slide {{ aspect-ratio: auto; padding: 20px; min-height: auto; }}
    }}

    @media print {{
      @page {{
        size: landscape;
        margin: 0.35in;
      }}
      html, body {{
        background: var(--pp) !important;
        -webkit-print-color-adjust: exact !important;
        print-color-adjust: exact !important;
      }}
      .deck-toolbar, .progress-track, .kbd-hint, .glossary-backdrop, .glossary-drawer {{
        display: none !important;
      }}
      .deck-stage {{
        max-width: none;
        margin: 0;
        padding: 0;
      }}
      .slide {{
        display: flex !important;
        aspect-ratio: auto !important;
        background: var(--pp) !important;
        box-shadow: none !important;
        border: 1px solid var(--ln) !important;
        border-radius: 6px !important;
        min-height: 6.9in;
        height: 7.4in;
        padding: 20px 24px 14px !important;
        page-break-after: always;
        break-after: page;
        break-inside: avoid;
      }}
      .slide:last-of-type {{
        page-break-after: auto;
        break-after: auto;
      }}
      .slide-title {{ font-size: 22px; }}
      .slide-thesis {{ font-size: 13.5px; }}
      .slide-bullets li {{ font-size: 12.8px; }}
      .speaker-notes {{ display: none !important; }}
    }}
  </style>
</head>
<body>
  <header class="deck-toolbar" role="banner">
    <div class="brand-group">
      <span class="brand-tag">{html.escape(badge_text)}</span>
      <span>{html.escape(deck_title)}</span>
    </div>

    <nav class="act-nav" aria-label="Section navigation">
      {act_buttons_html}
    </nav>

    <div class="controls-group">
      <button type="button" class="ctrl-btn" id="btn-prev" aria-label="Previous slide">&larr; Prev</button>
      <span class="counter-pill" id="slide-counter">01 / {total:02d}</span>
      <button type="button" class="ctrl-btn" id="btn-next" aria-label="Next slide">Next &rarr;</button>
      <button type="button" class="ctrl-btn" id="btn-notes" aria-pressed="false">Notes (N)</button>
      <button type="button" class="ctrl-btn" id="btn-glossary" aria-pressed="false" aria-controls="glossary-drawer">Glossary (G)</button>
      {sibling_links_html}
      <button type="button" class="ctrl-btn ctrl-btn-primary" id="btn-print">Print / Save as PDF</button>
    </div>
  </header>

  <div class="progress-track" aria-hidden="true">
    <div class="progress-fill" id="progress-fill"></div>
  </div>

  <main class="deck-stage" id="deck-stage">
    {slides_joined}
  </main>

  <div class="glossary-backdrop" id="glossary-backdrop" aria-hidden="true"></div>
  <aside class="glossary-drawer" id="glossary-drawer" role="dialog" aria-modal="true" aria-labelledby="glossary-drawer-title" aria-hidden="true">
    <div class="glossary-drawer-head">
      <div>
        <div class="glossary-drawer-kicker">No AI Background Needed</div>
        <h2 class="glossary-drawer-title" id="glossary-drawer-title">8-Term Plain-English Glossary</h2>
      </div>
      <button type="button" class="glossary-close-btn" id="btn-glossary-close" aria-label="Close glossary">Close (Esc)</button>
    </div>
    <p class="glossary-drawer-intro">Check any term below without leaving the current slide. Press G anytime to open or close this panel.</p>
    <dl class="glossary-list">
      {glossary_items_html}
    </dl>
  </aside>

  <div class="kbd-hint">
    <span class="kbd-pill">Keyboard: <kbd>&larr;</kbd> / <kbd>&rarr;</kbd> navigate &middot; <kbd>N</kbd> speaker notes &middot; <kbd>G</kbd> glossary &middot; <kbd>Home</kbd> / <kbd>End</kbd> first &amp; last slide</span>
    <span class="kbd-pill">Offline-ready self-contained HTML &middot; Print renders 1 widescreen slide per landscape page</span>
  </div>

  <script>
    (function () {{
      var slides = Array.prototype.slice.call(document.querySelectorAll('.slide'));
      var actButtons = Array.prototype.slice.call(document.querySelectorAll('.act-btn'));
      var counter = document.getElementById('slide-counter');
      var progressFill = document.getElementById('progress-fill');
      var btnPrev = document.getElementById('btn-prev');
      var btnNext = document.getElementById('btn-next');
      var btnNotes = document.getElementById('btn-notes');
      var btnGlossary = document.getElementById('btn-glossary');
      var btnGlossaryClose = document.getElementById('btn-glossary-close');
      var glossaryBackdrop = document.getElementById('glossary-backdrop');
      var glossaryDrawer = document.getElementById('glossary-drawer');
      var btnPrint = document.getElementById('btn-print');
      var total = slides.length;
      var current = 0;

      function pad2(n) {{
        return n < 10 ? '0' + n : '' + n;
      }}

      function showSlide(index) {{
        if (index < 0) index = 0;
        if (index >= total) index = total - 1;
        current = index;

        for (var i = 0; i < total; i++) {{
          slides[i].classList.toggle('is-active', i === current);
        }}

        var activeAct = slides[current].getAttribute('data-act');
        for (var j = 0; j < actButtons.length; j++) {{
          actButtons[j].classList.toggle('is-current', actButtons[j].getAttribute('data-act') === activeAct);
        }}

        counter.textContent = pad2(current + 1) + ' / ' + pad2(total);
        progressFill.style.width = (((current + 1) / total) * 100).toFixed(2) + '%';
        btnPrev.disabled = current === 0;
        btnNext.disabled = current === total - 1;
      }}

      function toggleNotes() {{
        var on = document.body.classList.toggle('show-notes');
        btnNotes.classList.toggle('is-toggled', on);
        btnNotes.setAttribute('aria-pressed', on ? 'true' : 'false');
      }}

      function setGlossaryOpen(open) {{
        document.body.classList.toggle('show-glossary', open);
        btnGlossary.classList.toggle('is-toggled', open);
        btnGlossary.setAttribute('aria-pressed', open ? 'true' : 'false');
        glossaryDrawer.setAttribute('aria-hidden', open ? 'false' : 'true');
        glossaryBackdrop.setAttribute('aria-hidden', open ? 'false' : 'true');
      }}

      function toggleGlossary() {{
        setGlossaryOpen(!document.body.classList.contains('show-glossary'));
      }}

      btnPrev.addEventListener('click', function () {{ showSlide(current - 1); }});
      btnNext.addEventListener('click', function () {{ showSlide(current + 1); }});
      btnNotes.addEventListener('click', toggleNotes);
      btnGlossary.addEventListener('click', toggleGlossary);
      btnGlossaryClose.addEventListener('click', function () {{ setGlossaryOpen(false); }});
      glossaryBackdrop.addEventListener('click', function () {{ setGlossaryOpen(false); }});
      btnPrint.addEventListener('click', function () {{ window.print(); }});

      for (var k = 0; k < actButtons.length; k++) {{
        actButtons[k].addEventListener('click', function (ev) {{
          var target = parseInt(ev.currentTarget.getAttribute('data-jump'), 10);
          if (!isNaN(target)) showSlide(target);
        }});
      }}

      document.addEventListener('keydown', function (ev) {{
        if (ev.metaKey || ev.ctrlKey || ev.altKey) return;
        if (ev.key === 'Escape' && document.body.classList.contains('show-glossary')) {{
          ev.preventDefault();
          setGlossaryOpen(false);
          return;
        }}
        if (ev.key === 'g' || ev.key === 'G') {{
          ev.preventDefault();
          toggleGlossary();
          return;
        }}
        if (ev.key === 'ArrowRight' || ev.key === 'PageDown' || ev.key === ' ') {{
          ev.preventDefault();
          showSlide(current + 1);
        }} else if (ev.key === 'ArrowLeft' || ev.key === 'PageUp') {{
          ev.preventDefault();
          showSlide(current - 1);
        }} else if (ev.key === 'Home') {{
          ev.preventDefault();
          showSlide(0);
        }} else if (ev.key === 'End') {{
          ev.preventDefault();
          showSlide(total - 1);
        }} else if (ev.key === 'n' || ev.key === 'N') {{
          ev.preventDefault();
          toggleNotes();
        }}
      }});

      showSlide(0);
    }})();
  </script>
</body>
</html>
"""


# ---------------------------------------------------------------------------
# Whitepaper Markdown Parser & Standalone Coffee-Cream Whitepaper Renderer
# ---------------------------------------------------------------------------

FALLBACK_WHITEPAPER_MD = """# All 9 Engineering Fields of Proof-Carrying Agent Systems

> **Plain-Language Technical Whitepaper** · Agent OS Platform · Verified across 36 zero-GPU Python labs, 47 course briefs, and 67/67 editorial checks.

---

## 1. Executive Thesis: Why Systems Engineering Decides Agent Reliability

Modern AI text models write code, inspect documents, and call software tools in seconds. Yet enterprise teams still block most multi-step agent deployments because independent step errors multiply across chained turns. At 70% single-step reliability, five independent tries give a 99.8% chance of one lucky clip, while completing all five steps in a row drops to 16.8%.

Solving this gap does not come from waiting for a larger model. Six hard limits—Rework & Waiting, No Hard Wall, Bad Grader Score, Missing Facts, Narrow Tries, and Late Signal—persist across every model generation. Agent OS addresses all nine engineering fields with four connected control planes: Safe Execution, Automated Verification, Controlled Learning, and Human Governance.

![Agent OS Four-Plane Architecture](/illustrations/big-picture-4plane-os-25d.jpg)

---

## 2. The Nine Engineering Fields Mapped to Six Hard Limits

Every recurring agent failure traces back to one of nine engineering fields and one of six hard limits.

| Field | Core Problem | Engineering Mechanism | Root Hard Limit | Verified Lab Result |
| --- | --- | --- | --- | --- |
| **F1 · Prompt & Memory** | Changing line 1 forces full turn recomputation | Frozen input tops, tiered logs, hybrid search | Rework & Waiting | 245k → 37.8k words (-84.6%) |
| **F2 · Tools & Isolation** | Shared text streams let hostile input run tools | Locked sandboxes, on-demand manuals, narrow keys | No Hard Wall | 38.0% → 1.5% escapes |
| **F3 · Multi-Agent Control** | Parallel writers overwrite shared files unseen | One writer + many read scouts, two progress lists | Missing Facts | Zero write collisions |
| **F4 · Checks & Graders** | Rubber-stamp checks hide silent bugs | Consecutive-run tests, balanced error scores, isolated boxes | Bad Grader Score | Exposes 78.2% raw trap |
| **F5 · Search & Pivots** | Broken first guesses trap repeated retries | Step-level checks, clearing stuck history, cheap-first gates | Narrow Tries | Breaks 5x retry stalls |
| **F6 · Logs & Model Updates** | Slow tasks idle training machines; text splits drift | Exact word-piece IDs, bounded parallel training queues | Rework & Waiting | 29% → >90% machine use |
| **F7 · Human Review** | Giant diffs exhaust senior engineering reviewers | Small diffs, proof bundles, stakes-based approval rules | Late Signal | Bounded review queues |
| **F8 · Pruning & Serving** | Stale instruction patches slow upgraded models | Delete ~11% obsolete patches on upgrade, split serving | Rework & Waiting | Clean upgrade transfers |
| **F9 · Team Clarity** | Tight turn caps breed unreadable private shorthand | Plain-language contracts, explicit source pinning | Missing Facts | 67/67 editorial pass |

---

## 3. Plane 1: Safe Execution, Context Discipline & Isolation

### Field 1 · Prompt & Memory Economics

When an agent loop changes a single timestamp or tool list at line 1 of the context window, the model must re-read every following word from scratch. Across 12 turns, that mistake costs 245,000 words of repeated math. Freezing static rules at the top and appending new tool outputs at the bottom drops the workload to 37,800 words—an 84.6% reduction in repeated math.

### Field 2 · Tools & Sandbox Isolation

Putting safety instructions in the same text stream as untrusted customer emails or web pages leaves no physical wall between instructions and data. Hostile text escapes prompt-only rules 38.0% of the time. Running every tool command inside a locked sandbox with a narrow outside-the-model key broker cuts escapes to 1.5%.

![Plane 1 Locked Sandbox and Execution Harness](/illustrations/plane1-harness-sandbox-25d.jpg)

### Field 3 · Multi-Agent Coordination

Multiple autonomous writers editing the same repository create silent merge conflicts because neither worker sees the other's in-flight state. Assigning many parallel read-only scouts to gather facts while routing all edits through one serialized writer eliminates collisions.

---

## 4. Plane 2: Automated Verification & Search Discipline

### Field 4 · Checks, Graders & Cheat-Tested Boxes

Asking an agent whether it completed its own task hides broken code and missed billing discrepancies. Even worse, an imbalanced grader that stamps "pass" on everything can show 78.2% raw accuracy while missing every bug. Balanced error scoring and isolated grading boxes catch silent failures, while pairing image inspection with text checks lifts visual verification reliability to 95.0%.

![Plane 2 Automated Verification and Grading](/illustrations/plane2-harbor-evals-25d.jpg)

### Field 5 · Step-Level Search & Clean Pivots

When an agent makes a wrong assumption on step 1 and keeps that failed attempt inside its working context, repeated retries stay anchored to the same mistake. Step-level checkers and clean context resets let the system pivot early instead of burning budget on doomed retries.

---

## 5. Plane 3: Safe Learning, Exact-ID History & Patch Pruning

### Field 6 · Exact-ID Logs & Parallel Training Queues

Re-splitting plain text back into word pieces during offline training introduces subtle boundary mismatches between what the agent generated and what the training loop grades. Logging exact integer word-piece IDs removes that mismatch. Overlapping practice runs through a bounded background queue lifts worker machine utilization from 29% to above 90%.

![Plane 3 Controlled Learning Flywheel](/illustrations/plane3-scottyrl-flywheel-25d.jpg)

### Field 8 · Pruning Obsolete Patches on Model Upgrades

Teams often pile workarounds onto weaker models. When a stronger model releases, roughly 11% of legacy instruction patches actively hurt reliability or waste context budget. Systematic upgrade audits delete obsolete patches while keeping durable verification tests intact.

---

## 6. Plane 4: Human Governance, Team Clarity & Commercial Horizon

### Field 7 · Small Proof-Carrying Diffs & Approval Budgets

Generating ten times more code does not speed up delivery if human reviewers face giant, unverified changes. Agent OS pairs small diffs with automated test outputs, SHA-256 source spans, and stakes-based approval rules so senior engineers stay in control.

### Field 9 · Team Clarity & Zero Understanding Debt

Enforcing plain-language specifications and banning unanchored shorthand keeps engineering, security, and operations teams aligned on what an agent is allowed to do.

![Plane 4 Human Control and Governance](/illustrations/plane4-human-trust-25d.jpg)

---

## 7. Next 3–5 Years & Commercial Adoption Path

Over 2026–2027, engineering teams consolidate brittle prompt scripts into sandboxed, verified loops. By 2028–2030, proof-carrying execution becomes the standard compliance floor for automated finance operations, software factories, and regulated research. Organizations start safely in read-only mode across VaultOps, ForgeProof, CiteDesk, and ScottyStudio, then graduate to hard-capped writes only after replayable audit sign-off.
"""


def slugify(text: str) -> str:
    cleaned = re.sub(r"`([^`]+)`", r"\1", text)
    cleaned = re.sub(r"\*\*([^*]+)\*\*", r"\1", cleaned)
    cleaned = re.sub(r"\*([^*]+)\*", r"\1", cleaned)
    cleaned = re.sub(r"[^a-zA-Z0-9]+", "-", cleaned.strip().lower()).strip("-")
    return cleaned or "section"


def render_inline_markdown(text: str) -> str:
    tokens: list[str] = []

    def _stash(fragment: str) -> str:
        idx = len(tokens)
        tokens.append(fragment)
        return f"\x00TOK{idx}\x00"

    work = re.sub(
        r"`([^`]+)`",
        lambda m: _stash(f"<code>{html.escape(m.group(1))}</code>"),
        text,
    )
    work = re.sub(
        r"!\[([^\]]*)\]\(([^)]+)\)",
        lambda m: _stash(
            f'<img src="{html.escape(resolve_image_src(m.group(2)))}" alt="{html.escape(m.group(1))}">'
        ),
        work,
    )
    work = re.sub(
        r"\[([^\]]+)\]\(([^)]+)\)",
        lambda m: _stash(
            f'<a href="{html.escape(m.group(2))}">{html.escape(m.group(1))}</a>'
        ),
        work,
    )
    work = html.escape(work)
    work = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", work)
    work = re.sub(r"(?<!\*)\*([^*]+)\*(?!\*)", r"<em>\1</em>", work)

    for idx, fragment in enumerate(tokens):
        work = work.replace(f"\x00TOK{idx}\x00", fragment)
    return work


def parse_markdown_to_html(md_text: str) -> tuple[str, list[dict[str, Any]], str]:
    lines = md_text.splitlines()
    n = len(lines)
    i = 0
    html_parts: list[str] = []
    toc: list[dict[str, Any]] = []
    used_slugs: dict[str, int] = {}
    doc_title = "All 9 Engineering Fields of Proof-Carrying Agent Systems"

    def _unique_slug(raw: str) -> str:
        base = slugify(raw)
        count = used_slugs.get(base, 0)
        used_slugs[base] = count + 1
        return base if count == 0 else f"{base}-{count + 1}"

    def _is_table_sep(line: str) -> bool:
        stripped = line.strip()
        if "|" not in stripped:
            return False
        cells = [c.strip() for c in stripped.strip("|").split("|")]
        return bool(cells) and all(bool(re.fullmatch(r":?-{3,}:?", c)) for c in cells)

    def _split_table_row(line: str) -> list[str]:
        return [c.strip() for c in line.strip().strip("|").split("|")]

    while i < n:
        line = lines[i]
        stripped = line.strip()

        if not stripped:
            i += 1
            continue

        if re.fullmatch(r"-{3,}|\*{3,}|_{3,}", stripped):
            html_parts.append('<hr class="section-rule">')
            i += 1
            continue

        fence_match = re.match(r"^```([a-zA-Z0-9_-]*)\s*$", stripped)
        if fence_match:
            lang = fence_match.group(1)
            code_lines: list[str] = []
            i += 1
            while i < n and not lines[i].strip().startswith("```"):
                code_lines.append(lines[i])
                i += 1
            if i < n:
                i += 1
            lang_attr = f' class="language-{html.escape(lang)}"' if lang else ""
            html_parts.append(
                f'<pre class="code-block"><code{lang_attr}>{html.escape(chr(10).join(code_lines))}</code></pre>'
            )
            continue

        heading_match = re.match(r"^(#{1,4})\s+(.+)$", stripped)
        if heading_match:
            level = len(heading_match.group(1))
            raw_heading = heading_match.group(2).strip()
            if level == 1:
                doc_title = raw_heading
                i += 1
                continue
            slug = _unique_slug(raw_heading)
            plain_label = re.sub(r"[`*]", "", raw_heading)
            if level in (2, 3):
                toc.append({"level": level, "id": slug, "label": plain_label})
            html_parts.append(
                f'<h{level} id="{slug}" class="wp-h{level}">{render_inline_markdown(raw_heading)}</h{level}>'
            )
            i += 1
            continue

        img_match = re.fullmatch(r"!\[([^\]]*)\]\(([^)]+)\)", stripped)
        if img_match:
            alt = html.escape(img_match.group(1))
            src = html.escape(resolve_image_src(img_match.group(2)))
            html_parts.append(
                f'<figure class="wp-figure">'
                f'<img src="{src}" alt="{alt}">'
                f"<figcaption>{alt}</figcaption>"
                f"</figure>"
            )
            i += 1
            continue

        if stripped.startswith(">"):
            quote_lines: list[str] = []
            while i < n and lines[i].strip().startswith(">"):
                quote_lines.append(re.sub(r"^>\s?", "", lines[i].strip()))
                i += 1
            html_parts.append(
                f'<blockquote class="wp-quote"><p>{render_inline_markdown(" ".join(quote_lines))}</p></blockquote>'
            )
            continue

        if "|" in stripped and (i + 1 < n) and _is_table_sep(lines[i + 1]):
            headers = _split_table_row(lines[i])
            i += 2
            rows: list[list[str]] = []
            while i < n and lines[i].strip() and "|" in lines[i]:
                rows.append(_split_table_row(lines[i]))
                i += 1
            th_html = "".join(f"<th>{render_inline_markdown(h)}</th>" for h in headers)
            tr_parts: list[str] = []
            for row in rows:
                padded = row + [""] * max(0, len(headers) - len(row))
                tds = "".join(
                    f"<td>{render_inline_markdown(c)}</td>" for c in padded[: len(headers)]
                )
                tr_parts.append(f"<tr>{tds}</tr>")
            html_parts.append(
                '<div class="table-wrap"><table class="wp-table">'
                f"<thead><tr>{th_html}</tr></thead>"
                f'<tbody>{"".join(tr_parts)}</tbody>'
                "</table></div>"
            )
            continue

        if re.match(r"^\d+\.\s+", line):
            ol_items: list[str] = []
            while i < n and re.match(r"^\d+\.\s+", lines[i]):
                item_text = re.sub(r"^\d+\.\s+", "", lines[i]).strip()
                i += 1
                ol_items.append(f"<li>{render_inline_markdown(item_text)}</li>")
            html_parts.append(f'<ol class="wp-ol">{"".join(ol_items)}</ol>')
            continue

        if re.match(r"^[-*]\s+", line):
            ul_items: list[str] = []
            while i < n and re.match(r"^[-*]\s+", lines[i]):
                item_text = re.sub(r"^[-*]\s+", "", lines[i]).strip()
                i += 1
                ul_items.append(f"<li>{render_inline_markdown(item_text)}</li>")
            html_parts.append(f'<ul class="wp-ul">{"".join(ul_items)}</ul>')
            continue

        para_lines: list[str] = []
        while i < n:
            cur = lines[i]
            cur_s = cur.strip()
            if (
                not cur_s
                or cur_s.startswith("#")
                or cur_s.startswith(">")
                or cur_s.startswith("```")
                or re.fullmatch(r"-{3,}|\*{3,}|_{3,}", cur_s)
                or re.fullmatch(r"!\[([^\]]*)\]\(([^)]+)\)", cur_s)
                or re.match(r"^[-*]\s+", cur)
                or re.match(r"^\d+\.\s+", cur)
                or ("|" in cur_s and (i + 1 < n) and _is_table_sep(lines[i + 1]))
            ):
                break
            para_lines.append(cur_s)
            i += 1
        html_parts.append(
            f'<p class="wp-p">{render_inline_markdown(" ".join(para_lines))}</p>'
        )

    return "\n".join(html_parts), toc, doc_title


def _make_wp_figure(
    filename: str,
    alt: str,
    caption: str,
    *,
    extra_class: str = "",
    focal_metric: str = "",
    focal_label: str = "",
) -> str:
    uri = embed_illustration_b64(filename)
    cls = f"wp-figure {extra_class}".strip()
    metric_html = ""
    if focal_metric:
        metric_html = (
            '<div class="wp-figure-callout">'
            f'<span class="wp-focal-num">{html.escape(focal_metric)}</span>'
            f'<span class="wp-focal-label">{html.escape(focal_label)}</span>'
            "</div>"
        )
    return (
        f'<figure class="{cls}">'
        f'<img src="{uri}" alt="{html.escape(alt)}">'
        f"{metric_html}"
        f"<figcaption>{html.escape(caption)}</figcaption>"
        "</figure>\n"
    )


def _wp_field_icon_svg(field_num: int) -> str:
    """Return a crisp 24x24 Sense-to-Silicon editorial SVG icon for Fields 01-09."""
    icons: dict[int, str] = {
        1: (
            '<rect x="4" y="3" width="16" height="5" rx="1.5" fill="#211a16"/>'
            '<rect x="4" y="10" width="16" height="4" rx="1.2" fill="#ece4d5" stroke="#211a16" stroke-width="1.4"/>'
            '<rect x="4" y="16" width="12" height="4" rx="1.2" fill="#ece4d5" stroke="#211a16" stroke-width="1.4"/>'
            '<circle cx="19" cy="18" r="1.8" fill="#9b4019"/>'
        ),
        2: (
            '<path d="M12 3 L19 6 V11.5 C19 16 16 19.3 12 21 C8 19.3 5 16 5 11.5 V6 Z" fill="#ece4d5" stroke="#211a16" stroke-width="1.5" stroke-linejoin="round"/>'
            '<rect x="9.2" y="10.8" width="5.6" height="4.8" rx="1" fill="#211a16"/>'
            '<path d="M10.4 10.8 V9.3 A1.6 1.6 0 0 1 13.6 9.3 V10.8" fill="none" stroke="#211a16" stroke-width="1.4"/>'
            '<circle cx="12" cy="13.2" r="0.9" fill="#9b4019"/>'
        ),
        3: (
            '<circle cx="5.5" cy="6.5" r="2.3" fill="#ece4d5" stroke="#211a16" stroke-width="1.4"/>'
            '<circle cx="5.5" cy="12" r="2.3" fill="#ece4d5" stroke="#211a16" stroke-width="1.4"/>'
            '<circle cx="5.5" cy="17.5" r="2.3" fill="#ece4d5" stroke="#211a16" stroke-width="1.4"/>'
            '<path d="M8 6.5 L14.5 11 M8 12 L14.5 12 M8 17.5 L14.5 13" stroke="#54493f" stroke-width="1.3"/>'
            '<rect x="14.8" y="8.5" width="6.2" height="7" rx="1.5" fill="#211a16"/>'
            '<circle cx="17.9" cy="12" r="1.3" fill="#9b4019"/>'
        ),
        4: (
            '<line x1="12" y1="4" x2="12" y2="19" stroke="#211a16" stroke-width="1.5"/>'
            '<line x1="5" y1="8" x2="19" y2="8" stroke="#211a16" stroke-width="1.5"/>'
            '<path d="M5 8 L3.2 13.5 H6.8 Z M19 8 L17.2 13.5 H20.8 Z" fill="#ece4d5" stroke="#211a16" stroke-width="1.2" stroke-linejoin="round"/>'
            '<line x1="8" y1="19" x2="16" y2="19" stroke="#211a16" stroke-width="1.6" stroke-linecap="round"/>'
            '<circle cx="12" cy="8" r="1.6" fill="#9b4019"/>'
        ),
        5: (
            '<circle cx="5" cy="12" r="2.2" fill="#211a16"/>'
            '<path d="M7.2 12 H11.5 L15.5 7 H19" fill="none" stroke="#211a16" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"/>'
            '<path d="M11.5 12 L15.5 17 H19" fill="none" stroke="#54493f" stroke-width="1.4" stroke-dasharray="2 2" stroke-linecap="round"/>'
            '<circle cx="19" cy="7" r="2" fill="#9b4019"/>'
            '<path d="M17.5 15.5 L20.5 18.5 M20.5 15.5 L17.5 18.5" stroke="#54493f" stroke-width="1.3" stroke-linecap="round"/>'
        ),
        6: (
            '<path d="M18.5 10.5 A6.8 6.8 0 0 0 6.5 7.5" fill="none" stroke="#211a16" stroke-width="1.6" stroke-linecap="round"/>'
            '<polyline points="6.2,4.5 6.2,8 9.7,8" fill="none" stroke="#211a16" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"/>'
            '<path d="M5.5 13.5 A6.8 6.8 0 0 0 17.5 16.5" fill="none" stroke="#211a16" stroke-width="1.6" stroke-linecap="round"/>'
            '<polyline points="17.8,19.5 17.8,16 14.3,16" fill="none" stroke="#211a16" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"/>'
            '<circle cx="12" cy="12" r="2.1" fill="#9b4019"/>'
        ),
        7: (
            '<rect x="4" y="4" width="16" height="16" rx="2.5" fill="#ece4d5" stroke="#211a16" stroke-width="1.5"/>'
            '<line x1="7.5" y1="8.5" x2="14.5" y2="8.5" stroke="#54493f" stroke-width="1.4" stroke-linecap="round"/>'
            '<line x1="7.5" y1="12" x2="12" y2="12" stroke="#54493f" stroke-width="1.4" stroke-linecap="round"/>'
            '<polyline points="12.5,14.8 14.6,16.8 18.2,12.4" fill="none" stroke="#9b4019" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/>'
        ),
        8: (
            '<rect x="6.5" y="6.5" width="11" height="11" rx="2" fill="#ece4d5" stroke="#211a16" stroke-width="1.5"/>'
            '<rect x="9.5" y="9.5" width="5" height="5" rx="0.8" fill="#211a16"/>'
            '<path d="M9.5 3.5 V6.5 M14.5 3.5 V6.5 M9.5 17.5 V20.5 M14.5 17.5 V20.5 M3.5 9.5 H6.5 M3.5 14.5 H6.5 M17.5 9.5 H20.5 M17.5 14.5 H20.5" stroke="#54493f" stroke-width="1.4" stroke-linecap="round"/>'
            '<circle cx="12" cy="12" r="1.1" fill="#9b4019"/>'
        ),
        9: (
            '<path d="M4 6.2 C7 5 9.8 5.2 12 6.8 C14.2 5.2 17 5 20 6.2 V18.5 C17 17.4 14.2 17.6 12 19 C9.8 17.6 7 17.4 4 18.5 Z" fill="#ece4d5" stroke="#211a16" stroke-width="1.5" stroke-linejoin="round"/>'
            '<line x1="12" y1="6.8" x2="12" y2="19" stroke="#211a16" stroke-width="1.4"/>'
            '<line x1="6.5" y1="10" x2="9.8" y2="10" stroke="#54493f" stroke-width="1.3" stroke-linecap="round"/>'
            '<line x1="14.2" y1="10" x2="17.5" y2="10" stroke="#54493f" stroke-width="1.3" stroke-linecap="round"/>'
            '<circle cx="15.8" cy="13.8" r="1.5" fill="#9b4019"/>'
        ),
    }
    inner = icons.get(field_num, icons[1])
    return (
        f'<span class="wp-field-icon" aria-hidden="true">'
        f'<svg viewBox="0 0 24 24" width="22" height="22" focusable="false">{inner}</svg>'
        "</span>"
    )


def _svg_wp_field01_rework_savings() -> str:
    """Chapter 1 inline SVG data graph: 12-turn rework savings (245k vs 37.8k = 84.6% saved)."""
    return """
    <figure class="wp-figure wp-data-figure">
      <div class="visual-card">
        <div class="visual-card-head">
          <span class="visual-caption">12-Turn Repeated Math Comparison</span>
          <span class="visual-focal-pill">84.6% saved</span>
        </div>
        <svg viewBox="0 0 640 226" class="deck-svg" font-family="'Inter Tight', system-ui, sans-serif" role="img" aria-label="Bar chart comparing 245,000 recomputed word pieces when line 1 changes each turn against 37,800 word pieces with a frozen top, saving 84.6 percent">
          <rect x="0" y="0" width="640" height="226" rx="6" fill="#fbf8f2" stroke="#dccfba" stroke-width="1"/>

          <text x="24" y="28" font-family="'Fraunces', Georgia, serif" font-size="13" font-weight="400" fill="#211a16">Recomputed Word Pieces Across a 12-Turn Agent Session</text>
          <text x="616" y="28" text-anchor="end" font-family="'JetBrains Mono', monospace" font-size="10" fill="#54493f">Lower is faster and cheaper</text>

          <!-- Bar 1: Unfrozen -->
          <text x="24" y="68" font-size="11" font-weight="500" fill="#211a16">Changing line 1 each turn</text>
          <text x="24" y="84" font-size="9.6" fill="#54493f">Live clock or counter at top</text>
          <rect x="212" y="54" width="280" height="28" rx="4" fill="#ece4d5"/>
          <rect x="212" y="54" width="280" height="28" rx="4" fill="#54493f"/>
          <text x="504" y="72" font-family="'JetBrains Mono', monospace" font-size="11" font-weight="500" fill="#211a16">245.0k word pieces</text>

          <!-- Bar 2: Frozen -->
          <text x="24" y="128" font-size="11" font-weight="500" fill="#211a16">Frozen fixed rules at top</text>
          <text x="24" y="144" font-size="9.6" fill="#54493f">Appends new outputs at bottom</text>
          <rect x="212" y="114" width="280" height="28" rx="4" fill="#ece4d5"/>
          <rect x="212" y="114" width="43" height="28" rx="4" fill="#3a2e26"/>
          <text x="266" y="132" font-family="'JetBrains Mono', monospace" font-size="11" font-weight="500" fill="#211a16">37.8k word pieces</text>
          <text x="392" y="132" font-family="'JetBrains Mono', monospace" font-size="11" font-weight="500" fill="#9b4019">(84.6% saved · 6.5x less)</text>

          <!-- Axis ticks -->
          <line x1="212" y1="158" x2="492" y2="158" stroke="#dccfba" stroke-width="1"/>
          <text x="212" y="172" font-family="'JetBrains Mono', monospace" font-size="9.4" fill="#54493f">0</text>
          <text x="352" y="172" text-anchor="middle" font-family="'JetBrains Mono', monospace" font-size="9.4" fill="#54493f">122.5k</text>
          <text x="492" y="172" text-anchor="end" font-family="'JetBrains Mono', monospace" font-size="9.4" fill="#54493f">245.0k</text>

          <!-- Footer strip -->
          <rect x="24" y="186" width="592" height="26" rx="4" fill="#f4ede1" stroke="#dccfba"/>
          <text x="320" y="203" text-anchor="middle" font-size="10" font-weight="500" fill="#54493f">Keeping opening rules byte-identical preserves saved turn math instead of redoing every prior turn.</text>
        </svg>
      </div>
      <figcaption>Deterministic turn-rework math: 245.0k recomputed word pieces vs. 37.8k with frozen opening rules.</figcaption>
    </figure>
    """


def _svg_wp_field02_escape_drop() -> str:
    """Chapter 2 inline SVG data graph: Hidden-command escape rate drop (38.0% -> 1.5%)."""
    return """
    <figure class="wp-figure wp-data-figure">
      <div class="visual-card">
        <div class="visual-card-head">
          <span class="visual-caption">Hidden-Command Escape Rate</span>
          <span class="visual-focal-pill">38.0% → 1.5%</span>
        </div>
        <svg viewBox="0 0 640 226" class="deck-svg" font-family="'Inter Tight', system-ui, sans-serif" role="img" aria-label="Bar chart showing hidden-command escape rate dropping from 38.0 percent with text-only rules to 1.5 percent with outside locked isolation">
          <rect x="0" y="0" width="640" height="226" rx="6" fill="#fbf8f2" stroke="#dccfba" stroke-width="1"/>

          <text x="24" y="28" font-family="'Fraunces', Georgia, serif" font-size="13" font-weight="400" fill="#211a16">Share of Hidden-Text Attacks That Escape Control</text>
          <text x="616" y="28" text-anchor="end" font-family="'JetBrains Mono', monospace" font-size="10" fill="#54493f">Scale: 0% to 50% escape rate</text>

          <!-- Bar 1: Text-only rules -->
          <text x="24" y="68" font-size="11" font-weight="500" fill="#211a16">Text-only prompt rules</text>
          <text x="24" y="84" font-size="9.6" fill="#54493f">Rules share stream with web text</text>
          <rect x="212" y="54" width="280" height="28" rx="4" fill="#ece4d5"/>
          <rect x="212" y="54" width="213" height="28" rx="4" fill="#54493f"/>
          <text x="436" y="72" font-family="'JetBrains Mono', monospace" font-size="11" font-weight="500" fill="#211a16">38.0% escaped</text>

          <!-- Bar 2: Outside sandbox -->
          <text x="24" y="128" font-size="11" font-weight="500" fill="#211a16">Outside locked sandbox</text>
          <text x="24" y="144" font-size="9.6" fill="#54493f">Keys held outside by gatekeeper</text>
          <rect x="212" y="114" width="280" height="28" rx="4" fill="#ece4d5"/>
          <rect x="212" y="114" width="9" height="28" rx="3" fill="#3a2e26"/>
          <text x="232" y="132" font-family="'JetBrains Mono', monospace" font-size="11" font-weight="500" fill="#9b4019">1.5% escaped</text>
          <text x="332" y="132" font-size="10.8" font-weight="500" fill="#54493f">(96% drop in escapes)</text>

          <!-- Axis ticks -->
          <line x1="212" y1="158" x2="492" y2="158" stroke="#dccfba" stroke-width="1"/>
          <text x="212" y="172" font-family="'JetBrains Mono', monospace" font-size="9.4" fill="#54493f">0%</text>
          <text x="352" y="172" text-anchor="middle" font-family="'JetBrains Mono', monospace" font-size="9.4" fill="#54493f">25%</text>
          <text x="492" y="172" text-anchor="end" font-family="'JetBrains Mono', monospace" font-size="9.4" fill="#54493f">50%</text>

          <!-- Footer strip -->
          <rect x="24" y="186" width="592" height="26" rx="4" fill="#f4ede1" stroke="#dccfba"/>
          <text x="320" y="203" text-anchor="middle" font-size="10" font-weight="500" fill="#54493f">Enforcing file, network, and key limits outside the model stream blocks attacks that written rules miss.</text>
        </svg>
      </div>
      <figcaption>Security boundary test: 38.0% escape rate with text-only rules vs. 1.5% with outside sandbox isolation.</figcaption>
    </figure>
    """


def _svg_wp_field04_grader_audit() -> str:
    """Chapter 4 inline SVG data graph: Raw accuracy vs balanced grader score (78.2% vs 0.000)."""
    return """
    <figure class="wp-figure wp-data-figure">
      <div class="visual-card">
        <div class="visual-card-head">
          <span class="visual-caption">Raw Pass Score vs. Balanced Grader Check</span>
          <span class="visual-focal-pill">78.2% vs. 0.000</span>
        </div>
        <svg viewBox="0 0 640 226" class="deck-svg" font-family="'Inter Tight', system-ui, sans-serif" role="img" aria-label="Comparison showing a rubber-stamp grader reports 78.2 percent raw accuracy while scoring 0.000 on balanced error checking">
          <rect x="0" y="0" width="640" height="226" rx="6" fill="#fbf8f2" stroke="#dccfba" stroke-width="1"/>

          <text x="24" y="28" font-family="'Fraunces', Georgia, serif" font-size="13" font-weight="400" fill="#211a16">Why Plain Pass Accuracy Hides a Rubber-Stamp Grader</text>
          <text x="616" y="28" text-anchor="end" font-family="'JetBrains Mono', monospace" font-size="10" fill="#54493f">Same always-pass grader</text>

          <!-- Bar 1: Raw accuracy -->
          <text x="24" y="68" font-size="11" font-weight="500" fill="#211a16">Raw pass accuracy</text>
          <text x="24" y="84" font-size="9.6" fill="#54493f">Counts easy passes, hides fakes</text>
          <rect x="224" y="54" width="276" height="28" rx="4" fill="#ece4d5"/>
          <rect x="224" y="54" width="216" height="28" rx="4" fill="#54493f"/>
          <text x="452" y="72" font-family="'JetBrains Mono', monospace" font-size="11" font-weight="500" fill="#211a16">78.2% raw score</text>

          <!-- Bar 2: Balanced error score -->
          <text x="24" y="128" font-size="11" font-weight="500" fill="#211a16">Balanced error score</text>
          <text x="24" y="144" font-size="9.6" fill="#54493f">Tests both real passes and fakes</text>
          <rect x="224" y="114" width="276" height="28" rx="4" fill="#ece4d5"/>
          <rect x="224" y="114" width="5" height="28" rx="2.5" fill="#9b4019"/>
          <text x="240" y="132" font-family="'JetBrains Mono', monospace" font-size="11" font-weight="500" fill="#9b4019">0.000 true skill</text>
          <text x="356" y="132" font-size="10.6" font-weight="500" fill="#54493f">(zero ability to catch fakes)</text>

          <!-- Axis ticks -->
          <line x1="224" y1="158" x2="500" y2="158" stroke="#dccfba" stroke-width="1"/>
          <text x="224" y="172" font-family="'JetBrains Mono', monospace" font-size="9.4" fill="#54493f">0.000</text>
          <text x="362" y="172" text-anchor="middle" font-family="'JetBrains Mono', monospace" font-size="9.4" fill="#54493f">0.500</text>
          <text x="500" y="172" text-anchor="end" font-family="'JetBrains Mono', monospace" font-size="9.4" fill="#54493f">1.000 (100%)</text>

          <!-- Footer strip -->
          <rect x="24" y="186" width="592" height="26" rx="4" fill="#f4ede1" stroke="#dccfba"/>
          <text x="320" y="203" text-anchor="middle" font-size="10" font-weight="500" fill="#54493f">Auditing graders on planted fakes exposes blind spots before teams ship broken checks.</text>
        </svg>
      </div>
      <figcaption>Balanced grader audit: 78.2% raw pass accuracy vs. 0.000 balanced error score on an always-pass grader.</figcaption>
    </figure>
    """


def _svg_wp_field06_training_speedup() -> str:
    """Chapter 6 inline SVG data graph: Training speedup 7.15x and chip use >90%."""
    return """
    <figure class="wp-figure wp-data-figure">
      <div class="visual-card">
        <div class="visual-card-head">
          <span class="visual-caption">Shared-Turn Speedup &amp; Active Chip Use</span>
          <span class="visual-focal-pill">7.15× speedup · &gt;90% chip use</span>
        </div>
        <svg viewBox="0 0 640 278" class="deck-svg" font-family="'Inter Tight', system-ui, sans-serif" role="img" aria-label="Two-panel chart showing merging shared turns cuts training work by 7.15 times and bounded parallel queues lift chip use from 29 percent to over 90 percent">
          <rect x="0" y="0" width="640" height="278" rx="6" fill="#fbf8f2" stroke="#dccfba" stroke-width="1"/>

          <!-- Top panel: Training work -->
          <text x="24" y="26" font-family="'Fraunces', Georgia, serif" font-size="12.5" font-weight="400" fill="#211a16">1. Repeated Training Work Across Multi-Turn Runs</text>

          <text x="24" y="56" font-size="10.6" font-weight="500" fill="#54493f">Re-encoding every turn</text>
          <rect x="212" y="42" width="280" height="22" rx="4" fill="#ece4d5"/>
          <rect x="212" y="42" width="280" height="22" rx="4" fill="#54493f"/>
          <text x="504" y="57" font-family="'JetBrains Mono', monospace" font-size="10.5" font-weight="500" fill="#211a16">7.15x baseline work</text>

          <text x="24" y="90" font-size="10.6" font-weight="500" fill="#211a16">Merged exact-ID turns</text>
          <rect x="212" y="76" width="280" height="22" rx="4" fill="#ece4d5"/>
          <rect x="212" y="76" width="39" height="22" rx="4" fill="#3a2e26"/>
          <text x="262" y="91" font-family="'JetBrains Mono', monospace" font-size="10.5" font-weight="500" fill="#211a16">1.00x work</text>
          <text x="342" y="91" font-family="'JetBrains Mono', monospace" font-size="10.5" font-weight="500" fill="#9b4019">(7.15x faster)</text>

          <!-- Divider -->
          <line x1="24" y1="116" x2="616" y2="116" stroke="#dccfba" stroke-width="1"/>

          <!-- Bottom panel: Chip use -->
          <text x="24" y="142" font-family="'Fraunces', Georgia, serif" font-size="12.5" font-weight="400" fill="#211a16">2. Active Training Chip Use (Rollouts vs. Weight Updates)</text>

          <text x="24" y="172" font-size="10.6" font-weight="500" fill="#54493f">Lock-step waiting</text>
          <rect x="212" y="158" width="280" height="22" rx="4" fill="#ece4d5"/>
          <rect x="212" y="158" width="81" height="22" rx="4" fill="#8f7d69"/>
          <text x="304" y="173" font-family="'JetBrains Mono', monospace" font-size="10.5" font-weight="500" fill="#54493f">29% active (~70% idle)</text>

          <text x="24" y="206" font-size="10.6" font-weight="500" fill="#211a16">Bounded parallel queue</text>
          <rect x="212" y="192" width="280" height="22" rx="4" fill="#ece4d5"/>
          <rect x="212" y="192" width="258" height="22" rx="4" fill="#3a2e26"/>
          <text x="480" y="207" font-family="'JetBrains Mono', monospace" font-size="10.8" font-weight="500" fill="#9b4019">&gt;90% active</text>

          <!-- Footer strip -->
          <rect x="24" y="234" width="592" height="28" rx="4" fill="#f4ede1" stroke="#dccfba"/>
          <text x="320" y="252" text-anchor="middle" font-size="10" font-weight="500" fill="#54493f">Exact word-piece records merge shared turns while bounded queues keep training chips working.</text>
        </svg>
      </div>
      <figcaption>Training throughput: 7.15× speedup from merged shared turns and &gt;90% active chip use via bounded queues.</figcaption>
    </figure>
    """


def _svg_wp_field08_hardware_silicon() -> str:
    """Chapter 8 inline SVG architecture diagram: Sense-to-Silicon AI hardware prefill vs decode split."""
    return f"""
    <figure class="wp-figure wp-data-figure">
      <div class="visual-card">
        <div class="visual-card-head">
          <span class="visual-caption">AI Hardware Architecture · Silicon Bottleneck Split</span>
          <span class="visual-focal-pill">Prefill Compute vs. Decode Memory</span>
        </div>
        {svg_s2s_ai_hardware_silicon_diagram()}
      </div>
      <figcaption class="wp-serif-caption"><em>Hardware regime split: prompt reading stresses chip math units (cut 84.6% by frozen prefix reuse), while token writing saturates high-bandwidth memory pipes.</em></figcaption>
    </figure>
    """


WP_FIELD_VISUALS: tuple[dict[str, Any], ...] = (
    {
        "num": 1,
        "heading_match": "Keeping Track of Long Conversations Without Going Broke",
        "image": "field-memory-context-25d.jpg",
        "alt": "Illustration showing frozen opening prompt rules, tiered tool pointers, and hybrid search",
        "caption": "Frozen opening rules, pointer-backed tool logs, and authority-ranked hybrid search.",
        "focal_metric": "84.6% less rework",
        "focal_label": "245k → 37.8k word pieces · 30.3% → 90.0% multi-step search hit rate",
        "data_svg": _svg_wp_field01_rework_savings,
    },
    {
        "num": 2,
        "heading_match": "Running Tools Safely Without Handing Over the Keys",
        "image": "field-security-walls-25d.jpg",
        "alt": "Illustration showing throwaway locked sandboxes, external key gatekeepers, and exit checks",
        "caption": "On-demand tool manuals, throwaway locked sandboxes, and outside key gatekeepers.",
        "focal_metric": "38.0% → 1.5%",
        "focal_label": "Hidden-command escape rate with outside isolation · 89.6% smaller tool input",
        "data_svg": _svg_wp_field02_escape_drop,
    },
    {
        "num": 3,
        "heading_match": "Splitting Work Across Helpers Without Collisions",
        "image": "field-multiagent-control-25d.jpg",
        "alt": "Illustration showing many read-only scout agents feeding one single writer with a stall counter",
        "caption": "Many read-only scouts feeding one single writer with separate goal and progress lists.",
        "focal_metric": "15× token burn",
        "focal_label": "Avoided when replacing free-form multi-agent chat with single-writer locks",
        "data_svg": None,
    },
    {
        "num": 4,
        "heading_match": "Grading Work Honestly Instead of Rubber-Stamping",
        "image": "plane2-harbor-evals-25d.jpg",
        "alt": "Illustration showing locked post-run test cages and balanced grader audits",
        "caption": "Consecutive-run release gates, balanced grader audits, and locked private test cages.",
        "focal_metric": "78.2% vs. 0.000",
        "focal_label": "Raw pass accuracy vs. balanced error score on a rubber-stamp grader",
        "data_svg": _svg_wp_field04_grader_audit,
    },
    {
        "num": 5,
        "heading_match": "Breaking Out of Stuck Loops",
        "image": "field-search-compute-25d.jpg",
        "alt": "Illustration showing step checks, fresh-context pivots, and cheap-to-expensive stage gates",
        "caption": "Early step checks, fresh-context pivots, and cheap-to-expensive stage gates.",
        "focal_metric": "5:1 rerun trap",
        "focal_label": "Broken by clearing anchored guesses and enforcing ordered cheap stage gates",
        "data_svg": None,
    },
    {
        "num": 6,
        "heading_match": "Learning From Past Runs Without Breaking What Works",
        "image": "plane3-scottyrl-flywheel-25d.jpg",
        "alt": "Illustration showing failure-trace editing, exact word-piece ID logging, and parallel training queues",
        "caption": "Failure-trace editing, exact word-piece ID logging, and parallel training queues.",
        "focal_metric": "7.15× speedup",
        "focal_label": "Shared-turn merge gain · >90% active chip use vs. 29% lock-step waiting",
        "data_svg": _svg_wp_field06_training_speedup,
    },
    {
        "num": 7,
        "heading_match": "Keeping Humans in Charge When Software Moves Fast",
        "image": "plane4-human-trust-25d.jpg",
        "alt": "Illustration showing small proof-carrying review diffs, stakes routing, and replayable history",
        "caption": "Small proof-carrying review diffs, stakes-based approval rules, and time-travel replay.",
        "focal_metric": "31 queued diffs/day",
        "focal_label": "Review backlog avoided by shipping small scoped diffs with compact proof packets",
        "data_svg": None,
    },
    {
        "num": 8,
        "heading_match": "Knowing What to Keep and What to Delete",
        "image": "landscape-compounding-moat-25d.jpg",
        "alt": "Illustration showing automated patch pruning on upgrades and split prompt-reading vs writing pools",
        "caption": "Automated patch pruning on model upgrades, split read/write pools, and chip cost envelopes.",
        "focal_metric": "11% wasted overhead",
        "focal_label": "Removed by deleting old model workarounds on every upgrade cycle",
        "data_svg": _svg_wp_field08_hardware_silicon,
    },
    {
        "num": 9,
        "heading_match": "Earning Trust Through Clear Handoffs",
        "image": "landscape-2030-horizon-25d.jpg",
        "alt": "Illustration showing predictable abstention, merge-time understanding checks, and readable handoffs",
        "caption": "Predictable reliability, merge-time understanding checks, and readable team handoffs.",
        "focal_metric": "62.3% → 95.0%",
        "focal_label": "Browser click reliability with visual + page-structure cues under layout shifts",
        "data_svg": None,
    },
)


def _inject_field_visual_anchors(body_html: str) -> str:
    """Inject editorial SVG icons, 1-to-1 2.5D illustrations, and 5 inline SVG data/architecture diagrams into all 9 chapters."""
    overview_fig = _make_wp_figure(
        "big-picture-4plane-os-25d.jpg",
        "Four connected system layers organizing the nine engineering problems of reliable AI agents",
        "Four connected system layers organizing the nine engineering problems of reliable AI agents.",
        extra_class="wp-overview-figure",
    )
    body_html, overview_count = re.subn(
        r"(<h2\b[^>]*>[^<]*(?:Nine Engineering Problems|Deep End-to-End Analysis))",
        overview_fig + r"\1",
        body_html,
        count=1,
    )
    if overview_count == 0 and "<img " not in body_html:
        body_html = overview_fig + body_html

    for spec in WP_FIELD_VISUALS:
        fnum = spec["num"]
        tag = f"Field {fnum:02d}"
        heading_match = html.escape(spec["heading_match"])
        icon_html = _wp_field_icon_svg(fnum)
        fig_html = _make_wp_figure(
            spec["image"],
            spec["alt"],
            spec["caption"],
            extra_class="wp-field-figure",
            focal_metric=spec["focal_metric"],
            focal_label=spec["focal_label"],
        )

        matched_title_holder: list[str] = []

        def _replace_field_heading(match: re.Match[str]) -> str:
            open_tag = match.group(1).replace('class="wp-h3"', 'class="wp-h3 wp-field-heading"')
            title_text = match.group("title")
            matched_title_holder.append(title_text)
            close_tag = match.group(3)
            subtitle = match.group(4) or ""
            return (
                f'{open_tag}{icon_html}<span class="wp-field-title-text">{title_text}</span>{close_tag}'
                f"{subtitle}\n{fig_html}"
            )

        # Try exact human chapter title first, then legacy "Field 0N" fallback
        exact_re = re.compile(
            rf'(<h3\b[^>]*class="wp-h3"[^>]*>)(?P<title>{re.escape(heading_match)})(</h3>)'
            rf'(\s*<p class="wp-p"><em>[^<]*</em></p>)?',
        )
        body_html, matched = exact_re.subn(_replace_field_heading, body_html, count=1)
        if not matched:
            legacy_re = re.compile(
                rf'(<h3\b[^>]*class="wp-h3"[^>]*>)(?P<title>[^<]*\b{re.escape(tag)}\b[^<]*)(</h3>)'
                rf'(\s*<p class="wp-p"><em>[^<]*</em></p>)?',
            )
            body_html, matched = legacy_re.subn(_replace_field_heading, body_html, count=1)

        # Weave inline SVG data/architecture diagrams inside Chapters 1, 2, 4, 6, and 8 right before the 4th H4
        data_svg_fn = spec["data_svg"]
        if matched and data_svg_fn is not None and matched_title_holder:
            graph_html = data_svg_fn()
            marker = f'<span class="wp-field-title-text">{matched_title_holder[0]}</span></h3>'
            marker_pos = body_html.find(marker)
            if marker_pos != -1:
                sec_start = marker_pos + len(marker)
                next_sec_m = re.search(r"<h[23]\b", body_html[sec_start:])
                sec_end = sec_start + next_sec_m.start() if next_sec_m else len(body_html)
                section_chunk = body_html[sec_start:sec_end]
                h4_matches = list(re.finditer(r"<h4\b", section_chunk))
                if len(h4_matches) >= 4:
                    insert_at = sec_start + h4_matches[3].start()
                    body_html = body_html[:insert_at] + "\n" + graph_html + "\n" + body_html[insert_at:]
                else:
                    fig_end = section_chunk.find("</figure>")
                    if fig_end != -1:
                        insert_at = sec_start + fig_end + len("</figure>")
                        body_html = body_html[:insert_at] + "\n" + graph_html + "\n" + body_html[insert_at:]

    return body_html


def build_whitepaper_html(md_text: str, source_label: str) -> str:
    body_html, toc, doc_title = parse_markdown_to_html(md_text)

    # Inject bespoke per-chapter SVG icons, 1-to-1 2.5D illustrations (all 9 chapters),
    # and 4 handcrafted inline SVG data graphs (Chapters 1, 2, 4, 6)
    body_html = _inject_field_visual_anchors(body_html)

    # Inject flagship 9-area SVG summary grid before the closing commercial synthesis section
    nine_fig = (
        '<figure class="wp-figure wp-chart-figure">'
        + _svg_nine_fields_grid()
        + "<figcaption>All nine engineering problems mapped to their core mechanism and underlying limit.</figcaption>"
        + "</figure>\n"
    )
    body_html, injected = re.subn(
        r"(<h2\b[^>]*>[^<]*(?:Where Lasting Businesses Compound|Cross-Field|3\.))",
        nine_fig + r"\1",
        body_html,
        count=1,
    )
    if injected == 0:
        body_html += "\n" + nine_fig

    glossary_cards = "".join(
        f'<div class="wp-glossary-item">'
        f'<dt class="wp-glossary-term">{html.escape(term)}</dt>'
        f'<dd class="wp-glossary-def">{html.escape(defn)}</dd>'
        f"</div>"
        for term, defn in PLAIN_ENGLISH_GLOSSARY
    )
    glossary_section = (
        '<section class="start-here-card" id="plain-english-glossary" aria-label="Eight Plain-English Terms">\n'
        '<div class="start-here-kicker">No AI Background Needed</div>\n'
        '<h2 class="wp-h2">Eight Plain-English Terms</h2>\n'
        f'<dl class="wp-glossary-grid">{glossary_cards}</dl>\n'
        "</section>\n"
    )

    has_glossary_toc = any(
        "glossary" in item["id"] or "plain-english" in item["id"] for item in toc
    )
    if has_glossary_toc:
        full_toc = toc
    else:
        full_toc = [
            {"level": 2, "id": "plain-english-glossary", "label": "Eight Plain-English Terms"}
        ] + toc

    toc_items = "".join(
        f'<li class="toc-lvl-{item["level"]}">'
        f'<a href="#{html.escape(item["id"])}" data-toc-link="{html.escape(item["id"])}">'
        f'{html.escape(item["label"])}</a></li>'
        for item in full_toc
    )

    source_sha = sha256_bytes(md_text.encode("utf-8"))[:16]

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{html.escape(doc_title)} — Agent OS Whitepaper</title>
  <style>
    {s2s_embedded_font_css()}
{s2s_root_vars_css()}

    * {{ box-sizing: border-box; }}
    html {{ scroll-behavior: smooth; }}

    body {{
      margin: 0;
      padding: 0;
      background: var(--pg);
      color: var(--ink);
      font-family: var(--font-sans);
      line-height: 1.66;
      -webkit-font-smoothing: antialiased;
    }}

    em {{
      font-style: italic;
      color: var(--rust);
    }}

    .wp-topbar {{
      position: sticky;
      top: 0;
      z-index: 40;
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      justify-content: space-between;
      gap: 10px;
      padding: 10px 24px;
      background: var(--esp);
      color: var(--pp);
      border-bottom: 2px solid var(--rust);
    }}

    .topbar-left {{
      display: flex;
      align-items: center;
      gap: 10px;
      font-size: 13px;
      font-weight: 500;
    }}

    .topbar-badge {{
      background: var(--rust);
      color: var(--pp);
      font-family: var(--font-mono);
      font-size: 11px;
      font-weight: 500;
      padding: 3px 8px;
      border-radius: 4px;
      letter-spacing: 0.04em;
    }}

    .topbar-actions {{
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      gap: 8px;
    }}

    .top-btn {{
      appearance: none;
      border: 1px solid rgba(251, 248, 242, 0.28);
      background: rgba(251, 248, 242, 0.08);
      color: var(--pp);
      padding: 6px 12px;
      border-radius: 4px;
      font-family: var(--font-sans);
      font-size: 12px;
      font-weight: 500;
      cursor: pointer;
      text-decoration: none;
    }}

    .top-btn:hover {{ background: rgba(251, 248, 242, 0.18); }}
    .top-btn-primary {{ background: var(--rust); border-color: var(--rust); color: var(--pp); }}
    .top-btn-primary:hover {{ background: #823514; }}

    .wp-shell {{
      max-width: 1240px;
      margin: 0 auto;
      padding: 28px 24px 64px;
      display: grid;
      grid-template-columns: 270px minmax(0, 1fr);
      gap: 36px;
      align-items: start;
    }}

    .wp-toc {{
      position: sticky;
      top: 68px;
      max-height: calc(100vh - 92px);
      overflow-y: auto;
      background: var(--sd);
      border: 1px solid var(--ln);
      border-radius: 6px;
      padding: 16px 14px;
    }}

    .toc-heading {{
      font-family: var(--font-mono);
      font-size: 11px;
      font-weight: 500;
      text-transform: uppercase;
      letter-spacing: 0.06em;
      color: var(--mut);
      margin: 0 0 10px;
    }}

    .toc-list {{
      list-style: none;
      margin: 0;
      padding: 0;
      display: flex;
      flex-direction: column;
      gap: 5px;
    }}

    .toc-list a {{
      display: block;
      text-decoration: none;
      color: var(--mut);
      font-size: 12.5px;
      line-height: 1.35;
      padding: 3px 6px;
      border-radius: 4px;
      border-left: 2px solid transparent;
    }}

    .toc-lvl-2 a {{ font-weight: 500; color: var(--ink); }}
    .toc-lvl-3 a {{ padding-left: 14px; font-size: 12px; }}

    .toc-list a:hover,
    .toc-list a.is-active {{
      background: var(--pp);
      color: var(--ink);
      font-weight: 500;
      border-left-color: var(--rust);
    }}

    .wp-article {{
      background: var(--pp);
      border: 1px solid var(--ln);
      border-radius: 6px;
      padding: 42px 48px 54px;
      box-shadow: 0 10px 28px rgba(33, 26, 22, 0.05);
    }}

    .wp-masthead {{
      border-bottom: 2px solid var(--esp);
      padding-bottom: 22px;
      margin-bottom: 28px;
    }}

    .masthead-kicker {{
      font-family: var(--font-mono);
      font-size: 11px;
      font-weight: 500;
      text-transform: uppercase;
      letter-spacing: 0.06em;
      color: var(--rust);
      margin-bottom: 10px;
    }}

    .masthead-title {{
      font-family: var(--font-serif);
      font-weight: 400;
      font-size: 35px;
      line-height: 1.16;
      margin: 0 0 14px;
      color: var(--ink);
      letter-spacing: -0.015em;
    }}

    .masthead-meta {{
      display: flex;
      flex-wrap: wrap;
      gap: 10px 18px;
      font-size: 12.5px;
      color: var(--mut);
    }}

    .masthead-meta code {{
      background: var(--sd);
      padding: 1px 5px;
      border-radius: 4px;
      font-family: var(--font-mono);
      font-size: 11.5px;
      color: var(--ink);
    }}

    .wp-h2 {{
      font-family: var(--font-serif);
      font-weight: 400;
      font-size: 25px;
      line-height: 1.24;
      margin: 36px 0 14px;
      padding-bottom: 7px;
      border-bottom: 1px solid var(--ln);
      color: var(--ink);
      scroll-margin-top: 72px;
    }}

    .wp-h3 {{
      font-family: var(--font-serif);
      font-weight: 400;
      font-size: 20px;
      line-height: 1.28;
      margin: 28px 0 10px;
      color: var(--ink);
      scroll-margin-top: 72px;
    }}

    .wp-field-heading {{
      display: flex;
      align-items: center;
      gap: 12px;
      margin: 36px 0 12px;
      padding: 12px 14px;
      background: var(--pg);
      border: 1px solid var(--ln);
      border-left: 3px solid var(--rust);
      border-radius: 6px;
      font-size: 21px;
      color: var(--ink);
    }}

    .wp-field-icon {{
      flex: 0 0 auto;
      display: inline-flex;
      align-items: center;
      justify-content: center;
      width: 34px;
      height: 34px;
      border-radius: 4px;
      background: var(--pp);
      border: 1px solid var(--ln);
    }}

    .wp-field-title-text {{
      flex: 1 1 auto;
    }}

    .wp-h4 {{
      font-family: var(--font-serif);
      font-weight: 500;
      font-size: 16.5px;
      line-height: 1.32;
      margin: 20px 0 8px;
      color: var(--ink);
    }}
    .wp-p {{ margin: 0 0 14px; font-size: 15.5px; color: var(--ink); }}
    .wp-ul, .wp-ol {{ margin: 0 0 16px; padding-left: 22px; }}
    .wp-ul li, .wp-ol li {{ margin-bottom: 8px; font-size: 15px; }}

    code {{
      font-family: var(--font-mono);
      font-size: 0.88em;
      background: var(--sd);
      color: var(--ink);
      padding: 1px 5px;
      border-radius: 4px;
    }}

    .code-block {{
      background: var(--esp);
      color: var(--pp);
      padding: 14px 16px;
      border-radius: 6px;
      overflow-x: auto;
      margin: 16px 0;
    }}

    .code-block code {{ background: transparent; color: inherit; padding: 0; font-size: 13px; }}

    .wp-quote {{
      margin: 16px 0;
      padding: 12px 16px;
      background: var(--pg);
      border-left: 3px solid var(--rust);
      border-radius: 0 6px 6px 0;
      font-family: var(--font-serif);
      font-style: italic;
      color: var(--mut);
    }}

    .wp-quote p {{ margin: 0; }}
    .section-rule {{ border: none; border-top: 1px solid var(--ln); margin: 30px 0; }}

    .table-wrap {{
      overflow-x: auto;
      margin: 18px 0 22px;
      border: 1px solid var(--ln);
      border-radius: 6px;
    }}

    .wp-table {{
      width: 100%;
      border-collapse: collapse;
      font-size: 13.5px;
      line-height: 1.45;
      background: var(--pp);
    }}

    .wp-table th {{
      background: var(--sd);
      color: var(--ink);
      text-align: left;
      font-weight: 500;
      padding: 10px 12px;
      border-bottom: 2px solid var(--ln);
    }}

    .wp-table td {{
      padding: 9px 12px;
      border-bottom: 1px solid var(--sd);
      vertical-align: top;
    }}

    .wp-table tbody tr:nth-child(even) {{ background: var(--pg); }}

    .wp-figure {{
      margin: 20px 0 24px;
      padding: 14px;
      background: var(--pg);
      border: 1px solid var(--ln);
      border-radius: 6px;
    }}

    .wp-field-figure {{
      background: var(--pg);
      border: 1px solid var(--ln);
    }}

    .wp-figure img {{
      display: block;
      width: 100%;
      height: auto;
      border-radius: 4px;
      border: 1px solid var(--ln);
    }}

    .wp-figure-callout {{
      display: flex;
      flex-wrap: wrap;
      align-items: baseline;
      gap: 8px 12px;
      margin-top: 10px;
      padding: 9px 12px;
      background: var(--pp);
      border: 1px solid var(--ln);
      border-radius: 6px;
    }}

    .wp-focal-num {{
      font-family: var(--font-mono);
      font-size: 12.5px;
      font-weight: 500;
      color: var(--rust);
      white-space: nowrap;
    }}

    .wp-focal-label {{
      font-size: 12.5px;
      color: var(--mut);
    }}

    .wp-figure figcaption {{
      margin-top: 9px;
      font-family: var(--font-mono);
      font-size: 11.5px;
      color: var(--mut);
      text-align: center;
    }}

    .wp-figure figcaption.wp-serif-caption {{
      font-family: var(--font-serif);
      font-size: 13px;
      color: var(--mut);
    }}

    .wp-figure figcaption.wp-serif-caption em {{
      color: var(--mut);
      font-style: italic;
    }}

    .wp-chart-figure,
    .wp-data-figure {{
      padding: 14px 16px;
      background: var(--pg);
      border: 1px solid var(--ln);
      border-radius: 6px;
    }}

    .visual-card {{
      background: var(--pp);
      border: 1px solid var(--ln);
      border-radius: 6px;
      padding: 12px 14px;
    }}

    .visual-card-head {{
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      justify-content: space-between;
      gap: 8px;
      margin-bottom: 8px;
    }}

    .visual-caption {{
      font-family: var(--font-mono);
      font-size: 11px;
      font-weight: 500;
      color: var(--ink);
      margin: 0;
    }}

    .visual-focal-pill {{
      font-family: var(--font-mono);
      font-size: 11px;
      font-weight: 500;
      color: var(--rust);
      background: var(--rust-soft);
      border: 1px solid rgba(155, 64, 25, 0.28);
      padding: 2px 8px;
      border-radius: 4px;
    }}

    .deck-svg {{ display: block; width: 100%; height: auto; }}

    .start-here-card {{
      margin: 22px 0 28px;
      padding: 22px 24px 24px;
      background: var(--pg);
      border: 1px solid var(--ln);
      border-top: 3px solid var(--esp);
      border-radius: 6px;
    }}

    .start-here-kicker {{
      font-family: var(--font-mono);
      font-size: 11px;
      font-weight: 500;
      text-transform: uppercase;
      letter-spacing: 0.06em;
      color: var(--rust);
      margin-bottom: 6px;
    }}

    .start-here-card .wp-h2 {{
      margin-top: 0;
      margin-bottom: 14px;
      padding-bottom: 8px;
    }}

    .wp-glossary-grid {{
      display: grid;
      grid-template-columns: repeat(2, minmax(0, 1fr));
      gap: 10px;
      margin: 0;
      padding: 0;
    }}

    .wp-glossary-item {{
      background: var(--pp);
      border: 1px solid var(--ln);
      border-left: 3px solid var(--rust);
      border-radius: 6px;
      padding: 10px 12px;
    }}

    .wp-glossary-term {{
      font-family: var(--font-serif);
      font-size: 14.5px;
      font-weight: 500;
      color: var(--ink);
      margin: 0 0 4px;
    }}

    .wp-glossary-def {{
      margin: 0;
      font-size: 13.5px;
      line-height: 1.48;
      color: var(--mut);
    }}

    .wp-footer {{
      margin-top: 36px;
      padding-top: 16px;
      border-top: 1px solid var(--ln);
      font-family: var(--font-mono);
      font-size: 11.5px;
      color: var(--mut);
      display: flex;
      justify-content: space-between;
      flex-wrap: wrap;
      gap: 8px;
    }}

    @media (max-width: 960px) {{
      .wp-shell {{ grid-template-columns: 1fr; gap: 20px; }}
      .wp-toc {{ position: static; max-height: none; }}
      .wp-article {{ padding: 24px 20px 32px; }}
      .wp-glossary-grid {{ grid-template-columns: 1fr; }}
    }}

    @media print {{
      @page {{ size: letter portrait; margin: 0.6in; }}
      body {{
        background: #FFFFFF !important;
        -webkit-print-color-adjust: exact !important;
        print-color-adjust: exact !important;
      }}
      .wp-topbar, .wp-toc {{ display: none !important; }}
      .wp-shell {{ display: block; max-width: none; padding: 0; }}
      .wp-article {{ border: none; box-shadow: none; padding: 0; background: #FFFFFF; }}
      .wp-h2, .wp-h3, .wp-field-heading {{ break-after: avoid; page-break-after: avoid; }}
      .wp-figure, .table-wrap, .wp-quote, .code-block, .start-here-card {{ break-inside: avoid; page-break-inside: avoid; }}
      .wp-table {{ font-size: 11px; }}
    }}
  </style>
</head>
<body>
  <header class="wp-topbar" role="banner">
    <div class="topbar-left">
      <span class="topbar-badge">AGENT OS</span>
      <span>Reliable AI Agents · Technical Whitepaper</span>
    </div>
    <div class="topbar-actions">
      <a class="top-btn" href="agent-os-investor-deck.html">Investor Deck</a>
      <a class="top-btn" href="agent-os-enterprise-deck.html">Enterprise Deck</a>
      <button type="button" class="top-btn top-btn-primary" id="btn-print-wp">Print / Save as PDF</button>
    </div>
  </header>

  <div class="wp-shell">
    <aside class="wp-toc" aria-label="Table of contents">
      <div class="toc-heading">Contents</div>
      <ul class="toc-list">
        {toc_items}
      </ul>
    </aside>

    <article class="wp-article">
      <header class="wp-masthead">
        <div class="masthead-kicker">Agent OS · Technical Whitepaper</div>
        <h1 class="masthead-title">{html.escape(doc_title)}</h1>
        <div class="masthead-meta">
          <span><strong>Edition:</strong> 2026–2030 Technical Report</span>
          <span><strong>Audience:</strong> Engineering, Security &amp; Product Leaders</span>
          <span><strong>Format:</strong> Offline-Ready &amp; Print-Friendly</span>
        </div>
      </header>

      {glossary_section}
      {body_html}

      <footer class="wp-footer">
        <span>Agent OS · Reliable AI Agents Whitepaper</span>
        <span>Self-contained offline edition</span>
      </footer>
    </article>
  </div>

  <script>
    (function () {{
      var printBtn = document.getElementById('btn-print-wp');
      if (printBtn) {{
        printBtn.addEventListener('click', function () {{ window.print(); }});
      }}
      var links = Array.prototype.slice.call(document.querySelectorAll('[data-toc-link]'));
      var headings = links
        .map(function (a) {{ return document.getElementById(a.getAttribute('data-toc-link')); }})
        .filter(Boolean);

      if ('IntersectionObserver' in window && headings.length) {{
        var observer = new IntersectionObserver(function (entries) {{
          entries.forEach(function (entry) {{
            if (entry.isIntersecting) {{
              var id = entry.target.id;
              links.forEach(function (a) {{
                a.classList.toggle('is-active', a.getAttribute('data-toc-link') === id);
              }});
            }}
          }});
        }}, {{ rootMargin: '-15% 0px -75% 0px' }});
        headings.forEach(function (h) {{ observer.observe(h); }});
      }}
    }})();
  </script>
</body>
</html>
"""


# ---------------------------------------------------------------------------
# Export Entrypoint
# ---------------------------------------------------------------------------


def export_marketing_artifacts(
    whitepaper_md: Path = DEFAULT_WHITEPAPER_MD,
    out_dir: Path = DEFAULT_EXPORT_DIR,
) -> dict[str, dict[str, Any]]:
    out_dir.mkdir(parents=True, exist_ok=True)

    investor_slides = build_investor_slides()
    enterprise_slides = build_enterprise_slides()

    investor_html = build_deck_html(
        badge_text="INVESTOR DECK",
        deck_title="Agent OS · Investor Pitch Deck",
        deck_subtitle="From Prompts to Proof-Carrying Agent Systems: 12-slide investor briefing.",
        footer_left="Agent OS Platform · Proof-Carrying Agent Systems",
        sibling_links=[
            ("Enterprise Deck", "agent-os-enterprise-deck.html"),
            ("Whitepaper", "all-9-fields-whitepaper.html"),
        ],
        slides=investor_slides,
    )

    enterprise_html = build_deck_html(
        badge_text="ENTERPRISE",
        deck_title="Agent OS · Enterprise & Community Architecture Deck",
        deck_subtitle="Deploying AI Agents Your Security & Engineering Teams Can Audit: 10-slide architecture briefing.",
        footer_left="Agent OS Platform · Security, Verification & Governance Architecture",
        sibling_links=[
            ("Investor Deck", "agent-os-investor-deck.html"),
            ("Whitepaper", "all-9-fields-whitepaper.html"),
        ],
        slides=enterprise_slides,
    )

    if whitepaper_md.exists():
        wp_md_text = whitepaper_md.read_text(encoding="utf-8")
        source_label = str(whitepaper_md.relative_to(REPO_ROOT))
    else:
        wp_md_text = FALLBACK_WHITEPAPER_MD
        source_label = "built-in fallback (docs/ALL-9-FIELDS-WHITEPAPER.md not present)"

    whitepaper_html = build_whitepaper_html(wp_md_text, source_label=source_label)

    investor_path = out_dir / "agent-os-investor-deck.html"
    enterprise_path = out_dir / "agent-os-enterprise-deck.html"
    whitepaper_path = out_dir / "all-9-fields-whitepaper.html"

    investor_bytes = investor_html.encode("utf-8")
    enterprise_bytes = enterprise_html.encode("utf-8")
    whitepaper_bytes = whitepaper_html.encode("utf-8")

    investor_path.write_bytes(investor_bytes)
    enterprise_path.write_bytes(enterprise_bytes)
    whitepaper_path.write_bytes(whitepaper_bytes)

    return {
        "investor_deck": {
            "path": str(investor_path),
            "bytes": len(investor_bytes),
            "sha256": sha256_bytes(investor_bytes),
            "slides": len(investor_slides),
        },
        "enterprise_deck": {
            "path": str(enterprise_path),
            "bytes": len(enterprise_bytes),
            "sha256": sha256_bytes(enterprise_bytes),
            "slides": len(enterprise_slides),
        },
        "whitepaper": {
            "path": str(whitepaper_path),
            "bytes": len(whitepaper_bytes),
            "sha256": sha256_bytes(whitepaper_bytes),
            "source": source_label,
        },
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Export standalone Coffee-Cream Investor Deck, Enterprise Deck, and All-9-Fields Whitepaper."
    )
    parser.add_argument("--whitepaper-md", type=Path, default=DEFAULT_WHITEPAPER_MD)
    parser.add_argument("--out-dir", type=Path, default=DEFAULT_EXPORT_DIR)
    args = parser.parse_args(argv)

    result = export_marketing_artifacts(
        whitepaper_md=args.whitepaper_md,
        out_dir=args.out_dir,
    )
    print(json.dumps(result, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
