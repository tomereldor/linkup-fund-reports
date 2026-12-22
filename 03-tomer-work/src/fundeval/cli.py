"""Command-line entry points: `run` (fetch -> answer -> judge) and `report`."""
from __future__ import annotations

import argparse
import asyncio
import json
import logging
import os
import sys
from datetime import date
from pathlib import Path

from .config import DATA_DIR, ROOT, RUNS_DIR, Settings, load_dotenv
from .llm import AnthropicLLM, MockLLM
from .pipeline import Pipeline
from .providers import MOCK_PROVIDERS, PROVIDERS, TRACK_A_DEFAULT, TRACK_B_DEFAULT
from .report import build_report
from .schema import load_queries


SETS = {"A": TRACK_A_DEFAULT, "B": TRACK_B_DEFAULT, "all": TRACK_A_DEFAULT + TRACK_B_DEFAULT, "mocks": MOCK_PROVIDERS}


def _providers(arg: str | None, dry: bool) -> list[str]:
    arg = arg or ("mocks" if dry else "all")
    names = [n for p in arg.split(",") if p.strip() for n in SETS.get(p.strip(), [p.strip()])]
    bad = [n for n in names if n not in PROVIDERS]
    if bad:
        sys.exit(f"unknown providers: {bad}. Known: {sorted(PROVIDERS)}")
    return list(dict.fromkeys(names))


def _refuse_paid_dir(run_dir: Path) -> None:
    """A dry run writes fake answers and grades; never let it land on real ones."""
    p = run_dir / "run_meta.json"
    if p.exists():
        meta = json.loads(p.read_text(encoding="utf-8"))
        if not meta.get("dry_run") and not set(meta.get("providers", [])) <= set(MOCK_PROVIDERS):
            sys.exit(f"{run_dir} holds paid responses; a dry run needs its own --run-dir")


def main_run(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Run the search-API eval")
    ap.add_argument("--providers", help="comma list of names and sets (A, B, all, mocks). Default: PROVIDERS, else all; mocks in a dry run")
    ap.add_argument("--dry-run", action="store_true", help="every vendor call, answerer and judge faked; no keys. PROVIDER=mock does the same")
    ap.add_argument("--latency", action="store_true",
                    help="time vendor calls one at a time into <run-dir>/latency; no answerer or judge")
    ap.add_argument("--queries", default=str(DATA_DIR / "queries.jsonl"))
    ap.add_argument("--ids", help="comma list of query ids")
    ap.add_argument("--limit", type=int)
    ap.add_argument("--run-date", default=os.environ.get("RUN_DATE", date.today().isoformat()))
    ap.add_argument("--run-dir", help="default runs/<run-date> (runs/dry-run-<date> for dry runs)")
    ap.add_argument("--recency-days", type=int, help="apply an equivalent date filter to every provider")
    ap.add_argument("--max-results", type=int)
    ap.add_argument("--concurrency", type=int)
    ap.add_argument("--force", action="store_true", help="ignore the cache and call again")
    ap.add_argument("--mock-llm", action="store_true", help="real providers, mock answerer and judge")
    ap.add_argument("--planted", help="jsonl of {query_id, answer}: judge only these, into <run-dir>/planted.jsonl")
    ap.add_argument("-v", "--verbose", action="store_true")
    a = ap.parse_args(argv)
    if a.planted:
        return _run_planted(a)
    logging.basicConfig(level=logging.INFO if a.verbose else logging.WARNING, format="%(levelname)s %(message)s")
    load_dotenv()

    dry = a.dry_run or os.environ.get("PROVIDER", "").lower() == "mock"
    providers = _providers(a.providers or (None if dry else os.environ.get("PROVIDERS")), dry)
    s = Settings.from_env(run_date=a.run_date, recency_days=a.recency_days,
                          max_results=a.max_results, concurrency=a.concurrency)
    use_mock_llm = dry or a.mock_llm
    needs_llm = not a.latency or any(PROVIDERS[p].routes for p in providers)  # routed arms call the router
    if needs_llm and not use_mock_llm and not os.environ.get("ANTHROPIC_API_KEY"):
        sys.exit("ANTHROPIC_API_KEY missing: needed for the answerer, judge and router (or pass --mock-llm / --dry-run)")
    missing = [p for p in providers if not dry and PROVIDERS[p].needs_key and not os.environ.get(PROVIDERS[p].needs_key)]
    if missing:
        print(f"skipping (no key): {', '.join(missing)}", file=sys.stderr)
        providers = [p for p in providers if p not in missing]
    if not providers:
        sys.exit("no providers to run")

    qs = load_queries(a.queries)
    if a.ids:
        want = set(a.ids.split(","))
        qs = [q for q in qs if q.id in want]
    if a.limit:
        qs = qs[: a.limit]
    run_dir = Path(a.run_dir) if a.run_dir else RUNS_DIR / (f"dry-run-{a.run_date}" if dry else a.run_date)
    if dry:
        _refuse_paid_dir(run_dir)
    llm_a = MockLLM() if use_mock_llm else AnthropicLLM(s.max_retries)
    llm_j = MockLLM() if use_mock_llm else AnthropicLLM(s.max_retries)
    pipe = Pipeline(run_dir, s, llm_a, llm_j, force=a.force, dry_run=dry)
    if a.latency:
        rows = asyncio.run(pipe.run_latency(providers, qs))
        print(f"{len(rows)} rows -> {run_dir / 'latency' / 'latency.jsonl'}  stats={pipe.stats}")
        return 0
    rows = asyncio.run(pipe.run(providers, qs))
    print(f"{len(rows)} rows -> {run_dir / 'records.jsonl'}  stats={pipe.stats}")
    return 0


def load_planted_input(path: Path, queries) -> list[dict]:
    """Checked before any call: known query with a reference answer, non-empty answer, one per query."""
    qs = {q.id: q for q in queries}
    rows, seen = [], set()
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        d = json.loads(line)
        qid, ans = d.get("query_id"), str(d.get("answer") or "")
        if qid not in qs or not qs[qid].gold_answer:
            sys.exit(f"--planted: unknown query_id or no reference answer: {line[:120]}")
        if not ans.strip():
            sys.exit(f"--planted: empty answer for {qid}")
        if qid in seen:
            sys.exit(f"--planted: {qid} listed twice; the cache holds one planted answer per query")
        seen.add(qid)
        rows.append({"query_id": qid, "answer": ans})
    return rows


def _run_planted(a) -> int:
    load_dotenv()
    dry = a.dry_run or os.environ.get("PROVIDER", "").lower() == "mock"
    qs = load_queries(a.queries)
    planted = load_planted_input(Path(a.planted), qs)
    if not dry and not a.mock_llm and not os.environ.get("ANTHROPIC_API_KEY"):
        sys.exit("ANTHROPIC_API_KEY missing: needed for the judge (or pass --dry-run)")
    s = Settings.from_env(run_date=a.run_date, recency_days=a.recency_days,
                          max_results=a.max_results, concurrency=a.concurrency)
    run_dir = Path(a.run_dir) if a.run_dir else RUNS_DIR / (f"dry-run-{a.run_date}" if dry else a.run_date)
    judge = MockLLM() if (dry or a.mock_llm) else AnthropicLLM(s.max_retries)
    pipe = Pipeline(run_dir, s, judge, judge, force=a.force, dry_run=dry)
    rows = asyncio.run(pipe.grade_planted(qs, planted))
    print(f"{len(rows)} planted answers judged -> {run_dir / 'planted.jsonl'}")
    return 0


def main_report(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Build results.csv and results.html from a run")
    ap.add_argument("--run-dir", required=True)
    ap.add_argument("--out", default=str(ROOT / "reports"))
    ap.add_argument("--labels", default=str(ROOT / "labels" / "human.csv"))
    ap.add_argument("--queries", default=str(DATA_DIR / "queries.jsonl"), help="which rows have a gold answer now")
    a = ap.parse_args(argv)
    for name, summ in build_report(Path(a.run_dir), Path(a.out), Path(a.labels), Path(a.queries)).items():
        if not summ:
            continue
        w = max(len(p) for p in summ)
        print(f"\n{name} rows\n{'provider':<{w}}  n    acc  wrong  penal  notatt  search p50ms (from)       $/query  $/correct")
        for p, s in sorted(summ.items()):
            upc = f"{s['usd_per_correct']:.4f}" if s["usd_per_correct"] is not None else "-"
            failed = (f"   left out: {s['judge_errors']} judge, {s['harness_errors']} harness errors"
                      if s["judge_errors"] or s["harness_errors"] else "")
            if not s["n"]:
                print(f"{p:<{w}}  0   no scored row{failed}")
                continue
            print(f"{p:<{w}}  {s['n']:<3} {100 * s['accuracy']:4.0f}%  {100 * s['wrong_rate']:4.0f}%  {s['penalized']:+.2f}  "
                  f"{100 * s['not_attempted'] / s['n']:5.0f}%  {s['p50_search_ms'] or 0:6.0f} ({s['latency_source'] or '-':<12})  "
                  f"{s['usd_per_query']:.4f}   {upc}{failed}")
    print(f"wrote results.csv, summary.csv and results.html to {a.out}")
    return 0
