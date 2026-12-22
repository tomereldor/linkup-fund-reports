"""scripts/check_no_gold_in_src.py through its command line, on a tree written here."""
import json
import subprocess
import sys
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "check_no_gold_in_src.py"
GOLD = "The Example Board adopted the zebra rule on 3 May."


def check(root, *args, golds={"t-1": GOLD, "t-2": None, "t-3": "Short one."}):
    q = root / "queries.jsonl"
    q.write_text("\n".join(json.dumps({"id": i, "gold_answer": g}) for i, g in golds.items()))
    p = subprocess.run([sys.executable, str(SCRIPT), "--root", str(root), "--queries", str(q), *args],
                       capture_output=True, text=True)
    return p.returncode, p.stdout + p.stderr


def tree(tmp_path, **files):
    for d in ("src", "tests"):
        (tmp_path / d).mkdir()
    for name, text in files.items():
        (tmp_path / name.split("_")[0] / f"{name}.py").write_text(text)
    return tmp_path


def test_clean_tree_passes_with_one_line(tmp_path):
    code, out = check(tree(tmp_path, src_a="x = 'the Example Board'", tests_b="Short one."))
    assert code == 0 and len(out.strip().splitlines()) == 1
    assert "2 files" in out and "1 answers" in out and "1 shorter than 40" in out


def test_a_copied_run_of_a_reference_answer_fail_whatever_the_case_and_spacing(tmp_path):
    code, out = check(tree(tmp_path, src_a="ok", tests_b="y = 'EXAMPLE BOARD ADOPTED THE\n    zebra rule on 3 May'"))
    assert code == 1 and "tests/tests_b.py" in out and "t-1" in out
    assert "zebra" not in out.lower() and "src_a" not in out


def test_thirty_nine_characters_are_not_enough_and_forty_are(tmp_path):
    assert check(tree(tmp_path, src_a=GOLD[:39]))[0] == 0
    (tmp_path / "src" / "src_a.py").write_text(GOLD[:40])
    assert check(tmp_path)[0] == 1


def test_min_chars_sets_the_threshold(tmp_path):
    assert check(tree(tmp_path, src_a=GOLD[4:24]))[0] == 0
    assert check(tmp_path, "--min-chars", "20")[0] == 1
    assert check(tmp_path, "--min-chars", "21")[0] == 0


def test_a_missing_dataset_fails(tmp_path):
    p = subprocess.run([sys.executable, str(SCRIPT), "--root", str(tmp_path), "--queries", str(tmp_path / "no.jsonl")],
                       capture_output=True, text=True)
    assert p.returncode == 1
