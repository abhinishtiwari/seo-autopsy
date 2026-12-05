"""Red-Team Security Layer: SSRF prevention, robots.txt compliance, and prompt-injection sanitization."""

from __future__ import annotations

import ipaddress
import re
import socket
import urllib.parse
import urllib.robotparser

USER_AGENT = "SEOAutopsyBot/0.1 (+https://github.com/open-source/seo-autopsy; polite-seo-audit)"

INJECTION_PATTERNS = re.compile(
    r"(ignore\s+(all\s+)?(previous|prior)\s+instructions|"
    r"system\s*prompt|<\|im_start\|>|<system>|</system>|"
    r"you\s+are\s+now\s+a|execute\s+shell|rm\s+-rf)",
    re.IGNORECASE,
)

CONTROL_CHARS = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")


class SecurityViolationError(ValueError):
    """Raised when a URL targets internal/private infrastructure or invalid schemes."""


def normalize_url(raw_url: str) -> str:
    url = raw_url.strip()
    if not url:
        raise SecurityViolationError("Empty URL provided.")
    if re.match(r"^[a-zA-Z][a-zA-Z0-9+.-]*://", url) or re.match(
        r"^(javascript|data|vbscript|file):", url, re.IGNORECASE
    ):
        parsed_initial = urllib.parse.urlsplit(url)
        if parsed_initial.scheme.lower() not in ("http", "https"):
            raise SecurityViolationError(f"Blocked URL scheme: {parsed_initial.scheme}")
    else:
        url = "https://" + url
    parsed = urllib.parse.urlsplit(url)
    if parsed.scheme.lower() not in ("http", "https"):
        raise SecurityViolationError(f"Blocked URL scheme: {parsed.scheme}")
    if not parsed.hostname:
        raise SecurityViolationError(f"Invalid hostname in URL: {raw_url}")
    return urllib.parse.urlunsplit(
        (parsed.scheme.lower(), parsed.netloc, parsed.path or "/", parsed.query, "")
    )


def validate_public_url(raw_url: str) -> str:
    """Validates URL scheme and blocks SSRF against localhost, LAN, link-local, or cloud metadata IPs."""
    url = normalize_url(raw_url)
    hostname = urllib.parse.urlsplit(url).hostname or ""
    lowered = hostname.lower()

    if lowered in ("localhost", "localhost.localdomain") or lowered.endswith((".local", ".internal")):
        raise SecurityViolationError(f"Blocked internal hostname: {hostname}")

    # Always check literal IP addresses before DNS resolution
    literal_ip: ipaddress.IPv4Address | ipaddress.IPv6Address | None = None
    try:
        literal_ip = ipaddress.ip_address(lowered)
    except ValueError:
        literal_ip = None
    if literal_ip is not None:
        _assert_public_ip(literal_ip, hostname)

    try:
        addr_infos = socket.getaddrinfo(hostname, None)
    except socket.gaierror:
        return url

    for info in addr_infos:
        ip_str = info[4][0]
        ip = ipaddress.ip_address(ip_str)
        _assert_public_ip(ip, hostname)

    return url


def _assert_public_ip(ip: ipaddress.IPv4Address | ipaddress.IPv6Address, hostname: str) -> None:
    if (
        ip.is_private
        or ip.is_loopback
        or ip.is_link_local
        or ip.is_multicast
        or ip.is_reserved
        or ip.is_unspecified
    ):
        raise SecurityViolationError(f"Blocked non-public IP {ip} for host {hostname}")


def sanitize_agent_text(text: str, max_len: int = 320) -> str:
    """Strips control chars and neutralizes indirect prompt-injection payloads from untrusted web pages."""
    if not text:
        return ""
    cleaned = CONTROL_CHARS.sub("", text)
    cleaned = " ".join(cleaned.split())
    cleaned = INJECTION_PATTERNS.sub("[REDACTED_SUSPICIOUS_TEXT]", cleaned)
    if len(cleaned) > max_len:
        return cleaned[: max_len - 1] + "…"
    return cleaned


def parse_robots_txt(robots_text: str, target_url: str) -> dict[str, object]:
    """Parses robots.txt content for crawl permission, sitemaps, and AI search bot rules (GEO)."""
    rp = urllib.robotparser.RobotFileParser()
    lines = robots_text.splitlines()
    rp.parse(lines)

    allowed = rp.can_fetch(USER_AGENT, target_url) and rp.can_fetch("*", target_url)
    sitemaps = list(rp.site_maps() or [])

    def _bot_allowed(bot_name: str) -> bool:
        try:
            return rp.can_fetch(bot_name, "/")
        except Exception:
            return True

    return {
        "allowed": allowed,
        "sitemaps": sitemaps,
        "allows_gptbot": _bot_allowed("GPTBot"),
        "allows_claudebot": _bot_allowed("ClaudeBot"),
        "allows_perplexitybot": _bot_allowed("PerplexityBot"),
    }
