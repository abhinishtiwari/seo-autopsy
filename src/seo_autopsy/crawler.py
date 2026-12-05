"""Polite Async Crawler + Zero-Install Headless Screenshot Capturer (Playwright or system Chrome/Edge)."""

from __future__ import annotations

import asyncio
import os
import re
import shutil
import subprocess
import time
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any

from .analyzer import analyze_html_document, build_seo_logic_breakdown, compute_overall_score
from .annotator import annotate_screenshot
from .models import PageAutopsy
from .security import USER_AGENT, parse_robots_txt, validate_public_url

try:
    import httpx  # type: ignore
    HAS_HTTPX = True
except ImportError:
    HAS_HTTPX = False

BOT_CHALLENGE_PATTERNS = re.compile(
    r"(cf-turnstile|challenges\.cloudflare\.com|Just a moment\.\.\.|"
    r"Verify you are human|g-recaptcha|h-captcha|Access Denied)",
    re.IGNORECASE,
)


def _find_system_browser() -> str | None:
    """Locates Chrome or Edge on the machine when Playwright is not installed."""
    env_browser = os.environ.get("SEO_AUTOPSY_BROWSER")
    if env_browser and Path(env_browser).is_file():
        return env_browser

    for cmd in ("google-chrome", "chromium", "chromium-browser", "chrome", "msedge"):
        found = shutil.which(cmd)
        if found:
            return found

    win_candidates = [
        Path(os.environ.get("ProgramFiles", r"C:\Program Files")) / "Google" / "Chrome" / "Application" / "chrome.exe",
        Path(os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)")) / "Google" / "Chrome" / "Application" / "chrome.exe",
        Path(os.environ.get("LocalAppData", "")) / "Google" / "Chrome" / "Application" / "chrome.exe",
        Path(os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)")) / "Microsoft" / "Edge" / "Application" / "msedge.exe",
        Path(os.environ.get("ProgramFiles", r"C:\Program Files")) / "Microsoft" / "Edge" / "Application" / "msedge.exe",
    ]
    for p in win_candidates:
        if p.is_file():
            return str(p)
    return None


def _slugify_url(url: str) -> str:
    host = (urllib.parse.urlsplit(url).hostname or "page").lower().removeprefix("www.")
    return re.sub(r"[^a-z0-9.-]+", "_", host).strip("_")


async def _fetch_url_text(url: str, timeout: float = 10.0) -> tuple[int, str, int]:
    """Fetches (status_code, body, elapsed_ms) using httpx if installed, else stdlib urllib."""
    t0 = time.perf_counter()
    headers = {
        "User-Agent": USER_AGENT,
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        "Accept-Language": "en-US,en;q=0.9",
    }
    if HAS_HTTPX:
        async with httpx.AsyncClient(follow_redirects=True, timeout=timeout, headers=headers) as client:
            resp = await client.get(url)
            elapsed = int((time.perf_counter() - t0) * 1000)
            return resp.status_code, resp.text, elapsed

    def _sync_get() -> tuple[int, str, int]:
        req = urllib.request.Request(url, headers=headers)
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                raw = resp.read(1_500_000)
                elapsed_ms = int((time.perf_counter() - t0) * 1000)
                return resp.status, raw.decode("utf-8", errors="ignore"), elapsed_ms
        except urllib.error.HTTPError as e:
            raw = e.read(200_000) if e.fp else b""
            elapsed_ms = int((time.perf_counter() - t0) * 1000)
            return e.code, raw.decode("utf-8", errors="ignore"), elapsed_ms

    return await asyncio.to_thread(_sync_get)


async def audit_live_url(
    raw_url: str,
    capture_screenshots: bool = False,
    screenshot_dir: str = "reports/screenshots",
) -> PageAutopsy:
    """Audits a single public URL politely: checks robots.txt, fetches HTML, sitemaps, llms.txt, and annotated screenshots."""
    url = validate_public_url(raw_url)
    parsed = urllib.parse.urlsplit(url)
    origin = f"{parsed.scheme}://{parsed.netloc}"

    # 1. Fetch & honor robots.txt
    robots_info: dict[str, Any] = {
        "allowed": True,
        "sitemaps": [],
        "allows_gptbot": True,
        "allows_claudebot": True,
        "allows_perplexitybot": True,
    }
    has_robots = False
    try:
        r_status, r_text, _ = await _fetch_url_text(f"{origin}/robots.txt", timeout=6.0)
        if r_status == 200 and len(r_text.strip()) > 5 and "<html" not in r_text[:200].lower():
            has_robots = True
            robots_info = parse_robots_txt(r_text, url)
    except Exception:
        pass

    if not robots_info.get("allowed", True):
        return PageAutopsy(
            target=url,
            source_type="url",
            fetch_status="robots_disallowed",
            has_robots_txt=has_robots,
            notes=["Skipped HTML fetch to strictly respect site robots.txt rules."],
        )

    # 2. Fetch front page HTML
    try:
        status_code, html_text, elapsed_ms = await _fetch_url_text(url, timeout=12.0)
    except Exception as exc:
        return PageAutopsy(
            target=url,
            source_type="url",
            fetch_status="error",
            http_status=0,
            has_robots_txt=has_robots,
            notes=[f"Connection failed: {type(exc).__name__}"],
        )

    if status_code in (401, 403, 429, 503) or (
        status_code >= 400 and BOT_CHALLENGE_PATTERNS.search(html_text[:8000])
    ) or (len(html_text) < 6000 and BOT_CHALLENGE_PATTERNS.search(html_text)):
        return PageAutopsy(
            target=url,
            source_type="url",
            fetch_status="bot_protected",
            http_status=status_code,
            has_robots_txt=has_robots,
            notes=[
                f"Protected by anti-bot challenge (HTTP {status_code}). Skipped cleanly without bypassing."
            ],
        )

    autopsy = analyze_html_document(html_text, target=url, source_type="url")
    autopsy.http_status = status_code
    autopsy.ui.response_time_ms = elapsed_ms
    autopsy.has_robots_txt = has_robots
    autopsy.geo.allows_gptbot = bool(robots_info["allows_gptbot"])
    autopsy.geo.allows_claudebot = bool(robots_info["allows_claudebot"])
    autopsy.geo.allows_perplexitybot = bool(robots_info["allows_perplexitybot"])

    # 3. Check sitemap.xml & llms.txt in parallel
    sitemap_candidates = list(robots_info.get("sitemaps", [])) or [f"{origin}/sitemap.xml"]
    sitemap_url = sitemap_candidates[0]

    async def _probe_sitemap() -> tuple[bool, int]:
        try:
            st, body, _ = await _fetch_url_text(validate_public_url(sitemap_url), timeout=6.0)
            if st == 200 and ("<urlset" in body or "<sitemapindex" in body):
                return True, body.count("<loc>")
        except Exception:
            pass
        return False, 0

    async def _probe_llms_txt() -> bool:
        try:
            st, body, _ = await _fetch_url_text(f"{origin}/llms.txt", timeout=5.0)
            return st == 200 and len(body.strip()) > 20 and "<html" not in body[:200].lower()
        except Exception:
            return False

    (has_sm, sm_count), has_llms = await asyncio.gather(_probe_sitemap(), _probe_llms_txt())
    autopsy.has_sitemap_xml = has_sm
    autopsy.sitemap_url_estimate = sm_count
    autopsy.geo.has_llms_txt = has_llms

    # Recompute SEO logic and overall score now that crawl/GEO flags are known
    autopsy.seo_logic = build_seo_logic_breakdown(autopsy)
    autopsy.overall_score = compute_overall_score(autopsy)

    # 4. Capture real live screenshot + SEO annotation overlay
    if capture_screenshots:
        shot_root = Path(screenshot_dir).expanduser().resolve()
        shot_root.mkdir(parents=True, exist_ok=True)
        slug = _slugify_url(url)
        raw_png = shot_root / f"{slug}_raw.png"
        ann_png = shot_root / f"{slug}_annotated.png"

        saved_raw = await _capture_screenshot(url, raw_png)
        autopsy.raw_screenshot_path = saved_raw
        if saved_raw:
            annotated = annotate_screenshot(saved_raw, autopsy, str(ann_png))
            autopsy.annotated_screenshot_path = annotated

    return autopsy


async def audit_multiple_urls(
    urls: list[str],
    capture_screenshots_limit: int = 5,
    concurrency: int = 4,
    screenshot_dir: str = "reports/screenshots",
) -> list[PageAutopsy]:
    """Audits multiple URLs with polite concurrency caps so neither target servers nor user RAM spike."""
    sem = asyncio.Semaphore(concurrency)

    async def _worker(idx: int, u: str) -> PageAutopsy:
        async with sem:
            if idx > 0:
                await asyncio.sleep(0.25)
            return await audit_live_url(
                u,
                capture_screenshots=(idx < capture_screenshots_limit),
                screenshot_dir=screenshot_dir,
            )

    return await asyncio.gather(*[_worker(i, u) for i, u in enumerate(urls)])


async def _capture_screenshot(url: str, raw_png_path: Path) -> str:
    """Tries Playwright first; falls back automatically to zero-install system Chrome/Edge headless."""
    try:
        from playwright.async_api import async_playwright  # type: ignore

        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=True)
            try:
                desk_ctx = await browser.new_context(
                    viewport={"width": 1440, "height": 900},
                    user_agent=USER_AGENT,
                )
                desk_page = await desk_ctx.new_page()
                await desk_page.goto(url, wait_until="domcontentloaded", timeout=12000)
                desk_bytes = await desk_page.screenshot(type="png", full_page=False)
                raw_png_path.write_bytes(desk_bytes)
                await desk_ctx.close()
                return str(raw_png_path)
            finally:
                await browser.close()
    except Exception:
        pass

    # Fallback: system Chrome / Edge headless screenshot (no extra pip packages required)
    browser_exe = _find_system_browser()
    if not browser_exe:
        return ""

    def _run_headless() -> str:
        import tempfile

        with tempfile.TemporaryDirectory() as profile_dir:
            cmd = [
                browser_exe,
                "--headless=new",
                "--disable-gpu",
                "--no-first-run",
                "--no-default-browser-check",
                "--hide-scrollbars",
                "--window-size=1440,900",
                "--virtual-time-budget=8000",
                f"--user-data-dir={profile_dir}",
                f"--screenshot={raw_png_path}",
                url,
            ]
            try:
                subprocess.run(
                    cmd,
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                    timeout=22,
                    check=False,
                )
            except Exception:
                return ""

        if raw_png_path.is_file() and raw_png_path.stat().st_size > 1000:
            return str(raw_png_path)
        return ""

    return await asyncio.to_thread(_run_headless)
