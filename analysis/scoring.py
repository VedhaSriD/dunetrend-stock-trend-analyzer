"""Trend Score (0-100) combining MA position, RSI, momentum and volatility."""
from __future__ import annotations

import math
from typing import Sequence

from analysis.indicators import daily_returns, rsi, sma, stdev
from config import RSI_PERIOD, SMA_FAST, SMA_SLOW, TRADING_DAYS

# Maximum points per component (sum = 100)
WEIGHTS = {"trend": 40.0, "rsi": 20.0, "momentum": 25.0, "volatility": 15.0}


def _clamp(x: float, lo: float = 0.0, hi: float = 1.0) -> float:
    return max(lo, min(hi, x))


def score_breakdown(closes: Sequence[float]) -> dict[str, float]:
    """Return points per component plus the ``total`` (0-100)."""
    n = len(closes)
    if n < 2:
        parts = {k: v / 2 for k, v in WEIGHTS.items()}
        return {**parts, "total": sum(parts.values())}

    last = closes[-1]
    fast, slow = sma(closes, SMA_FAST)[-1], sma(closes, SMA_SLOW)[-1]

    # 1) Moving-average position (40): price>fast, price>slow, fast>slow
    trend = 0.0
    trend += (10.0 if last > fast else 0.0) if fast is not None else 5.0
    trend += (15.0 if last > slow else 0.0) if slow is not None else 7.5
    trend += (15.0 if fast > slow else 0.0) if (fast is not None and slow is not None) else 7.5

    # 2) RSI (20): 30 -> 0 points, 70 -> full points
    rsi_now = rsi(closes, RSI_PERIOD)[-1]
    rsi_pts = 10.0 if rsi_now is None else WEIGHTS["rsi"] * _clamp((rsi_now - 30) / 40)

    # 3) 20-day momentum (25): -10% -> 0 points, +10% -> full points
    ref = closes[-21] if n > 20 else closes[0]
    momentum = WEIGHTS["momentum"] * _clamp((last / ref - 1 + 0.10) / 0.20)

    # 4) Volatility (15): <=15% annualised -> full points, >=60% -> 0
    vol = stdev(daily_returns(closes)[1:][-20:]) * math.sqrt(TRADING_DAYS)
    vol_pts = WEIGHTS["volatility"] * (1 - _clamp((vol - 0.15) / 0.45))

    parts = {"trend": trend, "rsi": rsi_pts, "momentum": momentum, "volatility": vol_pts}
    return {**parts, "total": sum(parts.values())}


def trend_score(closes: Sequence[float]) -> float:
    """Combined trend score between 0 and 100."""
    return round(score_breakdown(closes)["total"], 1)


def score_label(score: float) -> str:
    """Human-readable label for a score."""
    if score >= 80:
        return "Strong Uptrend"
    if score >= 60:
        return "Uptrend"
    if score >= 40:
        return "Sideways"
    if score >= 20:
        return "Downtrend"
    return "Strong Downtrend"
