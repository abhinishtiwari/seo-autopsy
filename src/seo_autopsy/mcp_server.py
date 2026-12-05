"""Local Zero-API MCP Server for Antigravity, Claude Code, and Codex."""

from __future__ import annotations

import json
import sys
from typing import Any

from .crawler import audit_live_url
from .discover import discover_niche_competitors
from .engine import run_autopsy_async
from .local_scanner import scan_local_project


async def tool_run_seo_autopsy(
    url: str = "",
    local_path: str = "",
    niche: str = "",
    competitors: list[str] | None = None,
    screenshots: bool = True,
    output_path: str = "reports/seo-autopsy-report.docx",
    top_n: int = 50,
    live_sample: int = 5,
    offline: bool = False,
) -> dict[str, Any]:
    report = await run_autopsy_async(
        url=url,
        local_path=local_path,
        niche=niche,
        competitors=competitors or [],
        auto_competitors=True,
        output_path=output_path,
        screenshots=screenshots,
        top_n=100 if top_n == 100 else 50,
        live_sample=live_sample,
        offline=offline,
    )
    payload = report.to_agent_json()
    if "benchmark_domains" in payload.get("benchmark_summary", {}):
        domains = payload["benchmark_summary"].pop("benchmark_domains")
        payload["benchmark_summary"]["domains_included_count"] = len(domains)
    return payload


async def tool_audit_single_url(url: str, screenshots: bool = True) -> dict[str, Any]:
    autopsy = await audit_live_url(url, capture_screenshots=screenshots)
    return autopsy.to_dict()


def tool_audit_local_codebase(local_path: str) -> dict[str, Any]:
    autopsy = scan_local_project(local_path)
    return autopsy.to_dict()


def tool_discover_niche_sites(niche: str, limit: int = 5) -> dict[str, Any]:
    primary, expansion, queries = discover_niche_competitors(niche, limit=limit)
    return {
        "niche": niche,
        "top_competitors": primary,
        "explore_more_competitors": expansion,
        "suggested_queries": queries,
    }


def _run_fastmcp() -> bool:
    try:
        from mcp.server.fastmcp import FastMCP  # type: ignore
    except ImportError:
        return False

    mcp = FastMCP("seo-autopsy")

    @mcp.tool()
    async def run_seo_autopsy(
        url: str = "",
        local_path: str = "",
        niche: str = "",
        competitors: list[str] | None = None,
        screenshots: bool = True,
        output_path: str = "reports/seo-autopsy-report.docx",
        top_n: int = 50,
        live_sample: int = 5,
        offline: bool = False,
    ) -> dict[str, Any]:
        """Run zero-API SEO & GEO reverse-engineering autopsy and generate DOCX/Markdown visual report with annotated screenshots & keyword density."""
        return await tool_run_seo_autopsy(
            url, local_path, niche, competitors, screenshots, output_path, top_n, live_sample, offline
        )

    @mcp.tool()
    async def audit_single_url(url: str, screenshots: bool = True) -> dict[str, Any]:
        """Politely audit a single public URL (honors robots.txt, extracts keyword density/placement, schema, pixels, GEO, and annotated screenshot)."""
        return await tool_audit_single_url(url, screenshots)

    @mcp.tool()
    def audit_local_codebase(local_path: str) -> dict[str, Any]:
        """Scan pre-launch local HTML/Next.js/React codebase and README.md before deployment."""
        return tool_audit_local_codebase(local_path)

    @mcp.tool()
    def discover_niche_sites(niche: str, limit: int = 5) -> dict[str, Any]:
        """Discover top 4-5 ranking websites in a custom niche plus expansion suggestions."""
        return tool_discover_niche_sites(niche, limit)

    mcp.run()
    return True


def _run_jsonrpc_fallback() -> None:
    """Minimal stdio JSON-RPC 2.0 MCP server fallback when `mcp` package isn't installed."""
    import asyncio

    tools_spec = [
        {
            "name": "run_seo_autopsy",
            "description": "Run zero-API SEO & GEO reverse-engineering autopsy and generate DOCX/Markdown visual report with annotated screenshots & keyword density.",
            "inputSchema": {
                "type": "object",
                "properties": {
                    "url": {"type": "string"},
                    "local_path": {"type": "string"},
                    "niche": {"type": "string"},
                    "competitors": {"type": "array", "items": {"type": "string"}},
                    "screenshots": {"type": "boolean", "default": True},
                    "output_path": {"type": "string"},
                    "top_n": {"type": "integer", "enum": [50, 100], "default": 50},
                    "live_sample": {"type": "integer", "default": 5},
                    "offline": {"type": "boolean", "default": False},
                },
            },
        },
        {
            "name": "audit_single_url",
            "description": "Politely audit a single public URL for SEO, Keyword Density, Schema, Ads Pixels, and GEO.",
            "inputSchema": {
                "type": "object",
                "properties": {"url": {"type": "string"}, "screenshots": {"type": "boolean"}},
                "required": ["url"],
            },
        },
        {
            "name": "audit_local_codebase",
            "description": "Scan local pre-launch website code and README.md before deployment.",
            "inputSchema": {
                "type": "object",
                "properties": {"local_path": {"type": "string"}},
                "required": ["local_path"],
            },
        },
        {
            "name": "discover_niche_sites",
            "description": "Discover top 4-5 ranking websites in a niche without paid APIs.",
            "inputSchema": {
                "type": "object",
                "properties": {"niche": {"type": "string"}, "limit": {"type": "integer"}},
                "required": ["niche"],
            },
        },
    ]

    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        req = json.loads(line)
        req_id = req.get("id")
        method = req.get("method", "")
        params = req.get("params", {}) or {}

        if method == "initialize":
            res = {
                "protocolVersion": "2024-11-05",
                "capabilities": {"tools": {}},
                "serverInfo": {"name": "seo-autopsy", "version": "0.1.0"},
            }
        elif method == "tools/list":
            res = {"tools": tools_spec}
        elif method == "tools/call":
            name = params.get("name")
            args = params.get("arguments", {}) or {}
            if name == "run_seo_autopsy":
                payload = asyncio.run(tool_run_seo_autopsy(**args))
            elif name == "audit_single_url":
                payload = asyncio.run(tool_audit_single_url(**args))
            elif name == "audit_local_codebase":
                payload = tool_audit_local_codebase(**args)
            elif name == "discover_niche_sites":
                payload = tool_discover_niche_sites(**args)
            else:
                payload = {"error": f"Unknown tool: {name}"}
            res = {"content": [{"type": "text", "text": json.dumps(payload, indent=2)}]}
        elif req_id is None:
            continue
        else:
            res = {}

        if req_id is not None:
            sys.stdout.write(json.dumps({"jsonrpc": "2.0", "id": req_id, "result": res}) + "\n")
            sys.stdout.flush()


def main() -> None:
    if not _run_fastmcp():
        _run_jsonrpc_fallback()


if __name__ == "__main__":
    main()
