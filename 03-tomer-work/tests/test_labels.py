import csv
import json

import pytest

from fundeval.labels import main_import, main_sheet
from fundeval.report import human_agreement, load_records

GRADES = ["correct", "incomplete", "incorrect", "not_attempted"]


def setup(tmp_path, n_queries=20, providers=("linkup-fast", "sonar-pro", "serper", "no-search"), bad_every=19):
    """Mostly correct answers; every `bad_every`th row cycles through the other grades."""
    qs = [{"id": f"q-{i}", "team": "t", "query_type": "t", "freshness": "f", "query": f"Question {i}?",
           "gold_answer": f"Gold {i}", "must_include": [f"fact {i}a", f"fact {i}b"]} for i in range(n_queries)]
    qs.append({**qs[0], "id": "q-null", "gold_answer": None})
    (tmp_path / "q.jsonl").write_text("\n".join(map(json.dumps, qs)))
    rows, k = [], 0
    for q in qs:
        for p in providers:
            k += 1
            g = GRADES[1 + (k // bad_every) % 3] if k % bad_every == 0 else "correct"
            rows.append({"provider": p, "query_id": q["id"], "grade": g, "needs_human": False,
                         "must_include_hits": [g == "correct"], "contradiction": {"a": 1} if g == "incorrect" else None,
                         "answer": f"**Answer** {p.replace('no-search', 'memory')} says so [1][2] ([SEC](https://sec.gov/x)). See https://linkup.so/y."})
    rows.append({**rows[0], "provider": "parallel-basic", "grade": "error", "answer": ""})
    (tmp_path / "records.jsonl").write_text("\n".join(map(json.dumps, rows)))
    return rows


def read(p):
    with open(p, newline="", encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def sheet(tmp_path, *extra, out="labels"):
    dev = tmp_path / "all-dev.json"  # the fixtures treat every query as a dev row
    dev.write_text(json.dumps({"dev": [json.loads(l)["id"] for l in (tmp_path / "q.jsonl").read_text().splitlines()]}))
    assert main_sheet(["--run-dir", str(tmp_path), "--queries", str(tmp_path / "q.jsonl"),
                       "--out-dir", str(tmp_path / out), "--dev-ids", str(dev), *extra]) == 0
    return read(tmp_path / out / "sheet.csv"), read(tmp_path / out / "key.csv")


def test_sheet_takes_every_answer_not_graded_correct_and_spreads_the_rest(tmp_path):
    rows = setup(tmp_path)
    s, key = sheet(tmp_path)
    assert len(s) == len(key) == 25
    assert list(s[0]) == ["row_id", "question", "reference_answer", "required_facts", "answer_text", "human_grade", "notes"]
    assert list(key[0]) == ["row_id", "provider", "query_id", "answer_sha"]
    assert all(r["human_grade"] == r["notes"] == "" for r in s)
    picked = {(k["provider"], k["query_id"]) for k in key}
    assert {(r["provider"], r["query_id"]) for r in rows if r["grade"] not in ("correct", "error")
            and r["query_id"] != "q-null"} <= picked
    counts = [sum(p == x for p, _ in picked) for x in ("linkup-fast", "sonar-pro", "serper", "no-search")]
    assert max(counts) - min(counts) <= 1 and len({q for _, q in picked}) >= 18
    assert "q-null" not in {q for _, q in picked}  # nothing to grade against


def test_sheet_spreads_over_grades_when_too_many_answers_are_not_correct(tmp_path):
    rows = setup(tmp_path, bad_every=2)
    grade = {(r["provider"], r["query_id"]): r["grade"] for r in rows}
    _, key = sheet(tmp_path)
    got = [grade[k["provider"], k["query_id"]] for k in key]
    counts = [got.count(g) for g in GRADES]
    assert len(got) == 25 and min(counts) >= 5
    assert "no-search" in {k["provider"] for k in key}


def test_sheet_is_blind_shuffled_and_repeatable(tmp_path):
    setup(tmp_path)
    s, key = sheet(tmp_path)
    text = (tmp_path / "labels" / "sheet.csv").read_text(encoding="utf-8-sig").lower()
    for hint in ("linkup", "sonar", "serper", "no-search", "http", "[1]", "**", "not_attempted", "incorrect"):
        assert hint not in text, hint
    assert "SEC" in s[0]["answer_text"]  # link label kept, address dropped
    order = [(k["provider"], k["query_id"]) for k in key]
    assert order != sorted(order) and [r["row_id"] for r in s] == [k["row_id"] for k in key]
    assert sheet(tmp_path, out="again") == (s, key)


def test_planted_answers_are_added_on_top(tmp_path):
    setup(tmp_path)
    (tmp_path / "extra.jsonl").write_text(json.dumps({"query_id": "q-3", "answer": "Planted falsehood"}))
    s, key = sheet(tmp_path, "--extra", str(tmp_path / "extra.jsonl"))
    k, = [k for k in key if k["provider"] == "planted"]
    assert len(s) == 26 and k["query_id"] == "q-3"
    assert [r["answer_text"] for r in s if r["row_id"] == k["row_id"]] == ["Planted falsehood"]
    assert "planted" not in "".join(s[0]) and all(r["row_id"].startswith("r") for r in s)


def test_an_existing_sheet_is_never_overwritten(tmp_path):
    setup(tmp_path)
    sheet(tmp_path)
    with pytest.raises(SystemExit, match="exists"):
        sheet(tmp_path)


def fill(tmp_path, change=lambda rows: rows):
    s, _ = sheet(tmp_path)
    for i, r in enumerate(s):
        r["human_grade"] = f" {GRADES[i % 4].title()} "
    s = change(s)
    with open(tmp_path / "labels" / "sheet.csv", "w", newline="") as f:
        w = csv.DictWriter(f, list(s[0]))
        w.writeheader()
        w.writerows(s)
    return main_import(["--dir", str(tmp_path / "labels")])


def test_filled_sheet_joins_back_to_provider_and_query(tmp_path):
    setup(tmp_path)
    assert fill(tmp_path) == 0
    human, key = read(tmp_path / "labels" / "human.csv"), read(tmp_path / "labels" / "key.csv")
    assert human == [{"provider": k["provider"], "query_id": k["query_id"], "answer_sha": k["answer_sha"], "grade": GRADES[i % 4]}
                     for i, k in enumerate(key)]
    assert human_agreement(load_records(tmp_path), tmp_path / "labels" / "human.csv")["n"] == 25


@pytest.mark.parametrize("change", [
    lambda s: [{**s[0], "human_grade": ""}] + s[1:], lambda s: [{**s[0], "human_grade": "right"}] + s[1:],
    lambda s: s[1:], lambda s: s + [s[0]], lambda s: [{**s[0], "row_id": "zzz"}] + s[1:]])
def test_import_rejects_a_blank_invalid_missing_or_unknown_row(tmp_path, change):
    setup(tmp_path)
    with pytest.raises(SystemExit, match="r0|r1|r2|zzz"):
        fill(tmp_path, change)
    assert not (tmp_path / "labels" / "human.csv").exists()


def _planted(tmp_path, lines):
    p = tmp_path / "planted.jsonl"
    p.write_text("\n".join(json.dumps(x) for x in lines))
    return p


def test_planted_answers_are_judged_kept_apart_and_count_in_kappa(tmp_path):
    from fundeval.cli import main_run
    from fundeval.config import DATA_DIR
    from fundeval.report import build_report, load_planted
    from fundeval.schema import load_queries
    q = next(q for q in load_queries(DATA_DIR / "queries.jsonl") if q.gold_answer)
    run = tmp_path / "run"
    assert main_run(["--dry-run", "--run-dir", str(run), "--run-date", "2026-12-21", "--ids", q.id]) == 0
    planted = _planted(tmp_path, [{"query_id": q.id, "answer": "Nothing in this answer is right."}])
    assert main_run(["--dry-run", "--run-dir", str(run), "--run-date", "2026-12-21", "--planted", str(planted)]) == 0
    got = load_planted(run)
    assert [(r["provider"], r["query_id"]) for r in got] == [("planted", q.id)]
    assert got[0]["grade"] in GRADES and got[0]["answer"] == "Nothing in this answer is right."
    assert "planted" not in {r["provider"] for r in load_records(run)}  # never a vendor row
    labels = tmp_path / "human.csv"
    from fundeval.labels import answer_sha
    labels.write_text(f"provider,query_id,answer_sha,grade\nplanted,{q.id},{answer_sha(got[0]['answer'])},{got[0]['grade']}\n")
    tables = build_report(run, tmp_path / "rep", labels)
    assert all("planted" not in t for t in tables.values())
    assert human_agreement(load_records(run) + got, labels) == {"n": 1, "agreement": 1.0, "cohen_kappa": 1.0, "n_planted": 1}
    html = (tmp_path / "rep" / "results.html").read_text()
    assert "n=1" in html and "1 planted" in html


@pytest.mark.parametrize("lines, msg", [
    ([{"query_id": "nope", "answer": "x"}], "unknown"),
    ([{"query_id": "{id}", "answer": "a"}, {"query_id": "{id}", "answer": "b"}], "twice"),
    ([{"query_id": "{id}", "answer": "  "}], "empty"),
])
def test_planted_file_is_checked_before_any_call(tmp_path, lines, msg):
    from fundeval.cli import main_run
    from fundeval.config import DATA_DIR
    from fundeval.schema import load_queries
    qid = next(q.id for q in load_queries(DATA_DIR / "queries.jsonl") if q.gold_answer)
    planted = _planted(tmp_path, [{k: v.replace("{id}", qid) for k, v in x.items()} for x in lines])
    with pytest.raises(SystemExit, match=msg):
        main_run(["--dry-run", "--run-dir", str(tmp_path / "run"), "--planted", str(planted)])
    assert not (tmp_path / "run" / "planted.jsonl").exists()


def test_sheet_uses_dev_rows_only(tmp_path):
    setup(tmp_path)
    from fundeval.labels import main_sheet as ms
    dev = tmp_path / "dev.json"
    dev.write_text(json.dumps({"dev": ["q-1", "q-2", "q-3"]}))
    assert ms(["--run-dir", str(tmp_path), "--queries", str(tmp_path / "q.jsonl"),
               "--out-dir", str(tmp_path / "d"), "--dev-ids", str(dev), "--n", "5"]) == 0
    assert {k["query_id"] for k in read(tmp_path / "d" / "key.csv")} <= {"q-1", "q-2", "q-3"}


def test_kappa_only_matches_the_answer_that_was_labelled(tmp_path):
    setup(tmp_path)
    assert fill(tmp_path) == 0
    key = read(tmp_path / "labels" / "key.csv")
    assert all(len(k["answer_sha"]) == 12 for k in key)
    human = read(tmp_path / "labels" / "human.csv")
    assert all(h["answer_sha"] for h in human)
    rows = load_records(tmp_path)
    assert human_agreement(rows, tmp_path / "labels" / "human.csv")["n"] == 25
    for r in rows:  # same provider and query, different answer: a later run
        r["answer"] += " (rerun)"
    assert human_agreement(rows, tmp_path / "labels" / "human.csv") == {"n": 0}


def test_canned_no_answer_replies_look_the_same(tmp_path):
    from fundeval.labels import blind
    from fundeval.schema import Query
    q = Query(id="q", team="t", query_type="t", freshness="f", query="Q?", gold_answer="G", must_include=[],
              gold_sources=[], as_of="2026-12-21", gold_status="verified")
    assert blind("I couldn't find this in the provided sources.", q) == blind("I don't know.", q)
