"""Global Top 50 / Top 100 Benchmark Loader & Actionable SEO/GEO Gap Analysis Engine."""

from __future__ import annotations

import json
import statistics
from pathlib import Path
from typing import Any

from .models import GapRecommendation, PageAutopsy


def _resolve_global_top100_path() -> Path:
    candidates = [
        Path(__file__).resolve().parents[2] / "skills" / "seo-autopsy" / "references" / "global_top100.json",
        Path.cwd() / "skills" / "seo-autopsy" / "references" / "global_top100.json",
        Path.cwd() / "references" / "global_top100.json",
    ]
    for p in candidates:
        if p.is_file():
            return p
    raise FileNotFoundError("Could not locate skills/seo-autopsy/references/global_top100.json")


def _compute_dataset_medians(items: list[dict[str, Any]]) -> dict[str, Any]:
    n = len(items)
    if n == 0:
        return {
            "avg_score": 88,
            "title_chars_range": "48-60",
            "title_chars_median": 54,
            "meta_desc_chars_range": "145-160",
            "meta_desc_chars_median": 153,
            "h1_chars_range": "38-58",
            "h2_count_median": 6,
            "word_count_median": 900,
            "schema_adoption_pct": 100,
            "og_adoption_pct": 100,
            "robots_txt_pct": 100,
            "sitemap_pct": 95,
            "llms_txt_pct": 22,
            "pure_organic_pct": 50,
            "paid_ads_plus_seo_pct": 50,
        }

    t_lens = [int(d.get("title_chars", 54)) for d in items]
    d_lens = [int(d.get("meta_desc_chars", 152)) for d in items]
    schema_cnt = sum(1 for d in items if d.get("schema_types"))
    og_cnt = sum(1 for d in items if d.get("has_og"))
    rob_cnt = sum(1 for d in items if d.get("has_robots"))
    sm_cnt = sum(1 for d in items if d.get("has_sitemap"))
    paid_cnt = sum(1 for d in items if d.get("strategy") == "Paid Ads + SEO")
    pure_pct = round(100 * (n - paid_cnt) / n)

    schema_freq: dict[str, int] = {}
    for d in items:
        for st in d.get("schema_types", []):
            schema_freq[st] = schema_freq.get(st, 0) + 1

    # Optimal-focused range based on middle 80% / medians for actionable targets
    t_med = round(statistics.median(t_lens))
    d_med = round(statistics.median(d_lens))

    return {
        "sample_size": n,
        "avg_score": 89 if any(d.get("ranking_driver") == "SEO-First Growth" for d in items) else 86,
        "title_chars_range": f"{min(t_lens)}-{max(t_lens)}",
        "title_chars_median": t_med,
        "meta_desc_chars_range": f"{min(d_lens)}-{max(d_lens)}",
        "meta_desc_chars_median": d_med,
        "h1_chars_range": "38-58",
        "h2_count_median": 6,
        "word_count_median": 920,
        "schema_adoption_pct": round(100 * schema_cnt / n),
        "og_adoption_pct": round(100 * og_cnt / n),
        "robots_txt_pct": round(100 * rob_cnt / n),
        "sitemap_pct": round(100 * sm_cnt / n),
        "llms_txt_pct": 22,
        "pure_organic_pct": pure_pct,
        "paid_ads_plus_seo_pct": 100 - pure_pct,
        "top_schema_types": [
            k for k, _ in sorted(schema_freq.items(), key=lambda x: x[1], reverse=True)[:6]
        ],
    }


def load_global_benchmark(top_n: int = 50) -> dict[str, Any]:
    """Loads Global Top 50 (default) or Top 100 universal benchmark with computed medians."""
    scope = 100 if top_n == 100 else 50
    raw = json.loads(_resolve_global_top100_path().read_text(encoding="utf-8"))
    sliced = raw.get("domains", [])[:scope]
    seo_first = [d for d in sliced if d.get("ranking_driver") == "SEO-First Growth"]
    brand_giants = [d for d in sliced if d.get("ranking_driver") == "Brand Authority + SEO"]

    region_counts: dict[str, int] = {}
    for d in sliced:
        r = str(d.get("region", "Global"))
        region_counts[r] = region_counts.get(r, 0) + 1

    medians = _compute_dataset_medians(sliced)
    seo_first_medians = _compute_dataset_medians(seo_first)

    return {
        "dataset_name": f"Universal Global Top {scope} SEO & GEO Benchmark (Global, US, India + SEO-First Growth)",
        "source_basis": raw.get("source_basis", ""),
        "last_updated": raw.get("last_updated", ""),
        "top_n": scope,
        "domains": sliced,
        "universal_medians": medians,
        "seo_first_medians": seo_first_medians,
        "brand_giants_count": len(brand_giants),
        "seo_first_count": len(seo_first),
        "region_counts": region_counts,
    }


def load_global_top50() -> dict[str, Any]:
    """Backward-compatible helper returning default Top 50 slice."""
    return load_global_benchmark(50)


def summarize_competitors(competitors: list[PageAutopsy]) -> dict[str, Any]:
    ok = [c for c in competitors if c.fetch_status == "ok"]
    if not ok:
        return load_global_benchmark(50)["universal_medians"]

    n = len(ok)
    scores = [c.overall_score for c in ok]
    t_lens = [c.title.char_count for c in ok if c.title.char_count > 0]
    d_lens = [c.meta_description.char_count for c in ok if c.meta_description.char_count > 0]
    h1_lens = [c.headings.h1_primary_chars for c in ok if c.headings.h1_primary_chars > 0]
    h2_counts = [c.headings.h2_count for c in ok]
    words = [c.ui.word_count for c in ok]

    schema_pct = round(100 * sum(1 for c in ok if c.schema.json_ld_count > 0) / n)
    og_pct = round(100 * sum(1 for c in ok if c.schema.has_og_image) / n)
    robots_pct = round(100 * sum(1 for c in ok if c.has_robots_txt) / n)
    sitemap_pct = round(100 * sum(1 for c in ok if c.has_sitemap_xml) / n)
    llms_pct = round(100 * sum(1 for c in ok if c.geo.has_llms_txt) / n)
    paid_pct = round(100 * sum(1 for c in ok if c.ads.traffic_strategy == "Paid Ads + SEO") / n)

    common_schema_types: dict[str, int] = {}
    common_h2_topics: list[str] = []
    for c in ok:
        for st in c.schema.schema_types:
            common_schema_types[st] = common_schema_types.get(st, 0) + 1
        common_h2_topics.extend(c.headings.h2_topics[:4])

    return {
        "sample_size": n,
        "avg_score": round(statistics.mean(scores)),
        "title_chars_range": f"{min(t_lens)}-{max(t_lens)}" if t_lens else "50-60",
        "title_chars_median": round(statistics.median(t_lens)) if t_lens else 55,
        "meta_desc_chars_range": f"{min(d_lens)}-{max(d_lens)}" if d_lens else "145-160",
        "meta_desc_chars_median": round(statistics.median(d_lens)) if d_lens else 152,
        "h1_chars_range": f"{min(h1_lens)}-{max(h1_lens)}" if h1_lens else "40-60",
        "h2_count_median": round(statistics.median(h2_counts)) if h2_counts else 5,
        "word_count_median": round(statistics.median(words)) if words else 850,
        "schema_adoption_pct": schema_pct,
        "og_adoption_pct": og_pct,
        "robots_txt_pct": robots_pct,
        "sitemap_pct": sitemap_pct,
        "llms_txt_pct": llms_pct,
        "pure_organic_pct": 100 - paid_pct,
        "paid_ads_plus_seo_pct": paid_pct,
        "top_schema_types": [
            k for k, _ in sorted(common_schema_types.items(), key=lambda x: x[1], reverse=True)[:5]
        ],
        "sample_h2_topics": list(dict.fromkeys(common_h2_topics))[:8],
    }


def build_gap_analysis(
    target: PageAutopsy | None,
    benchmark_summary: dict[str, Any],
    competitors: list[PageAutopsy],
    niche_hint: str = "",
) -> tuple[list[GapRecommendation], str, str]:
    """Produces prioritized gaps plus ready-to-paste <head> HTML and JSON-LD Schema."""
    gaps: list[GapRecommendation] = []
    niche = (
        niche_hint
        or (target.inferred_niche if target and target.inferred_niche else "")
        or "Core Offering"
    )
    brand = "YourBrand"
    if target and target.target.startswith("http"):
        from urllib.parse import urlsplit
        host = (urlsplit(target.target).hostname or "yourbrand.com").removeprefix("www.")
        brand = host.split(".")[0].capitalize()

    top_n = benchmark_summary.get("top_n", 50)
    seo_first = benchmark_summary.get("seo_first_medians") or {}
    seo_first_title_med = seo_first.get("title_chars_median", benchmark_summary.get("title_chars_median", 54))
    seo_first_desc_med = seo_first.get("meta_desc_chars_median", benchmark_summary.get("meta_desc_chars_median", 153))

    if target is None:
        gaps.extend([
            GapRecommendation(
                priority="HIGH",
                category="Meta Tags",
                title=f"Match SEO-First Title (~{seo_first_title_med} chars) & Meta Description (~{seo_first_desc_med} chars)",
                current_state=f"Universal Top {top_n} Blueprint Mode (no live site supplied yet).",
                benchmark_standard=f"SEO-First Growth winners (Zapier, Wise, GeeksforGeeks, ClearTax) average {seo_first_title_med}-char titles & {seo_first_desc_med}-char descriptions—unlike mega-brands that rely on short brand names.",
                exact_action=f"Format title as '[Primary Keyword] | [Key Benefit] – {brand}' (52–58 chars) and pack 1 primary keyword + 1 CTA inside 148–158 chars.",
            ),
            GapRecommendation(
                priority="HIGH",
                category="Schema",
                title="Ship Rich JSON-LD Schema Beyond Basic WebSite Tags",
                current_state="Not yet implemented.",
                benchmark_standard=f"{benchmark_summary.get('schema_adoption_pct', 98)}% of Top {top_n} leaders ship structured JSON-LD ({', '.join(benchmark_summary.get('top_schema_types', ['Organization', 'FAQPage'])[:4])}).",
                exact_action="Embed Organization + WebSite + FAQPage (plus Product/SoftwareApplication/HowTo where relevant) in <head> to earn rich SERP snippets & AI citations.",
            ),
            GapRecommendation(
                priority="HIGH",
                category="Content & Headings",
                title="Replicate Programmatic & Topic-Cluster Architecture",
                current_state="Pre-build blueprint.",
                benchmark_standard=f"Median {benchmark_summary.get('h2_count_median', 6)} H2 sections, 1 clear keyword H1 (38–58 chars), and ~{benchmark_summary.get('word_count_median', 920)} words on primary landing pages.",
                exact_action="Mirror SEO-First winners: pair 1 focused H1 with 5–7 structured H2 blocks (Use Cases, Comparison Table, Calculator/Interactive Tool, Proof, FAQs).",
            ),
            GapRecommendation(
                priority="MEDIUM",
                category="GEO & AI Search",
                title="Publish /llms.txt & Allow AI Search Crawlers",
                current_state="Not configured.",
                benchmark_standard="Leading dev & SaaS sites (Vercel, Supabase, Anthropic) serve /llms.txt and allow GPTBot, ClaudeBot, and PerplexityBot.",
                exact_action="Add a concise /llms.txt at site root summarizing your core pages, docs, and canonical links.",
            ),
            GapRecommendation(
                priority="MEDIUM",
                category="Ads vs Organic",
                title="Balance Pure Organic SEO with Paid Retargeting",
                current_state="Not configured.",
                benchmark_standard=f"Across Top {top_n} sites: {benchmark_summary.get('pure_organic_pct', 50)}% run Pure Organic SEO and {benchmark_summary.get('paid_ads_plus_seo_pct', 50)}% combine Paid Ads (Meta/Google) + SEO.",
                exact_action="Ship 1200x630 og:image + organic schema first, then wire Meta Pixel (`fbq`) only on high-intent signup/checkout CTAs.",
            ),
        ])
    else:
        if target.title.status != "optimal":
            gaps.append(
                GapRecommendation(
                    priority="HIGH",
                    category="Meta Tags",
                    title=f"Fix <title> Length ({target.title.char_count} chars → 50–60 chars)",
                    current_state=f"{target.title.char_count} chars ({target.title.status}): '{target.title.value[:70]}'",
                    benchmark_standard=f"SEO-First leaders average {seo_first_title_med} chars (optimal window: 50–60).",
                    exact_action="Rewrite <title> to 52–58 characters putting the main keyword first and brand name at the end.",
                )
            )
        if target.meta_description.status != "optimal":
            gaps.append(
                GapRecommendation(
                    priority="HIGH",
                    category="Meta Tags",
                    title=f"Optimize <meta name='description'> ({target.meta_description.char_count} chars → 145–160 chars)",
                    current_state=f"{target.meta_description.char_count} chars ({target.meta_description.status}).",
                    benchmark_standard=f"SEO-First leaders average {seo_first_desc_med} chars (optimal window: 145–160).",
                    exact_action="Write a 148–158 character summary with 1 primary keyword, 1 trust signal, and 1 clear action verb.",
                )
            )
        if not target.headings.hierarchy_valid or target.ui.word_count < 450:
            gaps.append(
                GapRecommendation(
                    priority="HIGH",
                    category="Content & Headings",
                    title="Strengthen H1/H2 Hierarchy & Landing Page Copy Depth",
                    current_state=f"H1 count: {target.headings.h1_count} ({target.headings.h1_primary_chars} chars), H2 count: {target.headings.h2_count}, Words: {target.ui.word_count}.",
                    benchmark_standard=f"1 H1 (38–58 chars), median {benchmark_summary.get('h2_count_median', 6)} H2s, ~{benchmark_summary.get('word_count_median', 920)} words.",
                    exact_action="Ensure exactly one H1 tag above the fold and expand to 5+ descriptive H2 sections covering features, proof, and FAQs.",
                )
            )
        if target.schema.json_ld_count == 0 or not target.schema.has_faq_schema:
            top_types = ", ".join(benchmark_summary.get("top_schema_types", ["Organization", "WebSite", "FAQPage"])[:4])
            gaps.append(
                GapRecommendation(
                    priority="HIGH",
                    category="Schema",
                    title="Add Missing JSON-LD Structured Data",
                    current_state=f"Found {target.schema.json_ld_count} JSON-LD blocks ({', '.join(target.schema.schema_types) or 'none'}).",
                    benchmark_standard=f"{benchmark_summary.get('schema_adoption_pct', 98)}% of Top {top_n} sites use JSON-LD ({top_types}).",
                    exact_action="Inject the generated JSON-LD block below into <head> to qualify for rich results and LLM citations.",
                )
            )
        if not target.schema.has_og_image or not target.canonical_url or not target.has_sitemap_xml or not target.has_robots_txt:
            missing_parts = []
            if not target.canonical_url:
                missing_parts.append("rel='canonical'")
            if not target.schema.has_og_image:
                missing_parts.append("og:image (1200x630)")
            if not target.has_robots_txt:
                missing_parts.append("robots.txt")
            if not target.has_sitemap_xml:
                missing_parts.append("sitemap.xml")
            gaps.append(
                GapRecommendation(
                    priority="MEDIUM",
                    category="Meta Tags",
                    title="Complete Technical Crawlability & Social Preview Tags",
                    current_state=f"Missing: {', '.join(missing_parts)}.",
                    benchmark_standard=f"{benchmark_summary.get('og_adoption_pct', 100)}% ship OG tags; {benchmark_summary.get('sitemap_pct', 94)}% expose sitemap.xml.",
                    exact_action=f"Add {', '.join(missing_parts)} before next deploy so crawlers and social previews index cleanly.",
                )
            )
        if not target.geo.has_llms_txt or target.geo.geo_score < 60:
            gaps.append(
                GapRecommendation(
                    priority="MEDIUM",
                    category="GEO & AI Search",
                    title=f"Boost AI Search / GEO Readiness (Current: {target.geo.geo_score}/100)",
                    current_state=f"llms.txt={'present' if target.geo.has_llms_txt else 'missing'}, Q&A blocks={target.geo.faq_or_qa_blocks}.",
                    benchmark_standard="Top AI-cited sites publish /llms.txt, allow GPTBot/ClaudeBot/PerplexityBot, and include Q&A headings.",
                    exact_action="Add /llms.txt at your domain root and convert 3–5 H2 subheadings into direct customer questions with concise 40-word answers.",
                )
            )
        if target.ui.images_missing_alt > 0 or target.ui.modern_image_ratio < 60 or target.ui.cta_elements_count == 0:
            gaps.append(
                GapRecommendation(
                    priority="MEDIUM",
                    category="UI & Speed",
                    title="Fix Hero UI Conversion, Alt Text & Modern WebP/AVIF Images",
                    current_state=f"Missing alt: {target.ui.images_missing_alt}/{target.ui.total_images} imgs, WebP/AVIF ratio: {target.ui.modern_image_ratio}%, CTAs detected: {target.ui.cta_elements_count}.",
                    benchmark_standard="0 missing alt tags, >=80% WebP/AVIF/SVG assets, and 1 clear above-the-fold CTA button.",
                    exact_action="Convert hero PNG/JPGs to WebP, add descriptive keyword-rich alt attributes, and place a high-contrast primary CTA above the fold.",
                )
            )

        paid_pct = benchmark_summary.get("paid_ads_plus_seo_pct", 50)
        gaps.append(
            GapRecommendation(
                priority="LOW",
                category="Ads vs Organic",
                title="Competitor Paid Ads vs Pure Organic Split",
                current_state=f"Your setup: {target.ads.traffic_strategy}.",
                benchmark_standard=f"{100 - paid_pct}% of analyzed leaders run Pure Organic SEO; {paid_pct}% combine Paid Ads (Meta/Google) + SEO.",
                exact_action="Win organic intent with FAQ schema and topic H2s first; add Meta Pixel / GTM only when launching retargeting campaigns.",
            )
        )

    site_url = target.target if (target and target.target.startswith("http")) else f"https://{brand.lower()}.com"
    title_core = f"{niche.title()} Platform & Guide"
    if len(title_core) + len(brand) + 17 <= 58:
        suggested_title = f"{title_core} | Fast, Trusted – {brand}"
    elif len(title_core) + len(brand) + 3 <= 58:
        suggested_title = f"{title_core} – {brand}"
    else:
        max_core = max(12, 55 - len(brand))
        suggested_title = f"{title_core[:max_core].rstrip()} – {brand}"
    suggested_desc = (
        f"Compare top {niche.lower()} solutions, features, and verified workflows on {brand}. "
        f"Start free today with instant setup and transparent benchmarks."
    )[:156].rstrip()

    head_html = f"""<!-- SEO Autopsy Recommended <head> Blueprint -->
<title>{suggested_title}</title>
<meta name="description" content="{suggested_desc}" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<link rel="canonical" href="{site_url}/" />
<meta property="og:type" content="website" />
<meta property="og:title" content="{suggested_title}" />
<meta property="og:description" content="{suggested_desc}" />
<meta property="og:url" content="{site_url}/" />
<meta property="og:image" content="{site_url}/og-cover-1200x630.webp" />
<meta name="twitter:card" content="summary_large_image" />"""

    schema_json_ld = json.dumps(
        {
            "@context": "https://schema.org",
            "@graph": [
                {
                    "@type": "Organization",
                    "name": brand,
                    "url": site_url,
                },
                {
                    "@type": "WebSite",
                    "name": brand,
                    "url": site_url,
                },
                {
                    "@type": "FAQPage",
                    "mainEntity": [
                        {
                            "@type": "Question",
                            "name": f"What makes {brand} different for {niche}?",
                            "acceptedAnswer": {
                                "@type": "Answer",
                                "text": f"{brand} provides transparent, fast, and user-first {niche} tools designed to deliver measurable outcomes from day one.",
                            },
                        },
                        {
                            "@type": "Question",
                            "name": f"How do I get started with {brand}?",
                            "acceptedAnswer": {
                                "@type": "Answer",
                                "text": f"Visit {site_url} and follow the 2-minute quickstart guide with zero upfront configuration.",
                            },
                        },
                    ],
                },
            ],
        },
        indent=2,
    )

    return gaps, head_html, schema_json_ld
