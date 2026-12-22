#!/usr/bin/env python3
"""Turn a filled labels/sheet.csv into labels/human.csv: python scripts/import_labels.py"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from fundeval.labels import main_import  # noqa: E402

if __name__ == "__main__":
    sys.exit(main_import())
