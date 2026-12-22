"""Disk cache: runs/<run>/<provider>/<id>.json (raw call), plus answers/ and judge/ subfolders.

A cached file holds the raw vendor JSON plus latency and usage, so a rerun
re-normalizes and re-scores without paying for any call.
"""
from __future__ import annotations

import json
import os
import re
import tempfile
from pathlib import Path
from typing import Any

_SAFE = re.compile(r"[^A-Za-z0-9._-]+")


def safe(name: str) -> str:
    return _SAFE.sub("_", name)


class Cache:
    def __init__(self, root: Path):
        self.root = Path(root)

    def path(self, provider: str, query_id: str, kind: str = "raw") -> Path:
        base = self.root / safe(provider)
        if kind != "raw":
            base = base / kind
        return base / f"{safe(query_id)}.json"

    def get(self, provider: str, query_id: str, kind: str = "raw") -> dict[str, Any] | None:
        p = self.path(provider, query_id, kind)
        if not p.exists():
            return None
        try:
            return json.loads(p.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            return None  # corrupt/partial write: treat as a miss

    def put(self, provider: str, query_id: str, record: dict[str, Any], kind: str = "raw") -> Path:
        p = self.path(provider, query_id, kind)
        p.parent.mkdir(parents=True, exist_ok=True)
        # atomic write so an interrupted run never leaves half a file
        fd, tmp = tempfile.mkstemp(dir=p.parent, suffix=".tmp")
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(record, f, ensure_ascii=False, indent=1, default=str)
        os.replace(tmp, p)
        return p
