"""Holding: a position in one stock."""
from __future__ import annotations

from dataclasses import dataclass

from models.stock import Stock


@dataclass
class Holding:
    """A quantity of a stock bought at ``buy_price``."""

    stock: Stock
    qty: float
    buy_price: float

    @property
    def symbol(self) -> str:
        return self.stock.symbol

    @property
    def cost(self) -> float:
        return self.qty * self.buy_price

    @property
    def market_value(self) -> float:
        return self.qty * self.stock.latest_price

    @property
    def pnl(self) -> float:
        return self.market_value - self.cost

    @property
    def pnl_pct(self) -> float:
        return self.pnl / self.cost if self.cost else 0.0
