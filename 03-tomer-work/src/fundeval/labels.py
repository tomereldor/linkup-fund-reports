"""Blind label sheet for checking the judge against a human, and the import of the filled sheet."""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import random
import re
import sys
from collections import Counter
from pathlib import Path

from .config import DATA_DIR, ROOT, load_dev_ids
from .report import load_records
from .schema import GRADES, Query, load_queries

SHEET = ["row_id", "question", "reference_answer", "required_facts", "answer_text", "human_grade", "notes"]
KEY = ["row_id", "provider", "query_id", "answer_sha"]
_VENDOR = re.compile(r"\b(linkup(\.so)?|perplexity(\.ai)?|sonar|serper(\.dev)?|parallel(\.ai| ai| web systems)|claude|anthropic)\b", re.I)


# what blind() strips and scripts/check_blind.py looks for
_TOKEN = re.compile("\ue200.*?\ue201")
_URL = re.compile(r"https?://[^\s)\]>\"']+")
_MARKER = re.compile(r"\s?\[\d{1,2}(?:\s*,\s*\d{1,2})*\]")


NO_ANSWER = "No answer found."
_CANNED = re.compile(r"^\s*(I couldn't find this in the provided sources\.|I don't know\.)\s*$", re.I)


def answer_sha(text: str) -> str:
    """Ties a human label to the exact answer text it was given, so a later run cannot borrow it."""
    return hashlib.sha256((text or "").encode("utf-8")).hexdigest()[:12]


def blind(text: str, q: Query) -> str:
    """Drop citation styles, addresses and vendor names: each can tell a labeller who wrote the answer.

    The search arm and the no-search arm decline in different set words, so both read the same here.
    """
    if _CANNED.match(text or ""):
        return NO_ANSWER
    text = _TOKEN.sub("", text)
    text = re.sub(r"\[([^\]]*)\]\(https?://[^)\s]+\)", r"\1", text)  # keep a link's label
    text = _URL.sub("", text)
    text = _MARKER.sub("", text).replace("**", "")
    known = f"{q.query} {q.gold_answer} {' '.join(q.must_include)}".lower()  # a vendor the question is about stays
    return _VENDOR.sub(lambda m: m[0] if m[0].lower() in known else "[name removed]", text).strip()


def pick(rows: list[dict], n: int, rng: random.Random) -> list[dict]:
    """Every answer not graded correct when they fit, else an even spread over grades; then providers and queries."""
    pool = rng.sample(rows, len(rows))
    wrong = [r for r in pool if r["grade"] != "correct"]
    chosen = wrong if len(wrong) <= n else []
    if not any(r["provider"] == "no-search" for r in chosen) and len(chosen) < n:
        chosen = chosen + [r for r in pool if r["provider"] == "no-search"][:1]
    pool = [r for r in pool if r not in chosen]
    while pool and len(chosen) < n:
        count = {k: Counter(r[k] for r in chosen) for k in ("grade", "provider", "query_id")}
        best = min(pool, key=lambda r: [count[k][r[k]] for k in count])
        pool.remove(best)
        chosen.append(best)
    if len(wrong) > n:
        print(f"{len(wrong)} answers were not graded correct; {n} rows cannot hold them all, so the sheet is spread "
              "evenly over grades", file=sys.stderr)
    return chosen


def _write(path: Path, fields: list[str], rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8-sig") as f:  # BOM so Excel reads accents
        w = csv.DictWriter(f, fields, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)


def _read(path: Path, need: list[str]) -> list[dict]:
    with open(path, newline="", encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))
    if not rows or not set(need) <= set(rows[0]):
        sys.exit(f"{path}: expected comma-separated columns {need}")
    return rows


def main_sheet(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Write a blind label sheet and its separate key")
    ap.add_argument("--run-dir", required=True)
    ap.add_argument("--out-dir", default=str(ROOT / "labels"))
    ap.add_argument("--queries", default=str(DATA_DIR / "queries.jsonl"))
    ap.add_argument("--extra", help="jsonl of planted answers {query_id, answer}, added on top of --n")
    ap.add_argument("--n", type=int, default=25)
    ap.add_argument("--seed", type=int, default=20261221)
    ap.add_argument("--dev-ids", help="json {dev: [...]}; default config/dev_ids.json. Labels tune the judge, so test rows stay out")
    a = ap.parse_args(argv)
    out = Path(a.out_dir)
    if (out / "sheet.csv").exists() or (out / "key.csv").exists():
        sys.exit(f"a sheet or key already exists in {out}: move it first, it may hold human grades")
    qs = {q.id: q for q in load_queries(a.queries)}
    dev = load_dev_ids(Path(a.dev_ids) if a.dev_ids else None)
    rows = [r for r in load_records(Path(a.run_dir))
            if r["grade"] in GRADES and r["query_id"] in dev and qs[r["query_id"]].gold_answer]
    rng = random.Random(a.seed)
    chosen = pick(rows, a.n, rng)
    if a.extra:
        for line in Path(a.extra).read_text(encoding="utf-8").splitlines():
            if line.strip():
                d = json.loads(line)
                if d["query_id"] not in dev or not qs[d["query_id"]].gold_answer or not d["answer"].strip():
                    sys.exit(f"--extra: not a dev row, no reference answer, or empty answer: {line[:120]}")
                chosen.append({"provider": "planted", "query_id": d["query_id"], "answer": d["answer"]})
    rng.shuffle(chosen)
    for i, r in enumerate(chosen, 1):
        q = qs[r["query_id"]]
        r.update(row_id=f"r{i:02d}", answer_sha=answer_sha(r["answer"]), question=q.query, reference_answer=q.gold_answer,
                 required_facts="\n".join(f"- {m}" for m in q.must_include), answer_text=blind(r["answer"], q))
    _write(out / "sheet.csv", SHEET, chosen)
    _write(out / "key.csv", KEY, chosen)
    print(f"{len(chosen)} rows -> {out / 'sheet.csv'}; who wrote what is in key.csv: do not open it before labelling")
    return 0


def main_import(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Join a filled label sheet with its key into human.csv")
    ap.add_argument("--dir", default=str(ROOT / "labels"))
    d = Path(ap.parse_args(argv).dir)
    sheet, key = _read(d / "sheet.csv", ["row_id", "human_grade"]), _read(d / "key.csv", KEY)
    grade = {r["row_id"]: (r["human_grade"] or "").strip().lower() for r in sheet}
    ids = {k["row_id"] for k in key}
    problems = [f"{i}: grade {g!r} is not one of {', '.join(GRADES)}" for i, g in grade.items() if g not in GRADES]
    problems += [f"{i}: listed twice" for i, c in Counter(r["row_id"] for r in sheet).items() if c > 1]
    problems += [f"{i}: in only one of sheet.csv and key.csv" for i in sorted(ids ^ set(grade))]
    if problems:
        sys.exit("nothing written:\n" + "\n".join(problems))
    _write(d / "human.csv", ["provider", "query_id", "answer_sha", "grade"],
           [{**k, "grade": grade[k["row_id"]]} for k in key])
    print(f"{len(key)} labels -> {d / 'human.csv'}")
    return 0
