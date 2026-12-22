"""Raw vendor JSON -> list[Result] (Track A) and -> (answer text, cited URLs) (Track B).

Pure functions, no I/O, so they are unit-tested against fixture payloads.
Every field access is defensive: vendors rename fields, and a missing field
must degrade to empty, never crash the run.
"""
from __future__ import annotations

import re
from datetime import date, datetime, timedelta
from typing import Any

from .schema import Result

_DATE_FORMATS = ("%Y-%m-%d", "%b %d, %Y", "%B %d, %Y", "%d %b %Y", "%d %B %Y", "%m/%d/%Y")
_REL = re.compile(r"(\d+)\s+(minute|hour|day|week|month|year)s?\s+ago", re.I)


def norm_date(value: Any, run_date: str | None = None) -> str | None:
    """Best-effort ISO date. Handles ISO, 'Dec 3, 2026', and Serper-style '3 days ago'."""
    if not value or not isinstance(value, str):
        return None
    v = value.strip()
    if len(v) >= 10 and v[4] == "-" and v[7] == "-":
        try:
            return date.fromisoformat(v[:10]).isoformat()
        except ValueError:
            return None
    for fmt in _DATE_FORMATS:
        try:
            return datetime.strptime(v, fmt).date().isoformat()
        except ValueError:
            continue
    m = _REL.search(v)
    if m and run_date:
        n, unit = int(m.group(1)), m.group(2).lower()
        days = {"minute": 0, "hour": 0, "day": 1, "week": 7, "month": 30, "year": 365}[unit] * n
        return (date.fromisoformat(run_date) - timedelta(days=days)).isoformat()
    return None


def _s(x: Any) -> str:
    return x if isinstance(x, str) else ("" if x is None else str(x))


def _clip(text: str, n: int | None) -> str:
    return text if not n or len(text) <= n else text[:n].rstrip() + " …"


# ------------------------------------------------------------------ Track A
def from_linkup(raw: dict, content_chars: int | None = None, run_date: str | None = None) -> list[Result]:
    # Documented: {"results": [{"type": "text", "name", "url", "content"}, ...]}
    # Confirmed live 2026-12-21: publishedAt (YYYY-MM-DD) on some results, no date filter needed; "date" also accepted.
    out = []
    for r in raw.get("results") or []:
        if not isinstance(r, dict) or r.get("type") == "image":
            continue
        out.append(Result(
            title=_s(r.get("name") or r.get("title")),
            url=_s(r.get("url")),
            content=_clip(_s(r.get("content") or r.get("snippet")), content_chars),
            published_date=norm_date(r.get("publishedAt") or r.get("published_date") or r.get("date"), run_date),
        ))
    return out


def from_perplexity(raw: dict, content_chars: int | None = None, run_date: str | None = None) -> list[Result]:
    # Documented: {"results": [{"title","url","snippet","date","last_updated"}], "id": ...}
    out = []
    for r in raw.get("results") or []:
        if not isinstance(r, dict):
            continue
        out.append(Result(
            title=_s(r.get("title")),
            url=_s(r.get("url")),
            content=_clip(_s(r.get("snippet") or r.get("content")), content_chars),
            published_date=norm_date(r.get("date") or r.get("last_updated"), run_date),
        ))
    return out


def from_parallel(raw: dict, content_chars: int | None = None, run_date: str | None = None) -> list[Result]:
    # Documented: {"search_id", "results": [{"url","title","publish_date","excerpts":[str]}]}
    out = []
    for r in raw.get("results") or []:
        if not isinstance(r, dict):
            continue
        ex = r.get("excerpts") or []
        content = "\n".join(_s(e) for e in ex) if isinstance(ex, list) else _s(ex)
        out.append(Result(
            title=_s(r.get("title")),
            url=_s(r.get("url")),
            content=_clip(content, content_chars),
            published_date=norm_date(r.get("publish_date") or r.get("published_date"), run_date),
        ))
    return out


def from_serper(raw: dict, content_chars: int | None = None, run_date: str | None = None) -> list[Result]:
    # {"organic": [{"title","link","snippet","date"?,"position"}], "answerBox"?, ...}
    # Only organic results are used: Serper is graded on links + snippets, as the fund uses it today.
    out = []
    for r in raw.get("organic") or []:
        if not isinstance(r, dict):
            continue
        out.append(Result(
            title=_s(r.get("title")),
            url=_s(r.get("link") or r.get("url")),
            content=_clip(_s(r.get("snippet")), content_chars),
            published_date=norm_date(r.get("date"), run_date),
        ))
    return out


def from_mock(raw: dict, content_chars: int | None = None, run_date: str | None = None) -> list[Result]:
    return [Result(title=r["title"], url=r["url"], content=_clip(r["content"], content_chars),
                   published_date=r.get("published_date")) for r in raw.get("results", [])]


TRACK_A_NORMALIZERS = {
    "linkup": from_linkup,
    "perplexity": from_perplexity,
    "parallel": from_parallel,
    "serper": from_serper,
    "mock": from_mock,
    "none": lambda raw, content_chars=None, run_date=None: [],
}


# ------------------------------------------------------------------ Track B
# One rule for every vendor: a URL counts as cited only when the answer text or a citation attached to
# it names it. URLs that were merely searched or returned never count.
def _cited(text: str, attached: list[str]) -> list[str]:
    return list(dict.fromkeys(attached + _urls_in_text(text)))


def answer_from_linkup(raw: dict) -> tuple[str, list[str]]:
    # Documented: {"answer": "... [1]", "sources": [{"name","url","snippet"}]} with includeInlineCitations.
    # VERIFY: [n] is read as the nth source, 1-based.
    text = _s(raw.get("answer"))
    urls = [_s(s.get("url")) if isinstance(s, dict) else "" for s in raw.get("sources") or []]
    return text, _cited(text, [urls[i - 1] for i in cited_indices(text) if 1 <= i <= len(urls) and urls[i - 1]])


def answer_from_sonar(raw: dict) -> tuple[str, list[str]]:
    # Legacy chat completion + "citations": [url]
    text = ""
    try:
        text = _s(raw["choices"][0]["message"]["content"])
    except (KeyError, IndexError, TypeError):
        pass
    return text, _cited(text, [_s(u) for u in raw.get("citations") or [] if isinstance(u, str)])


def answer_from_perplexity_agent(raw: dict) -> tuple[str, list[str]]:
    """Agent API (/v1/agent): {"output": [{"type":"message","content":[{"type":"output_text","text",
    "annotations":[{"url"}]}]}, {"type":"search_results","results":[{"url"}]}], "usage": {...}}.
    Live check 2026-12-21 (effort=fast, model openai/gpt-6-luna): annotations came back empty and the
    answer cited sources as markdown links in the text.
    """
    texts: list[str] = []
    cited: list[str] = []
    for item in raw.get("output") or []:
        if not isinstance(item, dict):
            continue
        if item.get("type") == "message":
            for c in item.get("content") or []:
                if isinstance(c, dict):
                    texts.append(_s(c.get("text")))
                    for a in c.get("annotations") or []:
                        if isinstance(a, dict) and a.get("url"):
                            cited.append(_s(a["url"]))
    if not texts and raw.get("output_text"):
        texts.append(_s(raw["output_text"]))
    if not texts and raw.get("choices"):  # endpoint reformulated back to chat format
        return answer_from_sonar(raw)
    text, marked = _resolve_markers("".join(texts), raw)
    return text, _cited(text, cited + marked)


# Raw citation tokens some answers leak: U+E200 "cite" U+E202 ref U+E202 ref ... U+E201,
# where ref is "turn1search2" or "turn[3]". A token can lose its closing U+E201: then only the "cite" and
# the refs right after it are part of the token, and whatever follows is answer text.
_MARKER = re.compile("\\s?\ue200([^\ue200\ue201]*(?=\ue201)"
                     "|cite(?:\ue202(?:turn(?:\\[\\d*\\]?|\\d*[a-z]*\\d*))?)*)\ue201?")
_PRIVATE_USE = re.compile("[\ue000-\uf8ff]")  # includes stray U+E203 / U+E204 span markers
_MARKER_REF = re.compile(r"turn(\d+)search(\d+)|turn\[(\d+)\]")


def _resolve_markers(text: str, raw: dict) -> tuple[str, list[str]]:
    """Strip every leaked token (they would unblind the judge) and return the URLs its references name.

    turnNsearchM is read as Nth search_results item, result id M (legal-15, 2026-12-21). turn[N] is
    read as the search result with id N (tax-01, 2026-12-22). Both readings are inferred from the ids,
    not documented. A reference that matches no result, or two different URLs, is dropped.
    """
    searches = [i.get("results") or [] for i in raw.get("output") or []
                if isinstance(i, dict) and i.get("type") == "search_results"]
    urls: list[str] = []
    for token in _MARKER.findall(text):
        for turn, rid, bare_id in _MARKER_REF.findall(token):
            if bare_id:
                pool, rid = [r for results in searches for r in results], bare_id
            else:
                pool = searches[int(turn) - 1] if 1 <= int(turn) <= len(searches) else []
            found = {_s(r["url"]) for r in pool if isinstance(r, dict) and str(r.get("id")) == rid and r.get("url")}
            if len(found) == 1:
                urls.extend(found)
    return _PRIVATE_USE.sub("", _MARKER.sub("", text)).strip(), list(dict.fromkeys(urls))


_MD_LINK = re.compile(r"\]\((https?://[^)\s]+)\)")
_BARE_URL = re.compile(r"https?://[^\s)\]>\"']+")


def _urls_in_text(text: str) -> list[str]:
    """URLs an answer cites inline: markdown links first, then bare URLs; order kept, de-duplicated."""
    found = _MD_LINK.findall(text) or _BARE_URL.findall(text)
    out: list[str] = []
    for u in found:
        u = u.rstrip(".,;:")
        if u not in out:
            out.append(u)
    return out


def answer_from_parallel_task(raw: dict) -> tuple[str, list[str]]:
    # Documented: {"run": {...}, "output": {"type": "text"|"json", "content": ...,
    #              "basis": [{"field","citations":[{"url","title","excerpts"}],"reasoning","confidence"}]}}
    out = raw.get("output") or {}
    content = out.get("content")
    if isinstance(content, dict):
        content = content.get("answer") or "\n".join(f"{k}: {v}" for k, v in content.items())
    urls: list[str] = []
    for b in out.get("basis") or []:
        for c in (b or {}).get("citations") or []:
            if isinstance(c, dict) and c.get("url"):
                urls.append(_s(c["url"]))
    return _s(content), _cited(_s(content), urls)


def answer_from_claude(raw: dict) -> tuple[str, list[str]]:
    """Messages API response, or several under 'turns' when pause_turn continued the turn."""
    msgs = raw.get("turns") or [raw]
    texts: list[str] = []
    urls: list[str] = []
    for m in msgs:
        for block in m.get("content") or []:
            if block.get("type") == "text":
                texts.append(_s(block.get("text")))
                for c in block.get("citations") or []:
                    if c.get("url"):
                        urls.append(_s(c["url"]))
    text = "".join(texts).strip()
    return text, _cited(text, urls)


def answer_from_mock(raw: dict) -> tuple[str, list[str]]:
    return _s(raw.get("answer")), list(raw.get("urls") or [])


TRACK_B_NORMALIZERS = {
    "linkup_answer": answer_from_linkup,
    "sonar": answer_from_sonar,
    "perplexity_agent": answer_from_perplexity_agent,
    "parallel_task": answer_from_parallel_task,
    "claude": answer_from_claude,
    "mock": answer_from_mock,
}


# ------------------------------------------------------------------ citations
_CITE = re.compile(r"\[(\d{1,2})\]")


def cited_indices(text: str) -> list[int]:
    return list(dict.fromkeys(int(m) for m in _CITE.findall(text)))


def urls_from_citations(text: str, results: list[Result]) -> list[str]:
    """Map [n] markers in the answer to result URLs (1-based)."""
    return [results[i - 1].url for i in cited_indices(text) if 1 <= i <= len(results)]
