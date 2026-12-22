import csv
import json

import pytest

from fundeval.config import load_dev_ids
from fundeval.report import build_report, holm, load_records, mcnemar_p, paired, summarize

DEV = ["credit-11", "hr-01", "legal-04", "legal-08", "legal-15", "risk-13", "tax-01", "tax-04", "tax-10", "tech-08"]


def row(provider, qid, grade, track="A", **kw):
    return {"provider": provider, "track": track, "query_id": qid, "team": "tech", "query_type": "t", "freshness": "fast",
            "grade": grade, "freshness_ok": True, "source_quality": None, "needs_human": False, "n_cited": 0,
            "must_include_hits": [grade == "correct"], "contradiction": {"x": 1} if grade == "incorrect" else None,
            "total_latency_ms": 900.0, "retrieval_latency_ms": 500.0, "total_cost_usd": 0.01, **kw}


def report(tmp_path, rows, null_gold=(), latency=(), draft=()):
    (tmp_path / "latency").mkdir(parents=True, exist_ok=True)
    (tmp_path / "records.jsonl").write_text("\n".join(map(json.dumps, rows)))
    if latency:
        (tmp_path / "latency" / "latency.jsonl").write_text("\n".join(map(json.dumps, latency)))
    q = tmp_path / "q.jsonl"
    q.write_text("\n".join(json.dumps({"id": i, "team": "t", "query_type": "t", "freshness": "f", "query": "?",
                                       "gold_answer": None if i in null_gold else "g",
                                       "gold_status": "draft" if i in draft else "verified"})
                           for i in {r["query_id"] for r in rows}))
    summ = build_report(tmp_path, tmp_path / "out", queries=q)
    return summ, (tmp_path / "out" / "results.html").read_text()


def test_dev_ids():
    assert sorted(load_dev_ids()) == DEV


def test_penalized_score_and_wrong_rate_count_every_row():
    s = summarize([row("a", str(i), g) for i, g in enumerate(
        ["correct"] * 5 + ["incorrect"] * 2 + ["incomplete", "not_attempted", "error"])])
    assert s["penalized"] == pytest.approx(0.3) and s["wrong_rate"] == pytest.approx(0.2)
    assert s["accuracy"] == 0.5 and s["incomplete"] == 1


def test_failed_calls_do_not_look_fast():
    rows = [row("a", "1", "correct"), row("a", "2", "error", total_latency_ms=0.0, retrieval_latency_ms=0.0)]
    s = summarize(rows)
    assert s["p50_latency_ms"] == 900 and s["p50_search_ms"] == 500


def test_mcnemar_and_holm_match_worked_examples():
    assert mcnemar_p(0, 0) == 1.0
    assert mcnemar_p(5, 0) == pytest.approx(0.0625)      # 2 * (1/2)^5
    assert mcnemar_p(8, 2) == pytest.approx(0.109375)    # 2 * (1 + 10 + 45) / 1024
    assert mcnemar_p(3, 3) == 1.0
    assert holm([0.01, 0.04, 0.03]) == pytest.approx([0.03, 0.06, 0.06])
    assert holm([0.5, 0.9]) == pytest.approx([1.0, 1.0])


def test_bootstrap_interval_of_a_balanced_split():
    rows = [row("a", str(i), "correct" if i % 2 else "incorrect") for i in range(100)] + \
           [row("b", str(i), "incorrect" if i % 2 else "correct") for i in range(100)]
    d = paired(rows, "a", "b")
    # mean of 100 draws of +-1: sd 0.1, so the interval is close to +-0.196
    assert d["diff"] == 0 and d["ci_low"] == pytest.approx(-0.196, abs=0.03) and d["p"] == 1.0


def test_records_graded_under_the_earlier_rule_are_remapped_on_load(tmp_path):
    rows = [row("a", "1", "incorrect", contradiction=None), row("a", "2", "incorrect"),
            row("a", "3", "incorrect", contradiction=None, must_include_hits=[], needs_human=True)]  # unparseable
    (tmp_path / "records.jsonl").write_text("\n".join(map(json.dumps, rows)))
    assert [r["grade"] for r in load_records(tmp_path)] == ["incomplete", "incorrect", "incorrect"]


def test_headline_is_test_rows_with_gold_and_the_rest_is_reported_apart(tmp_path):
    rows = [row("linkup-standard", "tech-08", "incorrect"), row("linkup-standard", "x-1", "correct"),
            row("linkup-standard", "x-2", "correct", needs_human=True), row("linkup-standard", "x-3", "incorrect")]
    summ, html = report(tmp_path, rows, null_gold=["x-2"])
    assert summ["test"]["linkup-standard"]["n"] == 2 and summ["all"]["linkup-standard"]["n"] == 3
    assert "1 unresolved" in html
    out = {r["query_id"]: r for r in csv.DictReader(open(tmp_path / "out" / "results.csv"))}
    assert out["tech-08"]["split"] == "dev" and out["x-2"]["unresolved"] == "True" and out["x-3"]["penalized"] == "-1"
    agg = list(csv.DictReader(open(tmp_path / "out" / "summary.csv")))
    assert {(r["rows"], r["n"]) for r in agg} == {("test", "2"), ("all", "3")}
    assert float(agg[0]["wrong_rate"]) == 0.5


def test_rows_judged_without_a_gold_stay_unresolved_until_regraded(tmp_path):
    rows = [row("linkup-standard", "x-1", "correct", needs_human=True), row("linkup-standard", "x-2", "correct")]
    summ, _ = report(tmp_path, rows)  # a gold was added after the run
    assert summ["test"]["linkup-standard"]["n"] == 1


def test_queries_answerable_from_memory_get_their_own_table(tmp_path):
    rows = [row("no-search", "x-1", "correct"), row("no-search", "x-2", "not_attempted"),
            row("serper", "x-1", "correct"), row("serper", "x-2", "incomplete"), row("serper", "x-3", "correct")]
    summ, html = report(tmp_path, rows)
    assert summ["search needed"]["serper"]["n"] == 1 and "no-search" not in summ["search needed"]
    assert "answerable from memory" in html
    out = {(r["provider"], r["query_id"]): r for r in csv.DictReader(open(tmp_path / "out" / "results.csv"))}
    assert [out["serper", q]["from_memory"] for q in ("x-1", "x-2", "x-3")] == ["True", "False", ""]


def test_primary_family_is_holm_adjusted_and_the_rest_is_exploratory(tmp_path):
    a = ["linkup-standard", "linkup-routed", "perplexity-search", "serper", "parallel-basic"]
    rows = [row(p, f"x-{i}", "correct" if p == "linkup-standard" or i > 5 else "incomplete")
            for p in a for i in range(12)] + \
           [row("sonar-pro", f"x-{i}", "correct", "B") for i in range(12)]
    _, html = report(tmp_path, rows)
    primary, rest = html.split("Primary comparison")[1].split("Secondary: false-claim rate")
    exploratory = rest.split("Exploratory")[1]
    assert primary.count("<td>linkup-standard</td>") == 3 and "linkup-routed" not in primary
    assert "0.0312" in primary and "0.0938" in primary  # 6 to 0 discordant: 2/64, times 3 comparisons
    assert "<td>linkup-routed</td><td>linkup-standard</td>" in exploratory
    assert "<td>linkup-routed</td><td>serper</td>" in exploratory
    assert "<td>linkup-standard</td><td>serper</td>" not in exploratory and "sonar-pro" not in exploratory.split("<h2>")[0]


def test_latency_pass_is_used_when_present_and_named(tmp_path):
    rows = [row("serper", "x-1", "correct"), row("linkup-fast", "x-1", "correct")]
    lat = [{"provider": "serper", "query_id": f"x-{i}", "latency_ms": ms, "error": e}
           for i, (ms, e) in enumerate([(100.0, None), (300.0, None), (0.0, "boom")])]
    summ, html = report(tmp_path, rows, latency=lat)
    s, l = summ["test"]["serper"], summ["test"]["linkup-fast"]
    assert (s["p50_search_ms"], s["p95_search_ms"], s["latency_source"]) == (200, 290, "latency pass")
    assert (l["p50_search_ms"], l["latency_source"]) == (500, "eval run")
    assert "latency pass" in html and "eval run" in html


def test_citation_share_and_no_citations_label(tmp_path):
    rows = [row("linkup-answer-deep", "x-1", "correct", "B", n_cited=2, source_quality=0.5),
            row("linkup-answer-deep", "x-2", "correct", "B"), row("sonar-pro", "x-1", "correct", "B")]
    summ, html = report(tmp_path, rows)
    assert summ["test"]["linkup-answer-deep"]["cited_share"] == 0.5
    assert summ["test"]["sonar-pro"]["source_quality"] is None and "no citations" in html


def test_draft_golds_are_unresolved_like_missing_ones(tmp_path):
    rows = [row("linkup-standard", "x-1", "correct"), row("linkup-standard", "x-2", "correct"),
            row("linkup-standard", "x-3", "correct", gold_status="draft")]  # draft when judged
    summ, html = report(tmp_path, rows, draft=["x-2"])  # draft in the dataset now
    assert summ["test"]["linkup-standard"]["n"] == 1 and summ["all"]["linkup-standard"]["n"] == 1
    assert "2 unresolved" in html


def test_holm_family_stays_three_when_a_rival_is_missing(tmp_path):
    rows = [row(p, f"x-{i}", "correct" if p == "linkup-standard" or i > 5 else "incomplete")
            for p in ("linkup-standard", "perplexity-search") for i in range(12)]
    _, html = report(tmp_path, rows)
    primary = html.split("Primary comparison")[1].split("Secondary: false-claim rate")[0]
    assert "0.0938" in primary  # 6 to 0 discordant: p = 2/64, times the 3 registered comparisons
    assert "3 registered" in primary and "parallel-basic, serper" in primary


def test_judge_errors_stay_out_of_every_rate_and_are_counted(tmp_path):
    rows = [row("linkup-standard", "x-1", "correct", n_cited=1), row("linkup-standard", "x-2", "judge_error"),
            row("serper", "x-1", "incorrect"), row("serper", "x-2", "correct")]
    summ, html = report(tmp_path, rows)
    s = summ["test"]["linkup-standard"]
    assert (s["n"], s["accuracy"], s["wrong_rate"], s["cited_share"], s["usd_per_query"]) == (1, 1.0, 0.0, 1.0, 0.01)
    assert s["judge_errors"] == 1 and summ["test"]["serper"]["judge_errors"] == 0
    primary = html.split("Primary comparison")[1].split("Secondary: false-claim rate")[0]
    assert "<td>serper</td><td>Linkup vs rival</td><td>1</td>" in primary  # x-2 is in no pair
    assert "Left out of every rate" in html and "<td>x-2</td><td>judge_error</td>" in html


def test_an_arm_with_no_scored_row_shows_no_rate(tmp_path):
    summ, html = report(tmp_path, [row("serper", "x-1", "judge_error"), row("linkup-fast", "x-1", "correct")])
    assert summ["test"]["serper"]["n"] == 0 and summ["test"]["serper"]["accuracy"] is None
    assert "<b>serper</b>" in html


def test_harness_errors_stay_out_of_vendor_rates_and_are_listed(tmp_path):
    rows = [row("linkup-standard", "x-1", "correct"),
            row("linkup-standard", "x-2", "harness_error", rationale="answerer: overloaded", total_cost_usd=0.5),
            row("linkup-standard", "x-3", "error")]
    summ, html = report(tmp_path, rows)
    s = summ["test"]["linkup-standard"]
    assert (s["n"], s["accuracy"], s["errors"], s["harness_errors"], s["usd_per_query"]) == (2, 0.5, 1, 1, 0.01)
    assert "<td>x-2</td><td>harness_error</td><td>answerer: overloaded</td>" in html


def test_correct_given_attempted_is_correct_over_correct_plus_incorrect():
    s = summarize([row("a", str(i), g) for i, g in enumerate(
        ["correct"] * 3 + ["incorrect"] + ["incomplete"] * 2 + ["not_attempted"])])
    assert s["correct_given_attempted"] == 0.75  # METHOD: 3 / (3 + 1); incomplete states nothing false
    assert s["f_score"] == pytest.approx(2 * (3 / 7) * 0.75 / (3 / 7 + 0.75))


def family_rows():
    """12 shared test queries. linkup-standard: 8 correct, 4 incomplete, nothing false. perplexity-search: false on
    x-0..x-5. parallel-basic: false on x-0, x-1. serper is not in the run. x-12 has no verdict for the rivals and
    tech-08 is a dev row, so neither is in a test pair."""
    rows = [row("linkup-standard", f"x-{i}", "correct" if i < 8 else "incomplete") for i in range(12)]
    rows += [row("perplexity-search", f"x-{i}", "incorrect" if i < 6 else "correct") for i in range(12)]
    rows += [row("parallel-basic", f"x-{i}", "incorrect" if i < 2 else "incomplete") for i in range(12)]
    rows += [row("linkup-standard", "x-12", "incorrect"), row("perplexity-search", "x-12", "judge_error"),
             row("parallel-basic", "x-12", "harness_error"),
             row("linkup-standard", "tech-08", "incorrect"), row("perplexity-search", "tech-08", "correct")]
    return rows


def test_primary_comparison_numbers_are_pinned(tmp_path):
    _, html = report(tmp_path, family_rows())
    primary = html.split("Primary comparison")[1].split("<h3>")[0]
    assert ("<td>perplexity-search</td><td>Linkup vs rival</td><td>12</td><td>+17 pts</td><td>-33 to +67</td>"
            "<td>6</td><td>4</td><td>0.7539</td><td>1.0000</td><td>no clear difference</td>") in primary
    assert ("<td>parallel-basic</td><td>Linkup vs rival</td><td>12</td><td>+67 pts</td><td>+42 to +92</td>"
            "<td>8</td><td>0</td><td>0.0078</td><td>0.0234</td><td>linkup-standard ahead</td>") in primary


def test_secondary_false_claim_family_uses_the_primary_pairs_and_rows(tmp_path):
    _, html = report(tmp_path, family_rows())
    table = html.split("Secondary: false-claim rate")[1].split("Exploratory")[0]
    # 0 to 6 discordant: p = 2/64, times the 3 registered comparisons (serper is missing and counts as p = 1)
    assert "<td>perplexity-search</td><td>12</td><td>-50 pts</td>" in table
    assert "<td>0</td><td>6</td><td>0.0312</td><td>0.0938</td><td>no clear difference</td>" in table
    assert "<td>parallel-basic</td><td>12</td><td>-17 pts</td>" in table
    assert "<td>0</td><td>2</td><td>0.5000</td><td>1.0000</td>" in table
    assert "counted as p = 1: serper" in table
    agg = [r for r in csv.DictReader(open(tmp_path / "out" / "summary.csv")) if r["rows"] == "secondary: false-claim rate"]
    assert [(r["provider"], r["compared_to"], r["n"]) for r in agg] == [
        ("linkup-standard", "perplexity-search", "12"), ("linkup-standard", "parallel-basic", "12")]
    d = agg[0]
    assert (float(d["false_claim_diff"]), float(d["mcnemar_p"]), float(d["holm_p"])) == (-0.5, 0.03125, 0.09375)
    assert -1 < float(d["ci_low"]) < -0.5 < float(d["ci_high"]) < 0


def test_a_clear_false_claim_gap_names_the_arm_with_fewer(tmp_path):
    rows = [row("linkup-standard", f"x-{i}", "correct") for i in range(12)] + \
           [row("serper", f"x-{i}", "incorrect") for i in range(12)]
    _, html = report(tmp_path, rows)
    assert "linkup-standard fewer false claims" in html.split("Secondary: false-claim rate")[1].split("Exploratory")[0]
