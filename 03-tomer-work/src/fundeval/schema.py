"""Common data shapes shared by every provider, the answerer, the judge and the report."""
from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any


@dataclass
class Query:
    id: str
    team: str
    query_type: str
    freshness: str
    query: str
    gold_answer: str | None
    must_include: list[str]
    gold_sources: list[str]
    as_of: str
    gold_status: str
    trap: str | None = None
    nice_to_include: list[str] = field(default_factory=list)

    @classmethod
    def from_dict(cls, d: dict[str, Any]) -> "Query":
        return cls(
            id=d["id"],
            team=d["team"],
            query_type=d["query_type"],
            freshness=d["freshness"],
            query=d["query"],
            gold_answer=d.get("gold_answer"),
            must_include=list(d.get("must_include") or []),
            gold_sources=list(d.get("gold_sources") or []),
            as_of=d.get("as_of", ""),
            gold_status=d.get("gold_status", "draft"),
            trap=d.get("trap"),
            nice_to_include=list(d.get("nice_to_include") or []),
        )


def load_queries(path: str | Path) -> list[Query]:
    out: list[Query] = []
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                out.append(Query.from_dict(json.loads(line)))
    return out


@dataclass
class Result:
    """One normalized search result. Every Track A provider maps to this."""

    title: str
    url: str
    content: str  # snippet or page excerpt, whichever the provider gives
    published_date: str | None = None  # ISO date (YYYY-MM-DD) when known

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class CallLog:
    """What one external call cost and how long it took."""

    provider: str
    query_id: str
    latency_ms: float
    cost_usd: float
    cached: bool
    usage: dict[str, Any] = field(default_factory=dict)
    error: str | None = None


@dataclass
class Answer:
    """Final answer text for one (provider, query), from either track."""

    provider: str
    track: str  # "A" or "B"
    query_id: str
    text: str
    cited_urls: list[str]
    retrieval_latency_ms: float = 0.0
    answer_latency_ms: float = 0.0
    retrieval_cost_usd: float = 0.0
    answer_cost_usd: float = 0.0
    router_latency_ms: float = 0.0
    router_cost_usd: float = 0.0
    n_results: int = 0
    error: str | None = None
    harness_error: bool = False  # the failed step was ours (router, answerer), not the vendor's API

    @property
    def total_latency_ms(self) -> float:
        return self.router_latency_ms + self.retrieval_latency_ms + self.answer_latency_ms

    @property
    def total_cost_usd(self) -> float:
        return self.router_cost_usd + self.retrieval_cost_usd + self.answer_cost_usd


GRADES = ("correct", "incomplete", "incorrect", "not_attempted")
# Rows our own side failed on: no verdict on the vendor, so they stay out of every rate and are only counted.
UNSCORED = ("judge_error", "harness_error")


@dataclass
class Grade:
    provider: str
    query_id: str
    grade: str  # one of GRADES
    freshness_ok: bool
    source_quality: float | None  # share of cited URLs on authority list; None if no citations
    needs_human: bool
    must_include_hits: list[bool] = field(default_factory=list)
    nice_to_include_hits: list[bool] = field(default_factory=list)
    contradiction: dict | None = None
    rationale: str = ""
    judge_model: str = ""
    judge_cost_usd: float = 0.0
