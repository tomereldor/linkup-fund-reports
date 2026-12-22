"""Pipeline behaviour through run(), with stub LLMs and vendor calls replaced. No network."""
import asyncio
import inspect
import json

import pytest

from fundeval.config import Settings
from fundeval.pipeline import Pipeline
from fundeval.router import parse_intent, route_query
from fundeval.schema import Query

S = Settings(run_date="2026-12-21")
Q = Query("t-1", "TEAM-SECRET", "TYPE-SECRET", "fast", "What did the SEC adopt in the last 7 days?", "GOLD-SECRET",
          ["MUST-SECRET"], ["gold-secret.gov"], "2026-12-21", "verified")
GOOD = json.dumps({"must_include_hits": [True], "nice_to_include_hits": [], "contradiction": None,
                   "declined": False, "freshness_ok": True, "rationale": "r"})


class StubLLM:
    name = "stub"

    def __init__(self, judge=GOOD, router='{"effort": "deep", "since_days": 7, "domains": ["sec.gov"]}'):
        self.judge, self.router, self.calls = judge, router, []

    async def complete(self, *, system, user, model, effort, max_tokens):
        kind = "judge" if "<judge>" in system else "router" if "<router>" in system else "answer"
        self.calls.append((kind, system, user))
        text = {"judge": self.judge, "router": self.router, "answer": "It adopted X [1]"}[kind]
        if isinstance(text, Exception):
            raise text
        return text, {"input_tokens": 1000, "output_tokens": 100}, 7.0

    def of(self, kind):
        return [c for c in self.calls if c[0] == kind]


def run(tmp_path, providers, llm, **kw):
    pipe = Pipeline(tmp_path, S, llm, llm, **kw)
    return {r["provider"]: r for r in asyncio.run(pipe.run(providers, [Q]))}, pipe


def test_cached_judge_output_is_regraded_in_code_without_a_new_call(tmp_path):
    llm = StubLLM(judge=GOOD.replace("[true]", "[false]"))
    run(tmp_path, ["mock"], llm)
    path = tmp_path / "mock" / "judge" / "t-1.json"
    old = json.loads(path.read_text())
    old["grade"]["grade"] = "incorrect"  # what the earlier rule stored
    path.write_text(json.dumps(old))
    n = len(llm.calls)
    rows, _ = run(tmp_path, ["mock"], llm)
    assert rows["mock"]["grade"] == "incomplete" and len(llm.calls) == n


def test_changed_track_b_request_keeps_the_earlier_paid_response(tmp_path):
    pipe = Pipeline(tmp_path, S, StubLLM(), StubLLM())
    pipe.cache.put("mock-e2e", "t-1", {"fingerprint": "old", "response": {"answer": "paid"}})
    asyncio.run(pipe.run(["mock-e2e"], [Q]))
    assert pipe.stats["api_calls"] == 1
    assert pipe.cache.get("mock-e2e", "t-1.old")["response"] == {"answer": "paid"}


# ------------------------------------------------------------------ no-search arm
def test_no_search_answers_from_memory_at_zero_retrieval_cost(tmp_path):
    llm = StubLLM()
    rows, pipe = run(tmp_path, ["no-search"], llm)
    r = rows["no-search"]
    assert r["track"] == "A" and r["retrieval_cost_usd"] == 0 and r["n_results"] == 0 and r["cited_urls"] == []
    (_, system, user), = llm.of("answer")
    assert "I don't know" in system and "from memory" in system and "<results>" not in user
    assert pipe.cache.get("no-search", "t-1", "answers")["prompt_version"] == "answer-nosearch-v1"


# ------------------------------------------------------------------ routed arms
ROUTED = ["linkup-routed", "perplexity-routed", "parallel-routed"]


@pytest.fixture
def vendors(monkeypatch):
    """Records each vendor request and returns an empty result list."""
    for k in ("LINKUP_API_KEY", "PERPLEXITY_API_KEY", "PARALLEL_API_KEY"):
        monkeypatch.setenv(k, "test")
    sent = {}

    async def fake(client, method, url, *, json_body=None, **kw):
        sent[url.split("/")[2]] = json_body
        return {"results": []}, 12.0
    monkeypatch.setattr("fundeval.providers.request_json", fake)
    return sent


def test_one_router_call_is_shared_and_mapped_to_each_vendor(tmp_path, vendors):
    llm = StubLLM()
    rows, _ = run(tmp_path, ROUTED, llm)
    assert len(llm.of("router")) == 1
    lk, px, pl = vendors["api.linkup.so"], vendors["api.perplexity.ai"], vendors["api.parallel.ai"]
    assert (lk["depth"], lk["fromDate"], lk["includeDomains"]) == ("deep", "2026-12-14", ["sec.gov"])
    assert (px["search_after_date_filter"], px["search_domain_filter"]) == ("12/14/2026", ["sec.gov"])
    assert "search_type" not in px
    assert pl["mode"] == "advanced"
    assert pl["advanced_settings"]["source_policy"] == {"after_date": "2026-12-14", "include_domains": ["sec.gov"]}
    assert rows["linkup-routed"]["router_dropped"] == []
    assert rows["perplexity-routed"]["router_dropped"] == ["effort"]  # no deeper mode to ask for
    # Sonnet 5.5: 1000 in at $2/M + 100 out at $10/M = $0.003, on top of the $0.05 deep search
    r = rows["linkup-routed"]
    assert r["router_cost_usd"] == pytest.approx(0.003) and r["retrieval_cost_usd"] == pytest.approx(0.05)
    assert r["total_cost_usd"] == pytest.approx(0.003 + 0.05 + r["answer_cost_usd"])
    assert r["total_latency_ms"] == pytest.approx(7 + 12 + 7)

    run(tmp_path, ROUTED, llm)
    assert len(llm.of("router")) == 1  # cached on disk


def test_quick_effort_uses_each_vendors_fast_mode(tmp_path, vendors):
    rows, _ = run(tmp_path, ROUTED, StubLLM(router='{"effort": "quick", "since_days": null, "domains": []}'))
    assert vendors["api.linkup.so"]["depth"] == "fast" and "includeDomains" not in vendors["api.linkup.so"]
    assert vendors["api.perplexity.ai"]["search_type"] == "fast" and vendors["api.parallel.ai"]["mode"] == "fast"
    assert rows["perplexity-routed"]["retrieval_cost_usd"] == pytest.approx(0.001)


def test_a_new_intent_refetches(tmp_path, vendors):
    run(tmp_path, ["linkup-routed"], StubLLM())
    (tmp_path / "router" / "t-1.json").unlink()
    _, pipe = run(tmp_path, ["linkup-routed"], StubLLM(router='{"effort": "quick", "since_days": null, "domains": []}'))
    assert pipe.stats["api_calls"] == 1 and vendors["api.linkup.so"]["depth"] == "fast"


def test_router_prompt_holds_nothing_but_the_question_and_date(tmp_path, vendors):
    llm = StubLLM()
    run(tmp_path, ROUTED, llm)
    (_, system, user), = llm.of("router")
    assert user == Q.query and "2026-12-21" in system
    assert "SECRET" not in system + user and "gold-secret" not in system + user
    assert list(inspect.signature(route_query).parameters) == ["text", "run_date", "llm", "model", "effort"]


@pytest.mark.parametrize("bad", [
    "no json", '{"effort": "max", "since_days": null, "domains": []}', '{"effort": "deep", "since_days": 0, "domains": []}',
    '{"effort": "deep", "since_days": true, "domains": []}', '{"effort": "deep", "since_days": null, "domains": "sec.gov"}',
    '{"effort": "deep", "since_days": null, "domains": ["https://sec.gov/x"]}', '{"effort": "deep", "domains": []}',
    '{"effort": "deep", "since_days": null, "domains": [], "query_type": "x"}', '["deep"]',
    '{"effort": ["deep"], "since_days": null, "domains": []}'])
def test_bad_router_output_falls_back_and_says_so(tmp_path, vendors, bad):
    rows, _ = run(tmp_path, ["linkup-routed"], StubLLM(router=bad))
    r = rows["linkup-routed"]
    assert r["router_intent"] == {"effort": "standard", "since_days": None, "domains": []} and r["router_fallback"]
    assert vendors["api.linkup.so"]["depth"] == "standard" and "fromDate" not in vendors["api.linkup.so"]


def test_fenced_router_json_is_accepted():
    assert parse_intent('```json\n{"effort": "quick", "since_days": 30, "domains": ["www.SEC.gov"]}\n```') == \
        {"effort": "quick", "since_days": 30, "domains": ["sec.gov"]}


def test_router_api_failure_is_a_harness_error_row_and_is_retried(tmp_path, vendors):
    rows, _ = run(tmp_path, ROUTED, StubLLM(router=RuntimeError("529 overloaded")))
    assert {r["grade"] for r in rows.values()} == {"harness_error"} and not vendors
    rows, _ = run(tmp_path, ROUTED, StubLLM())
    assert {r["grade"] for r in rows.values()} == {"correct"}


# ------------------------------------------------------------------ latency pass
def test_latency_pass_is_serial_apart_from_the_eval_cache_and_uses_no_answerer_or_judge(tmp_path, monkeypatch, vendors):
    live, peak = 0, 0

    async def fake(*a, **kw):
        nonlocal live, peak
        live += 1
        peak = max(peak, live)
        await asyncio.sleep(0)
        live -= 1
        return {"results": []}, 12.0
    monkeypatch.setattr("fundeval.providers.request_json", fake)
    qs = [Q, Query("t-2", "tech", "x", "slow", "Another question?", None, ["a"], [], "", "draft")]
    llm = StubLLM()
    pipe = Pipeline(tmp_path, S, llm, llm)
    rows = asyncio.run(pipe.run_latency(["linkup-standard", "no-search", "linkup-routed"], qs))
    assert peak == 1 and {c[0] for c in llm.calls} == {"router"}
    assert {(r["provider"], r["latency_ms"]) for r in rows} == {("linkup-standard", 12.0), ("linkup-routed", 12.0)}
    assert (tmp_path / "latency" / "linkup-standard" / "t-1.json").exists()
    assert not (tmp_path / "linkup-standard").exists() and not (tmp_path / "records.jsonl").exists()
    again = Pipeline(tmp_path, S, llm, llm)
    asyncio.run(again.run_latency(["linkup-standard"], qs))
    assert again.stats["api_calls"] == 0
    assert len((tmp_path / "latency" / "latency.jsonl").read_text().splitlines()) == 4  # earlier rows kept


# ------------------------------------------------------------------ our own failures
def test_judge_api_failure_has_its_own_grade_and_is_retried(tmp_path):
    rows, _ = run(tmp_path, ["mock"], StubLLM(judge=RuntimeError("529 overloaded")))
    r = rows["mock"]
    assert r["grade"] == "judge_error" and "529" in r["rationale"] and not r["needs_human"]
    assert not (tmp_path / "mock" / "judge").exists()
    rows, _ = run(tmp_path, ["mock"], StubLLM())
    assert rows["mock"]["grade"] == "correct"


def test_answerer_failure_is_ours_and_is_retried(tmp_path):
    class Down(StubLLM):
        async def complete(self, *, system, **kw):
            if "<judge>" not in system:
                raise RuntimeError("529 overloaded")
            return await super().complete(system=system, **kw)

    rows, _ = run(tmp_path, ["mock", "no-search"], Down())
    assert {r["grade"] for r in rows.values()} == {"harness_error"}
    assert rows["mock"]["error"].startswith("answerer: ")
    rows, _ = run(tmp_path, ["mock"], StubLLM())
    assert rows["mock"]["grade"] == "correct"


def test_a_failed_vendor_call_still_counts_against_the_vendor(tmp_path, monkeypatch, vendors):
    async def down(*a, **kw):
        raise RuntimeError("HTTP 500")
    monkeypatch.setattr("fundeval.providers.request_json", down)
    rows, _ = run(tmp_path, ["linkup-standard"], StubLLM())
    assert rows["linkup-standard"]["grade"] == "error"


@pytest.mark.parametrize("bad", ["", '{"must_include_hits": [tr', "I think it is right.", '{"declined": false}'])
def test_unreadable_judge_reply_is_a_judge_error_and_is_retried(tmp_path, bad):
    rows, pipe = run(tmp_path, ["mock"], StubLLM(judge=bad))
    r = rows["mock"]
    assert r["grade"] == "judge_error" and not r["needs_human"] and pipe.stats["errors"] == 1
    assert not (tmp_path / "mock" / "judge").exists()
    rows, _ = run(tmp_path, ["mock"], StubLLM())
    assert rows["mock"]["grade"] == "correct"


def test_unreadable_cached_judge_reply_is_asked_again(tmp_path):
    run(tmp_path, ["mock"], StubLLM())
    path = tmp_path / "mock" / "judge" / "t-1.json"
    old = json.loads(path.read_text())
    old["raw"] = "not json"
    path.write_text(json.dumps(old))
    rows, pipe = run(tmp_path, ["mock"], StubLLM(judge="still not json"))
    assert rows["mock"]["grade"] == "judge_error" and pipe.stats["errors"] == 1
    rows, _ = run(tmp_path, ["mock"], StubLLM())
    assert rows["mock"]["grade"] == "correct"


@pytest.mark.parametrize("empty", ["", "  \n "])
def test_an_empty_answerer_reply_is_a_harness_error_and_is_retried(tmp_path, empty):
    class Silent(StubLLM):
        async def complete(self, *, system, **kw):
            if "<judge>" not in system:
                return empty, {"input_tokens": 1000, "output_tokens": 8000}, 7.0
            return await super().complete(system=system, **kw)

    llm = Silent()
    rows, _ = run(tmp_path, ["mock"], llm)
    assert rows["mock"]["grade"] == "harness_error" and rows["mock"]["error"].startswith("answerer: ")
    assert not llm.of("judge") and not (tmp_path / "mock" / "answers").exists()
    rows, _ = run(tmp_path, ["mock"], StubLLM())
    assert rows["mock"]["grade"] == "correct"
