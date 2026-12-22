"""Async HTTP with retries, exponential backoff and Retry-After support."""
from __future__ import annotations

import asyncio
import random
import time
from typing import Any

import httpx

RETRY_STATUS = {408, 409, 425, 429, 500, 502, 503, 504, 529}


class HTTPError(RuntimeError):
    def __init__(self, status: int, body: str):
        super().__init__(f"HTTP {status}: {body[:500]}")
        self.status = status
        self.body = body


def _backoff(attempt: int, retry_after: str | None) -> float:
    if retry_after:
        try:
            return min(float(retry_after), 60.0)
        except ValueError:
            pass
    return min(2 ** attempt, 30) + random.uniform(0, 0.5)


async def request_json(client: httpx.AsyncClient, method: str, url: str, *,
                       headers: dict[str, str] | None = None, json_body: Any = None,
                       params: dict[str, Any] | None = None, max_retries: int = 4,
                       timeout: float = 120.0) -> tuple[dict[str, Any], float]:
    """Returns (json, latency_ms of the successful attempt)."""
    last_exc: Exception | None = None
    for attempt in range(max_retries + 1):
        t0 = time.perf_counter()
        try:
            r = await client.request(method, url, headers=headers, json=json_body,
                                     params=params, timeout=timeout)
            latency = (time.perf_counter() - t0) * 1000
            if r.status_code in RETRY_STATUS and attempt < max_retries:
                await asyncio.sleep(_backoff(attempt, r.headers.get("retry-after")))
                continue
            if r.status_code >= 400:
                raise HTTPError(r.status_code, r.text)
            return r.json(), latency
        except (httpx.TimeoutException, httpx.TransportError) as e:
            last_exc = e
            if attempt < max_retries:
                await asyncio.sleep(_backoff(attempt, None))
                continue
            raise
    raise RuntimeError(f"retries exhausted: {last_exc}")
