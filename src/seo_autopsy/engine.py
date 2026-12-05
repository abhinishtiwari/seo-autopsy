"""Main Orchestrator Engine supporting DOC-first visual reports (.docx + .md) and 4 SEO modes."""

from __future__ import annotations

import asyncio
from datetime import datetime, timezone
from pathlib import Path

from .benchmarks import build_gap_analysis, load_global_benchmark, summarize_competitors
from .crawler import audit_live_url, audit_multiple_urls
from .discover import discover_niche_competitors
from .doc_builder import render_docx_report, render_markdown_doc
from .local_scanner import scan_local_project
from .models import AutopsyReport, PageAutopsy

PREFERRED_LIVE_SHOWCASE = [
    "github.com",
    "stripe.com",
    "vercel.com",
    "w3schools.com",
    "developer.mozilla.org",
    "geeksforgeeks.org",
    "wise.com",
    "shopify.com",
    "cleartax.in",
    "flipkart.com",
]


def _pick_showcase_urls(domains: list[dict], limit: int) -> list[str]:
    if limit <= 0:
        return []
    available = {str(d.get("domain", "")).lower(): d for d in domains}
    chosen: list[str] = []
    for pref in PREFERRED_LIVE_SHOWCASE:
        if pref in available and len(chosen) < limit:
            chosen.append(f"https://{pref}")
    for d in domains:
        dom = str(d.get("domain", "")).lower()
        u = f"https://{dom}"
        if dom and u not in chosen and len(chosen) < limit:
            chosen.append(u)
    return chosen


async def run_autopsy_async(
    url: str = "",
    local_path: str = "",
    niche: str = "",
    competitors: list[str] | None = None,
    auto_competitors: bool = True,
    output_path: str = "reports/seo-autopsy-report.docx",
    screenshots: bool = False,
    screenshots_dir: str = "",
    max_competitors: int = 5,
    top_n: int = 50,
    live_sample: int = 5,
    offline: bool = False,
) -> AutopsyReport:
    """Runs the complete local SEO & GEO reverse-engineering pipeline and writes DOC (.docx + .md) outputs."""
    scope = 100 if top_n == 100 else 50
    target_autopsy: PageAutopsy | None = None
    explicit_comps = [c.strip() for c in (competitors or []) if c.strip()]

    base_out = Path(output_path).expanduser().resolve()
    shot_dir = screenshots_dir or str(base_out.parent / "screenshots")

    if url:
        mode = "live_url"
        target_autopsy = await audit_live_url(
            url, capture_screenshots=screenshots, screenshot_dir=shot_dir
        )
    elif local_path:
        mode = "local_prelaunch"
        target_autopsy = scan_local_project(local_path)
    elif niche or explicit_comps:
        mode = "niche_blueprint"
    else:
        mode = "global_top100_default" if scope == 100 else "global_top50_default"

    effective_niche = niche.strip() or (target_autopsy.inferred_niche if target_autopsy else "")
    comp_urls = list(explicit_comps)
    expansion_comps: list[str] = []
    expansion_queries: list[str] = []

    bench = load_global_benchmark(scope)

    if mode in ("global_top50_default", "global_top100_default"):
        if not offline and live_sample > 0:
            comp_urls = _pick_showcase_urls(bench["domains"], min(live_sample, 10))
    elif not offline and auto_competitors and effective_niche and len(comp_urls) < max_competitors:
        exclude = target_autopsy.target if (target_autopsy and target_autopsy.source_type == "url") else ""
        discovered, expansion_comps, expansion_queries = discover_niche_competitors(
            effective_niche,
            exclude_domain=exclude,
            limit=max_competitors - len(comp_urls),
        )
        for d in discovered:
            if d not in comp_urls:
                comp_urls.append(d)

    competitor_autopsies: list[PageAutopsy] = []
    if comp_urls and not offline:
        cap_limit = max(max_competitors, live_sample)
        competitor_autopsies = await audit_multiple_urls(
            comp_urls[:cap_limit],
            capture_screenshots_limit=cap_limit if screenshots else 0,
            concurrency=4,
            screenshot_dir=shot_dir,
        )

    if mode in ("global_top50_default", "global_top100_default"):
        benchmark_summary = dict(bench["universal_medians"])
        benchmark_summary["top_n"] = scope
        benchmark_summary["seo_first_medians"] = bench["seo_first_medians"]
        benchmark_summary["brand_giants_count"] = bench["brand_giants_count"]
        benchmark_summary["seo_first_count"] = bench["seo_first_count"]
        benchmark_summary["region_counts"] = bench["region_counts"]
        benchmark_summary["benchmark_domains"] = bench["domains"]
        benchmark_label = bench["dataset_name"]
    elif competitor_autopsies and any(c.fetch_status == "ok" for c in competitor_autopsies):
        benchmark_summary = summarize_competitors(competitor_autopsies)
        benchmark_summary["top_n"] = scope
        benchmark_label = (
            f"Custom Niche ({effective_niche}) — Top {len(competitor_autopsies)} Competitors"
            if effective_niche
            else f"Custom Competitor Set ({len(competitor_autopsies)} sites)"
        )
    else:
        benchmark_summary = dict(bench["universal_medians"])
        benchmark_summary["top_n"] = scope
        benchmark_summary["seo_first_medians"] = bench["seo_first_medians"]
        benchmark_summary["brand_giants_count"] = bench["brand_giants_count"]
        benchmark_summary["seo_first_count"] = bench["seo_first_count"]
        benchmark_summary["region_counts"] = bench["region_counts"]
        benchmark_summary["benchmark_domains"] = bench["domains"]
        benchmark_label = bench["dataset_name"]

    gaps, head_html, json_ld = build_gap_analysis(
        target=target_autopsy,
        benchmark_summary=benchmark_summary,
        competitors=competitor_autopsies,
        niche_hint=effective_niche,
    )

    report = AutopsyReport(
        generated_at=datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
        mode=mode,
        benchmark_label=benchmark_label,
        target_autopsy=target_autopsy,
        competitor_autopsies=competitor_autopsies,
        benchmark_summary=benchmark_summary,
        gaps=gaps,
        ready_to_paste_head_html=head_html,
        ready_to_paste_json_ld=json_ld,
        expansion_competitors=expansion_comps,
        expansion_queries=expansion_queries,
    )

    docx_path = str(base_out if base_out.suffix.lower() == ".docx" else base_out.with_suffix(".docx"))
    md_path = str(base_out if base_out.suffix.lower() == ".md" else base_out.with_suffix(".md"))
    report.report_docx_path = render_docx_report(report, docx_path)
    report.report_md_path = render_markdown_doc(report, md_path)

    return report


def run_autopsy(**kwargs) -> AutopsyReport:
    return asyncio.run(run_autopsy_async(**kwargs))
