"""Primary DOC Report Engine: Generates executive Word (.docx) + Markdown (.md) visual SEO dossiers."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from .models import AutopsyReport, PageAutopsy


def _yn(val: bool) -> str:
    return "YES" if val else "-"


def _render_company_entries(report: AutopsyReport) -> list[tuple[str, PageAutopsy]]:
    entries: list[tuple[str, PageAutopsy]] = []
    if report.target_autopsy is not None:
        entries.append(("YOUR SITE", report.target_autopsy))
    for comp in report.competitor_autopsies:
        entries.append(("LIVE BENCHMARK / COMPETITOR", comp))
    return entries


def render_docx_report(report: AutopsyReport, output_docx: str) -> str:
    """Generates a cleanly styled Word (.docx) document with annotated screenshots, keyword density tables, and SEO logic."""
    from docx import Document  # type: ignore
    from docx.shared import Inches, Pt, RGBColor  # type: ignore

    out_file = Path(output_docx).expanduser().resolve()
    out_file.parent.mkdir(parents=True, exist_ok=True)

    doc = Document()

    # Clean compact margins for wider data tables & screenshots
    for section in doc.sections:
        section.top_margin = Inches(0.65)
        section.bottom_margin = Inches(0.65)
        section.left_margin = Inches(0.65)
        section.right_margin = Inches(0.65)

    style_normal = doc.styles["Normal"]
    style_normal.font.name = "Segoe UI"
    style_normal.font.size = Pt(10)

    # Cover / Header Banner
    title_p = doc.add_heading("SEO Autopsy — Visual Reverse-Engineering Document", level=0)
    if title_p.runs:
        title_p.runs[0].font.color.rgb = RGBColor(0x1E, 0x3A, 0x8A)

    meta_p = doc.add_paragraph()
    meta_p.add_run(f"Mode: {report.mode}   |   ").bold = True
    meta_p.add_run(f"Generated: {report.generated_at}   |   100% Local Zero-API Engine\n")
    meta_p.add_run(f"Benchmark Scope: {report.benchmark_label}")

    # 1. Executive Summary Table
    doc.add_heading("1. Executive Benchmark Summary", level=1)
    summary = report.benchmark_summary
    exec_rows = [
        ("Target / Benchmark Avg Score", f"{report.target_autopsy.overall_score if report.target_autopsy else summary.get('avg_score', 89)} / 100 (Benchmark Avg: {summary.get('avg_score', 89)}/100)"),
        ("Optimal Title & Meta Description", f"Title: {summary.get('title_chars_median', 54)}ch median (ideal 50-60ch) | Meta Desc: {summary.get('meta_desc_chars_median', 153)}ch median (ideal 145-160ch)"),
        ("JSON-LD & OpenGraph Adoption", f"Schema: {summary.get('schema_adoption_pct', 100)}% | OpenGraph: {summary.get('og_adoption_pct', 100)}% | Sitemap: {summary.get('sitemap_pct', 97)}%"),
        ("Paid Ads vs Pure Organic SEO", f"Pure Organic SEO: {summary.get('pure_organic_pct', 46)}% | Paid Ads (Meta/Google) + SEO: {summary.get('paid_ads_plus_seo_pct', 54)}%"),
        ("Top Schemas Observed", ", ".join(summary.get("top_schema_types", ["Organization", "FAQPage", "BreadcrumbList"])[:6])),
    ]
    _add_kv_table(doc, exec_rows)

    # 2. Per-Company Visual SEO Autopsy Dossiers
    entries = _render_company_entries(report)
    if entries:
        doc.add_heading("2. Per-Company Live SEO Autopsy, Keywords & Screenshots", level=1)
        for idx, (role, page) in enumerate(entries):
            if idx > 0:
                doc.add_page_break()

            doc.add_heading(f"{role}: {page.target}", level=2)
            status_line = (
                f"Status: {page.fetch_status} (HTTP {page.http_status})  |  "
                f"SEO Score: {page.overall_score}/100  |  GEO Score: {page.geo.geo_score}/100  |  "
                f"Strategy: {page.ads.traffic_strategy}"
            )
            doc.add_paragraph(status_line)

            if page.fetch_status != "ok":
                note_txt = "; ".join(page.notes) if page.notes else "Could not inspect page body."
                doc.add_paragraph(f"Note: {note_txt}")
                continue

            # Embed annotated screenshot first so visual evidence leads every company section
            shot_path = page.annotated_screenshot_path or page.raw_screenshot_path
            if shot_path and Path(shot_path).is_file():
                doc.add_heading("Live Annotated Front-Page Screenshot", level=3)
                doc.add_picture(shot_path, width=Inches(6.8))
            else:
                doc.add_paragraph("Screenshot: Run with --screenshots (Chrome/Edge or Playwright) to embed live capture.")

            # Exact Scraped SEO Tags & Technical Table
            doc.add_heading("Exact Extracted SEO Tags & Technical Signals", level=3)
            tag_rows = [
                ("<title> Tag", f"{page.title.value or '[Missing]'} ({page.title.char_count} chars — {page.title.status})"),
                ("<meta description>", f"{page.meta_description.value or '[Missing]'} ({page.meta_description.char_count} chars — {page.meta_description.status})"),
                ("<h1> Headline", f"{page.headings.h1_texts[0] if page.headings.h1_texts else '[Missing]'} ({page.headings.h1_primary_chars} chars, total H1={page.headings.h1_count})"),
                ("<h2> Topic Sections", f"{page.headings.h2_count} H2s | Top topics: {', '.join(page.headings.h2_topics[:6]) or 'None'}"),
                ("JSON-LD Schemas", ", ".join(page.schema.schema_types) or "None"),
                ("Technical Crawl & Links", f"Canonical: {page.canonical_url or 'Missing'} | Internal Links: {page.ui.internal_links} | External: {page.ui.external_links} | Words: {page.ui.word_count}"),
                ("Robots, Sitemap & GEO", f"robots.txt: {_yn(page.has_robots_txt)} | sitemap.xml: {_yn(page.has_sitemap_xml)} ({page.sitemap_url_estimate}) | /llms.txt: {_yn(page.geo.has_llms_txt)} | GPTBot: {_yn(page.geo.allows_gptbot)}"),
                ("UI, Images & CTAs", f"Images: {page.ui.total_images} (missing alt: {page.ui.images_missing_alt}) | WebP/AVIF: {page.ui.modern_image_ratio}% | CTAs: {', '.join(page.ui.cta_samples[:4]) or 'None'}"),
            ]
            _add_kv_table(doc, tag_rows)

            # Exact Keyword Density & Placement Matrix
            doc.add_heading("Extracted SEO Keywords, Density % & Exact Placement", level=3)
            if page.top_keywords:
                _add_keyword_table(doc, page.top_keywords[:8], header_label="Keyword")
            if page.top_phrases:
                doc.add_heading("Top Two-Word SEO Keyphrases", level=3)
                _add_keyword_table(doc, page.top_phrases[:5], header_label="2-Word Phrase")

            # SEO Logic & How to Apply It
            doc.add_heading("Exact SEO Logic & How You Apply It", level=3)
            logic = page.seo_logic
            doc.add_paragraph(f"Primary Keyword Detected: {logic.primary_keyword or 'N/A'} (Placement Score: {logic.keyword_placement_score}/100)")
            doc.add_paragraph(f"Title Formula: {logic.title_formula}")
            doc.add_paragraph(f"Heading & Content Logic: {logic.heading_logic}")
            doc.add_paragraph(f"Schema Logic: {logic.schema_logic}")
            doc.add_paragraph(f"Crawl & Internal Link Logic: {logic.crawl_and_internal_link_logic}")
            for tip in logic.how_to_apply:
                doc.add_paragraph(tip, style="List Bullet")

    # 3. Prioritized Gap Action Plan
    doc.add_page_break()
    doc.add_heading("3. Prioritized Gap Action Plan (How to Outrank Competitors)", level=1)
    gap_tbl = doc.add_table(rows=1, cols=4)
    gap_tbl.style = "Table Grid"
    hdr = gap_tbl.rows[0].cells
    hdr[0].text = "Priority"
    hdr[1].text = "Category & Gap"
    hdr[2].text = "Current vs Benchmark"
    hdr[3].text = "Exact Action to Apply"
    for g in report.gaps:
        row = gap_tbl.add_row().cells
        row[0].text = g.priority
        row[1].text = f"[{g.category}] {g.title}"
        row[2].text = f"Current: {g.current_state}\nBenchmark: {g.benchmark_standard}"
        row[3].text = g.exact_action

    # 4. Copy-Paste Implementation Blueprint
    doc.add_heading("4. Ready-to-Paste Implementation Code", level=1)
    doc.add_heading("Recommended <head> Meta & OpenGraph Tags", level=2)
    p_head = doc.add_paragraph(report.ready_to_paste_head_html)
    if p_head.runs:
        p_head.runs[0].font.name = "Consolas"
        p_head.runs[0].font.size = Pt(8.5)

    doc.add_heading("Recommended JSON-LD Schema", level=2)
    p_schema = doc.add_paragraph(report.ready_to_paste_json_ld)
    if p_schema.runs:
        p_schema.runs[0].font.name = "Consolas"
        p_schema.runs[0].font.size = Pt(8.5)

    # 5. Universal Top 50 / Top 100 Reference Index (if universal mode)
    domains = summary.get("benchmark_domains") or []
    if domains:
        top_n = summary.get("top_n", len(domains))
        doc.add_page_break()
        doc.add_heading(f"5. Universal Global Top {top_n} Reference Index (Global, US, India + SEO-First Growth)", level=1)
        doc.add_paragraph(
            f"Includes {summary.get('brand_giants_count', 0)} Brand Authority Giants and "
            f"{summary.get('seo_first_count', 0)} SEO-First Growth winners across Global, US, and India."
        )
        idx_tbl = doc.add_table(rows=1, cols=6)
        idx_tbl.style = "Table Grid"
        ih = idx_tbl.rows[0].cells
        ih[0].text = "#"
        ih[1].text = "Domain (Region)"
        ih[2].text = "Driver"
        ih[3].text = "Title / Desc / H1 Pattern"
        ih[4].text = "JSON-LD Schemas"
        ih[5].text = "Why It Ranks (SEO Moat)"
        for d in domains:
            r = idx_tbl.add_row().cells
            r[0].text = str(d.get("rank", ""))
            r[1].text = f"{d.get('domain', '')}\n({d.get('region', '')} · {d.get('category', '')})"
            r[2].text = str(d.get("ranking_driver", ""))
            r[3].text = f"Title: {d.get('title_chars', 0)}ch | Desc: {d.get('meta_desc_chars', 0)}ch\nH1: {d.get('h1_pattern', '')}"
            r[4].text = ", ".join(d.get("schema_types", []))
            r[5].text = f"{d.get('seo_moat', '')} [{d.get('strategy', '')}]"

    doc.save(str(out_file))
    return str(out_file)


def render_markdown_doc(
    report: AutopsyReport,
    output_md: str,
    image_path_override: dict[str, str] | None = None,
) -> str:
    """Renders a visual Markdown (.md) dossier with embedded annotated screenshots, keyword density tables, and SEO logic."""
    out_file = Path(output_md).expanduser().resolve()
    out_file.parent.mkdir(parents=True, exist_ok=True)

    summary = report.benchmark_summary
    lines: list[str] = [
        "# SEO Autopsy — Visual Reverse-Engineering Dossier",
        "",
        f"> **Mode:** `{report.mode}` | **Benchmark:** {report.benchmark_label} | **Generated:** {report.generated_at} | **100% Local Zero-API Engine**",
        "",
        "## 1. Executive Summary",
        "",
        f"- **SEO Score / Benchmark Avg:** `{report.target_autopsy.overall_score if report.target_autopsy else summary.get('avg_score', 89)} / 100` (Benchmark Avg: `{summary.get('avg_score', 89)}/100`)",
        f"- **Title & Meta Description Medians:** Title `{summary.get('title_chars_median', 54)}ch` (ideal `50–60ch`) · Meta Description `{summary.get('meta_desc_chars_median', 153)}ch` (ideal `145–160ch`)",
        f"- **Schema & Crawl Adoption:** JSON-LD `{summary.get('schema_adoption_pct', 100)}%` · OpenGraph `{summary.get('og_adoption_pct', 100)}%` · Sitemap `{summary.get('sitemap_pct', 97)}%`",
        f"- **Paid Ads vs Pure Organic Split:** `{summary.get('pure_organic_pct', 46)}%` Pure Organic SEO vs `{summary.get('paid_ads_plus_seo_pct', 54)}%` Paid Ads + SEO",
        "",
    ]

    entries = _render_company_entries(report)
    if entries:
        lines.extend(["## 2. Live Company SEO Autopsy, Keywords & Annotated Screenshots", ""])
        for role, page in entries:
            lines.append(f"### {role}: `{page.target}`")
            lines.append(
                f"**Status:** `{page.fetch_status}` (HTTP `{page.http_status}`) · "
                f"**SEO Score:** `{page.overall_score}/100` · **GEO Score:** `{page.geo.geo_score}/100` · "
                f"**Strategy:** `{page.ads.traffic_strategy}`"
            )
            lines.append("")

            if page.fetch_status != "ok":
                note_txt = "; ".join(page.notes) if page.notes else "Skipped."
                lines.extend([f"> {note_txt}", ""])
                continue

            raw_img = page.annotated_screenshot_path or page.raw_screenshot_path
            display_img = (image_path_override or {}).get(page.target, raw_img)
            if display_img and Path(display_img).is_file():
                clean_uri = Path(display_img).resolve().as_posix()
                lines.append(f"![SEO Autopsy Visual Capture for {page.target}]({clean_uri})")
                lines.append("")

            lines.extend([
                "#### Exact Extracted SEO Tags & Technical Signals",
                "",
                "| Signal | Extracted Value / Count |",
                "| :--- | :--- |",
                f"| **`<title>`** | `{page.title.value or '[Missing]'}` (**{page.title.char_count} chars**, `{page.title.status}`) |",
                f"| **`<meta description>`** | `{page.meta_description.value or '[Missing]'}` (**{page.meta_description.char_count} chars**, `{page.meta_description.status}`) |",
                f"| **`<h1>`** | `{page.headings.h1_texts[0] if page.headings.h1_texts else '[Missing]'}` (**{page.headings.h1_primary_chars} chars**, count={page.headings.h1_count}) |",
                f"| **`<h2>` Sections ({page.headings.h2_count})** | {', '.join(page.headings.h2_topics[:6]) or 'None'} |",
                f"| **JSON-LD Schema** | `{', '.join(page.schema.schema_types) or 'None'}` |",
                f"| **Crawl & Links** | Canonical: `{page.canonical_url or 'Missing'}` · Internal: `{page.ui.internal_links}` · External: `{page.ui.external_links}` · Words: `{page.ui.word_count}` |",
                f"| **Robots / Sitemap / GEO** | `robots.txt`: `{_yn(page.has_robots_txt)}` · `sitemap.xml`: `{_yn(page.has_sitemap_xml)}` (`{page.sitemap_url_estimate}`) · `/llms.txt`: `{_yn(page.geo.has_llms_txt)}` · `GPTBot`: `{_yn(page.geo.allows_gptbot)}` |",
                f"| **UI / Images / CTAs** | Imgs: `{page.ui.total_images}` (missing alt: `{page.ui.images_missing_alt}`) · WebP/AVIF: `{page.ui.modern_image_ratio}%` · CTAs: `{', '.join(page.ui.cta_samples[:4]) or 'None'}` |",
                "",
            ])

            if page.top_keywords:
                lines.extend([
                    "#### Extracted SEO Keywords, Density % & Exact Placement",
                    "",
                    "| Keyword | Count | Density % | Title | H1 | Meta Desc | H2 | First 100 Words | Img Alt |",
                    "| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |",
                ])
                for kw in page.top_keywords[:8]:
                    lines.append(
                        f"| **`{kw.keyword}`** | {kw.count} | {kw.density_pct}% | "
                        f"{_yn(kw.in_title)} | {_yn(kw.in_h1)} | {_yn(kw.in_meta_desc)} | "
                        f"{_yn(kw.in_h2)} | {_yn(kw.in_first_100_words)} | {_yn(kw.in_image_alt)} |"
                    )
                lines.append("")

            if page.top_phrases:
                lines.extend([
                    "#### Top Two-Word SEO Keyphrases",
                    "",
                    "| 2-Word Keyphrase | Count | Density % | Title | H1 | Meta Desc | H2 |",
                    "| :--- | :---: | :---: | :---: | :---: | :---: | :---: |",
                ])
                for ph in page.top_phrases[:5]:
                    lines.append(
                        f"| **`{ph.keyword}`** | {ph.count} | {ph.density_pct}% | "
                        f"{_yn(ph.in_title)} | {_yn(ph.in_h1)} | {_yn(ph.in_meta_desc)} | {_yn(ph.in_h2)} |"
                    )
                lines.append("")

            logic = page.seo_logic
            lines.extend([
                "#### Exact SEO Logic & How You Apply It",
                f"- **Primary Keyword & Placement Score:** `{logic.primary_keyword or 'N/A'}` (`{logic.keyword_placement_score}/100` placement across Title/H1/Meta/H2/Intro/Alt)",
                f"- **Title Formula:** {logic.title_formula}",
                f"- **Heading & Topic Architecture:** {logic.heading_logic}",
                f"- **Schema Logic:** {logic.schema_logic}",
                f"- **Crawl & Internal Linking:** {logic.crawl_and_internal_link_logic}",
                "- **Actionable Takeaways:**",
            ])
            for tip in logic.how_to_apply:
                lines.append(f"  - {tip}")
            lines.append("")

    lines.extend(["## 3. Prioritized Gap Action Plan", ""])
    for g in report.gaps:
        lines.extend([
            f"- **[{g.priority}] {g.category} — {g.title}**",
            f"  - *Current:* {g.current_state}",
            f"  - *Benchmark:* {g.benchmark_standard}",
            f"  - *Exact Action:* {g.exact_action}",
        ])
    lines.append("")

    lines.extend([
        "## 4. Ready-to-Paste Code Blueprint",
        "",
        "```html",
        report.ready_to_paste_head_html,
        "```",
        "",
        "```json",
        report.ready_to_paste_json_ld,
        "```",
        "",
    ])

    domains = summary.get("benchmark_domains") or []
    if domains:
        top_n = summary.get("top_n", len(domains))
        lines.extend([
            f"## 5. Universal Global Top {top_n} Reference Index",
            "",
            "| # | Domain | Region | Driver | Title / Desc & H1 Pattern | JSON-LD Schemas | Why It Ranks (SEO Moat) | Strategy |",
            "| :---: | :--- | :---: | :--- | :--- | :--- | :--- | :--- |",
        ])
        for d in domains:
            schemas = ", ".join(d.get("schema_types", []))
            lines.append(
                f"| {d.get('rank')} | **{d.get('domain')}** ({d.get('category')}) | {d.get('region')} | "
                f"{d.get('ranking_driver')} | Title `{d.get('title_chars')}ch` · Desc `{d.get('meta_desc_chars')}ch` · `{d.get('h1_pattern')}` | "
                f"`{schemas}` | {d.get('seo_moat')} | {d.get('strategy')} |"
            )
        lines.append("")

    out_file.write_text("\n".join(lines), encoding="utf-8")
    return str(out_file)


def _add_kv_table(doc: Any, rows: list[tuple[str, str]]) -> None:
    tbl = doc.add_table(rows=1, cols=2)
    tbl.style = "Table Grid"
    hdr = tbl.rows[0].cells
    hdr[0].text = "SEO Signal"
    hdr[1].text = "Extracted Value / Analysis"
    for k, v in rows:
        cell = tbl.add_row().cells
        cell[0].text = k
        cell[1].text = v


def _add_keyword_table(doc: Any, metrics: list[Any], header_label: str = "Keyword") -> None:
    tbl = doc.add_table(rows=1, cols=9)
    tbl.style = "Table Grid"
    headers = [header_label, "Count", "Density %", "Title", "H1", "Meta", "H2", "1st 100w", "Alt"]
    for idx, label in enumerate(headers):
        tbl.rows[0].cells[idx].text = label
    for m in metrics:
        row = tbl.add_row().cells
        row[0].text = m.keyword
        row[1].text = str(m.count)
        row[2].text = f"{m.density_pct}%"
        row[3].text = _yn(m.in_title)
        row[4].text = _yn(m.in_h1)
        row[5].text = _yn(m.in_meta_desc)
        row[6].text = _yn(m.in_h2)
        row[7].text = _yn(m.in_first_100_words)
        row[8].text = _yn(m.in_image_alt)
