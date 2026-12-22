import pytest

from fundeval.config import load_pricing
from fundeval.scoring import estimate_cost

P = {
    "flat": {"per_call": 0.005},
    "k": {"per_1k": 5.0},
    "tok": {"input_per_mtok": 3.0, "output_per_mtok": 15.0, "per_1k": 6.0},
    "m": {"input_per_mtok": 2.0, "output_per_mtok": 10.0},
    "ws": {"model_key": "m", "per_1k_searches": 10.0},
}


def test_per_call_and_per_1k():
    assert estimate_cost("flat", {}, P) == pytest.approx(0.005)
    assert estimate_cost("flat", {"calls": 3}, P) == pytest.approx(0.015)
    assert estimate_cost("k", {"calls": 1}, P) == pytest.approx(0.005)


def test_tokens_plus_request_fee():
    # 1000 in, 500 out, 1 request: 0.003 + 0.0075 + 0.006
    assert estimate_cost("tok", {"input_tokens": 1000, "output_tokens": 500}, P) == pytest.approx(0.0165)


def test_websearch_uses_model_rates():
    c = estimate_cost("ws", {"calls": 1, "input_tokens": 10_000, "output_tokens": 1000, "web_search_requests": 3}, P)
    assert c == pytest.approx(0.02 + 0.01 + 0.03)


def test_unknown_key_is_zero():
    assert estimate_cost("nope", {"calls": 1}, P) == 0.0


def test_real_table_has_source_and_verify_for_every_price():
    for key, p in load_pricing().items():
        assert "source_url" in p and "verify" in p, key
