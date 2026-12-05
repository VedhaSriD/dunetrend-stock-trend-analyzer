"""Shared test helpers."""
from __future__ import annotations

import datetime as dt
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from models.price_point import PricePoint  # noqa: E402
from models.stock import Stock  # noqa: E402


def make_stock(closes, opens=None, vols=None, symbol="TEST", start=dt.date(2024, 1, 1)) -> Stock:
    """Build a Stock from close prices (opens default to closes, volume to 1000)."""
    opens = opens or closes
    vols = vols or [1000] * len(closes)
    prices = [
        PricePoint(start + dt.timedelta(days=i), o, max(o, c) + 0.5, min(o, c) - 0.5, c, v)
        for i, (o, c, v) in enumerate(zip(opens, closes, vols))
    ]
    return Stock(symbol, f"{symbol} Inc.", prices)


@pytest.fixture
def make():
    return make_stock
