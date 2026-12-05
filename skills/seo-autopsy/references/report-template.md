# Word-by-Word DOC Report Blueprint (`.docx` + `.md`)

Both `render_docx_report()` and `render_markdown_doc()` in `src/seo_autopsy/doc_builder.py` write the following exact structure. When presenting findings in chat alongside the generated files, mirror these sections faithfully using ONLY verified tool metrics.

---

## Section 1 — Executive Benchmark Summary
- **Header Metadata:** Run mode (`live_url`, `local_prelaunch`, `niche_blueprint`, `global_top50_default`, or `global_top100_default`), UTC timestamp, benchmark scope label.
- **Summary Metrics:**
  - Target Score vs Benchmark Average Score (`/100`)
  - Median `<title>` character count (vs ideal `50–60ch`) and `<meta description>` character count (vs ideal `145–160ch`)
  - JSON-LD Schema adoption %, OpenGraph adoption %, `sitemap.xml` presence %
  - Traffic Strategy split: **Pure Organic SEO %** vs **Paid Ads (Meta/Google) + SEO %**
  - Top observed Schema `@type`s (e.g., `Organization`, `WebSite`, `FAQPage`, `BreadcrumbList`, `SoftwareApplication`)

---

## Section 2 — Per-Company Live SEO Autopsy, Keywords & Annotated Screenshots
Repeated for `YOUR SITE` (when `--url` or `--local` is supplied) followed by every live-audited `LIVE BENCHMARK / COMPETITOR` site:

1. **Status Strip:** `fetch_status` + `http_status`, Overall SEO Score (`/100`), GEO Score (`/100`), Strategy (`Pure Organic SEO` vs `Paid Ads + SEO`).
   - *(If `bot_protected` or `robots_disallowed`, record the clean skip note without bypassing.)*
2. **Embedded Live Annotated Screenshot (`*_annotated.png`):**
   - Visual `1280px`-wide live front-page capture crowned with a dark-navy SEO X-Ray overlay displaying domain scores, `<title>`, `<h1>` + `H2` count, top keywords (`density% [zones]`), schemas, crawl flags, and primary takeaway.
3. **Exact Extracted SEO Tags & Technical Signals Table:**
   - `<title>` string, exact character count, and status
   - `<meta description>` string, exact character count, and status
   - `<h1>` text, character count, and total `<h1>` count
   - `<h2>` total count and top `6` `<h2>` topics
   - JSON-LD schema types
   - Canonical URL, Internal Link count, External Link count, Word Count
   - `robots.txt`, `sitemap.xml` (+ URL estimate), `/llms.txt`, `GPTBot` status
   - Total Images, Missing `alt` count, Modern `WebP/AVIF/SVG %`, Top CTA labels
4. **Extracted SEO Keywords, Density % & Exact Placement Matrix (Top 8 Single Keywords):**
   - Columns: `Keyword | Count | Density % | Title | H1 | Meta | H2 | 1st 100w | Alt` (`YES` or `-`)
5. **Top Two-Word SEO Keyphrases (Top 5 Bigrams):**
   - Same exact placement matrix for multi-word commercial/informational phrases
6. **Exact SEO Logic & How You Apply It:**
   - Primary keyword detected + Placement Score (`0–100`)
   - Title formula pattern (`Split-Modifier Pattern` vs `Single-Phrase Headline` vs `Missing`)
   - Heading & topic architecture summary
   - Schema logic summary
   - Crawl & internal link logic summary
   - Actionable bullet takeaways with concrete word counts, density %, and schema targets

---

## Section 3 — Prioritized Gap Action Plan (`HIGH` / `MEDIUM` / `LOW`)
4-column actionable remediation table:
- `Priority` (`HIGH` / `MEDIUM` / `LOW`)
- `Category & Gap` (`Meta Tags`, `Content & Headings`, `Schema`, `UI & Speed`, `GEO & AI Search`, `Ads vs Organic`)
- `Current vs Benchmark` (exact observed number vs competitor/global standard)
- `Exact Action to Apply` (word-for-word fix to implement)

---

## Section 4 — Ready-to-Paste Implementation Code
1. **Recommended `<head>` Meta & OpenGraph Block:** Valid HTML `<title>` (`<=58ch`), `<meta name="description">` (`<=156ch`), `viewport`, `canonical`, `og:*`, and `twitter:card`.
2. **Recommended JSON-LD `@graph` Block:** Valid Schema.org JSON-LD combining `Organization`, `WebSite`, and `FAQPage` Q&A pairs tailored to the inferred niche/brand.

---

## Section 5 — Universal Global Top 50 / Top 100 Reference Index *(Universal Modes Only)*
Complete 6-column benchmark index (`50` rows by default, `100` rows when `--top 100` is passed) separating **Brand Authority + SEO** giants from **SEO-First Growth** sites across **Global, US, and India**:
- `Rank` | `Domain (Region · Category)` | `Driver` | `Title / Desc Chars & H1 Pattern` | `JSON-LD Schemas` | `Why It Ranks (SEO Moat) [Strategy]`

---

## Additional Agent JSON Fields (MCP / `--json` Output)
When operating on `--url`, `--local`, or `--niche`, the engine also returns:
- `explore_more_competitors`: Up to 8 secondary niche domains to audit next
- `explore_more_queries`: 4 ready-to-run search expansion queries (`top <niche> platforms`, `<niche> alternatives comparison`, `best <niche> services reviews`, `<niche> faq guide`)
