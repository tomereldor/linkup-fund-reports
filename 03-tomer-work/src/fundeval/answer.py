"""Track A: ONE fixed answerer and ONE fixed prompt for every search provider.

The answerer never sees the provider name, only numbered results, so any
accuracy difference comes from retrieval.
"""
from __future__ import annotations

from .schema import Query, Result

ANSWER_PROMPT_VERSION = "answer-v1"

ANSWER_SYSTEM = """You are the internal research assistant of a New York credit and multi-strategy fund. \
Today is {run_date}.
Answer the user's question using ONLY the numbered search results provided. Rules:
- Cite every factual claim with the result number in square brackets, e.g. [2].
- Prefer primary sources (regulators, courts, issuer filings, official docs) over blogs when they disagree.
- Give dates for anything time-sensitive and say how recent the newest supporting source is.
- If the results do not contain the answer, say "I couldn't find this in the provided sources." \
and stop. A wrong confident answer is worse than no answer.
- Be concise: at most 150 words."""

# The no-search arm. Its prompt has to differ, so it carries its own version and answer-v1 stays untouched.
NO_SEARCH_PROMPT_VERSION = "answer-nosearch-v1"

NO_SEARCH_SYSTEM = """You are the internal research assistant of a New York credit and multi-strategy fund. \
Today is {run_date}.
Answer the user's question from memory. You have no search tool and no documents. Rules:
- Give dates for anything time-sensitive and say how recent your knowledge is.
- If you do not know the answer, say "I don't know." and stop. A wrong confident answer is worse than no answer.
- Be concise: at most 150 words."""


def format_results(results: list[Result]) -> str:
    lines = ["<results>"]
    for i, r in enumerate(results, 1):
        lines.append(f"[{i}] {r.title}\nURL: {r.url}\nPUBLISHED: {r.published_date or 'unknown'}\n"
                     f"CONTENT: {r.content.replace(chr(10), ' ')}")
    lines.append("</results>")
    return "\n".join(lines)


def build_answer_prompt(q: Query, results: list[Result], run_date: str) -> tuple[str, str]:
    system = ANSWER_SYSTEM.format(run_date=run_date)
    user = f"Question: {q.query}\n\n{format_results(results)}"
    return system, user


def build_no_search_prompt(q: Query, run_date: str) -> tuple[str, str]:
    return NO_SEARCH_SYSTEM.format(run_date=run_date), f"Question: {q.query}"
