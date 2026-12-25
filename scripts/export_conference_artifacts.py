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

_SCRIPTS_DIR = str(Path(__file__).resolve().parent)
if _SCRIPTS_DIR not in sys.path:
    sys.path.insert(0, _SCRIPTS_DIR)

from s2s_theme import s2s_embedded_font_css, s2s_root_vars_css

REPO_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_DECK_JSON = REPO_ROOT / "knowledge" / "cmu-11768" / "conference-deck.json"
DEFAULT_WHITEPAPER_MD = REPO_ROOT / "knowledge" / "cmu-11768" / "WHITEPAPER.md"
DEFAULT_CURRICULUM_JSON = REPO_ROOT / "knowledge" / "cmu-11768" / "curriculum.json"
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
        "The single working block of text sent to the model on each turn, holding the rules, task, history, and tool results up to a fixed size limit.",
    ),
    (
        "Agent loop",
        "A repeating software cycle that sends the current state to the model, runs its chosen tool command on a real computer, reads the output, and repeats until a check passes.",
    ),
    (
        "Sandbox",
        "A throwaway locked computer box (an isolated container or small virtual machine) where tools run so a bad command cannot touch host files or secret keys.",
    ),
    (
        "Automated checker",
        "A separate program or grading script that inspects the agent's final files, code, or numbers to decide whether the task passed or failed.",
    ),
    (
        "Training loop",
        "A math process that replays logged practice runs and adjusts the saved numbers inside the model so it makes fewer mistakes on future runs.",
    ),
    (
        "Review diff",
        "A focused line-by-line list of proposed file edits attached to check outputs so a human engineer can verify and approve the change quickly.",
    ),
)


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
# Custom Editorial SVG Icons (Espresso & Rust, 20px-24px stroke, zero emoji)
# ---------------------------------------------------------------------------

EDITORIAL_ICONS: dict[str, str] = {
    # 4 Parts of the Agent System
    "part_execution": (
        '<rect x="3" y="4" width="18" height="16" rx="2.5"/>'
        '<polyline points="7.5 10 10.5 12.5 7.5 15"/>'
        '<line x1="12.5" y1="15" x2="16.5" y2="15"/>'
    ),
    "part_verification": (
        '<line x1="12" y1="3" x2="12" y2="20"/>'
        '<line x1="5" y1="7" x2="19" y2="7"/>'
        '<path d="M5 7l-2.5 6a3 3 0 0 0 5 0L5 7z"/>'
        '<path d="M19 7l-2.5 6a3 3 0 0 0 5 0L19 7z"/>'
        '<line x1="8" y1="20" x2="16" y2="20"/>'
    ),
    "part_learning": (
        '<path d="M20 11a8 8 0 0 0-14.5-4.5"/>'
        '<polyline points="4 3.5 5.5 7 9 5.5"/>'
        '<path d="M4 13a8 8 0 0 0 14.5 4.5"/>'
        '<polyline points="20 20.5 18.5 17 15 18.5"/>'
    ),
    "part_human": (
        '<circle cx="12" cy="7" r="3.2"/>'
        '<path d="M6.5 18.5c0-3 2.5-5 5.5-5s5.5 2 5.5 5"/>'
        '<path d="M3 15.5c2.2-1.8 5.2-2.8 9-2.8s6.8 1 9 2.8"/>'
    ),
    # 6 Hard Limits
    "limit_rework": (
        '<circle cx="12" cy="12" r="8.5"/>'
        '<polyline points="12 7.5 12 12 15.2 14"/>'
        '<path d="M4.5 5.5L3 8.5l3.2.5"/>'
    ),
    "limit_wall": (
        '<path d="M12 3l7.5 3.2v5.3c0 4.6-3.1 8.1-7.5 9.5-4.4-1.4-7.5-4.9-7.5-9.5V6.2L12 3z"/>'
        '<line x1="9.5" y1="9.5" x2="14.5" y2="14.5"/>'
        '<line x1="14.5" y1="9.5" x2="9.5" y2="14.5"/>'
    ),
    "limit_grader": (
        '<circle cx="12" cy="12" r="8.5"/>'
        '<circle cx="12" cy="12" r="4"/>'
        '<line x1="15.5" y1="8.5" x2="20" y2="4"/>'
        '<polyline points="16.5 4 20 4 20 7.5"/>'
    ),
    "limit_facts": (
        '<circle cx="10.5" cy="10.5" r="6.5"/>'
        '<line x1="15.5" y1="15.5" x2="20.5" y2="20.5"/>'
        '<line x1="8.5" y1="10.5" x2="12.5" y2="10.5"/>'
    ),
    "limit_tries": (
        '<path d="M17.5 12a5.5 5.5 0 1 1-2.2-4.4"/>'
        '<polyline points="17.5 4.5 17.5 8.5 13.5 8.5"/>'
        '<circle cx="12" cy="12" r="1.5"/>'
    ),
    "limit_signal": (
        '<polyline points="3 13 7 13 9.5 7 13 17 15.5 11 18 11"/>'
        '<circle cx="20" cy="11" r="1.5"/>'
    ),
    # 3 Durable Laws Columns
    "law_permanent": (
        '<line x1="4" y1="6" x2="20" y2="6"/>'
        '<line x1="4" y1="19" x2="20" y2="19"/>'
        '<line x1="7" y1="6" x2="7" y2="19"/>'
        '<line x1="12" y1="6" x2="12" y2="19"/>'
        '<line x1="17" y1="6" x2="17" y2="19"/>'
        '<polygon points="4 6 12 2.5 20 6"/>'
    ),
    "law_compound": (
        '<polyline points="4 17 9.5 12 13.5 14.5 20 7"/>'
        '<polyline points="15.5 7 20 7 20 11.5"/>'
        '<line x1="4" y1="20" x2="20" y2="20"/>'
    ),
    "law_prune": (
        '<circle cx="6.5" cy="7.5" r="2.5"/>'
        '<circle cx="6.5" cy="16.5" r="2.5"/>'
        '<line x1="8.7" y1="8.8" x2="19.5" y2="16.5"/>'
        '<line x1="8.7" y1="15.2" x2="19.5" y2="7.5"/>'
    ),
}


def render_icon(name: str, color: str = "#211a16", size: int = 20) -> str:
    body = EDITORIAL_ICONS.get(name, EDITORIAL_ICONS["part_execution"])
    return (
        f'<svg viewBox="0 0 24 24" width="{size}" height="{size}" fill="none" '
        f'stroke="{color}" stroke-width="1.8" stroke-linecap="round" '
        f'stroke-linejoin="round" aria-hidden="true" class="ed-icon">{body}</svg>'
    )


# ---------------------------------------------------------------------------
# Conference Deck & Whitepaper Visual Panels (Sense-to-Silicon Inline SVGs)
# ---------------------------------------------------------------------------


def _svg_pass_k_divergence(caption: str | None = None) -> str:
    cap = html.escape(
        caption
        or "1-to-10 Step Curve: At Least 1 Win in k Tries vs. All k Steps in a Row"
    )
    # Top chart: k = 1..10 at p = 0.70
    # X range: 58..490 (step = 48.0), Y range: 34..174 (height = 140)
    x0, dx = 58.0, 48.0
    y_top, y_bot, h_top = 34.0, 174.0, 140.0

    at_least_one_pts: list[str] = []
    all_in_row_pts: list[str] = []
    at_least_one_dots: list[str] = []
    all_in_row_dots: list[str] = []
    x_ticks: list[str] = []

    for k in range(1, 11):
        cx = x0 + (k - 1) * dx
        p_any = 1.0 - (0.30**k)
        p_all = 0.70**k
        cy_any = y_bot - p_any * h_top
        cy_all = y_bot - p_all * h_top
        at_least_one_pts.append(f"{cx:.1f},{cy_any:.1f}")
        all_in_row_pts.append(f"{cx:.1f},{cy_all:.1f}")
        r_any = 4.8 if k == 5 else 3.2
        r_all = 4.8 if k == 5 else 3.2
        at_least_one_dots.append(
            f'<circle cx="{cx:.1f}" cy="{cy_any:.1f}" r="{r_any}" fill="#211a16" stroke="#fbf8f2" stroke-width="1.2"/>'
        )
        all_in_row_dots.append(
            f'<circle cx="{cx:.1f}" cy="{cy_all:.1f}" r="{r_all}" fill="#9b4019" stroke="#fbf8f2" stroke-width="1.2"/>'
        )
        x_ticks.append(
            f'<text x="{cx:.1f}" y="191" text-anchor="middle" font-family="\'JetBrains Mono\', monospace" font-size="10" fill="#54493f">{k}</text>'
        )

    # Bottom crossover panel: Consistent 60% (flat) vs Noisy 80% (0.80^k) for k=1..10
    # Y range: 230..314 (height = 84)
    cy_bot_top, cy_bot_bot, h_bot = 230.0, 314.0, 84.0
    noisy_pts: list[str] = []
    noisy_dots: list[str] = []
    y_const60 = cy_bot_bot - 0.60 * h_bot
    for k in range(1, 11):
        cx = x0 + (k - 1) * dx
        p_noisy = 0.80**k
        cy_n = cy_bot_bot - p_noisy * h_bot
        noisy_pts.append(f"{cx:.1f},{cy_n:.1f}")
        r_n = 4.5 if k == 3 else 2.8
        noisy_dots.append(
            f'<circle cx="{cx:.1f}" cy="{cy_n:.1f}" r="{r_n}" fill="#9b4019" stroke="#fbf8f2" stroke-width="1"/>'
        )

    k5_x = x0 + 4 * dx
    k5_y_any = y_bot - (1.0 - 0.30**5) * h_top
    k5_y_all = y_bot - (0.70**5) * h_top
    k3_x = x0 + 2 * dx
    k3_y_noisy = cy_bot_bot - (0.80**3) * h_bot

    return f"""
    <div class="visual-card">
      <div class="visual-caption">{cap}</div>
      <svg viewBox="0 0 520 342" class="deck-svg" font-family="'Inter Tight', sans-serif" role="img" aria-label="1-to-10 step curve comparing at least 1 win in k tries versus all k steps in a row, plus consistent 60 percent versus noisy 80 percent crossover">
        <rect x="0" y="0" width="520" height="342" rx="6" fill="#fbf8f2" stroke="#dccfba" stroke-width="1"/>

        <!-- Top Panel Header -->
        <text x="58" y="20" font-family="'Fraunces', Georgia, serif" font-size="12.5" font-weight="400" fill="#211a16">Single-Step Success Rate = 70% Across 1 to 10 Steps</text>

        <!-- Gridlines (Top Panel) -->
        <line x1="58" y1="34" x2="494" y2="34" stroke="#dccfba" stroke-width="1"/>
        <line x1="58" y1="69" x2="494" y2="69" stroke="#dccfba" stroke-width="1" stroke-dasharray="3 3"/>
        <line x1="58" y1="104" x2="494" y2="104" stroke="#dccfba" stroke-width="1" stroke-dasharray="3 3"/>
        <line x1="58" y1="139" x2="494" y2="139" stroke="#dccfba" stroke-width="1" stroke-dasharray="3 3"/>
        <line x1="58" y1="174" x2="494" y2="174" stroke="#211a16" stroke-width="1.4"/>
        <line x1="58" y1="34" x2="58" y2="174" stroke="#211a16" stroke-width="1.4"/>

        <!-- Y Labels -->
        <text x="50" y="38" text-anchor="end" font-family="'JetBrains Mono', monospace" font-size="9.5" fill="#54493f">100%</text>
        <text x="50" y="73" text-anchor="end" font-family="'JetBrains Mono', monospace" font-size="9.5" fill="#54493f">75%</text>
        <text x="50" y="108" text-anchor="end" font-family="'JetBrains Mono', monospace" font-size="9.5" fill="#54493f">50%</text>
        <text x="50" y="143" text-anchor="end" font-family="'JetBrains Mono', monospace" font-size="9.5" fill="#54493f">25%</text>
        <text x="50" y="178" text-anchor="end" font-family="'JetBrains Mono', monospace" font-size="9.5" fill="#54493f">0%</text>

        <!-- X Ticks -->
        {"".join(x_ticks)}
        <text x="276" y="205" text-anchor="middle" font-size="10" fill="#54493f">Number of Tries or Steps in a Row (k = 1 to 10)</text>

        <!-- Curves -->
        <polyline fill="none" stroke="#211a16" stroke-width="2.6" points="{' '.join(at_least_one_pts)}"/>
        <polyline fill="none" stroke="#9b4019" stroke-width="2.6" points="{' '.join(all_in_row_pts)}"/>
        {"".join(at_least_one_dots)}
        {"".join(all_in_row_dots)}

        <!-- k=5 Gap Callout -->
        <line x1="{k5_x:.1f}" y1="{k5_y_any + 6:.1f}" x2="{k5_x:.1f}" y2="{k5_y_all - 6:.1f}" stroke="#9b4019" stroke-width="1.3" stroke-dasharray="3 3"/>
        <rect x="{k5_x + 8:.1f}" y="82" width="132" height="36" rx="4" fill="#f4ede1" stroke="#dccfba"/>
        <text x="{k5_x + 15:.1f}" y="97" font-family="'JetBrains Mono', monospace" font-size="9.8" font-weight="500" fill="#211a16">At k = 5: 83.0 pt gap</text>
        <text x="{k5_x + 15:.1f}" y="111" font-size="9.6" fill="#54493f">99.8% lucky vs 16.8% row</text>

        <!-- Direct Curve Labels -->
        <text x="490" y="49" text-anchor="end" font-size="10.2" font-weight="500" fill="#211a16">At Least 1 Win in k Tries (99.8% at k=5)</text>
        <text x="490" y="136" text-anchor="end" font-size="9.8" font-weight="500" fill="#9b4019">All k Steps in a Row (16.8% at k=5 · 2.8% at k=10)</text>

        <!-- Divider to Crossover Panel -->
        <line x1="20" y1="214" x2="500" y2="214" stroke="#dccfba" stroke-width="1"/>
        <text x="58" y="227" font-family="'Fraunces', Georgia, serif" font-size="11.5" font-weight="400" fill="#211a16">Crossover: Consistent 60% vs. Noisy 80% Across 1 to 10 Steps</text>

        <!-- Crossover Axes & Grid -->
        <line x1="58" y1="230" x2="494" y2="230" stroke="#ece4d5" stroke-width="1"/>
        <line x1="58" y1="272" x2="494" y2="272" stroke="#ece4d5" stroke-width="1" stroke-dasharray="3 3"/>
        <line x1="58" y1="314" x2="494" y2="314" stroke="#211a16" stroke-width="1.2"/>
        <line x1="58" y1="230" x2="58" y2="314" stroke="#211a16" stroke-width="1.2"/>
        <text x="50" y="234" text-anchor="end" font-family="'JetBrains Mono', monospace" font-size="9.2" fill="#54493f">100%</text>
        <text x="50" y="267" text-anchor="end" font-family="'JetBrains Mono', monospace" font-size="9.2" font-weight="500" fill="#211a16">60%</text>
        <text x="50" y="317" text-anchor="end" font-family="'JetBrains Mono', monospace" font-size="9.2" fill="#54493f">0%</text>

        <!-- Consistent 60% flat line -->
        <line x1="58" y1="{y_const60:.1f}" x2="490" y2="{y_const60:.1f}" stroke="#211a16" stroke-width="2.2" stroke-dasharray="6 4"/>
        <!-- Noisy 80% decaying curve -->
        <polyline fill="none" stroke="#9b4019" stroke-width="2.4" points="{' '.join(noisy_pts)}"/>
        {"".join(noisy_dots)}

        <!-- Crossover Annotation at k=3 -->
        <circle cx="{k3_x:.1f}" cy="{k3_y_noisy:.1f}" r="8" fill="none" stroke="#9b4019" stroke-width="1.4" stroke-dasharray="2 2"/>
        <text x="490" y="281" text-anchor="end" font-size="9.4" font-weight="500" fill="#9b4019">Step 3 crossover: Noisy 80% falls to 51.2% (10.7% at k=10)</text>
        <text x="490" y="{y_const60 - 6:.1f}" text-anchor="end" font-size="10" font-weight="500" fill="#211a16">Consistent 60% holds steady</text>

        <!-- Bottom Legend -->
        <line x1="58" y1="330" x2="74" y2="330" stroke="#211a16" stroke-width="2.6"/>
        <text x="80" y="334" font-size="10" fill="#211a16">Lucky wins / Steady 60%</text>
        <line x1="226" y1="330" x2="242" y2="330" stroke="#9b4019" stroke-width="2.6"/>
        <text x="248" y="334" font-size="10" fill="#9b4019">Consecutive-step drop / Noisy 80% decay</text>
      </svg>
    </div>
    """


def _svg_judge_calibration() -> str:
    return """
    <div class="visual-card">
      <div class="visual-caption">Grader Blind Spots: Rubber-Stamp Trap vs. 15% False-Pass Ceiling</div>
      <svg viewBox="0 0 520 296" class="deck-svg" font-family="'Inter Tight', sans-serif" role="img" aria-label="Imbalanced grader raw accuracy 78.2 percent versus 0.000 balanced error score, and 15 percent false-pass ceiling at 60 percent">
        <rect x="0" y="0" width="520" height="296" rx="6" fill="#fbf8f2" stroke="#dccfba" stroke-width="1"/>

        <!-- Left panel: Rubber-stamp grader -->
        <text x="24" y="28" font-family="'Fraunces', Georgia, serif" font-size="13" font-weight="400" fill="#211a16">Imbalanced Grader Audit</text>
        <text x="24" y="44" font-size="9.8" fill="#54493f">Stamping "pass" on everything hides bugs</text>

        <text x="24" y="74" font-size="11" fill="#54493f">Raw Accuracy (Looks Fine)</text>
        <rect x="24" y="82" width="210" height="24" rx="4" fill="#ece4d5"/>
        <rect x="24" y="82" width="164" height="24" rx="4" fill="#3a2e26"/>
        <text x="196" y="98" font-family="'JetBrains Mono', monospace" font-size="11" font-weight="500" fill="#211a16">78.2%</text>

        <text x="24" y="132" font-size="11" fill="#54493f">Balanced Error Score (False Pass + Fail)</text>
        <rect x="24" y="140" width="210" height="24" rx="4" fill="#ece4d5"/>
        <rect x="24" y="140" width="5" height="24" rx="2" fill="#9b4019"/>
        <text x="38" y="156" font-family="'JetBrains Mono', monospace" font-size="10.5" font-weight="500" fill="#9b4019">0.000 (Blind Rubber-Stamp)</text>

        <!-- Vertical Divider -->
        <line x1="258" y1="18" x2="258" y2="180" stroke="#dccfba" stroke-width="1"/>

        <!-- Right panel: 64-try ceiling -->
        <text x="278" y="28" font-family="'Fraunces', Georgia, serif" font-size="13" font-weight="400" fill="#211a16">Picking Best of 64 Tries</text>
        <text x="278" y="44" font-size="9.8" fill="#54493f">Extra retries cannot beat a noisy grader</text>

        <text x="278" y="74" font-size="11" fill="#54493f">Right Answer Exists in 64 Tries</text>
        <rect x="278" y="82" width="216" height="24" rx="4" fill="#ece4d5"/>
        <rect x="278" y="82" width="216" height="24" rx="4" fill="#3a2e26"/>
        <text x="484" y="98" text-anchor="end" font-family="'JetBrains Mono', monospace" font-size="11" font-weight="500" fill="#fbf8f2">100.0%</text>

        <text x="278" y="132" font-size="11" fill="#54493f">Picked Win Rate (15% False-Pass Grader)</text>
        <rect x="278" y="140" width="216" height="24" rx="4" fill="#ece4d5"/>
        <rect x="278" y="140" width="130" height="24" rx="4" fill="#9b4019"/>
        <text x="416" y="156" font-family="'JetBrains Mono', monospace" font-size="11" font-weight="500" fill="#9b4019">60.0% cap</text>

        <!-- Bottom note box -->
        <rect x="24" y="198" width="470" height="78" rx="6" fill="#f4ede1" stroke="#dccfba"/>
        <text x="38" y="220" font-size="11" font-weight="500" fill="#211a16">Why Simple Counting Caps Retries:</text>
        <text x="38" y="239" font-size="10.2" fill="#54493f">Out of 64 tries, suppose 1 is right and 63 are wrong. A 15% false-pass rate</text>
        <text x="38" y="256" font-size="10.2" fill="#54493f">stamps ~9 wrong answers as "pass", flooding the pick unless checks are exact.</text>
      </svg>
    </div>
    """


def _svg_five_whys_ladder() -> str:
    steps = [
        ("Step 1", "What Changed", "Pin the exact tool input, rule line, checker, or training edit."),
        ("Step 2", "Direct Mechanism", "Trace the immediate software, math, or timing cause in plain words."),
        ("Step 3", "System Bottleneck", "Show why the change moves cost, errors, or waiting time."),
        ("Step 4", "Everyday Picture", "Verify the mechanism is clear before adding technical labels."),
        ("Step 5", "Disproof Test", "Name the exact measurement that would prove the diagnosis wrong."),
    ]
    elements: list[str] = []
    y = 14
    card_h = 40
    gap = 12
    for idx, (num_lbl, title, desc) in enumerate(steps):
        elements.append(
            f'<rect x="18" y="{y}" width="484" height="{card_h}" rx="6" fill="#f4ede1" stroke="#dccfba" stroke-width="1.2"/>'
            f'<rect x="26" y="{y + 10}" width="54" height="20" rx="4" fill="#3a2e26"/>'
            f'<text x="53" y="{y + 23.5}" text-anchor="middle" font-family="\'JetBrains Mono\', monospace" font-size="9.2" font-weight="500" fill="#fbf8f2">{html.escape(num_lbl)}</text>'
            f'<text x="92" y="{y + 17}" font-family="\'Fraunces\', Georgia, serif" font-size="11.8" font-weight="400" fill="#211a16">{html.escape(title)}</text>'
            f'<text x="92" y="{y + 32}" font-size="9.6" fill="#54493f">{html.escape(desc)}</text>'
        )
        # Downward arrow to next rung or root limit
        ay1 = y + card_h + 1
        ay2 = y + card_h + gap - 2
        elements.append(
            f'<line x1="260" y1="{ay1}" x2="260" y2="{ay2}" stroke="#9b4019" stroke-width="1.8"/>'
            f'<polyline points="255,{ay2 - 4} 260,{ay2 + 1} 265,{ay2 - 4}" fill="none" stroke="#9b4019" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/>'
        )
        y += card_h + gap

    # Root Hard Limit foundation box
    elements.append(
        f'<rect x="18" y="{y}" width="484" height="50" rx="6" fill="#f4e5dc" stroke="#9b4019" stroke-width="1.6"/>'
        f'<rect x="26" y="{y + 13}" width="74" height="24" rx="4" fill="#9b4019"/>'
        f'<text x="63" y="{y + 28.5}" text-anchor="middle" font-family="\'JetBrains Mono\', monospace" font-size="9.2" font-weight="500" fill="#fbf8f2">Hard Limit</text>'
        f'<text x="112" y="{y + 20}" font-family="\'Fraunces\', Georgia, serif" font-size="12" font-weight="400" fill="#9b4019">Root Physical or Human Limit</text>'
        f'<text x="112" y="{y + 36}" font-size="8.3" fill="#211a16">Rework &amp; Waiting · No Hard Wall · Bad Grader · Missing Facts · Narrow Tries · Late Signal</text>'
    )

    return f"""
    <div class="visual-card">
      <div class="visual-caption">Tracing Failures to Their Root Limit</div>
      <svg viewBox="0 0 520 338" class="deck-svg" font-family="'Inter Tight', sans-serif" role="img" aria-label="Five-step causal flow from What Changed down to a Root Physical or Human Limit">
        <rect x="0" y="0" width="520" height="338" rx="6" fill="#fbf8f2" stroke="#dccfba" stroke-width="1"/>
        {"".join(elements)}
      </svg>
    </div>
    """


def _svg_nine_pillars_grid() -> str:
    pillars = [
        ("01", "Execution", "Prompt & Memory", "Frozen input tops, tiered logs,", "keyword + meaning search"),
        ("02", "Execution", "Tools & Isolation", "On-demand manuals, locked boxes", "narrow key gatekeepers"),
        ("03", "Execution", "Multi-Agent Control", "One writer + many readers,", "two-list stall tracking"),
        ("04", "Grading", "Checks & Graders", "Consecutive-run tests, balanced", "scores, cheat-tested boxes"),
        ("05", "Grading", "Search & Pivots", "Step checks, clearing stuck", "retries, cheap-first gates"),
        ("06", "Learning", "Logs & Model Updates", "Log edits first, exact ID codes,", "overlapping parallel workers"),
        ("07", "Control", "Human Review", "Small diffs, proof bundles,", "stakes-based ask-or-act"),
        ("08", "Learning", "Pruning & Serving", "Delete ~11% old patches on", "upgrade, split serving"),
        ("09", "Control", "Team Clarity", "Prevent understanding debt,", "block private shorthand"),
    ]
    cells: list[str] = []
    col_x = [14, 181, 348]
    row_y = [38, 134, 230]
    card_w, card_h = 158, 86

    for idx, (code, layer, title, line1, line2) in enumerate(pillars):
        cx = col_x[idx % 3]
        cy = row_y[idx // 3]
        accent = "#9b4019" if layer in ("Grading", "Control") else "#3a2e26"
        pill_bg = "#f4e5dc" if layer in ("Grading", "Control") else "#ece4d5"
        pill_fg = "#9b4019" if layer in ("Grading", "Control") else "#211a16"
        cells.append(
            f'<rect x="{cx}" y="{cy}" width="{card_w}" height="{card_h}" rx="6" fill="#f4ede1" stroke="#dccfba" stroke-width="1.1"/>'
            f'<rect x="{cx}" y="{cy}" width="{card_w}" height="4" rx="2" fill="{accent}"/>'
            f'<text x="{cx + 9}" y="{cy + 21}" font-family="\'JetBrains Mono\', monospace" font-size="10" font-weight="500" fill="{accent}">{html.escape(code)}</text>'
            f'<rect x="{cx + 94}" y="{cy + 9}" width="56" height="16" rx="4" fill="{pill_bg}"/>'
            f'<text x="{cx + 122}" y="{cy + 20}" text-anchor="middle" font-family="\'JetBrains Mono\', monospace" font-size="8.2" font-weight="500" fill="{pill_fg}">{html.escape(layer)}</text>'
            f'<text x="{cx + 9}" y="{cy + 39}" font-size="10.6" font-weight="500" fill="#211a16">{html.escape(title)}</text>'
            f'<text x="{cx + 9}" y="{cy + 56}" font-size="9.0" fill="#54493f">{html.escape(line1)}</text>'
            f'<text x="{cx + 9}" y="{cy + 70}" font-size="9.0" fill="#54493f">{html.escape(line2)}</text>'
        )

    return f"""
    <div class="visual-card">
      <div class="visual-caption">Mapping the Field: Nine Areas, 27 Open Problems, and 81 Controls</div>
      <svg viewBox="0 0 520 330" class="deck-svg" font-family="'Inter Tight', sans-serif" role="img" aria-label="Nine engineering areas of 2026 agent systems mapped across Execution, Grading, Learning, and Control">
        <rect x="0" y="0" width="520" height="330" rx="6" fill="#fbf8f2" stroke="#dccfba" stroke-width="1"/>
        <text x="16" y="23" font-family="'Fraunces', Georgia, serif" font-size="12" font-weight="400" fill="#211a16">Nine Engineering Areas Sorted by System Layer</text>
        <text x="504" y="23" text-anchor="end" font-family="'JetBrains Mono', monospace" font-size="9.4" font-weight="500" fill="#9b4019">27 Problems · 81 Controls</text>
        {"".join(cells)}
      </svg>
    </div>
    """


def _svg_six_limits_matrix() -> str:
    limits = [
        (
            "01",
            "Rework & Waiting",
            "Redoing turn math from line 1 (245k vs. 37.8k)",
            "or idling 71% of machines behind slow runs.",
        ),
        (
            "02",
            "No Hard Wall",
            "Rules share one stream with hostile text (38% →",
            "1.5% escapes); re-splitting shifts word edges.",
        ),
        (
            "03",
            "Bad Grader Score",
            "Rubber-stamp graders hit 78.2% raw score while",
            "missing every bug; 15% false passes cap 64 tries.",
        ),
        (
            "04",
            "Missing Facts",
            "Parallel writers clash on shared files unseen;",
            "tight turn caps breed unreadable shorthand.",
        ),
        (
            "05",
            "Narrow Tries",
            "Keeping a broken first guess in view traps 5×",
            "retries; copying alone never teaches recovery.",
        ),
        (
            "06",
            "Late Signal",
            "One pass/fail bit at step 40 hides early errors;",
            "giant diffs bury human reviewers in backlog.",
        ),
    ]
    cells: list[str] = []
    col_x = [16, 266]
    row_y = [38, 134, 230]
    card_w, card_h = 238, 86

    for idx, (num, title, line1, line2) in enumerate(limits):
        cx = col_x[idx % 2]
        cy = row_y[idx // 2]
        cells.append(
            f'<rect x="{cx}" y="{cy}" width="{card_w}" height="{card_h}" rx="6" fill="#f4ede1" stroke="#dccfba" stroke-width="1.1"/>'
            f'<rect x="{cx}" y="{cy}" width="{card_w}" height="4" rx="2" fill="#9b4019"/>'
            f'<rect x="{cx + 10}" y="{cy + 13}" width="24" height="20" rx="4" fill="#f4e5dc" stroke="#9b4019" stroke-width="0.9"/>'
            f'<text x="{cx + 22}" y="{cy + 26.5}" text-anchor="middle" font-family="\'JetBrains Mono\', monospace" font-size="9.2" font-weight="500" fill="#9b4019">{num}</text>'
            f'<text x="{cx + 42}" y="{cy + 27}" font-family="\'Fraunces\', Georgia, serif" font-size="12.2" font-weight="400" fill="#211a16">{html.escape(title)}</text>'
            f'<text x="{cx + 10}" y="{cy + 52}" font-size="9.2" fill="#54493f">{html.escape(line1)}</text>'
            f'<text x="{cx + 10}" y="{cy + 67}" font-size="9.2" fill="#54493f">{html.escape(line2)}</text>'
        )

    return f"""
    <div class="visual-card">
      <div class="visual-caption">Six Hard Limits Behind Every Recurring Agent Failure</div>
      <svg viewBox="0 0 520 330" class="deck-svg" font-family="'Inter Tight', sans-serif" role="img" aria-label="Six hard limits matrix covering Rework and Waiting, No Hard Wall, Bad Grader Score, Missing Facts, Narrow Tries, and Late Signal">
        <rect x="0" y="0" width="520" height="330" rx="6" fill="#fbf8f2" stroke="#dccfba" stroke-width="1"/>
        <text x="16" y="23" font-family="'Fraunces', Georgia, serif" font-size="12" font-weight="400" fill="#211a16">Every Recurring Failure Bottoms Out in One of Six Hard Limits</text>
        {"".join(cells)}
      </svg>
    </div>
    """


def _svg_swarm_topology() -> str:
    return """
    <div class="visual-card">
      <div class="visual-caption">One Writer, Many Readers &amp; Two Progress Lists</div>
      <svg viewBox="0 0 520 290" class="deck-svg" font-family="'Inter Tight', sans-serif" role="img" aria-label="One Writer Many Readers architecture with Two Progress Lists">
        <defs>
          <marker id="arrow-espresso" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
            <path d="M 0 1 L 10 5 L 0 9 z" fill="#211a16"/>
          </marker>
          <marker id="arrow-muted" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
            <path d="M 0 1 L 10 5 L 0 9 z" fill="#54493f"/>
          </marker>
        </defs>
        <rect x="0" y="0" width="520" height="290" rx="6" fill="#fbf8f2" stroke="#dccfba" stroke-width="1"/>

        <!-- Read-only scouts -->
        <rect x="24" y="24" width="142" height="50" rx="6" fill="#ece4d5" stroke="#dccfba"/>
        <text x="95" y="46" text-anchor="middle" font-size="11.5" font-weight="500" fill="#211a16">Read Worker 1</text>
        <text x="95" y="62" text-anchor="middle" font-size="10" fill="#54493f">Code &amp; Symbol Lookup</text>

        <rect x="189" y="24" width="142" height="50" rx="6" fill="#ece4d5" stroke="#dccfba"/>
        <text x="260" y="46" text-anchor="middle" font-size="11.5" font-weight="500" fill="#211a16">Read Worker 2</text>
        <text x="260" y="62" text-anchor="middle" font-size="10" fill="#54493f">Specs &amp; Rules Check</text>

        <rect x="354" y="24" width="142" height="50" rx="6" fill="#ece4d5" stroke="#dccfba"/>
        <text x="425" y="46" text-anchor="middle" font-size="11.5" font-weight="500" fill="#211a16">Read Worker N</text>
        <text x="425" y="62" text-anchor="middle" font-size="10" fill="#54493f">Logs &amp; Test Output</text>

        <!-- Arrows down to Two-List Controller -->
        <line x1="95" y1="74" x2="205" y2="114" stroke="#54493f" stroke-width="1.6" marker-end="url(#arrow-muted)"/>
        <line x1="260" y1="74" x2="260" y2="112" stroke="#54493f" stroke-width="1.6" marker-end="url(#arrow-muted)"/>
        <line x1="425" y1="74" x2="315" y2="114" stroke="#54493f" stroke-width="1.6" marker-end="url(#arrow-muted)"/>

        <!-- Two-List Controller -->
        <rect x="64" y="116" width="392" height="68" rx="6" fill="#f4ede1" stroke="#9b4019" stroke-width="1.8"/>
        <text x="260" y="138" text-anchor="middle" font-family="'Fraunces', Georgia, serif" font-size="12.5" font-weight="400" fill="#9b4019">Two-List Controller (Typed Plain-Text Handoffs)</text>
        <text x="164" y="162" text-anchor="middle" font-size="11" fill="#211a16">Task List: facts &amp; plan</text>
        <line x1="260" y1="148" x2="260" y2="174" stroke="#dccfba" stroke-width="1.2"/>
        <text x="356" y="162" text-anchor="middle" font-size="11" fill="#211a16">Progress List: stall counter</text>

        <!-- Arrow to Single Writer -->
        <line x1="260" y1="184" x2="260" y2="210" stroke="#211a16" stroke-width="2" marker-end="url(#arrow-espresso)"/>

        <!-- Single Accountable Writer -->
        <rect x="96" y="214" width="328" height="56" rx="6" fill="#3a2e26"/>
        <text x="260" y="238" text-anchor="middle" font-family="'Fraunces', Georgia, serif" font-size="13" font-weight="400" fill="#fbf8f2">Single Accountable Writer</text>
        <text x="260" y="256" text-anchor="middle" font-size="10.8" fill="#e3b98f">One owner applies edits in order · Zero file clashes</text>
      </svg>
    </div>
    """


def _svg_kv_cache(caption: str | None = None) -> str:
    cap = html.escape(
        caption or "12-Turn Prompt Cost Curve: Changed Line 1 vs. Frozen Top"
    )
    # Exact 12-turn cumulative word counts (in thousands):
    # Turn 1 base = 3.0333k, each turn appends 3.1606k
    # Frozen Top cumulative at Turn 12 = 37.8k
    # Changed Line 1 cumulative at Turn 12 = 245.0k (84.6% less work)
    base_k = 3.033333
    step_k = 3.160606
    x0, dx = 62.0, 38.0  # turns 1..12 -> 62..480
    y_top, y_bot, h = 42.0, 212.0, 170.0
    max_val = 250.0

    broken_pts: list[tuple[float, float]] = []
    frozen_pts: list[tuple[float, float]] = []
    broken_dots: list[str] = []
    frozen_dots: list[str] = []
    x_ticks: list[str] = []

    cum_broken = 0.0
    for t in range(1, 13):
        turn_total = base_k + (t - 1) * step_k
        cum_broken += turn_total
        cum_frozen = turn_total
        cx = x0 + (t - 1) * dx
        cy_b = y_bot - (cum_broken / max_val) * h
        cy_f = y_bot - (cum_frozen / max_val) * h
        broken_pts.append((cx, cy_b))
        frozen_pts.append((cx, cy_f))
        r_b = 4.8 if t == 12 else 2.8
        r_f = 4.8 if t == 12 else 2.8
        broken_dots.append(
            f'<circle cx="{cx:.1f}" cy="{cy_b:.1f}" r="{r_b}" fill="#9b4019" stroke="#fbf8f2" stroke-width="1.1"/>'
        )
        frozen_dots.append(
            f'<circle cx="{cx:.1f}" cy="{cy_f:.1f}" r="{r_f}" fill="#211a16" stroke="#fbf8f2" stroke-width="1.1"/>'
        )
        x_ticks.append(
            f'<text x="{cx:.1f}" y="229" text-anchor="middle" font-family="\'JetBrains Mono\', monospace" font-size="9.5" fill="#54493f">{t}</text>'
        )

    broken_poly = " ".join(f"{x:.1f},{y:.1f}" for x, y in broken_pts)
    frozen_poly = " ".join(f"{x:.1f},{y:.1f}" for x, y in frozen_pts)
    rework_area = (
        broken_poly
        + " "
        + " ".join(f"{x:.1f},{y:.1f}" for x, y in reversed(frozen_pts))
    )
    end_x, end_y_b = broken_pts[-1]
    _, end_y_f = frozen_pts[-1]

    # Gridlines at 50k, 100k, 150k, 200k, 250k
    grid_lines: list[str] = []
    for val in (50, 100, 150, 200, 250):
        gy = y_bot - (val / max_val) * h
        dash = "" if val == 250 else ' stroke-dasharray="3 3"'
        grid_lines.append(
            f'<line x1="62" y1="{gy:.1f}" x2="486" y2="{gy:.1f}" stroke="#dccfba" stroke-width="1"{dash}/>'
            f'<text x="54" y="{gy + 3.5:.1f}" text-anchor="end" font-family="\'JetBrains Mono\', monospace" font-size="9.5" fill="#54493f">{val}k</text>'
        )

    return f"""
    <div class="visual-card">
      <div class="visual-caption">{cap}</div>
      <svg viewBox="0 0 520 306" class="deck-svg" font-family="'Inter Tight', sans-serif" role="img" aria-label="12-turn cost curve comparing Changed Line 1 at 245k words of rework versus Frozen Top at 37.8k words, an 84.6 percent reduction">
        <rect x="0" y="0" width="520" height="306" rx="6" fill="#fbf8f2" stroke="#dccfba" stroke-width="1"/>
        <text x="62" y="24" font-family="'Fraunces', Georgia, serif" font-size="12.5" font-weight="400" fill="#211a16">Cumulative Words Re-Read Across a 12-Turn Run</text>

        <!-- Grid & Axes -->
        {"".join(grid_lines)}
        <text x="54" y="215.5" text-anchor="end" font-family="'JetBrains Mono', monospace" font-size="9.5" fill="#54493f">0k</text>
        <line x1="62" y1="212" x2="486" y2="212" stroke="#211a16" stroke-width="1.4"/>
        <line x1="62" y1="42" x2="62" y2="212" stroke="#211a16" stroke-width="1.4"/>
        {"".join(x_ticks)}
        <text x="271" y="244" text-anchor="middle" font-size="10" fill="#54493f">Conversation Turn (1 to 12)</text>

        <!-- Shaded Rework Area -->
        <polygon points="{rework_area}" fill="#f4e5dc" opacity="0.78"/>

        <!-- Curves -->
        <polyline fill="none" stroke="#9b4019" stroke-width="2.8" points="{broken_poly}"/>
        <polyline fill="none" stroke="#211a16" stroke-width="2.8" points="{frozen_poly}"/>
        {"".join(broken_dots)}
        {"".join(frozen_dots)}

        <!-- Direct Callout Annotations -->
        <text x="472" y="37" text-anchor="end" font-size="10.8" font-weight="500" fill="#9b4019">Changed Line 1 (245k words of rework)</text>
        <text x="472" y="{end_y_f - 10:.1f}" text-anchor="end" font-size="10.5" font-weight="500" fill="#211a16">Frozen Top: 37.8k (84.6% less work)</text>

        <!-- Vertical Savings Bracket at Turn 12 -->
        <line x1="{end_x:.1f}" y1="{end_y_b + 7:.1f}" x2="{end_x:.1f}" y2="{end_y_f - 7:.1f}" stroke="#9b4019" stroke-width="1.4" stroke-dasharray="3 3"/>
        <rect x="326" y="106" width="146" height="36" rx="4" fill="#fbf8f2" stroke="#9b4019" stroke-width="1.1"/>
        <text x="399" y="121" text-anchor="middle" font-family="'JetBrains Mono', monospace" font-size="9.8" font-weight="500" fill="#9b4019">207.2k wasted words</text>
        <text x="399" y="135" text-anchor="middle" font-size="9.6" fill="#54493f">6.5× more work than frozen</text>

        <!-- Bottom Rule Strip -->
        <rect x="24" y="256" width="472" height="36" rx="4" fill="#f4ede1" stroke="#dccfba"/>
        <text x="260" y="278" text-anchor="middle" font-size="9.8" fill="#54493f"><tspan font-weight="500" fill="#211a16">Permanent Rule:</tspan> Freeze rules at line 1; append clocks &amp; tool outputs at the end.</text>
      </svg>
    </div>
    """


def _svg_async_rl(caption: str | None = None) -> str:
    cap = html.escape(
        caption
        or "Machine Usage & Stability: Waiting on Slow Tasks vs. Overlapping Work"
    )
    return f"""
    <div class="visual-card">
      <div class="visual-caption">{cap}</div>
      <svg viewBox="0 0 520 310" class="deck-svg" font-family="'Inter Tight', sans-serif" role="img" aria-label="Machine usage comparison 29 percent waiting on slow tasks versus over 90 percent overlapping work, plus stability indicator">
        <rect x="0" y="0" width="520" height="310" rx="6" fill="#fbf8f2" stroke="#dccfba" stroke-width="1"/>

        <!-- Machine Usage -->
        <text x="26" y="26" font-family="'Fraunces', Georgia, serif" font-size="12.5" font-weight="400" fill="#211a16">Machine Usage During Multi-Step Training</text>

        <!-- Subtle vertical percentage gridlines (x=26..486, width=460) -->
        <line x1="141" y1="36" x2="141" y2="174" stroke="#ece4d5" stroke-width="1" stroke-dasharray="3 3"/>
        <line x1="256" y1="36" x2="256" y2="174" stroke="#ece4d5" stroke-width="1" stroke-dasharray="3 3"/>
        <line x1="371" y1="36" x2="371" y2="174" stroke="#ece4d5" stroke-width="1" stroke-dasharray="3 3"/>
        <line x1="486" y1="36" x2="486" y2="174" stroke="#dccfba" stroke-width="1"/>

        <!-- Bar 1: Waiting on Slow Tasks (29%) -->
        <text x="26" y="54" font-size="11" font-weight="500" fill="#9b4019">Waiting on Slow Tasks (Wait-for-All)</text>
        <rect x="26" y="62" width="133" height="34" rx="4" fill="#9b4019"/>
        <rect x="163" y="62" width="323" height="34" rx="4" fill="#f4ede1" stroke="#8f7d69" stroke-dasharray="4 3"/>
        <text x="92" y="83" text-anchor="middle" font-family="'JetBrains Mono', monospace" font-size="10.8" font-weight="500" fill="#fbf8f2">29% Active</text>
        <text x="324" y="83" text-anchor="middle" font-size="10.8" fill="#54493f">71% Machines Idle Behind Slowest Task</text>

        <!-- Bar 2: Overlapping Work (>90%) -->
        <text x="26" y="122" font-size="11" font-weight="500" fill="#211a16">Overlapping Work (Bounded Queue)</text>
        <rect x="26" y="130" width="424" height="34" rx="4" fill="#3a2e26"/>
        <rect x="454" y="130" width="32" height="34" rx="4" fill="#ece4d5"/>
        <text x="238" y="151" text-anchor="middle" font-family="'JetBrains Mono', monospace" font-size="10.8" font-weight="500" fill="#fbf8f2">&gt;90% Active Machine Usage (3.1× Throughput)</text>

        <!-- Axis Labels -->
        <text x="26" y="186" font-family="'JetBrains Mono', monospace" font-size="9.2" fill="#54493f">0%</text>
        <text x="141" y="186" text-anchor="middle" font-family="'JetBrains Mono', monospace" font-size="9.2" fill="#54493f">25%</text>
        <text x="256" y="186" text-anchor="middle" font-family="'JetBrains Mono', monospace" font-size="9.2" fill="#54493f">50%</text>
        <text x="371" y="186" text-anchor="middle" font-family="'JetBrains Mono', monospace" font-size="9.2" fill="#54493f">75%</text>
        <text x="486" y="186" text-anchor="end" font-family="'JetBrains Mono', monospace" font-size="9.2" fill="#54493f">100%</text>

        <!-- Stability Indicator -->
        <line x1="26" y1="198" x2="494" y2="198" stroke="#dccfba" stroke-width="1"/>
        <text x="26" y="216" font-family="'Fraunces', Georgia, serif" font-size="11.5" font-weight="400" fill="#211a16">Stability Indicator: How Older Tries Affect Model Updates</text>

        <!-- Left Card: Down-Weighting Old Tries -->
        <rect x="26" y="226" width="224" height="68" rx="6" fill="#f4ede1" stroke="#3a2e26" stroke-width="1.2"/>
        <text x="38" y="244" font-size="10.8" font-weight="500" fill="#211a16">Down-Weighting Old Tries</text>
        <polyline fill="none" stroke="#211a16" stroke-width="2" points="38,278 68,272 98,266 128,261 158,257 188,254 218,252"/>
        <text x="38" y="289" font-size="9.6" fill="#54493f">Cap lag &lt;= 4 + re-weight · Steady climb</text>

        <!-- Right Card: Unchecked Old Tries -->
        <rect x="266" y="226" width="224" height="68" rx="6" fill="#f4e5dc" stroke="#9b4019" stroke-width="1.2"/>
        <text x="278" y="244" font-size="10.8" font-weight="500" fill="#9b4019">Unchecked Old Tries</text>
        <polyline fill="none" stroke="#9b4019" stroke-width="2" points="278,262 308,255 338,274 368,254 398,279 428,264 458,282"/>
        <text x="278" y="289" font-size="9.6" fill="#54493f">Stale tries uncorrected · Updates drift</text>
      </svg>
    </div>
    """


def _svg_four_code_proofs() -> str:
    # Proportional grade segments across width 484 (x=18..502):
    # A1=10% (54px), A2=15% (81px), A3=15% (81px), Research=50% (268px) -> 90% of course deliverables shown
    items = [
        (
            "A1 · 10%",
            "Execution",
            "Execution Loop & Input Study",
            "Shared loop, on-demand manuals, 6k shortening, 4-way chess A/B",
            "#3a2e26",
            "#f4ede1",
        ),
        (
            "A2 · 15%",
            "Grading",
            "Isolated Verification & Cheat Tests",
            "Balanced visual audit, 5 unseen charts, 5 Harbor boxes, cheat tests",
            "#9b4019",
            "#f4ede1",
        ),
        (
            "A3 · 15%",
            "Learning",
            "Exact-ID Async Training Queue",
            "Exact word-piece merging, group baselines (1 vs. 2 & 8), non-blocking queue",
            "#3a2e26",
            "#f4ede1",
        ),
        (
            "Project · 50%",
            "All Layers",
            "Half-Semester Team Research Proof",
            "Original end-to-end system study evaluated on pinned tasks and failure traces",
            "#9b4019",
            "#f4e5dc",
        ),
    ]
    cards: list[str] = []
    y = 76
    for badge, layer, title, desc, accent, bg in items:
        cards.append(
            f'<rect x="18" y="{y}" width="484" height="52" rx="6" fill="{bg}" stroke="#dccfba" stroke-width="1.1"/>'
            f'<rect x="18" y="{y}" width="5" height="52" rx="2" fill="{accent}"/>'
            f'<rect x="32" y="{y + 12}" width="76" height="22" rx="4" fill="{accent}"/>'
            f'<text x="70" y="{y + 26.5}" text-anchor="middle" font-family="\'JetBrains Mono\', monospace" font-size="9" font-weight="500" fill="#fbf8f2">{html.escape(badge)}</text>'
            f'<text x="120" y="{y + 21}" font-family="\'Fraunces\', Georgia, serif" font-size="11.6" font-weight="400" fill="#211a16">{html.escape(title)}</text>'
            f'<rect x="428" y="{y + 10}" width="64" height="17" rx="4" fill="#ece4d5"/>'
            f'<text x="460" y="{y + 21.5}" text-anchor="middle" font-family="\'JetBrains Mono\', monospace" font-size="8.2" font-weight="500" fill="#211a16">{html.escape(layer)}</text>'
            f'<text x="120" y="{y + 39}" font-size="9.0" fill="#54493f">{html.escape(desc)}</text>'
        )
        y += 61

    return f"""
    <div class="visual-card">
      <div class="visual-caption">CMU 11-768 Course Projects: Weight Breakdown and System Coverage</div>
      <svg viewBox="0 0 520 330" class="deck-svg" font-family="'Inter Tight', sans-serif" role="img" aria-label="Four graded course projects in CMU 11-768: A1 10 percent, A2 15 percent, A3 15 percent, and Half-Semester Research 50 percent">
        <rect x="0" y="0" width="520" height="330" rx="6" fill="#fbf8f2" stroke="#dccfba" stroke-width="1"/>
        <text x="18" y="23" font-family="'Fraunces', Georgia, serif" font-size="12" font-weight="400" fill="#211a16">Course Weight Across Four Runnable Code Projects</text>

        <!-- Proportional Grade Bar (x=18..502, total=484px) -->
        <rect x="18" y="34" width="52" height="26" rx="4" fill="#3a2e26"/>
        <text x="44" y="50.5" text-anchor="middle" font-family="'JetBrains Mono', monospace" font-size="8.8" font-weight="500" fill="#fbf8f2">A1 10%</text>

        <rect x="74" y="34" width="80" height="26" rx="4" fill="#54493f"/>
        <text x="114" y="50.5" text-anchor="middle" font-family="'JetBrains Mono', monospace" font-size="8.8" font-weight="500" fill="#fbf8f2">A2 15%</text>

        <rect x="158" y="34" width="80" height="26" rx="4" fill="#8f7d69"/>
        <text x="198" y="50.5" text-anchor="middle" font-family="'JetBrains Mono', monospace" font-size="8.8" font-weight="500" fill="#fbf8f2">A3 15%</text>

        <rect x="242" y="34" width="260" height="26" rx="4" fill="#9b4019"/>
        <text x="372" y="50.5" text-anchor="middle" font-family="'JetBrains Mono', monospace" font-size="9.4" font-weight="500" fill="#fbf8f2">Half-Semester Research Project · 50%</text>

        {"".join(cards)}
      </svg>
    </div>
    """


def _svg_durable_laws_board() -> str:
    columns = [
        (
            "Permanent Rules",
            "#f4ede1",
            "#3a2e26",
            "#211a16",
            "Keep Forever",
            [
                ("Frozen input top", "(84.6% less work)"),
                ("Outside isolation", "beats text rules"),
                ("Exact ID numbers", "over re-split text"),
                ("15% false passes", "cap 64 tries at 60%"),
                ("5-in-a-row runs", "beat 1 lucky win"),
                ("One writer + many", "readers on files"),
            ],
        ),
        (
            "Compounding Systems",
            "#ece4d5",
            "#54493f",
            "#211a16",
            "Invest Deeply",
            [
                ("Overlapping worker", "queue (>90% use)"),
                ("On-demand manual", "catalog (-89.6% size)"),
                ("Visual + structure", "click checks (95%)"),
                ("Verified exact-ID", "training loop"),
                ("Small reviewable", "proof-carrying diffs"),
            ],
        ),
        (
            "Throwaway Patches",
            "#f4e5dc",
            "#9b4019",
            "#9b4019",
            "Delete on Upgrade",
            [
                ("Hand-tuned step", "phrasing scripts"),
                ("Rigid retry loops", "for old text formats"),
                ("Giant turn-1 rules", "(~11% overhead)"),
                ("Polite warnings in", "place of hard walls"),
                ("Prune when newer", "AI models ship"),
            ],
        ),
    ]
    col_x = [14, 181, 348]
    col_w = 158
    svg_parts: list[str] = []

    for idx, (title, bg, bar_color, head_color, pill_text, items) in enumerate(columns):
        cx = col_x[idx]
        svg_parts.append(
            f'<rect x="{cx}" y="36" width="{col_w}" height="280" rx="6" fill="{bg}" stroke="#dccfba" stroke-width="1.1"/>'
            f'<rect x="{cx}" y="36" width="{col_w}" height="4" rx="2" fill="{bar_color}"/>'
            f'<text x="{cx + 10}" y="58" font-family="\'Fraunces\', Georgia, serif" font-size="11.2" font-weight="400" fill="{head_color}">{html.escape(title)}</text>'
            f'<line x1="{cx + 10}" y1="67" x2="{cx + col_w - 10}" y2="67" stroke="#dccfba" stroke-width="1"/>'
        )
        iy = 84
        for l1, l2 in items:
            svg_parts.append(
                f'<circle cx="{cx + 13}" cy="{iy - 3}" r="2.2" fill="{bar_color}"/>'
                f'<text x="{cx + 21}" y="{iy}" font-size="9.4" font-weight="500" fill="#211a16">{html.escape(l1)}</text>'
                f'<text x="{cx + 21}" y="{iy + 12}" font-size="8.9" fill="#54493f">{html.escape(l2)}</text>'
            )
            iy += 31

        # Bottom action pill inside column
        svg_parts.append(
            f'<rect x="{cx + 12}" y="286" width="{col_w - 24}" height="21" rx="4" fill="{bar_color}"/>'
            f'<text x="{cx + col_w / 2:.1f}" y="299.5" text-anchor="middle" font-family="\'JetBrains Mono\', monospace" font-size="8.8" font-weight="500" fill="#fbf8f2">{html.escape(pill_text)}</text>'
        )

    return f"""
    <div class="visual-card">
      <div class="visual-caption">Architecture Filter: Permanent Rules · Systems That Compound · Throwaway Patches</div>
      <svg viewBox="0 0 520 330" class="deck-svg" font-family="'Inter Tight', sans-serif" role="img" aria-label="Architecture filter separating Permanent Rules, Systems That Compound, and Throwaway Patches to delete on model upgrade">
        <rect x="0" y="0" width="520" height="330" rx="6" fill="#fbf8f2" stroke="#dccfba" stroke-width="1"/>
        <text x="16" y="23" font-family="'Fraunces', Georgia, serif" font-size="12" font-weight="400" fill="#211a16">What Survives Every Model Upgrade vs. What to Delete</text>
        {"".join(svg_parts)}
      </svg>
    </div>
    """


def render_slide_visual(slide: dict[str, Any]) -> str:
    num = slide.get("slide_number", 0)
    if num == 14:
        return _svg_four_code_proofs()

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

    # Ordered unique sections -> first slide index (0-based)
    acts: list[tuple[str, int]] = []
    seen_acts: set[str] = set()
    for idx, slide in enumerate(slides):
        act_name = slide.get("act", f"Section {idx + 1}")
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
                    <span class="deep-why-label">The Question That Matters</span>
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
  <title>{deck_title} — {course_code} Conference Deck</title>
  <meta name="description" content="{deck_subtitle}">
  <style>
    {s2s_embedded_font_css()}
{s2s_root_vars_css()}

    :root {{
      --paper: var(--pp);
      --border: var(--ln);
    }}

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
      background: #7f3212;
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
      width: 6.25%;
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
      box-shadow: 0 12px 28px rgba(33, 26, 22, 0.08);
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
      letter-spacing: 0.05em;
      padding: 3px 9px;
      border-radius: 4px;
    }}

    .kicker-text {{
      font-size: 12.5px;
      font-weight: 500;
      color: var(--mut);
      letter-spacing: 0.01em;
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
      grid-template-columns: 1.04fr 0.96fr;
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
      line-height: 1.16;
      margin: 0 0 12px;
      color: var(--ink);
      letter-spacing: -0.015em;
    }}

    .slide-thesis {{
      font-size: 15.5px;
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
      font-size: 14.5px;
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
      font-weight: 400;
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
      border: 1px solid var(--esp);
    }}

    .stat-value {{
      font-family: var(--font-mono);
      font-size: 18px;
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
      background: var(--pp);
      border: 1px solid var(--ln);
      border-radius: 6px;
      padding: 12px 13px;
    }}

    .visual-image-card img {{
      display: block;
      width: 100%;
      height: auto;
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

    .ed-icon {{
      display: inline-block;
      flex-shrink: 0;
      vertical-align: middle;
    }}

    .ladder-flow {{
      display: flex;
      flex-direction: column;
      gap: 0;
    }}

    .flow-arrow {{
      display: flex;
      justify-content: center;
      align-items: center;
      height: 15px;
      margin: 1px 0;
    }}

    .ladder-rung {{
      display: flex;
      gap: 10px;
      align-items: flex-start;
      background: var(--cream);
      border: 1px solid var(--border);
      border-radius: 8px;
      padding: 7px 10px;
    }}

    .ladder-root {{
      background: var(--rust-soft);
      border: 1.5px solid var(--rust);
    }}

    .rung-num {{
      font-family: var(--font-mono);
      font-size: 10.5px;
      font-weight: 700;
      background: var(--espresso);
      color: var(--cream);
      padding: 2px 7px;
      border-radius: 4px;
      flex-shrink: 0;
      margin-top: 1px;
    }}

    .rung-root-badge {{
      display: inline-flex;
      align-items: center;
      gap: 5px;
      font-family: var(--font-mono);
      font-size: 10.5px;
      font-weight: 700;
      background: var(--rust);
      color: var(--pp);
      padding: 3px 8px;
      border-radius: 5px;
      flex-shrink: 0;
      margin-top: 1px;
    }}

    .ladder-rung strong {{
      display: block;
      font-size: 12px;
      color: var(--espresso);
      margin-bottom: 1px;
    }}

    .ladder-root strong {{
      color: var(--rust);
    }}

    .ladder-rung p {{
      margin: 0;
      font-size: 11px;
      line-height: 1.35;
      color: var(--espresso-muted);
    }}

    .mini-grid-2 {{
      display: grid;
      grid-template-columns: repeat(2, minmax(0, 1fr));
      gap: 9px;
    }}

    .mini-grid-3 {{
      display: grid;
      grid-template-columns: repeat(3, minmax(0, 1fr));
      gap: 8px;
    }}

    .mini-card {{
      background: var(--cream);
      border: 1px solid var(--border);
      border-radius: 8px;
      padding: 8px 9px;
    }}

    .mini-top {{
      display: flex;
      justify-content: space-between;
      align-items: center;
      gap: 4px;
      margin-bottom: 4px;
    }}

    .mini-title-wrap {{
      display: inline-flex;
      align-items: center;
      gap: 5px;
    }}

    .mini-top strong {{
      font-size: 10.8px;
      color: var(--espresso);
    }}

    .mini-plane {{
      font-family: var(--font-mono);
      font-size: 9.2px;
      font-weight: 700;
      color: var(--rust);
      background: var(--rust-soft);
      padding: 1px 5px;
      border-radius: 4px;
      white-space: nowrap;
    }}

    .mini-card p {{
      margin: 0;
      font-size: 10.8px;
      line-height: 1.35;
      color: var(--espresso-muted);
    }}

    .limit-card {{
      background: var(--cream);
      border: 1px solid var(--border);
      border-top: 3px solid var(--rust);
      border-radius: 8px;
      padding: 9px 10px;
    }}

    .limit-card-head {{
      display: flex;
      align-items: center;
      gap: 8px;
      margin-bottom: 5px;
    }}

    .limit-icon-wrap {{
      display: inline-flex;
      align-items: center;
      justify-content: center;
      width: 28px;
      height: 28px;
      border-radius: 6px;
      background: var(--rust-soft);
      flex-shrink: 0;
    }}

    .limit-title {{
      font-family: var(--font-serif);
      font-size: 13px;
      font-weight: 700;
      color: var(--espresso);
    }}

    .limit-card p {{
      margin: 0;
      font-size: 11px;
      line-height: 1.38;
      color: var(--espresso-muted);
    }}

    .laws-board-3col {{
      display: grid;
      grid-template-columns: repeat(3, minmax(0, 1fr));
      gap: 9px;
    }}

    .law-col {{
      border-radius: 8px;
      padding: 10px;
      border: 1px solid var(--border);
      display: flex;
      flex-direction: column;
    }}

    .law-col-durable {{
      background: var(--cream);
      border-top: 3px solid var(--espresso);
    }}

    .law-col-compound {{
      background: var(--cream-deep);
      border-top: 3px solid var(--espresso-muted);
    }}

    .law-col-prune {{
      background: var(--rust-soft);
      border-top: 3px solid var(--rust);
    }}

    .law-col-head {{
      display: flex;
      align-items: center;
      gap: 6px;
      font-family: var(--font-serif);
      font-size: 12.5px;
      font-weight: 700;
      color: var(--espresso);
      margin-bottom: 7px;
      padding-bottom: 5px;
      border-bottom: 1px solid rgba(42, 33, 28, 0.12);
    }}

    .law-col-prune .law-col-head {{
      color: var(--rust);
    }}

    .law-col-list {{
      margin: 0;
      padding-left: 14px;
      display: flex;
      flex-direction: column;
      gap: 5px;
    }}

    .law-col-list li {{
      font-size: 11px;
      line-height: 1.36;
      color: var(--espresso-muted);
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
      font-size: 11.5px;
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

    @media (max-width: 980px) {{
      .slide-body {{
        grid-template-columns: 1fr;
      }}
      .slide {{
        aspect-ratio: auto;
        padding: 20px;
        min-height: auto;
      }}
      .mini-grid-3, .laws-board-3col {{
        grid-template-columns: repeat(2, minmax(0, 1fr));
      }}
    }}

    @media (max-width: 640px) {{
      .mini-grid-2, .mini-grid-3, .laws-board-3col {{
        grid-template-columns: 1fr;
      }}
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
      box-shadow: -14px 0 36px rgba(33, 26, 22, 0.24);
      padding: 20px 22px 24px;
      overflow-y: auto;
      flex-direction: column;
      gap: 14px;
    }}

    body.show-glossary .glossary-backdrop {{
      display: block;
    }}

    body.show-glossary .glossary-drawer {{
      display: flex;
    }}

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
        outline: none !important;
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
      .slide-title {{
        font-size: 22px;
      }}
      .slide-thesis {{
        font-size: 13.5px;
      }}
      .slide-bullets li {{
        font-size: 12.8px;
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

    <nav class="act-nav" aria-label="Section navigation">
      {act_buttons_html}
    </nav>

    <div class="controls-group">
      <button type="button" class="ctrl-btn" id="btn-prev" aria-label="Previous slide">&larr; Prev</button>
      <span class="counter-pill" id="slide-counter">01 / {total:02d}</span>
      <button type="button" class="ctrl-btn" id="btn-next" aria-label="Next slide">Next &rarr;</button>
      <button type="button" class="ctrl-btn" id="btn-notes" aria-pressed="false">Notes (N)</button>
      <button type="button" class="ctrl-btn" id="btn-glossary" aria-pressed="false" aria-controls="glossary-drawer">Glossary (G)</button>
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

  <div class="glossary-backdrop" id="glossary-backdrop" aria-hidden="true"></div>
  <aside class="glossary-drawer" id="glossary-drawer" role="dialog" aria-modal="true" aria-labelledby="glossary-drawer-title" aria-hidden="true">
    <div class="glossary-drawer-head">
      <div>
        <div class="glossary-drawer-kicker">No AI Background Needed</div>
        <h2 class="glossary-drawer-title" id="glossary-drawer-title">Key Terms in Plain English</h2>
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
    <span class="kbd-pill">Offline-ready standalone export &middot; Print renders 1 widescreen slide per landscape page</span>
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


def _inject_whitepaper_charts(body_html: str) -> str:
    """Embed 3 flagship inline SVG charts directly inside the standalone Whitepaper HTML."""
    fig1 = (
        '<figure class="wp-figure wp-chart-figure">'
        + _svg_pass_k_divergence(
            "Figure 1 · Reliability Collapse: Lucky Wins vs. Every Step in a Row & Consistent 60% Crossover"
        )
        + "<figcaption>Figure 1: Independent step errors multiply across chained steps, turning a 99.8% demo into a 16.8% five-step run.</figcaption>"
        + "</figure>\n"
    )
    fig2 = (
        '<figure class="wp-figure wp-chart-figure">'
        + _svg_kv_cache(
            "Figure 2 · Prompt Rework Savings: Changed Line 1 (245k words) vs. Frozen Top (37.8k words)"
        )
        + "<figcaption>Figure 2: Freezing fixed rules at line 1 cuts 12-turn prompt rework by 84.6% (6.5× less work).</figcaption>"
        + "</figure>\n"
    )
    fig3 = (
        '<figure class="wp-figure wp-chart-figure">'
        + _svg_async_rl(
            "Figure 3 · Machine Usage & Stability: Waiting on Slow Tasks (29%) vs. Overlapping Work (>90%)"
        )
        + "<figcaption>Figure 3: Overlapping practice runs with a bounded queue lifts machine usage past 90% while down-weighting old tries preserves stability.</figcaption>"
        + "</figure>\n"
    )

    out = body_html

    # 1. Reliability Collapse Chart at end of opening section (before Why Agents Break heading)
    out, n1 = re.subn(
        r'(<hr class="section-rule">\s*<h2\b[^>]*>\s*(?:Why Agents Break|2\.))',
        fig1 + r"\1",
        out,
        count=1,
    )
    if n1 == 0:
        out, _ = re.subn(
            r"(<h2\b[^>]*>\s*(?:Why Agents Break|2\.))",
            fig1 + r"\1",
            out,
            count=1,
        )

    # 2. Rework Savings Chart at end of Safe Execution (before Honest Grading / Part 2 heading)
    out, _ = re.subn(
        r"(<h3\b[^>]*>\s*(?:Honest Grading|(?:Part|Plane)\s*2\b))",
        fig2 + r"\1",
        out,
        count=1,
    )

    # 3. Machine Usage Chart at end of Learning From Runs (before Keeping Humans in Charge / Part 4 heading)
    out, _ = re.subn(
        r"(<h3\b[^>]*>\s*(?:Keeping Humans in Charge|(?:Part|Plane)\s*4\b))",
        fig3 + r"\1",
        out,
        count=1,
    )

    return out


def _enhance_whitepaper_start_here(body_html: str) -> str:
    """Wrap the Start Here section in a Sense-to-Silicon card and render Key Terms as a 2-column grid."""
    glossary_cards = "".join(
        f'<div class="wp-glossary-item">'
        f'<dt class="wp-glossary-term">{html.escape(term)}</dt>'
        f'<dd class="wp-glossary-def">{html.escape(defn)}</dd>'
        f"</div>"
        for term, defn in PLAIN_ENGLISH_GLOSSARY
    )
    glossary_grid_html = f'<dl class="wp-glossary-grid">{glossary_cards}</dl>'

    pattern = re.compile(
        r'(<h2 id="start-here-[^"]*"[^>]*>.*?</h2>\s*<ol class="wp-ol">.*?</ol>)'
        r'(\s*(<h3 id="(?:key-terms-in-plain-english[^"]*|8-term-plain-english-glossary[^"]*)"[^>]*>.*?</h3>)\s*<ul class="wp-ul">.*?</ul>)?',
        re.DOTALL,
    )

    def _repl(match: re.Match[str]) -> str:
        intro_part = match.group(1)
        h3_part = match.group(3)
        if h3_part:
            h3_rendered = re.sub(
                r'class="wp-h3"',
                'class="wp-h3 start-here-glossary-title"',
                h3_part,
                count=1,
            )
        else:
            h3_rendered = '<h3 id="key-terms-in-plain-english" class="wp-h3 start-here-glossary-title">Key Terms in Plain English: Eight Core Concepts Without AI Jargon</h3>'
        return (
            '<section class="start-here-card" aria-label="Start Here: How AI Agents Work">\n'
            '<div class="start-here-kicker">No AI Background Needed</div>\n'
            f"{intro_part}\n"
            f"{h3_rendered}\n"
            f"{glossary_grid_html}\n"
            "</section>"
        )

    out, count = pattern.subn(_repl, body_html, count=1)
    return out if count else body_html


def build_whitepaper_html(md_text: str, curriculum: dict[str, Any]) -> str:
    body_html, toc, doc_title = parse_markdown_to_html(md_text)
    body_html = _enhance_whitepaper_start_here(body_html)
    body_html = _inject_whitepaper_charts(body_html)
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
    {s2s_embedded_font_css()}
{s2s_root_vars_css()}

    :root {{
      --paper: var(--pp);
      --border: var(--ln);
    }}

    * {{ box-sizing: border-box; }}

    html {{
      scroll-behavior: smooth;
    }}

    body {{
      margin: 0;
      padding: 0;
      background: var(--pg);
      color: var(--ink);
      font-family: var(--font-sans);
      line-height: 1.65;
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
      border: 1px solid rgba(251, 248, 242, 0.25);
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

    .top-btn:hover {{
      background: rgba(251, 248, 242, 0.18);
    }}

    .top-btn-primary {{
      background: var(--rust);
      border-color: var(--rust);
      color: var(--pp);
    }}

    .top-btn-primary:hover {{
      background: #7f3212;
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
      color: var(--mut);
      font-size: 12.5px;
      line-height: 1.35;
      padding: 3px 6px;
      border-radius: 4px;
      border-left: 2px solid transparent;
    }}

    .toc-lvl-2 a {{
      font-weight: 500;
      color: var(--ink);
    }}

    .toc-lvl-3 a {{
      padding-left: 14px;
      font-size: 12px;
    }}

    .toc-list a:hover,
    .toc-list a.is-active {{
      background: var(--pp);
      color: var(--rust);
      border-left-color: var(--rust);
    }}

    .wp-article {{
      background: var(--pp);
      border: 1px solid var(--ln);
      border-radius: 6px;
      padding: 40px 48px 52px;
      box-shadow: 0 10px 28px rgba(33, 26, 22, 0.06);
    }}

    .wp-masthead {{
      border-bottom: 2px solid var(--esp);
      padding-bottom: 22px;
      margin-bottom: 26px;
    }}

    .masthead-kicker {{
      font-family: var(--font-mono);
      font-size: 11.5px;
      font-weight: 500;
      text-transform: uppercase;
      letter-spacing: 0.06em;
      color: var(--rust);
      margin-bottom: 10px;
    }}

    .masthead-title {{
      font-family: var(--font-serif);
      font-weight: 400;
      font-size: 33px;
      line-height: 1.18;
      margin: 0 0 14px;
      color: var(--ink);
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
      font-size: 24px;
      line-height: 1.25;
      margin: 34px 0 14px;
      padding-bottom: 6px;
      border-bottom: 1px solid var(--ln);
      color: var(--ink);
      scroll-margin-top: 72px;
    }}

    .wp-h3 {{
      font-family: var(--font-serif);
      font-weight: 400;
      font-size: 18.5px;
      line-height: 1.3;
      margin: 26px 0 10px;
      color: var(--rust);
      scroll-margin-top: 72px;
    }}

    .wp-h4 {{
      font-size: 15.5px;
      font-weight: 500;
      margin: 18px 0 8px;
      color: var(--ink);
    }}

    .wp-p {{
      margin: 0 0 14px;
      font-size: 15.5px;
      color: var(--ink);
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
      color: var(--mut);
    }}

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

    .code-block code {{
      background: transparent;
      color: inherit;
      padding: 0;
      font-size: 13px;
    }}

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

    .wp-quote p {{
      margin: 0;
    }}

    .section-rule {{
      border: none;
      border-top: 1px solid var(--ln);
      margin: 28px 0;
    }}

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
      border-bottom: 1.5px solid var(--ln);
    }}

    .wp-table td {{
      padding: 9px 12px;
      border-bottom: 1px solid var(--sd);
      vertical-align: top;
    }}

    .wp-table tbody tr:nth-child(even) {{
      background: var(--pg);
    }}

    .wp-figure {{
      margin: 20px 0 24px;
      padding: 12px;
      background: var(--pg);
      border: 1px solid var(--ln);
      border-radius: 6px;
    }}

    .wp-figure img {{
      display: block;
      width: 100%;
      height: auto;
      border-radius: 4px;
    }}

    .wp-figure figcaption {{
      margin-top: 8px;
      font-family: var(--font-mono);
      font-size: 11.5px;
      color: var(--mut);
      text-align: center;
    }}

    .wp-chart-figure {{
      padding: 14px 16px;
      background: var(--pg);
      border: 1px solid var(--ln);
      border-top: 3px solid var(--rust);
      border-radius: 6px;
    }}

    .wp-chart-figure .visual-card {{
      background: var(--pp);
      border: 1px solid var(--ln);
      border-radius: 6px;
      padding: 12px 14px;
    }}

    .wp-chart-figure .visual-caption {{
      font-family: var(--font-mono);
      font-size: 11px;
      font-weight: 500;
      color: var(--ink);
      margin: 0 0 8px;
    }}

    .deck-svg {{
      display: block;
      width: 100%;
      height: auto;
    }}

    .start-here-card {{
      margin: 22px 0 28px;
      padding: 22px 24px 24px;
      background: var(--pg);
      border: 1px solid var(--ln);
      border-top: 3px solid var(--rust);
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
      margin-bottom: 12px;
      padding-bottom: 8px;
    }}

    .start-here-card .wp-ol {{
      margin-bottom: 18px;
    }}

    .start-here-glossary-title {{
      margin-top: 16px;
      margin-bottom: 12px;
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
      font-size: 12px;
      color: var(--mut);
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
      .wp-glossary-grid {{
        grid-template-columns: 1fr;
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
        <div class="masthead-kicker">{course_code} · {course_title} ({term}) · Technical Whitepaper</div>
        <h1 class="masthead-title">{html.escape(doc_title)}</h1>
        <div class="masthead-meta">
          <span><strong>Course Instructors:</strong> {instructors}</span>
          <span><strong>Source Bundle SHA-256:</strong> <code>{bundle_sha}…</code></span>
          <span><strong>Mode:</strong> Offline-Ready &amp; Print-Friendly</span>
        </div>
      </header>

      {body_html}

      <footer class="wp-footer">
        <span>{course_code}: {course_title} ({term}) · Technical Whitepaper</span>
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
