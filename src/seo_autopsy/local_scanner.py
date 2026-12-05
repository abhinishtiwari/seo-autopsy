"""Pre-Launch Local Codebase Scanner: Audits HTML, Next.js, React/JSX, Astro, and README files before deployment."""

from __future__ import annotations

import json
import re
from pathlib import Path

from .analyzer import analyze_html_document
from .models import PageAutopsy, TagMetric
from .security import sanitize_agent_text

STOPWORDS = {
    "the", "and", "for", "with", "that", "this", "from", "your", "into", "about",
    "build", "built", "using", "project", "app", "application", "website", "web",
    "install", "getting", "started", "readme", "license", "run", "local", "development",
}


def scan_local_project(project_path: str) -> PageAutopsy:
    """Scans a local folder or HTML/JSX/TSX file to audit pre-launch SEO and infer its niche."""
    root = Path(project_path).expanduser().resolve()
    if not root.exists():
        raise FileNotFoundError(f"Local path does not exist: {root}")

    if root.is_file():
        html_content = root.read_text(encoding="utf-8", errors="ignore")
        autopsy = analyze_html_document(html_content, target=str(root), source_type="local_code")
        autopsy.notes.append("Scanned single local file before deployment.")
        return autopsy

    # 1. Discover key entry templates (index.html, Next.js layout/page, Astro/Svelte/Vue)
    candidate_files: list[Path] = []
    priority_globs = [
        "index.html",
        "public/index.html",
        "src/index.html",
        "app/layout.tsx",
        "app/layout.jsx",
        "src/app/layout.tsx",
        "src/app/layout.jsx",
        "app/page.tsx",
        "app/page.jsx",
        "src/app/page.tsx",
        "src/app/page.jsx",
        "pages/index.tsx",
        "pages/index.jsx",
        "src/pages/index.tsx",
        "src/pages/index.astro",
    ]
    for pattern in priority_globs:
        match = root / pattern
        if match.is_file():
            candidate_files.append(match)

    if not candidate_files:
        for ext in ("*.html", "*.tsx", "*.jsx", "*.astro", "*.vue"):
            found = [
                p for p in root.rglob(ext)
                if "node_modules" not in p.parts and ".next" not in p.parts and "dist" not in p.parts
            ]
            candidate_files.extend(found[:4])

    combined_html = "\n".join(
        f.read_text(encoding="utf-8", errors="ignore") for f in candidate_files[:5]
    )

    autopsy = analyze_html_document(
        combined_html or "<html></html>",
        target=str(root),
        source_type="local_code",
    )

    # 2. Parse Next.js / Metadata objects if standard <title>/<meta> weren't raw HTML
    if autopsy.title.status == "missing" and combined_html:
        nextjs_title = re.search(r"""title\s*:\s*['"`]([^'"`]{3,120})['"`]""", combined_html)
        if nextjs_title:
            autopsy.title = TagMetric.evaluate(nextjs_title.group(1), 50, 60)

    if autopsy.meta_description.status == "missing" and combined_html:
        nextjs_desc = re.search(r"""description\s*:\s*['"`]([^'"`]{10,300})['"`]""", combined_html)
        if nextjs_desc:
            autopsy.meta_description = TagMetric.evaluate(nextjs_desc.group(1), 145, 160)

    # 3. Check static public SEO & GEO assets
    for pub_dir in (root / "public", root / "static", root):
        if (pub_dir / "robots.txt").is_file() or (root / "app" / "robots.ts").is_file():
            autopsy.has_robots_txt = True
        if (pub_dir / "sitemap.xml").is_file() or (root / "app" / "sitemap.ts").is_file():
            autopsy.has_sitemap_xml = True
        if (pub_dir / "llms.txt").is_file():
            autopsy.geo.has_llms_txt = True

    # 4. Read README.md & package.json to understand what the pre-launch website does
    readme_text = ""
    for readme_name in ("README.md", "readme.md", "README.txt"):
        rp = root / readme_name
        if rp.is_file():
            readme_text = rp.read_text(encoding="utf-8", errors="ignore")[:4000]
            break

    pkg_desc = ""
    pkg_keywords: list[str] = []
    pkg_file = root / "package.json"
    if pkg_file.is_file():
        try:
            pkg = json.loads(pkg_file.read_text(encoding="utf-8", errors="ignore"))
            pkg_desc = str(pkg.get("description", ""))
            pkg_keywords = [str(k) for k in pkg.get("keywords", []) if isinstance(k, str)]
        except Exception:
            pass

    if not autopsy.inferred_niche:
        inferred_words = _extract_topic_keywords(
            " ".join([autopsy.title.value, " ".join(autopsy.headings.h1_texts), pkg_desc, readme_text])
        )
        all_kw = list(dict.fromkeys(pkg_keywords + inferred_words))[:6]
        autopsy.inferred_keywords = all_kw
        autopsy.inferred_niche = " ".join(all_kw[:3]) if all_kw else root.name.replace("-", " ")

    autopsy.notes.append(
        f"Pre-launch local scan completed ({len(candidate_files)} template files inspected)."
    )
    from .analyzer import compute_overall_score
    autopsy.overall_score = compute_overall_score(autopsy)
    return autopsy


def _extract_topic_keywords(text: str) -> list[str]:
    clean = sanitize_agent_text(text, max_len=1500).lower()
    clean = re.sub(r"`[^`]*`|https?://\S+|[^a-z0-9\s-]", " ", clean)
    freq: dict[str, int] = {}
    for token in clean.split():
        if len(token) >= 4 and token not in STOPWORDS and not token.isdigit():
            freq[token] = freq.get(token, 0) + 1
    ranked = sorted(freq.items(), key=lambda kv: kv[1], reverse=True)
    return [w for w, _ in ranked[:8]]
