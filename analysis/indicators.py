"""Technical indicators written in plain Python (lists + comprehensions).

Convention: every series helper returns a list with the SAME length as its
input. Warm-up positions (not enough history yet) hold ``None`` so list
indices always line up with the price history.
"""
from __future__ import annotations

import math
from itertools import accumulate
from typing import Sequence

from config import TRADING_DAYS

Series = list["float | None"]


def mean(values: Sequence[float]) -> float:
    """Arithmetic mean (0.0 for an empty sequence)."""
    return sum(values) / len(values) if values else 0.0


def stdev(values: Sequence[float]) -> float:
    """Sample standard deviation (0.0 when fewer than two values)."""
    if len(values) < 2:
        return 0.0
    m = mean(values)
    return math.sqrt(sum((v - m) ** 2 for v in values) / (len(values) - 1))


def window_matrix(values: Sequence[float], size: int) -> list[list[float]]:
    """Nested comprehension: every rolling window of ``size`` as a row."""
    if size <= 0:
        raise ValueError("window size must be positive")
    return [[values[i + j] for j in range(size)] for i in range(len(values) - size + 1)]


def daily_returns(closes: Sequence[float]) -> list[float]:
    """Simple daily returns, aligned to ``closes`` (first element is 0.0)."""
    if not closes:
        return []
    return [0.0] + [closes[i] / closes[i - 1] - 1 for i in range(1, len(closes))]


def sma(values: Sequence[float], n: int) -> Series:
    """Simple moving average."""
    if n <= 0:
        raise ValueError("n must be positive")
    size = len(values)
    if n > size:
        return [None] * size
    return [None] * (n - 1) + [sum(values[i - n + 1 : i + 1]) / n for i in range(n - 1, size)]


def ema(values: Sequence[float], n: int) -> Series:
    """Exponential moving average, seeded with the first n-day SMA."""
    if n <= 0:
        raise ValueError("n must be positive")
    size = len(values)
    if n > size:
        return [None] * size
    alpha = 2 / (n + 1)
    seed = sum(values[:n]) / n
    tail = list(accumulate(values[n:], lambda prev, x: alpha * x + (1 - alpha) * prev, initial=seed))
    return [None] * (n - 1) + tail


def _rsi_value(avg_gain: float, avg_loss: float) -> float:
    if avg_loss == 0:
        return 50.0 if avg_gain == 0 else 100.0
    return 100 - 100 / (1 + avg_gain / avg_loss)


def rsi(values: Sequence[float], n: int = 14) -> Series:
    """Relative Strength Index using Wilder smoothing."""
    size = len(values)
    out: Series = [None] * size
    if n <= 0:
        raise ValueError("n must be positive")
    if size <= n:
        return out
    deltas = [values[i] - values[i - 1] for i in range(1, size)]
    gains = [max(d, 0.0) for d in deltas]
    losses = [max(-d, 0.0) for d in deltas]
    smooth = lambda prev, x: (prev * (n - 1) + x) / n  # noqa: E731 - Wilder smoothing
    avg_gain = list(accumulate(gains[n:], smooth, initial=sum(gains[:n]) / n))
    avg_loss = list(accumulate(losses[n:], smooth, initial=sum(losses[:n]) / n))
    out[n:] = [_rsi_value(g, l) for g, l in zip(avg_gain, avg_loss)]
    return out


def rolling_volatility(returns: Sequence[float], n: int = 20, annualize: bool = True) -> Series:
    """Rolling standard deviation of returns (optionally annualised)."""
    size = len(returns)
    if n < 2 or n > size:
        return [None] * size
    factor = math.sqrt(TRADING_DAYS) if annualize else 1.0
    return [None] * (n - 1) + [stdev(w) * factor for w in window_matrix(returns, n)]


def drawdown_series(closes: Sequence[float]) -> list[float]:
    """Drawdown from the running peak (0 at highs, negative below)."""
    peaks = list(accumulate(closes, max))
    return [c / p - 1 for c, p in zip(closes, peaks)]


def pearson(x: Sequence[float], y: Sequence[float]) -> float:
    """Pearson correlation of two equal-length series (0.0 if undefined)."""
    if len(x) != len(y):
        raise ValueError("series must have equal length")
    if len(x) < 2:
        return 0.0
    mx, my = mean(x), mean(y)
    cov = sum((a - mx) * (b - my) for a, b in zip(x, y))
    var_x = sum((a - mx) ** 2 for a in x)
    var_y = sum((b - my) ** 2 for b in y)
    if var_x == 0 or var_y == 0:
        return 0.0
    return cov / math.sqrt(var_x * var_y)
