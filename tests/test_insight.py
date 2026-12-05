"""Unit tests for the plain-English Insight generator."""
from __future__ import annotations

import datetime as dt

from models.price_point import PricePoint
from models.stock import Stock
from ui.overview import generate_insight


def _make_stock(closes: list[float]) -> Stock:
    base = dt.date(2025, 1, 1)
    pts = [
        PricePoint(
            date=base + dt.timedelta(days=i),
            open=c * 0.995,
            high=c * 1.01,
            low=c * 0.99,
            close=c,
            volume=1_000_000,
        )
        for i, c in enumerate(closes)
    ]
    return Stock("TEST", "Test Corp", pts)


def test_generate_insight_uptrend():
    stock = _make_stock([100.0 + i * 0.8 for i in range(70)])
    label, tone, text = generate_insight(stock, 0, "3M")
    assert "TEST" in text
    assert "3M return" in text
    assert tone in ("up", "neutral", "down")
    assert len(label) > 0
    assert "in a uptrend" not in text
    if label.lower().startswith("uptrend"):
        assert "in an uptrend" in text
    elif label.lower().startswith("strong uptrend"):
        assert "in a strong uptrend" in text


def test_generate_insight_article_rule(monkeypatch):
    stock = _make_stock([100.0 + i * 0.5 for i in range(70)])
    monkeypatch.setattr(stock, "trend_label", lambda: "Uptrend")
    _, _, text_up = generate_insight(stock, 0, "3M")
    assert "in an uptrend" in text_up

    monkeypatch.setattr(stock, "trend_label", lambda: "Strong uptrend")
    _, _, text_strong = generate_insight(stock, 0, "3M")
    assert "in a strong uptrend" in text_strong


def test_generate_insight_downtrend():
    stock = _make_stock([200.0 - i * 1.2 for i in range(70)])
    label, tone, text = generate_insight(stock, 10, "1M")
    assert "TEST" in text
    assert "1M return" in text
    assert tone in ("up", "neutral", "down")
    assert len(label) > 0
