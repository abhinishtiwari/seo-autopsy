# SEO & GEO Targets, Extraction Math, and Scoring Reference

This reference documents the exact thresholds, keyword extraction formulas, pixel signatures, and scoring weights implemented in `src/seo_autopsy/`.

---

## 1. Where SEO Keywords Live (6 Placement Zones & Weights)

For every audited page, `analyze_html_document()` checks whether each extracted keyword or 2-word phrase appears in 6 structural zones using whole-word boundary matching (`\b<term>\b`).

The primary keyword's **Keyword Placement Score (`0–100`)** comes directly from counting how many of the 6 zones contain it (`round((zones_hit / 6) * 100)`). Practical weight priority for remediation order:

| Zone | HTML Location | Priority Weight | What Good Looks Like |
| :--- | :--- | :---: | :--- |
| **1. `<title>` Tag** | `<head><title>` | Highest (`25%` focus) | Keyword placed in the first 3 words inside a `50–60` char Split-Modifier formula (`Primary Keyword | Benefit – Brand`). |
| **2. `<h1>` Headline** | First `<h1>` above fold | Highest (`25%` focus) | Exactly `1` `<h1>` (`38–58` chars) containing the primary keyword cleanly for human readers. |
| **3. `<meta description>`** | `<meta name="description">` | High (`20%` focus) | `145–160` chars with the primary keyword once, one trust proof, and one action verb. |
| **4. First 100 Words** | Early visible `<body>` text | Medium-High (`15%` focus) | Primary keyword appears naturally within the opening 100 visible words. |
| **5. `<h2>` Subheadings** | `<h2>` section headings | Medium (`10%` focus) | `5–7` `<h2>` blocks covering secondary keywords, comparisons, use cases, and FAQs. |
| **6. Image `alt` Text** | `<img alt="...">` | Supporting (`5%` focus) | Hero and product images include concise descriptive `alt` text containing topic keywords naturally. |

---

## 2. How Keywords & Density % Are Extracted

`extract_keyword_metrics()` extracts real words directly from visible rendered copy (skipping `<script>`, `<style>`, `<noscript>`, `<svg>`, `<template>`) combined with `<title>`, `<h1>`, and `<h2>` text:

1. **Tokenization:** Lowercase regex `[a-z][a-z0-9-]{2,}`, minimum length `4`, excluding digits and common English/UI stopwords.
2. **Denominator:** `denom = max(total_visible_words, total_filtered_tokens, 1)`.
3. **Density Formula:** `density_pct = round((count / denom) * 100.0, 2)`.
4. **Top Keywords Ranking:** Top `10` single words sorted by `count + (3 if in_title else 0) + (3 if in_h1 else 0) + (2 if in_meta_desc else 0)`.
5. **Top 2-Word Keyphrases (Bigrams):** Consecutive non-stopword pairs (`len >= 4`, `a != b`), kept when `count >= 2` or present in `<title>` / `<h1>`, sorted by `count + (4 if in_title else 0) + (4 if in_h1 else 0)`. Top `8` kept in JSON (`5` shown in DOC tables).

### Keyword Density Decision Bands ("How Much SEO")

| Observed Density | Diagnosis | Exact Fix |
| :--- | :--- | :--- |
| **`< 0.5%`** | Weak / Under-optimized | Add keyword naturally into `<h1>`, first 100 words, one `<h2>`, and summary paragraph. |
| **`1.0% – 2.5%`** | **Target Sweet Spot** | Maintain current balance across headings and copy; expand with 2-word keyphrases instead of repeating one word. |
| **`2.6% – 3.5%`** | Borderline Heavy | Replace repetitive instances with synonyms and specific subtopic phrases. |
| **`> 3.5%`** | Over-Stuffed Risk | Trim redundant mentions from body/alt attributes; keep copy natural and scannable. |

---

## 3. Exact Quantitative SEO & UI Targets

| Signal | Optimal Target | Code Evaluation Logic |
| :--- | :--- | :--- |
| **`<title>` length** | **`50–60` chars** | `optimal` (`50–60`), `too_short` (`<50`), `too_long` (`>60`), `missing` (`0`) |
| **`<meta description>` length** | **`145–160` chars** | `optimal` (`145–160`), `too_short` (`<145`), `too_long` (`>160`), `missing` (`0`) |
| **`<h1>` count & length** | **Strictly `1` `<h1>` (`38–58` chars)** | `hierarchy_valid` requires `h1_count == 1` and `h2_count >= 1` |
| **`<h2>` topic blocks** | **`5–7` sections** (`>=3` full credit) | `3+` H2s gives full heading depth points; benchmark median is `6` |
| **Landing page word count** | **`600–920+` words** (`>=450` full score) | Benchmark SEO-First median is `920` visible words |
| **JSON-LD structured data** | **`Organization` + `WebSite` + `FAQPage`** | Parsed from `<script type="application/ld+json">` `@type` & `@graph` |
| **Social tags** | **`og:image` (`1200x630`) + `twitter:card`** | Checked via OpenGraph `<meta property="og:*">` and `twitter:card` |
| **Technical crawlability** | **`canonical`, `viewport`, `lang`, `robots.txt`, `sitemap.xml`** | Live `robots.txt` + `sitemap.xml` HTTP probes or `public/` file checks |
| **Image hygiene & CTA** | **`0` missing `alt`, `>=50%` WebP/AVIF/SVG, `>=1` CTA** | Counts `<img>` without `alt`, modern image extensions, buttons / `btn`/`cta` links |

---

## 4. Exact Scoring Formulas (`0–100`)

### A. GEO (AI Search Readiness) Score — `compute_geo_score()` (`max 100`)
- `/llms.txt` present: **+30**
- `GPTBot`, `ClaudeBot`, AND `PerplexityBot` all allowed in `robots.txt`: **+20** (if partial: **+10**)
- `FAQPage` or any JSON-LD schema present: **+25**
- FAQ / Q&A heading blocks (`?` or `faq`/`how`/`what`/`why`/`cost`/`price`): **`>=3` = +15**, **`1–2` = +8**
- Word count `>= 500`: **+10**

### B. Overall SEO Score — `compute_overall_score()` (`max 100`)
- `<title>`: `optimal` (`50–60`ch) = **+15** | non-empty = **+8**
- `<meta description>`: `optimal` (`145–160`ch) = **+15** | non-empty = **+8**
- `<h1>` count == 1: **+6**
- `<h2>` count: `>=3` = **+5** | `1–2` = **+3**
- Visible word count: `>=450` = **+4** | `150–449` = **+2**
- JSON-LD `> 0`: **+8**
- `og:image` present: **+4**
- `twitter:card` present: **+3**
- `<link rel="canonical">`: **+3** | `<meta name="viewport">`: **+3** | `<html lang>`: **+3**
- `robots.txt`: **+3** | `sitemap.xml`: **+3**
- Zero images missing `alt` (or 0 images): **+4**
- Modern images (`WebP`/`AVIF`/`SVG`) `>= 50%`: **+3**
- CTA elements `>= 1`: **+3**
- GEO contribution: **`round((geo_score / 100) * 15)`** (up to **+15**)

---

## 5. Paid Ads vs Pure Organic Pixel Signatures (`_detect_ads_and_analytics`)

A site is classified as **`Paid Ads + SEO`** if any paid ad pixel is detected, otherwise **`Pure Organic SEO`**:
- **Meta Pixel:** `connect.facebook.net`, `fbevents.js`, `fbq('init'`
- **Google Ads:** `googleadservices.com`, `aw-`, `google_conversion_id`
- **LinkedIn Insight:** `snap.licdn.com`
- **TikTok Pixel:** `analytics.tiktok.com`
- *(Telemetry also records Google Tag Manager `googletagmanager.com/gtm.js` and Google Analytics `gtag/js` / `google-analytics.com` separately.)*
