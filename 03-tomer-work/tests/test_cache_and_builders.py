import asyncio
import json

import pytest

from fundeval.cache import Cache
from fundeval.config import ROOT, Settings
from fundeval.judge import parse_judge
from fundeval.providers import (PROVIDERS, build_linkup, build_parallel_search, build_parallel_task, build_perplexity_answer,
                                build_perplexity_search, build_serper, keyword_queries)
from fundeval.schema import Query, load_queries

Q = Query("t-1", "tech", "fresh_news", "fast", "critical CVEs in Microsoft Exchange disclosed in the last 7 days",
          None, ["CVE ids"], ["msrc.microsoft.com"], "2026-12-21", "verify_at_run")


def test_cache_roundtrip_and_corrupt(tmp_path):
    c = Cache(tmp_path)
    c.put("linkup/standard", "a:1", {"x": 1})
    assert c.get("linkup/standard", "a:1") == {"x": 1}
    assert c.path("linkup/standard", "a:1").parent.name == "linkup_standard"
    c.put("p", "q", {"y": 2}, "answers")
    assert c.get("p", "q", "answers") == {"y": 2}
    c.path("p", "bad").parent.mkdir(parents=True, exist_ok=True)
    c.path("p", "bad").write_text("{not json")
    assert c.get("p", "bad") is None
    assert c.get("p", "missing") is None


@pytest.fixture
def keys(monkeypatch):
    for k in ("LINKUP_API_KEY", "PERPLEXITY_API_KEY", "PARALLEL_API_KEY", "SERPER_API_KEY"):
        monkeypatch.setenv(k, "test-" + k)


def test_builders_no_leak_and_recency(keys):
    s = Settings(run_date="2026-12-21", max_results=10)
    r = build_linkup(Q, s, "standard")
    assert r.json["outputType"] == "searchResults" and r.json["depth"] == "standard"
    assert "includeDomains" not in r.json and "fromDate" not in r.json
    s7 = Settings(run_date="2026-12-21", recency_days=7)
    assert build_linkup(Q, s7, "fast").json["fromDate"] == "2026-12-14"
    assert build_perplexity_search(Q, s7).json["search_after_date_filter"] == "12/14/2026"
    assert build_parallel_search(Q, s7, "basic").json["advanced_settings"]["source_policy"]["after_date"] == "2026-12-14"
    assert build_serper(Q, s7).json["tbs"] == "qdr:w"
    assert build_parallel_search(Q, s, "basic").headers == {"x-api-key": "test-PARALLEL_API_KEY"}
    assert build_serper(Q, s).headers == {"X-API-KEY": "test-SERPER_API_KEY"}


def test_perplexity_answer_modes(keys, monkeypatch):
    s = Settings(run_date="2026-12-21")
    r = build_perplexity_answer(Q, s)
    assert r.url.endswith("/v1/agent") and r.json["effort"] == "fast"
    monkeypatch.setenv("PERPLEXITY_ANSWER_API", "chat")
    r = build_perplexity_answer(Q, s)
    assert r.url.endswith("/chat/completions") and r.json["model"] == "sonar-pro"


def test_missing_key_raises(monkeypatch):
    monkeypatch.delenv("SERPER_API_KEY", raising=False)
    with pytest.raises(RuntimeError):
        build_serper(Q, Settings(run_date="2026-12-21"))


def test_keyword_queries():
    qs = keyword_queries(Q.query)
    assert 1 <= len(qs) <= 2
    assert all(3 <= len(q.split()) <= 6 for q in qs)
    assert keyword_queries("SEC chair") == ["SEC chair"]


def _judge_json(hits, nice=(), contradiction=None, declined=False):
    return "Sure: " + json.dumps({"must_include_hits": list(hits), "nice_to_include_hits": list(nice),
                                  "contradiction": contradiction, "declined": declined, "freshness_ok": True, "rationale": "r"})


def test_grade_is_decided_in_code():
    c = {"answer_says": "a", "gold_says": "b"}
    assert parse_judge(_judge_json([True, True], [False]), 2, 1)["grade"] == "correct"  # nice-to-have never fails a row
    assert parse_judge(_judge_json([True, False]), 2)["grade"] == "incomplete"  # misses a fact, says nothing false
    assert parse_judge(_judge_json([True], contradiction=c), 1)["grade"] == "incorrect"
    assert parse_judge(_judge_json([False], declined=True), 1)["grade"] == "not_attempted"
    assert parse_judge(_judge_json([True], declined=True), 1)["grade"] == "correct"  # trap rows


def test_parse_judge_fails_closed():
    for bad in ("I think it's right", _judge_json([True]), '{"must_include_hits": [true, true]}'):
        p = parse_judge(bad, 2)
        assert p["grade"] == "incorrect" and not p["parse_ok"]


def test_dataset_never_requires_a_source_for_accuracy():
    import re
    for q in load_queries(ROOT / "data" / "queries.jsonl"):
        assert q.must_include, q.id
        assert not any(re.search(r"\.gov source|pricing page|status page", m) for m in q.must_include), q.id


def test_track_b_vendors_get_no_sourcing_hint_and_linkup_cites_inline(keys):
    s = Settings(run_date="2026-12-21")
    for body in (build_perplexity_answer(Q, s).json, build_parallel_task(Q, s, "base").json):
        assert "primary source" not in json.dumps(body)
    assert build_linkup(Q, s, "deep", "sourcedAnswer").json["includeInlineCitations"] is True
    assert "includeInlineCitations" not in build_linkup(Q, s, "deep").json


DATED = "Today is 2026-12-22.\n" + Q.query


def test_every_track_b_vendor_is_told_the_run_date_in_front_of_the_question(keys, monkeypatch):
    s = Settings(run_date="2026-12-22")
    assert build_linkup(Q, s, "deep", "sourcedAnswer").json["q"] == DATED
    assert build_perplexity_answer(Q, s).json["input"] == DATED
    assert build_parallel_task(Q, s, "base").json["input"].endswith("Question: " + DATED)
    monkeypatch.setenv("PERPLEXITY_ANSWER_API", "chat")
    assert build_perplexity_answer(Q, s).json["messages"][-1]["content"] == DATED
    assert build_linkup(Q, s, "deep").json["q"] == Q.query  # Track A retrieval is unchanged


def test_claude_gets_the_date_with_the_question_and_not_in_the_system_prompt(monkeypatch):
    sent = {}

    class Resp:
        def model_dump(self, mode):
            return {"content": [], "usage": {}, "stop_reason": "end_turn"}

    class Client:
        class messages:
            @staticmethod
            async def create(**kw):
                sent.update(kw)
                return Resp()

    monkeypatch.setattr("fundeval.llm.anthropic_client", lambda *a: Client())
    asyncio.run(PROVIDERS["claude-websearch"].call(None, Q, Settings(run_date="2026-12-22")))
    assert sent["messages"] == [{"role": "user", "content": DATED}]
    assert "Today" not in sent["system"] and "2026" not in sent["system"]
