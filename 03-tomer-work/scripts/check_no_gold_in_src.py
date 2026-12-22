#!/usr/bin/env python3
"""Fail if a reference answer is copied into code or tests (docs/MASTERPLAN.md, rule B6).

    python scripts/check_no_gold_in_src.py [--min-chars 40]

Prints file paths and query ids only, never a reference answer.
"""
import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MIN_CHARS = 40  # consecutive characters of a reference answer that count as a copy; 20 matched generic phrases


def norm(text: str) -> str:
    return " ".join(text.split()).lower()


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Check that src/ and tests/ quote no reference answer")
    ap.add_argument("--root", default=str(ROOT))
    ap.add_argument("--queries", default=str(ROOT / "data" / "queries.jsonl"))
    ap.add_argument("--min-chars", type=int, default=MIN_CHARS)
    a = ap.parse_args(argv)
    n = a.min_chars
    root, queries = Path(a.root), Path(a.queries)
    if not queries.exists():
        print(f"FAIL: no dataset at {queries}")
        return 1
    rows = [json.loads(l) for l in queries.read_text(encoding="utf-8").splitlines() if l.strip()]
    answers = {r["id"]: norm(r["gold_answer"]) for r in rows if r.get("gold_answer")}
    pieces = {i: {g[k:k + n] for k in range(len(g) - n + 1)} for i, g in answers.items()}
    files = sorted(p for d in ("src", "tests") for p in (root / d).rglob("*")
                   if p.is_file() and "__pycache__" not in p.parts and p.suffix != ".pyc")
    found = 0
    for path in files:
        text = norm(path.read_text(encoding="utf-8", errors="ignore"))
        windows = {text[k:k + n] for k in range(len(text) - n + 1)}
        for qid, parts in pieces.items():
            if parts & windows:
                print(f"FAIL: {path.relative_to(root).as_posix()}: reference answer of {qid}")
                found += 1
    if found:
        return 1
    short = sum(len(g) < n for g in answers.values())  # no run of n characters to look for
    print(f"ok: {len(files)} files scanned, {len(answers) - short} answers checked, {short} shorter than {n} not checked")
    return 0


if __name__ == "__main__":
    sys.exit(main())
