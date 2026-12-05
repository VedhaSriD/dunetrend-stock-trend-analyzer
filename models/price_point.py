"""PricePoint: one daily OHLCV bar."""
from __future__ import annotations

import datetime as dt
from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class PricePoint:
    """A single day of price data."""

    date: dt.date
    open: float
    high: float
    low: float
    close: float
    volume: float
