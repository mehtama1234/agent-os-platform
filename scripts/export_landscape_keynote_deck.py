#!/usr/bin/env python3
"""Deterministically export the 18-slide Visual-First Keynote Deck.

Generates a self-contained offline HTML5 keynote deck in the Coffee-Cream
editorial system (zero external CDN dependencies, 6 base64-embedded 2.5D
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
from pathlib import Path
from typing import Any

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
# 18 Custom Inline Coffee-Cream Slide Header Editorial SVG Icons
# ---------------------------------------------------------------------------


def _slide_header_icon(icon_id: str) -> str:
    """Return a crisp 24x24 inline Coffee-Cream & Espresso SVG icon for the slide header."""
    paths: dict[str, str] = {
        "compass": (
            '<circle cx="12" cy="12" r="9" fill="none" stroke="#2A211C" stroke-width="1.6"/>'
            '<polygon points="12,5.5 14.5,12 12,18.5 9.5,12" fill="#2A211C"/>'
            '<circle cx="12" cy="12" r="1.5" fill="#FAF6F0"/>'
        ),
        "loop": (
            '<path d="M6.5 9.5A6 6 0 0 1 17.5 8" fill="none" stroke="#2A211C" stroke-width="1.7" stroke-linecap="round"/>'
            '<polygon points="18.2,4.8 19.2,9.2 14.8,8.5" fill="#2A211C"/>'
            '<path d="M17.5 14.5A6 6 0 0 1 6.5 16" fill="none" stroke="#5A4D44" stroke-width="1.7" stroke-linecap="round"/>'
            '<polygon points="5.8,19.2 4.8,14.8 9.2,15.5" fill="#5A4D44"/>'
        ),
        "limits": (
            '<rect x="4" y="4" width="16" height="16" rx="3" fill="#EFE6D8" stroke="#2A211C" stroke-width="1.6"/>'
            '<line x1="4" y1="12" x2="20" y2="12" stroke="#2A211C" stroke-width="1.6"/>'
            '<line x1="12" y1="4" x2="12" y2="20" stroke="#5A4D44" stroke-width="1.4"/>'
        ),
        "grid9": (
            '<rect x="4" y="4" width="4.2" height="4.2" rx="1" fill="#2A211C"/>'
            '<rect x="9.9" y="4" width="4.2" height="4.2" rx="1" fill="#5A4D44"/>'
            '<rect x="15.8" y="4" width="4.2" height="4.2" rx="1" fill="#2A211C"/>'
            '<rect x="4" y="9.9" width="4.2" height="4.2" rx="1" fill="#5A4D44"/>'
            '<rect x="9.9" y="9.9" width="4.2" height="4.2" rx="1" fill="#2A211C"/>'
            '<rect x="15.8" y="9.9" width="4.2" height="4.2" rx="1" fill="#5A4D44"/>'
            '<rect x="4" y="15.8" width="4.2" height="4.2" rx="1" fill="#2A211C"/>'
            '<rect x="9.9" y="15.8" width="4.2" height="4.2" rx="1" fill="#5A4D44"/>'
            '<rect x="15.8" y="15.8" width="4.2" height="4.2" rx="1" fill="#2A211C"/>'
        ),
        "bridge_lab": (
            '<path d="M5 17V9l3-4h2l3 4v8" fill="#EFE6D8" stroke="#2A211C" stroke-width="1.6" stroke-linejoin="round"/>'
            '<line x1="13" y1="12" x2="19.5" y2="12" stroke="#2A211C" stroke-width="1.7"/>'
            '<polyline points="17,9.5 19.8,12 17,14.5" fill="none" stroke="#2A211C" stroke-width="1.7" stroke-linecap="round"/>'
        ),
        "ecosystem": (
            '<circle cx="12" cy="12" r="3" fill="#2A211C"/>'
            '<circle cx="5.5" cy="6.5" r="2" fill="#5A4D44"/>'
            '<circle cx="18.5" cy="6.5" r="2" fill="#5A4D44"/>'
            '<circle cx="5.5" cy="17.5" r="2" fill="#5A4D44"/>'
            '<circle cx="18.5" cy="17.5" r="2" fill="#5A4D44"/>'
            '<line x1="7.2" y1="7.8" x2="9.6" y2="9.8" stroke="#5A4D44" stroke-width="1.3"/>'
            '<line x1="16.8" y1="7.8" x2="14.4" y2="9.8" stroke="#5A4D44" stroke-width="1.3"/>'
            '<line x1="7.2" y1="16.2" x2="9.6" y2="14.2" stroke="#5A4D44" stroke-width="1.3"/>'
            '<line x1="16.8" y1="16.2" x2="14.4" y2="14.2" stroke="#5A4D44" stroke-width="1.3"/>'
        ),
        "quadrant": (
            '<line x1="4" y1="19" x2="20" y2="19" stroke="#2A211C" stroke-width="1.6"/>'
            '<line x1="5" y1="4" x2="5" y2="20" stroke="#2A211C" stroke-width="1.6"/>'
            '<line x1="12.5" y1="5" x2="12.5" y2="19" stroke="#C8B9A4" stroke-width="1" stroke-dasharray="2 2"/>'
            '<line x1="5" y1="12" x2="19" y2="12" stroke="#C8B9A4" stroke-width="1" stroke-dasharray="2 2"/>'
            '<circle cx="9" cy="8.5" r="1.8" fill="#5A4D44"/>'
            '<circle cx="16.5" cy="8" r="2.3" fill="#2A211C"/>'
        ),
        "memory": (
            '<ellipse cx="12" cy="6.5" rx="7" ry="2.6" fill="#EFE6D8" stroke="#2A211C" stroke-width="1.5"/>'
            '<path d="M5 6.5v11c0 1.4 3.1 2.6 7 2.6s7-1.2 7-2.6v-11" fill="none" stroke="#2A211C" stroke-width="1.5"/>'
            '<path d="M5 12c0 1.4 3.1 2.6 7 2.6s7-1.2 7-2.6" fill="none" stroke="#5A4D44" stroke-width="1.3"/>'
        ),
        "grader": (
            '<path d="M4.5 16.5A8 8 0 0 1 19.5 16.5" fill="none" stroke="#2A211C" stroke-width="1.7"/>'
            '<line x1="12" y1="16.5" x2="17" y2="9.5" stroke="#2A211C" stroke-width="1.9" stroke-linecap="round"/>'
            '<circle cx="12" cy="16.5" r="2" fill="#5A4D44"/>'
        ),
        "compute": (
            '<rect x="4" y="13" width="4" height="7" rx="1" fill="#9E8B7B"/>'
            '<rect x="10" y="9" width="4" height="11" rx="1" fill="#5A4D44"/>'
            '<rect x="16" y="4" width="4" height="16" rx="1" fill="#2A211C"/>'
        ),
        "review": (
            '<rect x="4" y="4.5" width="7" height="15" rx="1.5" fill="none" stroke="#5A4D44" stroke-width="1.5"/>'
            '<rect x="13" y="4.5" width="7" height="15" rx="1.5" fill="#EFE6D8" stroke="#2A211C" stroke-width="1.5"/>'
            '<polyline points="14.8,12 16.3,13.6 18.6,10.2" fill="none" stroke="#2A211C" stroke-width="1.7" stroke-linecap="round"/>'
        ),
        "canyon": (
            '<path d="M3 18L8 7l4 6 4-6 5 11Z" fill="#EFE6D8" stroke="#2A211C" stroke-width="1.6" stroke-linejoin="round"/>'
            '<line x1="8" y1="7" x2="16" y2="7" stroke="#5A4D44" stroke-width="1.6" stroke-dasharray="2 2"/>'
        ),
        "heatmap": (
            '<rect x="4" y="4" width="7.2" height="7.2" rx="1.2" fill="#EFE6D8" stroke="#C8B9A4"/>'
            '<rect x="12.8" y="4" width="7.2" height="7.2" rx="1.2" fill="#2A211C"/>'
            '<rect x="4" y="12.8" width="7.2" height="7.2" rx="1.2" fill="#5A4D44"/>'
            '<rect x="12.8" y="12.8" width="7.2" height="7.2" rx="1.2" fill="#EFE6D8" stroke="#2A211C"/>'
        ),
        "patent_surge": (
            '<polyline points="4,17 9,14.5 14,10 19.5,5" fill="none" stroke="#2A211C" stroke-width="2" stroke-linecap="round"/>'
            '<circle cx="19.5" cy="5" r="2.1" fill="#2A211C"/>'
            '<line x1="4" y1="19.5" x2="20" y2="19.5" stroke="#5A4D44" stroke-width="1.5"/>'
        ),
        "patent_shield": (
            '<path d="M12 3.5l7 3v5.5c0 4.2-2.9 7.2-7 8.5-4.1-1.3-7-4.3-7-8.5V6.5l7-3Z" fill="#EFE6D8" stroke="#2A211C" stroke-width="1.6"/>'
            '<circle cx="12" cy="11.5" r="2.3" fill="#2A211C"/>'
        ),
        "moat_layers": (
            '<polygon points="12,4 20,8 12,12 4,8" fill="#2A211C"/>'
            '<polyline points="4,12.5 12,16.5 20,12.5" fill="none" stroke="#5A4D44" stroke-width="1.6"/>'
            '<polyline points="4,16.5 12,20.5 20,16.5" fill="none" stroke="#7B6B5E" stroke-width="1.6"/>'
        ),
        "horizon": (
            '<line x1="3.5" y1="16" x2="20.5" y2="16" stroke="#2A211C" stroke-width="1.6"/>'
            '<path d="M6.5 16a5.5 5.5 0 0 1 11 0" fill="#EFE6D8" stroke="#2A211C" stroke-width="1.6"/>'
            '<line x1="12" y1="4.5" x2="12" y2="7.5" stroke="#5A4D44" stroke-width="1.5" stroke-linecap="round"/>'
            '<line x1="5.8" y1="8.2" x2="7.6" y2="10" stroke="#5A4D44" stroke-width="1.5" stroke-linecap="round"/>'
            '<line x1="18.2" y1="8.2" x2="16.4" y2="10" stroke="#5A4D44" stroke-width="1.5" stroke-linecap="round"/>'
        ),
        "playbook": (
            '<rect x="4" y="4" width="16" height="16" rx="2.5" fill="#EFE6D8" stroke="#2A211C" stroke-width="1.6"/>'
            '<line x1="8" y1="9" x2="16" y2="9" stroke="#2A211C" stroke-width="1.7" stroke-linecap="round"/>'
            '<line x1="8" y1="12.8" x2="16" y2="12.8" stroke="#5A4D44" stroke-width="1.5" stroke-linecap="round"/>'
            '<line x1="8" y1="16.4" x2="13.5" y2="16.4" stroke="#5A4D44" stroke-width="1.5" stroke-linecap="round"/>'
        ),
    }
    body = paths[icon_id]
    return (
        '<span class="header-icon" aria-hidden="true">'
        f'<svg viewBox="0 0 24 24" width="22" height="22">{body}</svg>'
        "</span>"
    )


def _takeaway_bullet_icon(slide_idx: int, bullet_idx: int) -> str:
    """Return a crisp 18x18 handcrafted Coffee-Cream & Espresso architectural SVG glyph inside a sand circle."""
    glyphs: tuple[str, ...] = (
        # 0: Architectural node / compass point
        '<circle cx="9" cy="9" r="5.2" fill="none" stroke="#2A211C" stroke-width="1.35"/>'
        '<circle cx="9" cy="9" r="1.8" fill="#2A211C"/>',
        # 1: Layered plane / stack
        '<polygon points="9,3.6 14.4,6.4 9,9.2 3.6,6.4" fill="#FAF6F0" stroke="#2A211C" stroke-width="1.25" stroke-linejoin="round"/>'
        '<polyline points="4.1,9.7 9,12.2 13.9,9.7" fill="none" stroke="#5A4D44" stroke-width="1.25" stroke-linecap="round"/>'
        '<polyline points="4.1,12.5 9,15 13.9,12.5" fill="none" stroke="#5A4D44" stroke-width="1.25" stroke-linecap="round"/>',
        # 2: Verified check frame
        '<rect x="3.5" y="3.5" width="11" height="11" rx="2.4" fill="#FAF6F0" stroke="#2A211C" stroke-width="1.25"/>'
        '<polyline points="6.2,9.2 8.2,11.2 11.9,7.1" fill="none" stroke="#2A211C" stroke-width="1.45" stroke-linecap="round" stroke-linejoin="round"/>',
        # 3: Shield / hard wall
        '<path d="M9 3.3l5 2.1v3.7c0 2.9-2.1 5-5 5.9-2.9-.9-5-3-5-5.9V5.4l5-2.1Z" fill="#FAF6F0" stroke="#2A211C" stroke-width="1.25" stroke-linejoin="round"/>'
        '<line x1="9" y1="6.4" x2="9" y2="11.6" stroke="#5A4D44" stroke-width="1.25" stroke-linecap="round"/>',
        # 4: Directional vector / trajectory
        '<line x1="4" y1="13" x2="13.5" y2="5.5" stroke="#2A211C" stroke-width="1.4" stroke-linecap="round"/>'
        '<polyline points="9.2,5.1 13.8,5.3 13.2,9.8" fill="none" stroke="#2A211C" stroke-width="1.35" stroke-linecap="round" stroke-linejoin="round"/>',
        # 5: Precision grid / matrix
        '<rect x="4" y="4" width="4.2" height="4.2" rx="1" fill="#2A211C"/>'
        '<rect x="9.8" y="4" width="4.2" height="4.2" rx="1" fill="none" stroke="#5A4D44" stroke-width="1.2"/>'
        '<rect x="4" y="9.8" width="4.2" height="4.2" rx="1" fill="none" stroke="#5A4D44" stroke-width="1.2"/>'
        '<rect x="9.8" y="9.8" width="4.2" height="4.2" rx="1" fill="#2A211C"/>',
    )
    glyph = glyphs[(slide_idx * 3 + bullet_idx) % len(glyphs)]
    return (
        '<span class="takeaway-icon" aria-hidden="true">'
        f'<svg viewBox="0 0 18 18" width="18" height="18">{glyph}</svg>'
        "</span>"
    )


# ---------------------------------------------------------------------------
# 12 Bespoke, Publication-Grade Inline Coffee-Cream SVGs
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
        '<circle cx="12" cy="12" r="5" fill="#2A211C"/><circle cx="12" cy="12" r="2" fill="#FAF6F0"/>',
        '<rect x="6" y="7" width="12" height="10" rx="2" fill="none" stroke="#2A211C" stroke-width="1.6"/><line x1="9" y1="12" x2="15" y2="12" stroke="#5A4D44" stroke-width="1.6"/>',
        '<rect x="6" y="5" width="12" height="14" rx="2" fill="#EFE6D8" stroke="#2A211C" stroke-width="1.4"/><line x1="8.5" y1="9.5" x2="15.5" y2="9.5" stroke="#2A211C" stroke-width="1.5"/>',
        '<rect x="6" y="7" width="12" height="11" rx="2" fill="#EFE6D8" stroke="#2A211C" stroke-width="1.5"/><circle cx="12" cy="12.5" r="1.6" fill="#2A211C"/>',
        '<circle cx="12" cy="12" r="6" fill="#EFE6D8" stroke="#2A211C" stroke-width="1.5"/><polyline points="9.2,12.2 11.2,14.2 15,9.8" fill="none" stroke="#2A211C" stroke-width="1.6"/>',
        '<rect x="6" y="5.5" width="12" height="13" rx="2" fill="#FAF6F0" stroke="#2A211C" stroke-width="1.5"/><path d="M9 10h6M9 13.5h4.5" stroke="#5A4D44" stroke-width="1.5"/>',
    ]
    cards: list[str] = []
    col_x = [16, 196, 376]
    row_y = [194, 276]
    for idx, (term, l1, l2) in enumerate(primer):
        cx = col_x[idx % 3]
        cy = row_y[idx // 3]
        cards.append(
            f'<rect x="{cx}" y="{cy}" width="168" height="72" rx="8" fill="#FAF6F0" stroke="#DDD0BD" stroke-width="1.1"/>'
            f'<svg x="{cx + 8}" y="{cy + 8}" width="22" height="22" viewBox="0 0 24 24">{mini_icons[idx]}</svg>'
            f'<text x="{cx + 36}" y="{cy + 23}" font-size="10.8" font-weight="700" fill="#2A211C">{html.escape(term)}</text>'
            f'<text x="{cx + 10}" y="{cy + 44}" font-size="9.2" fill="#5A4D44">{html.escape(l1)}</text>'
            f'<text x="{cx + 10}" y="{cy + 58}" font-size="9.2" fill="#5A4D44">{html.escape(l2)}</text>'
        )

    return f"""
    <div class="visual-card">
      <div class="visual-caption">Four-Step Agent Loop &amp; Six-Term Plain-English Primer</div>
      <svg viewBox="0 0 560 364" class="deck-svg" role="img" aria-label="Four-step agent loop diagram and six plain-English building blocks">
        <defs>
          <marker id="loop-arr" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto">
            <path d="M 0 1 L 10 5 L 0 9 z" fill="#2A211C"/>
          </marker>
          <marker id="loop-rust" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto">
            <path d="M 0 1 L 10 5 L 0 9 z" fill="#B84A27"/>
          </marker>
        </defs>
        <rect x="0" y="0" width="560" height="364" rx="10" fill="#FFFDF9"/>
        <text x="16" y="24" font-size="11.5" font-weight="700" fill="#2A211C">1. The Four-Step Repeating Agent Loop</text>
        <text x="544" y="24" text-anchor="end" font-size="9.2" font-weight="600" fill="#5A4D44">Repeats Until Check Passes</text>

        <!-- 4 Loop Boxes -->
        <rect x="16" y="42" width="116" height="74" rx="8" fill="#FAF6F0" stroke="#DDD0BD" stroke-width="1.2"/>
        <rect x="24" y="50" width="22" height="16" rx="4" fill="#2A211C"/>
        <text x="35" y="61" text-anchor="middle" font-size="9" font-weight="700" fill="#FAF6F0">01</text>
        <text x="52" y="62" font-size="10.4" font-weight="700" fill="#2A211C">Read State</text>
        <text x="24" y="82" font-size="8.9" fill="#5A4D44">Send fixed rules,</text>
        <text x="24" y="95" font-size="8.9" fill="#5A4D44">task &amp; prior logs.</text>

        <line x1="134" y1="79" x2="152" y2="79" stroke="#2A211C" stroke-width="1.6" marker-end="url(#loop-arr)"/>

        <rect x="155" y="42" width="116" height="74" rx="8" fill="#FAF6F0" stroke="#DDD0BD" stroke-width="1.2"/>
        <rect x="163" y="50" width="22" height="16" rx="4" fill="#2A211C"/>
        <text x="174" y="61" text-anchor="middle" font-size="9" font-weight="700" fill="#FAF6F0">02</text>
        <text x="191" y="62" font-size="10.4" font-weight="700" fill="#2A211C">Pick Action</text>
        <text x="163" y="82" font-size="8.9" fill="#5A4D44">Model emits one</text>
        <text x="163" y="95" font-size="8.9" fill="#5A4D44">structured tool call.</text>

        <line x1="273" y1="79" x2="291" y2="79" stroke="#2A211C" stroke-width="1.6" marker-end="url(#loop-arr)"/>

        <rect x="294" y="42" width="116" height="74" rx="8" fill="#EFE6D8" stroke="#C8B9A4" stroke-width="1.2"/>
        <rect x="302" y="50" width="22" height="16" rx="4" fill="#2A211C"/>
        <text x="313" y="61" text-anchor="middle" font-size="9" font-weight="700" fill="#FAF6F0">03</text>
        <text x="330" y="62" font-size="10.4" font-weight="700" fill="#2A211C">Run in Box</text>
        <text x="302" y="82" font-size="8.9" fill="#5A4D44">Execute inside a</text>
        <text x="302" y="95" font-size="8.9" fill="#5A4D44">locked sandbox.</text>

        <line x1="412" y1="79" x2="430" y2="79" stroke="#2A211C" stroke-width="1.6" marker-end="url(#loop-arr)"/>

        <!-- Single Focal Rust Accent: Verify Gate -->
        <rect x="433" y="42" width="111" height="74" rx="8" fill="#FAF6F0" stroke="#B84A27" stroke-width="1.5"/>
        <rect x="441" y="50" width="22" height="16" rx="4" fill="#B84A27"/>
        <text x="452" y="61" text-anchor="middle" font-size="9" font-weight="700" fill="#FFFDF9">04</text>
        <text x="469" y="62" font-size="10.4" font-weight="700" fill="#2A211C">Verify</text>
        <text x="441" y="82" font-size="8.9" fill="#5A4D44">Independent check</text>
        <text x="441" y="95" font-size="8.9" fill="#5A4D44">pass or retry loop.</text>

        <!-- Return Loop Path -->
        <path d="M488 117 V144 H74 V120" fill="none" stroke="#5A4D44" stroke-width="1.5" stroke-dasharray="4 3" marker-end="url(#loop-arr)"/>
        <rect x="196" y="133" width="168" height="20" rx="10" fill="#EFE6D8" stroke="#C8B9A4"/>
        <text x="280" y="146.5" text-anchor="middle" font-size="9.1" font-weight="700" fill="#2A211C">Append Tool Output &amp; Repeat</text>

        <!-- Divider -->
        <line x1="16" y1="166" x2="544" y2="166" stroke="#E5D9C7" stroke-width="1"/>
        <text x="16" y="185" font-size="11.2" font-weight="700" fill="#2A211C">2. Six Plain-English Building Blocks (No AI Jargon Required)</text>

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
        '<circle cx="12" cy="12" r="7" fill="none" stroke="#2A211C" stroke-width="1.5"/><polyline points="12,8 12,12 15,14" fill="none" stroke="#5A4D44" stroke-width="1.6"/>',
        '<rect x="5" y="6" width="14" height="12" rx="2" fill="none" stroke="#2A211C" stroke-width="1.5"/><line x1="12" y1="6" x2="12" y2="18" stroke="#5A4D44" stroke-width="1.7"/>',
        '<polygon points="12,4.5 19.5,18 4.5,18" fill="#FAF6F0" stroke="#2A211C" stroke-width="1.5"/><line x1="12" y1="9.5" x2="12" y2="13.5" stroke="#2A211C" stroke-width="1.6"/><circle cx="12" cy="15.8" r="0.9" fill="#2A211C"/>',
        '<circle cx="9" cy="12" r="4.5" fill="none" stroke="#2A211C" stroke-width="1.5"/><circle cx="15" cy="12" r="4.5" fill="none" stroke="#5A4D44" stroke-width="1.5"/>',
        '<path d="M6 16c0-5 6-5 6-10M18 16c0-5-6-5-6-10" fill="none" stroke="#5A4D44" stroke-width="1.5"/><circle cx="12" cy="6" r="2.2" fill="#2A211C"/>',
        '<line x1="5" y1="16" x2="19" y2="16" stroke="#5A4D44" stroke-width="1.5"/><circle cx="7" cy="16" r="2" fill="#9E8B7B"/><circle cx="12" cy="16" r="2" fill="#7B6B5E"/><circle cx="18" cy="16" r="2.5" fill="#2A211C"/>',
    ]
    cells: list[str] = []
    col_x = [16, 288]
    row_y = [46, 150, 254]
    card_w, card_h = 256, 92

    for idx, (num, title, l1, l2) in enumerate(limits):
        cx = col_x[idx % 2]
        cy = row_y[idx // 2]
        top_bar = "#B84A27" if idx == 1 else "#2A211C"
        cells.append(
            f'<rect x="{cx}" y="{cy}" width="{card_w}" height="{card_h}" rx="8" fill="#FAF6F0" stroke="#DDD0BD" stroke-width="1.1"/>'
            f'<rect x="{cx}" y="{cy}" width="{card_w}" height="3" rx="1.5" fill="{top_bar}"/>'
            f'<rect x="{cx + 10}" y="{cy + 13}" width="26" height="26" rx="6" fill="#EFE6D8" stroke="#D4C6B3" stroke-width="0.9"/>'
            f'<svg x="{cx + 12}" y="{cy + 15}" width="22" height="22" viewBox="0 0 24 24">{icons[idx]}</svg>'
            f'<text x="{cx + 44}" y="{cy + 24}" font-size="9" font-weight="700" fill="#5A4D44">LIMIT {num}</text>'
            f'<text x="{cx + 44}" y="{cy + 39}" font-size="11.5" font-weight="700" fill="#2A211C">{html.escape(title)}</text>'
            f'<text x="{cx + 12}" y="{cy + 61}" font-size="9.3" fill="#5A4D44">{html.escape(l1)}</text>'
            f'<text x="{cx + 12}" y="{cy + 77}" font-size="9.3" fill="#5A4D44">{html.escape(l2)}</text>'
        )

    return f"""
    <div class="visual-card">
      <div class="visual-caption">Six Hard System Limits That Larger Models Alone Cannot Repeal</div>
      <svg viewBox="0 0 560 362" class="deck-svg" role="img" aria-label="Six hard limits matrix with geometric icons">
        <rect x="0" y="0" width="560" height="362" rx="10" fill="#FFFDF9"/>
        <text x="16" y="26" font-size="11.3" font-weight="700" fill="#2A211C">Every Production Agent Failure Bottoms Out in Six Permanent Limits</text>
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
        top_bar = "#B84A27" if is_rust else "#2A211C"
        cells.append(
            f'<rect x="{cx}" y="{cy}" width="{w}" height="{h}" rx="8" fill="#FAF6F0" stroke="#DDD0BD" stroke-width="1.1"/>'
            f'<rect x="{cx}" y="{cy}" width="{w}" height="3" rx="1.5" fill="{top_bar}"/>'
            f'<text x="{cx + 10}" y="{cy + 22}" font-size="10.2" font-weight="700" fill="#2A211C">{code}</text>'
            f'<rect x="{cx + 88}" y="{cy + 10}" width="70" height="16" rx="4" fill="#EFE6D8"/>'
            f'<text x="{cx + 123}" y="{cy + 21}" text-anchor="middle" font-size="8.4" font-weight="700" fill="#5A4D44">3 Open Probs</text>'
            f'<text x="{cx + 10}" y="{cy + 43}" font-size="11" font-weight="700" fill="#2A211C">{html.escape(title)}</text>'
            f'<text x="{cx + 10}" y="{cy + 62}" font-size="9.1" fill="#5A4D44">{html.escape(l1)}</text>'
            f'<text x="{cx + 10}" y="{cy + 77}" font-size="9.1" fill="#5A4D44">{html.escape(l2)}</text>'
        )

    return f"""
    <div class="visual-card">
      <div class="visual-caption">Nine Engineering Fields &amp; Twenty-Seven Open Problems (3×3 Frontier Grid)</div>
      <svg viewBox="0 0 560 364" class="deck-svg" role="img" aria-label="3 by 3 grid of 9 engineering fields covering 27 open problems">
        <rect x="0" y="0" width="560" height="364" rx="10" fill="#FFFDF9"/>
        <text x="16" y="26" font-size="11.3" font-weight="700" fill="#2A211C">Current Engineering Frontier: 9 Domains × 3 Unsolved Problems Each</text>
        <text x="544" y="26" text-anchor="end" font-size="9.2" font-weight="700" fill="#5A4D44">27 Open Problems</text>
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
        top_bar = "#B84A27" if is_rust else "#2A211C"

        chips: list[str] = []
        for f_idx, firm in enumerate(firms):
            fx = cx + 8 + (f_idx % 2) * 82
            fy = cy + 36 + (f_idx // 2) * 28
            chips.append(
                f'<rect x="{fx}" y="{fy}" width="78" height="22" rx="5" fill="#EFE6D8" stroke="#D4C6B3" stroke-width="0.8"/>'
                f'<text x="{fx + 39}" y="{fy + 14.2}" text-anchor="middle" font-size="8.7" font-weight="700" fill="#2A211C">{html.escape(firm)}</text>'
            )

        cells.append(
            f'<rect x="{cx}" y="{cy}" width="{w}" height="{h}" rx="8" fill="#FAF6F0" stroke="#DDD0BD" stroke-width="1.1"/>'
            f'<rect x="{cx}" y="{cy}" width="{w}" height="3" rx="1.5" fill="{top_bar}"/>'
            f'<text x="{cx + 9}" y="{cy + 24}" font-size="10.2" font-weight="700" fill="#2A211C">{html.escape(cat)}</text>'
            f'{"".join(chips)}'
        )

    return f"""
    <div class="visual-card">
      <div class="visual-caption">Nine-Category Startup Ecosystem Map (36 Verified 2025–2026 Companies)</div>
      <svg viewBox="0 0 580 370" class="deck-svg" role="img" aria-label="Nine-category startup map listing 36 active AI agent companies">
        <rect x="0" y="0" width="580" height="370" rx="10" fill="#FFFDF9"/>
        <text x="16" y="26" font-size="11.5" font-weight="700" fill="#2A211C">Startup Capital Across Nine Agent Stack Layers</text>
        <text x="564" y="26" text-anchor="end" font-size="9.2" font-weight="700" fill="#5A4D44">9 Categories · 36 Startups</text>
        {"".join(cells)}
      </svg>
    </div>
    """


def _svg_sandbox_quadrant() -> str:
    """Slide 07: 2x2 Competitive Quadrant SVG — Sandboxes (Containment vs Replayable Proof)."""
    return """
    <div class="visual-card">
      <div class="visual-caption">2×2 Competitive Quadrant: Execution Containment vs. Replayable Proof</div>
      <svg viewBox="0 0 560 360" class="deck-svg" role="img" aria-label="2 by 2 quadrant plotting E2B, Daytona, Modal, and Runloop in Containment while Proof-Carrying Execution sits open in the top right">
        <defs>
          <marker id="q-arr" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto">
            <path d="M 0 1 L 10 5 L 0 9 z" fill="#2A211C"/>
          </marker>
        </defs>
        <rect x="0" y="0" width="560" height="360" rx="10" fill="#FFFDF9"/>
        <text x="20" y="24" font-size="11.5" font-weight="700" fill="#2A211C">Sandboxes Solved Fast Isolation — Replayable Proof Remains Wide Open</text>

        <!-- Quadrant Backgrounds -->
        <rect x="64" y="42" width="232" height="136" rx="6" fill="#FAF6F0" stroke="#DDD0BD"/>
        <rect x="304" y="42" width="236" height="136" rx="6" fill="#FAF6F0" stroke="#B84A27" stroke-width="1.4" stroke-dasharray="5 3"/>
        <rect x="64" y="186" width="232" height="126" rx="6" fill="#EFE6D8" stroke="#DDD0BD"/>
        <rect x="304" y="186" width="236" height="126" rx="6" fill="#FAF6F0" stroke="#DDD0BD"/>

        <!-- Axes -->
        <line x1="64" y1="312" x2="544" y2="312" stroke="#2A211C" stroke-width="1.6" marker-end="url(#q-arr)"/>
        <line x1="64" y1="312" x2="64" y2="38" stroke="#2A211C" stroke-width="1.6" marker-end="url(#q-arr)"/>
        <text x="304" y="334" text-anchor="middle" font-size="10.2" font-weight="700" fill="#2A211C">Replayable Proof, Key Brokering &amp; Signed Audit Trail &rarr;</text>
        <text x="24" y="178" text-anchor="middle" font-size="10.2" font-weight="700" fill="#2A211C" transform="rotate(-90 24 178)">Execution Containment &amp; Isolation &rarr;</text>

        <!-- Quadrant Headers -->
        <text x="76" y="61" font-size="10.2" font-weight="700" fill="#2A211C">Fast Containment Boxes</text>
        <text x="76" y="75" font-size="8.7" fill="#5A4D44">Isolated computer boxes · thin proof logs</text>

        <text x="316" y="61" font-size="9.4" font-weight="700" fill="#2A211C">OPEN WHITESPACE: Proof-Carrying Runs</text>
        <text x="316" y="76" font-size="8.8" fill="#5A4D44">Locked box + narrow key broker + signed replay</text>

        <text x="76" y="206" font-size="10.2" font-weight="700" fill="#5A4D44">Unboxed Prompt Scripts</text>
        <text x="76" y="221" font-size="8.8" fill="#5A4D44">Direct host access · 38% escape rate</text>
        <text x="76" y="235" font-size="8.8" fill="#5A4D44">Blocked by enterprise security teams</text>

        <text x="316" y="206" font-size="10.2" font-weight="700" fill="#5A4D44">Passive Observability Loggers</text>
        <text x="316" y="221" font-size="8.8" fill="#5A4D44">Records traces after the damage happens;</text>
        <text x="316" y="235" font-size="8.8" fill="#5A4D44">cannot stop an unsafe shell command live.</text>

        <!-- Startup Cluster in Top-Left -->
        <ellipse cx="176" cy="126" rx="88" ry="38" fill="#EFE6D8" fill-opacity="0.7" stroke="#9E8B7B" stroke-dasharray="3 2"/>

        <circle cx="122" cy="112" r="5.5" fill="#2A211C"/>
        <text x="132" y="115" font-size="9.6" font-weight="700" fill="#2A211C">E2B</text>

        <circle cx="196" cy="108" r="5.5" fill="#2A211C"/>
        <text x="206" y="111" font-size="9.6" font-weight="700" fill="#2A211C">Daytona</text>

        <circle cx="118" cy="144" r="5.5" fill="#2A211C"/>
        <text x="128" y="147" font-size="9.6" font-weight="700" fill="#2A211C">Modal</text>

        <circle cx="198" cy="142" r="5.5" fill="#2A211C"/>
        <text x="208" y="145" font-size="9.6" font-weight="700" fill="#2A211C">Runloop</text>

        <!-- Single Focal Rust Accent: Target Box in Top-Right -->
        <rect x="334" y="96" width="184" height="66" rx="8" fill="#B84A27"/>
        <text x="426" y="118" text-anchor="middle" font-size="10.6" font-weight="700" fill="#FFFDF9">Proof-Carrying Sandbox</text>
        <text x="426" y="135" text-anchor="middle" font-size="8.9" fill="#FAF6F0">Exact input + command + output</text>
        <text x="426" y="149" text-anchor="middle" font-size="8.9" fill="#FAF6F0">fingerprints sealed per tenant run</text>

        <text x="304" y="352" text-anchor="middle" font-size="9" fill="#5A4D44">Enterprise buyers pay durable margins when isolation and replayable audit proof ship as one unit.</text>
      </svg>
    </div>
    """


def _svg_memory_architectures() -> str:
    """Slide 08: Memory & Context Comparative Architecture SVG."""
    return """
    <div class="visual-card">
      <div class="visual-caption">Memory &amp; Context Architectures: Flat Notes vs. Self-Edited Files vs. Governed Graph</div>
      <svg viewBox="0 0 560 360" class="deck-svg" role="img" aria-label="Three-column comparison of Flat Notes, Self-Edited Files, and Time-Aware Governed Graph memory architectures">
        <rect x="0" y="0" width="560" height="360" rx="10" fill="#FFFDF9"/>
        <text x="16" y="24" font-size="11.5" font-weight="700" fill="#2A211C">Why Raw Chat History Breaks — and How Governed Memory Fixes Recall</text>

        <!-- Col 1: Flat Notes -->
        <rect x="16" y="42" width="168" height="248" rx="8" fill="#FAF6F0" stroke="#DDD0BD" stroke-width="1.1"/>
        <rect x="16" y="42" width="168" height="28" rx="8" fill="#9E8B7B"/>
        <text x="100" y="60" text-anchor="middle" font-size="10.4" font-weight="700" fill="#FFFDF9">1. Flat Notes</text>
        <rect x="28" y="84" width="144" height="18" rx="4" fill="#EFE6D8"/>
        <text x="36" y="96" font-size="8.6" fill="#5A4D44">Turn 01: Old price $40</text>
        <rect x="28" y="108" width="144" height="18" rx="4" fill="#EFE6D8"/>
        <text x="36" y="120" font-size="8.6" fill="#5A4D44">Turn 14: New price $55</text>
        <rect x="28" y="132" width="144" height="18" rx="4" fill="#EFE6D8"/>
        <text x="36" y="144" font-size="8.6" fill="#5A4D44">Turn 29: Unrelated logs</text>
        <text x="28" y="172" font-size="9.4" font-weight="700" fill="#2A211C">Failure Mode:</text>
        <text x="28" y="188" font-size="8.9" fill="#5A4D44">• Re-reads stale facts</text>
        <text x="28" y="203" font-size="8.9" fill="#5A4D44">• No expiry or ownership</text>
        <text x="28" y="218" font-size="8.9" fill="#5A4D44">• Cost grows every turn</text>
        <rect x="28" y="256" width="144" height="22" rx="5" fill="#EFE6D8"/>
        <text x="100" y="270.5" text-anchor="middle" font-size="8.8" font-weight="700" fill="#5A4D44">Auditability: Low</text>

        <!-- Col 2: Self-Edited Files -->
        <rect x="196" y="42" width="168" height="248" rx="8" fill="#FAF6F0" stroke="#C8B9A4" stroke-width="1.2"/>
        <rect x="196" y="42" width="168" height="28" rx="8" fill="#5A4D44"/>
        <text x="280" y="60" text-anchor="middle" font-size="10.4" font-weight="700" fill="#FAF6F0">2. Self-Edited Files</text>
        <rect x="208" y="84" width="144" height="30" rx="5" fill="#EFE6D8" stroke="#C8B9A4"/>
        <text x="216" y="97" font-size="8.8" font-weight="700" fill="#2A211C">memory/profile.md</text>
        <text x="216" y="109" font-size="8.2" fill="#5A4D44">Agent rewrites summary</text>
        <rect x="208" y="122" width="144" height="30" rx="5" fill="#EFE6D8" stroke="#C8B9A4"/>
        <text x="216" y="135" font-size="8.8" font-weight="700" fill="#2A211C">memory/tasks.md</text>
        <text x="216" y="147" font-size="8.2" fill="#5A4D44">Compact working notes</text>
        <text x="208" y="172" font-size="9.4" font-weight="700" fill="#2A211C">Remaining Gap:</text>
        <text x="208" y="188" font-size="8.9" fill="#5A4D44">• Silent overwrites</text>
        <text x="208" y="203" font-size="8.9" fill="#5A4D44">• Weak multi-user walls</text>
        <text x="208" y="218" font-size="8.9" fill="#5A4D44">• No source hash trail</text>
        <rect x="208" y="256" width="144" height="22" rx="5" fill="#EFE6D8"/>
        <text x="280" y="270.5" text-anchor="middle" font-size="8.8" font-weight="700" fill="#2A211C">Auditability: Medium</text>

        <!-- Col 3: Time-Aware Governed Graph (Single Focal Rust Header + Pill) -->
        <rect x="376" y="42" width="168" height="248" rx="8" fill="#FAF6F0" stroke="#2A211C" stroke-width="1.3"/>
        <rect x="376" y="42" width="168" height="28" rx="8" fill="#2A211C"/>
        <text x="460" y="60" text-anchor="middle" font-size="10.2" font-weight="700" fill="#FAF6F0">3. Governed Graph</text>
        <!-- Mini Graph Nodes -->
        <circle cx="412" cy="100" r="14" fill="#EFE6D8" stroke="#2A211C" stroke-width="1.3"/>
        <text x="412" y="103" text-anchor="middle" font-size="8.2" font-weight="700" fill="#2A211C">Fact</text>
        <line x1="426" y1="100" x2="452" y2="100" stroke="#5A4D44" stroke-width="1.4"/>
        <circle cx="468" cy="100" r="14" fill="#EFE6D8" stroke="#2A211C" stroke-width="1.3"/>
        <text x="468" y="103" text-anchor="middle" font-size="8.2" font-weight="700" fill="#2A211C">Time</text>
        <line x1="482" y1="100" x2="504" y2="100" stroke="#5A4D44" stroke-width="1.4"/>
        <circle cx="518" cy="100" r="14" fill="#2A211C"/>
        <text x="518" y="103" text-anchor="middle" font-size="8.2" font-weight="700" fill="#FAF6F0">Hash</text>

        <rect x="388" y="124" width="144" height="26" rx="5" fill="#EFE6D8" stroke="#C8B9A4"/>
        <text x="460" y="140.5" text-anchor="middle" font-size="8.6" font-weight="700" fill="#2A211C">Valid: Oct 2026 &rarr; Active</text>

        <text x="388" y="172" font-size="9.4" font-weight="700" fill="#2A211C">Enterprise Controls:</text>
        <text x="388" y="188" font-size="8.9" fill="#5A4D44">• Valid-from / expiry dates</text>
        <text x="388" y="203" font-size="8.9" fill="#5A4D44">• Per-tenant read gates</text>
        <text x="388" y="218" font-size="8.9" fill="#5A4D44">• Pinned source spans</text>
        <rect x="388" y="256" width="144" height="22" rx="5" fill="#B84A27"/>
        <text x="460" y="270.5" text-anchor="middle" font-size="8.8" font-weight="700" fill="#FFFDF9">Auditability: High</text>

        <!-- Bottom Takeaway Bar -->
        <rect x="16" y="304" width="528" height="42" rx="8" fill="#2A211C"/>
        <text x="30" y="322" font-size="9.8" font-weight="700" fill="#FAF6F0">Active Startups: Letta · Mem0 · Zep · Sentra</text>
        <text x="30" y="337" font-size="9.1" fill="#EFE6D8">Open Whitespace: Cross-tool memory provenance with tenant-level deletion and conflict proof.</text>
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
        f'<circle cx="{x}" cy="{y}" r="4.2" fill="#B84A27" stroke="#FFFDF9" stroke-width="1.3"/>'
        f'<text x="{x}" y="316" text-anchor="middle" font-size="9.2" fill="#5A4D44">{lbl}</text>'
        f'<text x="{x}" y="{y - 9}" text-anchor="middle" font-size="8.8" font-weight="700" fill="#2A211C">{val}</text>'
        for x, y, lbl, val in pts
    )

    return f"""
    <div class="visual-card">
      <div class="visual-caption">Grader Reality: Rubber-Stamp Score Illusion &amp; 15% False-Pass Ceiling</div>
      <svg viewBox="0 0 560 360" class="deck-svg" role="img" aria-label="Chart showing 78.2 percent raw accuracy versus 0.000 balanced score and 60 percent ceiling under a 15 percent false-pass grader">
        <rect x="0" y="0" width="560" height="360" rx="10" fill="#FFFDF9"/>

        <!-- Top Panel -->
        <text x="18" y="24" font-size="11.2" font-weight="700" fill="#2A211C">1. Rubber-Stamp Grader Trap (Approving Every Answer)</text>

        <text x="18" y="52" font-size="9.8" font-weight="600" fill="#5A4D44">Raw Accuracy Score</text>
        <rect x="152" y="38" width="300" height="20" rx="5" fill="#EFE6D8"/>
        <rect x="152" y="38" width="234" height="20" rx="5" fill="#9E8B7B"/>
        <text x="462" y="52" font-size="10.2" font-weight="700" fill="#2A211C">78.2% (Misleading)</text>

        <text x="18" y="84" font-size="9.8" font-weight="600" fill="#2A211C">Balanced Error Score</text>
        <rect x="152" y="70" width="300" height="20" rx="5" fill="#EFE6D8" stroke="#C8B9A4" stroke-width="0.9"/>
        <rect x="152" y="70" width="6" height="20" rx="3" fill="#2A211C"/>
        <text x="462" y="84" font-size="10.2" font-weight="700" fill="#2A211C">0.000 (True Signal)</text>

        <rect x="18" y="102" width="524" height="24" rx="5" fill="#FAF6F0" stroke="#DDD0BD"/>
        <text x="280" y="117.5" text-anchor="middle" font-size="9.2" font-weight="600" fill="#5A4D44">A checker that says "pass" to every submission scores 78.2% raw on skewed data but catches zero bugs.</text>

        <line x1="18" y1="140" x2="542" y2="140" stroke="#E5D9C7" stroke-width="1"/>

        <!-- Bottom Panel: Single Focal Rust Accent on the 60% Ceiling Curve -->
        <text x="18" y="162" font-size="11.2" font-weight="700" fill="#2A211C">2. 15% False-Pass Grader Caps 64 Retries at a 60% Ceiling</text>

        <!-- Gridlines -->
        <line x1="56" y1="180" x2="520" y2="180" stroke="#E5D9C7" stroke-dasharray="3 3"/>
        <line x1="56" y1="231" x2="520" y2="231" stroke="#B84A27" stroke-width="1.3" stroke-dasharray="5 3"/>
        <line x1="56" y1="300" x2="520" y2="300" stroke="#2A211C" stroke-width="1.4"/>
        <line x1="56" y1="176" x2="56" y2="300" stroke="#2A211C" stroke-width="1.4"/>

        <text x="48" y="184" text-anchor="end" font-size="9.2" fill="#5A4D44">100%</text>
        <text x="48" y="235" text-anchor="end" font-size="9.2" font-weight="700" fill="#B84A27">60%</text>
        <text x="48" y="303" text-anchor="end" font-size="9.2" fill="#5A4D44">0%</text>

        <!-- Ceiling Callout -->
        <rect x="336" y="186" width="182" height="32" rx="6" fill="#FAF6F0" stroke="#C8B9A4"/>
        <text x="427" y="200" text-anchor="middle" font-size="9.3" font-weight="700" fill="#2A211C">Hard 60% Verified Ceiling</text>
        <text x="427" y="212" text-anchor="middle" font-size="8.4" fill="#5A4D44">Extra retries pick false passes</text>

        <polyline fill="none" stroke="#B84A27" stroke-width="2.4" points="{poly}"/>
        {dots}
        <text x="288" y="335" text-anchor="middle" font-size="9.5" font-weight="600" fill="#5A4D44">Number of Parallel Retries (1 to 64 Attempts)</text>
        <text x="288" y="351" text-anchor="middle" font-size="8.9" fill="#5A4D44">Spending 64x more compute cannot beat a sloppy checker; fix the grader first.</text>
      </svg>
    </div>
    """


def _svg_training_serving_economics() -> str:
    """Slide 10: Training & Serving Economics Bar Chart SVG."""
    return """
    <div class="visual-card">
      <div class="visual-caption">Training &amp; Serving Economics: Three Measured Compute Multipliers</div>
      <svg viewBox="0 0 560 360" class="deck-svg" role="img" aria-label="Bar chart of 84.6 percent saved prompt math, 7.15x exact-ID speedup, and over 90 percent background parallel chip utilization">
        <rect x="0" y="0" width="560" height="360" rx="10" fill="#FFFDF9"/>
        <text x="18" y="24" font-size="10.9" font-weight="700" fill="#2A211C">Where Compute Margins Are Won: Prefix Reuse, Exact IDs &amp; Parallel Queues</text>

        <!-- Band 1 -->
        <rect x="18" y="42" width="524" height="92" rx="8" fill="#FAF6F0" stroke="#DDD0BD"/>
        <text x="30" y="63" font-size="10.8" font-weight="700" fill="#2A211C">1. Prompt Math Across 12 Turns (Frozen Input Top)</text>
        <text x="528" y="63" text-anchor="end" font-size="11.2" font-weight="700" fill="#2A211C">84.6% Saved Math</text>

        <text x="30" y="88" font-size="9.3" fill="#5A4D44">Unfrozen top line</text>
        <rect x="156" y="76" width="276" height="16" rx="4" fill="#9E8B7B"/>
        <text x="440" y="88" font-size="9.5" font-weight="700" fill="#5A4D44">245.0k words</text>

        <text x="30" y="114" font-size="9.3" fill="#2A211C">Frozen fixed rules</text>
        <rect x="156" y="102" width="276" height="16" rx="4" fill="#EFE6D8"/>
        <rect x="156" y="102" width="43" height="16" rx="4" fill="#2A211C"/>
        <text x="208" y="114" font-size="9.5" font-weight="700" fill="#2A211C">37.8k words (6.5x less compute)</text>

        <!-- Band 2 -->
        <rect x="18" y="146" width="524" height="92" rx="8" fill="#FAF6F0" stroke="#DDD0BD"/>
        <text x="30" y="167" font-size="10.8" font-weight="700" fill="#2A211C">2. Multi-Turn Training Log Replay (Exact Word-Piece IDs)</text>
        <text x="528" y="167" text-anchor="end" font-size="11.2" font-weight="700" fill="#2A211C">7.15× Speedup</text>

        <text x="30" y="192" font-size="9.3" fill="#5A4D44">Text re-encode loop</text>
        <rect x="156" y="180" width="276" height="16" rx="4" fill="#9E8B7B"/>
        <text x="440" y="192" font-size="9.5" font-weight="700" fill="#5A4D44">1.00× baseline</text>

        <text x="30" y="218" font-size="9.3" fill="#2A211C">Exact-ID stored log</text>
        <rect x="156" y="206" width="276" height="16" rx="4" fill="#EFE6D8"/>
        <rect x="156" y="206" width="39" height="16" rx="4" fill="#2A211C"/>
        <text x="204" y="218" font-size="9.5" font-weight="700" fill="#2A211C">0.14× time (7.15× faster · zero ID drift)</text>

        <!-- Band 3: Single Focal Rust Bar -->
        <rect x="18" y="250" width="524" height="94" rx="8" fill="#FAF6F0" stroke="#C8B9A4" stroke-width="1.2"/>
        <text x="30" y="271" font-size="10.6" font-weight="700" fill="#2A211C">3. Accelerator Cluster Utilization (Background Parallel Queue)</text>
        <text x="528" y="271" text-anchor="end" font-size="11.2" font-weight="700" fill="#B84A27">&gt;90% Chip Use</text>

        <text x="30" y="296" font-size="9.3" fill="#5A4D44">Lockstep waiting</text>
        <rect x="156" y="284" width="276" height="16" rx="4" fill="#EFE6D8"/>
        <rect x="156" y="284" width="80" height="16" rx="4" fill="#9E8B7B"/>
        <text x="244" y="296" font-size="9.5" font-weight="700" fill="#5A4D44">29% busy (71% idle waiting)</text>

        <text x="30" y="322" font-size="9.3" fill="#2A211C">Parallel worker queue</text>
        <rect x="156" y="310" width="276" height="16" rx="4" fill="#EFE6D8"/>
        <rect x="156" y="310" width="254" height="16" rx="4" fill="#B84A27"/>
        <text x="440" y="322" font-size="9.5" font-weight="700" fill="#B84A27">&gt;90% busy</text>
      </svg>
    </div>
    """


def _svg_human_review_control() -> str:
    """Slide 11: Human Review & Multi-Agent Control 2-Panel Diagram SVG."""
    return """
    <div class="visual-card">
      <div class="visual-caption">Multi-Agent Control: Parallel File Clashes vs. Single Writer + Proof Diffs</div>
      <svg viewBox="0 0 560 360" class="deck-svg" role="img" aria-label="Two-panel comparison of parallel multi-agent clashes versus single writer with small proof-carrying diffs">
        <defs>
          <marker id="hr-dark" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto">
            <path d="M 0 1 L 10 5 L 0 9 z" fill="#2A211C"/>
          </marker>
          <marker id="hr-muted" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto">
            <path d="M 0 1 L 10 5 L 0 9 z" fill="#5A4D44"/>
          </marker>
        </defs>
        <rect x="0" y="0" width="560" height="360" rx="10" fill="#FFFDF9"/>

        <!-- Left Panel: Broken Parallel Clashes -->
        <rect x="16" y="18" width="254" height="324" rx="9" fill="#FAF6F0" stroke="#DDD0BD" stroke-width="1.2"/>
        <rect x="16" y="18" width="254" height="32" rx="9" fill="#7B6B5E"/>
        <text x="143" y="38.5" text-anchor="middle" font-size="10.8" font-weight="700" fill="#FAF6F0">Broken: Parallel Writers Clash</text>

        <rect x="30" y="68" width="66" height="32" rx="6" fill="#EFE6D8" stroke="#C8B9A4"/>
        <text x="63" y="88" text-anchor="middle" font-size="9.2" font-weight="700" fill="#2A211C">Agent A</text>
        <rect x="110" y="68" width="66" height="32" rx="6" fill="#EFE6D8" stroke="#C8B9A4"/>
        <text x="143" y="88" text-anchor="middle" font-size="9.2" font-weight="700" fill="#2A211C">Agent B</text>
        <rect x="190" y="68" width="66" height="32" rx="6" fill="#EFE6D8" stroke="#C8B9A4"/>
        <text x="223" y="88" text-anchor="middle" font-size="9.2" font-weight="700" fill="#2A211C">Agent C</text>

        <line x1="63" y1="100" x2="128" y2="136" stroke="#5A4D44" stroke-width="1.6" marker-end="url(#hr-muted)"/>
        <line x1="143" y1="100" x2="143" y2="134" stroke="#5A4D44" stroke-width="1.6" marker-end="url(#hr-muted)"/>
        <line x1="223" y1="100" x2="158" y2="136" stroke="#5A4D44" stroke-width="1.6" marker-end="url(#hr-muted)"/>

        <rect x="46" y="140" width="194" height="50" rx="7" fill="#EFE6D8" stroke="#9E8B7B" stroke-width="1.2"/>
        <text x="143" y="161" text-anchor="middle" font-size="10.2" font-weight="700" fill="#2A211C">Shared File Collision</text>
        <text x="143" y="177" text-anchor="middle" font-size="8.8" fill="#5A4D44">Overwritten edits &amp; broken imports</text>

        <line x1="143" y1="191" x2="143" y2="216" stroke="#5A4D44" stroke-width="1.6" marker-end="url(#hr-muted)"/>

        <rect x="36" y="220" width="214" height="50" rx="7" fill="#EFE6D8" stroke="#C8B9A4"/>
        <text x="143" y="240" text-anchor="middle" font-size="10" font-weight="700" fill="#2A211C">1,800-Line Unverified Diff</text>
        <text x="143" y="256" text-anchor="middle" font-size="8.8" fill="#5A4D44">No test logs · human queue stalls</text>

        <rect x="36" y="286" width="214" height="40" rx="6" fill="#5A4D44"/>
        <text x="143" y="303" text-anchor="middle" font-size="9.4" font-weight="700" fill="#FAF6F0">Result: Review Bottleneck</text>
        <text x="143" y="317" text-anchor="middle" font-size="8.6" fill="#EFE6D8">Engineers spend hours untangling code</text>

        <!-- Right Panel: Working Single Writer + Proof Diffs (Single Focal Rust Outcome Pill) -->
        <rect x="290" y="18" width="254" height="324" rx="9" fill="#FAF6F0" stroke="#2A211C" stroke-width="1.3"/>
        <rect x="290" y="18" width="254" height="32" rx="9" fill="#2A211C"/>
        <text x="417" y="38.5" text-anchor="middle" font-size="10.8" font-weight="700" fill="#FAF6F0">Working: Single Writer + Proof</text>

        <rect x="304" y="68" width="66" height="32" rx="6" fill="#FFFDF9" stroke="#C8B9A4"/>
        <text x="337" y="82" text-anchor="middle" font-size="8.6" font-weight="700" fill="#2A211C">Scout 1</text>
        <text x="337" y="94" text-anchor="middle" font-size="7.8" fill="#5A4D44">Read-only</text>

        <rect x="384" y="68" width="66" height="32" rx="6" fill="#FFFDF9" stroke="#C8B9A4"/>
        <text x="417" y="82" text-anchor="middle" font-size="8.6" font-weight="700" fill="#2A211C">Scout 2</text>
        <text x="417" y="94" text-anchor="middle" font-size="7.8" fill="#5A4D44">Read-only</text>

        <rect x="464" y="68" width="66" height="32" rx="6" fill="#FFFDF9" stroke="#C8B9A4"/>
        <text x="497" y="82" text-anchor="middle" font-size="8.6" font-weight="700" fill="#2A211C">Scout 3</text>
        <text x="497" y="94" text-anchor="middle" font-size="7.8" fill="#5A4D44">Read-only</text>

        <line x1="337" y1="100" x2="402" y2="136" stroke="#2A211C" stroke-width="1.6" marker-end="url(#hr-dark)"/>
        <line x1="417" y1="100" x2="417" y2="134" stroke="#2A211C" stroke-width="1.6" marker-end="url(#hr-dark)"/>
        <line x1="497" y1="100" x2="432" y2="136" stroke="#2A211C" stroke-width="1.6" marker-end="url(#hr-dark)"/>

        <rect x="320" y="140" width="194" height="50" rx="7" fill="#2A211C"/>
        <text x="417" y="161" text-anchor="middle" font-size="10.2" font-weight="700" fill="#FAF6F0">Single Serialized Writer</text>
        <text x="417" y="177" text-anchor="middle" font-size="8.8" fill="#EFE6D8">One lock · runs checks in sandbox</text>

        <line x1="417" y1="191" x2="417" y2="216" stroke="#2A211C" stroke-width="1.6" marker-end="url(#hr-dark)"/>

        <rect x="310" y="220" width="214" height="50" rx="7" fill="#FFFDF9" stroke="#2A211C" stroke-width="1.2"/>
        <text x="417" y="240" text-anchor="middle" font-size="10" font-weight="700" fill="#2A211C">120-Line Proof-Carrying Diff</text>
        <text x="417" y="256" text-anchor="middle" font-size="8.8" fill="#5A4D44">Exact tests + fingerprints attached</text>

        <rect x="310" y="286" width="214" height="40" rx="6" fill="#B84A27"/>
        <text x="417" y="303" text-anchor="middle" font-size="9.4" font-weight="700" fill="#FFFDF9">Result: Fast Human Sign-Off</text>
        <text x="417" y="317" text-anchor="middle" font-size="8.6" fill="#FAF6F0">Reviewers verify facts in minutes</text>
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
        "Low": ("#EFE6D8", "#5A4D44"),
        "Med": ("#E3D3BE", "#2A211C"),
        "High": ("#2A211C", "#FAF6F0"),
        "Open": ("#B84A27", "#FFFDF9"),
    }
    col_x = [178, 276, 374, 472]
    col_w = 90
    row_h = 28
    y0 = 64

    grid_svg: list[str] = []
    for r_idx, (cat, c1, c2, c3, c4) in enumerate(rows):
        ry = y0 + r_idx * (row_h + 3)
        row_bg = "#FAF6F0" if r_idx % 2 == 0 else "#FFFDF9"
        grid_svg.append(
            f'<rect x="14" y="{ry}" width="158" height="{row_h}" rx="5" fill="{row_bg}" stroke="#E5D9C7"/>'
            f'<text x="22" y="{ry + 17.5}" font-size="9.5" font-weight="700" fill="#2A211C">{html.escape(cat)}</text>'
        )
        for c_idx, val in enumerate((c1, c2, c3, c4)):
            fill, fg = style_map[val]
            grid_svg.append(
                f'<rect x="{col_x[c_idx]}" y="{ry}" width="{col_w}" height="{row_h}" rx="5" fill="{fill}"/>'
                f'<text x="{col_x[c_idx] + col_w / 2:.1f}" y="{ry + 17.5}" text-anchor="middle" font-size="9.3" font-weight="700" fill="{fg}">{val}</text>'
            )

    return f"""
    <div class="visual-card">
      <div class="visual-caption">9×4 Whitespace &amp; Crowding Heatmap Across All Nine Categories</div>
      <svg viewBox="0 0 580 374" class="deck-svg" role="img" aria-label="9 by 4 heatmap comparing startup crowding, limit severity, margin durability, and open whitespace">
        <rect x="0" y="0" width="580" height="374" rx="10" fill="#FFFDF9"/>
        <text x="16" y="24" font-size="11.5" font-weight="700" fill="#2A211C">Where Capital Is Crowded vs. Where Durable Whitespace Sits Open</text>

        <!-- Column Headers -->
        <text x="22" y="51" font-size="9.2" font-weight="700" fill="#5A4D44">STACK CATEGORY</text>
        <text x="223" y="51" text-anchor="middle" font-size="9.1" font-weight="700" fill="#5A4D44">CROWDING</text>
        <text x="321" y="51" text-anchor="middle" font-size="9.1" font-weight="700" fill="#5A4D44">LIMIT PAIN</text>
        <text x="419" y="51" text-anchor="middle" font-size="9.1" font-weight="700" fill="#5A4D44">MARGIN MOAT</text>
        <text x="517" y="51" text-anchor="middle" font-size="9.1" font-weight="700" fill="#2A211C">WHITESPACE</text>

        {"".join(grid_svg)}

        <!-- Legend -->
        <rect x="14" y="346" width="12" height="12" rx="3" fill="#EFE6D8"/>
        <text x="31" y="356" font-size="8.8" fill="#5A4D44">Low</text>
        <rect x="66" y="346" width="12" height="12" rx="3" fill="#E3D3BE"/>
        <text x="83" y="356" font-size="8.8" fill="#5A4D44">Med</text>
        <rect x="118" y="346" width="12" height="12" rx="3" fill="#2A211C"/>
        <text x="135" y="356" font-size="8.8" fill="#2A211C">High</text>
        <rect x="174" y="346" width="12" height="12" rx="3" fill="#B84A27"/>
        <text x="191" y="356" font-size="8.8" font-weight="700" fill="#2A211C">Open Whitespace (Prime Target)</text>
      </svg>
    </div>
    """


def _svg_uspto_patent_surge() -> str:
    """Slide 14: U.S. Patent Office Text-and-Image AI Patent Surge Chart SVG + Top Filers + 6 Real Patent Clusters."""
    bars_data = [
        ("2023", 939, "#9E8B7B"),
        ("2024", 1141, "#7B6B5E"),
        ("2025", 2754, "#2A211C"),
        ("Jan–Oct 26", 4187, "#B84A27"),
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
            f'<rect x="{bx}" y="{by:.1f}" width="46" height="{bh:.1f}" rx="4" fill="{color}"/>'
            f'<text x="{bx + 23}" y="{by - 6:.1f}" text-anchor="middle" font-size="9.4" font-weight="700" fill="{color}">{val:,}</text>'
            f'<text x="{bx + 23}" y="{base_y + 15}" text-anchor="middle" font-size="8.8" font-weight="600" fill="#5A4D44">{yr}</text>'
        )

    filers = [
        ("SAP", 35, "#2A211C"),
        ("Google", 35, "#5A4D44"),
        ("IBM", 33, "#7B6B5E"),
    ]
    filer_svg: list[str] = []
    for idx, (name, cnt, color) in enumerate(filers):
        fy = 84 + idx * 32
        fw = int((cnt / 35.0) * 110)
        filer_svg.append(
            f'<text x="350" y="{fy + 12}" font-size="9.5" font-weight="700" fill="#2A211C">{name}</text>'
            f'<rect x="404" y="{fy}" width="110" height="16" rx="4" fill="#EFE6D8"/>'
            f'<rect x="404" y="{fy}" width="{fw}" height="16" rx="4" fill="{color}"/>'
            f'<text x="522" y="{fy + 12}" font-size="9.5" font-weight="700" fill="#2A211C">{cnt}</text>'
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
            f'<rect x="{cx}" y="{cy}" width="3.5" height="44" rx="1.5" fill="#B84A27"/>'
            if is_frontier
            else ""
        )
        cluster_svg.append(
            f'<rect x="{cx}" y="{cy}" width="176" height="44" rx="7" fill="#FAF6F0" stroke="#DDD0BD" stroke-width="1.1"/>'
            f'{accent_bar}'
            f'<text x="{cx + 12}" y="{cy + 18}" font-size="9.5" font-weight="700" fill="#2A211C">{pat_id}</text>'
            f'<text x="{cx + 12}" y="{cy + 34}" font-size="8.8" fill="#5A4D44">{html.escape(topic)}</text>'
        )

    return f"""
    <div class="visual-card">
      <div class="visual-caption">U.S. Patent Office Text-and-Image AI Surge (2023–Oct 2026), Top Filers &amp; Claim Clusters</div>
      <svg viewBox="0 0 580 368" class="deck-svg" role="img" aria-label="U.S. Patent Office text-and-image AI filings surging from 939 in 2023 to 4187 in Jan-Oct 2026, top filers SAP, Google, IBM, and six active patent clusters">
        <rect x="0" y="0" width="580" height="368" rx="10" fill="#FFFDF9"/>

        <!-- Top Left: Bar Chart (Single Focal Rust Bar for Jan-Oct 26) -->
        <text x="16" y="24" font-size="10.8" font-weight="700" fill="#2A211C">U.S. Text-and-Image AI Filings (2023–26)</text>
        <rect x="16" y="34" width="94" height="20" rx="5" fill="#EFE6D8" stroke="#C8B9A4"/>
        <text x="63" y="47.5" text-anchor="middle" font-size="8.9" font-weight="700" fill="#2A211C">+84% / Year</text>
        <rect x="118" y="34" width="118" height="20" rx="5" fill="#EFE6D8" stroke="#C8B9A4"/>
        <text x="177" y="47.5" text-anchor="middle" font-size="8.9" font-weight="700" fill="#2A211C">9.99% Peak Share</text>

        <line x1="22" y1="178" x2="318" y2="178" stroke="#2A211C" stroke-width="1.4"/>
        {"".join(bars_svg)}

        <!-- Top Right: Top 2026 AI Text Model Filers -->
        <rect x="336" y="18" width="228" height="178" rx="8" fill="#FAF6F0" stroke="#DDD0BD"/>
        <text x="350" y="40" font-size="10.4" font-weight="700" fill="#2A211C">Top 2026 AI Text Model Filers</text>
        <text x="350" y="56" font-size="8.8" fill="#5A4D44">Enterprise incumbents filing early claims</text>
        {"".join(filer_svg)}
        <text x="350" y="182" font-size="8.6" font-weight="600" fill="#5A4D44">Claims focus on routing &amp; basic prompts</text>

        <!-- Bottom: Active Claim Clusters -->
        <line x1="16" y1="212" x2="564" y2="212" stroke="#E5D9C7" stroke-width="1"/>
        <text x="16" y="234" font-size="10.5" font-weight="700" fill="#2A211C">Inspected U.S. Patent Office Active Claim Clusters</text>
        <text x="564" y="234" text-anchor="end" font-size="8.6" font-weight="600" fill="#5A4D44">Left Bar = Proof &amp; Isolation Frontier</text>
        {"".join(cluster_svg)}
      </svg>
    </div>
    """


def _svg_strategic_playbook() -> str:
    """Slide 18: 3-Column Strategic Playbook SVG (For Founders, Buyers, Investors)."""
    cols = [
        (
            "For Founders",
            "#B84A27",
            "#2A211C",
            [
                ("01", "Own a Hard Limit", "Build where model scale", "cannot erase the wall."),
                ("02", "Ship Proof Bundles", "Pair every action with", "signed test replay logs."),
                ("03", "File System Patents", "Patent deterministic walls,", "not fragile prompt text."),
            ],
            "Win: Compounding Trust",
        ),
        (
            "For Enterprise Buyers",
            "#2A211C",
            "#2A211C",
            [
                ("01", "Demand Hard Walls", "Require locked sandboxes", "and narrow key brokers."),
                ("02", "Audit the Grader", "Reject raw accuracy; ask", "for balanced error scores."),
                ("03", "Start Read-Only", "Move to capped writes", "only after replay proof."),
            ],
            "Win: Zero Unapproved Writes",
        ),
        (
            "For Investors",
            "#5A4D44",
            "#5A4D44",
            [
                ("01", "Avoid Thin Wrappers", "Skip prompt screens lost", "in the next model release."),
                ("02", "Back Whitespace", "Fund proof-carrying exec,", "graders, and diff gates."),
                ("03", "Price Lock-In", "Value owned run ledgers", "that survive model swaps."),
            ],
            "Win: Durable Gross Margin",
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
                f'<rect x="{cx + 8}" y="{ry}" width="152" height="60" rx="6" fill="#FFFDF9" stroke="#DDD0BD"/>'
                f'<rect x="{cx + 14}" y="{ry + 8}" width="20" height="15" rx="4" fill="#EFE6D8"/>'
                f'<text x="{cx + 24}" y="{ry + 18.5}" text-anchor="middle" font-size="8.4" font-weight="700" fill="#2A211C">{num}</text>'
                f'<text x="{cx + 40}" y="{ry + 19}" font-size="9.5" font-weight="700" fill="#2A211C">{html.escape(head)}</text>'
                f'<text x="{cx + 14}" y="{ry + 36}" font-size="8.5" fill="#5A4D44">{html.escape(l1)}</text>'
                f'<text x="{cx + 14}" y="{ry + 49}" font-size="8.5" fill="#5A4D44">{html.escape(l2)}</text>'
            )
        col_svg.append(
            f'<rect x="{cx}" y="40" width="168" height="298" rx="9" fill="#FAF6F0" stroke="#DDD0BD" stroke-width="1.2"/>'
            f'<rect x="{cx}" y="40" width="168" height="32" rx="9" fill="{header_bg}"/>'
            f'<text x="{cx + 84}" y="60.5" text-anchor="middle" font-size="10.8" font-weight="700" fill="#FFFDF9">{html.escape(title)}</text>'
            f'{"".join(rows_svg)}'
            f'<rect x="{cx + 8}" y="298" width="152" height="28" rx="6" fill="{badge_bg}"/>'
            f'<text x="{cx + 84}" y="315.5" text-anchor="middle" font-size="8.8" font-weight="700" fill="#FAF6F0">{html.escape(footer)}</text>'
        )

    return f"""
    <div class="visual-card">
      <div class="visual-caption">Three-Column Strategic Playbook: Founders, Enterprise Buyers &amp; Investors</div>
      <svg viewBox="0 0 560 356" class="deck-svg" role="img" aria-label="Three-column strategic playbook for founders, enterprise buyers, and investors">
        <rect x="0" y="0" width="560" height="356" rx="10" fill="#FFFDF9"/>
        <text x="16" y="24" font-size="11.5" font-weight="700" fill="#2A211C">Actionable Decisions for the 2026–2030 Agent Infrastructure Cycle</text>
        {"".join(col_svg)}
      </svg>
    </div>
    """


# ---------------------------------------------------------------------------
# 18-Slide Keynote Narrative Definition
# ---------------------------------------------------------------------------


def build_landscape_slides() -> list[dict[str, Any]]:
    return [
        # ---------------- ACT 1: FOUNDATIONS (Slides 01-04) ----------------
        {
            "act": "Act 1 · Foundations",
            "icon": "compass",
            "kicker": "Keynote Opening · 2026–2030 Landscape",
            "title": "AI Agents 2026–2030: Research Frontier, Startups, Patents & Whitespace",
            "thesis": "Fluency is now abundant; the next five years of durable enterprise value belong to systems that prove multi-step actions stayed safe and accurate.",
            "bullets": [
                "Across 9 engineering fields, 36 active startups, and 4,187 Jan–Oct 2026 U.S. Patent Office text-and-image AI filings, capital crowds demos while control layers stay open.",
                "Every production agent failure traces back to 6 permanent system limits that larger model weights cannot repeal alone.",
                "This briefing maps the full landscape from first principles so founders, buyers, and investors separate thin wrappers from compounding moats.",
            ],
            "deep_why": "Why do billions in AI model investment still leave enterprise teams unable to trust automated multi-step software workers?",
            "stat_value": "9 Fields · 36 Firms",
            "stat_label": "Complete 2026–2030 research, startup, patent & whitespace map",
            "visual_html": render_embedded_image_card(
                "landscape-startup-ecosystem-25d.jpg",
                "2.5D Coffee-Cream map of the AI agent startup ecosystem across research, infrastructure, and whitespace",
                "Figure 1 · AI Agents 2026–2030: Research Frontier, Startup Ecosystem & Open Whitespace",
            ),
            "notes": "Set the frame clearly: this briefing avoids hype and jargon. We trace every startup category and patent cluster back to concrete system limits.",
        },
        {
            "act": "Act 1 · Foundations",
            "icon": "loop",
            "kicker": "Plain-English Primer",
            "title": "How an AI Agent Loop Actually Works in Plain Words",
            "thesis": "An AI agent is not a mysterious mind; it is a four-step software loop pairing a text-predicting model with locked tools and independent checks.",
            "bullets": [
                "Each turn sends a working block of rules, history, and tool output to the model, which selects one structured command.",
                "That command runs inside an isolated computer box so a mistake cannot touch production files, billing records, or private keys.",
                "An independent checker grades the resulting files or numbers; the loop repeats until checks pass or a human approves the proof bundle.",
            ],
            "deep_why": "Which part of the four-step loop actually causes production failures when a team moves from single-turn chat to multi-step work?",
            "stat_value": "4-Step Loop",
            "stat_label": "Read state -> Pick action -> Run in box -> Verify output",
            "visual_html": _svg_agent_loop_and_primer(),
            "notes": "Use this slide to level-set mixed executive and technical rooms. Remind the audience they can press G at any time to open the plain-English glossary.",
        },
        {
            "act": "Act 1 · Foundations",
            "icon": "limits",
            "kicker": "First-Principles Floor",
            "title": "Six Hard Limits That Larger Models Alone Cannot Repeal",
            "thesis": "Bigger models improve single-step text replies, yet six physical, security, and feedback limits remain permanent systems engineering laws.",
            "bullets": [
                "Rework & Waiting and No Hard Wall persist whenever changing line 1 forces 6.5x repeated math or rules share one stream with hostile text.",
                "Bad Grader Score and Late Signal persist whenever rubber-stamp checkers report 78.2% raw scores or teams wait until step 40 to inspect work.",
                "Missing Facts and Narrow Tries persist whenever parallel writers overwrite shared files or retries keep a broken first guess in view.",
            ],
            "deep_why": "Why do these six limits survive every frontier model release instead of disappearing with the next generation of model weights?",
            "stat_value": "6 Hard Limits",
            "stat_label": "Rework · Hard Wall · Grader · Facts · Tries · Signal",
            "visual_html": _svg_six_hard_limits_matrix(),
            "notes": "Anchor the room here: every startup valuation and patent claim in the rest of this deck succeeds or fails based on which of these six limits it removes.",
        },
        {
            "act": "Act 1 · Foundations",
            "icon": "grid9",
            "kicker": "Research Frontier",
            "title": "Nine Engineering Fields & Twenty-Seven Open Problems",
            "thesis": "Production agent reliability decomposes cleanly into nine engineering domains, each carrying three unsolved problems across current research.",
            "bullets": [
                "Execution domains (F1–F3) govern memory recall, locked tool isolation, and single-writer locks across cooperating software workers.",
                "Verification domains (F4–F6) govern balanced graders, branch recovery search, and exact word-piece training logs without silent drift.",
                "Operations domains (F7–F9) govern small human review diffs, split prompt-and-reply serving, and plain-language team contracts.",
            ],
            "deep_why": "How do 27 separate academic and lab bottlenecks collapse into a single buildable systems roadmap?",
            "stat_value": "9 Fields · 27 Probs",
            "stat_label": "Three concrete open engineering problems in every stack layer",
            "visual_html": _svg_nine_fields_27_problems(),
            "notes": "Highlight the burnt-rust accent bars (F2 Tools & Sandboxes, F4 Evals & Graders, F7 Human Review) — these three domains hold the widest commercial whitespace.",
        },
        # ---------------- ACT 2: STARTUPS (Slides 05-08) ----------------
        {
            "act": "Act 2 · Startups",
            "icon": "bridge_lab",
            "kicker": "Lab to Market",
            "title": "From University Lab to Production Startup",
            "thesis": "Academic papers prove narrow mechanisms on clean benchmarks, while startups must survive messy permissions, billing caps, and legacy tools.",
            "bullets": [
                "University labs publish breakthroughs on search trees, memory graphs, and verification math, usually tested on static offline datasets.",
                "Production startups stall when they copy a paper's prompt loop without tenant isolation, replayable logs, and operator stop switches.",
                "The strongest 2025–2026 companies translate one hard-limit theorem directly into a narrow, auditable enterprise control plane.",
            ],
            "deep_why": "What breaks during the handoff from a reproducible academic paper to a multi-tenant enterprise software product?",
            "stat_value": "Lab -> Prod Gap",
            "stat_label": "Benchmarks test single runs; buyers audit every failure mode",
            "visual_html": render_embedded_image_card(
                "landscape-research-to-startup-25d.jpg",
                "2.5D Coffee-Cream illustration bridging university research labs to production startup infrastructure",
                "Figure 2 · Translation Bridge: From University Lab Mechanism to Production Control Plane",
            ),
            "notes": "Point out that research ideas take 12 to 24 months to harden into enterprise infrastructure, creating a predictable window for focused builders.",
        },
        {
            "act": "Act 2 · Startups",
            "icon": "ecosystem",
            "kicker": "Market Map",
            "title": "Nine-Category Startup Ecosystem Map (2025–2026)",
            "thesis": "Thirty-six leading startups now map directly onto the nine engineering fields, revealing intense crowding in coding screens and model serving.",
            "bullets": [
                "Memory (Letta, Mem0, Zep, Sentra), Sandboxes (E2B, Daytona, Modal, Runloop), and Orchestration (LangGraph, CrewAI, Temporal, Google ADK) anchor the runtime.",
                "Evals (Braintrust, Langfuse, Arize, Promptfoo), Coding Agents (Cursor, Cognition, Poolside, Factory), and Review Gates (Graphite, CodeRabbit, Greptile, Qodo) compete for developer workflows.",
                "Post-Training (Prime Intellect, Tinker, OpenPipe, SkyRL), Serving (vLLM, SGLang, Fireworks, Together), and Security (Lakera, Protect AI, Patronus, CalypsoAI) form the compute and defense base.",
            ],
            "deep_why": "When 36 well-funded startups already cover every box on the market map, why do enterprise deployments still stall in pilot?",
            "stat_value": "36 Active Startups",
            "stat_label": "Verified 2025–2026 leaders mapped across all 9 stack layers",
            "visual_html": _svg_startup_ecosystem_map(),
            "notes": "Pause on this map: every single name listed is a real, active 2025–2026 company. The next three slides dissect where these categories still leave major gaps.",
        },
        {
            "act": "Act 2 · Startups",
            "icon": "quadrant",
            "kicker": "Category Deep Dive · Execution",
            "title": "Sandboxes & Execution: Containment vs. Replayable Proof",
            "thesis": "Current sandbox startups excel at fast container startup and isolation, yet none bundle narrow key brokering with signed replayable proof.",
            "bullets": [
                "E2B, Daytona, Modal, and Runloop cluster in high containment, giving agents fast isolated computer boxes that cut host escapes from 38% to 1.5%.",
                "Passive observability loggers sit in the lower-right: they record what went wrong after an unsafe command already executed.",
                "The top-right quadrant — Proof-Carrying Execution pairing locked boxes, scoped credentials, and tamper-proof fingerprint replay logs — remains wide open.",
            ],
            "deep_why": "Why do security leaders still block sandboxed agents even when the code runs inside an isolated computer box?",
            "stat_value": "38% -> 1.5%",
            "stat_label": "Escape drop from locked walls; replay proof enables sign-off",
            "visual_html": _svg_sandbox_quadrant(),
            "notes": "Highlight the open top-right target box. Containment stops immediate damage, while replayable proof satisfies enterprise compliance audits.",
        },
        {
            "act": "Act 2 · Startups",
            "icon": "memory",
            "kicker": "Category Deep Dive · Memory",
            "title": "Memory & Context: Flat Notes vs. Self-Edited Files vs. Governed Graphs",
            "thesis": "Enterprise memory is shifting from unstructured chat dumps toward time-aware graphs that track fact expiry, source fingerprints, and tenant walls.",
            "bullets": [
                "Flat notes grow every turn, re-read outdated prices or policies, and mix unrelated logs until the working block overflows.",
                "Self-edited summary files shrink prompt length, yet silent overwrites erase audit history and break multi-user permission boundaries.",
                "Time-aware governed graphs stamp every fact with valid dates, pinned source fingerprints, and per-tenant read gates so agents cite verifiable state.",
            ],
            "deep_why": "Why does an agent with access to ten thousand company documents still quote last quarter's cancelled policy to a customer?",
            "stat_value": "3 Memory Tiers",
            "stat_label": "Flat notes -> Self-edited files -> Time-aware governed graph",
            "visual_html": _svg_memory_architectures(),
            "notes": "Connect this to Letta, Mem0, Zep, and Sentra: each pushes past flat chat logs, yet enterprise-grade provenance and deletion audits remain underbuilt.",
        },
        # ---------------- ACT 3: ECONOMICS (Slides 09-11) ----------------
        {
            "act": "Act 3 · Economics",
            "icon": "grader",
            "kicker": "Verification Reality",
            "title": "Grader Reality: Why Vanity Scores Hide Silent Failures",
            "thesis": "A rubber-stamp grader reports 78.2% raw accuracy while scoring 0.000 on balanced error, and a 15% false-pass rate caps 64 retries at 60%.",
            "bullets": [
                "On skewed task sets where most samples pass, approving every output blindly produces an impressive 78.2% headline number while catching zero defects.",
                "Balanced scoring exposes the illusion immediately by rating a rubber-stamp checker at 0.000.",
                "When a checker passes 15% of broken runs, throwing 64x more retry compute at the model still hits a hard 60% true success ceiling.",
            ],
            "deep_why": "Why does spending 64 times more inference compute on retries fail to push real workflow reliability past 60%?",
            "stat_value": "78.2% vs 0.000",
            "stat_label": "Raw score illusion · 15% false-pass rate caps 64 tries at 60%",
            "visual_html": _svg_grader_reality_chart(),
            "notes": "This is one of the highest-impact technical slides in the deck. Buyers and founders routinely over-spend on retries instead of hardening the checker.",
        },
        {
            "act": "Act 3 · Economics",
            "icon": "compute",
            "kicker": "Compute & Margin Math",
            "title": "Training & Serving Economics: Three Measured Compute Multipliers",
            "thesis": "Unit economics in agent systems are won by eliminating repeated prompt math, storing exact word-piece IDs, and decoupling slow worker queues.",
            "bullets": [
                "Freezing fixed rules at the top of a 12-turn session cuts repeated prompt math by 84.6%, dropping workload from 245,000 words to 37,800 words.",
                "Logging exact word-piece IDs instead of re-encoding raw text speeds multi-turn training replay by 7.15x and removes silent ID mismatch bugs.",
                "Decoupling slow tool tasks into a background parallel training queue lifts chip utilization from 29% lockstep waiting past 90% active use.",
            ],
            "deep_why": "How can two startups running the exact same base model show a 6x difference in gross margin on identical enterprise workflows?",
            "stat_value": "84.6% · 7.15× · >90%",
            "stat_label": "Saved prompt math · Exact-ID replay · Background parallel use",
            "visual_html": _svg_training_serving_economics(),
            "notes": "Tie these three numbers directly to gross margin: thin wrappers bleed compute on unfrozen prompts and idle compute chips; disciplined systems keep 60–75% software margins.",
        },
        {
            "act": "Act 3 · Economics",
            "icon": "review",
            "kicker": "Human Bottleneck",
            "title": "Human Review & Multi-Agent Control: Stopping Parallel Clashes",
            "thesis": "Uncontrolled parallel agents create file collisions and 1,800-line diffs; a single serialized writer shipping small proof diffs restores human speed.",
            "bullets": [
                "When multiple agents edit the same files concurrently, overwritten lines and broken imports turn automated coding into an engineering cleanup tax.",
                "Separating parallel read-only scouts from one serialized writer eliminates file clashes while preserving fast codebase discovery.",
                "Capping pull requests to compact 120-line proof-carrying diffs with attached test outputs lets senior engineers verify changes in minutes.",
            ],
            "deep_why": "Why do engineering teams often see merge velocity drop after turning on fleets of parallel coding agents?",
            "stat_value": "1 Writer + Proof",
            "stat_label": "Parallel read scouts + serialized writes + 120-line proof diffs",
            "visual_html": _svg_human_review_control(),
            "notes": "Connect this to Graphite, CodeRabbit, Greptile, and Qodo: review throughput is the real speed limit of software engineering, not code generation speed.",
        },
        # ---------------- ACT 4: WHITESPACE & PATENTS (Slides 12-15) ----------------
        {
            "act": "Act 4 · Whitespace & Patents",
            "icon": "canyon",
            "kicker": "The Structural Gap",
            "title": "The Whitespace Canyon: Where Every Current Category Still Breaks",
            "thesis": "Point tools solve isolated slices of the agent loop, leaving an unbridged canyon between fast execution, verified grading, and human sign-off.",
            "bullets": [
                "Sandbox vendors isolate containers without verifying business outputs; eval vendors score logs without enforcing live permission walls.",
                "Enterprise buyers must stitch together five separate vendors, breaking replayable audit trails at every handoff boundary.",
                "Crossing the canyon requires one connected operating plane where isolation, balanced grading, and human proof bundles share one ledger.",
            ],
            "deep_why": "Why does assembling five point tools still leave enterprises with an un-auditable agent stack?",
            "stat_value": "The Canyon",
            "stat_label": "Unbridged gap between isolated execution and signed audit proof",
            "visual_html": render_embedded_image_card(
                "landscape-whitespace-canyon-25d.jpg",
                "2.5D Coffee-Cream illustration of the whitespace canyon separating point tools from unified proof-carrying systems",
                "Figure 3 · The Whitespace Canyon: Disconnected Point Tools vs. Unified Proof-Carrying Control",
            ),
            "notes": "Let the visual breathe here. This is the pivot from diagnosing today's fragmented market to pinpointing exact investable whitespace.",
        },
        {
            "act": "Act 4 · Whitespace & Patents",
            "icon": "heatmap",
            "kicker": "Category Matrix",
            "title": "Whitespace & Crowding Heatmap Across All Nine Categories",
            "thesis": "Scoring all nine categories on crowding, hard-limit pain, margin durability, and open whitespace exposes four prime high-margin targets.",
            "bullets": [
                "Orchestration and raw Model Serving show high startup crowding and thin margins as base model providers absorb simple routing and inference.",
                "Sandboxes & Execution, Evals & Graders, Code Review Gates, and Security Walls combine severe limit pain with open enterprise whitespace.",
                "Memory & Context and Post-Training Infrastructure offer high margin durability for teams that own verifiable, time-stamped run ledgers.",
            ],
            "deep_why": "Which four categories combine severe unresolved system limits with low vendor lock-in and high enterprise willingness to pay?",
            "stat_value": "4 Prime Targets",
            "stat_label": "Proof sandboxes · Balanced graders · Diff gates · Hard walls",
            "visual_html": _svg_whitespace_heatmap(),
            "notes": "Walk across the burnt-rust 'Open' cells in the right column. Those four rows represent the highest-conviction whitespace for 2026–2030.",
        },
        {
            "act": "Act 4 · Whitespace & Patents",
            "icon": "patent_surge",
            "kicker": "Patent Intelligence",
            "title": "U.S. Patent Office Text-and-Image AI Surge & Active Claim Clusters",
            "thesis": "U.S. Patent Office text-and-image AI filings surged 4.5x from 939 in 2023 to 4,187 in Jan–Oct 2026 (+84% year-over-year), led by SAP, Google, and IBM.",
            "bullets": [
                "Annual U.S. Patent Office text-and-image AI filings climbed from 939 (2023) to 1,141 (2024), 2,754 (2025), and 4,187 through October 2026 (9.99% peak share).",
                "Top 2026 AI text model patent filers — SAP (35), Google (35), and IBM (33) — are locking down prompt routing, basic guardrails, and enterprise connectors.",
                "Active clusters including US12412138B1, US12450494B1, US12111859B2, US12346713B1, US20250165890A1, and US20260017525A1 show rising focus on isolation and audit logs.",
            ],
            "deep_why": "What are SAP, Google, and IBM patenting today, and where do startups still have clean freedom to file defensible systems patent rights?",
            "stat_value": "4,187 Filings (+84%)",
            "stat_label": "Jan–Oct 2026 U.S. Patent Office surge · 9.99% peak filing share",
            "visual_html": _svg_uspto_patent_surge(),
            "notes": "Cite the exact U.S. Patent Office figures and real patent/publication numbers. Emphasize that incumbents are filing early, yet deterministic proof-carrying control planes remain thinly claimed.",
        },
        {
            "act": "Act 4 · Whitespace & Patents",
            "icon": "patent_shield",
            "kicker": "Defensible Patent Map",
            "title": "Patent Terrain: Crowded Claims vs. Open Defensible Patent Rights",
            "thesis": "Prompt templates and generic chat routing are crowded and brittle; defensible patent rights live in deterministic walls, balanced graders, and signed ledgers.",
            "bullets": [
                "Crowded claim zones cover prompt formatting, basic tool selection, and surface-level text filters that expire when base models upgrade.",
                "Open patent protection zones cover cross-plane mechanisms: key-brokered sandboxes, exact-ID replay logs, and false-pass-bounded grading loops.",
                "Startups that patent verifiable execution and audit protocols build durable freedom to operate before enterprise incumbents consolidate the stack.",
            ],
            "deep_why": "Why do software patents on prompt chains lose value in twelve months while patents on deterministic verification protocols compound for a decade?",
            "stat_value": "Open Patent Frontier",
            "stat_label": "Deterministic walls + exact-ID ledgers + proof-carrying diffs",
            "visual_html": render_embedded_image_card(
                "landscape-patent-terrain-25d.jpg",
                "2.5D Coffee-Cream terrain map contrasting crowded patent ridges with open defensible patent valleys",
                "Figure 4 · Patent Terrain: Crowded Prompt Claims vs. Open Defensible Patent Protection",
            ),
            "notes": "Contrast surface-level prompt filings with systems-level mechanisms tied directly to the 6 hard limits.",
        },
        # ---------------- ACT 5: STRATEGY (Slides 16-18) ----------------
        {
            "act": "Act 5 · Strategy",
            "icon": "moat_layers",
            "kicker": "Value-Chain Economics",
            "title": "Value-Chain Margin Shift: Thin Wrappers vs. Compounding Moats",
            "thesis": "As base model prices fall, gross margin migrates away from thin prompt screens toward systems of record that own verified run ledgers.",
            "bullets": [
                "Thin wrappers that only format prompts or call remote model services suffer margin compression whenever a base model absorbs their features natively.",
                "Compounding moats accumulate four durable assets: tenant isolation policies, domain automated checkers, replayable audit trails, and verified run history.",
                "When a company swaps underlying AI models, thin wrappers get replaced while the verification and governance plane stays anchored.",
            ],
            "deep_why": "Which layer of the AI agent stack keeps pricing power even if base model inference prices drop another 90%?",
            "stat_value": "Margin Migration",
            "stat_label": "Value shifts from thin prompt screens to verified control planes",
            "visual_html": render_embedded_image_card(
                "landscape-compounding-moat-25d.jpg",
                "2.5D Coffee-Cream illustration comparing eroding thin wrappers against compounding verification moats",
                "Figure 5 · Value-Chain Margin Shift: Eroding Thin Wrappers vs. Compounding Proof Moats",
            ),
            "notes": "Summarize the economic rule of thumb: if your product gets deleted when a new model ships, you are a wrapper; if your verification ledger gets richer, you are a moat.",
        },
        {
            "act": "Act 5 · Strategy",
            "icon": "horizon",
            "kicker": "3–5 Year Outlook",
            "title": "Next 3–5 Years Horizon: 2026 → 2028 → 2030",
            "thesis": "The market will move from ad-hoc chat pilots in 2026 to mandatory sandboxed execution in 2028 and audited proof-carrying standards by 2030.",
            "bullets": [
                "2026 (Pilot & Fragmentation): Teams test 36+ point tools while security reviews block unverified writes in finance, code, and legal.",
                "2028 (Consolidation & Hard Walls): Locked sandboxes, narrow key brokers, and balanced graders become baseline procurement checkboxes.",
                "2030 (Proof-Carrying Standard): Insurers, regulators, and enterprise buyers mandate signed proof bundles and replayable audit ledgers for every automated action.",
            ],
            "deep_why": "What procurement and compliance forces turn proof-carrying execution from an optional feature in 2026 into an industry floor by 2030?",
            "stat_value": "2026 -> 2028 -> 2030",
            "stat_label": "Fragmented pilots -> Hard walls -> Audited proof-carrying floor",
            "visual_html": render_embedded_image_card(
                "landscape-2030-horizon-25d.jpg",
                "2.5D Coffee-Cream architectural horizon depicting the 2026 to 2028 to 2030 evolution of AI agent infrastructure",
                "Figure 6 · Three-Phase Market Horizon: 2026 Pilots to 2030 Proof-Carrying Standard",
            ),
            "notes": "Walk the timeline from left to right. The winners of 2030 are building the audit and verification floor in 2026 before compliance makes it mandatory.",
        },
        {
            "act": "Act 5 · Strategy",
            "icon": "playbook",
            "kicker": "Closing Action Plan",
            "title": "Strategic Playbook: Concrete Moves for Founders, Buyers & Investors",
            "thesis": "Every stakeholder can act today by anchoring decisions on the six hard limits, balanced grading, and replayable proof bundles.",
            "bullets": [
                "Founders: Build directly on an unrepealable hard limit, ship compact proof bundles on every action, and patent deterministic control mechanisms.",
                "Enterprise Buyers: Require locked sandboxes and balanced grader scores during diligence, starting every pilot read-only before enabling capped writes.",
                "Investors: Avoid thin prompt wrappers vulnerable to model upgrades; back open whitespace in proof-carrying execution, graders, diff gates, and security walls.",
            ],
            "deep_why": "What single diligence question separates a durable 2030 infrastructure company from a fragile 2026 demo?",
            "stat_value": "3 Action Playbooks",
            "stat_label": "Founders · Enterprise Buyers · Investors — ready to execute",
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
            <section class="slide" data-slide-index="{idx}" data-act="{html.escape(slide['act'])}" aria-label="Slide {num:02d}: {html.escape(slide['title'])}">
              <header class="slide-header">
                <div class="slide-meta">
                  {icon_html}
                  <span class="act-pill">{html.escape(slide['act'])}</span>
                  <span class="kicker-text">{html.escape(slide['kicker'])}</span>
                </div>
                <span class="slide-num">{num:02d} / {total:02d}</span>
              </header>

              <div class="slide-body">
                <div class="slide-copy">
                  <h1 class="slide-title">{html.escape(slide['title'])}</h1>
                  <p class="slide-thesis">{html.escape(slide['thesis'])}</p>
                  <ul class="slide-bullets">
                    {bullets_html}
                  </ul>
                  <div class="deep-why-box">
                    <span class="deep-why-label">First-Principles Question</span>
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
                <div class="notes-label">Presenter Notes · Slide {num:02d}</div>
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
    :root {{
      --cream: #FAF6F0;
      --cream-deep: #EFE6D8;
      --paper: #FFFDF9;
      --espresso: #2A211C;
      --espresso-muted: #5A4D44;
      --rust: #B84A27;
      --rust-soft: #F6E5DE;
      --border: #DDD0BD;
      --font-serif: Georgia, "Iowan Old Style", "Palatino Linotype", Palatino, serif;
      --font-sans: system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
      --font-mono: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
    }}

    * {{ box-sizing: border-box; }}

    html, body {{
      margin: 0;
      padding: 0;
      background: var(--cream-deep);
      color: var(--espresso);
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
      background: var(--espresso);
      color: var(--cream);
      border-bottom: 1px solid #4A3D35;
    }}

    .brand-group {{
      display: flex;
      align-items: center;
      gap: 10px;
      font-size: 13px;
      font-weight: 600;
    }}

    .brand-tag {{
      background: rgba(250, 246, 240, 0.14);
      color: var(--cream);
      border: 1px solid rgba(250, 246, 240, 0.25);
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
      border: 1px solid rgba(250, 246, 240, 0.25);
      background: rgba(250, 246, 240, 0.08);
      color: var(--cream);
      padding: 5px 10px;
      border-radius: 5px;
      font-size: 12px;
      font-weight: 600;
      cursor: pointer;
      transition: background 0.15s ease, border-color 0.15s ease;
      text-decoration: none;
    }}

    .act-btn:hover, .ctrl-btn:hover {{
      background: rgba(250, 246, 240, 0.18);
    }}

    .act-btn.is-current {{
      background: var(--rust);
      border-color: var(--rust);
      color: #FFFDF9;
    }}

    .ctrl-btn.is-toggled {{
      background: var(--cream);
      color: var(--espresso);
      border-color: var(--cream);
    }}

    .ctrl-btn-primary {{
      background: var(--cream);
      border-color: var(--cream);
      color: var(--espresso);
    }}

    .ctrl-btn-primary:hover {{
      background: var(--cream-deep);
      border-color: var(--cream-deep);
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
      background: rgba(250, 246, 240, 0.12);
      min-width: 68px;
      text-align: center;
    }}

    .progress-track {{
      height: 3px;
      background: #D9CCB9;
      width: 100%;
    }}

    .progress-fill {{
      height: 100%;
      width: {100.0 / total:.2f}%;
      background: var(--espresso);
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
      background:
        radial-gradient(circle at 14% 12%, rgba(255, 253, 249, 0.72), transparent 52%),
        radial-gradient(circle at 88% 88%, rgba(239, 230, 216, 0.55), transparent 50%),
        var(--cream);
      border: 1px solid var(--border);
      outline: 1px solid rgba(255, 253, 249, 0.85);
      outline-offset: -5px;
      border-radius: 16px;
      box-shadow:
        0 20px 44px rgba(42, 33, 28, 0.11),
        0 3px 10px rgba(42, 33, 28, 0.05);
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
      border-bottom: 1px solid var(--border);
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
      border-radius: 8px;
      background: var(--paper);
      border: 1px solid var(--border);
      box-shadow: 0 1px 4px rgba(42, 33, 28, 0.06);
      flex-shrink: 0;
    }}

    .act-pill {{
      background: var(--cream-deep);
      color: var(--espresso);
      border: 1px solid var(--border);
      font-size: 11px;
      font-weight: 700;
      text-transform: uppercase;
      letter-spacing: 0.05em;
      padding: 3px 10px;
      border-radius: 999px;
    }}

    .kicker-text {{
      font-size: 12.5px;
      font-weight: 600;
      color: var(--espresso-muted);
      letter-spacing: 0.01em;
    }}

    .slide-num {{
      font-family: var(--font-mono);
      font-size: 12px;
      font-weight: 700;
      color: var(--espresso-muted);
      background: var(--cream-deep);
      border: 1px solid var(--border);
      padding: 2px 8px;
      border-radius: 999px;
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
      font-size: 27px;
      line-height: 1.16;
      margin: 0 0 12px;
      color: var(--espresso);
      letter-spacing: -0.015em;
    }}

    .slide-thesis {{
      font-size: 15px;
      line-height: 1.48;
      color: var(--espresso-muted);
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
      font-size: 14px;
      line-height: 1.46;
      color: var(--espresso);
    }}

    .takeaway-icon {{
      display: inline-flex;
      align-items: center;
      justify-content: center;
      width: 24px;
      height: 24px;
      border-radius: 50%;
      background: var(--cream-deep);
      border: 1px solid #D4C6B3;
      flex-shrink: 0;
      margin-top: 1px;
    }}

    .takeaway-text {{
      flex: 1;
    }}

    .deep-why-box {{
      background: var(--cream-deep);
      border: 1px solid var(--border);
      border-left: 4px solid var(--espresso);
      border-radius: 9px;
      padding: 11px 14px;
      margin-top: auto;
    }}

    .deep-why-label {{
      display: inline-block;
      font-family: var(--font-mono);
      font-size: 10.5px;
      font-weight: 700;
      text-transform: uppercase;
      letter-spacing: 0.06em;
      color: var(--espresso-muted);
      margin-bottom: 4px;
    }}

    .deep-why-box p {{
      margin: 0;
      font-family: var(--font-serif);
      font-style: italic;
      font-size: 13.6px;
      line-height: 1.44;
      color: var(--espresso);
    }}

    .slide-visual-col {{
      display: flex;
      flex-direction: column;
      gap: 12px;
    }}

    .stat-banner {{
      background: var(--espresso);
      color: var(--cream);
      border-radius: 10px;
      padding: 11px 15px;
      display: flex;
      justify-content: space-between;
      align-items: baseline;
      gap: 12px;
      box-shadow: 0 4px 12px rgba(42, 33, 28, 0.14);
    }}

    .stat-value {{
      font-family: var(--font-mono);
      font-size: 16.8px;
      font-weight: 700;
      color: var(--cream);
      white-space: nowrap;
    }}

    .stat-label {{
      font-size: 11.8px;
      color: var(--cream-deep);
      text-align: right;
    }}

    .visual-card {{
      background: var(--paper);
      border: 1px solid var(--border);
      border-radius: 11px;
      padding: 11px 12px;
      box-shadow: 0 2px 8px rgba(42, 33, 28, 0.04);
    }}

    .visual-image-card img {{
      display: block;
      width: 100%;
      height: auto;
      max-height: 375px;
      object-fit: cover;
      border-radius: 7px;
      border: 1px solid var(--cream-deep);
    }}

    .visual-caption {{
      font-family: var(--font-mono);
      font-size: 10.6px;
      font-weight: 600;
      color: var(--espresso-muted);
      margin-top: 1px;
      margin-bottom: 7px;
      letter-spacing: 0.01em;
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
      background: #FFFDF9;
      border: 1px dashed var(--border);
      border-radius: 8px;
    }}

    body.show-notes .speaker-notes {{
      display: block;
    }}

    .notes-label {{
      font-family: var(--font-mono);
      font-size: 11px;
      font-weight: 700;
      color: var(--espresso);
      text-transform: uppercase;
      letter-spacing: 0.05em;
      margin-bottom: 4px;
    }}

    .speaker-notes p {{
      margin: 0;
      font-size: 13.3px;
      line-height: 1.48;
      color: var(--espresso-muted);
    }}

    .slide-footer {{
      display: flex;
      justify-content: space-between;
      align-items: center;
      gap: 12px;
      margin-top: 14px;
      padding-top: 9px;
      border-top: 1px solid var(--border);
      font-size: 11.4px;
      color: var(--espresso-muted);
    }}

    .kbd-hint {{
      max-width: 1280px;
      margin: 0 auto 28px;
      padding: 0 20px;
      font-size: 12px;
      color: var(--espresso-muted);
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
      background: var(--paper);
      border: 1px solid var(--border);
      border-radius: 999px;
      padding: 5px 13px;
      box-shadow: 0 2px 6px rgba(42, 33, 28, 0.05);
    }}

    kbd {{
      font-family: var(--font-mono);
      font-size: 11px;
      background: var(--cream-deep);
      border: 1px solid var(--border);
      border-radius: 4px;
      padding: 1px 6px;
      color: var(--espresso);
    }}

    .glossary-backdrop {{
      display: none;
      position: fixed;
      inset: 0;
      z-index: 90;
      background: rgba(42, 33, 28, 0.42);
    }}

    .glossary-drawer {{
      display: none;
      position: fixed;
      top: 0;
      right: 0;
      bottom: 0;
      z-index: 100;
      width: min(440px, 94vw);
      background: var(--cream);
      border-left: 2px solid var(--espresso);
      box-shadow: -14px 0 36px rgba(42, 33, 28, 0.24);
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
      border-bottom: 1px solid var(--border);
    }}

    .glossary-drawer-kicker {{
      font-family: var(--font-mono);
      font-size: 10.5px;
      font-weight: 700;
      text-transform: uppercase;
      letter-spacing: 0.06em;
      color: var(--espresso-muted);
      margin-bottom: 3px;
    }}

    .glossary-drawer-title {{
      font-family: var(--font-serif);
      font-size: 20px;
      line-height: 1.2;
      margin: 0;
      color: var(--espresso);
    }}

    .glossary-close-btn {{
      appearance: none;
      border: 1px solid var(--border);
      background: var(--paper);
      color: var(--espresso);
      border-radius: 6px;
      padding: 5px 10px;
      font-size: 12px;
      font-weight: 600;
      cursor: pointer;
      white-space: nowrap;
    }}

    .glossary-close-btn:hover {{
      background: var(--cream-deep);
      border-color: var(--espresso);
      color: var(--espresso);
    }}

    .glossary-drawer-intro {{
      margin: 0;
      font-size: 13px;
      line-height: 1.45;
      color: var(--espresso-muted);
    }}

    .glossary-list {{
      margin: 0;
      padding: 0;
      display: flex;
      flex-direction: column;
      gap: 10px;
    }}

    .glossary-item {{
      background: var(--paper);
      border: 1px solid var(--border);
      border-left: 3px solid var(--espresso);
      border-radius: 8px;
      padding: 10px 12px;
    }}

    .glossary-term {{
      font-family: var(--font-serif);
      font-size: 14px;
      font-weight: 700;
      color: var(--espresso);
      margin: 0 0 3px;
    }}

    .glossary-def {{
      margin: 0;
      font-size: 12.8px;
      line-height: 1.45;
      color: var(--espresso-muted);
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
        background: var(--cream) !important;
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
        background: var(--cream) !important;
        box-shadow: none !important;
        outline: none !important;
        border: 1px solid var(--border) !important;
        border-radius: 8px !important;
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
        <h2 class="glossary-drawer-title" id="glossary-drawer-title">10-Term Plain-English Glossary</h2>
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
        badge_text="KEYNOTE DECK",
        deck_title="AI Agents 2026–2030 · Frontier, Startups, Patents & Whitespace",
        deck_subtitle="18-slide visual-first keynote mapping 9 engineering fields, 36 startups, U.S. Patent Office claim clusters, and open whitespace.",
        footer_left="Agent OS Platform · State of the Field, Startups, Patents & Whitespace",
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
