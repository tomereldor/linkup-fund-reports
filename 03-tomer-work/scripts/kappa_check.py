#!/usr/bin/env python3
"""Judge-vs-human agreement on the label sheet. Prints grades only, never answer text.

python scripts/kappa_check.py --run-dir runs/2026-12-21
Two numbers: the four-grade kappa (the METHOD.md target), and kappa with incorrect and
not_attempted merged, because the human word "Bad" did not separate those two.
"""
import argparse
import csv
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from fundeval.labels import answer_sha  # noqa: E402
from fundeval.report import load_planted, load_records  # noqa: E402


def kappa(pairs):
    n = len(pairs)
    po = sum(j == h for j, h in pairs) / n
    cats = {c for p in pairs for c in p}
    pe = sum((sum(j == c for j, _ in pairs) / n) * (sum(h == c for _, h in pairs) / n) for c in cats)
    return po, ((po - pe) / (1 - pe) if pe < 1 else 1.0)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--run-dir", required=True)
    ap.add_argument("--labels", default=str(ROOT / "labels" / "human.csv"))
    ap.add_argument("--show", action="store_true", help="list each disagreement with the judge's reason")
    a = ap.parse_args()
    with open(a.labels, newline="", encoding="utf-8-sig") as f:
        human = {(r["provider"], r["query_id"], r["answer_sha"]): r["grade"].strip().lower() for r in csv.DictReader(f)}
    rows = load_records(Path(a.run_dir)) + load_planted(Path(a.run_dir))
    seen, pairs, planted, diff = set(), [], 0, []
    for r in rows:
        k = (r["provider"], r["query_id"], answer_sha(r.get("answer", "")))
        if k in human and k not in seen:
            seen.add(k)
            pairs.append((r["grade"], human[k]))
            planted += r["provider"] == "planted"
            if r["grade"] != human[k]:
                diff.append(r)
    print(f"labels {len(human)} · matched {len(pairs)} (planted {planted}) · unmatched {len(human) - len(pairs)}")
    if not pairs:
        return 1
    po, k4 = kappa(pairs)
    print(f"four grades: agreement {po:.3f} · kappa {k4:.3f}")
    m = lambda g: "bad" if g in ("incorrect", "not_attempted") else g  # noqa: E731
    po3, k3 = kappa([(m(j), m(h)) for j, h in pairs])
    print(f"incorrect+not_attempted merged: agreement {po3:.3f} · kappa {k3:.3f}")
    print("judge -> human : count")
    for (j, h), c in sorted(Counter(pairs).items()):
        print(f"  {j:14s} -> {h:14s}: {c}{'' if j == h else '   <- disagree'}")
    if a.show:
        for r in diff:
            k = (r["provider"], r["query_id"], answer_sha(r.get("answer", "")))
            print(f"\n== {r['provider']} {r['query_id']}: judge {r['grade']}, human {human[k]}\n   why: {r.get('rationale')}\n   answer: {r.get('answer', '')[:600]}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
