"""scripts/check_blind.py through its command line, on sheets written here."""
import csv
import subprocess
import sys
from pathlib import Path

import pytest

from fundeval.labels import SHEET, blind
from fundeval.schema import Query

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "check_blind.py"


def sheet(tmp_path, rows, fields=SHEET):
    p = tmp_path / "sheet.csv"
    with open(p, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fields, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)
    return p


def row(answer="The rule took effect in May.", question="When did the rule take effect?", **kw):
    return {"row_id": "r01", "question": question, "reference_answer": "May", "required_facts": "- May",
            "answer_text": answer, "human_grade": "", "notes": "", **kw}


def check(path):
    p = subprocess.run([sys.executable, str(SCRIPT), "--sheet", str(path)], capture_output=True, text=True)
    return p.returncode, p.stdout + p.stderr


def test_a_blind_sheet_passes_with_one_line(tmp_path):
    q = Query("t-1", "t", "t", "f", "When did the rule take effect?", "May", ["May"], [], "", "verified")
    answer = blind("**May** [1], says Linkup via [the SEC](https://sec.gov/x) https://a.example/y", q)
    code, out = check(sheet(tmp_path, [row(answer), row(row_id="r02")]))
    assert code == 0 and len(out.strip().splitlines()) == 1
    assert "2 rows" in out and "answer_text" in out


@pytest.mark.parametrize("column", ["provider", "Vendor_name", "grade", "judge_note", "source_quality", "total_cost_usd"])
def test_a_column_that_tells_who_or_how_fails(tmp_path, column):
    code, out = check(sheet(tmp_path, [row(**{column: "x"})], SHEET + [column]))
    assert code == 1 and "column" in out


def test_a_grade_already_filled_fails_and_names_the_row(tmp_path):
    code, out = check(sheet(tmp_path, [row(), row(row_id="r02", human_grade="correct")]))
    assert code == 1 and "r02" in out and "r01" not in out


@pytest.mark.parametrize("answer", ["SECRET says Perplexity", "SECRET https://x.example/a", "SECRET [2]",
                                    "SECRET [1, 3]", "SECRET \ue200cite\ue202turn1search1\ue201"])
def test_an_answer_that_can_reveal_the_vendor_fails_without_printing_it(tmp_path, answer):
    code, out = check(sheet(tmp_path, [row(answer)]))
    assert code == 1 and "r01" in out and "SECRET" not in out and "Perplexity" not in out


def test_a_vendor_the_question_is_about_is_allowed(tmp_path):
    code, _ = check(sheet(tmp_path, [row("Claude costs $10.", question="What does Claude cost?")]))
    assert code == 0


def test_a_sheet_without_the_expected_columns_fails_without_printing_cells(tmp_path):
    p = tmp_path / "sheet.csv"
    p.write_text("r01,SECRET answer\n")
    code, out = check(p)
    assert code == 1 and "SECRET" not in out
    assert check(tmp_path / "absent.csv")[0] == 1
