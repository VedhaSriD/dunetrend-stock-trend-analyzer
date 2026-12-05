"""Data providers: CSV (offline sample data) and yfinance (with local cache)."""
from __future__ import annotations

import datetime as dt
import time
import warnings
from abc import ABC, abstractmethod
from pathlib import Path
from typing import NamedTuple

import pandas as pd

import config
from models.stock import Stock
from services.exceptions import DataError, SymbolNotFound

REQUIRED_COLUMNS = ["Date", "Open", "High", "Low", "Close", "Volume"]
PRICE_COLUMNS = ["Open", "High", "Low", "Close"]


def clean_dataframe(df: pd.DataFrame, label: str = "data") -> pd.DataFrame:
    """Validate and clean a price DataFrame.

    Sorts by date, drops NaN rows and duplicate dates, and makes sure prices are
    positive. Raises :class:`DataError` with a clear message otherwise.
    """
    if df is None or df.empty:
        raise DataError(f"{label}: no rows found")
    df = df.copy()
    if isinstance(df.columns, pd.MultiIndex):
        df.columns = df.columns.get_level_values(0)
    df.columns = [str(c).strip().title() for c in df.columns]
    df = df.loc[:, ~df.columns.duplicated()]
    missing = [c for c in REQUIRED_COLUMNS if c not in df.columns]
    if missing:
        raise DataError(f"{label}: missing columns {missing}")
    df = df[REQUIRED_COLUMNS]

    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", UserWarning)  # pandas "could not infer format"
            df["Date"] = pd.to_datetime(df["Date"], errors="coerce")
    except (ValueError, TypeError) as exc:
        raise DataError(f"{label}: invalid dates ({exc})") from exc
    if getattr(df["Date"].dt, "tz", None) is not None:
        df["Date"] = df["Date"].dt.tz_localize(None)
    for col in PRICE_COLUMNS + ["Volume"]:
        df[col] = pd.to_numeric(df[col], errors="coerce")

    df = df.dropna()
    if len(df) < 2:
        raise DataError(f"{label}: fewer than 2 valid rows after cleaning")
    df = df.sort_values("Date").drop_duplicates("Date", keep="last").reset_index(drop=True)
    if (df[PRICE_COLUMNS] <= 0).any().any():
        raise DataError(f"{label}: prices must be positive")
    if (df["Volume"] < 0).any():
        raise DataError(f"{label}: volume cannot be negative")
    return df


class DataProvider(ABC):
    """Base class: every provider returns a :class:`Stock` from ``get``."""

    @abstractmethod
    def get(self, symbol: str, start: dt.date | None = None, end: dt.date | None = None) -> Stock:
        """Return the price history for ``symbol``."""

    @staticmethod
    def _apply_range(stock: Stock, start: dt.date | None, end: dt.date | None) -> Stock:
        return stock.slice(start, end) if (start or end) else stock


class CSVProvider(DataProvider):
    """Loads ``Date,Open,High,Low,Close,Volume`` CSVs from a folder."""

    def __init__(self, directory: Path | str = config.SAMPLE_DIR) -> None:
        self.directory = Path(directory)

    def path_for(self, symbol: str) -> Path:
        return self.directory / f"{symbol.upper().replace('.', '_')}.csv"

    def has(self, symbol: str) -> bool:
        return self.path_for(symbol).exists()

    def get(self, symbol: str, start: dt.date | None = None, end: dt.date | None = None) -> Stock:
        path = self.path_for(symbol)
        if not path.exists():
            raise SymbolNotFound(f"No sample file for {symbol.upper()} ({path.name})")
        stock = Stock.from_csv(path, symbol=symbol.upper(), name=config.SAMPLE_SYMBOLS.get(symbol.upper()))
        return self._apply_range(stock, start, end)


class YFinanceProvider(DataProvider):
    """Downloads data with yfinance and caches it in ``data/cache``."""

    def __init__(self, cache_dir: Path | str = config.CACHE_DIR, ttl_hours: float = config.CACHE_TTL_HOURS) -> None:
        self.cache_dir = Path(cache_dir)
        self.ttl_seconds = ttl_hours * 3600

    def cache_path(self, symbol: str) -> Path:
        return self.cache_dir / f"{symbol.upper().replace('.', '_')}.csv"

    def _fresh(self, path: Path) -> bool:
        return path.exists() and (time.time() - path.stat().st_mtime) < self.ttl_seconds

    def _download(self, symbol: str) -> pd.DataFrame:
        try:
            import yfinance as yf
        except ImportError as exc:
            raise DataError("yfinance is not installed") from exc
        try:
            raw = yf.download(symbol, period="5y", interval="1d", auto_adjust=True, progress=False, timeout=10)
        except Exception as exc:  # network / API errors vary widely
            raise DataError(f"Download failed for {symbol}: {exc}") from exc
        if raw is None or raw.empty:
            raise SymbolNotFound(f"No data returned for {symbol}")
        if isinstance(raw.columns, pd.MultiIndex):
            raw.columns = raw.columns.get_level_values(0)
        raw = raw.reset_index()
        return raw.rename(columns={raw.columns[0]: "Date"})

    def get(self, symbol: str, start: dt.date | None = None, end: dt.date | None = None) -> Stock:
        sym = symbol.upper()
        cache = self.cache_path(sym)
        if self._fresh(cache):
            df = pd.read_csv(cache)
        else:
            try:
                df = clean_dataframe(self._download(sym), sym)
            except DataError:
                if not cache.exists():
                    raise
                df = pd.read_csv(cache)  # stale cache is better than nothing
            else:
                self.cache_dir.mkdir(parents=True, exist_ok=True)
                df.to_csv(cache, index=False)
        stock = Stock.from_dataframe(df, sym, config.SAMPLE_SYMBOLS.get(sym))
        return self._apply_range(stock, start, end)


class LoadResult(NamedTuple):
    """A loaded stock plus an optional notice for the UI."""

    stock: Stock
    notice: str | None


def load_stock(
    symbol: str,
    prefer_live: bool = False,
    csv: CSVProvider | None = None,
    live: YFinanceProvider | None = None,
) -> LoadResult:
    """Load a stock: cache -> provider -> sample fallback.

    Sample symbols load offline unless ``prefer_live`` is set. Unknown symbols
    are fetched live; if that fails a clear :class:`SymbolNotFound` is raised.
    """
    sym = symbol.strip().upper()
    if not sym:
        raise SymbolNotFound("Please enter a ticker symbol")
    csv = csv or CSVProvider()
    if not prefer_live and csv.has(sym):
        return LoadResult(csv.get(sym), None)
    live = live or YFinanceProvider()
    try:
        return LoadResult(live.get(sym), None)
    except Exception as exc:
        if csv.has(sym):
            return LoadResult(csv.get(sym), f"Live data unavailable, showing sample data ({exc}).")
        raise SymbolNotFound(f"'{sym}' is not a bundled sample and could not be fetched online ({exc}).") from exc
