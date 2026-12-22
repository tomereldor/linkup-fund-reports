"""Pure scoring helpers: cost math and authority-domain source quality."""
from __future__ import annotations

from urllib.parse import urlparse

from .config import load_authority_domains, load_pricing


# ---------------------------------------------------------------- cost
def estimate_cost(price_key: str, usage: dict, pricing: dict | None = None) -> float:
    """USD for one call.

    usage keys (all optional): calls (default 1), input_tokens, output_tokens,
    web_search_requests, extra_results.
    A price entry may combine per_call, per_1k, *_per_mtok and per_1k_searches;
    all present components are summed. Unknown key -> 0.0 (logged by caller).
    """
    pricing = pricing if pricing is not None else load_pricing()
    p = pricing.get(price_key)
    if p is None:
        return 0.0
    calls = usage.get("calls", 1)
    cost = 0.0
    cost += p.get("per_call", 0.0) * calls
    cost += p.get("per_1k", 0.0) * calls / 1000.0
    cost += p.get("per_1k_extra_results", 0.0) * usage.get("extra_results", 0) / 1000.0
    cost += p.get("input_per_mtok", 0.0) * usage.get("input_tokens", 0) / 1e6
    cost += p.get("output_per_mtok", 0.0) * usage.get("output_tokens", 0) / 1e6
    cost += p.get("per_1k_searches", 0.0) * usage.get("web_search_requests", 0) / 1000.0
    if "model_key" in p:  # e.g. claude-websearch: tokens priced at the model's rate
        m = pricing.get(p["model_key"], {})
        cost += m.get("input_per_mtok", 0.0) * usage.get("input_tokens", 0) / 1e6
        cost += m.get("output_per_mtok", 0.0) * usage.get("output_tokens", 0) / 1e6
    return round(cost, 8)


# ---------------------------------------------------------------- authority
def _host(url: str) -> str:
    u = url if "://" in url else "https://" + url
    host = (urlparse(u).hostname or "").lower()
    return host[4:] if host.startswith("www.") else host


def _path(url: str) -> str:
    u = url if "://" in url else "https://" + url
    return urlparse(u).path.rstrip("/")


def url_matches(url: str, entry: str) -> bool:
    """entry is a bare domain ('sec.gov') or domain+path ('github.com/open-webui/open-webui/releases').

    Domain entries match the host and any subdomain. Path entries additionally
    require the URL path to start with the entry path (so 'github.com/x' does
    not make all of github.com authoritative).
    """
    e_host, e_path = _host(entry), _path(entry)
    h = _host(url)
    if not h or not e_host:
        return False
    if not (h == e_host or h.endswith("." + e_host)):
        return False
    if e_path:
        p = _path(url)
        return p == e_path or p.startswith(e_path + "/")
    return True


def is_authoritative(url: str, extra: list[str] | None = None,
                     domains: list[str] | None = None, suffixes: list[str] | None = None) -> bool:
    if domains is None or suffixes is None:
        d, s = load_authority_domains()
        domains = d if domains is None else domains
        suffixes = s if suffixes is None else suffixes
    h = _host(url)
    if not h:
        return False
    if any(h.endswith(sfx) for sfx in suffixes):
        return True
    return any(url_matches(url, e) for e in list(domains) + list(extra or []))


def source_quality(cited_urls: list[str], gold_sources: list[str],
                   domains: list[str] | None = None, suffixes: list[str] | None = None) -> float | None:
    """Share of distinct cited URLs that are authoritative. None when nothing was cited."""
    urls = list(dict.fromkeys(u for u in cited_urls if u))
    if not urls:
        return None
    hits = sum(is_authoritative(u, gold_sources, domains, suffixes) for u in urls)
    return hits / len(urls)
