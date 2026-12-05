"""Generate reproducible synthetic OHLCV sample data (offline-first demo).

Usage:  python scripts/generate_sample_data.py

The data is SYNTHETIC (seeded random walks with a shared market factor, jumps,
gaps and volume spikes) so every pattern detector has something to find. It is
for demos only and does not represent real prices.
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

OUT_DIR = Path(__file__).resolve().parents[1] / "data" / "sample"
END_DATE = "2026-11-30"
N_DAYS = 780  # about three years of business days

# symbol: (start price, annual drift, annual vol, market beta, base volume)
SPECS = {
    "AAPL": (150.0, 0.08, 0.28, 1.0, 55_000_000),
    "MSFT": (330.0, 0.09, 0.25, 0.9, 25_000_000),
    "TSLA": (220.0, 0.02, 0.55, 1.4, 90_000_000),
    "TCS.NS": (3400.0, 0.03, 0.22, 0.6, 2_500_000),
    "RELIANCE.NS": (2500.0, 0.07, 0.25, 0.8, 6_000_000),
    "INFY.NS": (1500.0, 0.05, 0.27, 0.7, 7_000_000),
}


def make_frame(rng: np.random.Generator, dates: pd.DatetimeIndex, market: np.ndarray, spec: tuple) -> pd.DataFrame:
    base, mu, sigma, beta, base_vol = spec
    n = len(dates)
    idio = rng.normal(0, sigma / np.sqrt(252) * 0.8, n)
    trend = 0.0007 * np.sin(np.linspace(0, 4 * np.pi, n) + rng.uniform(0, 2 * np.pi))
    r = mu / 252 + beta * (market - market.mean()) + idio + trend

    jump = np.zeros(n)
    mask = rng.random(n) < 0.014
    jump[mask] = rng.choice([-1, 1], mask.sum()) * rng.uniform(0.03, 0.06, mask.sum())
    r = r + jump

    close = base * np.exp(np.cumsum(r))
    prev_close = np.concatenate(([base], close[:-1]))
    gap = rng.normal(0, 0.004, n) + 0.6 * jump
    open_ = prev_close * (1 + gap)
    high = np.maximum(open_, close) * (1 + np.abs(rng.normal(0, 0.006, n)))
    low = np.minimum(open_, close) * (1 - np.abs(rng.normal(0, 0.006, n)))

    volume = base_vol * rng.lognormal(0, 0.30, n)
    volume[np.abs(jump) > 0] *= rng.uniform(2.2, 3.5, (np.abs(jump) > 0).sum())
    spikes = rng.random(n) < 0.02
    volume[spikes] *= rng.uniform(2.0, 3.0, spikes.sum())

    return pd.DataFrame(
        {
            "Date": dates.strftime("%Y-%m-%d"),
            "Open": open_.round(2),
            "High": high.round(2),
            "Low": low.round(2),
            "Close": close.round(2),
            "Volume": volume.astype(int),
        }
    )


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(7)
    dates = pd.bdate_range(end=END_DATE, periods=N_DAYS)
    market = rng.normal(0.0003, 0.008, N_DAYS)
    for symbol, spec in SPECS.items():
        df = make_frame(rng, dates, market, spec)
        path = OUT_DIR / f"{symbol.replace('.', '_')}.csv"
        df.to_csv(path, index=False)
        print(f"wrote {path.name}: {len(df)} rows, last close {df['Close'].iloc[-1]}")


if __name__ == "__main__":
    main()
