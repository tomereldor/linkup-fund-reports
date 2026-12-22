import csv
import json

import pytest

from fundeval.cli import main_report, main_run
from fundeval.labels import answer_sha
from fundeval.report import paired, pctl, wilson


def test_dry_run_end_to_end(tmp_path, capsys):
    run = tmp_path / "run"
    out = tmp_path / "rep"
    assert main_run(["--dry-run", "--run-dir", str(run), "--run-date", "2026-12-21"]) == 0
    rows = [json.loads(l) for l in (run / "records.jsonl").read_text().splitlines()]
    assert len(rows) == 80 * 3
    assert {r["provider"] for r in rows} == {"mock", "mock-noisy", "mock-e2e"}
    assert all(r["grade"] in ("correct", "incomplete", "incorrect", "not_attempted") for r in rows)
    from fundeval.config import DATA_DIR
    from fundeval.schema import load_queries
    null_gold = {q.id for q in load_queries(DATA_DIR / "queries.jsonl") if q.gold_answer is None}
    assert null_gold and all(r["needs_human"] for r in rows if r["query_id"] in null_gold)
    # raw JSON cached per provider/query
    assert (run / "mock" / "tech-01.json").exists()
    assert (run / "mock" / "answers" / "tech-01.json").exists()
    assert (run / "mock-e2e" / "judge" / "tech-01.json").exists()
    by = {r["provider"]: [] for r in rows}
    for r in rows:
        by[r["provider"]].append(r)
    acc = {p: sum(x["grade"] == "correct" for x in rr) / len(rr) for p, rr in by.items()}
    assert acc["mock"] > acc["mock-noisy"]  # the harness can tell a good retriever from a bad one

    # rerun: everything from cache
    capsys.readouterr()
    main_run(["--dry-run", "--run-dir", str(run), "--run-date", "2026-12-21"])
    assert "'api_calls': 0" in capsys.readouterr().out

    # human labels -> agreement section
    labels = tmp_path / "human.csv"
    with open(labels, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["provider", "query_id", "answer_sha", "grade"])
        for r in rows[:10]:
            w.writerow([r["provider"], r["query_id"], answer_sha(r["answer"]), r["grade"]])
    assert main_report(["--run-dir", str(run), "--out", str(out), "--labels", str(labels)]) == 0
    html = (out / "results.html").read_text()
    assert "Judge vs human" in html and "Accuracy by team" in html and "Paired vs baseline" in html
    with open(out / "results.csv") as f:
        assert len(list(csv.DictReader(f))) == 240


def test_stats_helpers():
    assert pctl([1, 2, 3, 4], 0.5) == 2.5
    assert pctl([], 0.5) is None
    lo, hi = wilson(50, 80)
    assert 0.5 < lo < 0.625 < hi < 0.75
    rows = [{"provider": "a", "query_id": str(i), "grade": "correct"} for i in range(10)] + \
           [{"provider": "b", "query_id": str(i), "grade": "correct" if i < 5 else "incorrect"} for i in range(10)]
    d = paired(rows, "a", "b")
    assert d["n"] == 10 and d["diff"] == 0.5 and d["a_only"] == 5


def test_dry_run_of_real_arms_makes_no_network_call_and_needs_no_key(tmp_path, monkeypatch):
    def no_network(*a, **kw):
        raise AssertionError("network call in a dry run")
    monkeypatch.setattr("fundeval.providers.request_json", no_network)
    monkeypatch.setattr("fundeval.llm.anthropic_client", no_network)
    for k in ("LINKUP_API_KEY", "PERPLEXITY_API_KEY", "PARALLEL_API_KEY", "SERPER_API_KEY", "ANTHROPIC_API_KEY"):
        monkeypatch.delenv(k, raising=False)
    monkeypatch.setattr("fundeval.cli.load_dotenv", lambda: None)
    args = ["--dry-run", "--providers", "all,mocks", "--limit", "3", "--run-dir", str(tmp_path)]
    assert main_run(args) == 0 and main_run(args + ["--latency"]) == 0
    rows = [json.loads(l) for l in (tmp_path / "records.jsonl").read_text().splitlines()]
    assert {"no-search", "linkup-routed", "claude-websearch", "mock-noisy"} <= {r["provider"] for r in rows}
    assert not any(r["error"] for r in rows)


def test_dry_run_refuses_a_folder_with_paid_responses(tmp_path):
    (tmp_path / "run_meta.json").write_text(json.dumps({"providers": ["linkup-fast"]}))
    with pytest.raises(SystemExit, match="paid"):
        main_run(["--dry-run", "--run-dir", str(tmp_path)])
