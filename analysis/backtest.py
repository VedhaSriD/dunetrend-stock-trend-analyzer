"""Pattern backtest: average forward returns after each pattern hit."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Sequence

from config import BACKTEST_HORIZONS


@dataclass(frozen=True)
class BacktestResult:
    """Forward-return statistics for one horizon."""

    horizon: int
    count: int
    avg_return: float | None
    win_rate: float | None


def forward_returns(closes: Sequence[float], hits: Sequence[int], horizon: int) -> list[float]:
    """Return after ``horizon`` days for each hit that has enough future data."""
    n = len(closes)
    return [(closes[i + horizon] / closes[i] - 1) for i in hits if i + horizon < n]


def backtest(
    closes: Sequence[float],
    hits: Sequence[int],
    horizons: Sequence[int] = BACKTEST_HORIZONS,
) -> dict[int, BacktestResult]:
    """Average forward return and win-rate for each horizon."""
    results: dict[int, BacktestResult] = {}
    for h in horizons:
        rets = forward_returns(closes, hits, h)
        if rets:
            results[h] = BacktestResult(h, len(rets), sum(rets) / len(rets), sum(r > 0 for r in rets) / len(rets))
        else:
            results[h] = BacktestResult(h, 0, None, None)
    return results
