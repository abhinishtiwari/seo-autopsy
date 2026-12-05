"""Zero-API Niche & Competitor Discovery Engine: Finds top ranking niche sites automatically."""

from __future__ import annotations

import html
import re
import urllib.parse
import urllib.request

from .security import USER_AGENT, validate_public_url

EXCLUDED_MEGA_PLATFORMS = {
    "google.com", "youtube.com", "facebook.com", "instagram.com", "linkedin.com",
    "x.com", "twitter.com", "reddit.com", "wikipedia.org", "amazon.com",
    "pinterest.com", "tiktok.com", "quora.com", "medium.com", "github.com",
    "apple.com", "microsoft.com", "play.google.com",
}

CURATED_NICHE_SEEDS: dict[str, list[str]] = {
    "healthcare": [
        "https://www.mayoclinic.org",
        "https://my.clevelandclinic.org",
        "https://www.healthline.com",
        "https://www.webmd.com",
        "https://www.practo.com",
        "https://www.zocdoc.com",
    ],
    "dental": [
        "https://www.aspendental.com",
        "https://www.tend.com",
        "https://www.pacificoaksdental.com",
        "https://www.colgate.com",
        "https://my.clevelandclinic.org",
    ],
    "saas": [
        "https://linear.app",
        "https://vercel.com",
        "https://stripe.com",
        "https://www.notion.so",
        "https://supabase.com",
    ],
    "ecommerce": [
        "https://www.allbirds.com",
        "https://www.gymshark.com",
        "https://www.warbyparker.com",
        "https://www.glossier.com",
        "https://www.anker.com",
    ],
    "ai": [
        "https://www.perplexity.ai",
        "https://huggingface.co",
        "https://replicate.com",
        "https://cursor.com",
        "https://elevenlabs.io",
    ],
    "fintech": [
        "https://stripe.com",
        "https://wise.com",
        "https://mercury.com",
        "https://ramp.com",
        "https://plaid.com",
    ],
}


def discover_niche_competitors(
    niche_query: str,
    exclude_domain: str = "",
    limit: int = 5,
) -> tuple[list[str], list[str], list[str]]:
    """
    Discovers top `limit` competitor URLs + `expansion_competitors` + `expansion_queries`
    using zero-API search (`ddgs` if available, DuckDuckGo Lite HTML fallback, then curated seeds).
    """
    clean_query = " ".join(niche_query.strip().split())
    if not clean_query:
        return [], [], []

    found_urls: list[str] = []

    # 1. Try duckduckgo-search (`ddgs`) library if installed
    try:
        from duckduckgo_search import DDGS  # type: ignore

        with DDGS() as ddgs:
            results = ddgs.text(f"best {clean_query} websites", max_results=20)
            for item in results or []:
                href = item.get("href") or item.get("link") or ""
                if href:
                    found_urls.append(href)
    except Exception:
        pass

    # 2. Fallback to lightweight DuckDuckGo HTML search if needed
    if len(found_urls) < limit + 3:
        found_urls.extend(_ddg_lite_search(clean_query))

    # 3. Fallback / enrich with curated category seeds if offline or rate-limited
    lowered = clean_query.lower()
    for key, urls in CURATED_NICHE_SEEDS.items():
        if key in lowered or any(tok in key for tok in lowered.split() if len(tok) >= 4):
            found_urls.extend(urls)

    # Deduplicate by root domain & validate SSRF safety
    primary: list[str] = []
    expansion: list[str] = []
    seen_domains: set[str] = set()
    excl = _root_domain(exclude_domain) if exclude_domain else ""

    for raw in found_urls:
        try:
            safe_url = validate_public_url(raw)
        except Exception:
            continue
        dom = _root_domain(safe_url)
        if not dom or dom == excl or dom in seen_domains or dom in EXCLUDED_MEGA_PLATFORMS:
            continue
        seen_domains.add(dom)
        parsed = urllib.parse.urlsplit(safe_url)
        homepage_or_landing = f"{parsed.scheme}://{parsed.netloc}{parsed.path or '/'}"
        if len(primary) < limit:
            primary.append(homepage_or_landing)
        elif len(expansion) < 8:
            expansion.append(homepage_or_landing)

    expansion_queries = [
        f"top {clean_query} platforms",
        f"{clean_query} alternatives comparison",
        f"best {clean_query} services reviews",
        f"{clean_query} faq guide",
    ]
    return primary, expansion, expansion_queries


def _ddg_lite_search(query: str) -> list[str]:
    encoded = urllib.parse.urlencode({"q": query})
    url = f"https://html.duckduckgo.com/html/?{encoded}"
    req = urllib.request.Request(
        url,
        headers={"User-Agent": USER_AGENT, "Accept": "text/html"},
    )
    urls: list[str] = []
    try:
        with urllib.request.urlopen(req, timeout=8.0) as resp:
            body = resp.read(500_000).decode("utf-8", errors="ignore")
        for match in re.findall(r'uddg=([^"&]+)', body):
            decoded = urllib.parse.unquote(html.unescape(match))
            if decoded.startswith(("http://", "https://")):
                urls.append(decoded)
    except Exception:
        pass
    return urls


def _root_domain(url_or_host: str) -> str:
    if "://" not in url_or_host:
        url_or_host = "https://" + url_or_host
    host = (urllib.parse.urlsplit(url_or_host).hostname or "").lower()
    if host.startswith("www."):
        host = host[4:]
    return host
