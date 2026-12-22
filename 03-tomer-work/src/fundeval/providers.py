"""Provider adapters for both tracks.

Each adapter = a pure request builder (unit-testable, no network) + an async
`call` that returns (raw_json, latency_ms, usage). Normalization lives in
normalize.py. Every shape below was checked against vendor docs via web search
on 2026-12-21; anything not confirmed carries a `# VERIFY:` comment and is
listed in HARNESS.md.
"""
from __future__ import annotations

import asyncio
import hashlib
import os
import re
import time
from dataclasses import dataclass, replace
from datetime import date, timedelta
from typing import Any, Awaitable, Callable

import httpx

from .config import Settings
from .http import request_json
from .schema import Query

# ------------------------------------------------------------------ helpers
_STOP = set("""a an and are as at be by can do does for from has have how i in is it its me my
not of on or per please show that the their there this to was what whats when where which who why
will with you your any latest current still""".split())


def keyword_queries(text: str, max_queries: int = 2) -> list[str]:
    """Deterministic keyword queries for Parallel (needs 1-5 short queries, 3-6 words each).

    No LLM rewriting, so Parallel gets no help the other providers don't get.
    """
    toks = [t for t in re.findall(r"[A-Za-z0-9][A-Za-z0-9.\-/&]*", text) if t.lower() not in _STOP]
    if not toks:
        return [text[:200]]
    qs = [" ".join(toks[:6])]
    if len(toks) > 6 and max_queries > 1:
        qs.append(" ".join(toks[-6:]))
    return [q[:200] for q in qs]


def from_date(s: Settings) -> str | None:
    if not s.recency_days:
        return None
    return (date.fromisoformat(s.run_date) - timedelta(days=s.recency_days)).isoformat()


def dated(q: Query, s: Settings) -> str:
    """The question as every Track B vendor receives it: the run date in front, so none has to guess what 'latest' means."""
    return f"Today is {s.run_date}.\n{q.query}"


def _key(env: str) -> str:
    v = os.environ.get(env, "")
    if not v:
        raise RuntimeError(f"missing {env} (set it in .env, see .env.example)")
    return v


@dataclass
class Req:
    method: str
    url: str
    headers: dict[str, str]
    json: dict[str, Any] | None = None


# ------------------------------------------------------------------ Track A builders
LINKUP_URL = os.environ.get("LINKUP_URL", "https://api.linkup.so/v1/search")


def build_linkup(q: Query, s: Settings, depth: str, output_type: str = "searchResults",
                 domains: list[str] | None = None) -> Req:
    text = dated(q, s) if output_type == "sourcedAnswer" else q.query
    body: dict[str, Any] = {"q": text, "depth": depth, "outputType": output_type,
                            "maxResults": s.max_results}
    if output_type == "sourcedAnswer":
        body["includeInlineCitations"] = True  # VERIFY: docs say [n] markers matching the order of `sources`
    fd = from_date(s)
    if fd:
        body["fromDate"] = fd
        body["toDate"] = s.run_date
    if domains:
        body["includeDomains"] = domains
    # includeDomains / excludeDomains (up to 100) are set only by the routed arm, from the question text:
    # feeding gold_sources would leak the answer key into retrieval.
    return Req("POST", LINKUP_URL, {"Authorization": f"Bearer {_key('LINKUP_API_KEY')}"}, body)


PPLX_SEARCH_URL = os.environ.get("PERPLEXITY_SEARCH_URL", "https://api.perplexity.ai/search")


def build_perplexity_search(q: Query, s: Settings, fast: bool = False, domains: list[str] | None = None) -> Req:
    body: dict[str, Any] = {"query": q.query, "max_results": min(s.max_results, 20)}
    fd = from_date(s)
    if fd:
        y, m, d = fd.split("-")
        body["search_after_date_filter"] = f"{int(m)}/{int(d)}/{y}"  # MM/DD/YYYY per docs
    if fast:
        body["search_type"] = "fast"  # VERIFY: documented, not yet sent live
    if domains:
        body["search_domain_filter"] = domains  # <=200 entries, no protocol or www; routed arm only
    # Confirmed 2026-12-21: default snippets run up to ~5k chars, above CONTENT_CHARS, so max_tokens_per_page stays unset.
    return Req("POST", PPLX_SEARCH_URL, {"Authorization": f"Bearer {_key('PERPLEXITY_API_KEY')}"}, body)


PARALLEL_SEARCH_URL = os.environ.get("PARALLEL_SEARCH_URL", "https://api.parallel.ai/v1/search")


def build_parallel_search(q: Query, s: Settings, mode: str, domains: list[str] | None = None) -> Req:
    adv: dict[str, Any] = {"max_results": s.max_results,
                           "excerpt_settings": {"max_chars_per_result": s.content_chars}}
    fd = from_date(s)
    if fd:
        adv["source_policy"] = {"after_date": fd}
    if domains:
        adv.setdefault("source_policy", {})["include_domains"] = domains
    body = {"objective": q.query, "search_queries": keyword_queries(q.query), "mode": mode,
            "advanced_settings": adv}
    # VERIFY: v1 GA nests max_results/source_policy/excerpt_settings under advanced_settings
    # (migration guide); v1beta used top-level fields. Mode names: turbo|fast|basic|advanced.
    return Req("POST", PARALLEL_SEARCH_URL, {"x-api-key": _key("PARALLEL_API_KEY")}, body)


SERPER_URL = os.environ.get("SERPER_URL", "https://google.serper.dev/search")


def build_serper(q: Query, s: Settings) -> Req:
    body: dict[str, Any] = {"q": q.query, "num": s.max_results, "gl": "us", "hl": "en"}
    if s.recency_days:
        d = s.recency_days
        body["tbs"] = "qdr:d" if d <= 1 else "qdr:w" if d <= 7 else "qdr:m" if d <= 31 else "qdr:y"
    # VERIFY: num>10 costs 2 credits; keep max_results<=10 for the per_1k price to hold.
    return Req("POST", SERPER_URL, {"X-API-KEY": _key("SERPER_API_KEY")}, body)


# ------------------------------------------------------------------ Track B builders
PPLX_AGENT_URL = os.environ.get("PERPLEXITY_AGENT_URL", "https://api.perplexity.ai/v1/agent")
PPLX_CHAT_URL = os.environ.get("PERPLEXITY_CHAT_URL", "https://api.perplexity.ai/chat/completions")
TRACK_B_REQUEST_VERSION = "b-v3"  # bump when any Track B request changes; part of the Track B cache fingerprint
# Linkup takes no instructions, so nothing here may hint at which sources to use.
B_INSTRUCTIONS = ("You answer questions for analysts, lawyers and engineers at a New York credit fund. "
                  "Be concise and factual, and say plainly when you cannot find the answer.")


def build_perplexity_answer(q: Query, s: Settings) -> Req:
    """Perplexity's own answer product.

    Sonar Chat Completions ended 2026-09-27 per Perplexity's migration docs; the
    Agent API (/v1/agent) replaces it, and 'sonar-pro' maps to effort 'fast'.
    PERPLEXITY_ANSWER_API=agent (default) | chat (legacy sonar-pro shape).
    """
    hdr = {"Authorization": f"Bearer {_key('PERPLEXITY_API_KEY')}"}
    if os.environ.get("PERPLEXITY_ANSWER_API", "agent") == "chat":
        model = os.environ.get("PERPLEXITY_ANSWER_MODEL", "sonar-pro")
        return Req("POST", PPLX_CHAT_URL, hdr, {"model": model, "messages": [
            {"role": "system", "content": B_INSTRUCTIONS}, {"role": "user", "content": dated(q, s)}]})
    body: dict[str, Any] = {"input": dated(q, s), "instructions": B_INSTRUCTIONS,
                            "tools": [{"type": "web_search"}]}
    model = os.environ.get("PERPLEXITY_ANSWER_MODEL")  # e.g. "perplexity/sonar"
    if model:
        body["model"] = model
    else:
        body["effort"] = os.environ.get("PERPLEXITY_ANSWER_EFFORT", "fast")
    # Confirmed live 2026-12-21: this body (tools web_search + effort + instructions) is accepted; usage.cost.total_cost
    # is read as the real cost when present.
    return Req("POST", PPLX_AGENT_URL, hdr, body)


PARALLEL_TASK_URL = os.environ.get("PARALLEL_TASK_URL", "https://api.parallel.ai/v1/tasks/runs")


def build_parallel_task(q: Query, s: Settings, processor: str) -> Req:
    body = {"input": f"{B_INSTRUCTIONS}\n\nQuestion: {dated(q, s)}", "processor": processor,
            "task_spec": {"output_schema": {"type": "text"}}}
    # VERIFY: task_spec.output_schema {"type":"text"} gives a free-text answer with basis citations.
    return Req("POST", PARALLEL_TASK_URL, {"x-api-key": _key("PARALLEL_API_KEY")}, body)


# ------------------------------------------------------------------ provider registry
CallFn = Callable[[httpx.AsyncClient, Query, Settings], Awaitable[tuple[dict, float, dict]]]


@dataclass
class Provider:
    name: str
    track: str          # "A" | "B"
    family: str         # normalizer key in normalize.TRACK_*_NORMALIZERS
    price_key: str
    call: CallFn
    needs_key: str | None = None
    # routed arms only: router effort -> the arm whose settings and price apply. `call` then also takes the intent.
    routes: dict[str, str] | None = None

    def dropped(self, intent: dict) -> list[str]:
        """Parts of the intent this vendor has no setting for (left at its default)."""
        e = intent["effort"]
        return ["effort"] if e != "standard" and self.routes[e] == self.routes["standard"] else []


async def _simple(client: httpx.AsyncClient, req: Req, s: Settings) -> tuple[dict, float]:
    return await request_json(client, req.method, req.url, headers=req.headers, json_body=req.json,
                              max_retries=s.max_retries, timeout=s.timeout_s)


def _search_call(builder: Callable[[Query, Settings], Req]) -> CallFn:
    async def call(client, q, s):
        raw, ms = await _simple(client, builder(q, s), s)
        return raw, ms, {"calls": 1}
    return call


def _routed_call(builder: Callable[[Query, Settings, dict], Req]) -> CallFn:
    async def call(client, q, s, intent):
        s = replace(s, recency_days=intent["since_days"] or s.recency_days)
        raw, ms = await _simple(client, builder(q, s, intent), s)
        return raw, ms, {"calls": 1}
    return call


async def _no_search_call(client, q, s):
    return {}, 0.0, {"calls": 0}


async def _perplexity_answer_call(client, q, s):
    raw, ms = await _simple(client, build_perplexity_answer(q, s), s)
    u = raw.get("usage") or {}
    usage = {"calls": 1,
             "input_tokens": u.get("input_tokens", u.get("prompt_tokens", 0)),
             "output_tokens": u.get("output_tokens", u.get("completion_tokens", 0))}
    reported = (u.get("cost") or {}).get("total_cost") if isinstance(u.get("cost"), dict) else None
    if reported is not None:
        usage["reported_cost_usd"] = float(reported)
    return raw, ms, usage


def _parallel_task_call(processor: str) -> CallFn:
    async def call(client, q, s):
        t0 = time.perf_counter()
        req = build_parallel_task(q, s, processor)
        run, _ = await _simple(client, req, s)
        run_id = run.get("run_id") or run.get("id")
        if not run_id:
            raise RuntimeError(f"parallel task: no run_id in {str(run)[:300]}")
        # GET /v1/tasks/runs/{id}/result blocks until done (bounded by ?timeout=). VERIFY: max timeout.
        url = f"{PARALLEL_TASK_URL}/{run_id}/result"
        deadline = time.perf_counter() + 900
        while True:
            try:
                raw, _ = await request_json(client, "GET", url + "?timeout=300", headers=req.headers,
                                            max_retries=s.max_retries, timeout=330)
                break
            except Exception as e:  # 408/timeout while still running: poll again
                if time.perf_counter() > deadline:
                    raise RuntimeError(f"parallel task {run_id} timed out") from e
                await asyncio.sleep(5)
        return raw, (time.perf_counter() - t0) * 1000, {"calls": 1}
    return call


async def _claude_websearch_call(client, q, s):
    """Claude + Anthropic web search server tool, the fund users' current alternative."""
    from .llm import anthropic_client
    ac = anthropic_client(s.max_retries)
    model = s.claude_websearch_model
    tool = {"type": os.environ.get("CLAUDE_WEBSEARCH_TOOL", "web_search_20250305"),
            "name": "web_search", "max_uses": int(os.environ.get("CLAUDE_WEBSEARCH_MAX_USES", "5"))}
    messages: list[dict] = [{"role": "user", "content": dated(q, s)}]
    turns, usage = [], {"calls": 1, "input_tokens": 0, "output_tokens": 0, "web_search_requests": 0}
    t0 = time.perf_counter()
    for _ in range(4):  # pause_turn continuation, bounded
        resp = await ac.messages.create(
            model=model, max_tokens=4096,
            system=B_INSTRUCTIONS,
            messages=messages, tools=[tool],
            output_config={"effort": os.environ.get("CLAUDE_WEBSEARCH_EFFORT", "medium")})
        d = resp.model_dump(mode="json")
        turns.append(d)
        u = d.get("usage") or {}
        usage["input_tokens"] += u.get("input_tokens", 0) or 0
        usage["output_tokens"] += u.get("output_tokens", 0) or 0
        usage["web_search_requests"] += ((u.get("server_tool_use") or {}).get("web_search_requests", 0) or 0)
        if d.get("stop_reason") != "pause_turn":
            break
        messages = messages + [{"role": "assistant", "content": d["content"]}]
    return {"turns": turns, "model": model}, (time.perf_counter() - t0) * 1000, usage


# ------------------------------------------------------------------ mocks (dry run)
def _h(text: str) -> int:
    return int(hashlib.sha256(text.encode()).hexdigest()[:8], 16)


def mock_search_payload(q: Query, noisy: bool) -> dict:
    """Deterministic fake results. 'mock' reaches gold sources; 'mock-noisy' mostly blogs."""
    facts = q.gold_answer or "; ".join(q.must_include)
    results = []
    if not noisy:
        for i, src in enumerate(q.gold_sources[:3] or ["example.gov"]):
            results.append({"title": f"Official: {q.query[:60]}", "url": f"https://{src.strip('/')}/doc{i}",
                            "content": f"{facts}", "published_date": q.as_of or None})
    else:
        good = _h(q.id) % 2 == 0
        results.append({"title": f"Blog take on {q.query[:50]}", "url": f"https://someblog.example.com/{q.id}",
                        "content": facts if good else "Unrelated commentary.", "published_date": None})
        results.append({"title": "Forum thread", "url": f"https://forum.example.org/t/{q.id}",
                        "content": "People discuss this but nobody is sure.", "published_date": "2024-01-01"})
    return {"results": results}


def _mock_search_call(noisy: bool) -> CallFn:
    async def call(client, q, s):
        await asyncio.sleep(0)
        return mock_search_payload(q, noisy), 50.0 + _h(q.id + str(noisy)) % 400, {"calls": 1}
    return call


async def _mock_e2e_call(client, q, s):
    if q.gold_answer and _h(q.id) % 3:
        ans, urls = q.gold_answer, [f"https://{q.gold_sources[0]}/x"] if q.gold_sources else []
    elif _h(q.id) % 2:
        ans, urls = "I couldn't find a reliable source for this.", []
    else:
        ans, urls = "The answer is probably 42.", ["https://randomsite.example.com/a"]
    return {"answer": ans, "urls": urls}, 800.0 + _h(q.id) % 3000, {"calls": 1}


def as_mock(p: Provider) -> Provider:
    """The same arm (name, track, price, routing) with its vendor call faked, for --dry-run."""
    if p.needs_key is None:
        return p

    async def call(client, q, s, *intent):
        if p.track == "B":
            return await _mock_e2e_call(client, q, s)
        return await _mock_search_call(_h(p.name + q.id) % 3 == 0)(client, q, s)
    return replace(p, family="mock", call=call, needs_key=None)


PROVIDERS: dict[str, Provider] = {}


def _reg(p: Provider) -> None:
    PROVIDERS[p.name] = p


# Track A: raw results -> fixed answerer
for depth in ("fast", "standard", "deep"):
    _reg(Provider(f"linkup-{depth}", "A", "linkup", f"linkup-{depth}",
                  _search_call(lambda q, s, d=depth: build_linkup(q, s, d)), "LINKUP_API_KEY"))
_reg(Provider("perplexity-search", "A", "perplexity", "perplexity-search",
              _search_call(build_perplexity_search), "PERPLEXITY_API_KEY"))
for mode in ("fast", "basic", "advanced"):
    _reg(Provider(f"parallel-{mode}", "A", "parallel", f"parallel-{mode}",
                  _search_call(lambda q, s, m=mode: build_parallel_search(q, s, m)), "PARALLEL_API_KEY"))
_reg(Provider("serper", "A", "serper", "serper", _search_call(build_serper), "SERPER_API_KEY"))
_reg(Provider("no-search", "A", "none", "no-search", _no_search_call))

# Track A, routed: router.py picks the settings from the question text; each vendor maps them to its own
_reg(Provider("linkup-routed", "A", "linkup", "linkup-standard", _routed_call(
    lambda q, s, i: build_linkup(q, s, {"quick": "fast"}.get(i["effort"], i["effort"]), domains=i["domains"])),
    "LINKUP_API_KEY", {"quick": "linkup-fast", "standard": "linkup-standard", "deep": "linkup-deep"}))
_reg(Provider("perplexity-routed", "A", "perplexity", "perplexity-search", _routed_call(
    lambda q, s, i: build_perplexity_search(q, s, i["effort"] == "quick", i["domains"])),
    "PERPLEXITY_API_KEY",
    {"quick": "perplexity-search-fast", "standard": "perplexity-search", "deep": "perplexity-search"}))
_PARALLEL_MODE = {"quick": "fast", "standard": "basic", "deep": "advanced"}
_reg(Provider("parallel-routed", "A", "parallel", "parallel-basic", _routed_call(
    lambda q, s, i: build_parallel_search(q, s, _PARALLEL_MODE[i["effort"]], i["domains"])),
    "PARALLEL_API_KEY", {e: f"parallel-{m}" for e, m in _PARALLEL_MODE.items()}))
_reg(Provider("mock", "A", "mock", "mock", _mock_search_call(False)))
_reg(Provider("mock-noisy", "A", "mock", "mock-noisy", _mock_search_call(True)))

# Track B: vendor's own answer
for depth in ("standard", "deep"):
    _reg(Provider(f"linkup-answer-{depth}", "B", "linkup_answer", f"linkup-answer-{depth}",
                  _search_call(lambda q, s, d=depth: build_linkup(q, s, d, "sourcedAnswer")), "LINKUP_API_KEY"))
_reg(Provider("sonar-pro", "B",
              "sonar" if os.environ.get("PERPLEXITY_ANSWER_API", "agent") == "chat" else "perplexity_agent",
              "sonar-pro", _perplexity_answer_call, "PERPLEXITY_API_KEY"))
for proc in ("base", "core"):
    _reg(Provider(f"parallel-task-{proc}", "B", "parallel_task", f"parallel-task-{proc}",
                  _parallel_task_call(proc), "PARALLEL_API_KEY"))
_reg(Provider("claude-websearch", "B", "claude", "claude-websearch", _claude_websearch_call, "ANTHROPIC_API_KEY"))
_reg(Provider("mock-e2e", "B", "mock", "mock-e2e", _mock_e2e_call))

TRACK_A_DEFAULT = ["linkup-fast", "linkup-standard", "linkup-deep", "perplexity-search", "parallel-basic", "serper",
                   "no-search", "linkup-routed", "perplexity-routed", "parallel-routed"]
TRACK_B_DEFAULT = ["linkup-answer-standard", "linkup-answer-deep", "sonar-pro", "parallel-task-base",
                   "parallel-task-core", "claude-websearch"]
MOCK_PROVIDERS = ["mock", "mock-noisy", "mock-e2e"]
