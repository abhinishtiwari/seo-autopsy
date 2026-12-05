"""CLI entry point for seo-autopsy (DOC-first visual reports with annotated screenshots & keyword density)."""

from __future__ import annotations

import argparse
import json
import sys

from .engine import run_autopsy


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="seo-autopsy",
        description="Zero-API, local-first SEO & GEO reverse-engineering tool (DOC-first + Annotated Screenshots + Keyword Density).",
    )
    parser.add_argument("--url", default="", help="Live website URL to audit.")
    parser.add_argument(
        "--local",
        default="",
        help="Path to local pre-launch project folder or HTML/JSX/TSX file.",
    )
    parser.add_argument(
        "--niche",
        default="",
        help="Optional niche/category name (e.g. 'fintech') to discover top 4-5 competitors.",
    )
    parser.add_argument(
        "--competitors",
        default="",
        help="Optional comma-separated competitor URLs.",
    )
    parser.add_argument(
        "--top",
        type=int,
        choices=[50, 100],
        default=50,
        help="Universal benchmark scope: 50 (default) or 100 global/US/India & SEO-First websites.",
    )
    parser.add_argument(
        "--live-sample",
        type=int,
        default=5,
        help="In default universal mode, number of Top-50/100 leaders to crawl live for real keyword density & screenshots (default: 5).",
    )
    parser.add_argument(
        "--offline",
        action="store_true",
        help="Skip live network crawls and generate instant offline benchmark report.",
    )
    parser.add_argument(
        "--no-auto-competitors",
        action="store_true",
        help="Skip live SERP discovery when auditing --url or --local.",
    )
    parser.add_argument(
        "--screenshots",
        action="store_true",
        help="Capture annotated live page screenshots (uses Playwright or system Chrome/Edge headless).",
    )
    parser.add_argument(
        "--max-competitors",
        type=int,
        default=5,
        help="Maximum niche competitors to audit (default: 5).",
    )
    parser.add_argument(
        "--output",
        default="reports/seo-autopsy-report.docx",
        help="Output path for the generated report (default: reports/seo-autopsy-report.docx).",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Print sanitized JSON summary to stdout for AI agents.",
    )

    args = parser.parse_args(argv)
    comp_list = [c.strip() for c in args.competitors.split(",") if c.strip()]

    report = run_autopsy(
        url=args.url,
        local_path=args.local,
        niche=args.niche,
        competitors=comp_list,
        auto_competitors=not args.no_auto_competitors,
        output_path=args.output,
        screenshots=args.screenshots,
        max_competitors=max(1, min(args.max_competitors, 10)),
        top_n=args.top,
        live_sample=max(0, min(args.live_sample, 15)),
        offline=args.offline,
    )

    if args.json:
        payload = report.to_agent_json()
        if "benchmark_domains" in payload.get("benchmark_summary", {}):
            domains = payload["benchmark_summary"].pop("benchmark_domains")
            payload["benchmark_summary"]["domains_included_count"] = len(domains)
            payload["benchmark_summary"]["sample_domains"] = [d["domain"] for d in domains[:10]]
        print(json.dumps(payload, indent=2))
    else:
        score = (
            report.target_autopsy.overall_score
            if report.target_autopsy
            else report.benchmark_summary.get("avg_score", 89)
        )
        print(f"[seo-autopsy] Mode: {report.mode} | Scope: Top {args.top} | Live Audited: {len(report.competitor_autopsies)}")
        print(f"[seo-autopsy] Score: {score}/100 | Gaps Found: {len(report.gaps)}")
        if report.report_docx_path:
            print(f"[seo-autopsy] Word DOC Report: {report.report_docx_path}")
        if report.report_md_path:
            print(f"[seo-autopsy] Markdown Visual Dossier: {report.report_md_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
