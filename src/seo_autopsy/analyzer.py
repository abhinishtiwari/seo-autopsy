"""HTML SEO, Keyword Density, Placement Matrix, Schema, Ads Pixel, GEO, and UI/UX Analyzer."""

from __future__ import annotations

import json
import re
import urllib.parse
from html.parser import HTMLParser
from typing import Any

from .models import (
    AdsAndAnalytics,
    GeoReadiness,
    HeadingSummary,
    KeywordMetric,
    PageAutopsy,
    SchemaSummary,
    SeoLogicBreakdown,
    TagMetric,
    UiUxAudit,
)
from .security import sanitize_agent_text

try:
    from bs4 import BeautifulSoup  # type: ignore
    HAS_BS4 = True
except ImportError:
    HAS_BS4 = False

CTA_KEYWORDS = re.compile(
    r"\b(get\s+started|start\s+free|book|schedule|sign\s+up|try\s+free|"
    r"buy\s+now|contact|demo|download|join|subscribe|learn\s+more|free\s+trial)\b",
    re.IGNORECASE,
)

STOPWORDS = {
    "the", "and", "for", "with", "that", "this", "from", "your", "into", "about",
    "home", "page", "welcome", "official", "site", "website", "best", "online",
    "more", "learn", "free", "using", "solutions", "services", "platform",
    "cookie", "cookies", "privacy", "terms", "policy", "login", "sign", "signup",
    "signin", "menu", "skip", "copyright", "reserved", "rights", "click", "view",
    "read", "next", "prev", "back", "close", "open", "search", "help", "contact",
    "also", "have", "will", "what", "when", "where", "which", "their", "there",
    "these", "those", "they", "them", "been", "were", "being", "than", "then",
    "only", "over", "such", "make", "made", "like", "just", "most", "many",
    "some", "very", "well", "even", "much", "take", "through", "here", "each",
    "other", "does", "used", "using", "need", "needs", "want", "start", "started",
}


class _FallbackHTMLCollector(HTMLParser):
    """Zero-dependency stdlib HTMLParser fallback when BeautifulSoup is not installed."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.html_lang: str = ""
        self.in_title = False
        self._title_locked = False
        self.title_parts: list[str] = []
        self.meta_tags: list[dict[str, str]] = []
        self.links: list[dict[str, str]] = []
        self.headings: dict[str, list[str]] = {"h1": [], "h2": [], "h3": []}
        self._active_heading: str = ""
        self._heading_parts: list[str] = []
        self.in_jsonld = False
        self._jsonld_parts: list[str] = []
        self.jsonld_blocks: list[str] = []
        self.images: list[dict[str, str]] = []
        self.anchors: list[tuple[str, str, str]] = []
        self._in_a = False
        self._a_href = ""
        self._a_class = ""
        self._a_parts: list[str] = []
        self.buttons: list[str] = []
        self._in_btn = False
        self._btn_parts: list[str] = []
        self.details_count = 0
        self._ignore_depth = 0
        self.visible_text_parts: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        t = tag.lower()
        attr_map = {k.lower(): (v or "") for k, v in attrs}

        if t == "html" and attr_map.get("lang"):
            self.html_lang = attr_map["lang"]
        elif t == "title" and self._ignore_depth == 0 and not self._title_locked:
            self.in_title = True
        elif t == "meta":
            self.meta_tags.append(attr_map)
        elif t == "link":
            self.links.append(attr_map)
        elif t in ("h1", "h2", "h3"):
            self._active_heading = t
            self._heading_parts = []
        elif t == "script":
            stype = attr_map.get("type", "").lower()
            if "ld+json" in stype:
                self.in_jsonld = True
                self._jsonld_parts = []
            self._ignore_depth += 1
        elif t in ("style", "noscript", "svg"):
            self._ignore_depth += 1
        elif t == "img":
            self.images.append(attr_map)
        elif t == "a":
            self._in_a = True
            self._a_href = attr_map.get("href", "")
            self._a_class = attr_map.get("class", "")
            self._a_parts = []
        elif t == "button":
            self._in_btn = True
            self._btn_parts = []
        elif t == "details":
            self.details_count += 1

    def handle_endtag(self, tag: str) -> None:
        t = tag.lower()
        if t == "title":
            if self.in_title:
                self._title_locked = True
            self.in_title = False
        elif t == self._active_heading:
            text = " ".join("".join(self._heading_parts).split())
            if text:
                self.headings[t].append(text)
            self._active_heading = ""
        elif t == "script":
            if self.in_jsonld:
                self.jsonld_blocks.append("".join(self._jsonld_parts))
                self.in_jsonld = False
            if self._ignore_depth > 0:
                self._ignore_depth -= 1
        elif t in ("style", "noscript", "svg"):
            if self._ignore_depth > 0:
                self._ignore_depth -= 1
        elif t == "a" and self._in_a:
            self.anchors.append((self._a_href, self._a_class, " ".join("".join(self._a_parts).split())))
            self._in_a = False
        elif t == "button" and self._in_btn:
            txt = " ".join("".join(self._btn_parts).split())
            if txt:
                self.buttons.append(txt)
            self._in_btn = False

    def handle_data(self, data: str) -> None:
        if self.in_title:
            self.title_parts.append(data)
        if self.in_jsonld:
            self._jsonld_parts.append(data)
        if self._active_heading:
            self._heading_parts.append(data)
        if self._in_a:
            self._a_parts.append(data)
        if self._in_btn:
            self._btn_parts.append(data)
        if self._ignore_depth == 0:
            stripped = data.strip()
            if stripped:
                self.visible_text_parts.append(stripped)


def _extract_dom_bs4(html_text: str) -> _FallbackHTMLCollector:
    """Uses BeautifulSoup when available and normalizes into the same structure as fallback."""
    soup = BeautifulSoup(html_text, "html.parser")
    col = _FallbackHTMLCollector()

    html_tag = soup.find("html")
    if html_tag and html_tag.get("lang"):
        col.html_lang = str(html_tag.get("lang"))

    if soup.title and soup.title.string:
        col.title_parts = [soup.title.string]

    for m in soup.find_all("meta"):
        col.meta_tags.append({str(k).lower(): str(v) for k, v in m.attrs.items() if isinstance(v, str)})

    for lk in soup.find_all("link"):
        rels = lk.get("rel")
        rel_str = " ".join(rels) if isinstance(rels, list) else str(rels or "")
        attrs = {str(k).lower(): (v if isinstance(v, str) else " ".join(v)) for k, v in lk.attrs.items()}
        attrs["rel"] = rel_str
        col.links.append(attrs)

    for level in ("h1", "h2", "h3"):
        for h in soup.find_all(level):
            txt = " ".join(h.get_text(" ", strip=True).split())
            if txt:
                col.headings[level].append(txt)

    for sc in soup.find_all("script", attrs={"type": re.compile(r"ld\+json", re.I)}):
        if sc.string:
            col.jsonld_blocks.append(sc.string)

    for img in soup.find_all("img"):
        col.images.append({str(k).lower(): str(v) for k, v in img.attrs.items() if isinstance(v, str)})

    for a in soup.find_all("a"):
        cls = a.get("class")
        cls_str = " ".join(cls) if isinstance(cls, list) else str(cls or "")
        col.anchors.append((str(a.get("href", "")), cls_str, " ".join(a.get_text(" ", strip=True).split())))

    for b in soup.find_all("button"):
        txt = " ".join(b.get_text(" ", strip=True).split())
        if txt:
            col.buttons.append(txt)

    col.details_count = len(soup.find_all("details"))

    for hidden in soup(["script", "style", "noscript", "svg"]):
        hidden.decompose()
    col.visible_text_parts = [soup.get_text(" ", strip=True)]
    return col


def analyze_html_document(
    html_text: str,
    target: str,
    source_type: str = "url",
) -> PageAutopsy:
    """Extracts sanitized SEO, Keyword Density/Placement, SEO Logic, Schema, Ads Pixel, GEO, and UI metrics."""
    if HAS_BS4:
        dom = _extract_dom_bs4(html_text)
    else:
        dom = _FallbackHTMLCollector()
        dom.feed(html_text)

    title_raw = sanitize_agent_text(" ".join(dom.title_parts), max_len=200)
    title_metric = TagMetric.evaluate(title_raw, 50, 60)

    meta_desc_raw = ""
    robots_meta = ""
    has_viewport = False
    og_tags: list[str] = []
    has_og_image = False
    twitter_card = ""

    for m in dom.meta_tags:
        name = m.get("name", "").lower()
        prop = m.get("property", "").lower()
        content = m.get("content", "")
        if name == "description" and not meta_desc_raw:
            meta_desc_raw = sanitize_agent_text(content, max_len=320)
        elif name == "robots" and not robots_meta:
            robots_meta = sanitize_agent_text(content, max_len=120)
        elif name == "viewport":
            has_viewport = True
        elif name == "twitter:card":
            twitter_card = sanitize_agent_text(content, max_len=60)

        if prop.startswith("og:"):
            if prop not in og_tags:
                og_tags.append(prop)
            if prop == "og:image" and content.strip():
                has_og_image = True

    meta_desc_metric = TagMetric.evaluate(meta_desc_raw, 145, 160)

    canonical_url = ""
    hreflang_count = 0
    for lk in dom.links:
        rels = lk.get("rel", "").lower().split()
        if "canonical" in rels and not canonical_url:
            canonical_url = sanitize_agent_text(lk.get("href", ""), max_len=300)
        if "alternate" in rels and lk.get("hreflang"):
            hreflang_count += 1

    h1_list = [sanitize_agent_text(h, 160) for h in dom.headings["h1"] if h.strip()]
    h2_list = [sanitize_agent_text(h, 140) for h in dom.headings["h2"] if h.strip()]
    h3_count = len(dom.headings["h3"])
    heading_summary = HeadingSummary(
        h1_count=len(h1_list),
        h1_texts=h1_list[:5],
        h1_primary_chars=len(h1_list[0]) if h1_list else 0,
        h2_count=len(h2_list),
        h2_topics=h2_list[:10],
        h3_count=h3_count,
        hierarchy_valid=(len(h1_list) == 1 and len(h2_list) >= 2),
    )

    schema_types: list[str] = []
    for raw_block in dom.jsonld_blocks:
        try:
            parsed = json.loads(raw_block.strip())
            _collect_schema_types(parsed, schema_types)
        except Exception:
            continue

    unique_types = list(dict.fromkeys(schema_types))
    lowered_types = {t.lower() for t in unique_types}
    schema_summary = SchemaSummary(
        json_ld_count=len(dom.jsonld_blocks),
        schema_types=unique_types,
        has_faq_schema="faqpage" in lowered_types,
        has_organization_schema=any(
            t in lowered_types
            for t in ("organization", "medicalorganization", "localbusiness", "corporation")
        ),
        has_breadcrumb_schema="breadcrumblist" in lowered_types,
        og_tags_present=sorted(og_tags),
        has_og_image=has_og_image,
        twitter_card=twitter_card,
    )

    ads = _detect_ads_and_analytics(html_text)

    # UI & Image Diagnostics
    total_imgs = len(dom.images)
    missing_alt = 0
    modern_imgs = 0
    alt_texts: list[str] = []
    for img in dom.images:
        alt_val = img.get("alt", "").strip()
        if not alt_val:
            missing_alt += 1
        else:
            alt_texts.append(sanitize_agent_text(alt_val, 160))
        src = (img.get("src") or img.get("data-src") or img.get("srcset") or "").lower()
        if any(ext in src for ext in (".webp", ".avif", ".svg", "format=webp", "f_auto")):
            modern_imgs += 1
    modern_ratio = round((modern_imgs / total_imgs) * 100.0, 1) if total_imgs > 0 else 100.0

    target_host = ""
    if source_type == "url":
        target_host = (urllib.parse.urlsplit(target).hostname or "").lower().removeprefix("www.")

    internal_links = 0
    external_links = 0
    cta_samples: list[str] = []
    for href, cls, text in dom.anchors:
        if href.startswith(("/", "#", "./", "../")):
            internal_links += 1
        elif href.startswith(("http://", "https://")):
            link_host = (urllib.parse.urlsplit(href).hostname or "").lower().removeprefix("www.")
            if target_host and link_host == target_host:
                internal_links += 1
            else:
                external_links += 1
        if text and (CTA_KEYWORDS.search(text) or "btn" in cls.lower() or "cta" in cls.lower()):
            clean_cta = sanitize_agent_text(text, 48)
            if clean_cta and clean_cta not in cta_samples:
                cta_samples.append(clean_cta)

    for b_txt in dom.buttons:
        clean_b = sanitize_agent_text(b_txt, 48)
        if clean_b and (CTA_KEYWORDS.search(clean_b) or len(clean_b) <= 32):
            if clean_b not in cta_samples:
                cta_samples.append(clean_b)

    visible_text = sanitize_agent_text(" ".join(dom.visible_text_parts), max_len=120_000)
    visible_words = len(visible_text.split())

    ui_audit = UiUxAudit(
        has_viewport_meta=has_viewport,
        total_images=total_imgs,
        images_missing_alt=missing_alt,
        modern_image_ratio=modern_ratio,
        cta_elements_count=len(cta_samples),
        cta_samples=cta_samples[:6],
        internal_links=internal_links,
        external_links=external_links,
        word_count=visible_words,
    )

    qa_headings = sum(1 for h in h2_list + dom.headings["h3"] if "?" in h)
    faq_blocks = qa_headings + dom.details_count + (1 if schema_summary.has_faq_schema else 0)
    geo = GeoReadiness(faq_or_qa_blocks=faq_blocks)

    # Extract real body keyword density & placement matrix
    top_keywords, top_phrases = _extract_keywords_and_phrases(
        visible_text=visible_text,
        title_text=title_raw,
        meta_desc_text=meta_desc_raw,
        h1_texts=h1_list,
        h2_texts=h2_list,
        alt_texts=alt_texts,
        total_words=visible_words,
    )

    inferred_kw = [k.keyword for k in top_keywords[:6]] or _infer_keywords(
        [title_raw, meta_desc_raw] + h1_list + h2_list[:5]
    )
    inferred_niche = " ".join(inferred_kw[:3])

    autopsy = PageAutopsy(
        target=target,
        source_type=source_type,
        fetch_status="ok",
        inferred_niche=inferred_niche,
        inferred_keywords=inferred_kw,
        top_keywords=top_keywords,
        top_phrases=top_phrases,
        title=title_metric,
        meta_description=meta_desc_metric,
        canonical_url=canonical_url,
        robots_meta=robots_meta,
        lang=sanitize_agent_text(dom.html_lang, 20),
        hreflang_count=hreflang_count,
        headings=heading_summary,
        schema=schema_summary,
        ads=ads,
        geo=geo,
        ui=ui_audit,
    )
    autopsy.seo_logic = build_seo_logic_breakdown(autopsy)
    autopsy.overall_score = compute_overall_score(autopsy)
    return autopsy


def _extract_keywords_and_phrases(
    visible_text: str,
    title_text: str,
    meta_desc_text: str,
    h1_texts: list[str],
    h2_texts: list[str],
    alt_texts: list[str],
    total_words: int,
) -> tuple[list[KeywordMetric], list[KeywordMetric]]:
    """Computes top single keywords and 2-word phrases with exact density % and placement booleans."""
    corpus_text = " ".join([visible_text, title_text, " ".join(h1_texts), " ".join(h2_texts)])
    tokens = [
        tok for tok in re.findall(r"[a-z][a-z0-9-]{2,}", corpus_text.lower())
        if len(tok) >= 4 and tok not in STOPWORDS and not tok.isdigit()
    ]
    denom = max(total_words, len(tokens), 1)

    t_low = title_text.lower()
    d_low = meta_desc_text.lower()
    h1_low = " ".join(h1_texts).lower()
    h2_low = " ".join(h2_texts).lower()
    first100_low = " ".join(visible_text.lower().split()[:100])
    alt_low = " ".join(alt_texts).lower()

    def _contains(haystack: str, term: str) -> bool:
        return bool(re.search(rf"\b{re.escape(term)}\b", haystack))

    # Single keywords weighted slightly by prominence in Title/H1, sorted by count then placement
    word_counts: dict[str, int] = {}
    for w in tokens:
        word_counts[w] = word_counts.get(w, 0) + 1

    kw_metrics: list[KeywordMetric] = []
    for word, cnt in word_counts.items():
        in_t = _contains(t_low, word)
        in_h1 = _contains(h1_low, word)
        in_d = _contains(d_low, word)
        in_h2 = _contains(h2_low, word)
        in_100 = _contains(first100_low, word)
        in_alt = _contains(alt_low, word)
        kw_metrics.append(
            KeywordMetric(
                keyword=word,
                count=cnt,
                density_pct=round((cnt / denom) * 100.0, 2),
                in_title=in_t,
                in_h1=in_h1,
                in_meta_desc=in_d,
                in_h2=in_h2,
                in_first_100_words=in_100,
                in_image_alt=in_alt,
            )
        )

    kw_metrics.sort(
        key=lambda k: (
            k.count + (3 if k.in_title else 0) + (3 if k.in_h1 else 0) + (2 if k.in_meta_desc else 0),
            k.count,
        ),
        reverse=True,
    )

    # Bigram phrases from visible text + title/headings
    raw_seq = re.findall(r"[a-z][a-z0-9-]{2,}", corpus_text.lower())
    phrase_counts: dict[str, int] = {}
    for i in range(len(raw_seq) - 1):
        a, b = raw_seq[i], raw_seq[i + 1]
        if (
            len(a) >= 4
            and len(b) >= 4
            and a not in STOPWORDS
            and b not in STOPWORDS
            and a != b
        ):
            ph = f"{a} {b}"
            phrase_counts[ph] = phrase_counts.get(ph, 0) + 1

    phrase_metrics: list[KeywordMetric] = []
    for phrase, cnt in phrase_counts.items():
        if cnt < 2 and not _contains(t_low, phrase) and not _contains(h1_low, phrase):
            continue
        phrase_metrics.append(
            KeywordMetric(
                keyword=phrase,
                count=cnt,
                density_pct=round((cnt / denom) * 100.0, 2),
                in_title=_contains(t_low, phrase),
                in_h1=_contains(h1_low, phrase),
                in_meta_desc=_contains(d_low, phrase),
                in_h2=_contains(h2_low, phrase),
                in_first_100_words=_contains(first100_low, phrase),
                in_image_alt=_contains(alt_low, phrase),
            )
        )

    phrase_metrics.sort(
        key=lambda p: (
            p.count + (4 if p.in_title else 0) + (4 if p.in_h1 else 0),
            p.count,
        ),
        reverse=True,
    )

    return kw_metrics[:10], phrase_metrics[:8]


def build_seo_logic_breakdown(autopsy: PageAutopsy) -> SeoLogicBreakdown:
    """Builds a human-readable reverse-engineering breakdown of how this page executes SEO."""
    primary_kw = ""
    placement_score = 0
    best_kw = None
    if autopsy.top_keywords:
        # Prefer top keyword appearing in Title or H1; fallback to #1 keyword
        placed = [k for k in autopsy.top_keywords if k.in_title or k.in_h1]
        best_kw = placed[0] if placed else autopsy.top_keywords[0]
        primary_kw = best_kw.keyword
        zones = [
            best_kw.in_title,
            best_kw.in_h1,
            best_kw.in_meta_desc,
            best_kw.in_h2,
            best_kw.in_first_100_words,
            best_kw.in_image_alt,
        ]
        placement_score = round((sum(1 for z in zones if z) / 6.0) * 100)

    # Title formula explanation
    t_val = autopsy.title.value
    if autopsy.title.char_count == 0:
        title_formula = "Missing <title> tag — zero search snippet signal."
    elif "|" in t_val or "-" in t_val or "–" in t_val:
        title_formula = (
            f"Split-Modifier Pattern ({autopsy.title.char_count}ch, {autopsy.title.status}): "
            f"Front-loads primary value/keyword before separator, brand/qualifier after."
        )
    else:
        title_formula = (
            f"Single-Phrase Headline ({autopsy.title.char_count}ch, {autopsy.title.status}): "
            f"Direct statement without pipe/dash brand split."
        )

    # Heading logic
    if autopsy.headings.h1_count == 1 and autopsy.headings.h2_count >= 3:
        h2_preview = ", ".join(autopsy.headings.h2_topics[:3])
        heading_logic = (
            f"Clean semantic tree: 1x H1 ({autopsy.headings.h1_primary_chars}ch) + "
            f"{autopsy.headings.h2_count}x H2 topic sections ({h2_preview}) + {autopsy.headings.h3_count}x H3s."
        )
    else:
        heading_logic = (
            f"Unstructured heading tree: {autopsy.headings.h1_count}x H1, "
            f"{autopsy.headings.h2_count}x H2, {autopsy.headings.h3_count}x H3."
        )

    # Schema logic
    if autopsy.schema.schema_types:
        schema_logic = (
            f"Ships {autopsy.schema.json_ld_count} JSON-LD block(s): "
            f"{', '.join(autopsy.schema.schema_types[:5])}; "
            f"OG image={'Yes' if autopsy.schema.has_og_image else 'No'}."
        )
    else:
        schema_logic = (
            f"No JSON-LD structured data detected; relies on HTML + "
            f"{len(autopsy.schema.og_tags_present)} OpenGraph tag(s)."
        )

    # Crawl & Internal link logic
    crawl_logic = (
        f"Internal links: {autopsy.ui.internal_links} | External: {autopsy.ui.external_links} | "
        f"Canonical={'Set' if autopsy.canonical_url else 'Missing'} | "
        f"robots.txt={'Yes' if autopsy.has_robots_txt else 'No'} | "
        f"sitemap.xml={'Yes (' + str(autopsy.sitemap_url_estimate) + ' entries)' if autopsy.has_sitemap_xml else 'No'} | "
        f"llms.txt={'Yes' if autopsy.geo.has_llms_txt else 'No'}."
    )

    how_to_apply: list[str] = []
    if primary_kw:
        how_to_apply.append(
            f"Place your target equivalent of '{primary_kw}' in <title> (50-60ch), single <h1>, <meta description> (145-160ch), first 100 words, and hero <img alt>."
        )
    how_to_apply.append(
        f"Target ~{max(600, autopsy.ui.word_count)} words across {max(4, autopsy.headings.h2_count)} scannable <h2> blocks and maintain ~{best_kw.density_pct if best_kw else 1.5}% natural keyword density (1.0%-2.5% sweet spot)."
    )
    if autopsy.schema.schema_types:
        how_to_apply.append(
            f"Replicate their structured data ({', '.join(autopsy.schema.schema_types[:3])}) and add FAQPage JSON-LD to capture rich snippets & AI citations."
        )
    else:
        how_to_apply.append(
            "Beat this competitor by shipping Organization + WebSite + FAQPage JSON-LD and /llms.txt, which they currently lack."
        )

    return SeoLogicBreakdown(
        primary_keyword=primary_kw,
        title_formula=title_formula,
        keyword_placement_score=placement_score,
        heading_logic=heading_logic,
        schema_logic=schema_logic,
        crawl_and_internal_link_logic=crawl_logic,
        how_to_apply=how_to_apply,
    )


def _collect_schema_types(obj: Any, out: list[str]) -> None:
    if isinstance(obj, dict):
        t = obj.get("@type")
        if isinstance(t, str):
            out.append(sanitize_agent_text(t, 60))
        elif isinstance(t, list):
            for item in t:
                if isinstance(item, str):
                    out.append(sanitize_agent_text(item, 60))
        if "@graph" in obj:
            _collect_schema_types(obj["@graph"], out)
        for v in obj.values():
            if isinstance(v, (dict, list)):
                _collect_schema_types(v, out)
    elif isinstance(obj, list):
        for item in obj:
            _collect_schema_types(item, out)


def _detect_ads_and_analytics(html_text: str) -> AdsAndAnalytics:
    lower = html_text.lower()
    meta_pixel = any(
        sig in lower for sig in ("connect.facebook.net", "fbevents.js", "fbq('init'", 'fbq("init"')
    )
    google_ads = any(sig in lower for sig in ("googleadservices.com", "aw-", "google_conversion_id"))
    gtm = "googletagmanager.com/gtm.js" in lower
    ga = "googletagmanager.com/gtag/js" in lower or "google-analytics.com" in lower
    linkedin = "snap.licdn.com" in lower
    tiktok = "analytics.tiktok.com" in lower

    has_paid_pixel = meta_pixel or google_ads or linkedin or tiktok
    strategy = "Paid Ads + SEO" if has_paid_pixel else "Pure Organic SEO"
    return AdsAndAnalytics(
        meta_pixel=meta_pixel,
        google_ads=google_ads,
        google_tag_manager=gtm,
        google_analytics=ga,
        linkedin_insight=linkedin,
        tiktok_pixel=tiktok,
        traffic_strategy=strategy,
    )


def _infer_keywords(texts: list[str]) -> list[str]:
    joined = " ".join(texts).lower()
    joined = re.sub(r"[^a-z0-9\s-]", " ", joined)
    freq: dict[str, int] = {}
    for tok in joined.split():
        if len(tok) >= 4 and tok not in STOPWORDS and not tok.isdigit():
            freq[tok] = freq.get(tok, 0) + 1
    ranked = sorted(freq.items(), key=lambda kv: kv[1], reverse=True)
    return [w for w, _ in ranked[:6]]


def compute_geo_score(autopsy: PageAutopsy) -> int:
    score = 0
    if autopsy.geo.has_llms_txt:
        score += 30
    if autopsy.geo.allows_gptbot and autopsy.geo.allows_claudebot and autopsy.geo.allows_perplexitybot:
        score += 20
    elif autopsy.geo.allows_gptbot or autopsy.geo.allows_perplexitybot:
        score += 10
    if autopsy.schema.has_faq_schema or autopsy.schema.json_ld_count > 0:
        score += 25
    if autopsy.geo.faq_or_qa_blocks >= 3:
        score += 15
    elif autopsy.geo.faq_or_qa_blocks >= 1:
        score += 8
    if autopsy.ui.word_count >= 500:
        score += 10
    return min(score, 100)


def compute_overall_score(autopsy: PageAutopsy) -> int:
    """Computes weighted 0-100 SEO + GEO + UI score."""
    autopsy.geo.geo_score = compute_geo_score(autopsy)
    score = 0

    if autopsy.title.status == "optimal":
        score += 15
    elif autopsy.title.char_count > 0:
        score += 8

    if autopsy.meta_description.status == "optimal":
        score += 15
    elif autopsy.meta_description.char_count > 0:
        score += 8

    if autopsy.headings.h1_count == 1:
        score += 6
    if autopsy.headings.h2_count >= 3:
        score += 5
    elif autopsy.headings.h2_count >= 1:
        score += 3
    if autopsy.ui.word_count >= 450:
        score += 4
    elif autopsy.ui.word_count >= 150:
        score += 2

    if autopsy.schema.json_ld_count > 0:
        score += 8
    if autopsy.schema.has_og_image:
        score += 4
    if autopsy.schema.twitter_card:
        score += 3

    if autopsy.canonical_url:
        score += 3
    if autopsy.ui.has_viewport_meta:
        score += 3
    if autopsy.has_robots_txt:
        score += 3
    if autopsy.has_sitemap_xml:
        score += 3
    if autopsy.lang:
        score += 3

    if autopsy.ui.total_images == 0 or autopsy.ui.images_missing_alt == 0:
        score += 4
    if autopsy.ui.modern_image_ratio >= 50:
        score += 3
    if autopsy.ui.cta_elements_count >= 1:
        score += 3

    score += round((autopsy.geo.geo_score / 100.0) * 15)

    return min(score, 100)
