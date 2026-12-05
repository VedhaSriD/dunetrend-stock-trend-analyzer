# DuneTrend: Stock Price Trend Analyzer

A Python stock analysis dashboard. It loads price history, models stocks and portfolios with **OOP**, detects price patterns with **list comprehensions** (golden crosses, streaks, breakouts, volume spikes and more), and visualises everything with **Matplotlib** in a custom "field map" interface (Desert Sand / Olive Drab / Signal Yellow, no left sidebar).

**Live demo:** https://dunetrend-stock-trend-analyzer-8qocket29btmffkw5nmor2.streamlit.app/
**Screenshots:** See [Screenshots](#screenshots) below.

## Quick start

```bash
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
streamlit run app.py
```

The app works fully **offline**: six sample CSVs are bundled in `data/sample/`.
(Regenerate them any time with `python scripts/generate_sample_data.py`. They are synthetic, seeded random walks made for demos, not real prices.)

Run the tests:

```bash
pytest            # 72 tests: indicators, patterns, portfolio, data, charts, app smoke tests
```

## Features

| | Feature |
|---|---|
| Overview | KPI cards, Trend Score gauge (0-100), price + SMA chart (candlestick toggle), volume with spikes, RSI, returns histogram, drawdown, latest pattern hits |
| Pattern Lab | 15 detectors (11 pattern families), sliders for every parameter, markers on the chart, **the live list-comprehension source code**, forward-return backtest (5/10/20 days) |
| Portfolio | Add/remove holdings, P&L, weights, best/worst, what-if value history, max drawdown, allocation donut, correlation heatmap |
| Compare | 2 to 5 stocks normalised to base 100 plus a ranking table |
| Report | One-page PNG / PDF export |
| Data | Offline sample CSVs, optional **Live data** toggle (yfinance with cache in `data/cache`, falls back to samples) |
| UI | Launch screen, olive top command bar, horizontal tabs with a yellow underline, bento cards, bottom ticker dock |

## OOP map

* `models.Stock`: dunder methods (`__repr__ __len__ __getitem__ __iter__ __lt__`), `@classmethod from_csv / from_dataframe`, `@property latest_price / high_52w / low_52w`, indicator methods
* `models.StockPortfolio` + `Holding` dataclass (composition), `PricePoint` dataclass
* `services.DataProvider` (abstract) -> `CSVProvider`, `YFinanceProvider` (inheritance + polymorphism)
* `analysis.PatternDetector`, `visuals.ChartFactory`, `reports.ReportExporter`

Core maths (SMA, EMA, RSI, returns, volatility, drawdown, correlation) is **plain Python lists and comprehensions** in `analysis/indicators.py`. pandas is only used to load and clean data.

## Pattern catalogue (all list comprehensions)

Golden cross, death cross, big up day, big drop day, gap up, gap down, breakout, breakdown, volume spike, RSI oversold, RSI overbought, winning streak, V-shape reversal, 52-week high, 52-week low. Dict comprehensions build the pattern summary and a nested comprehension builds rolling window matrices (`indicators.window_matrix`) and the correlation matrix.

## Project structure

```
dunetrend/
├── app.py                  entry point (launch screen, top bar, tabs)
├── config.py               palette, thresholds, windows, paths
├── models/                 PricePoint, Stock, Holding, StockPortfolio
├── services/               DataProvider, CSVProvider, YFinanceProvider, exceptions
├── analysis/               indicators, patterns, backtest, scoring
├── visuals/                Matplotlib theme + ChartFactory
├── ui/                     layout, launch, overview, pattern_lab, portfolio_view, compare, report, components
├── reports/exporter.py     PNG / PDF report
├── scripts/                sample-data and asset generators
├── assets/                 theme.css, logo.svg, contour_bg.svg
├── data/sample|cache/      CSV data
├── tests/                  pytest suite
└── docs/report.md          the institute report (fill in links + screenshots)
```

## Deploy (free)

Push to GitHub, then on https://share.streamlit.io choose the repo with `app.py` as the entry file.

## Notes

* Data flow: `CSV / yfinance -> DataProvider.get() -> validation -> Stock -> indicators -> PatternDetector -> ChartFactory -> Streamlit`.
* Bad data raises a clear `DataError` (negative prices, missing columns, empty files).
* Needs Python 3.10+ (developed on 3.12) and Streamlit 1.52+.
* Portfolio totals, weights, and value history convert holdings to USD at fixed demo FX rates.

## Screenshots

![Example TSLA Report](docs/screenshots/example_report_TSLA.png)
