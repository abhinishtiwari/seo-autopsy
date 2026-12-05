<p align="center">
  <img src="./assets/seo-autopsy-banner.png" alt="SEO Autopsy — Zero-API Local SEO & GEO Reverse-Engineering Skill + MCP Server" width="100%" />
</p>

<h1 align="center">SEO Autopsy</h1>

<p align="center">
  <strong>Zero-API Local SEO & GEO Reverse-Engineering Agent Skill + MCP Server</strong><br/>
  Built for <strong>Antigravity</strong>, <strong>Claude Code</strong>, <strong>Codex</strong>, and direct CLI workflows.
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.10%2B-3776AB?style=for-the-badge&logo=python&logoColor=white" alt="Python 3.10+" />
  <img src="https://img.shields.io/badge/Paid%20APIs-Zero%20Required-10B981?style=for-the-badge" alt="Zero Paid APIs" />
  <img src="https://img.shields.io/badge/Agent%20Skill-Antigravity%20%C2%B7%20Claude%20Code%20%C2%B7%20Codex-0EA5E9?style=for-the-badge" alt="Agent Skill" />
  <img src="https://img.shields.io/badge/MCP%20Server-Stdio%20Ready-8B5CF6?style=for-the-badge" alt="MCP Server" />
  <img src="https://img.shields.io/badge/Output-.docx%20%2B%20.md%20%2B%20Screenshots-F59E0B?style=for-the-badge" alt="DOC + Screenshots" />
</p>

---

**SEO Autopsy** reverse-engineers *why* top-ranking websites capture organic search and AI search (GEO) traffic — without requiring Semrush, Ahrefs, DataForSEO, or paid SERP API keys.

Give it a **live website URL**, a **pre-launch local codebase**, a **custom niche** (auto-discovers top 4–5 competitors), or run it with zero inputs against the built-in **Global Top 50 (default) / Top 100 (`--top 100`)** benchmark across **Global, US, and India** sites. It extracts exact body keywords, density percentages, 6-zone placement matrices, JSON-LD schemas, Paid Ads pixels vs Pure Organic setups, `/llms.txt` readiness, and captures **live annotated screenshots** directly into a ready-to-share **Word (`.docx`) + Markdown (`.md`) Visual Dossier**.

---

## Architecture & 4-Mode Workflow

<p align="center">
  <img src="./assets/seo-autopsy-workflow.png" alt="SEO Autopsy 4-Mode Local Architecture" width="100%" />
</p>

1. **Universal Global Benchmark (Default Top 50 · Optional Top 100):** Benchmarks against [global_top100.json](./skills/seo-autopsy/references/global_top100.json) spanning Global, US, and India websites — explicitly separating **Brand Authority + SEO** giants (`google.com`, `amazon.com`, `flipkart.com`) from **SEO-First Growth** winners (`zapier.com`, `wise.com`, `geeksforgeeks.org`, `cleartax.in`) — while live-crawling 5 showcase leaders for real extracted keywords & screenshots.
2. **Live Website URL (`--url`):** Audits your live site, extracts top keywords & density %, infers your niche, auto-discovers top 4–5 ranking niche competitors, and writes gap fixes + code patches.
3. **Pre-Launch Local Codebase (`--local`):** Audits `index.html`, Next.js `app/layout.tsx`/`page.tsx`, React/JSX/Astro templates, `README.md`, `package.json`, `public/robots.txt`, `sitemap.xml`, and `llms.txt` *before* deployment.
4. **Custom Niche Blueprint (`--niche`):** Auto-discovers top 4–5 standalone ranking websites in any niche (filtering out mega-platforms like Wikipedia, YouTube, Reddit, LinkedIn), audits each live, and surfaces secondary competitors + search expansion queries.

---

## Real Annotated Output Proof

Every live audit can capture a `1440×900` front-page screenshot (automatically using Playwright or zero-install system Chrome/Edge headless) crowned with an **SEO X-Ray Banner** displaying exact scores, `<title>`, `<h1>`, top extracted keywords (`density %` + `[T/H1/D/H2/100w]` zone hits), schemas, and crawl status:

<p align="center">
  <img src="./assets/example-autopsy-screenshot.png" alt="Live Annotated SEO Autopsy Screenshot Example" width="100%" />
</p>

> Above: Actual live annotated capture generated locally by `seo-autopsy` (`stripe.com` — SEO `85/100`, GEO `85/100`, `Pure Organic SEO`, extracted keyword densities, `Organization`/`WebPage`/`Product` JSON-LD, and crawl checks).

---

## Why SEO Autopsy?

| Capability | Paid SEO SaaS / API Wrappers | Prompt-Only `SKILL.md` | **SEO Autopsy** |
| :--- | :--- | :--- | :--- |
| **API Keys / Cost** | $100–$400/mo paid keys | Prompt only | **100% Free, Zero Paid APIs** |
| **Word `.docx` + Markdown Visual Dossier** | Cloud CSV / PDF export | Text only | **`.docx` + `.md` with Embedded Screenshots** |
| **6-Zone Keyword Density & Placement Matrix** | Paid dashboard only | Not extracted | **Count, Density %, Title · H1 · Meta · H2 · Intro · Alt** |
| **Annotated Live Screenshots** | External / Paid | None | **Playwright OR Zero-Install System Chrome/Edge** |
| **Pre-Launch Local Code & README Audit** | Requires live public domain | Manual paste | **Inspects HTML / Next.js / React / Astro + `README.md`** |
| **Global Top 50 (Default) / Top 100 (`--top 100`)** | Generic metrics | None | **Global, US, India + Brand vs SEO-First Split** |
| **Ads Pixel vs Pure Organic Detection** | Paid tools only | None | **Detects Meta Pixel, Google Ads, GTM, TikTok, LinkedIn** |
| **GEO (AI Search) Readiness** | Limited | Manual checklist | **Checks `/llms.txt`, `GPTBot`, `ClaudeBot`, `PerplexityBot`, FAQs** |

---

## Folder-Based Skill & Project Structure

Designed cleanly as a portable folder-based AI Skill (`skills/seo-autopsy/`) backed by a deterministic Python + MCP engine (`src/seo_autopsy/`):

```text
seo-autopsy/
├── assets/
│   ├── seo-autopsy-banner.png          # Hero visual banner
│   ├── seo-autopsy-workflow.png        # 4-Mode architecture diagram
│   └── example-autopsy-screenshot.png  # Live annotated audit capture proof
├── skills/
│   └── seo-autopsy/
│       ├── SKILL.md                    # Word-by-word master prompt & AI routing guide
│       ├── scripts/
│       │   └── run_autopsy.py          # Standalone runner script for agent execution
│       └── references/
│           ├── global_top100.json      # 100-domain Global/US/India SEO & GEO benchmark
│           ├── seo-checklist-and-targets.md  # Keyword zones, density formulas & scoring
│           └── report-template.md      # Exact DOC report sections blueprint
├── src/
│   └── seo_autopsy/
│       ├── analyzer.py                 # Tag, keyword density, 6-zone placement & GEO scorer
│       ├── annotator.py                # Pillow SEO X-Ray screenshot banner compositor
│       ├── benchmarks.py               # Top 50/100 medians & actionable gap generator
│       ├── cli.py                      # Command-line interface (`seo-autopsy`)
│       ├── crawler.py                  # Polite async HTTP/robots/sitemap/llms & screenshotter
│       ├── discover.py                 # Zero-API DuckDuckGo + niche competitor finder
│       ├── doc_builder.py              # Word `.docx` + Markdown `.md` visual report engine
│       ├── engine.py                   # 4-mode pipeline orchestrator
│       ├── local_scanner.py            # Pre-launch HTML/Next.js/React/Astro/README scanner
│       ├── mcp_server.py               # FastMCP + stdlib JSON-RPC 2.0 MCP server (`seo-autopsy-mcp`)
│       ├── models.py                   # Typed metrics models preventing raw HTML leakage
│       └── security.py                 # SSRF IP/scheme blocker, robots.txt & prompt sanitization
├── tests/
│   └── test_seo_autopsy.py             # Automated unit & packaging verification suite
└── pyproject.toml
```

---

## Quick Start

### 1. Install Locally

```bash
git clone https://github.com/abhinishtiwari/seo-autopsy.git
cd seo-autopsy
pip install -e .

# Optional extras: DuckDuckGo search (`duckduckgo-search`), Playwright, and FastMCP
pip install -e ".[full]"
```

*(Note: Screenshots work immediately with Playwright OR your existing local Google Chrome / Microsoft Edge in headless mode.)*

### 2. Install as an Agent Skill (Antigravity · Claude Code · Codex)

Copy or symlink [`skills/seo-autopsy`](./skills/seo-autopsy) into your agent's skill directory:
- **Antigravity:** `.agents/skills/seo-autopsy` (workspace) or `~/.gemini/antigravity/skills/seo-autopsy` (global)
- **Claude Code:** `~/.claude/skills/seo-autopsy`
- **Codex:** `.codex/skills/seo-autopsy`

AI agents read [`skills/seo-autopsy/SKILL.md`](./skills/seo-autopsy/SKILL.md) plus its `references/` and execute [`skills/seo-autopsy/scripts/run_autopsy.py`](./skills/seo-autopsy/scripts/run_autopsy.py) or the MCP tools automatically.

### 3. Connect as a Local MCP Server

Add `seo-autopsy` to your `mcp_config.json`:

```json
{
  "mcpServers": {
    "seo-autopsy": {
      "command": "seo-autopsy-mcp"
    }
  }
}
```

**Exposed MCP Tools:**
- `run_seo_autopsy` — Full 4-mode reverse-engineering run outputting `.docx` + `.md` + annotated screenshots + sanitized JSON
- `audit_single_url` — Polite live inspection of a single public URL (keyword density, schema, pixels, GEO, screenshot)
- `audit_local_codebase` — Pre-launch SEO audit across local HTML/Next.js/React/Astro & `README.md`
- `discover_niche_sites` — Zero-API discovery of top 4–5 ranking niche sites + expansion queries

### 4. CLI Usage Examples

```bash
# 1. Default Universal Global Top 50 + 5 Live Annotated Screenshots -> DOC (.docx + .md)
seo-autopsy --screenshots

# 2. Expand Benchmark to Top 100 (Global, US, India + SEO-First Growth)
seo-autopsy --top 100 --screenshots

# 3. Audit Your Live Website + Auto-Discover Top 4-5 Niche Competitors
seo-autopsy --url "https://yourwebsite.com" --screenshots

# 4. Audit a Pre-Launch Local Project Before Deployment
seo-autopsy --local ./my-nextjs-app --screenshots

# 5. Discover & Audit Top 4-5 Sites in Any Custom Niche
seo-autopsy --niche "fintech" --screenshots

# Or run directly via the skill folder runner without editable install:
python skills/seo-autopsy/scripts/run_autopsy.py --offline --json
```

---

## Inside Every Generated DOC Report (`.docx` + `.md`)

1. **Executive Benchmark Summary:** Overall SEO score, median `<title>` (`50–60`ch) & `<meta description>` (`145–160`ch) targets, Schema/OpenGraph/Sitemap adoption %, and **Pure Organic SEO vs Paid Ads + SEO** breakdown.
2. **Per-Company Live Autopsy, Keywords & Screenshots:** Embedded `*_annotated.png` proof, extracted core tags, top 8 single keywords & top 5 two-word phrases with **Count, Density %, and 6-zone `YES`/`-` placement flags**, plus an **Exact SEO Logic & Application Playbook**.
3. **Prioritized Gap Action Plan:** Actionable `HIGH` / `MEDIUM` / `LOW` fixes comparing current metrics against benchmark leaders.
4. **Ready-to-Paste Implementation Code:** Complete `<head>` Meta/OpenGraph blueprint + Schema.org `@graph` JSON-LD (`Organization`, `WebSite`, `FAQPage`).
5. **Universal Global Top 50 / Top 100 Reference Index:** Full 50-row or 100-row directory mapping Rank, Domain, Region, Ranking Driver, Title/Desc/H1 pattern, JSON-LD Schemas, SEO Moat, and Ads/Organic strategy.

---

## Red-Team Security & Ethical Crawling

- **SSRF Prevention:** `security.py` blocks non-`http(s)` schemes (`file://`, `javascript:`, `data:`), `localhost`, `.local`/`.internal`, RFC1918 LAN IPs, loopback ranges, and `169.254.169.254` cloud metadata endpoints.
- **Strict `robots.txt` Compliance:** Checks `/robots.txt` before auditing and skips `Disallow`ed paths.
- **Zero Anti-Bot / CAPTCHA Bypass:** Automatically skips Cloudflare Turnstile, reCAPTCHA, hCaptcha, and `401`/`403`/`429` challenges cleanly as `bot_protected`.
- **Prompt Injection Defense:** Sanitizes untrusted remote text and strips control characters / suspicious instruction strings (`sanitize_agent_text`) before structured output reaches an AI model.
