"""StockPortfolio: holdings, value, weights, P&L and correlation."""
from __future__ import annotations

import datetime as dt
from typing import Iterator

import config
from analysis.indicators import drawdown_series, pearson
from models.holding import Holding
from models.stock import Stock, align_closes


class StockPortfolio:
    """A named collection of holdings keyed by symbol."""

    def __init__(self, name: str = "My Portfolio") -> None:
        self.name = name
        self.holdings: dict[str, Holding] = {}

    # ---- dunder ------------------------------------------------------------
    def __len__(self) -> int:
        return len(self.holdings)

    def __contains__(self, symbol: object) -> bool:
        return isinstance(symbol, str) and symbol.upper() in self.holdings

    def __iter__(self) -> Iterator[Holding]:
        return iter(self.holdings.values())

    def __repr__(self) -> str:
        return f"StockPortfolio({self.name!r}, holdings={len(self)})"

    # ---- editing -----------------------------------------------------------
    def add(self, stock: Stock, qty: float, buy_price: float) -> Holding:
        """Add a holding (merges with an existing one using a weighted buy price)."""
        if qty <= 0:
            raise ValueError("Quantity must be positive")
        if buy_price <= 0:
            raise ValueError("Buy price must be positive")
        existing = self.holdings.get(stock.symbol)
        if existing:
            total_qty = existing.qty + qty
            avg_price = (existing.cost + qty * buy_price) / total_qty
            self.holdings[stock.symbol] = Holding(stock, total_qty, avg_price)
        else:
            self.holdings[stock.symbol] = Holding(stock, qty, buy_price)
        return self.holdings[stock.symbol]

    def remove(self, symbol: str) -> None:
        """Remove a holding; raises KeyError if it does not exist."""
        key = symbol.upper()
        if key not in self.holdings:
            raise KeyError(f"{key} is not in the portfolio")
        del self.holdings[key]

    # ---- valuation ---------------------------------------------------------
    def total_value(self) -> float:
        return sum(h.market_value * config.fx_rate_to_usd(h.symbol) for h in self)

    def invested(self) -> float:
        return sum(h.cost * config.fx_rate_to_usd(h.symbol) for h in self)

    def pnl(self) -> float:
        return self.total_value() - self.invested()

    def pnl_pct(self) -> float:
        inv = self.invested()
        return self.pnl() / inv if inv else 0.0

    def weights(self) -> dict[str, float]:
        """Share of total market value per symbol in USD (sums to 1.0)."""
        total = self.total_value()
        return {h.symbol: (h.market_value * config.fx_rate_to_usd(h.symbol)) / total for h in self} if total else {}

    def best_performer(self) -> tuple[str, float] | None:
        """(symbol, return) of the best holding, or None when empty."""
        if not self.holdings:
            return None
        h = max(self, key=lambda x: x.pnl_pct)
        return h.symbol, h.pnl_pct

    def worst_performer(self) -> tuple[str, float] | None:
        """(symbol, return) of the worst holding, or None when empty."""
        if not self.holdings:
            return None
        h = min(self, key=lambda x: x.pnl_pct)
        return h.symbol, h.pnl_pct

    # ---- history -----------------------------------------------------------
    def value_history(self) -> tuple[list[dt.date], list[float]]:
        """What-if value of today's quantities over the common trading dates."""
        holdings = list(self)
        if not holdings:
            return [], []
        dates, series = align_closes([h.stock for h in holdings])
        values = [sum(h.qty * series[h.symbol][k] * config.fx_rate_to_usd(h.symbol) for h in holdings) for k in range(len(dates))]
        return dates, values

    def max_drawdown(self) -> float:
        """Worst peak-to-trough decline of the what-if portfolio value."""
        _, values = self.value_history()
        return min(drawdown_series(values)) if values else 0.0

    def correlation_matrix(self) -> tuple[list[str], list[list[float]]]:
        """Correlation of daily returns between holdings (symbols, matrix)."""
        holdings = list(self)
        if not holdings:
            return [], []
        _, series = align_closes([h.stock for h in holdings])
        rets = {sym: [c[i] / c[i - 1] - 1 for i in range(1, len(c))] for sym, c in series.items()}
        symbols = [h.symbol for h in holdings]
        matrix = [[1.0 if a == b else pearson(rets[a], rets[b]) for b in symbols] for a in symbols]
        return symbols, matrix
