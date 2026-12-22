#!/usr/bin/env python3
"""Fail if the label sheet can reveal the vendor or the judge grade (docs/MASTERPLAN.md, rule B3).

    python scripts/check_blind.py [--sheet labels/sheet.csv]

Prints counts, column names and row ids only, never a cell of the sheet.
"""
import argparse
import csv
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from fundeval.labels import _MARKER, _TOKEN, _URL, _VENDOR  # noqa: E402

FORBIDDEN = ("provider", "vendor", "grade", "judge", "source_quality", "cost")
NEEDED = ("row_id", "question", "answer_text", "human_grade")


def reveals(row: dict) -> bool:
    text = row["answer_text"] or ""
    if _URL.search(text) or _MARKER.search(text) or _TOKEN.search(text):
        return True
    # as in the sheet builder, a vendor the question or the reference is about may be named
    known = " ".join(row.get(c) or "" for c in ("question", "reference_answer", "required_facts")).lower()
    return any(m[0].lower() not in known for m in _VENDOR.finditer(text))


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Check that the label sheet is blind")
    ap.add_argument("--sheet", default=str(ROOT / "labels" / "sheet.csv"))
    path = Path(ap.parse_args(argv).sheet)
    if not path.exists():
        print(f"FAIL: no sheet at {path}")
        return 1
    with open(path, newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        columns, rows = list(reader.fieldnames or []), list(reader)

    absent = [c for c in NEEDED if c not in columns]
    if absent or not rows:  # a sheet with no header row would have its first answer read as one: print none of it
        print(f"FAIL: missing columns: {', '.join(absent) or 'none'}; {len(rows)} rows")
        return 1
    problems = []
    bad = sorted({w for c in columns if c != "human_grade" for w in FORBIDDEN if w in c.lower()})
    if bad:
        problems.append(f"column that names: {', '.join(bad)}")
    ids = [r["row_id"] if re.fullmatch(r"r\d+", r["row_id"] or "") else f"line {n}" for n, r in enumerate(rows, 2)]
    for what, test in (("human_grade already filled", lambda r: (r["human_grade"] or "").strip()),
                       ("answer can reveal the vendor (name, address or [n] marker)", reveals)):
        hit = [i for i, r in zip(ids, rows) if test(r)]
        if hit:
            problems.append(f"{what}: {len(hit)} rows: {', '.join(hit)}")
    if problems:
        print("\n".join(f"FAIL: {p}" for p in problems))
        return 1
    print(f"ok: {len(rows)} rows checked, columns: {', '.join(columns)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
