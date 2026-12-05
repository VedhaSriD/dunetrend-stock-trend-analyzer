"""Stock: a symbol plus its price history, with indicator methods."""
from __future__ import annotations

import datetime as dt
import math
from pathlib import Path
from typing import Iterator, Sequence

import pandas as pd

import config
from analysis import indicators, scoring
from models.price_point import PricePoint
from services.exceptions import DataError


class Stock:
    """A stock and its daily price history (a list of :class:`PricePoint`)."""

    def __init__(self, symbol: str, name: str | None, prices: Sequence[PricePoint]) -> None:
        if not prices:
            raise DataError(f"No price data for {symbol!r}")
        self.symbol: str = symbol.upper()
        self.name: str = name or symbol.upper()
        self.prices: list[PricePoint] = list(prices)

    # ---- dunder methods ----------------------------------------------------
    def __repr__(self) -> str:
        return f"Stock({self.symbol!r}, days={len(self)}, last={self.latest_price:.2f})"

    def __len__(self) -> int:
        return len(self.prices)

    def __getitem__(self, index):  # int -> PricePoint, slice -> Stock
        if isinstance(index, slice):
            return Stock(self.symbol, self.name, self.prices[index])
        return self.prices[index]

    def __iter__(self) -> Iterator[PricePoint]:
        return iter(self.prices)

    def __lt__(self, other: "Stock") -> bool:
        """Stocks compare by total return (so ``sorted(stocks)`` ranks them)."""
        return self.total_return() < other.total_return()

    # ---- constructors ------------------------------------------------------
    @classmethod
    def from_dataframe(cls, df: pd.DataFrame, symbol: str, name: str | None = None) -> "Stock":
        """Build a Stock from a DataFrame with Date/Open/High/Low/Close/Volume."""
        from services.data_provider import clean_dataframe  # lazy: avoids import cycle

        clean = clean_dataframe(df, symbol)
        prices = [
            PricePoint(
                pd.Timestamp(r.Date).date(), float(r.Open), float(r.High), float(r.Low), float(r.Close), float(r.Volume)
            )
            for r in clean.itertuples(index=False)
        ]
        return cls(symbol, name, prices)

    @classmethod
    def from_csv(cls, path: str | Path, symbol: str | None = None, name: str | None = None) -> "Stock":
        """Build a Stock from a CSV file."""
        path = Path(path)
        try:
            df = pd.read_csv(path)
        except FileNotFoundError as exc:
            raise DataError(f"CSV file not found: {path}") from exc
        except (pd.errors.ParserError, pd.errors.EmptyDataError, UnicodeDecodeError) as exc:
            raise DataError(f"Could not parse CSV {path.name}: {exc}") from exc
        sym = symbol or path.stem.replace("_", ".")
        return cls.from_dataframe(df, sym, name)

    # ---- raw series --------------------------------------------------------
    def dates(self) -> list[dt.date]:
        return [p.date for p in self.prices]

    def opens(self) -> list[float]:
        return [p.open for p in self.prices]

    def highs(self) -> list[float]:
        return [p.high for p in self.prices]

    def lows(self) -> list[float]:
        return [p.low for p in self.prices]

    def closes(self) -> list[float]:
        return [p.close for p in self.prices]

    def volumes(self) -> list[float]:
        return [p.volume for p in self.prices]

    # ---- indicators (plain Python) ----------------------------------------
    def daily_returns(self) -> list[float]:
        """Daily returns aligned with the price list (index 0 is 0.0)."""
        return indicators.daily_returns(self.closes())

    def sma(self, n: int) -> list[float | None]:
        return indicators.sma(self.closes(), n)

    def ema(self, n: int) -> list[float | None]:
        return indicators.ema(self.closes(), n)

    def rsi(self, n: int = config.RSI_PERIOD) -> list[float | None]:
        return indicators.rsi(self.closes(), n)

    def volatility(self, n: int = config.VOL_WINDOW, annualize: bool = True) -> float:
        """Volatility over the last ``n`` daily returns (annualised by default)."""
        window = self.daily_returns()[1:][-n:]
        vol = indicators.stdev(window)
        return vol * math.sqrt(config.TRADING_DAYS) if annualize else vol

    def drawdowns(self) -> list[float]:
        return indicators.drawdown_series(self.closes())

    def max_drawdown(self) -> float:
        """Worst peak-to-trough decline (a negative number, or 0.0)."""
        return min(self.drawdowns())

    def total_return(self) -> float:
        closes = self.closes()
        return closes[-1] / closes[0] - 1

    # ---- slicing -----------------------------------------------------------
    def slice(self, start: dt.date | None = None, end: dt.date | None = None) -> "Stock":
        """Return a new Stock limited to ``start <= date <= end`` (inclusive)."""
        kept = [p for p in self.prices if (start is None or p.date >= start) and (end is None or p.date <= end)]
        if not kept:
            raise DataError(f"No data for {self.symbol} between {start} and {end}")
        return Stock(self.symbol, self.name, kept)

    def tail(self, n: int | None) -> "Stock":
        """Return the last ``n`` trading days (all days when ``n`` is None)."""
        if n is None or n >= len(self):
            return Stock(self.symbol, self.name, self.prices)
        return Stock(self.symbol, self.name, self.prices[-max(n, 1) :])

    # ---- trend -------------------------------------------------------------
    def trend_score(self) -> float:
        return scoring.trend_score(self.closes())

    def trend_label(self) -> str:
        return scoring.score_label(self.trend_score())

    def trend_breakdown(self) -> dict[str, float]:
        return scoring.score_breakdown(self.closes())

    # ---- properties --------------------------------------------------------
    @property
    def latest_price(self) -> float:
        return self.prices[-1].close

    @property
    def change_1d(self) -> float:
        """Latest one-day change as a fraction (0.0 with a single bar)."""
        return self.prices[-1].close / self.prices[-2].close - 1 if len(self) > 1 else 0.0

    @property
    def high_52w(self) -> float:
        return max(self.closes()[-config.TRADING_DAYS :])

    @property
    def low_52w(self) -> float:
        return min(self.closes()[-config.TRADING_DAYS :])


def align_closes(stocks: Sequence[Stock], last_n: int | None = None) -> tuple[list[dt.date], dict[str, list[float]]]:
    """Align several stocks on their common trading dates.

    Returns ``(dates, {symbol: closes})`` where every list has the same length.
    """
    if not stocks:
        return [], {}
    common = sorted(set.intersection(*(set(s.dates()) for s in stocks)))
    if last_n:
        common = common[-last_n:]
    lookups = {s.symbol: dict(zip(s.dates(), s.closes())) for s in stocks}
    return common, {sym: [lk[d] for d in common] for sym, lk in lookups.items()}
