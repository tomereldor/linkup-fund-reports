"""Paid responses in runs/ are found by fingerprint: if one changes, a rerun spends the money again.

The expected values were produced by the code that wrote runs/2026-12-21, before any later edit.
"""
import asyncio
import json
import os

import pytest

from fundeval.config import Settings
from fundeval.pipeline import Pipeline
from fundeval.schema import Query

Q = Query("t-1", "tech", "fresh_news", "fast", "Who chairs the SEC?", "Someone", ["name of the chair"],
          ["sec.gov"], "2026-12-21", "verified", None, ["start date"])
RAW = {"linkup-fast": "711492d5a9e9", "linkup-standard": "0e09c3759641", "linkup-deep": "282711cfaf29",
       "perplexity-search": "4040469d6b43", "parallel-fast": "a2d775d56f58", "parallel-basic": "08bbbee09c4a",
       "parallel-advanced": "24d730d64e57", "serper": "2fcade5a76c6"}
ANSWER = {"linkup-standard": "9b4ad724a8ce", "serper": "d72d4e88e9d1"}
JUDGE = "4818d888a9d5"
JUDGE_REPLY = json.dumps({"must_include_hits": [True], "nice_to_include_hits": [False], "contradiction": None,
                          "declined": False, "freshness_ok": True, "rationale": "r"})


class StubLLM:
    name = "anthropic"

    async def complete(self, *, system, user, model, effort, max_tokens):
        return (JUDGE_REPLY if "<judge>" in system else "Someone [1]"), {}, 1.0


@pytest.fixture(autouse=True)
def clean_env(monkeypatch):
    for k in list(os.environ):
        if k.startswith(("PERPLEXITY_ANSWER", "CLAUDE_WEBSEARCH")):
            monkeypatch.delenv(k)


@pytest.mark.parametrize("provider", RAW)
def test_track_a_cache_from_before_is_still_used(provider, tmp_path):
    pipe = Pipeline(tmp_path, Settings(run_date="2026-12-21"), StubLLM(), StubLLM())
    pipe.cache.put(provider, Q.id, {"provider": provider, "query_id": Q.id, "fingerprint": RAW[provider],
                                    "latency_ms": 1.0, "usage": {}, "cost_usd": 0.0, "error": None,
                                    "fetched_at": "2026-12-21T00:00:00+00:00", "response": {}})
    asyncio.run(pipe.run([provider], [Q]))
    assert pipe.stats == {"api_calls": 0, "cache_hits": 1, "errors": 0}
    if provider in ANSWER:
        assert pipe.cache.get(provider, Q.id, "answers")["fingerprint"] == ANSWER[provider]
    assert pipe.cache.get(provider, Q.id, "judge")["fingerprint"] == JUDGE
