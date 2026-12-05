"""Central configuration for DuneTrend: paths, palette, thresholds and windows."""
from __future__ import annotations

from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
SAMPLE_DIR = BASE_DIR / "data" / "sample"
CACHE_DIR = BASE_DIR / "data" / "cache"
ASSETS_DIR = BASE_DIR / "assets"

APP_NAME = "DuneTrend"
TAGLINE = "Read the terrain of the market."

# --- Theme (60 / 30 / 10 rule) ---------------------------------------------
PALETTE = {
    "sand": "#EDC9AF",        # page background (dominant)
    "sand_card": "#F6E8D6",   # cards and chart canvas
    "sand_deep": "#E2B999",   # deeper sand
    "olive": "#5E6B2F",       # main olive (secondary)
    "olive_dark": "#434D20",
    "olive_light": "#8A9650",
    "yellow": "#FFC400",      # accent only (highlights)
    "text": "#2A2A16",
    "umber": "#7A4B2A",       # negative / down moves
}

# --- Data -------------------------------------------------------------------
SAMPLE_SYMBOLS = {
    "AAPL": "Apple Inc.",
    "MSFT": "Microsoft Corp.",
    "TSLA": "Tesla Inc.",
    "TCS.NS": "Tata Consultancy Services",
    "RELIANCE.NS": "Reliance Industries",
    "INFY.NS": "Infosys Ltd.",
}
DEFAULT_SYMBOL = "AAPL"
CACHE_TTL_HOURS = 12

# Date-range chips -> number of trading days (None = all history)
RANGES: dict[str, int | None] = {"1M": 21, "3M": 63, "6M": 126, "1Y": 252, "MAX": None}
DEFAULT_RANGE = "1Y"

# --- Indicator / pattern defaults -------------------------------------------
TRADING_DAYS = 252
SMA_FAST = 20
SMA_SLOW = 50
RSI_PERIOD = 14
VOL_WINDOW = 20
BIG_MOVE = 0.03
GAP_THRESHOLD = 0.02
BREAKOUT_WINDOW = 20
VOLUME_SPIKE_MULT = 2.0
RSI_LOW = 30
RSI_HIGH = 70
ENABLE_MOTION_JS = True
# Approximate fixed demo FX rates for converting holdings to USD base currency
FX_TO_USD: dict[str, float] = {"USD": 1.0, "INR": 1.0 / 84.0}


def fx_rate_to_usd(symbol: str) -> float:
    """Return approximate fixed FX rate from the symbol's native currency to USD."""
    return FX_TO_USD["INR"] if symbol.upper().endswith((".NS", ".BO")) else FX_TO_USD["USD"]
STREAK_LEN = 3
REVERSAL_DOWN_DAYS = 3
REVERSAL_UP = 0.02
HIGH_LOW_WINDOW = 252
BACKTEST_HORIZONS = (5, 10, 20)


def currency_symbol(symbol: str) -> str:
    """Return the currency sign to display for a ticker."""
    return "\u20b9" if symbol.upper().endswith((".NS", ".BO")) else "$"
