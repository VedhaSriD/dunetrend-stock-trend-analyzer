"""Pattern detectors. Every detector is built around a list comprehension.

``PatternDetector`` exposes 15 detectors (11 pattern families). Each returns a
list of :class:`PatternHit`. The comprehension that finds the hit indices is
kept inline in each method so the Pattern Lab UI can display the real source
with ``inspect.getsource`` (see :meth:`PatternDetector.get_source`).
"""
from __future__ import annotations

import datetime as dt
import inspect
import textwrap
from dataclasses import dataclass
from typing import TYPE_CHECKING

import config
from analysis.indicators import rsi, sma

if TYPE_CHECKING:  # pragma: no cover
    from models.stock import Stock


@dataclass(frozen=True)
class PatternHit:
    """One detected pattern occurrence."""

    date: dt.date
    index: int
    pattern: str
    price: float


@dataclass(frozen=True)
class ParamSpec:
    """A tunable parameter (used by the Pattern Lab sliders)."""

    name: str
    label: str
    min: int | float
    max: int | float
    default: int | float
    step: int | float


@dataclass(frozen=True)
class PatternInfo:
    """Metadata about a detector."""

    label: str
    description: str
    params: tuple[ParamSpec, ...] = ()


def _cross_params() -> tuple[ParamSpec, ...]:
    return (
        ParamSpec("fast", "Fast SMA window", 2, 50, config.SMA_FAST, 1),
        ParamSpec("slow", "Slow SMA window", 5, 200, config.SMA_SLOW, 1),
    )


def _move_params() -> tuple[ParamSpec, ...]:
    return (ParamSpec("threshold", "Daily move threshold", 0.01, 0.10, config.BIG_MOVE, 0.005),)


def _gap_params() -> tuple[ParamSpec, ...]:
    return (ParamSpec("threshold", "Gap threshold", 0.005, 0.08, config.GAP_THRESHOLD, 0.005),)


def _window_params() -> tuple[ParamSpec, ...]:
    return (ParamSpec("window", "Look-back window (days)", 5, 60, config.BREAKOUT_WINDOW, 1),)


def _hl_params() -> tuple[ParamSpec, ...]:
    return (ParamSpec("window", "Rolling window (days)", 20, 252, config.HIGH_LOW_WINDOW, 1),)


PATTERN_REGISTRY: dict[str, PatternInfo] = {
    "golden_cross": PatternInfo("Golden cross", "Fast SMA crosses ABOVE the slow SMA (bullish signal).", _cross_params()),
    "death_cross": PatternInfo("Death cross", "Fast SMA crosses BELOW the slow SMA (bearish signal).", _cross_params()),
    "big_up_day": PatternInfo("Big up day", "Daily return above the positive threshold.", _move_params()),
    "big_drop_day": PatternInfo("Big drop day", "Daily return below the negative threshold.", _move_params()),
    "gap_up": PatternInfo("Gap up", "Open is above the previous close by more than the threshold.", _gap_params()),
    "gap_down": PatternInfo("Gap down", "Open is below the previous close by more than the threshold.", _gap_params()),
    "breakout": PatternInfo("Breakout", "Close above the highest close of the previous N days.", _window_params()),
    "breakdown": PatternInfo("Breakdown", "Close below the lowest close of the previous N days.", _window_params()),
    "volume_spike": PatternInfo(
        "Volume spike",
        "Volume above a multiple of its N-day average.",
        (
            ParamSpec("window", "Average window (days)", 5, 60, config.VOL_WINDOW, 1),
            ParamSpec("mult", "Spike multiple", 1.2, 5.0, config.VOLUME_SPIKE_MULT, 0.1),
        ),
    ),
    "rsi_oversold": PatternInfo(
        "RSI oversold",
        "RSI below the oversold level (possible bounce).",
        (
            ParamSpec("period", "RSI period", 5, 30, config.RSI_PERIOD, 1),
            ParamSpec("level", "Oversold level", 10, 45, config.RSI_LOW, 1),
        ),
    ),
    "rsi_overbought": PatternInfo(
        "RSI overbought",
        "RSI above the overbought level (possible pullback).",
        (
            ParamSpec("period", "RSI period", 5, 30, config.RSI_PERIOD, 1),
            ParamSpec("level", "Overbought level", 55, 90, config.RSI_HIGH, 1),
        ),
    ),
    "winning_streak": PatternInfo(
        "Winning streak",
        "Marks the day a run of consecutive up closes reaches its target length.",
        (ParamSpec("length", "Streak length (days)", 2, 7, config.STREAK_LEN, 1),),
    ),
    "v_reversal": PatternInfo(
        "V-shape reversal",
        "A run of down days followed by a strong up day.",
        (
            ParamSpec("down_days", "Down days before", 2, 6, config.REVERSAL_DOWN_DAYS, 1),
            ParamSpec("up_threshold", "Up-day threshold", 0.005, 0.06, config.REVERSAL_UP, 0.005),
        ),
    ),
    "high_52w_touch": PatternInfo("52-week high", "Close equals the rolling N-day maximum.", _hl_params()),
    "low_52w_touch": PatternInfo("52-week low", "Close equals the rolling N-day minimum.", _hl_params()),
}


class PatternDetector:
    """Detect price patterns on a :class:`~models.stock.Stock`."""

    def __init__(self, stock: "Stock") -> None:
        self.stock = stock
        self.n = len(stock)
        self.dates = stock.dates()
        self.opens = stock.opens()
        self.closes = stock.closes()
        self.vols = stock.volumes()
        self.rets = stock.daily_returns()  # aligned: rets[0] == 0.0

    def _hits(self, pattern: str, idx: list[int]) -> list[PatternHit]:
        return [PatternHit(self.dates[i], i, pattern, self.closes[i]) for i in idx]

    # ---- 1 & 2: moving-average crosses -----------------------------------
    def golden_cross(self, fast: int = config.SMA_FAST, slow: int = config.SMA_SLOW) -> list[PatternHit]:
        """Fast SMA crosses above slow SMA."""
        n = self.n
        s_fast, s_slow = sma(self.closes, fast), sma(self.closes, slow)
        idx = [
            i
            for i in range(1, n)
            if s_fast[i - 1] is not None
            and s_slow[i - 1] is not None
            and s_fast[i - 1] <= s_slow[i - 1]
            and s_fast[i] > s_slow[i]
        ]
        return self._hits("golden_cross", idx)

    def death_cross(self, fast: int = config.SMA_FAST, slow: int = config.SMA_SLOW) -> list[PatternHit]:
        """Fast SMA crosses below slow SMA."""
        n = self.n
        s_fast, s_slow = sma(self.closes, fast), sma(self.closes, slow)
        idx = [
            i
            for i in range(1, n)
            if s_fast[i - 1] is not None
            and s_slow[i - 1] is not None
            and s_fast[i - 1] >= s_slow[i - 1]
            and s_fast[i] < s_slow[i]
        ]
        return self._hits("death_cross", idx)

    # ---- 3: big moves -----------------------------------------------------
    def big_up_day(self, threshold: float = config.BIG_MOVE) -> list[PatternHit]:
        """Daily return above +threshold."""
        rets = self.rets
        idx = [i for i, r in enumerate(rets) if r > threshold]
        return self._hits("big_up_day", idx)

    def big_drop_day(self, threshold: float = config.BIG_MOVE) -> list[PatternHit]:
        """Daily return below -threshold."""
        rets = self.rets
        idx = [i for i, r in enumerate(rets) if r < -threshold]
        return self._hits("big_drop_day", idx)

    # ---- 4: gaps ----------------------------------------------------------
    def gap_up(self, threshold: float = config.GAP_THRESHOLD) -> list[PatternHit]:
        """Open above previous close by more than threshold."""
        n, opens, closes = self.n, self.opens, self.closes
        idx = [i for i in range(1, n) if (opens[i] - closes[i - 1]) / closes[i - 1] > threshold]
        return self._hits("gap_up", idx)

    def gap_down(self, threshold: float = config.GAP_THRESHOLD) -> list[PatternHit]:
        """Open below previous close by more than threshold."""
        n, opens, closes = self.n, self.opens, self.closes
        idx = [i for i in range(1, n) if (opens[i] - closes[i - 1]) / closes[i - 1] < -threshold]
        return self._hits("gap_down", idx)

    # ---- 5 & 6: breakouts -------------------------------------------------
    def breakout(self, window: int = config.BREAKOUT_WINDOW) -> list[PatternHit]:
        """Close above the highest close of the previous ``window`` days."""
        n, close = self.n, self.closes
        idx = [i for i in range(window, n) if close[i] > max(close[i - window : i])]
        return self._hits("breakout", idx)

    def breakdown(self, window: int = config.BREAKOUT_WINDOW) -> list[PatternHit]:
        """Close below the lowest close of the previous ``window`` days."""
        n, close = self.n, self.closes
        idx = [i for i in range(window, n) if close[i] < min(close[i - window : i])]
        return self._hits("breakdown", idx)

    # ---- 7: volume spike --------------------------------------------------
    def volume_spike(self, window: int = config.VOL_WINDOW, mult: float = config.VOLUME_SPIKE_MULT) -> list[PatternHit]:
        """Volume above ``mult`` x the previous ``window``-day average."""
        n, vol = self.n, self.vols
        idx = [i for i in range(window, n) if vol[i] > mult * (sum(vol[i - window : i]) / window)]
        return self._hits("volume_spike", idx)

    # ---- 8: RSI -----------------------------------------------------------
    def rsi_oversold(self, period: int = config.RSI_PERIOD, level: float = config.RSI_LOW) -> list[PatternHit]:
        """RSI below the oversold level."""
        rsi_vals = rsi(self.closes, period)
        idx = [i for i, v in enumerate(rsi_vals) if v is not None and v < level]
        return self._hits("rsi_oversold", idx)

    def rsi_overbought(self, period: int = config.RSI_PERIOD, level: float = config.RSI_HIGH) -> list[PatternHit]:
        """RSI above the overbought level."""
        rsi_vals = rsi(self.closes, period)
        idx = [i for i, v in enumerate(rsi_vals) if v is not None and v > level]
        return self._hits("rsi_overbought", idx)

    # ---- 9: winning streak ------------------------------------------------
    def winning_streak(self, length: int = config.STREAK_LEN) -> list[PatternHit]:
        """First day on which ``length`` consecutive up-closes are completed."""
        n, rets = self.n, self.rets
        idx = [
            i
            for i in range(length, n)
            if all(rets[j] > 0 for j in range(i - length + 1, i + 1)) and rets[i - length] <= 0
        ]
        return self._hits("winning_streak", idx)

    # ---- 10: V-shape reversal --------------------------------------------
    def v_reversal(self, down_days: int = config.REVERSAL_DOWN_DAYS, up_threshold: float = config.REVERSAL_UP) -> list[PatternHit]:
        """``down_days`` falling closes followed by an up day above the threshold."""
        n, rets = self.n, self.rets
        idx = [
            i
            for i in range(down_days + 1, n)
            if rets[i] > up_threshold and all(rets[j] < 0 for j in range(i - down_days, i))
        ]
        return self._hits("v_reversal", idx)

    # ---- 11: 52-week high / low ------------------------------------------
    def high_52w_touch(self, window: int = config.HIGH_LOW_WINDOW) -> list[PatternHit]:
        """Close equals the rolling ``window``-day maximum."""
        n, close = self.n, self.closes
        idx = [i for i in range(window - 1, n) if close[i] >= max(close[i - window + 1 : i + 1])]
        return self._hits("high_52w_touch", idx)

    def low_52w_touch(self, window: int = config.HIGH_LOW_WINDOW) -> list[PatternHit]:
        """Close equals the rolling ``window``-day minimum."""
        n, close = self.n, self.closes
        idx = [i for i in range(window - 1, n) if close[i] <= min(close[i - window + 1 : i + 1])]
        return self._hits("low_52w_touch", idx)

    # ---- aggregation (dict comprehensions) --------------------------------
    def all_hits(self) -> dict[str, list[PatternHit]]:
        """Run every detector with default parameters."""
        return {name: getattr(self, name)() for name in PATTERN_REGISTRY}

    @staticmethod
    def summary(all_hits: dict[str, list[PatternHit]], min_index: int = 0) -> dict[str, int]:
        """Pattern label -> number of hits at or after ``min_index``."""
        return {PATTERN_REGISTRY[p].label: len([h for h in hits if h.index >= min_index]) for p, hits in all_hits.items()}

    def latest_hits(self, limit: int = 8, min_index: int = 0) -> list[PatternHit]:
        """Most recent hits across all patterns (newest first)."""
        flat = [h for hits in self.all_hits().values() for h in hits if h.index >= min_index]
        return sorted(flat, key=lambda h: (h.index, h.pattern), reverse=True)[:limit]

    @staticmethod
    def get_source(name: str) -> str:
        """Source code of a detector (shown in the Pattern Lab)."""
        if name not in PATTERN_REGISTRY:
            raise KeyError(name)
        return textwrap.dedent(inspect.getsource(getattr(PatternDetector, name)))
