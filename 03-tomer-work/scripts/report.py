#!/usr/bin/env python3
"""Build reports/results.csv + reports/results.html: python scripts/report.py --run-dir runs/2026-12-22"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from fundeval.cli import main_report  # noqa: E402

if __name__ == "__main__":
    sys.exit(main_report())
