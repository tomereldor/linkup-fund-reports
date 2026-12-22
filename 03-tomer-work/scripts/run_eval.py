#!/usr/bin/env python3
"""Run the eval: python scripts/run_eval.py --providers linkup-standard,serper  (or --dry-run)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from fundeval.cli import main_run  # noqa: E402

if __name__ == "__main__":
    sys.exit(main_run())
