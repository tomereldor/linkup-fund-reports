"""run -> answer -> judge, with every step cached on disk."""
from __future__ import annotations

import asyncio
import hashlib
import json
import logging
import os
from dataclasses import asdict
from datetime import datetime, timezone
from pathlib import Path

import httpx

from . import normalize
from .answer import (ANSWER_PROMPT_VERSION, NO_SEARCH_PROMPT_VERSION, build_answer_prompt,
                     build_no_search_prompt)
from .cache import Cache
from .config import Settings, load_authority_domains, load_pricing, ssl_verify
from .judge import JUDGE_PROMPT_VERSION, build_judge_prompt, make_grade, parse_judge
from .llm import LLM
from .providers import PROVIDERS, TRACK_B_REQUEST_VERSION, Provider, as_mock
from .router import ROUTER_PROMPT_VERSION, route_query
from .schema import Answer, Grade, Query
from .scoring import estimate_cost, source_quality

log = logging.getLogger("fundeval")


def _fp(*parts) -> str:
    return hashlib.sha256(json.dumps(parts, sort_keys=True, default=str).encode()).hexdigest()[:12]


class Pipeline:
    def __init__(self, run_dir: Path, settings: Settings, answer_llm: LLM, judge_llm: LLM,
                 force: bool = False, dry_run: bool = False):
        self.run_dir = Path(run_dir)
        self.cache = Cache(self.run_dir)
        self.s = settings
        self.answer_llm = answer_llm
        self.judge_llm = judge_llm
        self.force = force
        self.dry_run = dry_run  # vendor calls are faked
        self.latency_cache = Cache(self.run_dir / "latency")
        self.pricing = load_pricing()
        self.domains, self.suffixes = load_authority_domains()
        self.llm_sem = asyncio.Semaphore(max(1, settings.concurrency))
        self.stats = {"api_calls": 0, "cache_hits": 0, "errors": 0}
        self._routes: dict[str, asyncio.Future] = {}

    # ----------------------------------------------------------- step 0: router (routed arms only)
    async def _route(self, q: Query) -> dict:
        fp = _fp(ROUTER_PROMPT_VERSION, self.s.router_model, self.s.router_effort, self.answer_llm.name,
                 q.query, self.s.run_date)
        rec = None if self.force else self.cache.get("router", q.id)
        if rec and rec.get("fingerprint") == fp:
            return rec
        async with self.llm_sem:
            rec = await route_query(q.query, self.s.run_date, self.answer_llm, self.s.router_model,
                                    self.s.router_effort)
        price_key = self.s.router_model if self.answer_llm.name != "mock" else "mock-llm"
        rec = {"fingerprint": fp, **rec, "cost_usd": estimate_cost(price_key, {**rec["usage"], "calls": 0}, self.pricing),
               "model": self.s.router_model, "prompt_version": ROUTER_PROMPT_VERSION}
        self.cache.put("router", q.id, rec)
        return rec

    async def route(self, q: Query) -> dict:
        """One call per query, shared by every routed arm (in this run and, through the cache, later ones)."""
        if q.id not in self._routes:
            self._routes[q.id] = asyncio.ensure_future(self._route(q))
        return await self._routes[q.id]

    # ----------------------------------------------------------- step 1: retrieval / vendor answer
    def _raw_fp(self, p: Provider, intent: dict | None = None) -> str:
        """Track A values must never change: runs/ holds paid responses under them (tests/test_fingerprints.py)."""
        env = {k: v for k, v in os.environ.items() if k.startswith(("PERPLEXITY_ANSWER", "CLAUDE_WEBSEARCH"))}
        return _fp(p.name, self.s.max_results, self.s.content_chars if p.family == "parallel" else None,
                   self.s.recency_days, self.s.claude_websearch_model if p.family == "claude" else None, env,
                   *([TRACK_B_REQUEST_VERSION] if p.track == "B" else []),
                   *([intent] if intent else []), *(["mock"] if p.family == "mock" else []))

    async def fetch(self, client: httpx.AsyncClient, p: Provider, q: Query, sem: asyncio.Semaphore,
                    cache: Cache | None = None) -> dict:
        cache = cache or self.cache
        route, intent = None, None
        if p.routes:
            try:
                route = await self.route(q)
            except Exception as e:  # our failure, not the vendor's: no vendor call, and a rerun retries it
                self.stats["errors"] += 1
                return {"latency_ms": 0.0, "cost_usd": 0.0, "harness_error": True,
                        "error": f"router: {type(e).__name__}: {e}"[:800]}
            intent = route["intent"]
        fp = self._raw_fp(p, intent)
        old = cache.get(p.name, q.id)
        rec = None if self.force else old
        if rec and rec.get("fingerprint") == fp and not rec.get("error"):
            self.stats["cache_hits"] += 1
            rec.update(cached=True, route=route)
            return rec
        async with sem:
            try:
                raw, ms, usage = await p.call(client, q, self.s, *([intent] if intent else []))
                err = None
            except Exception as e:  # recorded, not cached as success; rerun retries it
                raw, ms, usage, err = {}, 0.0, {"calls": 0}, f"{type(e).__name__}: {e}"[:800]
                self.stats["errors"] += 1
                log.warning("%s %s failed: %s", p.name, q.id, err)
        self.stats["api_calls"] += 1
        cost = usage.get("reported_cost_usd")
        if cost is None:
            price_key = p.routes[intent["effort"]] if intent else p.price_key
            cost = estimate_cost(price_key, usage, self.pricing) if not err else 0.0
        rec = {"provider": p.name, "query_id": q.id, "fingerprint": fp, "latency_ms": ms,
               "usage": usage, "cost_usd": cost, "error": err,
               "fetched_at": datetime.now(timezone.utc).isoformat(), "response": raw}
        if not err:
            if old and old.get("fingerprint") != fp:  # runs/ is the only copy of paid responses: keep the old one
                cache.put(p.name, f"{q.id}.{old.get('fingerprint')}", old)
            cache.put(p.name, q.id, rec)
        rec.update(cached=False, route=route)
        return rec

    # ----------------------------------------------------------- step 2: answer
    async def answer(self, p: Provider, q: Query, raw_rec: dict) -> Answer:
        route = raw_rec.get("route") or {}
        base = dict(provider=p.name, track=p.track, query_id=q.id,
                    router_latency_ms=route.get("latency_ms", 0.0), router_cost_usd=route.get("cost_usd", 0.0),
                    retrieval_latency_ms=raw_rec["latency_ms"], retrieval_cost_usd=raw_rec["cost_usd"])
        if raw_rec.get("error"):
            return Answer(text="", cited_urls=[], error=raw_rec["error"],
                          harness_error=raw_rec.get("harness_error", False), **base)
        resp = raw_rec["response"]
        if p.track == "B":
            text, urls = normalize.TRACK_B_NORMALIZERS[p.family](resp)
            return Answer(text=text, cited_urls=urls, **base)

        results = normalize.TRACK_A_NORMALIZERS[p.family](resp, self.s.content_chars, self.s.run_date)
        results = results[: self.s.max_results]
        version = NO_SEARCH_PROMPT_VERSION if p.family == "none" else ANSWER_PROMPT_VERSION
        fp = _fp(version, self.s.answer_model, self.s.answer_effort, self.answer_llm.name,
                 raw_rec["fingerprint"], raw_rec.get("fetched_at"), self.s.run_date)
        cached = None if self.force else self.cache.get(p.name, q.id, "answers")
        if cached and cached.get("fingerprint") == fp:
            d = cached
        else:
            system, user = (build_no_search_prompt(q, self.s.run_date) if p.family == "none"
                            else build_answer_prompt(q, results, self.s.run_date))
            async with self.llm_sem:
                try:
                    text, usage, ms = await self.answer_llm.complete(
                        system=system, user=user, model=self.s.answer_model,
                        effort=self.s.answer_effort, max_tokens=8000)
                    if not text.strip():  # refusal or max_tokens used up: ours, not the vendor's
                        raise RuntimeError("empty reply")
                    err = None
                except Exception as e:
                    text, usage, ms, err = "", {}, 0.0, f"answerer: {type(e).__name__}: {e}"[:800]
            price_key = self.s.answer_model if self.answer_llm.name != "mock" else "mock-llm"
            d = {"fingerprint": fp, "text": text, "usage": usage, "latency_ms": ms, "error": err,
                 "cost_usd": estimate_cost(price_key, {**usage, "calls": 0}, self.pricing),
                 "answer_model": self.s.answer_model, "prompt_version": version}
            if not err:
                self.cache.put(p.name, q.id, d, "answers")
        return Answer(text=d["text"], cited_urls=normalize.urls_from_citations(d["text"], results),
                      answer_latency_ms=d["latency_ms"], answer_cost_usd=d["cost_usd"],
                      n_results=len(results), error=d.get("error"), harness_error=bool(d.get("error")), **base)

    # ----------------------------------------------------------- step 3: judge
    async def judge(self, q: Query, a: Answer) -> dict:
        sq = source_quality(a.cited_urls, q.gold_sources, self.domains, self.suffixes)
        fp = _fp(JUDGE_PROMPT_VERSION, self.s.judge_model, self.s.judge_effort, self.judge_llm.name,
                 a.text, q.gold_answer, q.must_include, q.nice_to_include, q.trap, self.s.run_date)
        cached = None if self.force else self.cache.get(a.provider, q.id, "judge")
        if cached and cached.get("fingerprint") == fp:
            # re-parse the stored reply, so a change to the grading rule needs no new LLM call
            parsed = parse_judge(cached["raw"], len(q.must_include), len(q.nice_to_include))
            if parsed["parse_ok"]:  # an unreadable stored reply is a miss: ask again
                return asdict(make_grade(a.provider, q, parsed, sq, cached["grade"]["judge_model"],
                                         cached["grade"]["judge_cost_usd"]))
        system, user = build_judge_prompt(q, a.text, self.s.run_date)
        async with self.llm_sem:
            try:
                text, usage, _ = await self.judge_llm.complete(
                    system=system, user=user, model=self.s.judge_model,
                    effort=self.s.judge_effort, max_tokens=8000)
            except Exception as e:
                return self._judge_error(a.provider, q, sq, f"{type(e).__name__}: {e}")
        price_key = self.s.judge_model if self.judge_llm.name != "mock" else "mock-llm"
        cost = estimate_cost(price_key, {**usage, "calls": 0}, self.pricing)
        parsed = parse_judge(text, len(q.must_include), len(q.nice_to_include))
        if not parsed["parse_ok"]:
            return self._judge_error(a.provider, q, sq, f"unreadable reply: {text[:200]}", cost)
        grade = asdict(make_grade(a.provider, q, parsed, sq, self.s.judge_model, cost))
        self.cache.put(a.provider, q.id, {"fingerprint": fp, "grade": grade, "raw": text}, "judge")
        return grade

    def _judge_error(self, provider: str, q: Query, sq: float | None, why: str, cost: float = 0.0) -> dict:
        """Our failure: not a grade on the answer, and not cached, so a rerun retries it."""
        self.stats["errors"] += 1
        log.warning("judge %s %s failed: %s", provider, q.id, why)
        return asdict(Grade(provider, q.id, "judge_error", False, sq, False, rationale=f"judge: {why}"[:800],
                            judge_model=self.s.judge_model, judge_cost_usd=cost))

    # ----------------------------------------------------------- orchestration
    async def run_one(self, client, p: Provider, q: Query, sem) -> dict:
        raw = await self.fetch(client, p, q, sem)
        a = await self.answer(p, q, raw)
        if a.error and not a.text:
            g = {"grade": "harness_error" if a.harness_error else "error", "freshness_ok": False, "source_quality": None,
                 "needs_human": False, "must_include_hits": [], "nice_to_include_hits": [],
                 "contradiction": None, "rationale": a.error,
                 "judge_model": "", "judge_cost_usd": 0.0}
        else:
            g = await self.judge(q, a)
        route = raw.get("route") or {}
        intent = route.get("intent")
        return {
            "run_date": self.s.run_date, "provider": p.name, "track": p.track, "query_id": q.id,
            "team": q.team, "query_type": q.query_type, "freshness": q.freshness,
            "gold_status": q.gold_status, "trap": bool(q.trap),
            "grade": g["grade"], "freshness_ok": g["freshness_ok"], "source_quality": g["source_quality"],
            "needs_human": g["needs_human"], "must_include_hits": g["must_include_hits"],
            "nice_to_include_hits": g["nice_to_include_hits"], "contradiction": g["contradiction"],
            "rationale": g["rationale"],
            "retrieval_latency_ms": round(a.retrieval_latency_ms, 1),
            "answer_latency_ms": round(a.answer_latency_ms, 1),
            "total_latency_ms": round(a.total_latency_ms, 1),
            "router_latency_ms": round(a.router_latency_ms, 1), "router_cost_usd": a.router_cost_usd,
            "router_intent": intent, "router_fallback": route.get("fallback"),
            "router_dropped": p.dropped(intent) if intent else None,
            "retrieval_cost_usd": a.retrieval_cost_usd, "answer_cost_usd": a.answer_cost_usd,
            "total_cost_usd": a.total_cost_usd, "judge_cost_usd": g.get("judge_cost_usd", 0.0),
            "n_results": a.n_results, "n_cited": len(set(a.cited_urls)), "cached": raw.get("cached", False),
            "error": a.error, "answer": a.text, "cited_urls": a.cited_urls,
        }

    def _provider(self, name: str) -> Provider:
        return as_mock(PROVIDERS[name]) if self.dry_run else PROVIDERS[name]

    @staticmethod
    def _merge_jsonl(path: Path, rows: list[dict]) -> None:
        """Replace rows for the same (provider, query), keep the rest from earlier invocations."""
        key = lambda r: (r["provider"], r["query_id"])
        old = [json.loads(l) for l in path.read_text(encoding="utf-8").splitlines() if l.strip()] if path.exists() else []
        merged = {key(r): r for r in old + rows}
        path.parent.mkdir(parents=True, exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            for k in sorted(merged):
                f.write(json.dumps(merged[k], ensure_ascii=False) + "\n")

    async def run_latency(self, providers: list[str], queries: list[Query]) -> list[dict]:
        """Vendor calls only, one at a time, cached apart from the eval. Routed arms reuse the eval's router output."""
        rows, sem = [], asyncio.Semaphore(1)
        async with httpx.AsyncClient(verify=ssl_verify(), http2=False) as client:
            for p in map(self._provider, providers):
                if p.family == "none":
                    continue
                for q in queries:
                    rec = await self.fetch(client, p, q, sem, self.latency_cache)
                    rows.append({"provider": p.name, "query_id": q.id, "run_date": self.s.run_date,
                                 "latency_ms": round(rec["latency_ms"], 1), "cost_usd": rec["cost_usd"],
                                 "error": rec["error"]})
        self._merge_jsonl(self.run_dir / "latency" / "latency.jsonl", rows)
        return rows

    async def grade_planted(self, queries: list[Query], planted: list[dict]) -> list[dict]:
        """Judge hand-written answers so they enter kappa. Saved to planted.jsonl, never to records.jsonl."""
        qs = {q.id: q for q in queries}

        async def one(d: dict) -> dict:
            q = qs[d["query_id"]]
            g = await self.judge(q, Answer(provider="planted", track="A", query_id=q.id, text=d["answer"], cited_urls=[]))
            return {"provider": "planted", "query_id": q.id, "answer": d["answer"], "grade": g["grade"],
                    "needs_human": g["needs_human"], "must_include_hits": g["must_include_hits"],
                    "contradiction": g["contradiction"], "rationale": g["rationale"],
                    "judge_model": g["judge_model"], "judge_cost_usd": g["judge_cost_usd"]}

        rows = sorted(await asyncio.gather(*map(one, planted)), key=lambda r: r["query_id"])
        self._merge_jsonl(self.run_dir / "planted.jsonl", rows)
        return rows

    async def run(self, providers: list[str], queries: list[Query]) -> list[dict]:
        self.run_dir.mkdir(parents=True, exist_ok=True)
        rows: list[dict] = []
        async with httpx.AsyncClient(verify=ssl_verify(), http2=False) as client:
            tasks = []
            for name in providers:
                p = self._provider(name)
                sem = asyncio.Semaphore(max(1, self.s.concurrency))
                tasks += [self.run_one(client, p, q, sem) for q in queries]
            for coro in asyncio.as_completed(tasks):
                rows.append(await coro)
        rows.sort(key=lambda r: (r["provider"], r["query_id"]))
        self._merge_jsonl(self.run_dir / "records.jsonl", rows)
        meta = {"dry_run": self.dry_run, "settings": asdict(self.s), "providers": providers, "n_queries": len(queries),
                "answer_llm": self.answer_llm.name, "judge_llm": self.judge_llm.name,
                "answer_prompt": ANSWER_PROMPT_VERSION, "judge_prompt": JUDGE_PROMPT_VERSION,
                "no_search_prompt": NO_SEARCH_PROMPT_VERSION, "router_prompt": ROUTER_PROMPT_VERSION,
                "stats": self.stats, "finished_at": datetime.now(timezone.utc).isoformat()}
        (self.run_dir / "run_meta.json").write_text(json.dumps(meta, indent=1, default=str), encoding="utf-8")
        return rows
