#!/usr/bin/env python3
"""Deterministically export standalone Conference Deck and Technical Whitepaper HTML files.

Reads:
  - knowledge/cmu-11768/conference-deck.json
  - knowledge/cmu-11768/WHITEPAPER.md
  - knowledge/cmu-11768/curriculum.json

Writes:
  - apps/web/public/exports/cmu-11768-conference-deck.html
  - apps/web/public/exports/cmu-11768-whitepaper.html

Pure Python 3.12 stdlib, zero external dependencies, 100% deterministic output.
"""

from __future__ import annotations

import argparse
import hashlib
import html
import json
import re
import sys
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_DECK_JSON = REPO_ROOT / "knowledge" / "cmu-11768" / "conference-deck.json"
DEFAULT_WHITEPAPER_MD = REPO_ROOT / "knowledge" / "cmu-11768" / "WHITEPAPER.md"
DEFAULT_CURRICULUM_JSON = REPO_ROOT / "knowledge" / "cmu-11768" / "curriculum.json"
DEFAULT_EXPORT_DIR = REPO_ROOT / "apps" / "web" / "public" / "exports"


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def rewrite_illustration_path(url: str | None) -> str | None:
    """Map /illustrations/... -> ../illustrations/... for both web and local offline use."""
    if not url:
        return None
    if url.startswith("/illustrations/"):
        return ".." + url
    if url.startswith("illustrations/"):
        return "../" + url
    return url


def slugify(text: str) -> str:
    cleaned = re.sub(r"`([^`]+)`", r"\1", text)
    cleaned = re.sub(r"\*\*([^*]+)\*\*", r"\1", cleaned)
    cleaned = re.sub(r"\*([^*]+)\*", r"\1", cleaned)
    cleaned = re.sub(r"[^a-zA-Z0-9]+", "-", cleaned.strip().lower()).strip("-")
    return cleaned or "section"


def render_inline_markdown(text: str) -> str:
    """Render inline markdown (code, links, bold, italic) with safe HTML escaping."""
    tokens: list[str] = []

    def _stash(html_fragment: str) -> str:
        idx = len(tokens)
        tokens.append(html_fragment)
        return f"\x00TOK{idx}\x00"

    # 1. Inline code spans first so inner *, _, <, > are untouched
    def _code_repl(match: re.Match[str]) -> str:
        return _stash(f"<code>{html.escape(match.group(1))}</code>")

    work = re.sub(r"`([^`]+)`", _code_repl, text)

    # 2. Inline images ![alt](src)
    def _img_repl(match: re.Match[str]) -> str:
        alt = html.escape(match.group(1))
        src = html.escape(rewrite_illustration_path(match.group(2)) or match.group(2))
        return _stash(f'<img src="{src}" alt="{alt}" loading="lazy">')

    work = re.sub(r"!\[([^\]]*)\]\(([^)]+)\)", _img_repl, work)

    # 3. Links [label](url)
    def _link_repl(match: re.Match[str]) -> str:
        label = html.escape(match.group(1))
        href = html.escape(match.group(2))
        return _stash(f'<a href="{href}">{label}</a>')

    work = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", _link_repl, work)

    # 4. Escape remaining raw HTML characters
    work = html.escape(work)

    # 5. Bold (**text**) then italic (*text*)
    work = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", work)
    work = re.sub(r"(?<!\*)\*([^*]+)\*(?!\*)", r"<em>\1</em>", work)

    # 6. Restore stashed HTML tokens
    for idx, fragment in enumerate(tokens):
        work = work.replace(f"\x00TOK{idx}\x00", fragment)
    return work


def parse_markdown_to_html(md_text: str) -> tuple[str, list[dict[str, Any]], str]:
    """Convert WHITEPAPER.md into semantic HTML, TOC entries, and extracted H1 title."""
    lines = md_text.splitlines()
    n = len(lines)
    i = 0
    html_parts: list[str] = []
    toc: list[dict[str, Any]] = []
    used_slugs: dict[str, int] = {}
    doc_title = "Technical Whitepaper"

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

        # Horizontal rule
        if re.fullmatch(r"-{3,}|\*{3,}|_{3,}", stripped):
            html_parts.append('<hr class="section-rule">')
            i += 1
            continue

        # Fenced code block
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
            code_body = html.escape("\n".join(code_lines))
            html_parts.append(f'<pre class="code-block"><code{lang_attr}>{code_body}</code></pre>')
            continue

        # Headings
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

        # Standalone image line -> figure with caption
        img_match = re.fullmatch(r"!\[([^\]]*)\]\(([^)]+)\)", stripped)
        if img_match:
            alt = html.escape(img_match.group(1))
            src = html.escape(rewrite_illustration_path(img_match.group(2)) or img_match.group(2))
            html_parts.append(
                f'<figure class="wp-figure">'
                f'<img src="{src}" alt="{alt}" loading="lazy">'
                f"<figcaption>{alt}</figcaption>"
                f"</figure>"
            )
            i += 1
            continue

        # Blockquote
        if stripped.startswith(">"):
            quote_lines: list[str] = []
            while i < n and lines[i].strip().startswith(">"):
                quote_lines.append(re.sub(r"^>\s?", "", lines[i].strip()))
                i += 1
            body = render_inline_markdown(" ".join(quote_lines))
            html_parts.append(f'<blockquote class="wp-quote"><p>{body}</p></blockquote>')
            continue

        # Markdown pipe table
        if "|" in stripped and (i + 1 < n) and _is_table_sep(lines[i + 1]):
            headers = _split_table_row(lines[i])
            i += 2
            rows: list[list[str]] = []
            while i < n and lines[i].strip() and "|" in lines[i]:
                rows.append(_split_table_row(lines[i]))
                i += 1
            th_html = "".join(f"<th>{render_inline_markdown(h)}</th>" for h in headers)
            tr_html_parts: list[str] = []
            for row in rows:
                padded = row + [""] * max(0, len(headers) - len(row))
                tds = "".join(
                    f"<td>{render_inline_markdown(cell)}</td>" for cell in padded[: len(headers)]
                )
                tr_html_parts.append(f"<tr>{tds}</tr>")
            html_parts.append(
                '<div class="table-wrap"><table class="wp-table">'
                f"<thead><tr>{th_html}</tr></thead>"
                f'<tbody>{"".join(tr_html_parts)}</tbody>'
                "</table></div>"
            )
            continue

        # Ordered list (supports nested unordered sub-items indented under numbered items)
        if re.match(r"^\d+\.\s+", line):
            ol_items: list[str] = []
            while i < n and re.match(r"^\d+\.\s+", lines[i]):
                item_text = re.sub(r"^\d+\.\s+", "", lines[i]).strip()
                i += 1
                sub_bullets: list[str] = []
                while i < n and re.match(r"^\s{2,}[-*]\s+", lines[i]):
                    sub_bullets.append(re.sub(r"^\s+[-*]\s+", "", lines[i]).strip())
                    i += 1
                if sub_bullets:
                    sub_html = (
                        '<ul class="wp-sublist">'
                        + "".join(f"<li>{render_inline_markdown(b)}</li>" for b in sub_bullets)
                        + "</ul>"
                    )
                    ol_items.append(f"<li>{render_inline_markdown(item_text)}{sub_html}</li>")
                else:
                    ol_items.append(f"<li>{render_inline_markdown(item_text)}</li>")
            html_parts.append(f'<ol class="wp-ol">{"".join(ol_items)}</ol>')
            continue

        # Unordered list
        if re.match(r"^[-*]\s+", line):
            ul_items: list[str] = []
            while i < n and re.match(r"^[-*]\s+", lines[i]):
                item_text = re.sub(r"^[-*]\s+", "", lines[i]).strip()
                i += 1
                sub_bullets = []
                while i < n and re.match(r"^\s{2,}[-*]\s+", lines[i]):
                    sub_bullets.append(re.sub(r"^\s+[-*]\s+", "", lines[i]).strip())
                    i += 1
                if sub_bullets:
                    sub_html = (
                        '<ul class="wp-sublist">'
                        + "".join(f"<li>{render_inline_markdown(b)}</li>" for b in sub_bullets)
                        + "</ul>"
                    )
                    ul_items.append(f"<li>{render_inline_markdown(item_text)}{sub_html}</li>")
                else:
                    ul_items.append(f"<li>{render_inline_markdown(item_text)}</li>")
            html_parts.append(f'<ul class="wp-ul">{"".join(ul_items)}</ul>')
            continue

        # Paragraph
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
        html_parts.append(f'<p class="wp-p">{render_inline_markdown(" ".join(para_lines))}</p>')

    return "\n".join(html_parts), toc, doc_title


# ---------------------------------------------------------------------------
# Conference Deck Visual Panels (Inline SVGs & Editorial Diagrams)
# ---------------------------------------------------------------------------


def _svg_pass_k_divergence() -> str:
    return """
    <div class="visual-card">
      <div class="visual-caption">Capability (pass@k) vs. Consecutive Reliability (pass^k) at p = 0.70</div>
      <svg viewBox="0 0 460 270" class="deck-svg" role="img" aria-label="pass@k versus pass^k divergence curve">
        <rect x="0" y="0" width="460" height="270" rx="10" fill="#FFFDF9"/>
        <!-- Grid -->
        <line x1="56" y1="36" x2="424" y2="36" stroke="#E5D9C7" stroke-width="1"/>
        <line x1="56" y1="81" x2="424" y2="81" stroke="#E5D9C7" stroke-width="1" stroke-dasharray="3 3"/>
        <line x1="56" y1="126" x2="424" y2="126" stroke="#E5D9C7" stroke-width="1" stroke-dasharray="3 3"/>
        <line x1="56" y1="171" x2="424" y2="171" stroke="#E5D9C7" stroke-width="1" stroke-dasharray="3 3"/>
        <line x1="56" y1="216" x2="424" y2="216" stroke="#2A211C" stroke-width="1.5"/>
        <line x1="56" y1="36" x2="56" y2="216" stroke="#2A211C" stroke-width="1.5"/>
        <!-- Y labels -->
        <text x="48" y="40" text-anchor="end" font-size="11" fill="#5A4D44">100%</text>
        <text x="48" y="85" text-anchor="end" font-size="11" fill="#5A4D44">75%</text>
        <text x="48" y="130" text-anchor="end" font-size="11" fill="#5A4D44">50%</text>
        <text x="48" y="175" text-anchor="end" font-size="11" fill="#5A4D44">25%</text>
        <text x="48" y="220" text-anchor="end" font-size="11" fill="#5A4D44">0%</text>
        <!-- X labels k=1..5: x=86, 166, 246, 326, 406 -->
        <text x="86" y="236" text-anchor="middle" font-size="11" fill="#5A4D44">k = 1</text>
        <text x="166" y="236" text-anchor="middle" font-size="11" fill="#5A4D44">k = 2</text>
        <text x="246" y="236" text-anchor="middle" font-size="11" fill="#5A4D44">k = 3</text>
        <text x="326" y="236" text-anchor="middle" font-size="11" fill="#5A4D44">k = 4</text>
        <text x="406" y="236" text-anchor="middle" font-size="11" fill="#5A4D44">k = 5</text>
        <!-- pass@k: 70%, 91%, 97.3%, 99.2%, 99.8% -> y = 216 - pct*1.8 -->
        <polyline fill="none" stroke="#2A211C" stroke-width="3"
          points="86,90 166,52.2 246,40.9 326,37.4 406,36.4"/>
        <!-- pass^k: 70%, 49%, 34.3%, 24.0%, 16.8% -->
        <polyline fill="none" stroke="#B84A27" stroke-width="3"
          points="86,90 166,127.8 246,154.3 326,172.8 406,185.8"/>
        <!-- Points pass@k -->
        <circle cx="86" cy="90" r="4.5" fill="#2A211C"/>
        <circle cx="166" cy="52.2" r="4.5" fill="#2A211C"/>
        <circle cx="246" cy="40.9" r="4.5" fill="#2A211C"/>
        <circle cx="326" cy="37.4" r="4.5" fill="#2A211C"/>
        <circle cx="406" cy="36.4" r="5.5" fill="#2A211C"/>
        <!-- Points pass^k -->
        <circle cx="166" cy="127.8" r="4.5" fill="#B84A27"/>
        <circle cx="246" cy="154.3" r="4.5" fill="#B84A27"/>
        <circle cx="326" cy="172.8" r="4.5" fill="#B84A27"/>
        <circle cx="406" cy="185.8" r="5.5" fill="#B84A27"/>
        <!-- Annotations -->
        <text x="398" y="26" text-anchor="end" font-size="12" font-weight="700" fill="#2A211C">pass@5 = 99.8%</text>
        <text x="398" y="205" text-anchor="end" font-size="12" font-weight="700" fill="#B84A27">pass^5 = 16.8%</text>
        <line x1="406" y1="44" x2="406" y2="178" stroke="#B84A27" stroke-width="1.2" stroke-dasharray="4 3"/>
        <text x="396" y="114" text-anchor="end" font-size="11" fill="#5A4D44">83.0 pt chasm</text>
        <!-- Legend -->
        <rect x="74" y="246" width="12" height="4" fill="#2A211C"/>
        <text x="92" y="252" font-size="11" fill="#2A211C">pass@k (at least 1 lucky try)</text>
        <rect x="256" y="246" width="12" height="4" fill="#B84A27"/>
        <text x="274" y="252" font-size="11" fill="#B84A27">pass^k (all k consecutive runs)</text>
      </svg>
    </div>
    """


def _svg_judge_calibration() -> str:
    return """
    <div class="visual-card">
      <div class="visual-caption">Rubber-Stamp Judge Trap (lab07) &amp; 15% FPR Verifier Ceiling (lab08)</div>
      <svg viewBox="0 0 460 270" class="deck-svg" role="img" aria-label="Macro-MCC calibration versus raw accuracy and Bayes critic ceiling">
        <rect x="0" y="0" width="460" height="270" rx="10" fill="#FFFDF9"/>
        <!-- Left panel: Rubber-stamp judge -->
        <text x="24" y="28" font-size="12" font-weight="700" fill="#2A211C">Imbalanced Judge (lab07)</text>
        <text x="24" y="60" font-size="11" fill="#5A4D44">Raw Accuracy</text>
        <rect x="24" y="68" width="180" height="22" rx="4" fill="#EFE6D8"/>
        <rect x="24" y="68" width="141" height="22" rx="4" fill="#2A211C"/>
        <text x="172" y="83" font-size="11" font-weight="700" fill="#2A211C">78.2%</text>

        <text x="24" y="116" font-size="11" fill="#5A4D44">Macro-MCC (All Error Families)</text>
        <rect x="24" y="124" width="180" height="22" rx="4" fill="#EFE6D8"/>
        <rect x="24" y="124" width="4" height="22" rx="2" fill="#B84A27"/>
        <text x="36" y="139" font-size="11" font-weight="700" fill="#B84A27">0.000 (Blind Rubber-Stamp)</text>

        <!-- Divider -->
        <line x1="226" y1="20" x2="226" y2="248" stroke="#E2D7C6" stroke-width="1"/>

        <!-- Right panel: Pass@64 ceiling -->
        <text x="244" y="28" font-size="12" font-weight="700" fill="#2A211C">Search Selection (lab08 · N=64)</text>
        <text x="244" y="60" font-size="11" fill="#5A4D44">Oracle Pass@64</text>
        <rect x="244" y="68" width="190" height="22" rx="4" fill="#EFE6D8"/>
        <rect x="244" y="68" width="190" height="22" rx="4" fill="#2A211C"/>
        <text x="426" y="83" text-anchor="end" font-size="11" font-weight="700" fill="#FAF6F0">1.000</text>

        <text x="244" y="116" font-size="11" fill="#5A4D44">15% FPR Critic Ceiling</text>
        <rect x="244" y="124" width="190" height="22" rx="4" fill="#EFE6D8"/>
        <rect x="244" y="124" width="114" height="22" rx="4" fill="#B84A27"/>
        <text x="366" y="139" font-size="11" font-weight="700" fill="#B84A27">0.600 cap</text>

        <!-- Bottom note box -->
        <rect x="24" y="176" width="410" height="72" rx="8" fill="#FAF6F0" stroke="#E2D7C6"/>
        <text x="38" y="198" font-size="11" font-weight="700" fill="#2A211C">Why Bayes Rule Caps Test-Time Search:</text>
        <text x="38" y="216" font-size="11" fill="#5A4D44">Drawing 64 candidates exposes many wrong attempts. A 15% critic false-positive</text>
        <text x="38" y="232" font-size="11" fill="#5A4D44">rate floods the top-ranked slot with plausible failures unless checks are deterministic.</text>
      </svg>
    </div>
    """


def _svg_five_whys_ladder() -> str:
    return """
    <div class="visual-card">
      <div class="visual-caption">The 5-Rung Why-Ladder: Causal Diagnosis Before Code or Training</div>
      <div class="ladder-stack">
        <div class="ladder-rung"><span class="rung-num">01</span><div><strong>What Changed</strong><p>Exact tool schema, prefix layout, verifier, or training change.</p></div></div>
        <div class="ladder-rung"><span class="rung-num">02</span><div><strong>Causal Mechanism</strong><p>Immediate physical, statistical, or software cause — zero circular result-words.</p></div></div>
        <div class="ladder-rung ladder-accent"><span class="rung-num">03</span><div><strong>Fundamental Limit</strong><p>Bottoms out in 1 of 6 durable limits (waiting, boundary, proxy, information, sample, delay).</p></div></div>
        <div class="ladder-rung"><span class="rung-num">04</span><div><strong>Simple Everyday Picture</strong><p>Concrete physical or human scene anyone can visualize before seeing jargon.</p></div></div>
        <div class="ladder-rung"><span class="rung-num">05</span><div><strong>Disproof Test</strong><p>Observable condition or experiment that would falsify the diagnosis.</p></div></div>
      </div>
    </div>
    """


def _svg_nine_pillars_grid() -> str:
    pillars = [
        ("P1 · Context & KV", "Plane 1", "Immutable prefix, tiered memory, hybrid BM25+dense"),
        ("P2 · Tools & Sandbox", "Plane 1", "Progressive SKILL.md, MicroVMs, egress integrity"),
        ("P3 · Swarm Topology", "Plane 1", "Single-Writer/Multi-Reader, Dual-Ledger control"),
        ("P4 · Verification", "Plane 2", "Pass^k reliability, Macro-MCC, mutation-tested cages"),
        ("P5 · Test-Time Search", "Plane 2", "Process critics, Anti-Rerun pivots, stage gates"),
        ("P6 · RL Flywheel", "Plane 3", "GEPA reflective loop, TITO lineage, async RLVR"),
        ("P7 · Human Trust", "Plane 4", "Proof bundles, mixed-initiative gating, replay"),
        ("P8 · Harness vs Weights", "Plane 3", "Upgrade pruning (~11%), disaggregated prefill/decode"),
        ("P9 · Socio-Technical", "Plane 4", "Comprehension debt, protocol drift, calibrated reliance"),
    ]
    cards = "".join(
        f'<div class="mini-card">'
        f'<div class="mini-top"><strong>{html.escape(name)}</strong><span class="mini-plane">{html.escape(plane)}</span></div>'
        f"<p>{html.escape(desc)}</p>"
        f"</div>"
        for name, plane, desc in pillars
    )
    return f"""
    <div class="visual-card">
      <div class="visual-caption">2026 Frontier Research Map: 9 Pillars · 27 Open Problems · 81 Approaches</div>
      <div class="mini-grid-3">{cards}</div>
    </div>
    """


def _svg_six_limits_matrix() -> str:
    limits = [
        ("waiting_or_movement", "KV-cache prefill recompute (245k vs 37.8k); sync GPU stragglers"),
        ("boundary_constraint", "Prompt-injection escape (38% → 1.5%); many-to-one detokenization"),
        ("incentive_or_proxy_gap", "78.2% Acc = 0.000 Macro-MCC; 15% FPR caps Pass@64 at 0.600"),
        ("information", "Parallel-writer design collisions; opaque private agent shorthand"),
        ("sample_support", "5× rerun local-optima anchoring; SFT imitation drift off-script"),
        ("feedback_or_delay", "Late 1-bit step-40 rewards; human comprehension debt on large diffs"),
    ]
    cards = "".join(
        f'<div class="mini-card">'
        f'<code class="limit-chip">{html.escape(key)}</code>'
        f"<p>{html.escape(desc)}</p>"
        f"</div>"
        for key, desc in limits
    )
    return f"""
    <div class="visual-card">
      <div class="visual-caption">Six Fundamental Limits Behind Every Recurring Agent Failure</div>
      <div class="mini-grid-2">{cards}</div>
    </div>
    """


def _svg_swarm_topology() -> str:
    return """
    <div class="visual-card">
      <div class="visual-caption">Single-Writer / Multi-Reader Topology + Dual-Ledger Orchestrator (ADR-266)</div>
      <svg viewBox="0 0 460 270" class="deck-svg" role="img" aria-label="Single-Writer Multi-Reader Dual-Ledger Swarm Topology">
        <rect x="0" y="0" width="460" height="270" rx="10" fill="#FFFDF9"/>
        <!-- Read-only scouts -->
        <rect x="22" y="24" width="118" height="44" rx="8" fill="#EFE6D8" stroke="#C8B9A4"/>
        <text x="81" y="44" text-anchor="middle" font-size="11" font-weight="700" fill="#2A211C">Read Scout 1</text>
        <text x="81" y="59" text-anchor="middle" font-size="10" fill="#5A4D44">Code &amp; Symbol Search</text>

        <rect x="171" y="24" width="118" height="44" rx="8" fill="#EFE6D8" stroke="#C8B9A4"/>
        <text x="230" y="44" text-anchor="middle" font-size="11" font-weight="700" fill="#2A211C">Read Scout 2</text>
        <text x="230" y="59" text-anchor="middle" font-size="10" fill="#5A4D44">Docs &amp; Spec Audit</text>

        <rect x="320" y="24" width="118" height="44" rx="8" fill="#EFE6D8" stroke="#C8B9A4"/>
        <text x="379" y="44" text-anchor="middle" font-size="11" font-weight="700" fill="#2A211C">Read Scout N</text>
        <text x="379" y="59" text-anchor="middle" font-size="10" fill="#5A4D44">Logs &amp; Test Evidence</text>

        <!-- Arrows down to Dual Ledger -->
        <line x1="81" y1="68" x2="180" y2="108" stroke="#5A4D44" stroke-width="1.5"/>
        <line x1="230" y1="68" x2="230" y2="108" stroke="#5A4D44" stroke-width="1.5"/>
        <line x1="379" y1="68" x2="280" y2="108" stroke="#5A4D44" stroke-width="1.5"/>

        <!-- Dual Ledger Orchestrator -->
        <rect x="66" y="108" width="328" height="64" rx="10" fill="#FAF6F0" stroke="#B84A27" stroke-width="2"/>
        <text x="230" y="128" text-anchor="middle" font-size="12" font-weight="700" fill="#B84A27">Dual-Ledger Orchestrator (Typed Contracts)</text>
        <text x="148" y="150" text-anchor="middle" font-size="10.5" fill="#2A211C">Task Ledger: facts &amp; plan</text>
        <line x1="230" y1="136" x2="230" y2="162" stroke="#D9CCB9" stroke-width="1"/>
        <text x="312" y="150" text-anchor="middle" font-size="10.5" fill="#2A211C">Progress Ledger: stall guard</text>

        <!-- Arrow to Single Writer -->
        <line x1="230" y1="172" x2="230" y2="198" stroke="#2A211C" stroke-width="2"/>

        <!-- Single Accountable Writer -->
        <rect x="96" y="198" width="268" height="52" rx="8" fill="#2A211C"/>
        <text x="230" y="220" text-anchor="middle" font-size="12" font-weight="700" fill="#FAF6F0">Single Accountable Writer</text>
        <text x="230" y="238" text-anchor="middle" font-size="10.5" fill="#EFE6D8">Serialized edits · Zero parallel-writer merge collisions</text>
      </svg>
    </div>
    """


def _svg_kv_cache() -> str:
    return """
    <div class="visual-card">
      <div class="visual-caption">Multi-Turn Prefill Token Cost: Broken Prefix vs. Immutable Prefix (lab02)</div>
      <svg viewBox="0 0 460 270" class="deck-svg" role="img" aria-label="KV-cache savings 245k uncached tokens versus 37.8k cached tokens">
        <rect x="0" y="0" width="460" height="270" rx="10" fill="#FFFDF9"/>
        <text x="28" y="34" font-size="12" font-weight="700" fill="#2A211C">Total Prefill Compute Across Multi-Turn Trajectory</text>

        <text x="28" y="74" font-size="11.5" font-weight="600" fill="#B84A27">Broken Prefix (Timestamp Mutated Near Line 1)</text>
        <rect x="28" y="84" width="380" height="36" rx="6" fill="#B84A27"/>
        <text x="400" y="107" text-anchor="end" font-size="12" font-weight="700" fill="#FAF6F0">245,000 uncached tokens</text>

        <text x="28" y="150" font-size="11.5" font-weight="600" fill="#2A211C">Immutable Prefix + Append-Only Tail (KV-Cache Hit)</text>
        <rect x="28" y="160" width="380" height="36" rx="6" fill="#EFE6D8"/>
        <rect x="28" y="160" width="59" height="36" rx="6" fill="#2A211C"/>
        <text x="98" y="183" font-size="12" font-weight="700" fill="#2A211C">37,800 tokens (84.6% savings)</text>

        <rect x="28" y="214" width="404" height="38" rx="6" fill="#FAF6F0" stroke="#E2D7C6"/>
        <text x="40" y="237" font-size="11" fill="#5A4D44">Durable Law #1: Pin rules byte-frozen at line 1; compact middle turns at threshold.</text>
      </svg>
    </div>
    """


def _svg_async_rl() -> str:
    return """
    <div class="visual-card">
      <div class="visual-caption">GPU Utilization: Sync Straggler Barrier vs. Bounded-Staleness Async GRPO (lab06)</div>
      <svg viewBox="0 0 460 270" class="deck-svg" role="img" aria-label="Sync RL 29 percent GPU utilization versus Async GRPO over 90 percent">
        <rect x="0" y="0" width="460" height="270" rx="10" fill="#FFFDF9"/>
        <text x="28" y="34" font-size="12" font-weight="700" fill="#2A211C">Synchronous Barrier (Waiting on Slowest Multi-Turn Episode)</text>
        <rect x="28" y="46" width="110" height="34" rx="5" fill="#B84A27"/>
        <rect x="142" y="46" width="276" height="34" rx="5" fill="#EFE6D8" stroke="#D9CCB9" stroke-dasharray="4 3"/>
        <text x="83" y="67" text-anchor="middle" font-size="11" font-weight="700" fill="#FAF6F0">~29% Active</text>
        <text x="280" y="67" text-anchor="middle" font-size="11" fill="#5A4D44">~71% GPU Idle Behind Straggler</text>

        <text x="28" y="118" font-size="12" font-weight="700" fill="#2A211C">Async Producer-Consumer GRPO (Bounded Queue + Staleness IW)</text>
        <rect x="28" y="130" width="356" height="34" rx="5" fill="#2A211C"/>
        <rect x="388" y="130" width="30" height="34" rx="5" fill="#EFE6D8"/>
        <text x="206" y="151" text-anchor="middle" font-size="11.5" font-weight="700" fill="#FAF6F0">&gt;90% GPU Utilization (stale &lt;= 4 + Importance Weighting)</text>

        <rect x="28" y="186" width="404" height="62" rx="8" fill="#FAF6F0" stroke="#E2D7C6"/>
        <text x="42" y="209" font-size="11" font-weight="700" fill="#2A211C">Paired With Test-Time Anti-Rerun Pivot Guard (ADR-265):</text>
        <text x="42" y="229" font-size="11" fill="#5A4D44">Training fixes sample support via Dr.GRPO + stale4_iw; test-time breaks 5× rerun traps.</text>
      </svg>
    </div>
    """


def _svg_durable_laws_board() -> str:
    return """
    <div class="visual-card">
      <div class="visual-caption">Architecture Filter: Permanent Laws vs. Disposable Patches</div>
      <div class="laws-board">
        <div class="law-band law-durable">
          <div class="law-tag">Invest Deeply · 8 Durable Laws</div>
          <p>Quadratic prefill KV-cache · Syntax ≠ Safety · Many-to-One TITO · Bayes verifier ceiling · Gen–Verify asymmetry · Reversibility bounds search · Pass@k ≠ Pass^k · Single-Writer topology</p>
        </div>
        <div class="law-band law-moat">
          <div class="law-tag">Active Systems Moats</div>
          <p>Bounded-staleness async RL (&gt;90% GPU) · Audited SKILL.md catalog (-89.6% bloat) · Hybrid visual+DOM grounding (95.0%) · TITO data flywheel</p>
        </div>
        <div class="law-band law-prune">
          <div class="law-tag">Prune on Model Upgrade (~11% Overhead)</div>
          <p>Hand-tuned CoT incantations · Static retry wrappers for old tool parsers · Eagerly dumped turn-1 mega-prompts</p>
        </div>
      </div>
    </div>
    """


def render_slide_visual(slide: dict[str, Any]) -> str:
    ill_url = rewrite_illustration_path(slide.get("illustration_url"))
    if ill_url:
        alt = html.escape(slide.get("title", "Slide illustration"))
        kicker = html.escape(slide.get("kicker", ""))
        return (
            '<div class="visual-card visual-image-card">'
            f'<img src="{html.escape(ill_url)}" alt="{alt}" loading="eager">'
            f'<div class="visual-caption">{kicker}</div>'
            "</div>"
        )

    vtype = slide.get("visual_type", "")
    num = slide.get("slide_number", 0)
    if vtype == "chart_pass_k":
        return _svg_judge_calibration() if num == 8 else _svg_pass_k_divergence()
    if vtype == "five_whys_ladder":
        return _svg_nine_pillars_grid() if num == 13 else _svg_five_whys_ladder()
    if vtype == "chart_limits_matrix":
        return _svg_swarm_topology() if num == 12 else _svg_six_limits_matrix()
    if vtype == "chart_kv_cache":
        return _svg_kv_cache()
    if vtype == "chart_async_rl":
        return _svg_async_rl()
    if vtype == "durable_laws_board":
        return _svg_durable_laws_board()
    return _svg_five_whys_ladder()


# ---------------------------------------------------------------------------
# HTML Generators
# ---------------------------------------------------------------------------


def build_conference_deck_html(deck: dict[str, Any], curriculum: dict[str, Any]) -> str:
    slides: list[dict[str, Any]] = deck.get("slides", [])
    total = len(slides)
    course_code = html.escape(curriculum.get("course_code", "CMU 11-768"))
    course_title = html.escape(curriculum.get("course_title", "AI Agents"))
    term = html.escape(curriculum.get("term", "Fall 2026"))
    instructors = html.escape(" & ".join(curriculum.get("instructors", [])))
    deck_title = html.escape(deck.get("title", "Conference Deck"))
    deck_subtitle = html.escape(deck.get("subtitle", ""))

    # Ordered unique acts -> first slide index (0-based)
    acts: list[tuple[str, int]] = []
    seen_acts: set[str] = set()
    for idx, slide in enumerate(slides):
        act_name = slide.get("act", f"Act {idx + 1}")
        if act_name not in seen_acts:
            seen_acts.add(act_name)
            acts.append((act_name, idx))

    act_buttons_html = "".join(
        f'<button type="button" class="act-btn" data-act="{html.escape(act_name)}" '
        f'data-jump="{start_idx}" title="Jump to {html.escape(act_name)}">'
        f"{html.escape(act_name.split('·')[0].strip())}</button>"
        for act_name, start_idx in acts
    )

    slide_sections: list[str] = []
    for idx, slide in enumerate(slides):
        num = slide.get("slide_number", idx + 1)
        act = html.escape(slide.get("act", ""))
        kicker = html.escape(slide.get("kicker", ""))
        title = html.escape(slide.get("title", ""))
        thesis = html.escape(slide.get("headline_thesis", ""))
        bullets = "".join(
            f"<li>{html.escape(b)}</li>" for b in slide.get("bullets", [])
        )
        deep_why = html.escape(slide.get("deep_why_callout", ""))
        key_stat = slide.get("key_stat") or {}
        stat_val = html.escape(str(key_stat.get("value", "")))
        stat_label = html.escape(str(key_stat.get("label", "")))
        notes = html.escape(slide.get("speaker_notes", ""))
        visual_html = render_slide_visual(slide)
        active_cls = " is-active" if idx == 0 else ""

        slide_sections.append(
            f"""
            <section class="slide{active_cls}" data-index="{idx}" data-slide="{num}" data-act="{act}" aria-label="Slide {num} of {total}: {title}">
              <header class="slide-header">
                <div class="slide-meta">
                  <span class="act-pill">{act}</span>
                  <span class="kicker-text">{kicker}</span>
                </div>
                <div class="slide-num">{num:02d} / {total:02d}</div>
              </header>

              <div class="slide-body">
                <div class="slide-copy">
                  <h1 class="slide-title">{title}</h1>
                  <p class="slide-thesis">{thesis}</p>
                  <ul class="slide-bullets">{bullets}</ul>
                  <div class="deep-why-box">
                    <span class="deep-why-label">Deep-Why Question</span>
                    <p>{deep_why}</p>
                  </div>
                </div>

                <div class="slide-visual-col">
                  <div class="stat-banner">
                    <div class="stat-value">{stat_val}</div>
                    <div class="stat-label">{stat_label}</div>
                  </div>
                  {visual_html}
                </div>
              </div>

              <aside class="speaker-notes" aria-label="Presenter speaker notes">
                <div class="notes-label">Presenter Notes · Slide {num:02d}</div>
                <p>{notes}</p>
              </aside>

              <footer class="slide-footer">
                <span>{course_code}: {course_title} ({term}) · {instructors}</span>
                <span>{deck_title}</span>
              </footer>
            </section>
            """
        )

    slides_joined = "\n".join(slide_sections)

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{deck_title} — {course_code} Conference Deck</title>
  <meta name="description" content="{deck_subtitle}">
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
      border-bottom: 2px solid var(--rust);
    }}

    .brand-group {{
      display: flex;
      align-items: center;
      gap: 10px;
      font-size: 13px;
      font-weight: 600;
    }}

    .brand-tag {{
      background: var(--rust);
      color: var(--cream);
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
      background: var(--rust);
      border-color: var(--rust);
      color: #FFFDF9;
    }}

    .ctrl-btn-primary:hover {{
      background: #9E3D1E;
    }}

    .controls-group {{
      display: flex;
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
      width: 6.25%;
      background: var(--rust);
      transition: width 0.2s ease;
    }}

    .deck-stage {{
      max-width: 1260px;
      margin: 22px auto 36px;
      padding: 0 18px;
    }}

    .slide {{
      display: none;
      flex-direction: column;
      background: var(--cream);
      border: 1px solid var(--border);
      border-radius: 14px;
      box-shadow: 0 14px 36px rgba(42, 33, 28, 0.10);
      padding: 28px 34px 20px;
      min-height: 680px;
    }}

    .slide.is-active {{
      display: flex;
    }}

    .slide-header {{
      display: flex;
      justify-content: space-between;
      align-items: center;
      gap: 12px;
      padding-bottom: 14px;
      border-bottom: 1px solid var(--border);
      margin-bottom: 20px;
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
      border: 1px solid rgba(184, 74, 39, 0.28);
      font-size: 11px;
      font-weight: 700;
      text-transform: uppercase;
      letter-spacing: 0.05em;
      padding: 3px 9px;
      border-radius: 999px;
    }}

    .kicker-text {{
      font-size: 12.5px;
      font-weight: 600;
      color: var(--espresso-muted);
    }}

    .slide-num {{
      font-family: var(--font-mono);
      font-size: 12px;
      font-weight: 700;
      color: var(--espresso-muted);
    }}

    .slide-body {{
      display: grid;
      grid-template-columns: 1.08fr 0.92fr;
      gap: 28px;
      flex: 1;
      align-items: start;
    }}

    .slide-title {{
      font-family: var(--font-serif);
      font-size: 29px;
      line-height: 1.18;
      margin: 0 0 12px;
      color: var(--espresso);
      letter-spacing: -0.01em;
    }}

    .slide-thesis {{
      font-size: 15.5px;
      line-height: 1.5;
      color: var(--espresso-muted);
      margin: 0 0 18px;
      padding-left: 12px;
      border-left: 3px solid var(--rust);
    }}

    .slide-bullets {{
      margin: 0 0 18px;
      padding-left: 20px;
      display: flex;
      flex-direction: column;
      gap: 10px;
    }}

    .slide-bullets li {{
      font-size: 14.5px;
      line-height: 1.5;
      color: var(--espresso);
    }}

    .deep-why-box {{
      background: var(--cream-deep);
      border: 1px solid var(--border);
      border-left: 4px solid var(--espresso);
      border-radius: 8px;
      padding: 12px 14px;
      margin-top: auto;
    }}

    .deep-why-label {{
      display: inline-block;
      font-family: var(--font-mono);
      font-size: 10.5px;
      font-weight: 700;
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
      color: var(--espresso);
    }}

    .slide-visual-col {{
      display: flex;
      flex-direction: column;
      gap: 14px;
    }}

    .stat-banner {{
      background: var(--espresso);
      color: var(--cream);
      border-radius: 10px;
      padding: 12px 16px;
      display: flex;
      justify-content: space-between;
      align-items: baseline;
      gap: 12px;
    }}

    .stat-value {{
      font-family: var(--font-mono);
      font-size: 18px;
      font-weight: 700;
      color: #F6C5B2;
      white-space: nowrap;
    }}

    .stat-label {{
      font-size: 12px;
      color: var(--cream-deep);
      text-align: right;
    }}

    .visual-card {{
      background: var(--paper);
      border: 1px solid var(--border);
      border-radius: 10px;
      padding: 12px;
    }}

    .visual-image-card img {{
      display: block;
      width: 100%;
      height: auto;
      border-radius: 6px;
      border: 1px solid var(--cream-deep);
    }}

    .visual-caption {{
      font-family: var(--font-mono);
      font-size: 11px;
      color: var(--espresso-muted);
      margin-top: 8px;
      margin-bottom: 6px;
    }}

    .visual-image-card .visual-caption {{
      margin-bottom: 0;
    }}

    .deck-svg {{
      display: block;
      width: 100%;
      height: auto;
    }}

    .ladder-stack {{
      display: flex;
      flex-direction: column;
      gap: 8px;
    }}

    .ladder-rung {{
      display: flex;
      gap: 10px;
      align-items: flex-start;
      background: var(--cream);
      border: 1px solid var(--border);
      border-radius: 7px;
      padding: 8px 10px;
    }}

    .ladder-accent {{
      background: var(--rust-soft);
      border-color: rgba(184, 74, 39, 0.35);
    }}

    .rung-num {{
      font-family: var(--font-mono);
      font-size: 11px;
      font-weight: 700;
      background: var(--espresso);
      color: var(--cream);
      padding: 2px 6px;
      border-radius: 4px;
      flex-shrink: 0;
    }}

    .ladder-rung strong {{
      display: block;
      font-size: 12.5px;
      margin-bottom: 2px;
    }}

    .ladder-rung p {{
      margin: 0;
      font-size: 11.5px;
      line-height: 1.38;
      color: var(--espresso-muted);
    }}

    .mini-grid-2 {{
      display: grid;
      grid-template-columns: repeat(2, minmax(0, 1fr));
      gap: 8px;
    }}

    .mini-grid-3 {{
      display: grid;
      grid-template-columns: repeat(3, minmax(0, 1fr));
      gap: 8px;
    }}

    .mini-card {{
      background: var(--cream);
      border: 1px solid var(--border);
      border-radius: 7px;
      padding: 8px 9px;
    }}

    .mini-top {{
      display: flex;
      justify-content: space-between;
      align-items: center;
      gap: 4px;
      margin-bottom: 4px;
    }}

    .mini-top strong {{
      font-size: 11px;
      color: var(--espresso);
    }}

    .mini-plane {{
      font-family: var(--font-mono);
      font-size: 9.5px;
      color: var(--rust);
      background: var(--rust-soft);
      padding: 1px 5px;
      border-radius: 4px;
    }}

    .limit-chip {{
      display: inline-block;
      font-family: var(--font-mono);
      font-size: 10.5px;
      font-weight: 700;
      color: var(--rust);
      background: var(--rust-soft);
      padding: 2px 6px;
      border-radius: 4px;
      margin-bottom: 4px;
    }}

    .mini-card p {{
      margin: 0;
      font-size: 11px;
      line-height: 1.35;
      color: var(--espresso-muted);
    }}

    .laws-board {{
      display: flex;
      flex-direction: column;
      gap: 10px;
    }}

    .law-band {{
      border-radius: 8px;
      padding: 10px 12px;
      border: 1px solid var(--border);
    }}

    .law-durable {{ background: var(--cream); border-left: 4px solid var(--espresso); }}
    .law-moat {{ background: var(--cream-deep); border-left: 4px solid var(--espresso-muted); }}
    .law-prune {{ background: var(--rust-soft); border-left: 4px solid var(--rust); }}

    .law-tag {{
      font-family: var(--font-mono);
      font-size: 11px;
      font-weight: 700;
      margin-bottom: 4px;
      color: var(--espresso);
    }}

    .law-band p {{
      margin: 0;
      font-size: 12px;
      line-height: 1.45;
      color: var(--espresso-muted);
    }}

    .speaker-notes {{
      display: none;
      margin-top: 18px;
      padding: 12px 16px;
      background: #FFFDF9;
      border: 1px dashed var(--rust);
      border-radius: 8px;
    }}

    body.show-notes .speaker-notes {{
      display: block;
    }}

    .notes-label {{
      font-family: var(--font-mono);
      font-size: 11px;
      font-weight: 700;
      color: var(--rust);
      text-transform: uppercase;
      letter-spacing: 0.05em;
      margin-bottom: 4px;
    }}

    .speaker-notes p {{
      margin: 0;
      font-size: 13.5px;
      line-height: 1.5;
      color: var(--espresso-muted);
    }}

    .slide-footer {{
      display: flex;
      justify-content: space-between;
      align-items: center;
      gap: 12px;
      margin-top: 18px;
      padding-top: 10px;
      border-top: 1px solid var(--border);
      font-size: 11.5px;
      color: var(--espresso-muted);
    }}

    .kbd-hint {{
      max-width: 1260px;
      margin: 0 auto 24px;
      padding: 0 18px;
      font-size: 12px;
      color: var(--espresso-muted);
      display: flex;
      justify-content: space-between;
      flex-wrap: wrap;
      gap: 8px;
    }}

    kbd {{
      font-family: var(--font-mono);
      font-size: 11px;
      background: var(--paper);
      border: 1px solid var(--border);
      border-radius: 4px;
      padding: 1px 5px;
      color: var(--espresso);
    }}

    @media (max-width: 920px) {{
      .slide-body {{
        grid-template-columns: 1fr;
      }}
      .slide {{
        padding: 20px;
        min-height: auto;
      }}
      .mini-grid-3 {{
        grid-template-columns: repeat(2, minmax(0, 1fr));
      }}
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
      .deck-toolbar, .progress-track, .kbd-hint {{
        display: none !important;
      }}
      .deck-stage {{
        max-width: none;
        margin: 0;
        padding: 0;
      }}
      .slide {{
        display: flex !important;
        box-shadow: none !important;
        border: 1px solid var(--border) !important;
        border-radius: 8px !important;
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
      .slide-title {{
        font-size: 23px;
      }}
      .slide-bullets li {{
        font-size: 13px;
      }}
      .speaker-notes {{
        display: none !important;
      }}
    }}
  </style>
</head>
<body>
  <header class="deck-toolbar" role="banner">
    <div class="brand-group">
      <span class="brand-tag">{course_code}</span>
      <span>{deck_title}</span>
    </div>

    <nav class="act-nav" aria-label="Act navigation">
      {act_buttons_html}
    </nav>

    <div class="controls-group">
      <button type="button" class="ctrl-btn" id="btn-prev" aria-label="Previous slide">&larr; Prev</button>
      <span class="counter-pill" id="slide-counter">01 / {total:02d}</span>
      <button type="button" class="ctrl-btn" id="btn-next" aria-label="Next slide">Next &rarr;</button>
      <button type="button" class="ctrl-btn" id="btn-notes" aria-pressed="false">Notes (N)</button>
      <a class="ctrl-btn" href="cmu-11768-whitepaper.html">Whitepaper</a>
      <button type="button" class="ctrl-btn ctrl-btn-primary" id="btn-print">Print / Save as PDF</button>
    </div>
  </header>

  <div class="progress-track" aria-hidden="true">
    <div class="progress-fill" id="progress-fill"></div>
  </div>

  <main class="deck-stage" id="deck-stage">
    {slides_joined}
  </main>

  <div class="kbd-hint">
    <span>Keyboard: <kbd>&larr;</kbd> / <kbd>&rarr;</kbd> navigate slides · <kbd>N</kbd> toggle speaker notes · <kbd>Home</kbd> / <kbd>End</kbd> first/last slide</span>
    <span>Offline-ready standalone export · Print renders 1 slide per landscape page</span>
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

      btnPrev.addEventListener('click', function () {{ showSlide(current - 1); }});
      btnNext.addEventListener('click', function () {{ showSlide(current + 1); }});
      btnNotes.addEventListener('click', toggleNotes);
      btnPrint.addEventListener('click', function () {{ window.print(); }});

      for (var k = 0; k < actButtons.length; k++) {{
        actButtons[k].addEventListener('click', function (ev) {{
          var target = parseInt(ev.currentTarget.getAttribute('data-jump'), 10);
          if (!isNaN(target)) showSlide(target);
        }});
      }}

      document.addEventListener('keydown', function (ev) {{
        if (ev.metaKey || ev.ctrlKey || ev.altKey) return;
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


def build_whitepaper_html(md_text: str, curriculum: dict[str, Any]) -> str:
    body_html, toc, doc_title = parse_markdown_to_html(md_text)
    course_code = html.escape(curriculum.get("course_code", "CMU 11-768"))
    course_title = html.escape(curriculum.get("course_title", "AI Agents"))
    term = html.escape(curriculum.get("term", "Fall 2026"))
    instructors = html.escape(" & ".join(curriculum.get("instructors", [])))
    bundle_sha = html.escape(curriculum.get("source_bundle_sha256", "")[:16])

    toc_items = "".join(
        f'<li class="toc-lvl-{item["level"]}">'
        f'<a href="#{html.escape(item["id"])}" data-toc-link="{html.escape(item["id"])}">'
        f'{html.escape(item["label"])}</a></li>'
        for item in toc
    )

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{html.escape(doc_title)} — {course_code} Technical Whitepaper</title>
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

    html {{
      scroll-behavior: smooth;
    }}

    body {{
      margin: 0;
      padding: 0;
      background: var(--cream);
      color: var(--espresso);
      font-family: var(--font-sans);
      line-height: 1.65;
      -webkit-font-smoothing: antialiased;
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
      background: var(--espresso);
      color: var(--cream);
      border-bottom: 2px solid var(--rust);
    }}

    .topbar-left {{
      display: flex;
      align-items: center;
      gap: 10px;
      font-size: 13px;
      font-weight: 600;
    }}

    .topbar-badge {{
      background: var(--rust);
      color: #FFFDF9;
      font-family: var(--font-mono);
      font-size: 11px;
      padding: 3px 8px;
      border-radius: 4px;
    }}

    .topbar-actions {{
      display: flex;
      align-items: center;
      gap: 8px;
    }}

    .top-btn {{
      appearance: none;
      border: 1px solid rgba(250, 246, 240, 0.25);
      background: rgba(250, 246, 240, 0.08);
      color: var(--cream);
      padding: 6px 12px;
      border-radius: 5px;
      font-size: 12px;
      font-weight: 600;
      cursor: pointer;
      text-decoration: none;
    }}

    .top-btn:hover {{
      background: rgba(250, 246, 240, 0.18);
    }}

    .top-btn-primary {{
      background: var(--rust);
      border-color: var(--rust);
      color: #FFFDF9;
    }}

    .top-btn-primary:hover {{
      background: #9E3D1E;
    }}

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
      background: var(--cream-deep);
      border: 1px solid var(--border);
      border-radius: 10px;
      padding: 16px 14px;
    }}

    .toc-heading {{
      font-family: var(--font-mono);
      font-size: 11px;
      font-weight: 700;
      text-transform: uppercase;
      letter-spacing: 0.06em;
      color: var(--rust);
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
      color: var(--espresso-muted);
      font-size: 12.5px;
      line-height: 1.35;
      padding: 3px 6px;
      border-radius: 4px;
      border-left: 2px solid transparent;
    }}

    .toc-lvl-2 a {{
      font-weight: 600;
      color: var(--espresso);
    }}

    .toc-lvl-3 a {{
      padding-left: 14px;
      font-size: 12px;
    }}

    .toc-list a:hover,
    .toc-list a.is-active {{
      background: var(--paper);
      color: var(--rust);
      border-left-color: var(--rust);
    }}

    .wp-article {{
      background: var(--paper);
      border: 1px solid var(--border);
      border-radius: 14px;
      padding: 40px 48px 52px;
      box-shadow: 0 10px 28px rgba(42, 33, 28, 0.06);
    }}

    .wp-masthead {{
      border-bottom: 2px solid var(--espresso);
      padding-bottom: 22px;
      margin-bottom: 26px;
    }}

    .masthead-kicker {{
      font-family: var(--font-mono);
      font-size: 11.5px;
      font-weight: 700;
      text-transform: uppercase;
      letter-spacing: 0.06em;
      color: var(--rust);
      margin-bottom: 10px;
    }}

    .masthead-title {{
      font-family: var(--font-serif);
      font-size: 33px;
      line-height: 1.18;
      margin: 0 0 14px;
      color: var(--espresso);
    }}

    .masthead-meta {{
      display: flex;
      flex-wrap: wrap;
      gap: 10px 18px;
      font-size: 12.5px;
      color: var(--espresso-muted);
    }}

    .masthead-meta code {{
      background: var(--cream-deep);
      padding: 1px 5px;
      border-radius: 4px;
      font-family: var(--font-mono);
      font-size: 11.5px;
      color: var(--espresso);
    }}

    .wp-h2 {{
      font-family: var(--font-serif);
      font-size: 24px;
      line-height: 1.25;
      margin: 34px 0 14px;
      padding-bottom: 6px;
      border-bottom: 1px solid var(--border);
      color: var(--espresso);
      scroll-margin-top: 72px;
    }}

    .wp-h3 {{
      font-family: var(--font-serif);
      font-size: 18.5px;
      line-height: 1.3;
      margin: 26px 0 10px;
      color: var(--rust);
      scroll-margin-top: 72px;
    }}

    .wp-h4 {{
      font-size: 15.5px;
      margin: 18px 0 8px;
      color: var(--espresso);
    }}

    .wp-p {{
      margin: 0 0 14px;
      font-size: 15.5px;
      color: var(--espresso);
    }}

    .wp-ul, .wp-ol {{
      margin: 0 0 16px;
      padding-left: 22px;
    }}

    .wp-ul li, .wp-ol li {{
      margin-bottom: 8px;
      font-size: 15px;
    }}

    .wp-sublist {{
      margin: 8px 0 4px;
      padding-left: 20px;
      list-style-type: disc;
    }}

    .wp-sublist li {{
      margin-bottom: 5px;
      font-size: 14.5px;
      color: var(--espresso-muted);
    }}

    code {{
      font-family: var(--font-mono);
      font-size: 0.88em;
      background: var(--cream-deep);
      color: var(--espresso);
      padding: 1px 5px;
      border-radius: 4px;
    }}

    .code-block {{
      background: var(--espresso);
      color: var(--cream);
      padding: 14px 16px;
      border-radius: 8px;
      overflow-x: auto;
      margin: 16px 0;
    }}

    .code-block code {{
      background: transparent;
      color: inherit;
      padding: 0;
      font-size: 13px;
    }}

    .wp-quote {{
      margin: 16px 0;
      padding: 12px 16px;
      background: var(--cream);
      border-left: 4px solid var(--rust);
      border-radius: 0 8px 8px 0;
      font-family: var(--font-serif);
      font-style: italic;
      color: var(--espresso-muted);
    }}

    .wp-quote p {{
      margin: 0;
    }}

    .section-rule {{
      border: none;
      border-top: 1px solid var(--border);
      margin: 28px 0;
    }}

    .table-wrap {{
      overflow-x: auto;
      margin: 18px 0 22px;
      border: 1px solid var(--border);
      border-radius: 8px;
    }}

    .wp-table {{
      width: 100%;
      border-collapse: collapse;
      font-size: 13.5px;
      line-height: 1.45;
      background: var(--paper);
    }}

    .wp-table th {{
      background: var(--cream-deep);
      color: var(--espresso);
      text-align: left;
      font-weight: 700;
      padding: 10px 12px;
      border-bottom: 2px solid var(--border);
    }}

    .wp-table td {{
      padding: 9px 12px;
      border-bottom: 1px solid var(--cream-deep);
      vertical-align: top;
    }}

    .wp-table tbody tr:nth-child(even) {{
      background: var(--cream);
    }}

    .wp-figure {{
      margin: 20px 0 24px;
      padding: 12px;
      background: var(--cream);
      border: 1px solid var(--border);
      border-radius: 10px;
    }}

    .wp-figure img {{
      display: block;
      width: 100%;
      height: auto;
      border-radius: 6px;
    }}

    .wp-figure figcaption {{
      margin-top: 8px;
      font-family: var(--font-mono);
      font-size: 11.5px;
      color: var(--espresso-muted);
      text-align: center;
    }}

    .wp-footer {{
      margin-top: 36px;
      padding-top: 16px;
      border-top: 1px solid var(--border);
      font-size: 12px;
      color: var(--espresso-muted);
      display: flex;
      justify-content: space-between;
      flex-wrap: wrap;
      gap: 8px;
    }}

    @media (max-width: 960px) {{
      .wp-shell {{
        grid-template-columns: 1fr;
        gap: 20px;
      }}
      .wp-toc {{
        position: static;
        max-height: none;
      }}
      .wp-article {{
        padding: 24px 20px 32px;
      }}
    }}

    @media print {{
      @page {{
        size: letter portrait;
        margin: 0.6in;
      }}
      body {{
        background: #FFFFFF !important;
        -webkit-print-color-adjust: exact !important;
        print-color-adjust: exact !important;
      }}
      .wp-topbar, .wp-toc {{
        display: none !important;
      }}
      .wp-shell {{
        display: block;
        max-width: none;
        padding: 0;
      }}
      .wp-article {{
        border: none;
        box-shadow: none;
        padding: 0;
        background: #FFFFFF;
      }}
      .wp-h2, .wp-h3 {{
        break-after: avoid;
        page-break-after: avoid;
      }}
      .wp-figure, .table-wrap, .wp-quote, .code-block {{
        break-inside: avoid;
        page-break-inside: avoid;
      }}
      .wp-table {{
        font-size: 11px;
      }}
    }}
  </style>
</head>
<body>
  <header class="wp-topbar" role="banner">
    <div class="topbar-left">
      <span class="topbar-badge">{course_code}</span>
      <span>Technical Whitepaper · {course_title} ({term})</span>
    </div>
    <div class="topbar-actions">
      <a class="top-btn" href="cmu-11768-conference-deck.html">Open 16-Slide Deck</a>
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
        <div class="masthead-kicker">{course_code} · {course_title} · {term} · First-Principles Technical Whitepaper</div>
        <h1 class="masthead-title">{html.escape(doc_title)}</h1>
        <div class="masthead-meta">
          <span><strong>Course Instructors:</strong> {instructors}</span>
          <span><strong>Source Bundle SHA-256:</strong> <code>{bundle_sha}…</code></span>
          <span><strong>Mode:</strong> Offline-Ready &amp; Print-Friendly</span>
        </div>
      </header>

      {body_html}

      <footer class="wp-footer">
        <span>{course_code}: {course_title} ({term}) · Signal-Desk Editorial Export</span>
        <span>Pinned source bundle <code>{bundle_sha}</code> · Deterministic HTML5 export</span>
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


def export_artifacts(
    deck_json: Path = DEFAULT_DECK_JSON,
    whitepaper_md: Path = DEFAULT_WHITEPAPER_MD,
    curriculum_json: Path = DEFAULT_CURRICULUM_JSON,
    out_dir: Path = DEFAULT_EXPORT_DIR,
) -> dict[str, dict[str, Any]]:
    deck_data = json.loads(deck_json.read_text(encoding="utf-8"))
    curriculum_data = json.loads(curriculum_json.read_text(encoding="utf-8"))
    whitepaper_text = whitepaper_md.read_text(encoding="utf-8")

    out_dir.mkdir(parents=True, exist_ok=True)

    deck_html = build_conference_deck_html(deck_data, curriculum_data)
    whitepaper_html = build_whitepaper_html(whitepaper_text, curriculum_data)

    deck_path = out_dir / "cmu-11768-conference-deck.html"
    whitepaper_path = out_dir / "cmu-11768-whitepaper.html"

    deck_bytes = deck_html.encode("utf-8")
    whitepaper_bytes = whitepaper_html.encode("utf-8")

    deck_path.write_bytes(deck_bytes)
    whitepaper_path.write_bytes(whitepaper_bytes)

    return {
        "conference_deck": {
            "path": str(deck_path),
            "bytes": len(deck_bytes),
            "sha256": sha256_bytes(deck_bytes),
            "slides": len(deck_data.get("slides", [])),
        },
        "whitepaper": {
            "path": str(whitepaper_path),
            "bytes": len(whitepaper_bytes),
            "sha256": sha256_bytes(whitepaper_bytes),
        },
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Export standalone offline-ready Conference Deck and Whitepaper HTML artifacts."
    )
    parser.add_argument("--deck-json", type=Path, default=DEFAULT_DECK_JSON)
    parser.add_argument("--whitepaper-md", type=Path, default=DEFAULT_WHITEPAPER_MD)
    parser.add_argument("--curriculum-json", type=Path, default=DEFAULT_CURRICULUM_JSON)
    parser.add_argument("--out-dir", type=Path, default=DEFAULT_EXPORT_DIR)
    args = parser.parse_args(argv)

    result = export_artifacts(
        deck_json=args.deck_json,
        whitepaper_md=args.whitepaper_md,
        curriculum_json=args.curriculum_json,
        out_dir=args.out_dir,
    )
    print(json.dumps(result, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
