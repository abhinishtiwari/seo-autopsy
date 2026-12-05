"""Visual Screenshot Annotator: Overlays extracted SEO keywords, density, placement & schema badges above real page captures."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from .models import PageAutopsy


def _load_font(size: int, bold: bool = False) -> Any:
    from PIL import ImageFont  # type: ignore

    candidates = (
        [
            "C:/Windows/Fonts/segoeuib.ttf",
            "C:/Windows/Fonts/arialbd.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        ]
        if bold
        else [
            "C:/Windows/Fonts/segoeui.ttf",
            "C:/Windows/Fonts/arial.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        ]
    )
    for path in candidates:
        if Path(path).is_file():
            try:
                return ImageFont.truetype(path, size)
            except Exception:
                continue
    return ImageFont.load_default()


def _trunc(text: str, max_len: int) -> str:
    clean = " ".join((text or "").split())
    if len(clean) <= max_len:
        return clean
    return clean[: max_len - 1] + "…"


def annotate_screenshot(
    raw_png_path: str,
    autopsy: PageAutopsy,
    output_png_path: str,
) -> str:
    """Composes a high-contrast SEO audit banner above the real live screenshot without covering page content."""
    try:
        from PIL import Image, ImageDraw  # type: ignore
    except ImportError:
        return ""

    raw_file = Path(raw_png_path)
    if not raw_file.is_file():
        return ""

    out_file = Path(output_png_path)
    out_file.parent.mkdir(parents=True, exist_ok=True)

    with Image.open(raw_file) as img_raw:
        shot = img_raw.convert("RGB")

    # Normalize width to 1280 for sharp, compact DOCX/Markdown display
    target_w = 1280
    if shot.width != target_w and shot.width > 0:
        ratio = target_w / shot.width
        shot = shot.resize((target_w, max(400, int(shot.height * ratio))), Image.Resampling.LANCZOS)

    banner_h = 225
    footer_h = 34
    border_pad = 6
    canvas_w = target_w + (border_pad * 2)
    canvas_h = banner_h + shot.height + footer_h + border_pad

    canvas = Image.new("RGB", (canvas_w, canvas_h), (11, 15, 23))
    draw = ImageDraw.Draw(canvas)

    font_title = _load_font(22, bold=True)
    font_bold = _load_font(16, bold=True)
    font_reg = _load_font(15, bold=False)
    font_small = _load_font(13, bold=False)

    # Banner background
    draw.rectangle([(0, 0), (canvas_w, banner_h)], fill=(15, 23, 42))
    draw.line([(0, banner_h - 2), (canvas_w, banner_h - 2)], fill=(79, 140, 255), width=3)

    # Line 1: Domain + Scores + Strategy Pill
    score_color = (34, 197, 94) if autopsy.overall_score >= 75 else ((245, 158, 11) if autopsy.overall_score >= 50 else (239, 68, 68))
    draw.text((22, 14), _trunc(autopsy.target, 62), fill=(248, 250, 252), font=font_title)

    pill_text = f"SEO: {autopsy.overall_score}/100  |  GEO: {autopsy.geo.geo_score}/100  |  {autopsy.ads.traffic_strategy}"
    draw.rounded_rectangle([(canvas_w - 505, 12), (canvas_w - 20, 44)], radius=8, fill=(30, 41, 59), outline=score_color, width=2)
    draw.text((canvas_w - 492, 18), pill_text, fill=score_color, font=font_bold)

    # Line 2: Exact <title>
    t_label = f"<title> ({autopsy.title.char_count}ch, {autopsy.title.status}): "
    draw.text((22, 54), t_label, fill=(148, 163, 184), font=font_bold)
    draw.text((275, 55), _trunc(autopsy.title.value or "[MISSING]", 92), fill=(226, 232, 240), font=font_reg)

    # Line 3: Exact <h1> + H2 count
    h1_val = autopsy.headings.h1_texts[0] if autopsy.headings.h1_texts else "[MISSING]"
    h1_label = f"<h1> ({autopsy.headings.h1_primary_chars}ch, H2s={autopsy.headings.h2_count}): "
    draw.text((22, 84), h1_label, fill=(148, 163, 184), font=font_bold)
    draw.text((275, 85), _trunc(h1_val, 92), fill=(226, 232, 240), font=font_reg)

    # Line 4: Top Extracted Keywords + Density + Placement Tags
    kw_chunks: list[str] = []
    for k in autopsy.top_keywords[:4]:
        zones: list[str] = []
        if k.in_title:
            zones.append("T")
        if k.in_h1:
            zones.append("H1")
        if k.in_meta_desc:
            zones.append("D")
        if k.in_h2:
            zones.append("H2")
        if k.in_first_100_words:
            zones.append("100w")
        zone_str = "/".join(zones) if zones else "Body"
        kw_chunks.append(f"{k.keyword} ({k.density_pct}% [{zone_str}])")

    kw_line = "  |  ".join(kw_chunks) if kw_chunks else "No dense body keywords extracted"
    draw.text((22, 116), "TOP KEYWORDS & PLACEMENT:", fill=(96, 165, 250), font=font_bold)
    draw.text((275, 116), _trunc(kw_line, 98), fill=(134, 239, 172), font=font_reg)

    # Line 5: Schema + Technical Crawl + UI Stats
    schemas = ", ".join(autopsy.schema.schema_types[:4]) if autopsy.schema.schema_types else "None"
    tech_line = (
        f"Schema: {schemas}   |   Words: {autopsy.ui.word_count}   |   "
        f"Int Links: {autopsy.ui.internal_links}   |   "
        f"robots.txt: {'Yes' if autopsy.has_robots_txt else 'No'}   |   "
        f"sitemap: {'Yes' if autopsy.has_sitemap_xml else 'No'}   |   "
        f"llms.txt: {'Yes' if autopsy.geo.has_llms_txt else 'No'}"
    )
    draw.text((22, 148), "SCHEMA & CRAWL LOGIC:", fill=(96, 165, 250), font=font_bold)
    draw.text((275, 148), _trunc(tech_line, 102), fill=(226, 232, 240), font=font_reg)

    # Line 6: Primary SEO Takeaway
    takeaway = autopsy.seo_logic.title_formula
    draw.text((22, 180), "SEO MECHANISM:", fill=(250, 204, 21), font=font_bold)
    draw.text((275, 180), _trunc(takeaway, 102), fill=(254, 240, 138), font=font_reg)

    # Paste live webpage capture cleanly below banner
    canvas.paste(shot, (border_pad, banner_h))

    # Footer strip
    footer_y = banner_h + shot.height
    draw.rectangle([(0, footer_y), (canvas_w, canvas_h)], fill=(15, 23, 42))
    draw.text(
        (22, footer_y + 8),
        "SEO Autopsy Visual Proof — Real Live Page Capture + Extracted Keywords, Density % & Schema Logic (Zero Paid APIs)",
        fill=(148, 163, 184),
        font=font_small,
    )

    canvas.save(out_file, format="PNG", optimize=True)
    return str(out_file)
