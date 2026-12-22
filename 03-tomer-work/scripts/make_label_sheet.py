#!/usr/bin/env python3
"""Write a blind label sheet: python scripts/make_label_sheet.py --run-dir runs/2026-12-22"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from fundeval.labels import main_sheet  # noqa: E402

if __name__ == "__main__":
    sys.exit(main_sheet())
