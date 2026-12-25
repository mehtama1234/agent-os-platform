#!/usr/bin/env python3
"""Deterministically export the 18-slide Visual-First Keynote Deck.

Generates a self-contained offline HTML5 keynote deck in the Sense-to-Silicon
(S2S) drawing-set design system (zero external CDN dependencies, embedded
Fraunces / Inter Tight / JetBrains Mono WOFF2 fonts, 6 base64-embedded 2.5D
illustrations, 12 bespoke inline SVGs, 18 custom slide-header editorial icons):
  apps/web/public/exports/agent-os-state-of-field-startups-patents-deck.html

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

_SCRIPT_DIR = str(Path(__file__).resolve().parent)
if _SCRIPT_DIR not in sys.path:
    sys.path.insert(0, _SCRIPT_DIR)

from s2s_theme import (
    s2s_embedded_font_css,
    s2s_root_vars_css,
    svg_s2s_ai_hardware_silicon_diagram,
)

REPO_ROOT = Path(__file__).resolve().parent.parent
ILLUSTRATIONS_DIR = REPO_ROOT / "apps" / "web" / "public" / "illustrations"
DEFAULT_OUTPUT_PATH = (
    REPO_ROOT
    / "apps"
    / "web"
    / "public"
    / "exports"
    / "agent-os-state-of-field-startups-patents-deck.html"
)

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
        "Working block",
        "The single block of text sent to the model on each turn, holding rules, task details, history, and tool outputs up to a fixed size.",
    ),
    (
        "Agent loop",
        "A repeating software cycle that sends current state to the model, runs a chosen tool command, reads the output, and repeats until checks pass.",
    ),
    (
        "Sandbox",
        "A throwaway locked computer box where tools run so a bad command cannot touch host files, private databases, or secret keys.",
    ),
    (
        "Automated checker",
        "An independent program or grading script that inspects final files, code, or numbers to decide whether a task passed or failed.",
    ),
    (
        "Balanced score",
        "A grading measure that penalizes false passes and false failures equally, exposing rubber-stamp checkers that approve everything.",
    ),
    (
        "Proof bundle",
        "A compact package pairing a small proposed edit with exact test outputs, source hashes, and approver records so humans verify quickly.",
    ),
    (
        "Patent claim cluster",
        "A group of filed or granted patent documents protecting a specific software architecture, control method, or verification mechanism.",
    ),
    (
        "Whitespace",
        "An unresolved engineering problem with high enterprise willingness to pay where current startups and patents leave a durable gap.",
    ),
)

BANNED_TERMS: tuple[str, ...] = (
    # Unexplained jargon
    "kv-cache",
    "kv cache",
    "tito",
    "grpo",
    "rlvr",
    "lora",
    "macro-mcc",
    "pda",
    "bm25",
    "rrf",
    "pareto",
    "off-policy",
    "detokenization",
    "logprobs",
    "stochastic",
    # Shorthand acronyms banned in visible slide copy
    "genai",
    "llm",
    "llms",
    "ciso",
    "cisos",
    "vm",
    "vms",
    "sha-256",
    "async",
    "ui",
    "uis",
    "uspto",
    "ip",
    "yoy",
    "api",
    "apis",
    "gpu",
    "gpus",
    # Analogies / metaphors
    "imagine ",
    "like a ",
    "just like ",
    "think of it as",
    "picture a ",
    "analogy",
    # Marketing clichés & circular result-words
    "revolutionary",
    "paradigm shift",
    "state-of-the-art",
    "holistic",
    "unlocks",
    "seamless",
    "game-changer",
    "synergy",
    "leverage",
    "streamline",
    "empower",
    "more robust",
    "more efficient",
    "works better",
    "better performance",
    "higher accuracy",
    "more scalable",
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


def render_embedded_image_card(filename: str, alt: str, caption: str) -> str:
    uri = embed_illustration_b64(filename)
    return (
        '<div class="visual-card visual-image-card">'
        f'<img src="{uri}" alt="{html.escape(alt)}">'
        f'<div class="visual-caption">{html.escape(caption)}</div>'
        "</div>"
    )


# ---------------------------------------------------------------------------
# 18 Custom Inline Sense-to-Silicon Slide Header Editorial SVG Icons
# ---------------------------------------------------------------------------


def _slide_header_icon(icon_id: str) -> str:
    """Return a crisp 24x24 inline Sense-to-Silicon SVG icon for the slide header."""
    paths: dict[str, str] = {
        "compass": (
            '<circle cx="12" cy="12" r="9" fill="none" stroke="#211a16" stroke-width="1.6"/>'
            '<polygon points="12,5.5 14.5,12 12,18.5 9.5,12" fill="#211a16"/>'
            '<circle cx="12" cy="12" r="1.5" fill="#fbf8f2"/>'
        ),
        "loop": (
            '<path d="M6.5 9.5A6 6 0 0 1 17.5 8" fill="none" stroke="#211a16" stroke-width="1.7" stroke-linecap="round"/>'
            '<polygon points="18.2,4.8 19.2,9.2 14.8,8.5" fill="#211a16"/>'
            '<path d="M17.5 14.5A6 6 0 0 1 6.5 16" fill="none" stroke="#54493f" stroke-width="1.7" stroke-linecap="round"/>'
            '<polygon points="5.8,19.2 4.8,14.8 9.2,15.5" fill="#54493f"/>'
        ),
        "limits": (
            '<rect x="4" y="4" width="16" height="16" rx="3" fill="#ece4d5" stroke="#211a16" stroke-width="1.6"/>'
            '<line x1="4" y1="12" x2="20" y2="12" stroke="#211a16" stroke-width="1.6"/>'
            '<line x1="12" y1="4" x2="12" y2="20" stroke="#54493f" stroke-width="1.4"/>'
        ),
        "grid9": (
            '<rect x="4" y="4" width="4.2" height="4.2" rx="1" fill="#211a16"/>'
            '<rect x="9.9" y="4" width="4.2" height="4.2" rx="1" fill="#54493f"/>'
            '<rect x="15.8" y="4" width="4.2" height="4.2" rx="1" fill="#211a16"/>'
            '<rect x="4" y="9.9" width="4.2" height="4.2" rx="1" fill="#54493f"/>'
            '<rect x="9.9" y="9.9" width="4.2" height="4.2" rx="1" fill="#211a16"/>'
            '<rect x="15.8" y="9.9" width="4.2" height="4.2" rx="1" fill="#54493f"/>'
            '<rect x="4" y="15.8" width="4.2" height="4.2" rx="1" fill="#211a16"/>'
            '<rect x="9.9" y="15.8" width="4.2" height="4.2" rx="1" fill="#54493f"/>'
            '<rect x="15.8" y="15.8" width="4.2" height="4.2" rx="1" fill="#211a16"/>'
        ),
        "bridge_lab": (
            '<path d="M5 17V9l3-4h2l3 4v8" fill="#ece4d5" stroke="#211a16" stroke-width="1.6" stroke-linejoin="round"/>'
            '<line x1="13" y1="12" x2="19.5" y2="12" stroke="#211a16" stroke-width="1.7"/>'
            '<polyline points="17,9.5 19.8,12 17,14.5" fill="none" stroke="#211a16" stroke-width="1.7" stroke-linecap="round"/>'
        ),
        "ecosystem": (
            '<circle cx="12" cy="12" r="3" fill="#211a16"/>'
            '<circle cx="5.5" cy="6.5" r="2" fill="#54493f"/>'
            '<circle cx="18.5" cy="6.5" r="2" fill="#54493f"/>'
            '<circle cx="5.5" cy="17.5" r="2" fill="#54493f"/>'
            '<circle cx="18.5" cy="17.5" r="2" fill="#54493f"/>'
            '<line x1="7.2" y1="7.8" x2="9.6" y2="9.8" stroke="#54493f" stroke-width="1.3"/>'
            '<line x1="16.8" y1="7.8" x2="14.4" y2="9.8" stroke="#54493f" stroke-width="1.3"/>'
            '<line x1="7.2" y1="16.2" x2="9.6" y2="14.2" stroke="#54493f" stroke-width="1.3"/>'
            '<line x1="16.8" y1="16.2" x2="14.4" y2="14.2" stroke="#54493f" stroke-width="1.3"/>'
        ),
        "quadrant": (
            '<line x1="4" y1="19" x2="20" y2="19" stroke="#211a16" stroke-width="1.6"/>'
            '<line x1="5" y1="4" x2="5" y2="20" stroke="#211a16" stroke-width="1.6"/>'
            '<line x1="12.5" y1="5" x2="12.5" y2="19" stroke="#dccfba" stroke-width="1" stroke-dasharray="2 2"/>'
            '<line x1="5" y1="12" x2="19" y2="12" stroke="#dccfba" stroke-width="1" stroke-dasharray="2 2"/>'
            '<circle cx="9" cy="8.5" r="1.8" fill="#54493f"/>'
            '<circle cx="16.5" cy="8" r="2.3" fill="#211a16"/>'
        ),
        "memory": (
            '<ellipse cx="12" cy="6.5" rx="7" ry="2.6" fill="#ece4d5" stroke="#211a16" stroke-width="1.5"/>'
            '<path d="M5 6.5v11c0 1.4 3.1 2.6 7 2.6s7-1.2 7-2.6v-11" fill="none" stroke="#211a16" stroke-width="1.5"/>'
            '<path d="M5 12c0 1.4 3.1 2.6 7 2.6s7-1.2 7-2.6" fill="none" stroke="#54493f" stroke-width="1.3"/>'
        ),
        "grader": (
            '<path d="M4.5 16.5A8 8 0 0 1 19.5 16.5" fill="none" stroke="#211a16" stroke-width="1.7"/>'
            '<line x1="12" y1="16.5" x2="17" y2="9.5" stroke="#211a16" stroke-width="1.9" stroke-linecap="round"/>'
            '<circle cx="12" cy="16.5" r="2" fill="#54493f"/>'
        ),
        "compute": (
            '<rect x="4" y="13" width="4" height="7" rx="1" fill="#8f7d69"/>'
            '<rect x="10" y="9" width="4" height="11" rx="1" fill="#54493f"/>'
            '<rect x="16" y="4" width="4" height="16" rx="1" fill="#211a16"/>'
        ),
        "review": (
            '<rect x="4" y="4.5" width="7" height="15" rx="1.5" fill="none" stroke="#54493f" stroke-width="1.5"/>'
            '<rect x="13" y="4.5" width="7" height="15" rx="1.5" fill="#ece4d5" stroke="#211a16" stroke-width="1.5"/>'
            '<polyline points="14.8,12 16.3,13.6 18.6,10.2" fill="none" stroke="#211a16" stroke-width="1.7" stroke-linecap="round"/>'
        ),
        "canyon": (
            '<path d="M3 18L8 7l4 6 4-6 5 11Z" fill="#ece4d5" stroke="#211a16" stroke-width="1.6" stroke-linejoin="round"/>'
            '<line x1="8" y1="7" x2="16" y2="7" stroke="#54493f" stroke-width="1.6" stroke-dasharray="2 2"/>'
        ),
        "heatmap": (
            '<rect x="4" y="4" width="7.2" height="7.2" rx="1.2" fill="#ece4d5" stroke="#dccfba"/>'
            '<rect x="12.8" y="4" width="7.2" height="7.2" rx="1.2" fill="#211a16"/>'
            '<rect x="4" y="12.8" width="7.2" height="7.2" rx="1.2" fill="#54493f"/>'
            '<rect x="12.8" y="12.8" width="7.2" height="7.2" rx="1.2" fill="#ece4d5" stroke="#211a16"/>'
        ),
        "patent_surge": (
            '<polyline points="4,17 9,14.5 14,10 19.5,5" fill="none" stroke="#211a16" stroke-width="2" stroke-linecap="round"/>'
            '<circle cx="19.5" cy="5" r="2.1" fill="#211a16"/>'
            '<line x1="4" y1="19.5" x2="20" y2="19.5" stroke="#54493f" stroke-width="1.5"/>'
        ),
        "patent_shield": (
            '<path d="M12 3.5l7 3v5.5c0 4.2-2.9 7.2-7 8.5-4.1-1.3-7-4.3-7-8.5V6.5l7-3Z" fill="#ece4d5" stroke="#211a16" stroke-width="1.6"/>'
            '<circle cx="12" cy="11.5" r="2.3" fill="#211a16"/>'
        ),
        "moat_layers": (
            '<polygon points="12,4 20,8 12,12 4,8" fill="#211a16"/>'
            '<polyline points="4,12.5 12,16.5 20,12.5" fill="none" stroke="#54493f" stroke-width="1.6"/>'
            '<polyline points="4,16.5 12,20.5 20,16.5" fill="none" stroke="#8f7d69" stroke-width="1.6"/>'
        ),
        "horizon": (
            '<line x1="3.5" y1="16" x2="20.5" y2="16" stroke="#211a16" stroke-width="1.6"/>'
            '<path d="M6.5 16a5.5 5.5 0 0 1 11 0" fill="#ece4d5" stroke="#211a16" stroke-width="1.6"/>'
            '<line x1="12" y1="4.5" x2="12" y2="7.5" stroke="#54493f" stroke-width="1.5" stroke-linecap="round"/>'
            '<line x1="5.8" y1="8.2" x2="7.6" y2="10" stroke="#54493f" stroke-width="1.5" stroke-linecap="round"/>'
            '<line x1="18.2" y1="8.2" x2="16.4" y2="10" stroke="#54493f" stroke-width="1.5" stroke-linecap="round"/>'
        ),
        "playbook": (
            '<rect x="4" y="4" width="16" height="16" rx="2.5" fill="#ece4d5" stroke="#211a16" stroke-width="1.6"/>'
            '<line x1="8" y1="9" x2="16" y2="9" stroke="#211a16" stroke-width="1.7" stroke-linecap="round"/>'
            '<line x1="8" y1="12.8" x2="16" y2="12.8" stroke="#54493f" stroke-width="1.5" stroke-linecap="round"/>'
            '<line x1="8" y1="16.4" x2="13.5" y2="16.4" stroke="#54493f" stroke-width="1.5" stroke-linecap="round"/>'
        ),
    }
    body = paths[icon_id]
    return (
        '<span class="header-icon" aria-hidden="true">'
        f'<svg viewBox="0 0 24 24" width="22" height="22">{body}</svg>'
        "</span>"
    )


def _takeaway_bullet_icon(slide_idx: int, bullet_idx: int) -> str:
    """Return a crisp 18x18 handcrafted Sense-to-Silicon architectural SVG glyph inside a sand circle."""
    glyphs: tuple[str, ...] = (
        # 0: Architectural node / compass point
        '<circle cx="9" cy="9" r="5.2" fill="none" stroke="#211a16" stroke-width="1.35"/>'
        '<circle cx="9" cy="9" r="1.8" fill="#211a16"/>',
        # 1: Layered plane / stack
        '<polygon points="9,3.6 14.4,6.4 9,9.2 3.6,6.4" fill="#fbf8f2" stroke="#211a16" stroke-width="1.25" stroke-linejoin="round"/>'
        '<polyline points="4.1,9.7 9,12.2 13.9,9.7" fill="none" stroke="#54493f" stroke-width="1.25" stroke-linecap="round"/>'
        '<polyline points="4.1,12.5 9,15 13.9,12.5" fill="none" stroke="#54493f" stroke-width="1.25" stroke-linecap="round"/>',
        # 2: Verified check frame
        '<rect x="3.5" y="3.5" width="11" height="11" rx="2.4" fill="#fbf8f2" stroke="#211a16" stroke-width="1.25"/>'
        '<polyline points="6.2,9.2 8.2,11.2 11.9,7.1" fill="none" stroke="#211a16" stroke-width="1.45" stroke-linecap="round" stroke-linejoin="round"/>',
        # 3: Shield / hard wall
        '<path d="M9 3.3l5 2.1v3.7c0 2.9-2.1 5-5 5.9-2.9-.9-5-3-5-5.9V5.4l5-2.1Z" fill="#fbf8f2" stroke="#211a16" stroke-width="1.25" stroke-linejoin="round"/>'
        '<line x1="9" y1="6.4" x2="9" y2="11.6" stroke="#54493f" stroke-width="1.25" stroke-linecap="round"/>',
        # 4: Directional vector / trajectory
        '<line x1="4" y1="13" x2="13.5" y2="5.5" stroke="#211a16" stroke-width="1.4" stroke-linecap="round"/>'
        '<polyline points="9.2,5.1 13.8,5.3 13.2,9.8" fill="none" stroke="#211a16" stroke-width="1.35" stroke-linecap="round" stroke-linejoin="round"/>',
        # 5: Precision grid / matrix
        '<rect x="4" y="4" width="4.2" height="4.2" rx="1" fill="#211a16"/>'
        '<rect x="9.8" y="4" width="4.2" height="4.2" rx="1" fill="none" stroke="#54493f" stroke-width="1.2"/>'
        '<rect x="4" y="9.8" width="4.2" height="4.2" rx="1" fill="none" stroke="#54493f" stroke-width="1.2"/>'
        '<rect x="9.8" y="9.8" width="4.2" height="4.2" rx="1" fill="#211a16"/>',
    )
    glyph = glyphs[(slide_idx * 3 + bullet_idx) % len(glyphs)]
    return (
        '<span class="takeaway-icon" aria-hidden="true">'
        f'<svg viewBox="0 0 18 18" width="18" height="18">{glyph}</svg>'
        "</span>"
    )


# ---------------------------------------------------------------------------
# 12 Bespoke, Publication-Grade Inline Sense-to-Silicon SVGs
# ---------------------------------------------------------------------------


def _svg_agent_loop_and_primer() -> str:
    """Slide 02: 4-step Agent Loop diagram + 6-icon Plain-English Primer."""
    primer = [
        ("AI Model", "Predicts the next text", "step from saved weights."),
        ("Word Piece", "Small text chunk with", "a fixed integer ID."),
        ("Working Block", "The active text sent", "to the model each turn."),
        ("Locked Box", "Isolated machine that", "blocks host access."),
        ("Checker", "Independent script that", "grades final output."),
        ("Proof Bundle", "Small edit paired with", "exact test and hash logs."),
    ]
    mini_icons = [
        '<circle cx="12" cy="12" r="5" fill="#211a16"/><circle cx="12" cy="12" r="2" fill="#fbf8f2"/>',
        '<rect x="6" y="7" width="12" height="10" rx="2" fill="none" stroke="#211a16" stroke-width="1.6"/><line x1="9" y1="12" x2="15" y2="12" stroke="#54493f" stroke-width="1.6"/>',
        '<rect x="6" y="5" width="12" height="14" rx="2" fill="#ece4d5" stroke="#211a16" stroke-width="1.4"/><line x1="8.5" y1="9.5" x2="15.5" y2="9.5" stroke="#211a16" stroke-width="1.5"/>',
        '<rect x="6" y="7" width="12" height="11" rx="2" fill="#ece4d5" stroke="#211a16" stroke-width="1.5"/><circle cx="12" cy="12.5" r="1.6" fill="#211a16"/>',
        '<circle cx="12" cy="12" r="6" fill="#ece4d5" stroke="#211a16" stroke-width="1.5"/><polyline points="9.2,12.2 11.2,14.2 15,9.8" fill="none" stroke="#211a16" stroke-width="1.6"/>',
        '<rect x="6" y="5.5" width="12" height="13" rx="2" fill="#fbf8f2" stroke="#211a16" stroke-width="1.5"/><path d="M9 10h6M9 13.5h4.5" stroke="#54493f" stroke-width="1.5"/>',
    ]
    cards: list[str] = []
    col_x = [16, 196, 376]
    row_y = [194, 276]
    for idx, (term, l1, l2) in enumerate(primer):
        cx = col_x[idx % 3]
        cy = row_y[idx // 3]
        cards.append(
            f'<rect x="{cx}" y="{cy}" width="168" height="72" rx="6" fill="#f4ede1" stroke="#dccfba" stroke-width="1.1"/>'
            f'<svg x="{cx + 8}" y="{cy + 8}" width="22" height="22" viewBox="0 0 24 24">{mini_icons[idx]}</svg>'
            f'<text x="{cx + 36}" y="{cy + 23}" font-family="\'Inter Tight\', sans-serif" font-size="10.8" font-weight="500" fill="#211a16">{html.escape(term)}</text>'
            f'<text x="{cx + 10}" y="{cy + 44}" font-family="\'Inter Tight\', sans-serif" font-size="9.2" fill="#54493f">{html.escape(l1)}</text>'
            f'<text x="{cx + 10}" y="{cy + 58}" font-family="\'Inter Tight\', sans-serif" font-size="9.2" fill="#54493f">{html.escape(l2)}</text>'
        )

    return f"""
    <div class="visual-card">
      <div class="visual-caption">How a software loop turns a text predictor into a checked worker</div>
      <svg viewBox="0 0 560 364" class="deck-svg" font-family="'Inter Tight', sans-serif" role="img" aria-label="Four-step agent loop diagram and six plain-English building blocks">
        <defs>
          <marker id="loop-arr" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto">
            <path d="M 0 1 L 10 5 L 0 9 z" fill="#211a16"/>
          </marker>
          <marker id="loop-rust" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto">
            <path d="M 0 1 L 10 5 L 0 9 z" fill="#9b4019"/>
          </marker>
        </defs>
        <rect x="0" y="0" width="560" height="364" rx="6" fill="#fbf8f2" stroke="#dccfba" stroke-width="1"/>
        <text x="16" y="25" font-family="'Fraunces', Georgia, serif" font-size="12.2" font-weight="400" fill="#211a16">1. The Four-Step Repeating Agent Loop</text>
        <text x="544" y="24" text-anchor="end" font-family="'JetBrains Mono', monospace" font-size="9" font-weight="500" fill="#54493f">REPEATS UNTIL CHECK PASSES</text>

        <!-- 4 Loop Boxes -->
        <rect x="16" y="42" width="116" height="74" rx="6" fill="#f4ede1" stroke="#dccfba" stroke-width="1.2"/>
        <rect x="24" y="50" width="22" height="16" rx="3" fill="#3a2e26"/>
        <text x="35" y="61" text-anchor="middle" font-family="'JetBrains Mono', monospace" font-size="8.8" font-weight="500" fill="#fbf8f2">01</text>
        <text x="52" y="62" font-size="10.4" font-weight="500" fill="#211a16">Read State</text>
        <text x="24" y="82" font-size="8.9" fill="#54493f">Send fixed rules,</text>
        <text x="24" y="95" font-size="8.9" fill="#54493f">task &amp; prior logs.</text>

        <line x1="134" y1="79" x2="152" y2="79" stroke="#211a16" stroke-width="1.5" marker-end="url(#loop-arr)"/>

        <rect x="155" y="42" width="116" height="74" rx="6" fill="#f4ede1" stroke="#dccfba" stroke-width="1.2"/>
        <rect x="163" y="50" width="22" height="16" rx="3" fill="#3a2e26"/>
        <text x="174" y="61" text-anchor="middle" font-family="'JetBrains Mono', monospace" font-size="8.8" font-weight="500" fill="#fbf8f2">02</text>
        <text x="191" y="62" font-size="10.4" font-weight="500" fill="#211a16">Pick Action</text>
        <text x="163" y="82" font-size="8.9" fill="#54493f">Model emits one</text>
        <text x="163" y="95" font-size="8.9" fill="#54493f">structured tool call.</text>

        <line x1="273" y1="79" x2="291" y2="79" stroke="#211a16" stroke-width="1.5" marker-end="url(#loop-arr)"/>

        <rect x="294" y="42" width="116" height="74" rx="6" fill="#ece4d5" stroke="#dccfba" stroke-width="1.2"/>
        <rect x="302" y="50" width="22" height="16" rx="3" fill="#3a2e26"/>
        <text x="313" y="61" text-anchor="middle" font-family="'JetBrains Mono', monospace" font-size="8.8" font-weight="500" fill="#fbf8f2">03</text>
        <text x="330" y="62" font-size="10.4" font-weight="500" fill="#211a16">Run in Box</text>
        <text x="302" y="82" font-size="8.9" fill="#54493f">Execute inside a</text>
        <text x="302" y="95" font-size="8.9" fill="#54493f">locked sandbox.</text>

        <line x1="412" y1="79" x2="430" y2="79" stroke="#211a16" stroke-width="1.5" marker-end="url(#loop-arr)"/>

        <!-- Single Focal Rust Accent: Verify Gate -->
        <rect x="433" y="42" width="111" height="74" rx="6" fill="#fbf8f2" stroke="#9b4019" stroke-width="1.5"/>
        <rect x="441" y="50" width="22" height="16" rx="3" fill="#9b4019"/>
        <text x="452" y="61" text-anchor="middle" font-family="'JetBrains Mono', monospace" font-size="8.8" font-weight="500" fill="#fbf8f2">04</text>
        <text x="469" y="62" font-size="10.4" font-weight="500" fill="#211a16">Verify</text>
        <text x="441" y="82" font-size="8.9" fill="#54493f">Independent check</text>
        <text x="441" y="95" font-size="8.9" fill="#54493f">pass or retry loop.</text>

        <!-- Return Loop Path -->
        <path d="M488 117 V144 H74 V120" fill="none" stroke="#8f7d69" stroke-width="1.4" stroke-dasharray="4 3" marker-end="url(#loop-arr)"/>
        <rect x="190" y="133" width="180" height="20" rx="4" fill="#ece4d5" stroke="#dccfba"/>
        <text x="280" y="146.5" text-anchor="middle" font-family="'JetBrains Mono', monospace" font-size="8.8" font-weight="500" fill="#211a16">APPEND TOOL OUTPUT &amp; REPEAT</text>

        <!-- Divider -->
        <line x1="16" y1="166" x2="544" y2="166" stroke="#dccfba" stroke-width="1"/>
        <text x="16" y="185" font-family="'Fraunces', Georgia, serif" font-size="12" font-weight="400" fill="#211a16">2. Six Plain-English Building Blocks (No AI Jargon Required)</text>

        {"".join(cards)}
      </svg>
    </div>
    """


def _svg_six_hard_limits_matrix() -> str:
    """Slide 03: 6 Hard Limits SVG Matrix with custom geometric icons."""
    limits = [
        ("01", "Rework & Waiting", "Re-reading from line 1 costs 6.5x math;", "slow tasks idle 71% of worker machines."),
        ("02", "No Hard Wall", "Rules in one text stream suffer 38% escapes;", "outside-the-model walls cut escapes to 1.5%."),
        ("03", "Bad Grader Score", "Rubber-stamp graders read 78.2% raw score;", "15% false passes cap 64 retries at 60%."),
        ("04", "Missing Facts", "Parallel writers collide on shared files;", "tight turn limits force unreadable shorthand."),
        ("05", "Narrow Tries", "Keeping a broken first guess traps 5x retries;", "copying alone never teaches error recovery."),
        ("06", "Late Signal", "One pass/fail bit at step 40 hides early bugs;", "giant diffs stall human review queues."),
    ]
    icons = [
        '<circle cx="12" cy="12" r="7" fill="none" stroke="#211a16" stroke-width="1.5"/><polyline points="12,8 12,12 15,14" fill="none" stroke="#54493f" stroke-width="1.6"/>',
        '<rect x="5" y="6" width="14" height="12" rx="2" fill="none" stroke="#211a16" stroke-width="1.5"/><line x1="12" y1="6" x2="12" y2="18" stroke="#54493f" stroke-width="1.7"/>',
        '<polygon points="12,4.5 19.5,18 4.5,18" fill="#fbf8f2" stroke="#211a16" stroke-width="1.5"/><line x1="12" y1="9.5" x2="12" y2="13.5" stroke="#211a16" stroke-width="1.6"/><circle cx="12" cy="15.8" r="0.9" fill="#211a16"/>',
        '<circle cx="9" cy="12" r="4.5" fill="none" stroke="#211a16" stroke-width="1.5"/><circle cx="15" cy="12" r="4.5" fill="none" stroke="#54493f" stroke-width="1.5"/>',
        '<path d="M6 16c0-5 6-5 6-10M18 16c0-5-6-5-6-10" fill="none" stroke="#54493f" stroke-width="1.5"/><circle cx="12" cy="6" r="2.2" fill="#211a16"/>',
        '<line x1="5" y1="16" x2="19" y2="16" stroke="#54493f" stroke-width="1.5"/><circle cx="7" cy="16" r="2" fill="#8f7d69"/><circle cx="12" cy="16" r="2" fill="#54493f"/><circle cx="18" cy="16" r="2.5" fill="#211a16"/>',
    ]
    cells: list[str] = []
    col_x = [16, 288]
    row_y = [46, 150, 254]
    card_w, card_h = 256, 92

    for idx, (num, title, l1, l2) in enumerate(limits):
        cx = col_x[idx % 2]
        cy = row_y[idx // 2]
        top_bar = "#9b4019" if idx == 1 else "#3a2e26"
        cells.append(
            f'<rect x="{cx}" y="{cy}" width="{card_w}" height="{card_h}" rx="6" fill="#f4ede1" stroke="#dccfba" stroke-width="1.1"/>'
            f'<rect x="{cx}" y="{cy}" width="{card_w}" height="3" rx="1.5" fill="{top_bar}"/>'
            f'<rect x="{cx + 10}" y="{cy + 13}" width="26" height="26" rx="4" fill="#ece4d5" stroke="#dccfba" stroke-width="0.9"/>'
            f'<svg x="{cx + 12}" y="{cy + 15}" width="22" height="22" viewBox="0 0 24 24">{icons[idx]}</svg>'
            f'<text x="{cx + 44}" y="{cy + 24}" font-family="\'JetBrains Mono\', monospace" font-size="8.8" font-weight="500" fill="#54493f">LIMIT {num}</text>'
            f'<text x="{cx + 44}" y="{cy + 39}" font-family="\'Inter Tight\', sans-serif" font-size="11.5" font-weight="500" fill="#211a16">{html.escape(title)}</text>'
            f'<text x="{cx + 12}" y="{cy + 61}" font-family="\'Inter Tight\', sans-serif" font-size="9.3" fill="#54493f">{html.escape(l1)}</text>'
            f'<text x="{cx + 12}" y="{cy + 77}" font-family="\'Inter Tight\', sans-serif" font-size="9.3" fill="#54493f">{html.escape(l2)}</text>'
        )

    return f"""
    <div class="visual-card">
      <div class="visual-caption">Six physical and feedback bottlenecks that survive every model upgrade</div>
      <svg viewBox="0 0 560 362" class="deck-svg" font-family="'Inter Tight', sans-serif" role="img" aria-label="Six hard limits matrix with geometric icons">
        <rect x="0" y="0" width="560" height="362" rx="6" fill="#fbf8f2" stroke="#dccfba" stroke-width="1"/>
        <text x="16" y="27" font-family="'Fraunces', Georgia, serif" font-size="12" font-weight="400" fill="#211a16">Every Production Agent Failure Bottoms Out in Six Permanent Limits</text>
        {"".join(cells)}
      </svg>
    </div>
    """


def _svg_nine_fields_27_problems() -> str:
    """Slide 04: 9 Engineering Fields / 27 Open Problems 3x3 Frontier Grid."""
    fields = [
        ("F1", "Prompt & Memory", "Prefix freezes, time decay,", "and governed recall rules."),
        ("F2", "Tools & Sandboxes", "Host isolation, key brokers,", "and signed replay logs."),
        ("F3", "Multi-Agent Control", "Single-writer locks, leases,", "and conflict resolution."),
        ("F4", "Evals & Graders", "Balanced scores, false-pass", "ceilings, and fresh tests."),
        ("F5", "Search & Recovery", "Step verification, clean", "resets, and branch budgets."),
        ("F6", "Training & Logs", "Exact-ID history, parallel", "queues, and drift audits."),
        ("F7", "Human Review", "Small proof-carrying diffs", "and fast operator gates."),
        ("F8", "Serving & Pruning", "Split prompt/reply nodes", "and delete stale patches."),
        ("F9", "Team Contracts", "Plain-language specs and", "shared failure ledgers."),
    ]
    cells: list[str] = []
    col_x = [16, 196, 376]
    row_y = [46, 150, 254]
    w, h = 168, 94

    for idx, (code, title, l1, l2) in enumerate(fields):
        cx = col_x[idx % 3]
        cy = row_y[idx // 3]
        is_rust = code in ("F2", "F4", "F7")
        top_bar = "#9b4019" if is_rust else "#3a2e26"
        cells.append(
            f'<rect x="{cx}" y="{cy}" width="{w}" height="{h}" rx="6" fill="#f4ede1" stroke="#dccfba" stroke-width="1.1"/>'
            f'<rect x="{cx}" y="{cy}" width="{w}" height="3" rx="1.5" fill="{top_bar}"/>'
            f'<text x="{cx + 10}" y="{cy + 22}" font-family="\'JetBrains Mono\', monospace" font-size="10" font-weight="500" fill="#211a16">{code}</text>'
            f'<rect x="{cx + 84}" y="{cy + 10}" width="74" height="16" rx="3" fill="#ece4d5" stroke="#dccfba" stroke-width="0.7"/>'
            f'<text x="{cx + 121}" y="{cy + 21}" text-anchor="middle" font-family="\'JetBrains Mono\', monospace" font-size="8" font-weight="500" fill="#54493f">3 OPEN PROBS</text>'
            f'<text x="{cx + 10}" y="{cy + 43}" font-family="\'Inter Tight\', sans-serif" font-size="11" font-weight="500" fill="#211a16">{html.escape(title)}</text>'
            f'<text x="{cx + 10}" y="{cy + 62}" font-family="\'Inter Tight\', sans-serif" font-size="9.1" fill="#54493f">{html.escape(l1)}</text>'
            f'<text x="{cx + 10}" y="{cy + 77}" font-family="\'Inter Tight\', sans-serif" font-size="9.1" fill="#54493f">{html.escape(l2)}</text>'
        )

    return f"""
    <div class="visual-card">
      <div class="visual-caption">Nine areas of agent engineering and the unsolved problems inside each</div>
      <svg viewBox="0 0 560 364" class="deck-svg" font-family="'Inter Tight', sans-serif" role="img" aria-label="3 by 3 grid of 9 engineering fields covering 27 open problems">
        <rect x="0" y="0" width="560" height="364" rx="6" fill="#fbf8f2" stroke="#dccfba" stroke-width="1"/>
        <text x="16" y="27" font-family="'Fraunces', Georgia, serif" font-size="12" font-weight="400" fill="#211a16">Nine Domains of Agent Engineering</text>
        <text x="544" y="26" text-anchor="end" font-family="'JetBrains Mono', monospace" font-size="9" font-weight="500" fill="#54493f">THREE UNSOLVED PROBLEMS EACH</text>
        {"".join(cells)}
      </svg>
    </div>
    """


def _svg_startup_ecosystem_map() -> str:
    """Slide 06: 9-Category Startup Ecosystem Map (36 verified 2025-2026 startups)."""
    categories = [
        ("1. Memory & Context", ["Letta", "Mem0", "Zep", "Sentra"], False),
        ("2. Sandboxes & Exec", ["E2B", "Daytona", "Modal", "Runloop"], True),
        ("3. Orchestration", ["LangGraph", "CrewAI", "Temporal", "Google ADK"], False),
        ("4. Evals & Graders", ["Braintrust", "Langfuse", "Arize", "Promptfoo"], True),
        ("5. Coding Agents", ["Cursor", "Cognition", "Poolside", "Factory"], False),
        ("6. Post-Training Infra", ["Prime Intellect", "Tinker", "OpenPipe", "SkyRL"], False),
        ("7. Code Review Gates", ["Graphite", "CodeRabbit", "Greptile", "Qodo"], True),
        ("8. Model Serving", ["vLLM", "SGLang", "Fireworks", "Together"], False),
        ("9. Security & Walls", ["Lakera", "Protect AI", "Patronus", "CalypsoAI"], False),
    ]
    cells: list[str] = []
    col_x = [14, 202, 390]
    row_y = [46, 152, 258]
    w, h = 176, 96

    for idx, (cat, firms, is_rust) in enumerate(categories):
        cx = col_x[idx % 3]
        cy = row_y[idx // 3]
        top_bar = "#9b4019" if is_rust else "#3a2e26"

        chips: list[str] = []
        for f_idx, firm in enumerate(firms):
            fx = cx + 8 + (f_idx % 2) * 82
            fy = cy + 36 + (f_idx // 2) * 28
            chips.append(
                f'<rect x="{fx}" y="{fy}" width="78" height="22" rx="4" fill="#ece4d5" stroke="#dccfba" stroke-width="0.8"/>'
                f'<text x="{fx + 39}" y="{fy + 14.2}" text-anchor="middle" font-family="\'JetBrains Mono\', monospace" font-size="8.3" font-weight="500" fill="#211a16">{html.escape(firm)}</text>'
            )

        cells.append(
            f'<rect x="{cx}" y="{cy}" width="{w}" height="{h}" rx="6" fill="#f4ede1" stroke="#dccfba" stroke-width="1.1"/>'
            f'<rect x="{cx}" y="{cy}" width="{w}" height="3" rx="1.5" fill="{top_bar}"/>'
            f'<text x="{cx + 9}" y="{cy + 24}" font-family="\'Inter Tight\', sans-serif" font-size="10.2" font-weight="500" fill="#211a16">{html.escape(cat)}</text>'
            f'{"".join(chips)}'
        )

    return f"""
    <div class="visual-card">
      <div class="visual-caption">Active companies mapped across the nine layers of the agent stack</div>
      <svg viewBox="0 0 580 370" class="deck-svg" font-family="'Inter Tight', sans-serif" role="img" aria-label="Nine-category startup map listing 36 active AI agent companies">
        <rect x="0" y="0" width="580" height="370" rx="6" fill="#fbf8f2" stroke="#dccfba" stroke-width="1"/>
        <text x="16" y="27" font-family="'Fraunces', Georgia, serif" font-size="12" font-weight="400" fill="#211a16">Startup Capital Across Nine Agent Stack Layers</text>
        <text x="564" y="26" text-anchor="end" font-family="'JetBrains Mono', monospace" font-size="8.8" font-weight="500" fill="#54493f">VERIFIED 2025–2026 COMPANIES</text>
        {"".join(cells)}
      </svg>
    </div>
    """


def _svg_sandbox_quadrant() -> str:
    """Slide 07: 2x2 Competitive Quadrant SVG — Sandboxes (Containment vs Replayable Proof)."""
    return """
    <div class="visual-card">
      <div class="visual-caption">Fast isolation is crowded; isolation paired with signed replay proof is wide open</div>
      <svg viewBox="0 0 560 360" class="deck-svg" font-family="'Inter Tight', sans-serif" role="img" aria-label="2 by 2 quadrant plotting E2B, Daytona, Modal, and Runloop in Containment while Proof-Carrying Execution sits open in the top right">
        <defs>
          <marker id="q-arr" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto">
            <path d="M 0 1 L 10 5 L 0 9 z" fill="#211a16"/>
          </marker>
        </defs>
        <rect x="0" y="0" width="560" height="360" rx="6" fill="#fbf8f2" stroke="#dccfba" stroke-width="1"/>
        <text x="20" y="25" font-family="'Fraunces', Georgia, serif" font-size="12" font-weight="400" fill="#211a16">Sandboxes Solved Fast Isolation — Replayable Proof Remains Wide Open</text>

        <!-- Quadrant Backgrounds -->
        <rect x="64" y="42" width="232" height="136" rx="4" fill="#f4ede1" stroke="#dccfba"/>
        <rect x="304" y="42" width="236" height="136" rx="4" fill="#fbf8f2" stroke="#9b4019" stroke-width="1.4" stroke-dasharray="5 3"/>
        <rect x="64" y="186" width="232" height="126" rx="4" fill="#ece4d5" stroke="#dccfba"/>
        <rect x="304" y="186" width="236" height="126" rx="4" fill="#f4ede1" stroke="#dccfba"/>

        <!-- Axes -->
        <line x1="64" y1="312" x2="544" y2="312" stroke="#211a16" stroke-width="1.5" marker-end="url(#q-arr)"/>
        <line x1="64" y1="312" x2="64" y2="38" stroke="#211a16" stroke-width="1.5" marker-end="url(#q-arr)"/>
        <text x="304" y="334" text-anchor="middle" font-family="'JetBrains Mono', monospace" font-size="9.4" font-weight="500" fill="#211a16">REPLAYABLE PROOF, KEY BROKERING &amp; SIGNED AUDIT TRAIL &rarr;</text>
        <text x="24" y="178" text-anchor="middle" font-family="'JetBrains Mono', monospace" font-size="9.4" font-weight="500" fill="#211a16" transform="rotate(-90 24 178)">EXECUTION CONTAINMENT &amp; ISOLATION &rarr;</text>

        <!-- Quadrant Headers -->
        <text x="76" y="61" font-size="10.2" font-weight="500" fill="#211a16">Fast Containment Boxes</text>
        <text x="76" y="75" font-size="8.7" fill="#54493f">Isolated computer boxes · thin proof logs</text>

        <text x="316" y="61" font-size="9.6" font-weight="500" fill="#9b4019">Open Gap: Proof-Carrying Runs</text>
        <text x="316" y="76" font-size="8.8" fill="#54493f">Locked box + narrow key broker + signed replay</text>

        <text x="76" y="206" font-size="10.2" font-weight="500" fill="#54493f">Unboxed Prompt Scripts</text>
        <text x="76" y="221" font-size="8.8" fill="#54493f">Direct host access · 38% escape rate</text>
        <text x="76" y="235" font-size="8.8" fill="#54493f">Blocked by enterprise security teams</text>

        <text x="316" y="206" font-size="10.2" font-weight="500" fill="#54493f">Passive Observability Loggers</text>
        <text x="316" y="221" font-size="8.8" fill="#54493f">Records traces after the damage happens;</text>
        <text x="316" y="235" font-size="8.8" fill="#54493f">cannot stop an unsafe shell command live.</text>

        <!-- Startup Cluster in Top-Left -->
        <ellipse cx="176" cy="126" rx="88" ry="38" fill="#ece4d5" fill-opacity="0.7" stroke="#8f7d69" stroke-dasharray="3 2"/>

        <circle cx="122" cy="112" r="5" fill="#211a16"/>
        <text x="132" y="115" font-family="'JetBrains Mono', monospace" font-size="9.2" font-weight="500" fill="#211a16">E2B</text>

        <circle cx="196" cy="108" r="5" fill="#211a16"/>
        <text x="206" y="111" font-family="'JetBrains Mono', monospace" font-size="9.2" font-weight="500" fill="#211a16">Daytona</text>

        <circle cx="118" cy="144" r="5" fill="#211a16"/>
        <text x="128" y="147" font-family="'JetBrains Mono', monospace" font-size="9.2" font-weight="500" fill="#211a16">Modal</text>

        <circle cx="198" cy="142" r="5" fill="#211a16"/>
        <text x="208" y="145" font-family="'JetBrains Mono', monospace" font-size="9.2" font-weight="500" fill="#211a16">Runloop</text>

        <!-- Single Focal Rust Accent: Target Box in Top-Right -->
        <rect x="334" y="96" width="184" height="66" rx="6" fill="#9b4019"/>
        <text x="426" y="118" text-anchor="middle" font-size="10.6" font-weight="500" fill="#fbf8f2">Proof-Carrying Sandbox</text>
        <text x="426" y="135" text-anchor="middle" font-size="8.9" fill="#f4ede1">Exact input + command + output</text>
        <text x="426" y="149" text-anchor="middle" font-size="8.9" fill="#f4ede1">fingerprints sealed per tenant run</text>

        <text x="304" y="352" text-anchor="middle" font-size="9" fill="#54493f">Enterprise buyers pay durable margins when isolation and replayable audit proof ship as one unit.</text>
      </svg>
    </div>
    """


def _svg_memory_architectures() -> str:
    """Slide 08: Memory & Context Comparative Architecture SVG."""
    return """
    <div class="visual-card">
      <div class="visual-caption">From flat chat dumps to self-edited files to time-stamped, governed records</div>
      <svg viewBox="0 0 560 360" class="deck-svg" font-family="'Inter Tight', sans-serif" role="img" aria-label="Three-column comparison of Flat Notes, Self-Edited Files, and Time-Aware Governed Graph memory architectures">
        <rect x="0" y="0" width="560" height="360" rx="6" fill="#fbf8f2" stroke="#dccfba" stroke-width="1"/>
        <text x="16" y="25" font-family="'Fraunces', Georgia, serif" font-size="12" font-weight="400" fill="#211a16">Why Raw Chat History Breaks — and How Governed Memory Fixes Recall</text>

        <!-- Col 1: Flat Notes -->
        <rect x="16" y="42" width="168" height="248" rx="6" fill="#f4ede1" stroke="#dccfba" stroke-width="1.1"/>
        <rect x="16" y="42" width="168" height="28" rx="6" fill="#8f7d69"/>
        <text x="100" y="60" text-anchor="middle" font-family="'JetBrains Mono', monospace" font-size="9.8" font-weight="500" fill="#fbf8f2">1. FLAT NOTES</text>
        <rect x="28" y="84" width="144" height="18" rx="3" fill="#ece4d5"/>
        <text x="36" y="96" font-family="'JetBrains Mono', monospace" font-size="8.2" fill="#54493f">Turn 01: Old price $40</text>
        <rect x="28" y="108" width="144" height="18" rx="3" fill="#ece4d5"/>
        <text x="36" y="120" font-family="'JetBrains Mono', monospace" font-size="8.2" fill="#54493f">Turn 14: New price $55</text>
        <rect x="28" y="132" width="144" height="18" rx="3" fill="#ece4d5"/>
        <text x="36" y="144" font-family="'JetBrains Mono', monospace" font-size="8.2" fill="#54493f">Turn 29: Unrelated logs</text>
        <text x="28" y="172" font-size="9.4" font-weight="500" fill="#211a16">Failure Mode:</text>
        <text x="28" y="188" font-size="8.9" fill="#54493f">• Re-reads stale facts</text>
        <text x="28" y="203" font-size="8.9" fill="#54493f">• No expiry or ownership</text>
        <text x="28" y="218" font-size="8.9" fill="#54493f">• Cost grows every turn</text>
        <rect x="28" y="256" width="144" height="22" rx="4" fill="#ece4d5" stroke="#dccfba" stroke-width="0.8"/>
        <text x="100" y="270.5" text-anchor="middle" font-family="'JetBrains Mono', monospace" font-size="8.4" font-weight="500" fill="#54493f">AUDITABILITY: LOW</text>

        <!-- Col 2: Self-Edited Files -->
        <rect x="196" y="42" width="168" height="248" rx="6" fill="#f4ede1" stroke="#dccfba" stroke-width="1.2"/>
        <rect x="196" y="42" width="168" height="28" rx="6" fill="#54493f"/>
        <text x="280" y="60" text-anchor="middle" font-family="'JetBrains Mono', monospace" font-size="9.8" font-weight="500" fill="#fbf8f2">2. SELF-EDITED FILES</text>
        <rect x="208" y="84" width="144" height="30" rx="4" fill="#ece4d5" stroke="#dccfba"/>
        <text x="216" y="97" font-family="'JetBrains Mono', monospace" font-size="8.4" font-weight="500" fill="#211a16">memory/profile.md</text>
        <text x="216" y="109" font-size="8.2" fill="#54493f">Agent rewrites summary</text>
        <rect x="208" y="122" width="144" height="30" rx="4" fill="#ece4d5" stroke="#dccfba"/>
        <text x="216" y="135" font-family="'JetBrains Mono', monospace" font-size="8.4" font-weight="500" fill="#211a16">memory/tasks.md</text>
        <text x="216" y="147" font-size="8.2" fill="#54493f">Compact working notes</text>
        <text x="208" y="172" font-size="9.4" font-weight="500" fill="#211a16">Remaining Gap:</text>
        <text x="208" y="188" font-size="8.9" fill="#54493f">• Silent overwrites</text>
        <text x="208" y="203" font-size="8.9" fill="#54493f">• Weak multi-user walls</text>
        <text x="208" y="218" font-size="8.9" fill="#54493f">• No source hash trail</text>
        <rect x="208" y="256" width="144" height="22" rx="4" fill="#ece4d5" stroke="#dccfba" stroke-width="0.8"/>
        <text x="280" y="270.5" text-anchor="middle" font-family="'JetBrains Mono', monospace" font-size="8.4" font-weight="500" fill="#211a16">AUDITABILITY: MEDIUM</text>

        <!-- Col 3: Time-Aware Governed Graph (Single Focal Rust Pill) -->
        <rect x="376" y="42" width="168" height="248" rx="6" fill="#f4ede1" stroke="#3a2e26" stroke-width="1.3"/>
        <rect x="376" y="42" width="168" height="28" rx="6" fill="#3a2e26"/>
        <text x="460" y="60" text-anchor="middle" font-family="'JetBrains Mono', monospace" font-size="9.6" font-weight="500" fill="#fbf8f2">3. GOVERNED GRAPH</text>
        <!-- Mini Graph Nodes -->
        <circle cx="412" cy="100" r="14" fill="#ece4d5" stroke="#211a16" stroke-width="1.3"/>
        <text x="412" y="103" text-anchor="middle" font-family="'JetBrains Mono', monospace" font-size="8" font-weight="500" fill="#211a16">Fact</text>
        <line x1="426" y1="100" x2="452" y2="100" stroke="#54493f" stroke-width="1.4"/>
        <circle cx="468" cy="100" r="14" fill="#ece4d5" stroke="#211a16" stroke-width="1.3"/>
        <text x="468" y="103" text-anchor="middle" font-family="'JetBrains Mono', monospace" font-size="8" font-weight="500" fill="#211a16">Time</text>
        <line x1="482" y1="100" x2="504" y2="100" stroke="#54493f" stroke-width="1.4"/>
        <circle cx="518" cy="100" r="14" fill="#3a2e26"/>
        <text x="518" y="103" text-anchor="middle" font-family="'JetBrains Mono', monospace" font-size="8" font-weight="500" fill="#fbf8f2">Hash</text>

        <rect x="388" y="124" width="144" height="26" rx="4" fill="#ece4d5" stroke="#dccfba"/>
        <text x="460" y="140.5" text-anchor="middle" font-family="'JetBrains Mono', monospace" font-size="8.2" font-weight="500" fill="#211a16">Valid: Oct 2026 &rarr; Active</text>

        <text x="388" y="172" font-size="9.4" font-weight="500" fill="#211a16">Enterprise Controls:</text>
        <text x="388" y="188" font-size="8.9" fill="#54493f">• Valid-from / expiry dates</text>
        <text x="388" y="203" font-size="8.9" fill="#54493f">• Per-tenant read gates</text>
        <text x="388" y="218" font-size="8.9" fill="#54493f">• Pinned source spans</text>
        <rect x="388" y="256" width="144" height="22" rx="4" fill="#9b4019"/>
        <text x="460" y="270.5" text-anchor="middle" font-family="'JetBrains Mono', monospace" font-size="8.4" font-weight="500" fill="#fbf8f2">AUDITABILITY: HIGH</text>

        <!-- Bottom Takeaway Bar -->
        <rect x="16" y="304" width="528" height="42" rx="6" fill="#3a2e26"/>
        <text x="30" y="322" font-family="'JetBrains Mono', monospace" font-size="9.2" font-weight="500" fill="#e3b98f">ACTIVE STARTUPS: Letta · Mem0 · Zep · Sentra</text>
        <text x="30" y="337" font-size="9.1" fill="#fbf8f2">Open Whitespace: Cross-tool memory provenance with tenant-level deletion and conflict proof.</text>
      </svg>
    </div>
    """


def _svg_grader_reality_chart() -> str:
    """Slide 09: Grader Reality Chart SVG (78.2% Raw vs 0.000 Balanced + 15% False-Pass Ceiling at 60%)."""
    pts = [
        (68, 286, "1", "34%"),
        (134, 266, "2", "45%"),
        (200, 248, "4", "53%"),
        (266, 238, "8", "57%"),
        (332, 233, "16", "59%"),
        (398, 231, "32", "60%"),
        (464, 231, "64", "60%"),
    ]
    poly = " ".join(f"{x},{y}" for x, y, _, _ in pts)
    dots = "".join(
        f'<circle cx="{x}" cy="{y}" r="4.2" fill="#9b4019" stroke="#fbf8f2" stroke-width="1.3"/>'
        f'<text x="{x}" y="316" text-anchor="middle" font-family="\'JetBrains Mono\', monospace" font-size="8.8" fill="#54493f">{lbl}</text>'
        f'<text x="{x}" y="{y - 9}" text-anchor="middle" font-family="\'JetBrains Mono\', monospace" font-size="8.6" font-weight="500" fill="#211a16">{val}</text>'
        for x, y, lbl, val in pts
    )

    return f"""
    <div class="visual-card">
      <div class="visual-caption">Why raw pass rates mislead and sloppy graders cap retry spending at 60%</div>
      <svg viewBox="0 0 560 360" class="deck-svg" font-family="'Inter Tight', sans-serif" role="img" aria-label="Chart showing 78.2 percent raw accuracy versus 0.000 balanced score and 60 percent ceiling under a 15 percent false-pass grader">
        <rect x="0" y="0" width="560" height="360" rx="6" fill="#fbf8f2" stroke="#dccfba" stroke-width="1"/>

        <!-- Top Panel -->
        <text x="18" y="25" font-family="'Fraunces', Georgia, serif" font-size="11.8" font-weight="400" fill="#211a16">1. Rubber-Stamp Grader Trap (Approving Every Answer)</text>

        <text x="18" y="52" font-size="9.8" font-weight="500" fill="#54493f">Raw Accuracy Score</text>
        <rect x="152" y="38" width="290" height="20" rx="4" fill="#ece4d5"/>
        <rect x="152" y="38" width="227" height="20" rx="4" fill="#8f7d69"/>
        <text x="450" y="52" font-family="'JetBrains Mono', monospace" font-size="9.2" font-weight="500" fill="#211a16">78.2% (Misleading)</text>

        <text x="18" y="84" font-size="9.8" font-weight="500" fill="#211a16">Balanced Error Score</text>
        <rect x="152" y="70" width="290" height="20" rx="4" fill="#ece4d5" stroke="#dccfba" stroke-width="0.9"/>
        <rect x="152" y="70" width="6" height="20" rx="2" fill="#3a2e26"/>
        <text x="450" y="84" font-family="'JetBrains Mono', monospace" font-size="9.2" font-weight="500" fill="#211a16">0.000 (True Signal)</text>

        <rect x="18" y="102" width="524" height="24" rx="4" fill="#f4ede1" stroke="#dccfba"/>
        <text x="280" y="117.5" text-anchor="middle" font-size="9.2" fill="#54493f">A checker that says "pass" to every submission scores 78.2% raw on skewed data but catches zero bugs.</text>

        <line x1="18" y1="140" x2="542" y2="140" stroke="#dccfba" stroke-width="1"/>

        <!-- Bottom Panel: Single Focal Rust Accent on the 60% Ceiling Curve -->
        <text x="18" y="162" font-family="'Fraunces', Georgia, serif" font-size="11.8" font-weight="400" fill="#211a16">2. 15% False-Pass Grader Caps 64 Retries at a 60% Ceiling</text>

        <!-- Gridlines -->
        <line x1="56" y1="180" x2="520" y2="180" stroke="#dccfba" stroke-dasharray="3 3"/>
        <line x1="56" y1="231" x2="520" y2="231" stroke="#9b4019" stroke-width="1.3" stroke-dasharray="5 3"/>
        <line x1="56" y1="300" x2="520" y2="300" stroke="#211a16" stroke-width="1.4"/>
        <line x1="56" y1="176" x2="56" y2="300" stroke="#211a16" stroke-width="1.4"/>

        <text x="48" y="184" text-anchor="end" font-family="'JetBrains Mono', monospace" font-size="8.8" fill="#54493f">100%</text>
        <text x="48" y="235" text-anchor="end" font-family="'JetBrains Mono', monospace" font-size="8.8" font-weight="500" fill="#9b4019">60%</text>
        <text x="48" y="303" text-anchor="end" font-family="'JetBrains Mono', monospace" font-size="8.8" fill="#54493f">0%</text>

        <!-- Ceiling Callout -->
        <rect x="336" y="186" width="182" height="32" rx="4" fill="#f4ede1" stroke="#dccfba"/>
        <text x="427" y="200" text-anchor="middle" font-family="'JetBrains Mono', monospace" font-size="8.8" font-weight="500" fill="#211a16">HARD 60% VERIFIED CEILING</text>
        <text x="427" y="212" text-anchor="middle" font-size="8.4" fill="#54493f">Extra retries pick false passes</text>

        <polyline fill="none" stroke="#9b4019" stroke-width="2.4" points="{poly}"/>
        {dots}
        <text x="288" y="335" text-anchor="middle" font-family="'JetBrains Mono', monospace" font-size="9" font-weight="500" fill="#54493f">NUMBER OF PARALLEL RETRIES (1 TO 64 ATTEMPTS)</text>
        <text x="288" y="351" text-anchor="middle" font-size="8.9" fill="#54493f">Spending 64x more compute cannot beat a sloppy checker; fix the grader first.</text>
      </svg>
    </div>
    """


def _svg_training_serving_economics() -> str:
    """Slide 10: Sense-to-Silicon AI Hardware Analysis (Prefill vs Decode Silicon Split)."""
    diagram = svg_s2s_ai_hardware_silicon_diagram()
    diagram = diagram.replace(' xmlns="http://www.w3.org/2000/svg"', "")
    diagram = diagram.replace("<svg ", '<svg class="deck-svg" ', 1)
    return f"""
    <div class="visual-card">
      <div class="visual-caption">Why agent workloads split into compute-bound reading chips and memory-bound writing chips</div>
      {diagram}
    </div>
    """


def _svg_human_review_control() -> str:
    """Slide 11: Human Review & Multi-Agent Control 2-Panel Diagram SVG."""
    return """
    <div class="visual-card">
      <div class="visual-caption">Parallel writers collide on shared files; read-only scouts plus one writer restore speed</div>
      <svg viewBox="0 0 560 360" class="deck-svg" font-family="'Inter Tight', sans-serif" role="img" aria-label="Two-panel comparison of parallel multi-agent clashes versus single writer with small proof-carrying diffs">
        <defs>
          <marker id="hr-dark" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto">
            <path d="M 0 1 L 10 5 L 0 9 z" fill="#211a16"/>
          </marker>
          <marker id="hr-muted" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto">
            <path d="M 0 1 L 10 5 L 0 9 z" fill="#54493f"/>
          </marker>
        </defs>
        <rect x="0" y="0" width="560" height="360" rx="6" fill="#fbf8f2" stroke="#dccfba" stroke-width="1"/>

        <!-- Left Panel: Broken Parallel Clashes -->
        <rect x="16" y="18" width="254" height="324" rx="6" fill="#f4ede1" stroke="#dccfba" stroke-width="1.2"/>
        <rect x="16" y="18" width="254" height="32" rx="6" fill="#8f7d69"/>
        <text x="143" y="38.5" text-anchor="middle" font-family="'JetBrains Mono', monospace" font-size="9.8" font-weight="500" fill="#fbf8f2">BROKEN: PARALLEL WRITERS CLASH</text>

        <rect x="30" y="68" width="66" height="32" rx="4" fill="#ece4d5" stroke="#dccfba"/>
        <text x="63" y="88" text-anchor="middle" font-family="'JetBrains Mono', monospace" font-size="8.8" font-weight="500" fill="#211a16">Agent A</text>
        <rect x="110" y="68" width="66" height="32" rx="4" fill="#ece4d5" stroke="#dccfba"/>
        <text x="143" y="88" text-anchor="middle" font-family="'JetBrains Mono', monospace" font-size="8.8" font-weight="500" fill="#211a16">Agent B</text>
        <rect x="190" y="68" width="66" height="32" rx="4" fill="#ece4d5" stroke="#dccfba"/>
        <text x="223" y="88" text-anchor="middle" font-family="'JetBrains Mono', monospace" font-size="8.8" font-weight="500" fill="#211a16">Agent C</text>

        <line x1="63" y1="100" x2="128" y2="136" stroke="#54493f" stroke-width="1.5" marker-end="url(#hr-muted)"/>
        <line x1="143" y1="100" x2="143" y2="134" stroke="#54493f" stroke-width="1.5" marker-end="url(#hr-muted)"/>
        <line x1="223" y1="100" x2="158" y2="136" stroke="#54493f" stroke-width="1.5" marker-end="url(#hr-muted)"/>

        <rect x="46" y="140" width="194" height="50" rx="6" fill="#ece4d5" stroke="#8f7d69" stroke-width="1.1"/>
        <text x="143" y="161" text-anchor="middle" font-size="10.2" font-weight="500" fill="#211a16">Shared File Collision</text>
        <text x="143" y="177" text-anchor="middle" font-size="8.8" fill="#54493f">Overwritten edits &amp; broken imports</text>

        <line x1="143" y1="191" x2="143" y2="216" stroke="#54493f" stroke-width="1.5" marker-end="url(#hr-muted)"/>

        <rect x="36" y="220" width="214" height="50" rx="6" fill="#ece4d5" stroke="#dccfba"/>
        <text x="143" y="240" text-anchor="middle" font-size="10" font-weight="500" fill="#211a16">1,800-Line Unverified Diff</text>
        <text x="143" y="256" text-anchor="middle" font-size="8.8" fill="#54493f">No test logs · human queue stalls</text>

        <rect x="36" y="286" width="214" height="40" rx="4" fill="#54493f"/>
        <text x="143" y="303" text-anchor="middle" font-family="'JetBrains Mono', monospace" font-size="9" font-weight="500" fill="#fbf8f2">RESULT: REVIEW BOTTLENECK</text>
        <text x="143" y="317" text-anchor="middle" font-size="8.6" fill="#ece4d5">Engineers spend hours untangling code</text>

        <!-- Right Panel: Working Single Writer + Proof Diffs (Single Focal Rust Outcome Pill) -->
        <rect x="290" y="18" width="254" height="324" rx="6" fill="#f4ede1" stroke="#3a2e26" stroke-width="1.3"/>
        <rect x="290" y="18" width="254" height="32" rx="6" fill="#3a2e26"/>
        <text x="417" y="38.5" text-anchor="middle" font-family="'JetBrains Mono', monospace" font-size="9.8" font-weight="500" fill="#fbf8f2">WORKING: SINGLE WRITER + PROOF</text>

        <rect x="304" y="68" width="66" height="32" rx="4" fill="#fbf8f2" stroke="#dccfba"/>
        <text x="337" y="82" text-anchor="middle" font-family="'JetBrains Mono', monospace" font-size="8.4" font-weight="500" fill="#211a16">Scout 1</text>
        <text x="337" y="94" text-anchor="middle" font-size="7.8" fill="#54493f">Read-only</text>

        <rect x="384" y="68" width="66" height="32" rx="4" fill="#fbf8f2" stroke="#dccfba"/>
        <text x="417" y="82" text-anchor="middle" font-family="'JetBrains Mono', monospace" font-size="8.4" font-weight="500" fill="#211a16">Scout 2</text>
        <text x="417" y="94" text-anchor="middle" font-size="7.8" fill="#54493f">Read-only</text>

        <rect x="464" y="68" width="66" height="32" rx="4" fill="#fbf8f2" stroke="#dccfba"/>
        <text x="497" y="82" text-anchor="middle" font-family="'JetBrains Mono', monospace" font-size="8.4" font-weight="500" fill="#211a16">Scout 3</text>
        <text x="497" y="94" text-anchor="middle" font-size="7.8" fill="#54493f">Read-only</text>

        <line x1="337" y1="100" x2="402" y2="136" stroke="#211a16" stroke-width="1.5" marker-end="url(#hr-dark)"/>
        <line x1="417" y1="100" x2="417" y2="134" stroke="#211a16" stroke-width="1.5" marker-end="url(#hr-dark)"/>
        <line x1="497" y1="100" x2="432" y2="136" stroke="#211a16" stroke-width="1.5" marker-end="url(#hr-dark)"/>

        <rect x="320" y="140" width="194" height="50" rx="6" fill="#3a2e26"/>
        <text x="417" y="161" text-anchor="middle" font-size="10.2" font-weight="500" fill="#fbf8f2">Single Serialized Writer</text>
        <text x="417" y="177" text-anchor="middle" font-size="8.8" fill="#e3b98f">One lock · runs checks in sandbox</text>

        <line x1="417" y1="191" x2="417" y2="216" stroke="#211a16" stroke-width="1.5" marker-end="url(#hr-dark)"/>

        <rect x="310" y="220" width="214" height="50" rx="6" fill="#fbf8f2" stroke="#3a2e26" stroke-width="1.2"/>
        <text x="417" y="240" text-anchor="middle" font-size="10" font-weight="500" fill="#211a16">120-Line Proof-Carrying Diff</text>
        <text x="417" y="256" text-anchor="middle" font-size="8.8" fill="#54493f">Exact tests + fingerprints attached</text>

        <rect x="310" y="286" width="214" height="40" rx="4" fill="#9b4019"/>
        <text x="417" y="303" text-anchor="middle" font-family="'JetBrains Mono', monospace" font-size="9" font-weight="500" fill="#fbf8f2">RESULT: FAST HUMAN SIGN-OFF</text>
        <text x="417" y="317" text-anchor="middle" font-size="8.6" fill="#f4ede1">Reviewers verify facts in minutes</text>
      </svg>
    </div>
    """


def _svg_whitespace_heatmap() -> str:
    """Slide 13: 9x4 Whitespace & Crowding Heatmap SVG."""
    rows = [
        ("1. Memory & Context", "Med", "High", "High", "High"),
        ("2. Sandboxes & Exec", "Med", "High", "High", "Open"),
        ("3. Orchestration", "High", "Med", "Low", "Low"),
        ("4. Evals & Graders", "High", "High", "High", "Open"),
        ("5. Coding Agents", "High", "High", "Med", "Med"),
        ("6. Post-Training Infra", "Med", "High", "High", "High"),
        ("7. Code Review Gates", "Med", "High", "High", "Open"),
        ("8. Model Serving", "High", "Med", "Low", "Low"),
        ("9. Security & Walls", "Med", "High", "High", "Open"),
    ]
    style_map = {
        "Low": ("#ece4d5", "#54493f"),
        "Med": ("#dccfba", "#211a16"),
        "High": ("#3a2e26", "#fbf8f2"),
        "Open": ("#9b4019", "#fbf8f2"),
    }
    col_x = [178, 276, 374, 472]
    col_w = 90
    row_h = 28
    y0 = 64

    grid_svg: list[str] = []
    for r_idx, (cat, c1, c2, c3, c4) in enumerate(rows):
        ry = y0 + r_idx * (row_h + 3)
        row_bg = "#f4ede1" if r_idx % 2 == 0 else "#fbf8f2"
        grid_svg.append(
            f'<rect x="14" y="{ry}" width="158" height="{row_h}" rx="4" fill="{row_bg}" stroke="#dccfba"/>'
            f'<text x="22" y="{ry + 17.5}" font-family="\'Inter Tight\', sans-serif" font-size="9.5" font-weight="500" fill="#211a16">{html.escape(cat)}</text>'
        )
        for c_idx, val in enumerate((c1, c2, c3, c4)):
            fill, fg = style_map[val]
            grid_svg.append(
                f'<rect x="{col_x[c_idx]}" y="{ry}" width="{col_w}" height="{row_h}" rx="4" fill="{fill}"/>'
                f'<text x="{col_x[c_idx] + col_w / 2:.1f}" y="{ry + 17.5}" text-anchor="middle" font-family="\'JetBrains Mono\', monospace" font-size="9" font-weight="500" fill="{fg}">{val}</text>'
            )

    return f"""
    <div class="visual-card">
      <div class="visual-caption">Where startups crowd in vs. where hard problems remain unsolved</div>
      <svg viewBox="0 0 580 374" class="deck-svg" font-family="'Inter Tight', sans-serif" role="img" aria-label="9 by 4 heatmap comparing startup crowding, limit severity, margin durability, and open whitespace">
        <rect x="0" y="0" width="580" height="374" rx="6" fill="#fbf8f2" stroke="#dccfba" stroke-width="1"/>
        <text x="16" y="25" font-family="'Fraunces', Georgia, serif" font-size="12" font-weight="400" fill="#211a16">Where Capital Is Crowded vs. Where Hard Problems Stay Open</text>

        <!-- Column Headers -->
        <text x="22" y="51" font-family="'JetBrains Mono', monospace" font-size="8.8" font-weight="500" fill="#54493f">STACK CATEGORY</text>
        <text x="223" y="51" text-anchor="middle" font-family="'JetBrains Mono', monospace" font-size="8.8" font-weight="500" fill="#54493f">CROWDING</text>
        <text x="321" y="51" text-anchor="middle" font-family="'JetBrains Mono', monospace" font-size="8.8" font-weight="500" fill="#54493f">LIMIT PAIN</text>
        <text x="419" y="51" text-anchor="middle" font-family="'JetBrains Mono', monospace" font-size="8.8" font-weight="500" fill="#54493f">MARGIN MOAT</text>
        <text x="517" y="51" text-anchor="middle" font-family="'JetBrains Mono', monospace" font-size="8.8" font-weight="500" fill="#9b4019">OPEN GAP</text>

        {"".join(grid_svg)}

        <!-- Legend -->
        <rect x="14" y="346" width="12" height="12" rx="2" fill="#ece4d5" stroke="#dccfba" stroke-width="0.7"/>
        <text x="31" y="356" font-family="'JetBrains Mono', monospace" font-size="8.6" fill="#54493f">Low</text>
        <rect x="66" y="346" width="12" height="12" rx="2" fill="#dccfba"/>
        <text x="83" y="356" font-family="'JetBrains Mono', monospace" font-size="8.6" fill="#54493f">Med</text>
        <rect x="118" y="346" width="12" height="12" rx="2" fill="#3a2e26"/>
        <text x="135" y="356" font-family="'JetBrains Mono', monospace" font-size="8.6" fill="#211a16">High</text>
        <rect x="174" y="346" width="12" height="12" rx="2" fill="#9b4019"/>
        <text x="191" y="356" font-family="'JetBrains Mono', monospace" font-size="8.6" font-weight="500" fill="#211a16">Open Whitespace (High-Margin Gap)</text>
      </svg>
    </div>
    """


def _svg_uspto_patent_surge() -> str:
    """Slide 14: U.S. Patent Office Text-and-Image AI Patent Surge Chart SVG + Top Filers + 6 Real Patent Clusters."""
    bars_data = [
        ("2023", 939, "#8f7d69"),
        ("2024", 1141, "#54493f"),
        ("2025", 2754, "#3a2e26"),
        ("Jan–Oct 26", 4187, "#9b4019"),
    ]
    bars_svg: list[str] = []
    base_y = 178
    max_val = 4187.0
    max_h = 110.0
    for idx, (yr, val, color) in enumerate(bars_data):
        bx = 34 + idx * 72
        bh = (val / max_val) * max_h
        by = base_y - bh
        bars_svg.append(
            f'<rect x="{bx}" y="{by:.1f}" width="46" height="{bh:.1f}" rx="3" fill="{color}"/>'
            f'<text x="{bx + 23}" y="{by - 6:.1f}" text-anchor="middle" font-family="\'JetBrains Mono\', monospace" font-size="9" font-weight="500" fill="{color}">{val:,}</text>'
            f'<text x="{bx + 23}" y="{base_y + 15}" text-anchor="middle" font-family="\'JetBrains Mono\', monospace" font-size="8.4" fill="#54493f">{yr}</text>'
        )

    filers = [
        ("SAP", 35, "#3a2e26"),
        ("Google", 35, "#54493f"),
        ("IBM", 33, "#8f7d69"),
    ]
    filer_svg: list[str] = []
    for idx, (name, cnt, color) in enumerate(filers):
        fy = 84 + idx * 32
        fw = int((cnt / 35.0) * 110)
        filer_svg.append(
            f'<text x="350" y="{fy + 12}" font-family="\'Inter Tight\', sans-serif" font-size="9.5" font-weight="500" fill="#211a16">{name}</text>'
            f'<rect x="404" y="{fy}" width="110" height="16" rx="3" fill="#ece4d5"/>'
            f'<rect x="404" y="{fy}" width="{fw}" height="16" rx="3" fill="{color}"/>'
            f'<text x="522" y="{fy + 12}" font-family="\'JetBrains Mono\', monospace" font-size="9.2" font-weight="500" fill="#211a16">{cnt}</text>'
        )

    clusters = [
        ("US12412138B1", "Agent Tool Routing"),
        ("US12450494B1", "Multi-Agent Memory"),
        ("US12111859B2", "Prompt Guardrail Gate"),
        ("US12346713B1", "Execution Isolation"),
        ("US20250165890A1", "Automated Eval Loop"),
        ("US20260017525A1", "Workflow Audit Log"),
    ]
    cluster_svg: list[str] = []
    for idx, (pat_id, topic) in enumerate(clusters):
        cx = 16 + (idx % 3) * 184
        cy = 248 + (idx // 3) * 52
        is_frontier = idx in (3, 5)
        accent_bar = (
            f'<rect x="{cx}" y="{cy}" width="3.5" height="44" rx="1.5" fill="#9b4019"/>'
            if is_frontier
            else ""
        )
        cluster_svg.append(
            f'<rect x="{cx}" y="{cy}" width="176" height="44" rx="5" fill="#f4ede1" stroke="#dccfba" stroke-width="1.1"/>'
            f'{accent_bar}'
            f'<text x="{cx + 12}" y="{cy + 18}" font-family="\'JetBrains Mono\', monospace" font-size="9.1" font-weight="500" fill="#211a16">{pat_id}</text>'
            f'<text x="{cx + 12}" y="{cy + 34}" font-family="\'Inter Tight\', sans-serif" font-size="8.8" fill="#54493f">{html.escape(topic)}</text>'
        )

    return f"""
    <div class="visual-card">
      <div class="visual-caption">U.S. text-and-image AI filings from 2023 to October 2026, top filers, and active clusters</div>
      <svg viewBox="0 0 580 368" class="deck-svg" font-family="'Inter Tight', sans-serif" role="img" aria-label="U.S. Patent Office text-and-image AI filings surging from 939 in 2023 to 4187 in Jan-Oct 2026, top filers SAP, Google, IBM, and six active patent clusters">
        <rect x="0" y="0" width="580" height="368" rx="6" fill="#fbf8f2" stroke="#dccfba" stroke-width="1"/>

        <!-- Top Left: Bar Chart (Single Focal Rust Bar for Jan-Oct 26) -->
        <text x="16" y="25" font-family="'Fraunces', Georgia, serif" font-size="11.6" font-weight="400" fill="#211a16">U.S. Text-and-Image AI Filings (2023–26)</text>
        <rect x="16" y="34" width="96" height="20" rx="4" fill="#ece4d5" stroke="#dccfba"/>
        <text x="64" y="47.5" text-anchor="middle" font-family="'JetBrains Mono', monospace" font-size="8.6" font-weight="500" fill="#211a16">+84% / YEAR</text>
        <rect x="118" y="34" width="124" height="20" rx="4" fill="#ece4d5" stroke="#dccfba"/>
        <text x="180" y="47.5" text-anchor="middle" font-family="'JetBrains Mono', monospace" font-size="8.6" font-weight="500" fill="#211a16">9.99% PEAK SHARE</text>

        <line x1="22" y1="178" x2="318" y2="178" stroke="#211a16" stroke-width="1.4"/>
        {"".join(bars_svg)}

        <!-- Top Right: Top 2026 AI Text Model Filers -->
        <rect x="336" y="18" width="228" height="178" rx="6" fill="#f4ede1" stroke="#dccfba"/>
        <text x="350" y="40" font-family="'Fraunces', Georgia, serif" font-size="11" font-weight="400" fill="#211a16">Top 2026 AI Text Model Filers</text>
        <text x="350" y="56" font-size="8.8" fill="#54493f">Enterprise incumbents filing early claims</text>
        {"".join(filer_svg)}
        <text x="350" y="182" font-size="8.6" fill="#54493f">Claims focus on routing &amp; basic prompts</text>

        <!-- Bottom: Active Claim Clusters -->
        <line x1="16" y1="212" x2="564" y2="212" stroke="#dccfba" stroke-width="1"/>
        <text x="16" y="234" font-family="'Fraunces', Georgia, serif" font-size="11.2" font-weight="400" fill="#211a16">Inspected U.S. Patent Office Active Claim Clusters</text>
        <text x="564" y="234" text-anchor="end" font-family="'JetBrains Mono', monospace" font-size="8.3" font-weight="500" fill="#54493f">LEFT BAR = PROOF &amp; ISOLATION FRONTIER</text>
        {"".join(cluster_svg)}
      </svg>
    </div>
    """


def _svg_strategic_playbook() -> str:
    """Slide 18: 3-Column Strategic Playbook SVG (For Founders, Buyers, Investors)."""
    cols = [
        (
            "For Founders",
            "#9b4019",
            "#3a2e26",
            [
                ("01", "Own a Hard Limit", "Build where model scale", "cannot erase the wall."),
                ("02", "Ship Proof Bundles", "Pair every action with", "signed test replay logs."),
                ("03", "File System Patents", "Patent deterministic walls,", "not fragile prompt text."),
            ],
            "WIN: COMPOUNDING TRUST",
        ),
        (
            "For Enterprise Buyers",
            "#3a2e26",
            "#3a2e26",
            [
                ("01", "Demand Hard Walls", "Require locked sandboxes", "and narrow key brokers."),
                ("02", "Audit the Grader", "Reject raw accuracy; ask", "for balanced error scores."),
                ("03", "Start Read-Only", "Move to capped writes", "only after replay proof."),
            ],
            "WIN: ZERO UNAPPROVED WRITES",
        ),
        (
            "For Investors",
            "#54493f",
            "#54493f",
            [
                ("01", "Avoid Thin Wrappers", "Skip prompt screens lost", "in the next model release."),
                ("02", "Back Whitespace", "Fund proof-carrying exec,", "graders, and diff gates."),
                ("03", "Price Lock-In", "Value owned run ledgers", "that survive model swaps."),
            ],
            "WIN: DURABLE GROSS MARGIN",
        ),
    ]
    col_svg: list[str] = []
    col_x = [16, 196, 376]
    for idx, (title, header_bg, badge_bg, items, footer) in enumerate(cols):
        cx = col_x[idx]
        rows_svg: list[str] = []
        for r_idx, (num, head, l1, l2) in enumerate(items):
            ry = 82 + r_idx * 70
            rows_svg.append(
                f'<rect x="{cx + 8}" y="{ry}" width="152" height="60" rx="5" fill="#fbf8f2" stroke="#dccfba"/>'
                f'<rect x="{cx + 14}" y="{ry + 8}" width="20" height="15" rx="3" fill="#ece4d5"/>'
                f'<text x="{cx + 24}" y="{ry + 18.5}" text-anchor="middle" font-family="\'JetBrains Mono\', monospace" font-size="8.2" font-weight="500" fill="#211a16">{num}</text>'
                f'<text x="{cx + 40}" y="{ry + 19}" font-family="\'Inter Tight\', sans-serif" font-size="9.5" font-weight="500" fill="#211a16">{html.escape(head)}</text>'
                f'<text x="{cx + 14}" y="{ry + 36}" font-family="\'Inter Tight\', sans-serif" font-size="8.5" fill="#54493f">{html.escape(l1)}</text>'
                f'<text x="{cx + 14}" y="{ry + 49}" font-family="\'Inter Tight\', sans-serif" font-size="8.5" fill="#54493f">{html.escape(l2)}</text>'
            )
        col_svg.append(
            f'<rect x="{cx}" y="40" width="168" height="298" rx="6" fill="#f4ede1" stroke="#dccfba" stroke-width="1.2"/>'
            f'<rect x="{cx}" y="40" width="168" height="32" rx="6" fill="{header_bg}"/>'
            f'<text x="{cx + 84}" y="60.5" text-anchor="middle" font-family="\'Inter Tight\', sans-serif" font-size="10.6" font-weight="500" fill="#fbf8f2">{html.escape(title)}</text>'
            f'{"".join(rows_svg)}'
            f'<rect x="{cx + 8}" y="298" width="152" height="28" rx="4" fill="{badge_bg}"/>'
            f'<text x="{cx + 84}" y="315.5" text-anchor="middle" font-family="\'JetBrains Mono\', monospace" font-size="7.9" font-weight="500" fill="#e3b98f">{html.escape(footer)}</text>'
        )

    return f"""
    <div class="visual-card">
      <div class="visual-caption">Practical decisions for founders, enterprise buyers, and investors over the next four years</div>
      <svg viewBox="0 0 560 356" class="deck-svg" font-family="'Inter Tight', sans-serif" role="img" aria-label="Three-column strategic playbook for founders, enterprise buyers, and investors">
        <rect x="0" y="0" width="560" height="356" rx="6" fill="#fbf8f2" stroke="#dccfba" stroke-width="1"/>
        <text x="16" y="25" font-family="'Fraunces', Georgia, serif" font-size="12" font-weight="400" fill="#211a16">Actionable Decisions for the 2026–2030 Agent Infrastructure Cycle</text>
        {"".join(col_svg)}
      </svg>
    </div>
    """


# ---------------------------------------------------------------------------
# 18-Slide Keynote Narrative Definition
# ---------------------------------------------------------------------------


def build_landscape_slides() -> list[dict[str, Any]]:
    return [
        # ---------------- SECTION 1: THE PROBLEM (Slides 01-04) ----------------
        {
            "act": "The Problem",
            "icon": "compass",
            "kicker": "Market Reality · Proof Over Fluency",
            "title": "Fluent AI Demos Break at Work Without Verifiable Control",
            "thesis": "Fluency is now abundant; the next five years of durable enterprise value belong to systems that prove multi-step actions stayed safe and accurate.",
            "bullets": [
                "Across 9 engineering fields, 36 active startups, and 4,187 Jan–Oct 2026 U.S. Patent Office text-and-image AI filings, capital crowds demos while control layers stay open.",
                "Every production agent failure traces back to 6 permanent system limits that larger model weights cannot repeal alone.",
                "This briefing maps the full landscape from first principles so founders, buyers, and investors separate thin wrappers from compounding moats.",
            ],
            "deep_why": "Why do billions in AI model investment still leave enterprise teams unable to trust automated multi-step software workers?",
            "stat_value": "Proof beats fluency",
            "stat_label": "Fluent text is common; enterprise buyers pay for actions they can verify",
            "visual_html": render_embedded_image_card(
                "landscape-startup-ecosystem-25d.jpg",
                "2.5D Sense-to-Silicon map of the AI agent startup ecosystem across research, infrastructure, and open gaps",
                "Where startups crowd around demos while hard control problems stay open",
            ),
            "notes": "Set the frame clearly: this briefing avoids hype and jargon. We trace every startup category and patent cluster back to concrete system limits.",
        },
        {
            "act": "The Problem",
            "icon": "loop",
            "kicker": "Core Mechanism · Four-Step Loop",
            "title": "Every AI Agent Runs as a Four-Step Software Loop",
            "thesis": "An AI agent is not a mysterious mind; it is a four-step software loop pairing a text-predicting model with locked tools and independent checks.",
            "bullets": [
                "Each turn sends a working block of rules, history, and tool output to the model, which selects one structured command.",
                "That command runs inside an isolated computer box so a mistake cannot touch production files, billing records, or private keys.",
                "An independent checker grades the resulting files or numbers; the loop repeats until checks pass or a human approves the proof bundle.",
            ],
            "deep_why": "Which part of the four-step loop actually causes production failures when a team moves from single-turn chat to multi-step work?",
            "stat_value": "Read, act, isolate, check",
            "stat_label": "Every automated worker repeats these four steps until checks pass",
            "visual_html": _svg_agent_loop_and_primer(),
            "notes": "Use this slide to level-set mixed executive and technical rooms. Remind the audience they can press G at any time to open the plain-English glossary.",
        },
        {
            "act": "The Problem",
            "icon": "limits",
            "kicker": "Systems Laws · Six Hard Limits",
            "title": "Six Engineering Walls That Bigger Models Cannot Erase",
            "thesis": "Bigger models improve single-step text replies, yet six physical, security, and feedback limits remain permanent systems engineering laws.",
            "bullets": [
                "Rework & Waiting and No Hard Wall persist whenever changing line 1 forces 6.5x repeated math or rules share one stream with hostile text.",
                "Bad Grader Score and Late Signal persist whenever rubber-stamp checkers report 78.2% raw scores or teams wait until step 40 to inspect work.",
                "Missing Facts and Narrow Tries persist whenever parallel writers overwrite shared files or retries keep a broken first guess in view.",
            ],
            "deep_why": "Why do these six limits survive every frontier model release instead of disappearing with the next generation of model weights?",
            "stat_value": "6.5× rework · 38% escapes",
            "stat_label": "Measured penalties when teams rely on bigger weights instead of hard rules",
            "visual_html": _svg_six_hard_limits_matrix(),
            "notes": "Anchor the room here: every startup valuation and patent claim in the rest of this deck succeeds or fails based on which of these six limits it removes.",
        },
        {
            "act": "The Problem",
            "icon": "grid9",
            "kicker": "Field Map · Nine Engineering Domains",
            "title": "Nine Engineering Domains Hold Twenty-Seven Unsolved Agent Problems",
            "thesis": "Production agent reliability decomposes cleanly into nine engineering domains, each carrying three unsolved problems across current research.",
            "bullets": [
                "Execution domains (F1–F3) govern memory recall, locked tool isolation, and single-writer locks across cooperating software workers.",
                "Verification domains (F4–F6) govern balanced graders, branch recovery search, and exact word-piece training logs without silent drift.",
                "Operations domains (F7–F9) govern small human review diffs, split prompt-and-reply serving, and plain-language team contracts.",
            ],
            "deep_why": "How do 27 separate academic and lab bottlenecks collapse into a single buildable systems roadmap?",
            "stat_value": "Isolation, grading & review",
            "stat_label": "Three stack domains where unresolved enterprise gaps remain widest",
            "visual_html": _svg_nine_fields_27_problems(),
            "notes": "Highlight the burnt-rust accent bars (F2 Tools & Sandboxes, F4 Evals & Graders, F7 Human Review) — these three domains hold the widest commercial whitespace.",
        },
        # ---------------- SECTION 2: STARTUPS (Slides 05-08) ----------------
        {
            "act": "Startups",
            "icon": "bridge_lab",
            "kicker": "Research to Production · Handoff Gap",
            "title": "Why Clean Research Benchmarks Fail in Multi-Tenant Work",
            "thesis": "Academic papers prove narrow mechanisms on clean benchmarks, while startups must survive messy permissions, billing caps, and legacy tools.",
            "bullets": [
                "University labs publish breakthroughs on search trees, memory graphs, and verification math, usually tested on static offline datasets.",
                "Production startups stall when they copy a paper's prompt loop without tenant isolation, replayable logs, and operator stop switches.",
                "The strongest 2025–2026 companies translate one hard-limit theorem directly into a narrow, auditable enterprise control plane.",
            ],
            "deep_why": "What breaks during the handoff from a reproducible academic paper to a multi-tenant enterprise software product?",
            "stat_value": "Static benchmarks vs. live audits",
            "stat_label": "Papers test one clean run; companies audit every failure mode",
            "visual_html": render_embedded_image_card(
                "landscape-research-to-startup-25d.jpg",
                "2.5D Sense-to-Silicon illustration connecting university research labs to production startup infrastructure",
                "From static academic benchmarks to multi-tenant enterprise software",
            ),
            "notes": "Point out that research ideas take 12 to 24 months to harden into enterprise infrastructure, creating a predictable window for focused builders.",
        },
        {
            "act": "Startups",
            "icon": "ecosystem",
            "kicker": "Startup Map · 36 Active Companies",
            "title": "Startup Capital Crowds Coding Screens While Audit Layers Stay Thin",
            "thesis": "Thirty-six leading startups now map directly onto the nine engineering fields, revealing intense crowding in coding screens and model serving.",
            "bullets": [
                "Memory (Letta, Mem0, Zep, Sentra), Sandboxes (E2B, Daytona, Modal, Runloop), and Orchestration (LangGraph, CrewAI, Temporal, Google ADK) anchor the runtime.",
                "Evals (Braintrust, Langfuse, Arize, Promptfoo), Coding Agents (Cursor, Cognition, Poolside, Factory), and Review Gates (Graphite, CodeRabbit, Greptile, Qodo) compete for developer workflows.",
                "Post-Training (Prime Intellect, Tinker, OpenPipe, SkyRL), Serving (vLLM, SGLang, Fireworks, Together), and Security (Lakera, Protect AI, Patronus, CalypsoAI) form the compute and defense base.",
            ],
            "deep_why": "When 36 well-funded startups already cover every box on the market map, why do enterprise deployments still stall in pilot?",
            "stat_value": "36 companies · 9 layers",
            "stat_label": "Capital crowds coding screens while verification layers remain underbuilt",
            "visual_html": _svg_startup_ecosystem_map(),
            "notes": "Pause on this map: every single name listed is a real, active 2025–2026 company. The next three slides dissect where these categories still leave major gaps.",
        },
        {
            "act": "Startups",
            "icon": "quadrant",
            "kicker": "Execution Isolation · Sandboxes & Proof",
            "title": "Isolated Sandboxes Cut Escapes but Still Lack Replayable Proof",
            "thesis": "Current sandbox startups excel at fast container startup and isolation, yet none bundle narrow key brokering with signed replayable proof.",
            "bullets": [
                "E2B, Daytona, Modal, and Runloop cluster in high containment, giving agents fast isolated computer boxes that cut host escapes from 38% to 1.5%.",
                "Passive observability loggers sit in the lower-right: they record what went wrong after an unsafe command already executed.",
                "The top-right quadrant — Proof-Carrying Execution pairing locked boxes, scoped credentials, and tamper-proof fingerprint replay logs — remains wide open.",
            ],
            "deep_why": "Why do security leaders still block sandboxed agents even when the code runs inside an isolated computer box?",
            "stat_value": "Escapes drop 38% → 1.5%",
            "stat_label": "Locked sandboxes stop host damage, yet buyers still need signed replay proof",
            "visual_html": _svg_sandbox_quadrant(),
            "notes": "Highlight the open top-right target box. Containment stops immediate damage, while replayable proof satisfies enterprise compliance audits.",
        },
        {
            "act": "Startups",
            "icon": "memory",
            "kicker": "Governed Memory · Expiry & Provenance",
            "title": "Unversioned Chat History Causes Agents to Cite Expired Policies",
            "thesis": "Enterprise memory is shifting from unstructured chat dumps toward time-aware graphs that track fact expiry, source fingerprints, and tenant walls.",
            "bullets": [
                "Flat notes grow every turn, re-read outdated prices or policies, and mix unrelated logs until the working block overflows.",
                "Self-edited summary files shrink prompt length, yet silent overwrites erase audit history and break multi-user permission boundaries.",
                "Time-aware governed graphs stamp every fact with valid dates, pinned source fingerprints, and per-tenant read gates so agents cite verifiable state.",
            ],
            "deep_why": "Why does an agent with access to ten thousand company documents still quote last quarter's cancelled policy to a customer?",
            "stat_value": "Facts need expiry dates",
            "stat_label": "Without timestamps and source hashes, stored memory turns stale and un-auditable",
            "visual_html": _svg_memory_architectures(),
            "notes": "Connect this to Letta, Mem0, Zep, and Sentra: each pushes past flat chat logs, yet enterprise-grade provenance and deletion audits remain underbuilt.",
        },
        # ---------------- SECTION 3: THE NUMBERS (Slides 09-11) ----------------
        {
            "act": "The Numbers",
            "icon": "grader",
            "kicker": "Evaluation Math · Balanced Grading",
            "title": "A 15% False-Pass Grader Caps 64 Retries at 60% Real Success",
            "thesis": "A rubber-stamp grader reports 78.2% raw accuracy while scoring 0.000 on balanced error, and a 15% false-pass rate caps 64 retries at 60%.",
            "bullets": [
                "On skewed task sets where most samples pass, approving every output blindly produces an impressive 78.2% headline number while catching zero defects.",
                "Balanced scoring exposes the illusion immediately by rating a rubber-stamp checker at 0.000.",
                "When a checker passes 15% of broken runs, throwing 64x more retry compute at the model still hits a hard 60% true success ceiling.",
            ],
            "deep_why": "Why does spending 64 times more inference compute on retries fail to push real workflow reliability past 60%?",
            "stat_value": "78.2% raw · 0.000 real",
            "stat_label": "A 15% false-pass rate caps 64 parallel retries at 60% verified success",
            "visual_html": _svg_grader_reality_chart(),
            "notes": "This is one of the highest-impact technical slides in the deck. Buyers and founders routinely over-spend on retries instead of hardening the checker.",
        },
        {
            "act": "The Numbers",
            "icon": "compute",
            "kicker": "AI Hardware & Serving · Silicon Split",
            "title": "Why Agent Serving Splits Into Separate Reading and Writing Chips",
            "thesis": "Prompt reading saturates chip math units while word writing saturates memory bandwidth, creating a 6.5× cost gap between disciplined and naive stacks.",
            "bullets": [
                "Freezing fixed rules at the top of a 12-turn session cuts repeated prompt-reading math by 84.6%, dropping workload from 245,000 words to 37,800 words.",
                "Separating compute-bound reading pools from memory-bandwidth-bound writing pools stops long prompt reads from stalling live replies, where chip math sits 86% idle waiting on memory.",
                "Logging exact word-piece IDs speeds training replay by 7.15×, and background parallel worker queues lift cluster utilization from 29% past 90%.",
            ],
            "deep_why": "How can two teams running the exact same base model show a 6× difference in serving cost and reply speed on identical enterprise workflows?",
            "stat_value": "84.6% less repeated math",
            "stat_label": "Frozen prefixes, split reading/writing chip pools, and >90% cluster use",
            "visual_html": _svg_training_serving_economics(),
            "notes": "Tie the Sense-to-Silicon hardware split directly to gross margin: thin wrappers bleed compute on unfrozen prompts and mixed prefill/decode queues; disciplined systems keep 60–75% software margins.",
        },
        {
            "act": "The Numbers",
            "icon": "review",
            "kicker": "Multi-Agent Control · Human Review",
            "title": "Parallel Coding Agents Collide; One Serialized Writer Restores Merge Speed",
            "thesis": "Uncontrolled parallel agents create file collisions and 1,800-line diffs; a single serialized writer shipping small proof diffs restores human speed.",
            "bullets": [
                "When multiple agents edit the same files concurrently, overwritten lines and broken imports turn automated coding into an engineering cleanup tax.",
                "Separating parallel read-only scouts from one serialized writer eliminates file clashes while preserving fast codebase discovery.",
                "Capping pull requests to compact 120-line proof-carrying diffs with attached test outputs lets senior engineers verify changes in minutes.",
            ],
            "deep_why": "Why do engineering teams often see merge velocity drop after turning on fleets of parallel coding agents?",
            "stat_value": "120-line proof diffs",
            "stat_label": "One serialized writer with small tested diffs beats clashing parallel agents",
            "visual_html": _svg_human_review_control(),
            "notes": "Connect this to Graphite, CodeRabbit, Greptile, and Qodo: review throughput is the real speed limit of software engineering, not code generation speed.",
        },
        # ---------------- SECTION 4: OPEN GAPS & PATENTS (Slides 12-15) ----------------
        {
            "act": "Open Gaps & Patents",
            "icon": "canyon",
            "kicker": "Integration Gap · Disconnected Vendors",
            "title": "Stitching Five Point Vendors Breaks End-to-End Audit Trails",
            "thesis": "Point tools solve isolated slices of the agent loop, leaving an unbridged gap between fast execution, verified grading, and human sign-off.",
            "bullets": [
                "Sandbox vendors isolate containers without verifying business outputs; eval vendors score logs without enforcing live permission walls.",
                "Enterprise buyers must stitch together five separate vendors, breaking replayable audit trails at every handoff boundary.",
                "Closing this gap requires one connected operating plane where isolation, balanced grading, and human proof bundles share one ledger.",
            ],
            "deep_why": "Why does assembling five point tools still leave enterprises with an un-auditable agent stack?",
            "stat_value": "Handoffs break proof",
            "stat_label": "Disconnected tools break replayable records between execution and sign-off",
            "visual_html": render_embedded_image_card(
                "landscape-whitespace-canyon-25d.jpg",
                "2.5D Sense-to-Silicon illustration of the gap separating point tools from unified proof-carrying systems",
                "The gap between disconnected point tools and one verifiable control plane",
            ),
            "notes": "Let the visual breathe here. This is the pivot from diagnosing today's fragmented market to pinpointing exact investable whitespace.",
        },
        {
            "act": "Open Gaps & Patents",
            "icon": "heatmap",
            "kicker": "Whitespace Scoring · Four Open Markets",
            "title": "Four High-Margin Agent Categories Remain Open Despite Startup Crowding",
            "thesis": "Scoring all nine categories on crowding, hard-limit pain, margin durability, and open whitespace exposes four prime high-margin targets.",
            "bullets": [
                "Orchestration and raw Model Serving show high startup crowding and thin margins as base model providers absorb simple routing and inference.",
                "Sandboxes & Execution, Evals & Graders, Code Review Gates, and Security Walls combine severe limit pain with open enterprise whitespace.",
                "Memory & Context and Post-Training Infrastructure offer high margin durability for teams that own verifiable, time-stamped run ledgers.",
            ],
            "deep_why": "Which four categories combine severe unresolved system limits with low vendor lock-in and high enterprise willingness to pay?",
            "stat_value": "Four open markets",
            "stat_label": "Proof sandboxes, balanced graders, review gates, and hard security walls",
            "visual_html": _svg_whitespace_heatmap(),
            "notes": "Walk across the burnt-rust 'Open' cells in the right column. Those four rows represent the highest-conviction whitespace for 2026–2030.",
        },
        {
            "act": "Open Gaps & Patents",
            "icon": "patent_surge",
            "kicker": "U.S. Patent Surge · 2023–2026 Filings",
            "title": "U.S. Text-and-Image AI Patent Filings Surged 84% to 4,187 in 2026",
            "thesis": "U.S. Patent Office text-and-image AI filings surged 4.5× from 939 in 2023 to 4,187 in Jan–Oct 2026 (+84% year-over-year), led by SAP, Google, and IBM.",
            "bullets": [
                "Annual U.S. Patent Office text-and-image AI filings climbed from 939 (2023) to 1,141 (2024), 2,754 (2025), and 4,187 through October 2026 (9.99% peak share).",
                "Top 2026 AI text model patent filers — SAP (35), Google (35), and IBM (33) — are locking down prompt routing, basic guardrails, and enterprise connectors.",
                "Active clusters including US12412138B1, US12450494B1, US12111859B2, US12346713B1, US20250165890A1, and US20260017525A1 show rising focus on isolation and audit logs.",
            ],
            "deep_why": "What are SAP, Google, and IBM patenting today, and where do startups still have clean freedom to file defensible systems patent rights?",
            "stat_value": "4,187 filings (+84%)",
            "stat_label": "Jan–Oct 2026 U.S. filings led by SAP (35), Google (35), and IBM (33)",
            "visual_html": _svg_uspto_patent_surge(),
            "notes": "Cite the exact U.S. Patent Office figures and real patent/publication numbers. Emphasize that incumbents are filing early, yet deterministic proof-carrying control planes remain thinly claimed.",
        },
        {
            "act": "Open Gaps & Patents",
            "icon": "patent_shield",
            "kicker": "Patent Defensibility · Prompts vs. Systems",
            "title": "Prompt Patents Age Out Quickly; Deterministic Verification Protocols Last",
            "thesis": "Prompt templates and generic chat routing are crowded and brittle; defensible patent rights live in deterministic walls, balanced graders, and signed ledgers.",
            "bullets": [
                "Crowded claim zones cover prompt formatting, basic tool selection, and surface-level text filters that expire when base models upgrade.",
                "Open patent protection zones cover cross-plane mechanisms: key-brokered sandboxes, exact-ID replay logs, and false-pass-bounded grading loops.",
                "Startups that patent verifiable execution and audit protocols build durable freedom to operate before enterprise incumbents consolidate the stack.",
            ],
            "deep_why": "Why do software patents on prompt chains lose value in twelve months while patents on deterministic verification protocols compound for a decade?",
            "stat_value": "Systems outlast prompts",
            "stat_label": "Prompt claims age out with new models; verification protocols compound",
            "visual_html": render_embedded_image_card(
                "landscape-patent-terrain-25d.jpg",
                "2.5D Sense-to-Silicon terrain map contrasting crowded prompt patent claims with open deterministic system patents",
                "Crowded prompt-routing claims versus open deterministic system patents",
            ),
            "notes": "Contrast surface-level prompt filings with systems-level mechanisms tied directly to the 6 hard limits.",
        },
        # ---------------- SECTION 5: WHAT WINS (Slides 16-18) ----------------
        {
            "act": "What Wins",
            "icon": "moat_layers",
            "kicker": "Margin Migration · Ledgers Over Wrappers",
            "title": "Falling Model Prices Compress Wrappers While Verification Ledgers Keep Margins",
            "thesis": "As base model prices fall, gross margin migrates away from thin prompt screens toward systems of record that own verified run ledgers.",
            "bullets": [
                "Thin wrappers that only format prompts or call remote model services suffer margin compression whenever a base model absorbs their features natively.",
                "Compounding moats accumulate four durable assets: tenant isolation policies, domain automated checkers, replayable audit trails, and verified run history.",
                "When a company swaps underlying AI models, thin wrappers get replaced while the verification and governance plane stays anchored.",
            ],
            "deep_why": "Which layer of the AI agent stack keeps pricing power even if base model inference prices drop another 90%?",
            "stat_value": "Ledgers keep margins",
            "stat_label": "Thin prompt screens erode; verified run ledgers stay anchored across model swaps",
            "visual_html": render_embedded_image_card(
                "landscape-compounding-moat-25d.jpg",
                "2.5D Sense-to-Silicon illustration comparing eroding thin wrappers against compounding verification moats",
                "How gross margin shifts from thin prompt screens to durable verification ledgers",
            ),
            "notes": "Summarize the economic rule of thumb: if your product gets deleted when a new model ships, you are a wrapper; if your verification ledger gets richer, you are a moat.",
        },
        {
            "act": "What Wins",
            "icon": "horizon",
            "kicker": "2026–2030 Horizon · Mandatory Standards",
            "title": "Proof-Carrying Execution Moves From 2026 Pilots to Mandatory 2030 Floor",
            "thesis": "The market will move from ad-hoc chat pilots in 2026 to mandatory sandboxed execution in 2028 and audited proof-carrying standards by 2030.",
            "bullets": [
                "2026 (Pilot & Fragmentation): Teams test 36+ point tools while security reviews block unverified writes in finance, code, and legal.",
                "2028 (Consolidation & Hard Walls): Locked sandboxes, narrow key brokers, and balanced graders become baseline procurement checkboxes.",
                "2030 (Proof-Carrying Standard): Insurers, regulators, and enterprise buyers mandate signed proof bundles and replayable audit ledgers for every automated action.",
            ],
            "deep_why": "What procurement and compliance forces turn proof-carrying execution from an optional feature in 2026 into an industry floor by 2030?",
            "stat_value": "Pilots → Walls → Proof",
            "stat_label": "From fragmented 2026 tests to mandatory audited execution by 2030",
            "visual_html": render_embedded_image_card(
                "landscape-2030-horizon-25d.jpg",
                "2.5D Sense-to-Silicon architectural horizon depicting the 2026 to 2028 to 2030 evolution of AI agent infrastructure",
                "The three-stage shift from ad-hoc pilots in 2026 to audited standards in 2030",
            ),
            "notes": "Walk the timeline from left to right. The winners of 2030 are building the audit and verification floor in 2026 before compliance makes it mandatory.",
        },
        {
            "act": "What Wins",
            "icon": "playbook",
            "kicker": "Action Plan · Founders, Buyers & Investors",
            "title": "Anchor 2026–2030 Decisions on Hard Limits, Balanced Graders, and Proof",
            "thesis": "Every stakeholder can act today by anchoring decisions on the six hard limits, balanced grading, and replayable proof bundles.",
            "bullets": [
                "Founders: Build directly on an unrepealable hard limit, ship compact proof bundles on every action, and patent deterministic control mechanisms.",
                "Enterprise Buyers: Require locked sandboxes and balanced grader scores during diligence, starting every pilot read-only before enabling capped writes.",
                "Investors: Avoid thin prompt wrappers vulnerable to model upgrades; back open whitespace in proof-carrying execution, graders, diff gates, and security walls.",
            ],
            "deep_why": "What single diligence question separates a durable 2030 infrastructure company from a fragile 2026 demo?",
            "stat_value": "Ask for the failure log",
            "stat_label": "One diligence question separates durable infrastructure from fragile demos",
            "visual_html": _svg_strategic_playbook(),
            "notes": "Close with the diligence question: 'Show me your balanced error score and replayable proof log when a run fails.' If a vendor cannot answer, walk away.",
        },
    ]


# ---------------------------------------------------------------------------
# Standalone Coffee-Cream Deck HTML Renderer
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
            f'<li>{_takeaway_bullet_icon(idx, b_idx)}<span class="takeaway-text">{html.escape(b)}</span></li>'
            for b_idx, b in enumerate(slide["bullets"])
        )
        icon_html = _slide_header_icon(slide["icon"])
        slide_sections.append(
            f"""
            <section class="slide" data-slide-index="{idx}" data-act="{html.escape(slide['act'])}" aria-label="Slide {num}: {html.escape(slide['title'])}">
              <header class="slide-header">
                <div class="slide-meta">
                  {icon_html}
                  <span class="act-pill">{html.escape(slide['act'])}</span>
                  <span class="kicker-text">{html.escape(slide['kicker'])}</span>
                </div>
              </header>

              <div class="slide-body">
                <div class="slide-copy">
                  <h1 class="slide-title">{html.escape(slide['title'])}</h1>
                  <p class="slide-thesis">{html.escape(slide['thesis'])}</p>
                  <ul class="slide-bullets">
                    {bullets_html}
                  </ul>
                  <div class="deep-why-box">
                    <span class="deep-why-label">The Real Question</span>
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
                <div class="notes-label">Notes · Slide {num}</div>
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
      border-bottom: 1px solid rgba(227, 185, 143, 0.24);
    }}

    .brand-group {{
      display: flex;
      align-items: center;
      gap: 10px;
      font-size: 13px;
      font-weight: 500;
    }}

    .brand-tag {{
      background: rgba(251, 248, 242, 0.1);
      color: var(--pch);
      border: 1px solid rgba(227, 185, 143, 0.35);
      padding: 3px 8px;
      border-radius: 4px;
      font-family: var(--font-mono);
      font-size: 11px;
      letter-spacing: 0.04em;
    }}

    .act-nav {{
      display: flex;
      flex-wrap: wrap;
      gap: 6px;
    }}

    .act-btn, .ctrl-btn {{
      appearance: none;
      border: 1px solid rgba(251, 248, 242, 0.22);
      background: rgba(251, 248, 242, 0.08);
      color: var(--pp);
      padding: 5px 10px;
      border-radius: 4px;
      font-family: var(--font-sans);
      font-size: 12px;
      font-weight: 500;
      cursor: pointer;
      transition: background 0.15s ease, border-color 0.15s ease, color 0.15s ease;
      text-decoration: none;
    }}

    .act-btn:hover, .ctrl-btn:hover {{
      background: rgba(251, 248, 242, 0.16);
      border-color: rgba(227, 185, 143, 0.45);
    }}

    .act-btn.is-current {{
      background: var(--pch);
      border-color: var(--pch);
      color: var(--ink);
    }}

    .ctrl-btn.is-toggled {{
      background: var(--pch);
      color: var(--ink);
      border-color: var(--pch);
    }}

    .ctrl-btn-primary {{
      background: var(--pp);
      border-color: var(--pp);
      color: var(--ink);
    }}

    .ctrl-btn-primary:hover {{
      background: var(--sd);
      border-color: var(--sd);
    }}

    .controls-group {{
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      gap: 8px;
    }}

    .counter-pill {{
      font-family: var(--font-mono);
      font-size: 11.5px;
      padding: 4px 8px;
      border-radius: 4px;
      background: rgba(251, 248, 242, 0.1);
      color: var(--pch);
      border: 1px solid rgba(227, 185, 143, 0.28);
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
      box-shadow: 0 2px 10px rgba(33, 26, 22, 0.06);
      padding: 26px 34px 18px;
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
      padding-bottom: 12px;
      border-bottom: 1px solid var(--ln);
      margin-bottom: 16px;
    }}

    .slide-meta {{
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      gap: 10px;
    }}

    .header-icon {{
      display: inline-flex;
      align-items: center;
      justify-content: center;
      width: 32px;
      height: 32px;
      border-radius: 6px;
      background: var(--pg);
      border: 1px solid var(--ln);
      flex-shrink: 0;
    }}

    .act-pill {{
      background: var(--sd);
      color: var(--ink);
      border: 1px solid var(--ln);
      font-family: var(--font-mono);
      font-size: 11px;
      font-weight: 500;
      letter-spacing: 0.03em;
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
      grid-template-columns: 0.98fr 1.02fr;
      gap: 26px;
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
      font-size: 27px;
      line-height: 1.16;
      margin: 0 0 12px;
      color: var(--ink);
      letter-spacing: -0.015em;
    }}

    .slide-title em,
    h1 em {{
      font-style: italic;
      color: var(--rust);
    }}

    .slide-thesis {{
      font-family: var(--font-sans);
      font-size: 15px;
      line-height: 1.48;
      color: var(--mut);
      margin: 0 0 16px;
      padding-left: 13px;
      border-left: 3px solid var(--rust);
    }}

    .slide-bullets {{
      list-style: none;
      margin: 0 0 16px;
      padding-left: 0;
      display: flex;
      flex-direction: column;
      gap: 10px;
    }}

    .slide-bullets li {{
      display: flex;
      align-items: flex-start;
      gap: 10px;
      font-family: var(--font-sans);
      font-size: 14px;
      line-height: 1.46;
      color: var(--ink);
    }}

    .takeaway-icon {{
      display: inline-flex;
      align-items: center;
      justify-content: center;
      width: 24px;
      height: 24px;
      border-radius: 50%;
      background: var(--sd);
      border: 1px solid var(--ln);
      flex-shrink: 0;
      margin-top: 1px;
    }}

    .takeaway-text {{
      flex: 1;
    }}

    .deep-why-box {{
      background: var(--pg);
      border: 1px solid var(--ln);
      border-left: 3px solid var(--esp);
      border-radius: 6px;
      padding: 11px 14px;
      margin-top: auto;
    }}

    .deep-why-label {{
      display: inline-block;
      font-family: var(--font-mono);
      font-size: 10.5px;
      font-weight: 500;
      text-transform: uppercase;
      letter-spacing: 0.05em;
      color: var(--mut);
      margin-bottom: 4px;
    }}

    .deep-why-box p {{
      margin: 0;
      font-family: var(--font-serif);
      font-style: italic;
      font-weight: 400;
      font-size: 13.6px;
      line-height: 1.44;
      color: var(--ink);
    }}

    .slide-visual-col {{
      display: flex;
      flex-direction: column;
      gap: 12px;
    }}

    .stat-banner {{
      background: var(--esp);
      color: var(--pp);
      border: 1px solid var(--esp);
      border-radius: 6px;
      padding: 11px 15px;
      display: flex;
      justify-content: space-between;
      align-items: baseline;
      gap: 12px;
    }}

    .stat-value {{
      font-family: var(--font-serif);
      font-size: 16.5px;
      font-weight: 400;
      color: var(--pch);
      white-space: nowrap;
    }}

    .stat-label {{
      font-family: var(--font-sans);
      font-size: 11.8px;
      color: var(--pp);
      text-align: right;
    }}

    .visual-card {{
      background: var(--pp);
      border: 1px solid var(--ln);
      border-radius: 6px;
      padding: 11px 12px;
    }}

    .visual-image-card img {{
      display: block;
      width: 100%;
      height: auto;
      max-height: 375px;
      object-fit: cover;
      border-radius: 4px;
      border: 1px solid var(--ln);
    }}

    .visual-caption {{
      font-family: var(--font-serif);
      font-style: italic;
      font-size: 11.8px;
      font-weight: 400;
      color: var(--mut);
      margin-top: 1px;
      margin-bottom: 7px;
      letter-spacing: 0.005em;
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
      margin-top: 14px;
      padding: 11px 15px;
      background: var(--pg);
      border: 1px dashed var(--ctl);
      border-radius: 6px;
    }}

    body.show-notes .speaker-notes {{
      display: block;
    }}

    .notes-label {{
      font-family: var(--font-mono);
      font-size: 11px;
      font-weight: 500;
      color: var(--ink);
      text-transform: uppercase;
      letter-spacing: 0.05em;
      margin-bottom: 4px;
    }}

    .speaker-notes p {{
      margin: 0;
      font-size: 13.3px;
      line-height: 1.48;
      color: var(--mut);
    }}

    .slide-footer {{
      display: flex;
      justify-content: space-between;
      align-items: center;
      gap: 12px;
      margin-top: 14px;
      padding-top: 9px;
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
      border-left: 2px solid var(--esp);
      box-shadow: -8px 0 24px rgba(33, 26, 22, 0.18);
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
      color: var(--mut);
      margin-bottom: 3px;
    }}

    .glossary-drawer-title {{
      font-family: var(--font-serif);
      font-weight: 400;
      font-size: 20px;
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
      font-family: var(--font-mono);
      font-size: 11.5px;
      font-weight: 500;
      cursor: pointer;
      white-space: nowrap;
    }}

    .glossary-close-btn:hover {{
      background: var(--sd);
      border-color: var(--esp);
      color: var(--ink);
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
      border-left: 3px solid var(--esp);
      border-radius: 6px;
      padding: 10px 12px;
    }}

    .glossary-term {{
      font-family: var(--font-serif);
      font-size: 14px;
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
        background: var(--pg) !important;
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
        outline: none !important;
        border: 1px solid var(--ln) !important;
        border-radius: 6px !important;
        min-height: 6.9in;
        height: 7.4in;
        padding: 18px 22px 12px !important;
        page-break-after: always;
        break-after: page;
        break-inside: avoid;
      }}
      .slide:last-of-type {{
        page-break-after: auto;
        break-after: auto;
      }}
      .slide-title {{ font-size: 21px; }}
      .slide-thesis {{ font-size: 13.2px; }}
      .slide-bullets li {{ font-size: 12.4px; }}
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
      <span class="counter-pill" id="slide-counter">1 of {total}</span>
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
        <div class="glossary-drawer-kicker">Plain English</div>
        <h2 class="glossary-drawer-title" id="glossary-drawer-title">Plain-English Glossary</h2>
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

        counter.textContent = (current + 1) + ' of ' + total;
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
# Editorial & Self-Containment Verification Gate
# ---------------------------------------------------------------------------


def audit_deck_html(deck_html: str) -> dict[str, Any]:
    """Verify exact 18 slides, zero external CDN URLs, and zero editorial violations."""
    slide_count = len(re.findall(r'<section class="slide"\s', deck_html))
    header_icon_count = len(re.findall(r'<span class="header-icon"', deck_html))
    takeaway_icon_count = len(re.findall(r'<span class="takeaway-icon"', deck_html))
    embedded_img_count = len(re.findall(r'<img src="data:image/jpeg;base64,', deck_html))
    deck_svg_count = len(re.findall(r'class="deck-svg"', deck_html))

    # Strip base64 data URIs before scanning for URLs and banned words
    stripped = re.sub(r'data:image/[a-z]+;base64,[A-Za-z0-9+/=]+', '', deck_html)
    external_urls = re.findall(r'https?://[^\s"\'<>]+', stripped)

    # Extract visible text (strip style/script blocks and tags)
    no_code = re.sub(r'<style>.*?</style>', ' ', stripped, flags=re.DOTALL)
    no_code = re.sub(r'<script>.*?</script>', ' ', no_code, flags=re.DOTALL)
    visible_text = html.unescape(re.sub(r'<[^>]+>', ' ', no_code))
    visible_lower = re.sub(r'\s+', ' ', visible_text).lower()

    violations: list[str] = []
    for term in BANNED_TERMS:
        if term.endswith(" "):
            if term in visible_lower:
                violations.append(term.strip())
        else:
            pattern = r'\b' + re.escape(term) + r'\b'
            if re.search(pattern, visible_lower):
                violations.append(term)

    return {
        "slides": slide_count,
        "header_icons": header_icon_count,
        "takeaway_icons": takeaway_icon_count,
        "embedded_25d_illustrations": embedded_img_count,
        "inline_deck_svgs": deck_svg_count,
        "external_urls": external_urls,
        "editorial_violations": sorted(set(violations)),
    }


def export_landscape_keynote_deck(
    out_path: Path = DEFAULT_OUTPUT_PATH,
) -> dict[str, Any]:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    slides = build_landscape_slides()
    deck_html = build_deck_html(
        badge_text="2026–2030",
        deck_title="AI Agents: What Works, Who Wins & What Remains Open",
        deck_subtitle="An eighteen-slide briefing on why AI demos break at work, where startups are crowded, what patent filings reveal, and what lasts.",
        footer_left="Agent OS · 2026–2030 Field Briefing",
        sibling_links=[
            ("Investor Deck", "agent-os-investor-deck.html"),
            ("Enterprise Deck", "agent-os-enterprise-deck.html"),
            ("Whitepaper", "all-9-fields-whitepaper.html"),
        ],
        slides=slides,
    )

    audit = audit_deck_html(deck_html)
    if audit["slides"] != 18:
        raise ValueError(f"Expected 18 slides, found {audit['slides']}")
    if audit["external_urls"]:
        raise ValueError(f"Found external URLs: {audit['external_urls']}")
    if audit["editorial_violations"]:
        raise ValueError(f"Found editorial violations: {audit['editorial_violations']}")

    deck_bytes = deck_html.encode("utf-8")
    out_path.write_bytes(deck_bytes)

    return {
        "path": str(out_path),
        "bytes": len(deck_bytes),
        "sha256": sha256_bytes(deck_bytes),
        "audit": audit,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Export the 18-slide Visual-First Coffee-Cream Keynote Deck."
    )
    parser.add_argument("--out", type=Path, default=DEFAULT_OUTPUT_PATH)
    args = parser.parse_args(argv)

    result = export_landscape_keynote_deck(out_path=args.out)
    print(json.dumps(result, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
