"""Settings, .env loading, pricing and authority-domain tables."""
from __future__ import annotations

import json
import os
import ssl
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CONFIG_DIR = ROOT / "config"
DATA_DIR = ROOT / "data"
RUNS_DIR = ROOT / "runs"


def load_dotenv(path: Path | None = None) -> None:
    """Minimal .env loader (KEY=VALUE lines). Existing env vars win."""
    path = path or ROOT / ".env"
    try:
        text = path.read_text(encoding="utf-8")
    except (FileNotFoundError, PermissionError):
        return
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, val = line.partition("=")
        key = key.strip().removeprefix("export ").strip()
        val = val.strip().strip('"').strip("'")
        os.environ.setdefault(key, val)


def ssl_verify() -> ssl.SSLContext | bool:
    """Use SSL_CERT_FILE when set (needed when the venv's certifi bundle is unreadable)."""
    cafile = os.environ.get("SSL_CERT_FILE")
    if cafile and Path(cafile).exists():
        return ssl.create_default_context(cafile=cafile)
    try:
        import certifi
        return ssl.create_default_context(cafile=certifi.where())
    except (PermissionError, OSError, ImportError):
        # e.g. a sandbox that blocks reading *.pem inside the repo: fall back to the OS bundle
        for sys_ca in ("/etc/ssl/cert.pem", "/etc/ssl/certs/ca-certificates.crt"):
            if Path(sys_ca).exists():
                return ssl.create_default_context(cafile=sys_ca)
        return ssl.create_default_context()


@dataclass
class Settings:
    answer_model: str = "claude-sonnet-5-5"
    judge_model: str = "claude-opus-5-5"
    claude_websearch_model: str = "claude-sonnet-5-5"
    answer_effort: str = "medium"
    judge_effort: str = "medium"
    router_model: str = "claude-sonnet-5-5"  # same model as the answerer: in production one assistant does both
    router_effort: str = "low"
    max_results: int = 10
    content_chars: int = 4000  # per-result cap fed to the answerer, same for every provider
    concurrency: int = 4
    timeout_s: float = 120.0
    max_retries: int = 4
    recency_days: int | None = None  # when set, every provider gets an equivalent date filter
    run_date: str = ""
    extra: dict = field(default_factory=dict)

    @classmethod
    def from_env(cls, **overrides) -> "Settings":
        s = cls(
            answer_model=os.environ.get("ANSWER_MODEL", cls.answer_model),
            judge_model=os.environ.get("JUDGE_MODEL", cls.judge_model),
            claude_websearch_model=os.environ.get("CLAUDE_WEBSEARCH_MODEL", cls.claude_websearch_model),
            answer_effort=os.environ.get("ANSWER_EFFORT", cls.answer_effort),
            judge_effort=os.environ.get("JUDGE_EFFORT", cls.judge_effort),
            max_results=int(os.environ.get("MAX_RESULTS", cls.max_results)),
            content_chars=int(os.environ.get("CONTENT_CHARS", cls.content_chars)),
            concurrency=int(os.environ.get("CONCURRENCY", cls.concurrency)),
        )
        for k, v in overrides.items():
            if v is not None and hasattr(s, k):
                setattr(s, k, v)
        return s


def load_dev_ids(path: Path | None = None) -> set[str]:
    with open(path or CONFIG_DIR / "dev_ids.json", encoding="utf-8") as f:
        return set(json.load(f)["dev"])


def load_pricing(path: Path | None = None) -> dict:
    with open(path or CONFIG_DIR / "pricing.json", encoding="utf-8") as f:
        return json.load(f)["prices"]


def load_authority_domains(path: Path | None = None) -> tuple[list[str], list[str]]:
    """Returns (domains, suffixes)."""
    with open(path or CONFIG_DIR / "authority_domains.json", encoding="utf-8") as f:
        d = json.load(f)
    return list(d.get("domains", [])), list(d.get("suffixes", []))
