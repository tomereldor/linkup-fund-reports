"""Routed arms: one fixed LLM call turns a question into vendor-neutral search settings.

route_query takes only the question text and the run date, so the query type, gold sources,
required facts and reference answer cannot reach the router.
"""
from __future__ import annotations

import json
import re

from .llm import LLM

ROUTER_PROMPT_VERSION = "router-v1"
EFFORTS = ("quick", "standard", "deep")
FALLBACK = {"effort": "standard", "since_days": None, "domains": []}

ROUTER_SYSTEM = """<router>
You choose web search settings for one question asked at a New York credit fund. Today is {run_date}. \
Do not answer the question.

effort: "quick" for one easily found fact, "standard" for most questions, "deep" when the answer needs \
several sources compared or a hard-to-find document.
since_days: how many days back to search, only when the question asks for recent items or names a time \
window. Otherwise null. Asking for the current state of a rule or a fact is not a time window: an older \
page may hold the answer.
domains: bare domains such as "sec.gov", only when the question names or clearly implies an official \
source. Otherwise [].

Reply with JSON only: {{"effort": "quick"|"standard"|"deep", "since_days": integer or null, "domains": [...]}}
</router>"""

_DOMAIN = re.compile(r"[a-z0-9-]+(\.[a-z0-9-]+)+")
_FENCE = re.compile(r"^```(?:json)?\s*|\s*```$")


def parse_intent(text: str) -> dict | None:
    """The validated intent, or None when anything is off."""
    try:
        d = json.loads(_FENCE.sub("", text.strip()))
    except json.JSONDecodeError:
        return None
    if not isinstance(d, dict) or set(d) != set(FALLBACK) or d["effort"] not in EFFORTS:
        return None
    days, domains = d["since_days"], d["domains"]
    if days is not None and (type(days) is not int or not 1 <= days <= 3650):
        return None
    if not isinstance(domains, list) or len(domains) > 10 or not all(isinstance(x, str) for x in domains):
        return None
    domains = [x.strip().lower().removeprefix("www.") for x in domains]
    if not all(_DOMAIN.fullmatch(x) for x in domains):
        return None
    return {"effort": d["effort"], "since_days": days, "domains": domains}


async def route_query(text: str, run_date: str, llm: LLM, model: str, effort: str) -> dict:
    raw, usage, ms = await llm.complete(system=ROUTER_SYSTEM.format(run_date=run_date), user=text,
                                        model=model, effort=effort, max_tokens=2000)
    intent = parse_intent(raw)
    return {"intent": intent or FALLBACK, "fallback": intent is None, "raw": raw, "usage": usage, "latency_ms": ms}
