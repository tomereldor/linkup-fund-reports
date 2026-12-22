"""LLM backends for the fixed answerer and the judge: Anthropic, or a deterministic mock."""
from __future__ import annotations

import json
import re
import time
from functools import lru_cache
from typing import Protocol


class LLM(Protocol):
    name: str

    async def complete(self, *, system: str, user: str, model: str, effort: str,
                       max_tokens: int) -> tuple[str, dict, float]:
        """Returns (text, usage{input_tokens,output_tokens}, latency_ms)."""
        ...


@lru_cache(maxsize=4)
def anthropic_client(max_retries: int = 4):
    import anthropic

    from .config import ssl_verify
    return anthropic.AsyncAnthropic(
        max_retries=max_retries,
        http_client=anthropic.DefaultAsyncHttpxClient(verify=ssl_verify()),
    )


class AnthropicLLM:
    name = "anthropic"

    def __init__(self, max_retries: int = 4):
        self.max_retries = max_retries

    async def complete(self, *, system, user, model, effort, max_tokens):
        client = anthropic_client(self.max_retries)
        t0 = time.perf_counter()
        resp = await client.messages.create(
            model=model, max_tokens=max_tokens, system=system,
            messages=[{"role": "user", "content": user}],
            output_config={"effort": effort},
        )
        ms = (time.perf_counter() - t0) * 1000
        text = "".join(b.text for b in resp.content if getattr(b, "type", "") == "text")
        u = resp.usage
        return text, {"input_tokens": u.input_tokens, "output_tokens": u.output_tokens,
                      "stop_reason": resp.stop_reason}, ms


class MockLLM:
    """Deterministic stand-in. Acts as answerer or judge depending on the prompt it receives."""
    name = "mock"

    async def complete(self, *, system, user, model, effort, max_tokens):
        if "<judge>" in system:
            text = self._judge(user)
        elif "<router>" in system:
            recent = re.search(r"\b(last|latest|recent)\b", user, re.I)
            text = json.dumps({"effort": ("quick", "standard", "deep")[len(user) % 3],
                               "since_days": 30 if recent else None, "domains": ["sec.gov"] if "SEC" in user else []})
        elif "<results>" not in user:  # no-search arm: echo the question on some rows, so a few grade correct
            text = f"From memory: {user}" if len(user) % 2 else "I don't know."
        else:
            text = self._answer(user)
        return text, {"input_tokens": len(user) // 4, "output_tokens": len(text) // 4}, 5.0

    @staticmethod
    def _answer(user: str) -> str:
        # Use the first result that has substantive content; cite it.
        blocks = re.findall(r"\[(\d+)\] .*?\nURL: (.*?)\n.*?\nCONTENT: (.*?)\n(?=\[\d+\] |</results>)", user, re.S)
        for idx, _url, content in blocks:
            c = content.strip()
            if c and "Unrelated" not in c and "nobody is sure" not in c:
                return f"{c} [{idx}]"
        return "I couldn't find this in the provided sources."

    @staticmethod
    def _judge(user: str) -> str:
        m = re.search(r"<must_include>\n(.*?)\n</must_include>", user, re.S)
        must = [x[2:].strip() for x in (m.group(1).splitlines() if m else []) if x.startswith("- ")]
        nm = re.search(r"<nice_to_include>\n(.*?)\n</nice_to_include>", user, re.S)
        n_nice = sum(x.startswith("- ") for x in (nm.group(1).splitlines() if nm else []))
        a = re.search(r"<answer>\n(.*?)\n</answer>", user, re.S)
        ans = (a.group(1) if a else "").lower()
        if not ans.strip() or "couldn't find" in ans or "could not find" in ans or "i don't know" in ans:
            declined, hits = True, [False] * len(must)
        else:
            def hit(item: str) -> bool:
                words = [w for w in re.findall(r"[a-z0-9]{4,}", item.lower())]
                return bool(words) and sum(w in ans for w in words) / len(words) >= 0.5
            hits = [hit(x) for x in must]
            declined = False
        wrong = {"answer_says": "42", "gold_says": "not 42"} if "probably 42" in ans else None
        return json.dumps({"must_include_hits": hits, "nice_to_include_hits": [False] * n_nice,
                           "contradiction": wrong, "declined": declined, "freshness_ok": bool(hits) and all(hits),
                           "rationale": "mock judge: keyword overlap with must_include"})
