"""Strict data models for SEO Autopsy metrics, prevents raw HTML leakage to AI agents."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any


@dataclass
class TagMetric:
    value: str = ""
    char_count: int = 0
    optimal_min: int = 0
    optimal_max: int = 0
    status: str = "missing"  # optimal | too_short | too_long | missing

    @classmethod
    def evaluate(cls, text: str, optimal_min: int, optimal_max: int) -> "TagMetric":
        clean = " ".join((text or "").split())
        length = len(clean)
        if length == 0:
            status = "missing"
        elif length < optimal_min:
            status = "too_short"
        elif length > optimal_max:
            status = "too_long"
        else:
            status = "optimal"
        return cls(
            value=clean,
            char_count=length,
            optimal_min=optimal_min,
            optimal_max=optimal_max,
            status=status,
        )


@dataclass
class KeywordMetric:
    keyword: str
    count: int = 0
    density_pct: float = 0.0
    in_title: bool = False
    in_h1: bool = False
    in_meta_desc: bool = False
    in_h2: bool = False
    in_first_100_words: bool = False
    in_image_alt: bool = False


@dataclass
class SeoLogicBreakdown:
    primary_keyword: str = ""
    title_formula: str = ""
    keyword_placement_score: int = 0
    heading_logic: str = ""
    schema_logic: str = ""
    crawl_and_internal_link_logic: str = ""
    how_to_apply: list[str] = field(default_factory=list)


@dataclass
class HeadingSummary:
    h1_count: int = 0
    h1_texts: list[str] = field(default_factory=list)
    h1_primary_chars: int = 0
    h2_count: int = 0
    h2_topics: list[str] = field(default_factory=list)
    h3_count: int = 0
    hierarchy_valid: bool = False


@dataclass
class SchemaSummary:
    json_ld_count: int = 0
    schema_types: list[str] = field(default_factory=list)
    has_faq_schema: bool = False
    has_organization_schema: bool = False
    has_breadcrumb_schema: bool = False
    og_tags_present: list[str] = field(default_factory=list)
    has_og_image: bool = False
    twitter_card: str = ""


@dataclass
class AdsAndAnalytics:
    meta_pixel: bool = False
    google_ads: bool = False
    google_tag_manager: bool = False
    google_analytics: bool = False
    linkedin_insight: bool = False
    tiktok_pixel: bool = False
    traffic_strategy: str = "Pure Organic SEO"  # Pure Organic SEO | Paid Ads + SEO


@dataclass
class GeoReadiness:
    has_llms_txt: bool = False
    allows_gptbot: bool = True
    allows_claudebot: bool = True
    allows_perplexitybot: bool = True
    faq_or_qa_blocks: int = 0
    geo_score: int = 0  # 0-100


@dataclass
class UiUxAudit:
    has_viewport_meta: bool = False
    total_images: int = 0
    images_missing_alt: int = 0
    modern_image_ratio: float = 0.0  # WebP / AVIF / SVG percentage
    cta_elements_count: int = 0
    cta_samples: list[str] = field(default_factory=list)
    internal_links: int = 0
    external_links: int = 0
    word_count: int = 0
    response_time_ms: int = 0


@dataclass
class PageAutopsy:
    target: str  # URL or local path
    source_type: str = "url"  # url | local_code | benchmark
    fetch_status: str = "ok"  # ok | bot_protected | robots_disallowed | error
    http_status: int = 200
    inferred_niche: str = ""
    inferred_keywords: list[str] = field(default_factory=list)
    top_keywords: list[KeywordMetric] = field(default_factory=list)
    top_phrases: list[KeywordMetric] = field(default_factory=list)
    seo_logic: SeoLogicBreakdown = field(default_factory=SeoLogicBreakdown)
    overall_score: int = 0
    title: TagMetric = field(default_factory=lambda: TagMetric.evaluate("", 50, 60))
    meta_description: TagMetric = field(default_factory=lambda: TagMetric.evaluate("", 145, 160))
    canonical_url: str = ""
    robots_meta: str = ""
    lang: str = ""
    hreflang_count: int = 0
    has_robots_txt: bool = False
    has_sitemap_xml: bool = False
    sitemap_url_estimate: int = 0
    headings: HeadingSummary = field(default_factory=HeadingSummary)
    schema: SchemaSummary = field(default_factory=SchemaSummary)
    ads: AdsAndAnalytics = field(default_factory=AdsAndAnalytics)
    geo: GeoReadiness = field(default_factory=GeoReadiness)
    ui: UiUxAudit = field(default_factory=UiUxAudit)
    raw_screenshot_path: str = ""
    annotated_screenshot_path: str = ""
    notes: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class GapRecommendation:
    priority: str  # HIGH | MEDIUM | LOW
    category: str  # Meta Tags | Content & Headings | Schema | UI & Speed | GEO & AI Search | Ads vs Organic
    title: str
    current_state: str
    benchmark_standard: str
    exact_action: str


@dataclass
class AutopsyReport:
    generated_at: str
    mode: str  # live_url | local_prelaunch | niche_blueprint | global_top50_default | global_top100_default
    benchmark_label: str
    target_autopsy: PageAutopsy | None
    competitor_autopsies: list[PageAutopsy] = field(default_factory=list)
    benchmark_summary: dict[str, Any] = field(default_factory=dict)
    gaps: list[GapRecommendation] = field(default_factory=list)
    ready_to_paste_head_html: str = ""
    ready_to_paste_json_ld: str = ""
    expansion_competitors: list[str] = field(default_factory=list)
    expansion_queries: list[str] = field(default_factory=list)
    report_docx_path: str = ""
    report_md_path: str = ""

    def to_agent_json(self) -> dict[str, Any]:
        return {
            "generated_at": self.generated_at,
            "mode": self.mode,
            "benchmark_label": self.benchmark_label,
            "target": self.target_autopsy.to_dict() if self.target_autopsy else None,
            "competitors_analyzed": [c.to_dict() for c in self.competitor_autopsies],
            "benchmark_summary": self.benchmark_summary,
            "prioritized_gaps": [asdict(g) for g in self.gaps],
            "ready_to_paste_head_html": self.ready_to_paste_head_html,
            "ready_to_paste_json_ld": self.ready_to_paste_json_ld,
            "explore_more_competitors": self.expansion_competitors,
            "explore_more_queries": self.expansion_queries,
            "report_docx_path": self.report_docx_path,
            "report_md_path": self.report_md_path,
        }
