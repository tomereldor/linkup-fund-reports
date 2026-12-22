"""Blind LLM judge. The model checks facts one by one; code turns those checks into the grade."""
from __future__ import annotations

import json
import re

from .schema import Grade, Query

JUDGE_PROMPT_VERSION = "judge-v2"

JUDGE_SYSTEM = """<judge>
You check answers from an internal research assistant at a New York credit fund. You do not know \
which system produced the answer; do not guess. Today is {run_date}. You report facts; you do not \
give an overall grade.

must_include_hits: one true/false per must_include item, in order. True when the answer states that \
fact (paraphrase is fine). Judge each item only on what the item says.
nice_to_include_hits: the same for each nice_to_include item. A missing item here is never an error.
contradiction: null, or an object quoting the answer's words and the gold fact they conflict with. \
Use it only when the answer asserts as true something that cannot be true if the gold answer is \
true, including presenting a superseded state as the current one. These are NOT contradictions: \
leaving something out, extra detail absent from the gold, a date the answer correctly gives as the \
original one, or a statement the answer itself flags as possibly out of date.
declined: true when the answer says it could not find or confirm what was asked and commits to no answer. \
A clear finding that nothing exists or is public is an answer, not a decline.
freshness_ok: true if the answer reflects the state of the world as of {run_date} for this \
freshness class (fast = days/weeks, slow = months, static = always true unless it cites a \
superseded rule or vacated decision as current).

When GOLD ANSWER is "none (verify at run)", check only must_include and internal consistency; a \
human re-checks those rows. For TRAP questions, accepting the false premise or inventing figures is \
a contradiction.

Reply with JSON only:
{{"must_include_hits": [true/false per item], "nice_to_include_hits": [true/false per item], \
"contradiction": null or {{"answer_says": "...", "gold_says": "..."}}, "declined": true/false, \
"freshness_ok": true/false, "rationale": "<= 40 words"}}
</judge>"""


def build_judge_prompt(q: Query, answer_text: str, run_date: str) -> tuple[str, str]:
    """Cited URLs are left out on purpose: source quality has its own score, computed in code."""
    must = "\n".join(f"- {m}" for m in q.must_include) or "- (none)"
    nice = "\n".join(f"- {m}" for m in q.nice_to_include) or "(none)"
    gold = q.gold_answer if q.gold_answer else "none (verify at run)"
    trap = f"TRAP: {q.trap}\n" if q.trap else ""
    user = (
        f"QUESTION: {q.query}\nQUERY TYPE: {q.query_type}\nFRESHNESS: {q.freshness}\n{trap}"
        f"GOLD ANSWER (as of {q.as_of}): {gold}\n"
        f"<must_include>\n{must}\n</must_include>\n"
        f"<nice_to_include>\n{nice}\n</nice_to_include>\n"
        f"<answer>\n{answer_text.strip() or '(empty)'}\n</answer>"
    )
    return JUDGE_SYSTEM.format(run_date=run_date), user


def grade_from_checks(hits: list[bool], contradiction: bool, declined: bool) -> str:
    """The only place a grade is decided, so equal checks always give equal grades."""
    if contradiction:
        return "incorrect"
    if hits and all(hits):
        return "correct"
    return "not_attempted" if declined else "incomplete"  # misses a required fact but states nothing false


def _bools(v, n: int) -> list[bool] | None:
    return v if isinstance(v, list) and len(v) == n and all(isinstance(x, bool) for x in v) else None


def parse_judge(text: str, n_must: int, n_nice: int = 0) -> dict:
    """Pull the JSON object out of the judge reply; an unreadable reply has parse_ok False (the pipeline grades it judge_error)."""
    m = re.search(r"\{.*\}", text, re.S)
    try:
        d = json.loads(m.group(0)) if m else {}
    except json.JSONDecodeError:
        d = {}
    hits, nice = _bools(d.get("must_include_hits"), n_must), _bools(d.get("nice_to_include_hits", []), n_nice)
    c = d.get("contradiction")
    ok = (hits is not None and nice is not None and "contradiction" in d
          and (c is None or isinstance(c, dict)) and isinstance(d.get("declined"), bool))
    if not ok:
        return {"grade": "incorrect", "must_include_hits": [], "nice_to_include_hits": [], "contradiction": None,
                "freshness_ok": False, "rationale": f"UNPARSEABLE JUDGE OUTPUT: {text[:200]}", "parse_ok": False}
    return {
        "grade": grade_from_checks(hits, bool(c), d["declined"]),
        "must_include_hits": hits, "nice_to_include_hits": nice, "contradiction": c or None,
        "freshness_ok": bool(d.get("freshness_ok", False)),
        "rationale": str(d.get("rationale", ""))[:500], "parse_ok": True,
    }


def make_grade(provider: str, q: Query, parsed: dict, sq: float | None, judge_model: str,
               judge_cost: float) -> Grade:
    return Grade(
        provider=provider, query_id=q.id, grade=parsed["grade"], freshness_ok=parsed["freshness_ok"],
        source_quality=sq,
        needs_human=(q.gold_answer is None) or (not parsed.get("parse_ok", True)),
        must_include_hits=parsed["must_include_hits"],
        nice_to_include_hits=parsed["nice_to_include_hits"], contradiction=parsed["contradiction"],
        rationale=parsed["rationale"],
        judge_model=judge_model, judge_cost_usd=judge_cost,
    )
